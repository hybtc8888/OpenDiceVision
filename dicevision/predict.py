"""Read a photo, or return the first stable five-die result of a local video."""

import argparse
import json

from .images import load_image
from .inference import DEFAULT, Detector
from .temporal import Window
from .video import frames


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input")
    p.add_argument("--video", action="store_true")
    p.add_argument("--device", default="cpu")
    p.add_argument("--weights", default=DEFAULT)
    p.add_argument(
        "--boxes",
        action="store_true",
        help="Candidate centres and sizes normalized to the square crop",
    )
    args = p.parse_args()
    detector = Detector(args.weights, args.device)
    if args.video:
        window = Window()
        for i, t, img in frames(args.input, 7.5):
            reading = detector(img)
            if window.update(reading):
                print(
                    json.dumps(
                        dict(frame=i, time_ms=round(t * 1000), faces=reading.faces)
                    )
                )
                return
        print(json.dumps(dict(faces=[], status="no_stable_reading")))
    else:
        reading = detector(load_image(args.input))
        result = dict(faces=reading.faces, clear=reading.clear, dim=reading.dim)
        if args.boxes:
            result["candidates"] = [b._asdict() for b in reading.boxes]
        print(json.dumps(result))


if __name__ == "__main__":
    main()
