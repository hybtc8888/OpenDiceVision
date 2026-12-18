"""JSONL interchange format for human-reviewed video frames and synthetic crops."""

import hashlib
import json
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np

from .images import load_image, plane


def read_records(files):
    out = []
    group_splits = {}
    image_splits = {}
    for filename in files:
        path = Path(filename).resolve()
        for no, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
            if not line.strip():
                continue
            d = json.loads(line)
            name = f"{path.name}:{no}"
            split = d["split"]
            group = d["group"]
            if (
                not isinstance(group, str)
                or not group.strip()
                or split not in ("train", "test")
            ):
                raise ValueError(f"{name} invalid group/split")
            if group_splits.setdefault(group, split) != split:
                raise ValueError(f"{name} group crosses splits")
            if d.get("reviewed") is not True:
                continue
            f = (path.parent / d["image"]).resolve()
            if not f.is_relative_to(path.parent):
                raise ValueError(f"{name} image must be under the manifest directory")
            if not f.is_file():
                raise FileNotFoundError(f)
            digest = hashlib.sha256(f.read_bytes()).digest()
            if image_splits.setdefault(digest, split) != split:
                raise ValueError(f"{name} duplicate image crosses splits")
            labels = d["labels"]
            if len(labels) > 7:
                raise ValueError(f"{name} supports up to seven dice")
            for face, x, y, w, h, state in labels:
                if (
                    state not in ("visible", "blocked", "ignore")
                    or not isinstance(face, int)
                    or not 0 <= face <= 6
                ):
                    raise ValueError(f"{name} invalid face or visibility")
                if not np.isfinite([x, y, w, h]).all() or min(w, h) <= 0:
                    raise ValueError(f"{name} invalid geometry")
                if state == "visible" and not (face and 0 <= x < 640 and 0 <= y < 640):
                    raise ValueError(
                        f"{name} visible die needs a known top and in-frame centre"
                    )
            if d["source"] not in ("synthetic", "table", "cup"):
                raise ValueError(f"{name} unsupported source")
            out.append({**d, "path": f})
    return out


def targets(labels):
    m = np.zeros((7, 6), np.float32)
    for i, (face, x, y, w, h, state) in enumerate(labels):
        # Unknown dice mask loss locally. Definite rim occlusion is a negative centre.
        m[i] = [
            0 if state == "blocked" else (face or 1),
            x,
            y,
            w,
            h,
            float(state == "visible"),
        ]
    return m


@lru_cache(maxsize=256)
def cached_image(path):
    return plane(load_image(path))[0]


class MixedSampler:
    """Draw groups uniformly within each source, so long clips don't dominate."""

    def __init__(self, rows):
        self.groups = {}
        for r in rows:
            if r["split"] == "train":
                pool = self.groups.setdefault(r["source"], defaultdict(list))
                pool[r["group"]].append(r)
        if not self.groups:
            raise ValueError("No reviewed training rows. Keep test rows separate.")
        self.sources = list(self.groups)
        self.keys = {n: list(v) for n, v in self.groups.items()}
        self.mix = np.array(
            [{"synthetic": 36, "table": 12, "cup": 16}[s] for s in self.sources], float
        )
        self.mix /= self.mix.sum()

    def batch(self, rng, size):
        expected = self.mix * size
        allocation = np.floor(expected).astype(int)
        extra = size - int(allocation.sum())
        if extra:
            # Use a randomized remainder for small batches.
            rem = expected - allocation
            for j in rng.choice(
                len(self.sources), extra, p=rem / rem.sum(), replace=False
            ):
                allocation[j] += 1
        rows = []
        for src, count in zip(self.sources, allocation):
            keys = self.keys[src]
            while count:
                for j in rng.permutation(len(keys))[:count]:
                    pool = self.groups[src][keys[j]]
                    rows.append(pool[int(rng.integers(len(pool)))])
                    count -= 1
        return np.stack([cached_image(r["path"]) for r in rows]), np.stack(
            [targets(r["labels"]) for r in rows]
        )
