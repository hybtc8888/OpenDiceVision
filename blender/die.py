"""One fused shell per die. Rounded cubic/spherical intersection with recessed enamel bowls."""

import math
import random
from functools import lru_cache
from math import atan2, cos, pi, radians, sin, sqrt

import bpy
from mathutils import Matrix, Vector

AXES = {
    3: (1, 0, 0),
    4: (-1, 0, 0),
    2: (0, 1, 0),
    5: (0, -1, 0),
    6: (0, 0, 1),
    1: (0, 0, -1),
}


def basis(f):
    n = Vector(AXES[f])
    u = Vector((1, 0, 0) if not n.x else (0, 1, 0))
    return u, n.cross(u), n


def rotation(top, front, z):
    assert top != front and top + front != 7
    up = Vector(AXES[top])
    rear = -Vector(AXES[front])
    right = rear.cross(up)
    return Matrix.Rotation(radians(z), 3, "Z") @ Matrix((right, rear, up))


def points(f, diag):
    if f == 1:
        return [(0.0, 0.0)]
    if f == 2 and diag:
        return [(-0.196, 0.196), (0.196, -0.196)]
    if f == 2:
        return [(0, y) for y in (-0.213, 0.213)]
    if f == 3:
        return [(-0.213, 0.213), (0.213, -0.213), (0, 0)]
    if f == 6:
        return [(x, y) for x in [-0.167, 0.167] for y in (-0.278, 0, 0.278)]
    return [(x, y) for x in [-0.212, 0.212] for y in [-0.212, 0.212]] + (
        [(0, 0)] if f == 5 else []
    )


def smax(x, y, k):
    return max(x, y) + max(k - abs(x - y), 0) ** 2 / (4 * k)


@lru_cache(maxsize=400000)
def radial(x, y, R, B):
    # Exact signed distance of a round-edge box, smoothly cut with a spherical stock.
    s = sqrt(x * x + y * y + 0.25)
    if max(abs(x), abs(y)) < 0.5 - B - 0.002 and s < R - 0.042:
        return 1.0
    lo = 0.64
    hi = 1.0
    for _ in range(20):
        t = (lo + hi) * 0.5
        h = 0.5 - B
        d = (
            sqrt(
                max(0, abs(x) * t - h) ** 2
                + max(0, abs(y) * t - h) ** 2
                + max(0, 0.5 * t - h) ** 2
            )
            - B
        )
        if smax(d, s * t - R, 0.040) > 0:
            hi = t
        else:
            lo = t
    return (lo + hi) * 0.5


def die_mesh(name, materials, seed, rad=0.689, bevel=0.071, pip=1.0, diag=False):
    rnd = random.Random(seed)
    vert = []
    poly = []
    material = []
    weld = {}
    truth = {}
    N = 72

    def add(p, merge=False):
        if merge:
            key = tuple(round(a, 6) for a in p)
            if key in weld:
                return weld[key]
            weld[key] = len(vert)
        vert.append(tuple(p))
        return len(vert) - 1

    def facet(idx, m=0):
        poly.append(tuple(idx))
        material.append(m)

    for f in range(1, 7):
        u, v, n = basis(f)

        def pos(x, y, h=0):
            return (u * x + v * y + n * 0.5) * radial(
                round(x, 8), round(y, 8), rad, bevel
            ) - n * h

        def at(i, j):
            if (i, j) not in grid:
                grid[i, j] = add(
                    pos(i / N - 0.5, j / N - 0.5), i in (0, N) or j in (0, N)
                )
            return grid[i, j]

        grid = {}
        holes = []
        cut = set()
        truth[f] = []
        for a, b in points(f, diag):
            r = (
                {1: 0.211, 2: 0.125, 3: 0.12, 4: 0.119, 5: 0.118, 6: 0.111}[f]
                * rnd.uniform(0.975, 1.017)
                * pip
            )
            x = a + rnd.uniform(-0.004, 0.004)
            y = b + rnd.uniform(-0.004, 0.004)
            k = {1: 17, 2: 12, 3: 10, 4: 11, 5: 10, 6: 9}[f]
            i0 = round((a + 0.5) * N) - k
            j0 = round((b + 0.5) * N) - k
            box = set()
            for i in range(i0, i0 + 2 * k):
                for j in range(j0, j0 + 2 * k):
                    tax = lambda a, b: abs(a - i0 - k) + abs(b - j0 - k)
                    val = tax(i + 0.5, j + 0.5)
                    if f in [3, 5] and val > 14:
                        continue
                    if f in [3, 5] and val == 14:
                        facet(
                            [
                                at(a, b)
                                for a, b in [
                                    (i, j),
                                    (i + 1, j),
                                    (i + 1, j + 1),
                                    (i, j + 1),
                                ]
                                if tax(a, b) >= 14
                            ]
                        )
                    box.add((i, j))
            assert not cut.intersection(box)
            cut |= box
            holes.append((x, y, r, i0, j0, 2 * k))
        for i in range(N):
            for j in range(N):
                if (i, j) not in cut:
                    facet((at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)))
        for x, y, r, i, j, d in holes:
            path = (
                [(i + t, j) for t in range(d)]
                + [(i + d, j + t) for t in range(d)]
                + [(i + d - t, j + d) for t in range(d)]
                + [(i, j + d - t) for t in range(d)]
            )
            if f in [3, 5]:

                def is_edge(a, b):
                    u = abs(a - d // 2)
                    v = abs(b - d // 2)
                    return u + v == 14 or (max(u, v) == d // 2 and u + v < 14)

                path = sorted(
                    [
                        (i + a, j + b)
                        for a in range(d + 1)
                        for b in range(d + 1)
                        if is_edge(a, b)
                    ],
                    key=lambda p: atan2(p[1] - j - d * 0.5, p[0] - i - d * 0.5),
                )
            prev = [at(*p) for p in path]
            angles = [atan2(b / N - 0.5 - y, a / N - 0.5 - x) for a, b in path]
            offset = rnd.random() * 6.283
            depth = r * rnd.uniform(0.307, 0.39)
            ink = 1 if f in [1, 4] else 2
            # Slightly wavy paint boundary, a fine rounded lip and a glossy concave core.
            rings = [
                (1.048, 0, 0),
                (1.018, 0, 0),
                (1.0, 0.010, 0),
                (0.979, 0.038, ink),
                (0.958, 0.079, ink),
            ]
            rings += [
                (a, 1 - a * a, ink)
                for a in [
                    0.93,
                    0.90,
                    0.86,
                    0.82,
                    0.78,
                    0.74,
                    0.70,
                    0.66,
                    0.62,
                    0.58,
                    0.54,
                    0.50,
                    0.46,
                    0.42,
                    0.38,
                    0.34,
                    0.30,
                    0.26,
                    0.22,
                    0.18,
                    0.14,
                    0.10,
                    0.06,
                ]
            ]
            # Stay clear of the nearest transition edge even at a bumped paint lip.
            for q, p in zip(path, path[1:] + path[:1]):
                a, b = q[0] / N - 0.5 - x, q[1] / N - 0.5 - y
                c, d0 = (p[0] - q[0]) / N, (p[1] - q[1]) / N
                r = min(r, (a * d0 - b * c) / math.hypot(c, d0) / 1.12)
            assert r > 0.078
            blemishes = [
                (
                    rnd.uniform(0, 2 * pi),
                    rnd.uniform(0.042, 0.109),
                    rnd.uniform(-0.103, 0.098),
                )
                for _ in range(rnd.randint(2, 6))
            ]
            for scale, amp, mat in rings:
                nxt = []
                for t in angles:
                    wear = sum(
                        p * math.exp(-((math.remainder(t - u, 2 * pi) / v) ** 2))
                        for u, v, p in blemishes
                    )
                    delta = (
                        0.013 * cos(3 * t + offset)
                        + 0.011 * sin(7 * t - offset)
                        + 0.009 * cos(19 * t - offset)
                        + wear
                    )
                    radius = r * (scale + min(0.059, max(-0.09, delta)) * scale**4)
                    nxt.append(
                        add(pos(x + cos(t) * radius, y + sin(t) * radius, amp * depth))
                    )
                for k in range(len(nxt)):
                    facet((prev[k - 1], prev[k], nxt[k], nxt[k - 1]), mat)
                prev = nxt
            center = pos(x, y, depth)
            truth[f].append((tuple(pos(x, y)), r))
            c = add(center)
            for k in range(len(prev)):
                facet((prev[k - 1], prev[k], c), ink)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vert, [], poly)
    for mat in materials:
        mesh.materials.append(mat)
    mesh.polygons.foreach_set("material_index", material)
    mesh.polygons.foreach_set("use_smooth", [True] * len(poly))
    mesh.update()
    from collections import Counter

    edges = Counter(
        (min(a, b), max(a, b))
        for face in poly
        for a, b in zip(face, face[1:] + face[:1])
    )
    assert set(edges.values()) == {2}
    assert len(vert) - len(edges) + len(poly) == 2
    assert not mesh.validate()
    print("closed shell", name, len(vert), len(poly), flush=True)
    return mesh, truth
