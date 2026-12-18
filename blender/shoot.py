import json
import math
import os
import sys
import time
from math import cos, pi, radians, sin
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).parent))
from die import die_mesh, rotation
from materials import cup_paint, resin, walnut

args = sys.argv[sys.argv.index("--") + 1 :]
root = Path(args[0]).resolve()
root.mkdir(parents=True, exist_ok=True)
if any(root.iterdir()):
    raise ValueError("Choose an empty render directory")
size = 384
samples = int(args[3]) if len(args) > 3 else 7
shots = [
    "batch",
    str(int(args[2]) if len(args) > 2 else 1120000),
    "0",
    str(int(args[1])),
]
if not 0 < int(shots[-1]) <= 100000 or samples < 1:
    raise ValueError("Invalid count or samples")
bpy.ops.wm.read_factory_settings(use_empty=True)
cp = bpy.context.preferences.addons["cycles"].preferences
try:
    cp.compute_device_type = "OPTIX"
except (TypeError, ValueError):
    pass
cp.refresh_devices()
for dev in cp.devices:
    dev.use = dev.type == "OPTIX"
optix = any(d.use for d in cp.devices)
print(
    "Rendering on",
    [v.name for v in cp.devices if v.use] if optix else "CPU",
    flush=True,
)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "GPU" if optix else "CPU"
scene.cycles.samples = samples
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.018 if samples >= 96 else 0.045
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 9
scene.cycles.diffuse_bounces = 4
scene.cycles.glossy_bounces = 5
scene.cycles.sample_clamp_indirect = 9
scene.render.resolution_x = size
scene.render.resolution_y = size
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.color_depth = "8"
scene.render.use_file_extension = True
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - High Contrast"
scene.view_settings.exposure = 0.42
scene.cycles.filter_width = 2.60
from sensor import camera_pipeline

batch = shots[0] == "batch"
if batch:
    from styles8 import make_sets, trial

    base, start, count = map(int, shots[1:])
    shots = [f"view{i:05}" for i in range(start, start + count)]
    scene.render.use_persistent_data = True
    scene.render.image_settings.compression = 7
    scene.cycles.denoiser = "OPTIX" if optix else "OPENIMAGEDENOISE"
    scene.cycles.filter_width = 1.78 if base in (895000, 876000) else 1.61
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 2
    scene.cycles.use_adaptive_sampling = False
else:
    camera_pipeline(scene, size, 8765)
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 0.014
scene.world = bpy.data.worlds.new("Room")
scene.world.use_nodes = True
env = scene.world.node_tree.nodes.get("Background")
env.inputs[0].default_value = (0.86, 0.91, 1, 1)
env.inputs[1].default_value = 0.226


def place(name, data, p=(0, 0, 0)):
    ob = bpy.data.objects.new(name, data)
    scene.collection.objects.link(ob)
    ob.location = p
    return ob


def light(name, p, sz, power, col, aim=(0, 0, 0)):
    d = bpy.data.lights.new(name, "AREA")
    d.shape = "RECTANGLE"
    d.size, d.size_y = sz
    d.energy = power
    d.color = col
    o = place(name, d, p)
    o.rotation_euler = (Vector(aim) - o.location).to_track_quat("-Z", "Y").to_euler()
    return o


cam = place("Phone central square", bpy.data.cameras.new("Phone lens"))
scene.camera = cam
cam.data.sensor_width = 32
cam.data.clip_start = 0.01
cam.data.clip_end = 200
cam.data.dof.use_dof = True
cam.data.dof.aperture_fstop = 0.298
cam.data.dof.aperture_blades = 0


def frame(theta, dist, span, aim, roll):
    v = Vector((0, -sin(radians(theta)), cos(radians(theta))))
    cam.location = Vector(aim) + dist * v
    cam.rotation_euler = (
        v.to_track_quat("Z", "Y").to_matrix() @ Matrix.Rotation(radians(roll), 3, "Z")
    ).to_euler()
    cam.data.lens = 32 * dist / span
    cam.data.dof.focus_distance = dist + (aim[2] - 0.96) * v.z


key = light("Warm source", (-5.3, 5.9, 11.5), (5.1, 4.35), 2240, (0.909, 0.94, 1))
fill = light("Window", (4.5, -5.4, 6.8), (7, 4.2), 467, (0.634, 0.84, 1))
edge = light("Wall bounce", (-7, -1.3, 5.2), (2.5, 6), 172, (0.91, 0.95, 1))
glint = light("Strip", (3.4, 2.7, 8.1), (3.7, 0.32), 91, (1, 0.97, 0.90))
spill = light("Counter glint", (-1, -7, 1.47), (1.65, 0.53), 63, (1, 0.934, 0.82))
bpy.ops.mesh.primitive_plane_add(size=80)
table = bpy.context.object
table.name = "Wood"
table.data.materials.append(walnut())


def mkcup():
    R = 3.42
    H = 6.3
    K = 64
    pts = []
    faces = []
    tags = []

    def add(t, r, h):
        ang = t * 2 * pi / K
        pts.append((cos(ang) * r, sin(ang) * r, h))
        return len(pts) - 1

    def row(r, h):
        return [add(i, r, h) for i in range(K)]

    def link(a, b, k):
        for i in range(K):
            faces.append((a[i - 1], a[i], b[i], b[i - 1]))
            tags.append(k)

    inner = row(2.34, H - 0.15)
    p = inner
    # Filleted inside base, drawn inner sleeve, rolled rim.
    for r, h, k in [
        (2.5, H - 0.16, 1),
        (2.56, H - 0.21, 1),
        (2.58, H - 0.3, 1),
        (R - 0.227, 0.37, 1),
        (R - 0.202, 0.33, 1),
        (R - 0.201, 0.28, 1),
        (R - 0.197, 0.236, 1),
        (R - 0.191, 0.09, 1),
        (R - 0.188, 0.028, 1),
        (R - 0.153, 0.002, 2),
        (R - 0.105, 0.002, 2),
        (R - 0.078, 0.008, 2),
        (R - 0.036, 0.002, 2),
        (R - 0.012, 0.02, 2),
        (R, 0.063, 2),
        (R, 0.125, 0),
    ]:
        q = row(r, h)
        link(p, q, k)
        p = q

    def radius(h):
        return R - 0.116 * (h - 0.125)

    for j in range(6):
        h = 0.125 + j * 0.94
        h1 = h + 0.94
        q = row(radius(h1), h1)
        for i in range(0, K, 4):
            mid = add(i + 2, radius(h + 0.47) + 0.147, h + 0.47)
            ids = [p[(i + a) % K] for a in range(5)] + [
                q[(i + a) % K] for a in [4, 3, 2, 1, 0]
            ]
            for u in range(len(ids)):
                faces.append((ids[u - 1], ids[u], mid))
                tags.append(0)
        p = q
    cap = row(radius(H), H)
    link(p, cap, 0)
    faces.extend([tuple(cap), tuple(reversed(inner))])
    tags.extend([0, 1])
    mesh = bpy.data.meshes.new("Tapered hollow shaker")
    mesh.from_pydata(pts, [], faces)
    for mat in cup_paint():
        mesh.materials.append(mat)
    mesh.polygons.foreach_set("material_index", tags)
    mesh.polygons.foreach_set("use_smooth", [k != 0 for k in tags])
    mesh.update()
    o = place("Shaker", mesh)
    b = o.modifiers.new("Soft facets", "BEVEL")
    b.segments = 3
    b.width = 0.026
    b.limit_method = "ANGLE"
    b.angle_limit = 0.21
    return o


cup = mkcup()
body = resin()
styles = make_sets(resin, die_mesh, base)
geos = [styles[0]] * 3
dice = [place("Die " + str(i + 1), geos[i % 3][0]) for i in range(6)]
# top, front, yaw degrees, ground x/y in die widths
poses = {
    "table": [
        (3, 2, -12, -1.57, -0.60),
        (6, 3, -7, -0.32, -0.68),
        (4, 1, -9, 0.744, -0.82),
        (2, 6, 15, -0.63, 0.60),
        (1, 3, 3, 0.64, 0.41),
    ],
    "cup": [
        (2, 1, 9, -1.28, 0.602),
        (4, 6, 0, -0.146, 0.70),
        (1, 3, -13, 1.349, 0.28),
        (4, 2, 6, -0.91, -0.56),
        (6, 5, -27, 0.90, -1.05),
    ],
    "twos": [
        (2, 3, 10, -2.106, -0.157),
        (2, 1, 1, -1.02, 0.033),
        (2, 6, -1, 0, 0.053),
        (2, 4, -3, 1.024, -0.028),
        (2, 3, -12, 2.086, -0.266),
    ],
}
poses["crowd"] = [
    (5, 1, -9, -1.35, 0.53),
    (3, 6, 1, -0.21, 0.44),
    (2, 4, 2, 0.83, 0.55),
    (1, 3, 11, -0.68, -0.69),
    (6, 3, -13, 0.61, -0.665),
]
poses["line"] = [
    (3, 2, 8, -2.13, 0.16),
    (1, 3, -1, -1.04, 0.17),
    (5, 1, 1, 0, 0.12),
    (4, 6, 0, 1.035, 0.048),
    (2, 6, -8, 2.115, -0.072),
]
poses["bar"] = [
    (2, 1, 9, -1.28, 0.602),
    (3, 6, 0, -0.146, 0.70),
    (6, 3, -13, 1.349, 0.28),
    (5, 1, 6, -0.91, -0.56),
    (4, 2, -27, 0.90, -1.05),
]
bounce = light(
    "Amber light into opening",
    (0.8, -6.8, 0.42),
    (3.4, 1.12),
    0,
    (1, 0.703, 0.413),
    (0, 0.35, 3.13),
)


def aim_light(ob, loc, power, color, w, h, target=(0, 0, 0)):
    ob.location = loc
    ob.rotation_euler = (
        (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()
    )
    ob.data.energy = power
    ob.data.color = color
    ob.data.size = w
    ob.data.size_y = h


# <layout>-<shaker position L/C/R>-<downward angle from horizontal>-<illumination>[-<lift>]
def layout(label, c=None):
    s = (
        label.split("-")
        if c is None
        else [c["kind"], c["side"], str(c["angle"]), c["mode"], c["lift"]]
    )
    kind = s[0]
    inside = kind not in ("twos", "table")
    cup.hide_render = not inside
    cup.hide_viewport = not inside
    poses[label] = poses[kind] if c is None else c["pose"]
    env.inputs[1].default_value = 0.225
    scene.view_settings.exposure = 0.41
    bounce.data.energy = 0
    aim_light(key, (-5.3, 5.9, 11.5), 2080, (0.918, 0.94, 1), 6.1, 5.2)
    aim_light(fill, (4.5, -5.4, 6.8), 359, (0.731, 0.861, 1), 7, 4.2)
    aim_light(edge, (-7, -1.3, 5.2), 149, (0.91, 0.95, 1), 2.5, 6)
    aim_light(glint, (3.4, 2.7, 8.1), 106, (1, 0.97, 0.90), 3.2, 0.27)
    aim_light(spill, (-1.65, -6.5, 0.82), 36, (1, 0.934, 0.82), 0.98, 0.47)
    yaw = 0
    if inside:
        k = {"L": -1, "C": 0, "R": 1}[s[1]]
        el = float(s[2])
        mode = s[3]
        lift = s[4] if len(s) > 4 else "open"
        yaw = {"L": -7, "C": 0, "R": 8}[s[1]]
        angle = el + (10 if el >= 30 else 8)
        if lift == "slit":
            angle = el - 0.8
        if lift == "block":
            angle = el - 3.8
        if lift == "deep":
            angle += 10
        bank = 5 + k * 8.0 if el >= 30 else 2 + k * 7.5
        if lift in ("slit", "block"):
            bank = 3 * k
        turn = Matrix.Rotation(radians(yaw), 3, "Z")
        rot = (
            turn
            @ Matrix.Rotation(radians(bank), 3, "Y")
            @ Matrix.Rotation(radians(-angle), 3, "X")
            @ Matrix.Rotation(0.17, 3, "Z")
        )
        cup.rotation_euler = rot.to_euler()
        nz = rot[2][2]
        y = -0.704 if el >= 30 else -1.025
        if lift == "deep":
            y = -0.55
        z = math.sqrt(1 - nz * nz) * 3.42 + 0.085
        if lift in ("slit", "block"):
            z += 0.23 if lift == "slit" else 0.055
        cup.location = turn @ Vector((k * 1.03, y, z))
        dist = 11.85 if el >= 30 else 13.42
        span = 7.48 if el >= 30 else 6.94
        if kind == "line":
            span = 7.45
        frame(
            90 - el,
            dist,
            span,
            (-0.27 * k, 0, 0.7 if el >= 30 else 0.83),
            -0.87 + k * 1.17,
        )
        cam.location = turn @ cam.location
        cam.rotation_euler = (turn @ cam.rotation_euler.to_matrix()).to_euler()
        left = mode in ("west", "night")
        side = -1 if left else 1
        env.inputs[1].default_value = 0.156
        aim_light(key, (6.2 * side, 3.72, 8.3), 1610, (1, 0.683, 0.31), 3.6, 2.9)
        slope = math.tan(radians(max(13, min(60, angle + 3))))
        aim_light(
            fill,
            (side * 2.32, -8.4, 1 + 7.99 * slope),
            361 + 331 * slope * slope,
            (1, 0.951, 0.947),
            3.1,
            2.42,
            (0, -0.3, 1.1),
        )
        aim_light(edge, (7.5 * side, -2.1, 4.6), 118, (0.84, 0.889, 1), 3.7, 4.07)
        aim_light(spill, (-2.2 * side, -6.73, 1.5), 27, (0.76, 0.864, 1), 1.32, 0.79)
        aim_light(glint, (-4.2 * side, -6.1, 3.5), 53, (0.962, 0.982, 1), 2.2, 0.4)
        aim_light(
            bounce,
            (-1.7 * side, -6.7, 0.25),
            33,
            (1, 0.679, 0.395),
            3.4,
            1.2,
            (0, 1, 3.4),
        )
        if mode == "front":
            aim_light(key, (0.3, -6.4, 5.25), 545, (1, 0.935, 0.846), 3.6, 3.37)
            aim_light(fill, (-6.5, 3.11, 7.94), 1230, (1, 0.61, 0.237), 4.2, 3.0)
            edge.data.energy = 49
            spill.data.energy = 19
            bounce.data.energy = 55
        if mode == "night":
            aim_light(key, (-5.7, 4, 4.67), 183, (1, 0.332, 0.097), 2.6, 1.84)
            aim_light(fill, (4.8, -3.1, 2.37), 53, (0.185, 0.42, 1), 1.7, 3.9)
            aim_light(spill, (-3.6, -6.31, 4.24), 45, (0.984, 0.861, 0.712), 1.8, 1.2)
            edge.data.energy = 7
            glint.data.energy = 4
            bounce.data.energy = 9
            env.inputs[1].default_value = 0.023
    elif label == "twos":
        el = 42.5
        frame(90 - el, 12.3, 6.34, (0, 0.365, 0.75), 1.68)
    else:
        el = 47.5
        frame(90 - el, 12.7, 6.57, (-0.04, -0.06, 0.58), -2.2)
    table.rotation_euler.z = 0.034 if inside else -0.059
    if c is not None:
        el = c["angle"]
        yaw += c["az"]
        frame(90 - el, c["dist"], c["span"], (c["dx"], c["dy"], 0.73), c["roll"])
        az = Matrix.Rotation(radians(yaw), 3, "Z")
        cam.location = az @ cam.location
        cam.rotation_euler = (az @ cam.rotation_euler.to_matrix()).to_euler()
        cam.data.dof.aperture_fstop = c["dof"]
        table.rotation_euler.z = c["wood"]
        if inside:
            cup.location.x += c["dx_cup"]
            cup.location.y += c["dy_cup"]
            if c["variation"] == "rim":
                cup.rotation_euler = (0.0, 0, c["roll"])
                cup.location = (c["dx_cup"], 0.08, 1.0 + c["noise"] * 2.81)
        scene.cycles.seed = c["seed"]
        scene.view_settings.exposure = c["exposure"]
        key.data.energy *= c["intensity"]
        fill.data.energy *= 1.8 - c["intensity"] * 0.75
        if c["mode"] == "ambient":
            fill.data.energy *= 0.28
            edge.data.energy *= 0.66
            glint.data.energy *= 0.32
        if not inside and c["mode"] == "night":
            key.data.energy *= 0.086
            key.data.color = (1, 0.47, 0.204)
            fill.data.color = (0.24, 0.48, 1)
            fill.data.energy *= 0.166
            spill.data.energy *= 0.18
            glint.data.energy *= 0.19
            edge.data.energy *= 0.15
            env.inputs[1].default_value = 0.023
        if not inside and c["mode"] == "east":
            aim_light(key, (6.5, 4.2, 10.9), 1780, (1, 0.89, 0.702), 4.6, 3.8)
        if "spread" in c:
            palette = {
                "cool": (0.77, 0.842, 1),
                "warm": (1, 0.69, 0.34),
                "neutral": (0.96, 0.95, 1),
                "rose": (1, 0.237, 0.393),
                "cyan": (0.266, 0.62, 1),
            }
            key.data.energy *= c["power"]
            key.data.color = palette[c["source_temp"]]
            fill.data.size *= c["spread"]
            fill.data.size_y *= c["spread"]
            fill.location.x += c["spot_x"]
            fill.location.y += c["spot_y"]
            fill.rotation_euler = (
                (Vector((0, 0, 1)) - fill.location).to_track_quat("-Z", "Y").to_euler()
            )
            if c["mode"] == "ambient":
                spill.data.energy *= 0.34
                bounce.data.energy *= 0.46
        if c["variation"] == "covered":
            cup.rotation_euler = (0, 0, c["roll"])
            cup.location = (0, 0, 0)
    if inside:
        cup.location.z *= cup.scale.z
    for j, o in enumerate(dice):
        o.hide_render = o.hide_viewport = j >= len(poses[label])
    scene["view_elevation"] = el
    scene["azimuth"] = yaw
    used = []
    for i, (top, front, yaw, x, y) in enumerate(poses[label]):
        o = dice[i]
        o.location = (x, y, 0.5)
        o.rotation_euler = rotation(top, front, yaw).to_euler()
        a = radians(yaw)
        ax = (Vector((cos(a), sin(a))), Vector((-sin(a), cos(a))))
        for q, bx in used:
            delta = q - Vector((x, y))
            gap = max(
                abs(delta.dot(axis)) - 0.5 * sum(abs(axis.dot(j)) for j in (*ax, *bx))
                for axis in (*ax, *bx)
            )
            assert gap >= -0.0001, ("PAIR_OVERLAP", label, i, round(gap, 4))
        used.append((Vector((x, y)), ax))
    bpy.context.view_layer.update()
    if inside:
        # Intersection of the box with the half-space above the mouth must fit in a
        # conservative inner frustum. Check box corners and the clipped box edges.
        def contact():
            inv = cup.matrix_world.inverted()
            for ob in dice:
                if ob.hide_render:
                    continue
                W = inv @ ob.matrix_world
                vs = [
                    W @ Vector((i, j, z))
                    for i in (-0.5, 0.5)
                    for j in (-0.5, 0.5)
                    for z in (-0.5, 0.5)
                ]
                for n, p in enumerate(vs):
                    if p.z < -0.015:
                        continue
                    if math.hypot(p.x, p.y) > 3.165 - 0.12 * p.z:
                        return True
                    for bit in (1, 2, 4):
                        q = vs[n ^ bit]
                        if q.z >= -0.015:
                            continue
                        m = p.lerp(q, (p.z + 0.015) / (p.z - q.z))
                        if math.hypot(m.x, m.y) > 3.165:
                            return True
            return False

        move = 0
        while contact():
            cup.location.y += 0.071
            cup.location.z += 0.009
            move += 1
            assert move < 100
            bpy.context.view_layer.update()
        if move:
            print("CLEARANCE", label, round(move * 0.071, 3), flush=True)


def metadata(label):
    def xy(w):
        p = world_to_camera_view(scene, cam, w)
        return [round(p.x, 6), round(1 - p.y, 6)]

    deps = bpy.context.evaluated_depsgraph_get()
    rows = []
    for i, (top, front, yaw, x, y) in enumerate(poses[label]):
        obj = dice[i]
        W = obj.matrix_world
        ps = []
        for pt, radius in geos[i % 3][1][top]:
            v = W @ Vector(pt)

            def trace(point):
                d = point - cam.location
                hit, where, n, idx, other, _ = scene.ray_cast(
                    deps, cam.location, d.normalized(), distance=d.length + 0.38
                )
                if not hit:
                    return "miss"
                if other != obj:
                    return other.name
                return (
                    "pip"
                    if obj.data.polygons[idx].material_index > 0
                    and (where - v).length < 1.18 * radius
                    else "rim"
                )

            state = [trace(v)]
            for j in range(8):
                a = pi * j / 4
                state.append(trace(v + Vector((cos(a), sin(a), 0)) * (radius * 0.73)))
            # Project two local diameters for the foreshortened minor axis of a pit.
            dirs = []
            for dx, dy in [(radius, 0), (0, radius)]:
                dv = Vector((dx, dy, 0))
                u = xy(v + dv)
                w = xy(v - dv)
                dirs.append([a - b for a, b in zip(u, w)])
            aa, bb = dirs
            q = sum(a * a for a in aa + bb)
            det = aa[0] * bb[1] - aa[1] * bb[0]
            minor = math.sqrt(
                max(0, 0.5 * (q - math.sqrt(max(0, q * q - 4 * det * det))))
            )
            ps.append(
                dict(
                    xy=xy(v),
                    minor=round(minor, 7),
                    visible=state[0] == "pip",
                    center_hit=state[0],
                    hits=state.count("pip"),
                    cup=state.count("Shaker"),
                    dice=sum(t.startswith("Die ") for t in state),
                )
            )
        qs = []
        center = xy(Vector((x, y, 1)))
        mat = Matrix.Rotation(radians(yaw), 3, "Z")
        for u, v in [(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)]:
            qs.append(xy(mat @ Vector((u, v, 0)) + Vector((x, y, 1))))
        rows.append(
            dict(
                id=i + 1,
                top=top,
                front=front,
                yaw=yaw,
                center=center,
                corners=qs,
                pips=ps,
            )
        )
    return rows


def info(k):
    tmp = root / "progress.json.tmp"
    tmp.write_text(
        json.dumps(
            dict(
                stage="photo",
                phase="Cycles",
                completed_work=k,
                total=len(shots),
                work_unit="frames",
                effective_batch=1,
                device="OPTIX" if optix else "CPU",
                heartbeat=time.time(),
            )
        )
    )
    os.replace(tmp, root / "progress.json")


for j, label in enumerate(shots):
    cfg = trial(start + j, base, poses)
    geos = [styles[cfg["style"]]] * 3
    for ob in dice:
        ob.data = geos[0][0]
    scene.unit_settings.scale_length = cfg["mm"] / 1000
    cup.scale = (14.0 / cfg["mm"],) * 3
    layout(label, cfg)
    meta = metadata(label)
    print(
        "PIPS",
        label,
        [(r["top"], sum(v["visible"] for v in r["pips"])) for r in meta],
        flush=True,
    )
    (root / (label + ".json")).write_text(
        json.dumps(
            dict(
                dice=meta,
                config=cfg,
                angle=scene["view_elevation"],
                yaw=scene["azimuth"],
                cup_center=list(cup.location) if not cup.hide_render else None,
                camera=list(cam.location),
                matrix=[list(v) for v in cam.matrix_world],
                lens=cam.data.lens,
            )
        )
    )
    scene.render.filepath = str(root / (label + ".png"))
    bpy.ops.render.render(write_still=True)
    info(j + 1)
