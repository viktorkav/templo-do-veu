"""Chama volumétrica de estudo. O jogo constrói o efeito a partir dos marcadores."""

import bpy


def chama():
    m = bpy.data.materials.new("Estudo_fogo_volumetrico")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    new = nt.nodes.new
    L = nt.links.new

    def feed(sock, x):
        if isinstance(x, bpy.types.NodeSocket):
            L(x, sock)
        else:
            sock.default_value = x

    def op(t, a, b=0):
        n = new("ShaderNodeMath")
        n.operation = t
        feed(n.inputs[0], a)
        feed(n.inputs[1], b)
        return n.outputs[0]

    p = new("ShaderNodeTexCoord").outputs["Generated"]
    s = new("ShaderNodeSeparateXYZ")
    L(p, s.inputs[0])
    x, y, z = s.outputs[:3]
    n = new("ShaderNodeVectorMath")
    n.operation = "MULTIPLY"
    L(p, n.inputs[0])
    n.inputs[1].default_value = (2.2, 2.2, 0.95)
    obj = new("ShaderNodeObjectInfo")
    tex = new("ShaderNodeTexNoise")
    tex.noise_dimensions = "4D"
    L(n.outputs[0], tex.inputs[0])
    feed(tex.inputs["W"], op("MULTIPLY", obj.outputs["Random"], 8))
    tex.inputs["Scale"].default_value = 3.3
    tex.inputs["Detail"].default_value = 3.8
    tex.inputs["Roughness"].default_value = 0.62
    xx = op("ADD", op("SUBTRACT", x, 0.5), op("MULTIPLY", op("SINE", op("MULTIPLY", z, 8)), 0.075))
    yy = op("SUBTRACT", y, 0.5)
    r = op("SQRT", op("ADD", op("MULTIPLY", xx, xx), op("MULTIPLY", yy, yy)))
    field = op("SUBTRACT", op("SUBTRACT", 0.625, op("MULTIPLY", r, 1.23)), op("MULTIPLY", z, 0.52))
    heat = op(
        "MAXIMUM",
        0,
        op(
            "SUBTRACT",
            op("ADD", field, op("MULTIPLY", op("SUBTRACT", tex.outputs["Fac"], 0.5), 1.53)),
            0.17,
        ),
    )
    heat = op("MULTIPLY", heat, op("MINIMUM", 1, op("MULTIPLY", z, 14)))
    ramp = new("ShaderNodeValToRGB")
    for i, (pos, col) in enumerate(
        [
            (0, (0.24, 0.007, 0.0008)),
            (0.12, (1, 0.093, 0.002)),
            (0.32, (1, 0.40, 0.037)),
            (0.60, (1, 0.79, 0.35)),
        ]
    ):
        e = ramp.color_ramp.elements[i] if i < 2 else ramp.color_ramp.elements.new(pos)
        e.position = pos
        e.color = (*col, 1)
    feed(ramp.inputs[0], heat)
    vol = new("ShaderNodeVolumePrincipled")
    vol.inputs["Density"].default_value = 0
    feed(vol.inputs["Emission Color"], ramp.outputs[0])
    feed(vol.inputs["Emission Strength"], op("MULTIPLY", op("POWER", heat, 1.55), 155))
    out = new("ShaderNodeOutputMaterial")
    L(vol.outputs[0], out.inputs["Volume"])
    return m
