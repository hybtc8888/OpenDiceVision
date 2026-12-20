[简体中文](CONTRIBUTING.md) · **English** · [Project home](README.en.md)

# Help improve recognition with a short video

[Submit a recording report or recognition error](https://github.com/hybtc8888/OpenDiceVision/issues/new?template=video.en.yml) · [中文表单](https://github.com/hybtc8888/OpenDiceVision/issues/new?template=video.yml)

A text report of the actual roll and the error is useful on its own. We especially welcome unfamiliar brands, sizes and materials. You can contribute without training a model.

## What to record

1. Film five dice on a table or inside a cup. For each layout, try 5–10 seconds. Move closer at your usual phone angle, pause, then move overhead so we can verify every top face. Keep the dice still throughout.
2. If convenient, try 5–10 rolls covering values 1–6, repeated values, tight clusters and separated dice. Try a cup on the left, center and right, side lighting, glare, lifting the cup slowly or briefly hiding pips behind the rim. Natural phone positions are most useful.
3. Include the phone model, dice style, timestamp, expected values and observed error. For example, “At 4 seconds the front left two reads as three. The overhead view at 7 seconds shows the two.” The overhead view helps review the layout. Label actual visibility in each frame.

## Only share what you want to make public

GitHub issues and attachments are public. Text-only reports are welcome. If you choose to share media, remove audio, location and device metadata. Check faces, reflections, screens and addresses. Only submit material you have the right to share. State whether you permit training, evaluation, release of derived weights and redistribution of recordings or frames. Reproduction-only reports are fine. We exclude footage without explicit training permission. Keep private clips out of Git.

## Optional local annotation

Put your clip in `private/`. This command samples about two frames per second and saves square images and a review manifest locally. Nothing is uploaded.

```bash
python -m dicevision.video private/session.mov --out private/cup01 --source cup --split train --group session01 --hz 2
```

Use `--source table` for tabletop clips. Keep one anonymous group ID per capture session. Reserve different sessions with `--split test`. Edit `labels.jsonl` following the [label format](docs/TRAINING.en.md). Set `reviewed` to `true` only after checking every die in that frame. Keep examples of failures and abstentions too.

## How contributions inform the next model

Maintainers review permissions, duplicates and visibility, then group footage by session. Eligible training examples can be mixed with previous samples to fine-tune the current weights. Independent sessions measure five-die accuracy, wrong readings, abstentions and early freezes. Submitting a report never starts training or changes published weights automatically.

Pull requests improving rendering, models, decoding, tests and bilingual documentation are welcome. Include steps to reproduce the change and before/after results on the same test set. Project code and project-owned examples in this version use the [Free Noncommercial License](LICENSE). [Contact the author](https://github.com/hybtc8888/OpenDiceVision/issues/new?template=commercial.yml) for prior written authorization for commercial use.
