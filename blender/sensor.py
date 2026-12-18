"""Native Cycles compositor. Diffuse highlights, finite image resolution and residual noise."""

import bpy
import numpy as np


def camera_pipeline(scene, size, seed):
    rand = np.random.default_rng(seed)

    def grain(s, c):
        h = (size + s - 1) // s
        return (
            rand.standard_normal((h, h, c), dtype=np.float32)
            .repeat(s, axis=0)
            .repeat(s, axis=1)[:size, :size]
        )

    pixels = np.empty((size, size, 4), dtype=np.float32)
    pixels[:, :, :3] = np.clip(
        0.5
        + 0.154 * grain(1, 1)
        + 0.092 * grain(2, 1)
        + 0.035 * grain(1, 3)
        + 0.039 * grain(3, 3),
        0,
        1,
    )
    pixels[:, :, 3] = 1
    residual = bpy.data.images.new(
        "Readout and residual chroma", width=size, height=size, alpha=True
    )
    residual.colorspace_settings.name = "Non-Color"
    residual.pixels.foreach_set(pixels.ravel())
    residual.update()
    residual.pack()
    scene.use_nodes = True
    tree = scene.node_tree

    def node(key, x, y):
        k = tree.nodes.new("CompositorNode" + key)
        k.location = (x, y)
        return k

    tree.nodes.clear()

    def mix(a, b, f, op, x, y):
        obj = node("MixRGB", x, y)
        obj.blend_type = op
        obj.inputs[0].default_value = f
        tree.links.new(a, obj.inputs[1])
        tree.links.new(b, obj.inputs[2])
        return obj.outputs[0]

    def blur(p, r, x, y):
        k = node("Blur", x, y)
        k.filter_type = "GAUSS"
        k.size_x = k.size_y = r
        tree.links.new(p, k.inputs[0])
        return k.outputs[0]

    base = node("RLayers", -730, 150).outputs["Image"]
    focused = blur(base, max(2, round(size / 475)), -490, 320)
    scatter = blur(base, round(size / 80), -490, -40)
    picture = mix(focused, scatter, 0.042, "MIX", -240, 320)
    texture = node("Image", -250, -180)
    texture.image = residual
    shot = mix(picture, texture.outputs[0], 0.119, "MULTIPLY", 45, 320)
    output = mix(shot, texture.outputs[0], 0.0033, "ADD", 295, 320)
    tree.links.new(output, node("Composite", 585, 310).inputs[0])
