"""Inspeciona o chefe.glb instalado e o FBX rigado pelo Mixamo. Uso: blender -b -P 00_inspecionar.py"""
import bpy
from pathlib import Path
R = Path(__file__).resolve().parents[3]
def r(v): return tuple(round(x, 3) for x in v)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(R / 'jogo/assets/personagens/chefe.glb'))
sc = bpy.context.scene
for o in sc.objects:
    print('OBJ', repr(o.name), o.type, 'pai', o.parent.name if o.parent else None, o.parent_type, repr(o.parent_bone), 'loc', r(o.location), 'esc', r(o.scale),
          ('verts %d tris %d mats %s grupos %d' % (len(o.data.vertices), sum(len(p.vertices) - 2 for p in o.data.polygons), [m.name for m in o.data.materials], len(o.vertex_groups))) if o.type == 'MESH' else '')
arm = next(o for o in sc.objects if o.type == 'ARMATURE')
print('ARM', arm.name, len(arm.data.bones), 'matriz', [r(row) for row in arm.matrix_world])
def walk(b, d=0):
    print('  ' * d + 'B', b.name, 'head', r(b.head_local), 'tail', r(b.tail_local), 'deform', b.use_deform)
    for c in b.children: walk(c, d + 1)
for b in arm.data.bones:
    if b.parent is None: walk(b)
for m in [o for o in sc.objects if o.type == 'MESH']:
    cont = {}
    for v in m.data.vertices:
        if not v.groups: cont['(sem)'] = cont.get('(sem)', 0) + 1; continue
        g = max(v.groups, key=lambda g: g.weight)
        n = m.vertex_groups[g.group].name
        cont[n] = cont.get(n, 0) + 1
    print('PESO', m.name, dict(sorted(cont.items(), key=lambda kv: -kv[1])))
    rig = sum(1 for v in m.data.vertices if len([g for g in v.groups if g.weight > 0.01]) == 1)
    print('   vértices de um osso só:', rig, 'de', len(m.data.vertices))
for a in bpy.data.actions:
    print('ACT', a.name, r(a.frame_range))
print('=========== MIXAMO')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(R / 'rig-mixamo/fbx/chefe/chefe__00__T_Pose.fbx'), use_anim=False)
sc = bpy.context.scene
for o in sc.objects:
    print('OBJ', repr(o.name), o.type, 'loc', r(o.location), 'rot', r(o.rotation_euler), 'esc', r(o.scale), len(o.data.vertices) if o.type == 'MESH' else '')
arm = next(o for o in sc.objects if o.type == 'ARMATURE')
mw = arm.matrix_world
def walk2(b, d=0):
    print('  ' * d + 'B', b.name, 'head', r(mw @ b.head_local), 'tail', r(mw @ b.tail_local), 'roll-x', r((mw.to_3x3() @ b.matrix_local.to_3x3()).col[0]))
    for c in b.children: walk2(c, d + 1)
for b in arm.data.bones:
    if b.parent is None: walk2(b)
