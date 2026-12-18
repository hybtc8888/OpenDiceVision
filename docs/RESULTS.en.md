[简体中文](RESULTS.md) · **English** · [Project home](../README.en.md)

# T8V results and limitations

These are historical offline PC replay results. A correct freeze requires all five values to be correct and visible at the first accepted reading. An early reading counts as a failure. All models here use the same tilted-view decoder and temporal window. Cells are counts. Lower is better on the last row.

| Scenario | T7 | T8 | T8V |
|---|---:|---:|---:|
| Correct at a fixed start, 5 held-out real cup layouts | 3 | 3 | 4 |
| Correct over 20 replays, 4 starts per layout | 18 | 18 | 19 |
| Correct over 360 simulated oblique views | 341 | 346 | 343 |
| Correct over 419 readable new-style scenes | 397 | 406 | 406 |
| Correct over 286 readable occlusion-suite scenes | 267 | 276 | 275 |
| False accepts over 242 rim-obscured scenes | 14 | 14 | 9 |

We chose T8V for fewer premature readings under occlusion. It read three fewer oblique views and one fewer readable occlusion-suite scene correctly than T8. The T8 failure analysis informed T8V. Fresh real-world validation is still needed.

## How much real evidence do we have?

- Just two iPhone recordings. The cup clip provided 13 development layouts and 5 layouts withheld from training within that same recording. Multiple replay starts do not create independent trials. At a fixed start four held-out layouts froze correctly and one remained unread.
- Tabletop footage was used for regression checks. With a center crop, 359/362 frames had five correct dice. Three were incomplete. Individual correct counts for values one through six were 385/389, 466/466, 295/297, 290/292, 195/197 and 168/169. With aspect-fit album padding, 385/394 frames were fully correct. A five became a six in three consecutive frames. Adjacent frames are highly correlated.
- New sizes and materials were explored primarily in simulation. Core ML conversion, live iPhone behavior and device latency remain unverified. Extreme darkness, tight cropping, glare and occlusion can still cause failures.

## Synthetic coverage

The tilt suite repeats 60 arrangements at six elevations with nine perturbed frames per sequence. At 48°, 39° and 32° the model read 60/60 correctly at each angle. At 26° and 21° it read 59/60 each. At 17° it read 45/60. Overall, 343 correct, 17 abstentions and zero wrong freezes.

Of 504 new-style sequences, 419 were readable. Of those, 406 were correct and 13 had no freeze. One of the remaining 85 negatives was accepted. In the separate occlusion suite, four of the nine early readings also had wrong values.

The [public smoke test](TRAINING.en.md) checks installation and single-frame inference. It read all ten positive images correctly and rejected four negatives. Historical evaluation requires additional renders and private footage. The 14 images cannot reproduce it.
