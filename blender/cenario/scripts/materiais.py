import bpy, math
from pathlib import Path


def basic(name, color, rough=0.7, metal=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*color, 1)
    return m


def stone(name, folder):
    m = basic("M_" + name, (0.19, 0.17, 0.15))
    m.use_backface_culling = True
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")

    def img(key, pos):
        im = bpy.data.images.load(str(folder / (name + "_" + key + ".png")), check_existing=True)
        if key != "albedo":
            im.colorspace_settings.name = "Non-Color"
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = im
        t.location = pos
        return t.outputs["Color"]

    alb = img("albedo", (-650, 350))
    orm = img("orm", (-650, -50))
    normal = img("normal", (-650, -370))
    v = nt.nodes.new("ShaderNodeVertexColor")
    v.layer_name = "Minerais"
    v.location = (-650, 120)
    mult = nt.nodes.new("ShaderNodeMixRGB")
    mult.blend_type = "MULTIPLY"
    mult.inputs[0].default_value = 1
    mult.location = (-300, 320)
    L = nt.links.new
    L(alb, mult.inputs[1])
    L(v.outputs[0], mult.inputs[2])
    L(mult.outputs[0], b.inputs["Base Color"])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-300, -50)
    L(orm, sep.inputs[0])
    L(sep.outputs["Green"], b.inputs["Roughness"])
    L(sep.outputs["Blue"], b.inputs["Metallic"])
    # glTF exporter recognizes this group as the AO input of a packed ORM texture.
    group = bpy.data.node_groups.get("glTF Material Output")
    if not group:
        from io_scene_gltf2.blender.com.material_helpers import create_settings_group

        group = create_settings_group("glTF Material Output")
    go = nt.nodes.new("ShaderNodeGroup")
    go.node_tree = group
    go.location = (0, -400)
    L(sep.outputs["Red"], go.inputs["Occlusion"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.location = (-285, -260)
    L(normal, nm.inputs["Color"])
    L(nm.outputs[0], b.inputs["Normal"])
    return m


def preview_cosmos():
    m = basic("Estudo_da_abobada", (0.05, 0.05, 0.1))
    nt = m.node_tree
    nt.nodes.clear()
    new = nt.nodes.new
    L = nt.links.new

    def feed(x, v):
        if isinstance(v, bpy.types.NodeSocket):
            L(v, x)
        else:
            x.default_value = v

    def op(t, a, b=0):
        n = new("ShaderNodeMath")
        n.operation = t
        feed(n.inputs[0], a)
        feed(n.inputs[1], b)
        return n.outputs[0]

    tex = new("ShaderNodeTexCoord").outputs["Object"]
    mul = new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY"
    L(tex, mul.inputs[0])
    mul.inputs[1].default_value = (0.025, 0.014, 0.024)
    p = mul.outputs[0]

    def noise(scale, detail, dist=0, rough=0.63):
        n = new("ShaderNodeTexNoise")
        L(p, n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        n.inputs["Distortion"].default_value = dist
        return n.outputs["Fac"]

    large = noise(1.7, 6, 0.8)
    mid = noise(5, 6, 0.47)
    fine = noise(26, 4, 0.6)

    def ramp(v, stops):
        r = new("ShaderNodeValToRGB")
        cr = r.color_ramp
        for i, (pos, c) in enumerate(stops):
            e = cr.elements[i] if i < 2 else cr.elements.new(pos)
            e.position = pos
            e.color = (*c, 1)
        L(v, r.inputs[0])
        return r.outputs[0]

    xyz = new("ShaderNodeSeparateXYZ")
    L(p, xyz.inputs[0])
    axis = op("ADD", xyz.outputs[0], op("MULTIPLY", xyz.outputs[1], 0.38))
    band = op("ABSOLUTE", op("ADD", axis, op("MULTIPLY", op("SUBTRACT", large, 0.52), 2.6)))
    spine = op("MAXIMUM", 0, op("SUBTRACT", 1, op("MULTIPLY", band, 1.53)))
    density = op(
        "ADD",
        op("MULTIPLY", spine, 0.39),
        op("ADD", op("MULTIPLY", large, 0.48), op("MULTIPLY", mid, 0.27)),
    )
    fil = op(
        "POWER",
        op(
            "MAXIMUM",
            0,
            op("SUBTRACT", 1, op("MULTIPLY", op("ABSOLUTE", op("SUBTRACT", mid, 0.54)), 13)),
        ),
        2,
    )
    density = op("ADD", density, op("MULTIPLY", fil, 0.10))
    cloud = ramp(
        density,
        [
            (0, (0.004, 0.006, 0.014)),
            (0.31, (0.009, 0.016, 0.035)),
            (0.43, (0.023, 0.061, 0.083)),
            (0.51, (0.069, 0.099, 0.146)),
            (0.60, (0.134, 0.087, 0.199)),
            (0.68, (0.268, 0.143, 0.23)),
            (0.75, (0.43, 0.27, 0.255)),
            (0.83, (0.69, 0.50, 0.34)),
            (0.96, (1.3, 0.94, 0.57)),
        ],
    )
    v = new("ShaderNodeTexVoronoi")
    L(p, v.inputs["Vector"])
    v.inputs["Scale"].default_value = 108
    stars = op(
        "POWER", op("MAXIMUM", 0, op("SUBTRACT", 1, op("MULTIPLY", v.outputs["Distance"], 7))), 3
    )
    mix = new("ShaderNodeMixRGB")
    mix.blend_type = "ADD"
    feed(mix.inputs[0], op("MULTIPLY", stars, 4))
    feed(mix.inputs[1], cloud)
    mix.inputs[2].default_value = (1.35, 1.55, 2, 1)
    em = new("ShaderNodeEmission")
    L(mix.outputs[0], em.inputs[0])
    em.inputs[1].default_value = 1.15
    out = new("ShaderNodeOutputMaterial")
    L(em.outputs[0], out.inputs["Surface"])
    return m


def water_preview():
    m = basic("Estudo_do_espelho", (0.005, 0.014, 0.018), 0.105, 0.5)
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    new = nt.nodes.new
    L = nt.links.new
    co = new("ShaderNodeTexCoord")
    mp = new("ShaderNodeVectorMath")
    mp.operation = "MULTIPLY"
    L(co.outputs["Object"], mp.inputs[0])
    mp.inputs[1].default_value = (1.5, 0.33, 0.5)
    n = new("ShaderNodeTexNoise")
    L(mp.outputs[0], n.inputs["Vector"])
    n.inputs["Scale"].default_value = 1.9
    n.inputs["Detail"].default_value = 4
    bm = new("ShaderNodeBump")
    L(n.outputs["Fac"], bm.inputs["Height"])
    bm.inputs["Strength"].default_value = 0.2
    bm.inputs["Distance"].default_value = 0.032
    L(bm.outputs[0], b.inputs["Normal"])
    return m
