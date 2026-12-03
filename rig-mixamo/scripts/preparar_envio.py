"""Gera as malhas de envio ao rig automático do Mixamo: herói (sem capa, espada e frasco) e chefe
(corpo + mãos, sem espada, correntes e cendal, reduzido a ~1,8 m). Pose de repouso, sem esqueleto.
Uso: blender -b -P preparar_envio.py"""
import bpy, bmesh, json
from pathlib import Path
from mathutils import Vector, Matrix
R = Path(__file__).resolve().parents[2]
OUT = R / 'rig-mixamo/envio'

def rest_mesh(obj, arm):
    """Cópia da malha avaliada com o esqueleto em repouso, em coordenadas de mundo."""
    arm.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    me.transform(obj.matrix_world)
    return me

def build(tag, glb, keep, drop_groups=(), target_height=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(R / glb))
    scene = bpy.context.scene
    arm = next(o for o in scene.objects if o.type == 'ARMATURE')
    if arm.animation_data: arm.animation_data.action = None
    parts = []
    for name in keep:
        o = scene.objects[name]
        me = rest_mesh(o, arm)
        n = bpy.data.objects.new(tag + '_' + name, me); scene.collection.objects.link(n)
        # remove vértices dominados pelos grupos indesejados (capa)
        if drop_groups:
            idx = {g.index for g in o.vertex_groups if g.name.startswith(drop_groups)}
            bm = bmesh.new(); bm.from_mesh(me)
            dl = bm.verts.layers.deform.verify()
            kill = [v for v in bm.verts if sum(w for g, w in v[dl].items() if g in idx) >= 0.5]
            bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(me); bm.free()
        parts.append(n)
    for o in list(scene.objects):
        if o not in parts: bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1: bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = tag
    obj.vertex_groups.clear()
    zs = [v.co.z for v in obj.data.vertices]; xs = [v.co.x for v in obj.data.vertices]; ys = [v.co.y for v in obj.data.vertices]
    info = {'verts': len(obj.data.vertices), 'bbox_antes': [min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)]}
    s = 1.0
    if target_height:
        s = target_height / (max(zs) - min(zs))
        obj.data.transform(Matrix.Scale(s, 4))
    info['escala_de_envio'] = s
    zs = [v.co.z for v in obj.data.vertices]
    obj.data.transform(Matrix.Translation((0, 0, -min(zs))))
    info['altura_envio'] = max(zs) - min(zs)
    bpy.ops.export_scene.fbx(filepath=str(OUT / f'{tag}.fbx'), use_selection=True, object_types={'MESH'},
                             apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
                             mesh_smooth_type='FACE', add_leaf_bones=False, path_mode='STRIP')
    # prova: vista de frente e de lado
    scene.render.engine = 'BLENDER_WORKBENCH'; scene.display.shading.light = 'STUDIO'; scene.display.shading.color_type = 'SINGLE'
    scene.render.resolution_x = 900; scene.render.resolution_y = 1100
    h = info['altura_envio']
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); scene.collection.objects.link(cam); scene.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = h * 1.35
    for nome, loc, rot in (('frente', (0, -h * 4, h / 2), (1.5708, 0, 0)), ('lado', (h * 4, 0, h / 2), (1.5708, 0, 1.5708))):
        cam.location = loc; cam.rotation_euler = rot
        scene.render.filepath = str(R / f'rig-mixamo/prova/envio-{tag}-{nome}.png'); bpy.ops.render.render(write_still=True)
    (OUT / f'{tag}.json').write_text(json.dumps(info, indent=1))
    print('ENVIO', tag, info, flush=True)

build('heroi', 'jogo/assets/personagens/heroi.glb', ['Armadura, gola e capa'], drop_groups=('capa_',))
build('chefe', 'jogo/assets/personagens/chefe.glb', ['Basalto e arcadas', 'Mão articulada l', 'Mão articulada r'], target_height=1.8)
