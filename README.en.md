[简体中文](README.md) · **English**

# OpenDiceVision · Read five dice from a phone camera

**Our goal is to build the world's easiest-to-use offline five-dice reader.** T8V has been tested hands-on on an iPhone. It reads all five dice locally without calling an LLM or uploading screenshots. In a separate PC replay of center-cropped tabletop footage, all five dice were correct in **359 of 362 frames**.

[Free for noncommercial use](LICENSE) · [Request commercial permission](https://github.com/hybtc8888/OpenDiceVision/issues/new?template=commercial.yml) · [OpenPokerVision for playing cards](https://github.com/hybtc8888/OpenPokerVision)

**T8V** locates the top face of each die and reads values from 1 to 6. It can withhold a result when a side face is ambiguous, the cup rim hides pips, or the count is wrong. Video mode waits for a stable reading.

We trained a **167,227-parameter** detector with **two iPhone videos and 13,104 Blender Cycles renders**. The [weights](weights/t8v.pt) take about **0.69 MB**. This repository includes training, rendering, inference and evaluation code, plus labeled examples.

[Contribute a short video](CONTRIBUTING.en.md) · [Training guide](docs/TRAINING.en.md) · [Results and limitations](docs/RESULTS.en.md) · [Mobile interface](docs/MOBILE.en.md)

## Our test results

We replayed iPhone recordings on a PC and evaluated synthetic sequences separately. Tabletop frames are regression checks. The five cup layouts were held out of training.

| Test | Correct / total | Rate |
|---|---:|---:|
| Tabletop video · center crop, all five dice correct | 359 / 362 frames | **99.17%** |
| Same frames · individual dice | 1,799 / 1,810 dice | **99.39%** |
| Same frames · twos | 466 / 466 twos | **100%** |
| Cup video · correct first stable reading at a fixed start | 4 / 5 layouts | **80%** |
| Simulated tilted views · correct first stable reading | 343 / 360 sequences | **95.28%** |

On the tabletop, three frames were incomplete and no complete reading was wrong. One held-out cup layout produced no reading. With pips hidden by the rim, 9 of 242 simulated sequences triggered early. [All six faces, angles, styles and failure cases](docs/RESULTS.en.md)

## Which dice did we use?

Even white dice with red and blue pips vary. We changed body color, roughness, translucency, bevels and pip size. We trained on both straight and diagonal arrangements of the two pips. Each row shows one style. Each column uses one nominal size in the scene. Camera distance also affects apparent size.

[![20 training renders of glossy white, matte white, worn ivory, milky resin and diagonal-two dice in 12, 14, 16 and 18 mm sizes](docs/styles.en.png)](docs/GALLERY.en.md)

The next grid moves the phone near the rim and varies cup placement and lighting. The bottom row shows cases where the system should withhold a full reading even if it can see some pips. Elevation is measured up from the tabletop.

[![12 training renders showing three cup positions, low elevation, four lighting setups, invalid counts and occlusion](docs/scenes.en.png)](docs/GALLERY.en.md)

Both grids use training images. [Browse all 71 originals](docs/GALLERY.en.md), including 57 training samples, 14 held-out synthetic smoke-test samples and their labels. The two private videos and their extracted frames stay local.

## Read a photo

Run in a Python 3.10+ virtual environment. CPU inference is the default. The weights come with the repository.

```bash
git clone https://github.com/hybtc8888/OpenDiceVision.git
cd OpenDiceVision
python -m pip install -r requirements.txt
python -m dicevision.predict examples/images/1120001.png
```

```json
{"faces": [2, 5, 3, 2, 6], "clear": true, "dim": false}
```

Faces are ordered by the horizontal position of their centers, left to right. An empty `faces` list means there is no confirmed reading. Add `--boxes` to inspect candidates. Run `python -m dicevision.predict --video private/clip.mp4` to get the first stable reading from a video.

```bash
python -m dicevision.evaluate --data examples/test.jsonl
python -m dicevision.train --data examples/train.jsonl examples/test.jsonl --steps 3 --batch 4 --device cpu --out runs/demo
```

The second command runs a three-step training check in a new directory, leaving T8V intact. [Train from scratch, render new scenes or add your own recordings](docs/TRAINING.en.md).

## How we trained it

1. **Find failure cases in phone footage.** Tabletop and cup videos capture touching dice, visible side faces, camera shake and the cup being lifted. We grouped clips by physical arrangement to keep neighboring frames together.
2. **Use geometry to generate labels.** Project the top faces and cast multiple rays per pip. A die with a pip known to be hidden by the rim is a negative detection example. Uncertain regions are masked out.
3. **Detect individual tops.** A convolutional network learns centers, pip counts and top-face boxes together. Two scales cross-check predictions. Duplicate suppression uses width and height separately to preserve front and back dice in oblique views.
4. **Confirm only the five currently visible dice.** A window checks three frames in ordinary light or five in dim light. A second five-frame track compensates for shared motion. An unreliable frame resets the history.

## Join the next round

**Help us improve the model with your dice.** A short move from an oblique angle to a clear overhead view of the same roll makes errors easier to diagnose. With permission and reviewed labels, we can mix new examples with earlier data for incremental training, then check for regressions on separate scenes. Annotations, test reports and code contributions are welcome too.

[Recording and submission guide](CONTRIBUTING.en.md) · [Report a capture](https://github.com/hybtc8888/OpenDiceVision/issues/new?template=video.en.yml) · [Free Noncommercial License](LICENSE)

## License scope

This version's project-owned code, weights and examples are free for noncommercial use. Commercial use requires [prior written authorization](https://github.com/hybtc8888/OpenDiceVision/issues/new?template=commercial.yml). The [earlier MIT release](https://github.com/hybtc8888/OpenDiceVision/blob/6f4e2275c185beb976d71f69bcd76f8386b66389/LICENSE) and copies already distributed under MIT retain their original permissions.
