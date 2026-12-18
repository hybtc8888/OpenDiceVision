"""Reference implementation of the full-window check and aligned five-frame track."""

from .inference import Box


def consistent(old, now):
    pool = list(old)
    for a in now:
        for i, b in enumerate(pool):
            if (
                a.face == b.face
                and abs(a.x - b.x) < 0.19 * a.w
                and abs(a.y - b.y) < 0.19 * a.h
                and abs(a.w - b.w) < 0.22 * a.w
            ):
                pool.pop(i)
                break
        else:
            return False
    return not pool


def align(old, now):
    """Translate the old centres as a group before matching individual dice."""
    dx = sum(a.x - b.x for a, b in zip(now, old)) / 5
    dy = sum(a.y - b.y for a, b in zip(now, old)) / 5
    if (
        abs(dx) >= 0.19 * sum(a.w for a in now) / 5
        or abs(dy) >= 0.19 * sum(a.h for a in now) / 5
    ):
        return None
    pool = list(old)
    merged = []
    for a in now:
        picks = [
            i
            for i, b in enumerate(pool)
            if a.face == b.face
            and abs(a.w - b.w) < 0.22 * a.w
            and abs(a.x - b.x - dx) < 0.19 * a.w
            and abs(a.y - b.y - dy) < 0.19 * a.h
        ]
        if len(picks) != 1:
            return None
        b = pool.pop(picks[0])
        mass = a.score + b.score
        weight = a.score / mass
        merged.append(
            Box(
                a.face,
                *(
                    v * weight + u * (1 - weight)
                    for v, u in zip(a[1:5], (b.x + dx, b.y + dy, b.w, b.h))
                ),
                mass,
            )
        )
    return merged


class Window:
    def __init__(self):
        self.reset()

    def reset(self):
        self.dim = None
        self.anchors = []
        self.track = []
        self.count = 0

    def update(self, reading, adjusting=False):
        if adjusting or not reading.clear or len(reading.boxes) != 5:
            self.reset()
            return False
        if self.dim != reading.dim:
            self.reset()
        self.dim = reading.dim
        boxes = reading.boxes
        for i in range(len(self.anchors) - 1, -1, -1):
            if not consistent(self.anchors[i], boxes):
                self.anchors = self.anchors[i + 1 :]
                break
        self.anchors = (self.anchors + [boxes])[-5:]
        merged = align(self.track, boxes) if self.track else None
        self.track = merged or list(boxes)
        self.count = min(5, self.count + 1) if merged else 1
        return len(self.anchors) >= (5 if self.dim else 3) or self.count >= 5
