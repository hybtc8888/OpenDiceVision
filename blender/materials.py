import bpy


def cm(c):
    return (*c, 1.0) if len(c) == 3 else c


class Surface:
    def __init__(self, name, color, rough, metal=0, ior=1.49):
        self.mat = bpy.data.materials.new(name)
        self.mat.diffuse_color = cm(color)
        self.mat.use_nodes = True
        tree = self.mat.node_tree
        self.nodes = tree.nodes
        self.links = tree.links
        self.bs = self.nodes.get("Principled BSDF")
        self.bs.location = (220, 40)
        self.nodes.get("Material Output").location = (550, 40)
        self.set("Base Color", cm(color))
        self.set("Roughness", rough)
        self.set("Metallic", metal)
        self.set("IOR", ior)
        self.coord = self.node("TexCoord", -1640, 100).outputs["Object"]

    def node(self, key, x, y):
        o = self.nodes.new("ShaderNode" + key)
        o.location = (x, y)
        return o

    def put(self, ref, val):
        if isinstance(val, bpy.types.NodeSocket):
            self.links.new(val, ref)
        else:
            ref.default_value = val

    def set(self, k, v):
        self.put(self.bs.inputs[k], v)

    def noise(self, scale, detail=3, xyz=None, dist=0.0, xy=(-1020, 0), rough=0.57):
        o = self.node("TexNoise", *xy)
        self.put(o.inputs["Vector"], xyz if xyz is not None else self.coord)
        for k, v in [
            ("Scale", scale),
            ("Detail", detail),
            ("Roughness", rough),
            ("Distortion", dist),
        ]:
            o.inputs[k].default_value = v
        return o.outputs[0]

    def vector(self, v, factor, op="MULTIPLY", xy=(-1300, 0)):
        o = self.node("VectorMath", *xy)
        o.operation = op
        self.put(o.inputs[0], v)
        self.put(o.inputs[1], factor)
        return o.outputs[0]

    def ramp(self, val, stops, xy=(-640, 80)):
        o = self.node("ValToRGB", *xy)
        self.put(o.inputs["Fac"], val)
        r = o.color_ramp
        for i, (pos, c) in enumerate(stops):
            slot = r.elements[i] if i < 2 else r.elements.new(pos)
            slot.position = pos
            slot.color = cm(c)
        return o.outputs[0]

    def mix(self, a, b, fac, mode="MIX", xy=(-280, 0)):
        o = self.node("MixRGB", *xy)
        o.blend_type = mode
        for i, s in enumerate([fac, a, b]):
            self.put(o.inputs[i], s)
        return o.outputs[0]

    def bump(self, height, strength, dist, xy=(-140, -340)):
        o = self.node("Bump", *xy)
        self.put(o.inputs["Height"], height)
        o.inputs["Strength"].default_value = strength
        o.inputs["Distance"].default_value = dist
        self.set("Normal", o.outputs[0])


def resin():
    s = Surface("Tumbled ivory resin", (0.788, 0.886, 0.873), 0.284)
    s.set("Subsurface Weight", 0.68)
    s.set("Subsurface Radius", (1, 0.82, 0.6))
    s.set("Subsurface Scale", 0.123)
    s.set("Coat Weight", 0.17)
    s.set("Coat Roughness", 0.235)
    var = s.noise(12, 4, dist=0.12, xy=(-980, 405))
    s.set(
        "Roughness",
        s.ramp(var, [(0.27, (0.216,) * 3), (0.74, (0.47,) * 3)], (-560, 385)),
    )
    mic = s.noise(122, 2, dist=0.06)
    s.bump(mic, 0.12, 0.00155)
    mats = [s.mat]
    for name, color in [
        ("Vermilion enamel", (0.597, 0.009, 0.005)),
        ("Ultramarine enamel", (0.004, 0.025, 0.312)),
    ]:
        s = Surface(name, color, 0.271, ior=1.44)
        s.set("Coat Weight", 0.102)
        s.set("Coat Roughness", 0.187)
        mottled = s.noise(21, 4, dist=0.08, xy=(-1030, 435))
        s.set(
            "Base Color",
            s.ramp(
                mottled,
                [
                    (0.25, tuple(x * 0.62 for x in color)),
                    (0.71, tuple(x * 1.18 for x in color)),
                ],
                (-590, 403),
            ),
        )
        s.bump(s.noise(39, 3), 0.19, 0.0034)
        mats.append(s.mat)
    return mats


def walnut():
    s = Surface("Satin walnut", (0.3, 0.2, 0.12), 0.43)
    coords = s.coord
    w = s.noise(0.157, 3, dist=0.32, xy=(-1460, 700))
    bend = s.vector(w, (0.4, 0.71, 0.2), xy=(-1250, 690))
    xy = s.vector(coords, bend, "ADD", (-1020, 630))

    def grain(freq, y):
        v = s.vector(xy, freq, xy=(-825, y))
        return s.noise(1.0, 3, v, 0.087, xy=(-625, y))

    grain1 = grain((0.21, 1.7, 0.74), 740)
    grain2 = grain((1.48, 14, 6), 315)
    col = s.ramp(
        grain1,
        [
            (0.23, (0.115, 0.079, 0.045)),
            (0.51, (0.179, 0.125, 0.077)),
            (0.76, (0.227, 0.17, 0.104)),
        ],
        (-390, 745),
    )
    fiber = s.ramp(
        grain2,
        [
            (0.19, (0.1, 0.068, 0.033)),
            (0.37, (0.36, 0.325, 0.28)),
            (0.53, (0.93, 0.90, 0.86)),
            (0.80, (1.11, 1.09, 1.02)),
        ],
        (-390, 410),
    )
    s.set("Base Color", s.mix(col, fiber, 0.64, "MULTIPLY", (-65, 650)))
    speck = s.noise(69, 2, xy=(-815, -300))
    s.bump(s.mix(speck, fiber, 0.46, "MIX", (-387, -195)), 0.51, 0.009)
    s.set(
        "Roughness",
        s.ramp(speck, [(0.25, (0.273,) * 3), (0.74, (0.47,) * 3)], (-336, 64)),
    )
    return s.mat


def cup_paint():
    s = Surface("Pressed brass", (0.689, 0.378, 0.039), 0.27, 0.86)
    s.set("Coat Weight", 0.21)
    s.set("Coat Roughness", 0.15)
    s.bump(s.noise(18, 4), 0.245, 0.0092)
    patina = s.noise(4.7, 4, dist=0.69, xy=(-1040, 515))
    s.set(
        "Roughness",
        s.ramp(patina, [(0.345, (0.172,) * 3), (0.67, (0.395,) * 3)], (-711, 464)),
    )
    g = Surface("Moulded caramel-coloured liner", (0.48, 0.191, 0.044), 0.56)
    pat = g.noise(1.7, 4, dist=0.36, xy=(-1010, 530))
    g.set(
        "Base Color",
        g.ramp(
            pat,
            [(0.236, (0.196, 0.062, 0.008)), (0.71, (0.303, 0.104, 0.019))],
            (-620, 480),
        ),
    )
    g.bump(g.noise(116, 3), 0.248, 0.0018)
    lip = Surface("Worn lip", (0.361, 0.23, 0.11), 0.38, 0.47)
    wear = lip.noise(9.6, 3, dist=0.34, xy=(-1040, 552))
    lip.set(
        "Base Color",
        lip.ramp(
            wear,
            [
                (0.3, (0.13, 0.058, 0.017)),
                (0.495, (0.337, 0.17, 0.064)),
                (0.605, (0.692, 0.431, 0.128)),
                (0.66, (0.558, 0.45, 0.31)),
            ],
            (-690, 516),
        ),
    )
    lip.bump(lip.noise(33, 3), 0.46, 0.0058)
    return s.mat, g.mat, lip.mat
