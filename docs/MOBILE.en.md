[简体中文](MOBILE.md) · **English** · [Project home](../README.en.md)

# Mobile interface

This repository provides a [CPU state dictionary](../weights/t8v.pt), [network](../dicevision/model.py), [C++17 decoder](../native/) and [Swift temporal adapter](../ios/). The host supplies camera capture, orientation, resizing, model conversion and inference. T8V has passed hands-on testing on an iPhone. When integrating the Swift example, check the camera crop, focus changes and time to a stable reading on your target device.

```text
luma    float32  [1, 1, 320, 320]
field   float32  [1, 11, 80, 80]
SHA256  f1025aa8363e2e5b276c100c0d31e3319b1cec25465c104971a456ff5fd41bb9
```

1. Take an upright center square and resize to contiguous 640 × 640 BGRA8 with 2560 bytes per row. Historical album tests used aspect-fit black padding. Call `dice_luma`. If `insufficient` and `high < 10`, send an empty frame. For remaining insufficient-light frames set both `rescued` and `dim` to true.
2. Follow the [Python reference](../dicevision/inference.py). Run `dice_scale` at 256, then 200 or 320 according to median box width. A small-target fallback may use 288. Each network input stays 320 square, centered with floating-point zero padding.
3. Output channels are center logit, six class logits, horizontal and vertical offsets, width and height divided by 40. Pass strides to `dice_centers` in float elements. Contiguous NCHW uses 6400, 80 and 1. Allocate 12 `DiceBox` slots for each pass and the merged output. Merge with `dice_agree`. Never truncate detections to five. Native boxes use normalized upper-left origins. Python candidates use centers.
4. Compile both C++ files into the target and import [Bridge.h](../ios/Bridge.h). Pass each rectangle, face value and confidence to `Spot`. Call `T8Window.update` once for every analyzed frame including empty and focusing frames. The `edge_low` rule requires extra margins of 18% of box width and height. Rescued frames require at least 0.63 confidence per die. Recreate the window when changing rolls, cameras, zoom or sessions. For a still image, check only `clear`.

To compile the native source files separately, run the command below. Model conversion remains a separate step.

```sh
c++ -std=c++17 -O2 -c native/TopFaces.cpp native/DiceHistory.cpp
```
