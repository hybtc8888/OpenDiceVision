**简体中文** · [English](README.en.md)

# OpenDiceVision · 五骰顶面识别

**我们的目标是做世界上最好用的本地五骰识别工具。** T8V 已通过 iPhone 真人实测。模型在本地直接读出五颗骰子的点数，无需调用大模型或上传截图。PC 桌面实拍回放采用中心裁切，362 帧中有 **359 帧五颗全对**。

[非商用免费许可](LICENSE) · [商用请先联系作者取得授权](https://github.com/hybtc8888/OpenDiceVision/issues/new?template=commercial.yml) · [扑克牌识别 OpenPokerVision](https://github.com/hybtc8888/OpenPokerVision)

**T8V** 从手机画面中找出五颗骰子的顶面，逐颗读出 1 到 6 点。遇到侧面干扰、盅沿挡点或数量不对时，模型可以暂不报数。视频模式会等待连续画面相互印证。

我们用 **两段 iPhone 实拍和 13,104 张 Blender Cycles 仿真图**训练了一个只有 **167,227 个参数**的检测器。[模型权重](weights/t8v.pt)约 **0.69 MB**。这里开放训练、渲染、推理、评测代码和带标注的样图。

[试拍一段视频参与迭代](CONTRIBUTING.md) · [训练教程](docs/TRAINING.md) · [评测与局限](docs/RESULTS.md) · [移动端接口](docs/MOBILE.md)

## 我们的测试成绩

我们在 PC 上回放 iPhone 实拍录像，另用仿真序列测试斜拍和遮挡。桌面录像用于回归检查，盅内测试选用未参与训练的 5 个摆法。

| 测试项目 | 正确数 / 总数 | 正确率 |
|---|---:|---:|
| 桌面实拍回放 · 中心裁切，五颗全对 | 359 / 362 帧 | **99.17%** |
| 同一批画面 · 逐颗识别 | 1,799 / 1,810 颗 | **99.39%** |
| 同一批画面 · 二点识别 | 466 / 466 颗 | **100%** |
| 盅内实拍回放 · 固定起点，首次定格五颗全对 | 4 / 5 盅 | **80%** |
| 仿真斜拍 · 首次定格五颗全对 | 343 / 360 组 | **95.28%** |

桌面有 3 帧未读全，读满五颗的画面全部正确。盅内有 1 盅未定格。另有 242 组盅沿挡点的仿真测试，其中 9 组提前定格。[查看六个点数、角度、样式和失败案例](docs/RESULTS.md)

## 我们用了哪些骰子

同一套红蓝点白骰也有许多差别。我们在仿真里改变骰体颜色、粗糙度、透光感、圆角和点坑大小，还单独做了斜排二点，与直排二点一起训练。每行是一种样式，每列是一档尺寸。尺寸是场景设定，画面大小还受拍摄距离影响。

[![20 张训练图，亮面白骰、哑光白骰、磨旧象牙色、乳白树脂和斜排二点，分别为 12、14、16、18 毫米](docs/styles.png)](docs/GALLERY.md)

第二组把相机移到盅沿附近，变换骰盅位置和光源。最后一行里，即使能数出部分点数，也不该给出完整五骰结果。角度从桌面向上量，越小越贴近桌面。

[![12 张训练图，依次展示偏左、居中、偏右、低角度、四种灯光以及数量和遮挡难例](docs/scenes.png)](docs/GALLERY.md)

两张拼图全部取自训练集。[打开 71 张原图](docs/GALLERY.md)，可逐张查看 57 张训练样本、14 张独立留出的合成自测样本及标注。两段私人实拍及抽帧保留在本地。

## 先读一张图

在 Python 3.10 或更新版本的虚拟环境中运行。默认用 CPU，权重随仓库提供。

```bash
git clone https://github.com/hybtc8888/OpenDiceVision.git
cd OpenDiceVision
python -m pip install -r requirements.txt
python -m dicevision.predict examples/images/1120001.png
```

```json
{"faces": [2, 5, 3, 2, 6], "clear": true, "dim": false}
```

返回顺序按顶面中心从左到右排列。`faces: []` 表示未确认完整结果。加 `--boxes` 可查看候选框。用 `python -m dicevision.predict --video private/clip.mp4` 可读取视频中首次稳定的结果。

```bash
python -m dicevision.evaluate --data examples/test.jsonl
python -m dicevision.train --data examples/train.jsonl examples/test.jsonl --steps 3 --batch 4 --device cpu --out runs/demo
```

第二条命令仅跑三步，验证训练流程。它在新目录保存模型，不会改动 T8V。[如何从零训练、渲染更多数据或加入自己拍的视频](docs/TRAINING.md)。

## 我们怎么训练

1. **从实拍找问题。** 桌面和盅内视频展示了五骰紧贴、斜拍露出侧面、手持轻晃和揭盅过程。按同一局面的片段分组，避免相邻帧分散到训练和留出组。
2. **让三维场景提供标注。** 用投影计算顶面位置，向每个点坑发射多条射线判断可见性。确认被盅沿挡住点数的骰子用作负例，无法判断的区域不参与训练。
3. **检测每一颗顶面。** 卷积网络同时学习中心、点数和顶面框。两个尺度交叉核对，去重时分别使用顶面宽度和高度，减少斜拍时把前后两颗合成一颗的情况。
4. **只确认当前能看到的五颗。** 常规光照检查连续 3 帧，暗光检查 5 帧。另一条路径用 5 帧补偿整体位移。遮挡导致画面不可信时清空历史。

## 一起改进识别

**欢迎用你手边的骰子帮我们迭代。** 最有用的是拍下同一局面从斜角到俯拍的过程，让我们知道模型哪里看错了。新素材经同意、标注和复核后，可和既有数据一起做增量训练，再用独立场景检查是否退步。也欢迎提交标注、测试结果或代码改进。

[拍摄与投稿指南](CONTRIBUTING.md) · [提交实拍反馈](https://github.com/hybtc8888/OpenDiceVision/issues/new?template=video.yml) · [非商业免费使用许可](LICENSE)

## 许可范围

本版源码、自有权重及自有样例非商用免费。商用须[联系作者](https://github.com/hybtc8888/OpenDiceVision/issues/new?template=commercial.yml)并事先取得书面授权。[此前按 MIT 发布的版本](https://github.com/hybtc8888/OpenDiceVision/blob/6f4e2275c185beb976d71f69bcd76f8386b66389/LICENSE)仍按当时的许可使用，包括已按 MIT 提供的文件。
