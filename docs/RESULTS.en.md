[简体中文](RESULTS.md) · **English** · [Project home](../README.en.md)

# T8V results and limitations

**T8V has passed hands-on testing on an iPhone.** The numbers below come from our PC replays of two iPhone recordings and from separate synthetic tests.

## Tabletop video · single frames

| Framing | All five correct | Complete but wrong | Incomplete | All five correct (%) |
|---|---:|---:|---:|---:|
| Center crop | 359/362 | 0 | 3 | **99.17%** |
| Album, aspect fit | 385/394 | 3 | 6 | **97.72%** |

We counted frames with five readable tops, matching each die by position before checking its value. A missed die counts against the result. The table measures single-frame recognition before the additional automatic acceptance and stability checks. The two crops have different numbers of eligible frames. Adjacent frames from this regression recording are correlated.

| Face | Center crop | Correct (%) | Album | Correct (%) |
|---|---:|---:|---:|---:|
| 1 | 385/389 | 98.97% | 406/408 | 99.51% |
| 2 | 466/466 | 100.00% | 491/493 | 99.59% |
| 3 | 295/297 | 99.33% | 301/303 | 99.34% |
| 4 | 290/292 | 99.32% | 315/320 | 98.44% |
| 5 | 195/197 | 98.98% | 244/249 | 97.99% |
| 6 | 168/169 | 99.41% | 196/197 | 99.49% |
| Total | 1799/1810 | 99.39% | 1953/1970 | 99.14% |

The center crop missed 11 dice and misclassified none. In album framing, a five was read as a six in three consecutive frames.

## Cup video · first stable reading

One recording supplied 13 development layouts and 5 held-out layouts. At 1× with a fixed start, four of the five held-out layouts were correct and one never stabilized. Starting at frame offsets 0, 2, 4 and 6 gave 19 correct results in 20 replays of the same five layouts. An early freeze counts as a failure even if the values match.

## Comparing models

All models here use the same tilted-view decoder and temporal window. Cells are counts. Lower is better on the last row.

| Scenario | T7 | T8 | T8V |
|---|---:|---:|---:|
| Correct at a fixed start, 5 held-out real cup layouts | 3 | 3 | 4 |
| Correct over 20 replays, 4 starts per layout | 18 | 18 | 19 |
| Correct over 360 simulated oblique views | 341 | 346 | 343 |
| Correct over 419 readable new-style scenes | 397 | 406 | 406 |
| Correct over 286 readable occlusion-suite scenes | 267 | 276 | 275 |
| False accepts over 242 rim-obscured scenes | 14 | 14 | 9 |

We chose T8V for fewer premature readings under occlusion. It read three fewer oblique views and one fewer readable occlusion-suite scene correctly than T8. The T8 failure analysis informed T8V.

## Synthetic tests

**All 252 five-die combinations.** The model read 252/252 tabletop sequences and 251/252 cup sequences correctly. One cup sequence produced no reading. All 126 negative sequences were rejected.

**Camera angle.** The tilt suite uses 60 arrangements at six elevations and nine perturbed frames per sequence. At 48°, 39° and 32°, the model read 60/60 correctly at each angle. At 26° and 21°, it read 59/60 each. At 17°, it read 45/60. Overall, 343 were correct, 17 had no reading and none froze on a wrong answer.

**Styles and sizes.** Of 504 new-style sequences, 419 were readable. The model read 406 correctly and abstained on 13. It accepted one of 85 negatives. Both breakdowns below describe the same set.

| Simulated style | Correct on readable scenes | False accepts on negatives |
|---|---:|---:|
| Glossy white | 76/78 | 0/16 |
| Matte white | 84/85 | 0/18 |
| Worn ivory | 81/83 | 0/18 |
| Milky resin | 88/91 | 0/14 |
| Diagonal two | 77/82 | 1/19 |

For 12, 14, 16 and 18 mm dice the correct counts were 103/107, 103/104, 106/109 and 94/99, respectively.

**Occlusion.** In a separate stress test, the model read 275/286 readable sequences correctly. With pips hidden behind the rim, it withheld a reading in 233/242 sequences. Nine triggered early and four of those also had wrong values. Extreme darkness, tight framing and glare remain challenging.

The [public smoke test](TRAINING.en.md) checks installation and single-frame inference. It read all ten positive images correctly and rejected four negatives. Historical evaluation requires additional renders and private footage. The 14 images cannot reproduce it.
