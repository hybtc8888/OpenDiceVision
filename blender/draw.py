"""Generate independent scene descriptions. Positions are in die widths, angle from table."""

from itertools import combinations_with_replacement
from math import cos, hypot, pi, radians, sin
from random import Random


def gap(a, b):
    def axes(z):
        t = radians(z)
        return ((cos(t), sin(t)), (-sin(t), cos(t)))

    all_axes = axes(a[2]) + axes(b[2])
    return max(
        abs((a[3] - b[3]) * x + (a[4] - b[4]) * y)
        - 0.5 * sum(abs(u * x + v * y) for u, v in all_axes)
        for x, y in all_axes
    )


def scatter(g, faces):
    pose = []
    for top in faces:
        front = g.choice([j for j in range(1, 7) if j not in (top, 7 - top)])
        best = None
        for _ in range(165):
            x = g.uniform(-1.95, 1.95)
            y = g.uniform(-1.48, 1.48)
            if x * x + y * y > 4.59:
                continue
            a = (top, front, g.uniform(-42, 42), x, y)
            d = min([gap(a, p) for p in pose] or [0.05])
            if d < 0.005:
                continue
            val = d * 0.55 + g.uniform(0.0, 0.27) + 0.088 * hypot(x, y)
            if not best or val < best[0]:
                best = val, a
        if not best:
            return None
        pose.append(best[1])
    return pose


def trial(index, base, poses):
    combo = list(combinations_with_replacement(range(1, 7), 5))
    g = Random(base + index)
    mix = Random(base)
    mix.shuffle(combo)
    group = index // 252
    cup = group % 2 == 0
    faces = list(combo[index % 252])
    if group >= 4:
        cup = g.random() < 0.66
        faces = (
            g.choices(range(1, 7), k=5)
            if index % 3
            else list(
                map(
                    int,
                    g.choice(
                        [
                            "22222",
                            "22336",
                            "22366",
                            "12236",
                            "44556",
                            "11111",
                            "33333",
                            "44444",
                            "55555",
                            "66666",
                        ]
                    ),
                )
            )
        )
    g.shuffle(faces)
    a = g.choice(["cup", "table", "crowd", "line", "twos"])
    ps = scatter(g, faces) if g.random() < 0.63 else None
    if ps is None:
        ps = []
        for top, (_, _, yaw, x, y) in zip(faces, poses[a]):
            front = g.choice([j for j in range(1, 7) if j not in (top, 7 - top)])
            ps.append((top, front, yaw, x, y))
    # Mix dice multiplicity and occlusion without injecting a fabricated five-die target.
    hard = (group >= 4 and index % 7 in (1, 3, 5)) or (base == 940000 and group >= 2)
    variation = (
        g.choice(["four", "six", "rim", "rim", "covered", "empty"]) if hard else "five"
    )
    if variation == "four":
        ps.pop(g.randrange(5))
    if variation == "six":
        f = g.randint(1, 6)
        ps.append(
            (f, g.choice([j for j in range(1, 7) if j not in (f, 7 - f)]), 0, 0, -2.94)
        )
    if variation in ["covered", "empty"]:
        ps = []
    if variation in ["covered", "rim"]:
        cup = True
    factor = g.uniform(1, 1.093)
    ps = [(t, f, w, x * factor, y * factor) for t, f, w, x, y in ps]
    kind = "cup" if cup else "table"
    side = g.choice("LCCR")
    el = round(g.triangular(32, 57, 44) if cup else g.triangular(35, 86, 59))
    mode = g.choice(["west", "east", "east", "west", "front", "night", "ambient"])
    lift = g.choices(
        ["open", "deep", "slit", "block"],
        [61, 11, 20, 8] if group >= 2 else [76, 9, 15, 0],
    )[0]
    if group < 2:
        lift = g.choice(["open", "open", "deep"])
    if variation == "rim":
        lift = "block"
    out = dict(
        seed=base + index,
        variation=variation,
        pose=ps,
        angle=el,
        side=side,
        mode=mode,
        lift=lift,
        kind=kind,
        roll=g.uniform(-8, 8),
        az=g.uniform(-15, 15),
        dist=g.uniform(10.7, 16.4),
        span=g.uniform(8.9, 11.25)
        if variation == "six"
        else g.uniform(7.9 if group < 2 else 6.38, 10.2 if cup else 12.15),
        dx=g.uniform(-0.44, 0.44) if group < 2 else g.uniform(-0.85, 0.85),
        dy=g.uniform(-0.55, 0.55),
        exposure=g.uniform(-0.25, 0.96),
        intensity=g.uniform(0.69, 1.31),
        wood=g.uniform(-0.55, 0.55),
        dof=g.uniform(0.24, 0.54),
        noise=g.random(),
        dx_cup=g.uniform(-0.3, 0.3),
        dy_cup=g.uniform(-0.45, 0.32),
    )
    # Close phone most often peers in diagonally. Reuse only the explicit angle-study layouts.
    out["close"] = False
    if group >= 2 and variation == "five" and g.random() < 0.35:
        out["close"] = True
        out["dist"] = g.uniform(7.3, 10.15)
        out["span"] = out["dist"] * g.uniform(0.773, 0.89)
        out["az"] = g.uniform(-20, 20)
        if g.random() < 0.71:
            out["angle"] = round(g.triangular(18, 34, 27))
        out["dx"] = g.uniform(-0.52, 0.52)
        out["dy"] = g.uniform(-0.35, 0.54)
        out["dof"] = g.uniform(0.29, 0.48)
    if base in (876000, 895000):
        # Broaden phone scale, table composition, lamp direction and rim height without changing the dice convention.
        if variation == "five" and not out["close"] and g.random() < 0.5:
            out["kind"] = "cup" if base == 895000 else "table"
            out["angle"] = round(
                g.triangular(32, 54, 43)
                if out["kind"] == "cup"
                else g.triangular(34, 88, 62)
            )
            sp = g.uniform(6.35, 9.4) if out["kind"] == "cup" else g.uniform(7.4, 14.4)
            out.update(
                span=sp,
                dist=sp * g.uniform(1.18, 1.68),
                dx=g.uniform(-1, 1),
                dy=g.uniform(-1, 1),
                az=g.uniform(-31, 31),
            )
        if base == 876000:
            out["wood"] = g.uniform(-pi, pi)
            out["dof"] = g.uniform(0.21, 0.62)
            out["roll"] = g.uniform(-13, 13)
        if base == 895000 and out["kind"] == "cup" and out["variation"] == "five":
            out["side"] = g.choice("LLCCRR")
            out["dx_cup"] = g.uniform(-0.49, 0.49)
            out["dy_cup"] = g.uniform(-0.51, 0.43)
        out.update(
            source_temp=g.choice(["cool", "warm", "neutral", "rose", "cyan"]),
            spread=g.uniform(0.38, 1.48),
            power=g.uniform(0.41, 1.7),
            spot_x=g.uniform(-3.4, 3.4),
            spot_y=g.uniform(-2, 1.4),
        )
    return out


def study(i, poses):
    # Every rig is replayed at identical horizontal bearing in a sequence of descending views.
    group, t = divmod(i, 6)
    out = trial(group, 987000, poses)
    out.update(
        close=True,
        dist=8.81,
        span=7.17,
        angle=[48, 39, 32, 26, 21, 17][t],
        dx=0.03,
        dy=0.02,
        az=0,
        side="LCR"[group % 3],
        lift="open",
        mode=["west", "front", "east", "ambient"][(group // 3) % 4],
        kind="cup",
        dx_cup=0.0,
        dy_cup=0.0,
        roll=0.7,
        exposure=0.35,
        dof=0.382,
        group=group,
    )
    return out
