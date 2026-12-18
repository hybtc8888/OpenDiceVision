"""Matched white or ivory sets. Dimensions in millimetres with fixed 95.76 mm outer cup diameter."""

from random import Random

import draw

STYLES = [
    ("gloss_white", (0.923, 0.948, 0.965), 0.159, 0.48, 0.26, 0.716, 0.066, 1.0, False),
    (
        "matte_white",
        (0.857, 0.866, 0.839),
        0.532,
        0.03,
        0.26,
        0.701,
        0.083,
        0.95,
        False,
    ),
    ("worn_ivory", (0.800, 0.696, 0.532), 0.39, 0.07, 0.31, 0.680, 0.113, 0.91, False),
    ("milky_resin", (0.673, 0.805, 0.882), 0.28, 0.32, 0.78, 0.713, 0.078, 1.0, False),
    (
        "diagonal_two",
        (0.897, 0.882, 0.824),
        0.234,
        0.18,
        0.48,
        0.694,
        0.096,
        0.855,
        True,
    ),
]


def make_sets(resin, mesh, base):
    shapes = []
    for i, (name, col, rough, coat, sss, rad, bevel, pip, diag) in enumerate(STYLES):
        mats = resin()
        m = mats[0]
        m.name = name
        bs = m.node_tree.nodes.get("Principled BSDF")
        for k, v in [
            ("Base Color", (*col, 1)),
            ("Roughness", rough),
            ("Coat Weight", coat),
            ("Subsurface Weight", sss),
        ]:
            slot = bs.inputs[k]
            for link in list(slot.links):
                m.node_tree.links.remove(link)
            slot.default_value = v
        if i == 2:
            bs.inputs["Coat Roughness"].default_value = 0.51
        shapes.append(mesh(name, mats, base + 7000 + i, rad, bevel, pip, diag))
    return shapes


def trial(i, base, poses):
    g = Random(base + i + 40000)
    # Shuffle each set of all 252 combinations independently, including locked test.
    block = i // 252
    c = draw.trial(i % 252, base + 252 * block, poses)
    mm = g.choice([12, 14, 16, 18])
    style = g.randrange(len(STYLES))
    kind = "cup" if g.random() < 0.7 else "table"
    angle = g.choices(
        [g.randint(20, 25), g.randint(26, 34), g.randint(35, 48), g.randint(49, 62)],
        [19, 38, 31, 12],
    )[0]
    var = g.choices(
        ["five", "rim", "four", "six", "covered", "empty"], [81, 8, 4, 4, 2, 1]
    )[0]
    if var == "rim":
        kind = "cup"
        angle = g.randint(23, 46)
    if var == "covered":
        kind = "cup"
    if var == "six":
        kind = "table"
    # Dense front/back pairs with just enough clearance for their individual yaw.
    if g.random() < 0.49 or var == "six":
        pts = [
            (-1.07, 0.52),
            (0.02, 0.535),
            (1.108, 0.55),
            (-0.89, -0.563),
            (0.205, -0.55),
            (1.298, -0.533),
        ]
        if g.random() < 0.5:
            pts = [(-x, y) for x, y in pts]
        seq = c["pose"]
        if var == "six":
            t = g.randint(1, 6)
            seq.append(
                (t, g.choice([k for k in range(1, 7) if k not in (t, 7 - t)]), 0, 0, 0)
            )
        c["pose"] = [
            (u[0], u[1], g.uniform(-3.1, 3.1), x, y) for u, (x, y) in zip(seq, pts)
        ]
    if var == "four":
        c["pose"].pop(g.randrange(5))
    if var in ["covered", "empty"]:
        c["pose"] = []
    span = g.uniform(6.65, 9.75) * 14 / mm
    span = max(5.86, span)
    if var == "six":
        span = max(7.8, span)
    c.update(
        kind=kind,
        angle=angle,
        mode=g.choice(["west", "east", "front", "ambient"]),
        side=g.choice("LCR"),
        lift=(
            "block"
            if var == "rim"
            else g.choice(["deep", "open", "open", "slit", "open"])
        ),
        variation=var,
        span=span,
        dist=span * g.uniform(1.17, 1.53),
        close=angle <= 34,
        dx=g.uniform(-0.64, 0.64),
        dy=g.uniform(-0.38, 0.38),
        az=g.uniform(-12, 12),
        roll=g.uniform(-7, 7),
        dx_cup=g.uniform(-0.38, 0.38),
        dy_cup=g.uniform(-0.41, 0.37),
        wood=g.uniform(-3.1, 3.1),
        dof=g.uniform(0.25, 0.55),
        power=g.uniform(0.58, 1.72),
        spot_x=g.uniform(-3.5, 3.5),
        spot_y=g.uniform(-1.9, 1.85),
        spread=g.uniform(0.38, 1.42),
        source_temp=g.choice(["warm", "cool", "neutral", "neutral", "rose", "cyan"]),
        mm=mm,
        style=style,
        material=STYLES[style][0],
        group=i,
        partition="unassigned",
    )
    assert c["seed"] == base + i
    return c
