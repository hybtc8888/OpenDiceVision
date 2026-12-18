"""Count five-die reads separately from refusals and false accepts. Single frames only."""

import argparse
import json
import math
from collections import Counter
from itertools import permutations

from .dataset import read_records
from .images import load_image
from .inference import DEFAULT, Detector


def status(r, pred):
    labels = r["labels"]
    if len(labels) != 5 or any(t[-1] != "visible" for t in labels):
        return "false_accept" if pred.clear else "rejected"
    if not pred.clear:
        return "miss"

    # Assign by geometry only, never by the predicted pip count.
    def dist(a, b):
        return math.hypot(a[1] - 640 * b.x, a[2] - 640 * b.y) / a[3]

    pairs = min(
        permutations(pred.boxes),
        key=lambda boxes: sum(dist(a, b) for a, b in zip(labels, boxes)),
    )
    return (
        "correct"
        if all(dist(a, b) <= 0.35 and b.face == a[0] for a, b in zip(labels, pairs))
        else "wrong"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", nargs="+", required=True)
    parser.add_argument("--weights", default=DEFAULT)
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args()
    rows = [r for r in read_records(args.data) if r["split"] == "test"]
    if not rows:
        raise ValueError("No reviewed test samples")
    detect = Detector(args.weights, args.device)
    counts = Counter(
        dict.fromkeys(["correct", "wrong", "miss", "false_accept", "rejected"], 0)
    )
    for r in rows:
        pred = detect(load_image(r["path"]))
        outcome = status(r, pred)
        counts[outcome] += 1
        print(r["image"], outcome, sorted(pred.faces))
    print(json.dumps(counts))


if __name__ == "__main__":
    main()
