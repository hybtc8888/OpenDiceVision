"""Convert the renderer's projected corners and visibility rays to a JSONL file."""

import argparse
import json
from pathlib import Path

import numpy as np

from .images import load_image, square


def labels(dice, image):
    result = []
    for d in dice:
        x, y = np.asarray(d["center"]) * 640
        co = np.asarray(d["corners"]) * 640
        du = (co[1] + co[2] - co[0] - co[3]) * 0.5
        dv = (co[3] + co[2] - co[0] - co[1]) * 0.5
        w, h = np.hypot(du, dv)
        valid = min(x / w, y / h, (640 - x) / w, (640 - y) / h) >= 0.49
        blocked = any(pt["cup"] > 0 for pt in d["pips"])
        valid = (
            valid
            and not blocked
            and all(
                pt["visible"] and pt["dice"] == 0 and pt["hits"] >= 6
                for pt in d["pips"]
            )
        )
        if valid:
            roi = image[
                int(y - 0.35 * h) : int(y + 0.35 * h),
                int(x - 0.35 * w) : int(x + 0.35 * w),
            ]
            valid = roi.size > 0 and roi.mean(2).std() > 4.5
        state = "visible" if valid else "blocked" if blocked else "ignore"
        result.append(
            [int(d["top"]), *[round(float(v), 5) for v in (x, y, w, h)], state]
        )
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--split", choices=["train", "test"], required=True)
    args = p.parse_args()
    records = []
    for f in sorted(args.directory.glob("view*.json")):
        info = json.loads(f.read_text(encoding="utf8"))
        cfg = info["config"]
        img = f.with_suffix(".png")
        records.append(
            dict(
                image=img.name,
                group=f"cycles-{cfg['seed']}",
                split=args.split,
                source="synthetic",
                reviewed=True,
                labels=labels(info["dice"], square(load_image(img))),
                material=cfg["material"],
                size_mm=cfg["mm"],
                elevation=cfg["angle"],
            )
        )
    if not records:
        raise ValueError("No rendered views found")
    with (args.directory / "labels.jsonl").open("x", encoding="utf8") as out:
        for row in records:
            print(json.dumps(row), file=out)
    print(len(records), "rendered samples")


if __name__ == "__main__":
    main()
