"""Congela a pose de um personagem entregue em jogo/assets, apenas no estudo de escala."""

import bpy
from mathutils import Vector, Matrix
from pedraria import object_in


def freeze(path, label, pose, col, height=None):
    if not path.is_file():
        return False
    scene = bpy.context.scene
    before = set(bpy.data.objects)
    actions = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(path))
    imported = set(bpy.data.objects) - before
    rigs = [o for o in imported if o.type == "ARMATURE"]
    root_meshes = [
        o
        for o in imported
        if o.type == "MESH"
        and o.visible_get()
        and not o.hide_render
        and o.data.materials
        and not o.name.endswith("colonly")
    ]
    if not root_meshes:
        raise RuntimeError("GLB sem corpo visível: " + str(path))
    for rig in rigs:
        ad = rig.animation_data
        if not ad:
            continue
        act = next((a for a in (set(bpy.data.actions) - actions) if a.name.split(".")[0] == pose), None)
        if act:
            for tr in ad.nla_tracks:
                tr.mute = True
            ad.action = act
            if act.slots:
                ad.action_slot = act.slots[0]
    scene.frame_set(6)
    deps = bpy.context.evaluated_depsgraph_get()
    old = bpy.data.objects[label]
    loc = old.location.copy()
    rot = old.rotation_euler.copy()
    bpy.data.objects.remove(old, do_unlink=True)
    root = object_in(label, None, col)
    root.empty_display_type = "PLAIN_AXES"
    pieces = []
    for source in root_meshes:
        ev = source.evaluated_get(deps)
        mesh = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=deps)
        mesh.transform(ev.matrix_world)
        ob = object_in("Estudo_real_" + source.name, mesh, col)
        ob.parent = root
        pieces.append(ob)
    # Anchor the sole to the tread and keep the contracted 1.80 m reference height.
    pts = [v.co for ob in pieces for v in ob.data.vertices]
    lo = min(p.z for p in pts)
    hi = max(p.z for p in pts)
    for ob in pieces:
        ob.location.z = -lo
    if height:
        root.scale = (height / (hi - lo),) * 3
    root.location = loc
    root.rotation_euler = rot
    for ob in imported:
        if ob.name in bpy.data.objects:
            bpy.data.objects.remove(ob, do_unlink=True)
    for act in set(bpy.data.actions) - actions:
        if not act.users:
            bpy.data.actions.remove(act)
    print("FIGURANTE", path.name, pose, len(pieces), "malhas", round(hi - lo, 4), "m", flush=True)
    return True


def link_delivered_props(folder, markers, preview):
    """Prop GLBs are outside the architecture package. Share one collection per delivered asset."""
    from pedraria import collection

    target = None
    for name in sorted({p["nome"] for p in markers}):
        path = folder / (name + ".glb")
        if not path.is_file():
            continue
        if target is None:
            target = collection("Peças Tripo · estudo montado")
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(path))
        children = set(bpy.data.objects) - before
        source = bpy.data.collections.new("Fonte Tripo · " + name)
        for ob in children:
            if ob.name.lower().endswith(("-colonly", "_colonly")):
                ob.hide_render = True
            for owner in list(ob.users_collection):
                owner.objects.unlink(ob)
            source.objects.link(ob)
        for marker in (p for p in markers if p["nome"] == name):
            tag = marker["encaixe"]
            empty = bpy.data.objects[tag]
            proxy = preview.objects.get("Estudo_" + tag[5:])
            if proxy:
                bpy.data.objects.remove(proxy, do_unlink=True)
            inst = object_in("Tripo_" + tag[5:], None, target)
            inst.instance_type = "COLLECTION"
            inst.instance_collection = source
            inst.location = empty.location
            inst.rotation_euler = empty.rotation_euler
            inst.scale = empty.scale
        print("PEÇA_ENTREGUE", name, flush=True)
