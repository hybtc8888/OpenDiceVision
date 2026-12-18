[简体中文](TRAINING.md) · **English** · [Project home](../README.en.md)

# Training and data format

Install dependencies from the [home page](../README.en.md) and run commands from the repository root. We tested Python 3.13, PyTorch 2.13, NumPy 2.5, OpenCV 5.1 and Blender 4.5 LTS. Blender is only needed for rendering. GPU training requires a CUDA build of PyTorch. It uses BF16 where available, with `--fp32` as an override.

## 1. Run the checks

```bash
python -m unittest discover -s tests -v
python -m dicevision.evaluate --data examples/test.jsonl
```

The smoke test uses 14 synthetic images. It assigns predictions to labels by geometry alone. A `correct` result requires all five counts to match, each center within 35% of the labeled width. Other outcomes are `wrong`, `miss`, `false_accept` and `rejected`. This single-frame check cannot measure early freezes.

## 2. Render labeled scenes

```bash
blender -b --factory-startup --python-exit-code 11 --python blender/shoot.py -- data/rendered 4 1300200 7
python -m dicevision.prepare data/rendered --split train
```

The four arguments specify an empty output directory, image count, starting seed and samples per pixel. Put Blender on PATH or use its full path. It uses OptiX when available and falls back to CPU. Each render produces a PNG and a projection record. The second command creates `labels.jsonl`. Use fresh paths, disjoint seed ranges and `--split test` for separate test batches.

[Scene settings](../blender/styles8.py) control styles, sizes, lights and camera positions. The [mesh generator](../blender/die.py) creates recessed pips and rounded edges. Visibility uses nine rays per pip, at least six hits, plus occlusion, border and local contrast checks. Confirmed rim obstruction produces a negative example. Other uncertain regions are masked. Elevation starts at 0° on the tabletop. Hardware differences can affect rendering at a fixed seed.

## 3. Add footage

Follow the [capture guide](../CONTRIBUTING.en.md) to sample and review frames. Each JSON line describes one image relative to the manifest directory. This example illustrates one readable and one uncertain die.

```json
{"image":"frame0000012.png","group":"roll07","source":"cup","split":"train","reviewed":true,"labels":[[2,152,254,85,43,"visible"],[0,263,255,86,44,"ignore"]]}
```

- Each entry is `[value, center_x, center_y, width, height, state]`. Use the 640 × 640 center crop, origin at the upper left. Mark only the top. For a rotated top, the renderer estimates each extent from the root sum of squared projections of the two edge directions on that axis. Up to seven dice per frame are supported.
- `visible` requires a known value from 1 to 6. `blocked` means the rim definitely hides pips and the center is a negative. `ignore` masks an uncertain region. An unknown value may be 0. Never infer hidden pips from side faces. An empty list with `reviewed: true` is for confirmed empty targets only.
- Set `source` to `synthetic`, `table` or `cup`. Assign a `group` per recording session. Keep bursts and the same roll together. The loader detects groups and byte-identical files crossing splits. Check near duplicates and repeated layouts manually. Unreviewed rows are skipped.

## 4. Train from scratch or fine-tune

The first command checks a fresh start with the renders above. The second independently fine-tunes T8V and needs a reviewed video manifest and CUDA. The third evaluates the new weights. These short runs are examples for debugging.

```bash
python -m dicevision.train --scratch --data examples/train.jsonl data/rendered/labels.jsonl --steps 3 --batch 4 --device cpu --out runs/scratch
python -m dicevision.train --data examples/train.jsonl private/cup01/labels.jsonl examples/test.jsonl --steps 100 --batch 8 --device cuda --out runs/round1
python -m dicevision.evaluate --weights runs/round1/model.pt --data examples/test.jsonl
```

The default starting point is `weights/t8v.pt`. Next time pass `--init runs/round1/model.pt`, give both old and new manifests to `--data` and choose a fresh output directory. Each run starts a new optimizer. Only `train` records update the model. Including `test` manifests checks the split. Run evaluation separately. Outputs include `training.json`, intermediate weights every 300 steps and a final `model.pt`. Compare old and new models on the same independent real sessions. Track correct reads, errors, refusals and early freezes separately.

## Original T8V recipe

T7 was trained on the new generation of renders and real video. T8V starts from T7 and mixes 10,584 existing renders, 2,520 new training renders and the training portions of two iPhone clips. Another 504 renders from the new batch were reserved for testing. Rays confirmed 5,779 dice with rim-obscured pips. These provided negative detection targets without a class label.

Training used an RTX 4090, AdamW, BF16, seed 98201, peak learning rate 0.000081 and 1,200 fixed steps. A batch of 64 contained 36 renders, 12 tabletop frames and 16 cup frames. The historical sampler gave new renders double weight. The public loader allocates by source, samples groups within each source and renormalizes when a source is missing. It keeps the original network and center, classification and box losses with simpler data scheduling. The full dataset, private footage and T7 initialization are absent. The examples support experimentation and continued training. They cannot recreate the original weights bit for bit.
