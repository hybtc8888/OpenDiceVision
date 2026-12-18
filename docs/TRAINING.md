**简体中文** · [English](TRAINING.en.md) · [项目首页](../README.md)

# 训练与数据格式

按[首页](../README.md)安装依赖。在仓库根目录运行。验证环境使用 Python 3.13、PyTorch 2.13、NumPy 2.5、OpenCV 5.1 和 Blender 4.5 LTS。只有生成仿真图需要 Blender。GPU 训练需可用的 CUDA 版 PyTorch，支持 BF16 时默认启用，可用 `--fp32` 切换。

## 1. 自测

```bash
python -m unittest discover -s tests -v
python -m dicevision.evaluate --data examples/test.jsonl
```

自测使用 14 张合成图。按中心距离做一对一匹配，距离不超过标注宽度的 35% 且五颗点数全部正确才计入 `correct`。另记错读 `wrong`、未读 `miss`、负例误报 `false_accept` 和正确拒识 `rejected`。这是单帧测试，不能衡量提前定格。

## 2. 生成带标注的新画面

```bash
blender -b --factory-startup --python-exit-code 11 --python blender/shoot.py -- data/rendered 4 1300200 7
python -m dicevision.prepare data/rendered --split train
```

命令依次指定新目录、张数、起始种子和每像素采样数。Blender 可执行文件需要在 PATH 中，也可填本机完整路径。支持 OptiX，缺少时走 CPU。每张图生成 PNG 和投影数据，第二步写入 `labels.jsonl`。已有文件不会覆盖。另建测试批时用不重叠的种子区间和 `--split test`。

[场景参数](../blender/styles8.py)控制骰子样式、尺寸、光线和机位。[几何脚本](../blender/die.py)生成凹点与圆角。每个点坑投射 9 条射线，要求至少 6 条命中并检查遮挡、边界与局部对比度。已知的盅沿挡点作为负例，其余不确定区域屏蔽。摄影视角以桌面为 0°。同一随机种子在不同硬件上可能有渲染差异。

## 3. 加入实拍

参照[拍摄指南](../CONTRIBUTING.md)抽帧并人工核对。一行 JSON 对应一张图，`image` 相对于清单目录。下例仅示范一颗可读、一颗无法确定的情形。

```json
{"image":"frame0000012.png","group":"roll07","source":"cup","split":"train","reviewed":true,"labels":[[2,152,254,85,43,"visible"],[0,263,255,86,44,"ignore"]]}
```

- 每颗写作 `[点数, 中心横坐标, 中心纵坐标, 宽, 高, 状态]`。按中心裁正方形再缩放到 640 × 640 的坐标标注，原点在左上角。只框顶面。对旋转顶面，仿真标注以相邻两条边在各轴投影的平方和开方估计宽高。每帧最多 7 颗。
- `visible` 需要能确认 1–6 点。`blocked` 表示已确认盅沿遮点，中心按负例处理。`ignore` 屏蔽不确定区域，未知点数可填 0。不要从侧面反推被挡住的数值。`reviewed: true` 加空列表只用于确认没有可标目标的画面。
- `source` 可选 `synthetic`、`table`、`cup`。新实拍按拍摄批次分 `group`，同一段连拍和同一摆法只进一个分区。程序会检查组号和相同文件内容跨区的情况。近似帧和重复摆法仍需人工检查。未审核的行会跳过。

## 4. 从零训练或累加训练

下面第一条用上一步渲染结果从零跑通流程。第二条独立从 T8V 开始，需先准备已复核的实拍清单和 CUDA 环境。第三条检查新权重。示例步数仅供调试。

```bash
python -m dicevision.train --scratch --data examples/train.jsonl data/rendered/labels.jsonl --steps 3 --batch 4 --device cpu --out runs/scratch
python -m dicevision.train --data examples/train.jsonl private/cup01/labels.jsonl examples/test.jsonl --steps 100 --batch 8 --device cuda --out runs/round1
python -m dicevision.evaluate --weights runs/round1/model.pt --data examples/test.jsonl
```

默认载入 `weights/t8v.pt`。下一轮用 `--init runs/round1/model.pt`，将新旧清单一起提供给 `--data`，换新输出目录。每轮重新创建优化器。只有 `train` 行参与更新，`test` 行用于检查数据划分，评测另跑。训练会保存 `training.json`、每 300 步的中间权重和最终 `model.pt`。把新旧模型同时放到相同的独立实拍测试集上比较，分别记录正确、错读、拒识和提前定格。

## T8V 的原始训练条件

T7 从新版仿真和实拍数据训练。T8V 以 T7 为起点，使用 10,584 张既有新版渲染和 2,520 张新增训练图，并混入两段 iPhone 视频的训练部分。新增批还有 504 张只做评测。按射线确认的 5,779 颗盅沿遮点骰子用作检测负例，不监督其点数。

RTX 4090 上使用 AdamW、BF16、随机种子 98201、峰值学习率 0.000081、固定 1,200 步。每批 64 张中有 36 张仿真、12 张实拍桌面、16 张实拍盅内。原训练对新增渲染双倍采样。公开版按来源分配、在各来源内按组抽样，缺少来源时重新分配比例。保留了原网络与中心、分类、框回归损失，简化了数据调度。受私有视频、完整数据和起始权重限制，公开样例用于跑通方法和继续训练，无法逐位复原历史权重。
