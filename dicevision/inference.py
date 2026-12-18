"""Dependency-light port of the T8V two-scale decoder. Native reference in native/."""

import math
from pathlib import Path
from typing import NamedTuple

import cv2
import numpy as np
import torch

from .images import plane, scale
from .model import net

DEFAULT = Path(__file__).resolve().parents[1] / "weights/t8v.pt"


class Box(NamedTuple):
    face: int
    x: float
    y: float
    w: float
    h: float
    score: float

    @property
    def reliable(self):
        return self.score >= (0.61 if self.w < 0.115 else 0.57)


class Reading(NamedTuple):
    boxes: list[Box]
    clear: bool
    dim: bool
    high: int

    @property
    def faces(self):
        return [b.face for b in self.boxes] if self.clear else []


def peaks(field, size):
    heat = field[0]
    keep = (heat >= -0.85) & (heat == cv2.dilate(heat, np.ones((3, 3), np.uint8)))
    keep[[0, -1]] = False
    keep[:, [0, -1]] = False
    candidates = []
    for j, i in zip(*np.where(keep)):
        p = field[:, j, i]
        f = int(p[1:7].argmax()) + 1
        prob = float(1 / np.exp(p[1:7] - p[f]).sum())
        score = min(prob, 1 / (1 + math.exp(-float(p[0]))))
        w, h = float(p[9]) * 40 / size, float(p[10]) * 40 / size
        x = ((int(i) + float(p[7]) + 0.5) * 4 - (320 - size) / 2) / size
        y = ((int(j) + float(p[8]) + 0.5) * 4 - (320 - size) / 2) / size
        if (
            prob > 0.49
            and 0.045 < w < 0.44
            and 0 < h < 1.28 * w
            and 0.28 * w < x < 1 - 0.28 * w
            and 0.28 * h < y < 1 - 0.28 * h
        ):
            candidates.append(Box(f, x, y, w, h, score))
    out = []
    for a in sorted(candidates, key=lambda p: -p.score):
        for b in out:
            w = max(a.w, b.w)
            h = min(w, max(a.h, b.h))
            if math.hypot((a.x - b.x) / w, (a.y - b.y) / h) < 0.52:
                break
        else:
            out.append(a)
        if len(out) == 12:
            break
    return out


def sharp(x, b):
    u, v = int(b.x * 320), int(b.y * 320)
    rx, ry = int(b.w * 320 * 0.41), int(b.h * 320 * 0.41)
    u0, u1 = max(2, u - rx), min(318, u + rx + 1)
    v0, v1 = max(2, v - ry), min(318, v + ry + 1)
    p = x[v0:v1, u0:u1]
    if not p.size or np.ptp(p) < 0.24:
        return False
    dx = x[v0:v1, u0 + 1 : u1 + 1] - x[v0:v1, u0 - 1 : u1 - 1]
    dy = x[v0 + 1 : v1 + 1, u0:u1] - x[v0 - 1 : v1 - 1, u0:u1]
    k = p.size * 97 // 100
    return (
        math.sqrt(np.partition((dx * dx + dy * dy).ravel(), k)[k]) / np.ptp(p) >= 0.29
    )


def agree(first, second, image):
    hits = []
    used = set()
    ambiguous = False
    for a in first:
        d, k = min(
            (
                (math.hypot(b.x - a.x, b.y - a.y), i)
                for i, b in enumerate(second)
                if i not in used
            ),
            default=(float("inf"), -1),
        )
        if d >= 0.3 * a.w:
            ambiguous |= a.score > 0.58
            continue
        used.add(k)
        b = second[k]
        if a.face != b.face or min(a.w, b.w) < 0.68 * max(a.w, b.w):
            ambiguous = True
            continue
        merged = Box(a.face, *[(i + j) / 2 for i, j in zip(a[1:], b[1:])])
        if merged.score < 0.43:
            continue
        if min(a.score, b.score) < 0.43 or not sharp(image, merged):
            merged = merged._replace(score=min(merged.score, 0.49))
        hits.append(merged)
    if ambiguous or any(b.score > 0.58 for i, b in enumerate(second) if i not in used):
        hits = [b._replace(score=min(0.49, b.score)) for b in hits]
    return sorted(hits, key=lambda b: b.x)


def clear(boxes, dim, rescue):
    if len(boxes) != 5:
        return False
    widths = [b.w for b in boxes]
    if min(widths) < 0.069 or min(widths) <= 0.66 * max(widths):
        return False
    for i, a in enumerate(boxes):
        if not a.reliable or a.score < (0.63 if rescue else 0.60 if dim else 0):
            return False
        if min(a.x, 1 - a.x) < 0.68 * a.w or min(a.y, 1 - a.y) < 0.68 * a.h:
            return False
        for b in boxes[:i]:
            if math.hypot((a.x - b.x) / (a.w + b.w), (a.y - b.y) / (a.h + b.h)) < 0.365:
                return False
    return True


class Detector:
    def __init__(self, weights=DEFAULT, device="cpu"):
        self.device = torch.device(device)
        if self.device.type == "cpu":
            torch.set_num_threads(min(4, torch.get_num_threads()))
        self.network = net()
        self.network.load_state_dict(
            torch.load(weights, map_location="cpu", weights_only=True), strict=True
        )
        self.network.to(self.device).eval()

    @torch.inference_mode()
    def __call__(self, bgr):
        x, dim, insufficient, high = plane(bgr)
        dim = dim or insufficient

        def find(size):
            inp = torch.from_numpy(scale(x, size)[None, None]).to(self.device)
            return peaks(self.network(inp)[0].cpu().numpy(), size)

        if insufficient and high < 10:
            return Reading([], False, dim, high)
        a = find(256)
        if not a:
            return Reading([], False, dim, high)
        median = sorted(b.w for b in a)[len(a) // 2]
        b = find(200 if median > 0.167 else 320)
        hits = agree(a, b, x)
        if (
            median < 0.115
            and len(b) >= 3
            and len(hits) < 5
            and sum(q.score > 0.58 for q in a) <= 5
        ):
            alt = agree(find(288), b, x)
            if len(alt) > len(hits):
                hits = alt
        return Reading(hits, clear(hits, dim, insufficient), dim, high)
