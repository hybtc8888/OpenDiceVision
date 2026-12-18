"""Image preparation in the same 640-pixel coordinate system as TopFaces.cpp."""

from pathlib import Path

import cv2
import numpy as np


def load_image(path):
    image = cv2.imdecode(np.fromfile(Path(path), dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"Unreadable image: {path}")
    return image


def square(bgr):
    h, w = bgr.shape[:2]
    s = min(h, w)
    top = (h - s) // 2
    left = (w - s) // 2
    if s == 640:
        return bgr[top : top + s, left : left + s].copy()
    return cv2.resize(
        bgr[top : top + s, left : left + s], (640, 640), interpolation=cv2.INTER_LINEAR
    )


def plane(bgr):
    """Return the model plane and the dim, insufficient, p99 flags. Input is BGR8."""
    pixels = square(bgr).astype(np.uint16)
    a = (
        pixels[::2, ::2]
        + pixels[1::2, ::2]
        + pixels[::2, 1::2]
        + pixels[1::2, 1::2]
        + 2
    ) // 4

    def quant(x, rank):
        return int(
            np.searchsorted(np.cumsum(np.bincount(x.ravel(), minlength=256)), rank)
        )

    light = (a[:, :, 0] + 2 * a[:, :, 1] + a[:, :, 2]) // 4
    n = 320 * 320
    high = quant(light, n * 99 // 100)
    med = quant(light, n // 2)
    best = 0
    total = np.float32(0)
    mix = np.zeros((320, 320), np.float32)
    for i, alpha in enumerate([0.23, 0.54, 0.23]):
        c = a[:, :, i]
        lo = quant(c, n // 125)
        hi = quant(c, n * 124 // 125)
        best = max(best, hi - lo)
        weight = np.float32(alpha) * np.float32(min(1, max(0.12, (hi - lo) / 65)))
        total += weight
        mix += weight * np.clip((c.astype(np.float32) - lo) / max(32, hi - lo), 0, 1)
    return (
        mix * 2 / total - 1,
        high < 98 or (med < 37 and high < 155),
        best < 24 or high < 14,
        high,
    )


def scale(x, size):
    if size == 320:
        return x
    a = np.zeros_like(x)
    k = (320 - size) // 2
    a[k : k + size, k : k + size] = cv2.resize(
        x, (size, size), interpolation=cv2.INTER_LINEAR
    )
    return a
