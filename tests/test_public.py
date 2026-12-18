"""Offline tests for the shipped detector, public labels and streaming state."""

import hashlib
import json
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import torch

from dicevision.dataset import MixedSampler, read_records, targets
from dicevision.evaluate import status
from dicevision.images import load_image
from dicevision.inference import DEFAULT, Box, Detector, Reading, peaks
from dicevision.objective import TopFaceTargets
from dicevision.temporal import Window

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "examples"


class ReleaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.net = Detector()
        cls.rows = read_records([DATA / "train.jsonl", DATA / "test.jsonl"])

    def test_weights(self):
        self.assertEqual(
            hashlib.sha256(DEFAULT.read_bytes()).hexdigest(),
            "f1025aa8363e2e5b276c100c0d31e3319b1cec25465c104971a456ff5fd41bb9",
        )
        self.assertEqual(sum(p.numel() for p in self.net.network.parameters()), 167227)
        with torch.no_grad():
            self.assertEqual(
                tuple(self.net.network(torch.zeros(1, 1, 320, 320)).shape),
                (1, 11, 80, 80),
            )

    def test_examples(self):
        self.assertEqual(
            self.net(load_image(DATA / "images/1120001.png")).faces, [2, 5, 3, 2, 6]
        )
        for row in self.rows:
            if row["split"] == "test":
                with self.subTest(name=row["image"]):
                    outcome = status(row, self.net(load_image(row["path"])))
                    self.assertIn(outcome, ("correct", "rejected"))

    def test_excluded_records(self):
        train = json.loads((DATA / "train.jsonl").read_text().splitlines()[0])

        def manifest(data):
            with patch.object(
                Path, "read_text", return_value="\n".join(map(json.dumps, data))
            ):
                return read_records([DATA / "index.jsonl"])

        self.assertEqual(manifest([{**train, "reviewed": False}]), [])
        with self.assertRaisesRegex(ValueError, "group crosses splits"):
            manifest([train, {**train, "split": "test"}])
        with self.assertRaisesRegex(ValueError, "duplicate image"):
            manifest([train, {**train, "split": "test", "group": "other"}])
        with self.assertRaises(ValueError):
            MixedSampler([{**train, "split": "test"}])

    def test_rim_versus_uncertain(self):
        rows = [
            targets([[2, 320, 320, 70, 47, flag]])
            for flag in ("visible", "blocked", "ignore")
        ]
        obj, _, _, _, _, neg = TopFaceTargets("cpu")(
            torch.from_numpy(np.stack(rows)), 320
        )
        self.assertGreater(float(obj[0].max()), 0)
        self.assertEqual(float(obj[1:].max()), 0)
        self.assertGreater(float(neg[1, 40 * 80 + 40]), 0)
        self.assertEqual(float(neg[2, 40 * 80 + 40]), 0)

    def test_tilted_pair(self):
        # Two nearby narrow tops, plus a duplicate peak of the first.
        a = np.zeros((11, 80, 80), np.float32)
        a[0] = -10
        for j, i in ((30, 34), (33, 34), (30, 36)):
            a[0, j, i] = a[2, j, i] = 8
            a[9, j, i] = 1.0
            a[10, j, i] = 0.38
        self.assertEqual(len(peaks(a, 320)), 2)

    def test_window(self):
        boxes = [Box(2, 0.1 + 0.19 * i, 0.52, 0.13, 0.08, 0.90) for i in range(5)]
        good = Reading(boxes, True, False, 155)
        other = good._replace(boxes=boxes[::-1])
        w = Window()
        self.assertEqual(
            [w.update(f) for f in [good, other, good]], [False, False, True]
        )
        self.assertFalse(w.update(good, adjusting=True))
        self.assertFalse(w.update(good))
        self.assertFalse(w.update(good._replace(clear=False)))
        self.assertEqual(
            [w.update(good._replace(dim=True)) for _ in range(5)], [False] * 4 + [True]
        )
        self.assertFalse(w.update(good))
        self.assertFalse(w.update(good._replace(boxes=boxes[:-1])))
        self.assertEqual(w.track, [])


if __name__ == "__main__":
    unittest.main()
