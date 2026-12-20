**简体中文** · [English](CONTRIBUTING.en.md) · [项目首页](README.md)

# 用一段视频帮助改进识别

[提交拍摄记录或识别错误](https://github.com/hybtc8888/OpenDiceVision/issues/new?template=video.yml) · [English form](https://github.com/hybtc8888/OpenDiceVision/issues/new?template=video.en.yml)

只写下实际点数和读错的情况也很有用。欢迎拍不同品牌、尺寸和材质的骰子，特别是我们还没见过的样式。无需自己训练模型。

## 怎么拍

1. 用手机拍五颗骰子，桌面和骰盅内都可以。每个摆法拍约 5–10 秒，先从平时拿手机的角度靠近，停稳一下，再移到正上方，让每颗真实点数清晰可见。移动手机时保持骰子不动。
2. 有时间可换 5–10 个摆法，覆盖 1–6 点、相同点数、五颗紧贴和分散。试试盅偏左、居中、偏右，侧光、反光、缓慢揭盅或被盅沿短暂遮挡。自然使用角度更有参考价值。
3. 写下手机型号、骰子样式、时间点、真实点数和观察到的问题。例子可以写成「第 4 秒，前排左侧的二点读成三点，第 7 秒俯拍能看清」。同一摆法的俯拍方便复核，遮挡帧依然按实际可见性标注。

## 只发布你愿意公开的内容

GitHub Issue 和附件对所有人可见。可以只交文字记录。若自愿分享素材，请先去掉声音、定位和设备元数据，检查脸、镜面反射、屏幕、门牌等信息。仅提交有权分享的内容，说明是否允许用于训练、评测、发布衍生权重，以及原片或抽帧能否再分发。可以仅供复现问题，未明确授权的素材不入训练。不要把私人原片提交到 Git。

## 也可以在本地标注

把视频放在本地 `private/` 下。下面的命令每秒抽取约两帧，只保存正方形图和待审核清单，不上传文件。

```bash
python -m dicevision.video private/session.mov --out private/cup01 --source cup --split train --group session01 --hz 2
```

桌面用 `--source table`。同一批次保持同一匿名组号，单独留出新的拍摄批次用 `--split test`。编辑 `labels.jsonl`，依[标注格式](docs/TRAINING.md)逐颗核对。完成一帧再设 `reviewed` 为 `true`。保留看不清和模型失败的片段，避免只收集成功样本。

## 素材如何影响下一版

维护者先核对授权、重复场景和可见性，再按拍摄批次分组。可用于训练的部分与既有样本混合，从当前权重继续训练。独立留出的片段用于比较五颗全对、错误、未读和提前定格。提交不会自动触发训练或直接改变公开权重。

欢迎通过 Pull Request 改进渲染、模型、解码、测试和双语文档。请附上复现步骤及相同测试集的前后结果，本版代码及自有样例使用[非商业免费使用许可](LICENSE)，商用请先[联系作者取得授权](https://github.com/hybtc8888/OpenDiceVision/issues/new?template=commercial.yml)。
