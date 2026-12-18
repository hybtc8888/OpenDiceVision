from torch import nn


def net():
    layers = []
    c = 1
    for w, s in [
        (16, 2),
        (24, 1),
        (32, 2),
        (40, 1),
        (48, 1),
        (48, 1),
        (64, 1),
        (64, 1),
        (48, 1),
        (32, 1),
    ]:
        layers.extend(
            (
                nn.Conv2d(c, w, 3, stride=s, padding=1, bias=False),
                nn.BatchNorm2d(w),
                nn.ReLU(),
            )
        )
        c = w
    last = nn.Conv2d(c, 11, 1)
    last.bias.data[0] = -3.0
    return nn.Sequential(*layers, last)
