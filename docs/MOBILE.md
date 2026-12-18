**简体中文** · [English](MOBILE.en.md) · [项目首页](../README.md)

# 移动端接口

本仓库提供 [CPU 权重](../weights/t8v.pt)、[网络定义](../dicevision/model.py)、[C++17 解码](../native/)和 [Swift 连续判定](../ios/)。接入方负责相机、方向、缩放、网络格式转换和推理。T8V 已通过 iPhone 真人实测。接入 Swift 示例时，建议在目标机型上核对取景裁切、对焦切换和定格时间。

```text
luma    float32  [1, 1, 320, 320]
field   float32  [1, 11, 80, 80]
SHA256  f1025aa8363e2e5b276c100c0d31e3319b1cec25465c104971a456ff5fd41bb9
```

1. 将正向画面中心裁成方形，缩放为连续的 640 × 640 BGRA8，每行 2560 字节。历史相册测试另用等比黑边。调用 `dice_luma`。若 `insufficient` 且 `high < 10`，送入空帧。其余光线不足的帧设置 `rescued = true` 和 `dim = true`。
2. 按 [Python 推理](../dicevision/inference.py)的顺序调用 `dice_scale`，先跑 256，根据中位框宽再跑 200 或 320，小目标可补跑 288。每次网络输入都是 320 方图，缩小后居中补浮点零。
3. 输出依次是中心分数、六个点数分数、水平与垂直偏移、宽与高除以 40。`dice_centers` 的三个步幅按浮点元素计，连续 NCHW 输出取 6400、80、1。每轮和合并输出各预留 12 个 `DiceBox`。用 `dice_agree` 合并，禁止强行截取五颗。原生框坐标是归一化左上角，Python 候选框坐标是中心。
4. 将两个 C++ 源文件加入目标，用 [Bridge.h](../ios/Bridge.h) 桥接。将每颗骰子的框、点数和置信度传入 `Spot`。每个分析帧调用一次 `T8Window.update`，包括空帧和对焦帧。`edge_low` 在框外各留 18% 对应边长的余量，补救帧每颗置信度至少 0.63。换盅、镜头、倍率或会话时重建窗口。相册单帧只检查 `clear`。

只编译原生源文件可用以下命令。该步骤不会生成 Core ML 模型。

```sh
c++ -std=c++17 -O2 -c native/TopFaces.cpp native/DiceHistory.cpp
```
