"""Sample a local video without saving audio or carrying over container metadata."""

import argparse
import json
import math
import re
from pathlib import Path

import cv2

from .images import square


def frames(path, hz):
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(path)
    if not math.isfinite(hz) or hz <= 0:
        raise ValueError("Expected a positive sample rate")
    cap = cv2.VideoCapture(str(path.resolve()))
    try:
        if not cap.isOpened():
            raise ValueError("Cannot open local video")
        fps = cap.get(cv2.CAP_PROP_FPS)
        if not math.isfinite(fps) or fps <= 0:
            raise ValueError("Invalid fps")
        due = 0
        previous = -1
        i = 0
        while True:
            ok, img = cap.read()
            if not ok:
                break
            t = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
            if not math.isfinite(t) or t <= previous:
                t = max(previous + 1 / fps, i / fps)
            previous = t
            if t + 1e-6 >= due:
                yield i, t, square(img)
                due = t + 1 / hz
            i += 1
        if not i:
            raise ValueError("No decodable frames")
    finally:
        cap.release()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument(
        "--group",
        required=True,
        help="Anonymous unique capture ID. Keep a whole session in one split.",
    )
    p.add_argument("--source", choices=["table", "cup"], required=True)
    p.add_argument("--split", choices=["train", "test"], required=True)
    p.add_argument("--hz", type=float, default=2)
    args = p.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", args.group):
        p.error("Use a short anonymous group ID")
    args.out.mkdir(parents=True, exist_ok=False)
    n = 0
    with (args.out / "labels.jsonl").open("x", encoding="utf8") as f:
        for idx, t, im in frames(args.video, args.hz):
            name = f"frame{idx:07d}.png"
            ok, b = cv2.imencode(".png", im)
            if not ok:
                raise OSError(name)
            b.tofile(args.out / name)
            row = dict(
                image=name,
                group=args.group,
                split=args.split,
                source=args.source,
                reviewed=False,
                labels=[],
                time_ms=round(t * 1000),
            )
            print(json.dumps(row), file=f)
            n += 1
    print(n, "frames saved locally. Review each image before marking reviewed=true.")


if __name__ == "__main__":
    main()
