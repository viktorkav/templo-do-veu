"""Lista esqueleto, malhas e ações do GLB do herói. Uso: blender -b -P inspecionar_glb.py -- <glb>"""
import bpy, sys
glb = sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene
for o in sc.objects:
    print('OBJ', o.type, repr(o.name), 'pai', o.parent.name if o.parent else None, o.parent_type, repr(o.parent_bone), 'loc', tuple(round(x,4) for x in o.location), 'rot', tuple(round(x,4) for x in o.rotation_euler), 'esc', tuple(round(x,4) for x in o.scale),
          'verts', len(o.data.vertices) if o.type=='MESH' else '', 'grupos', len(o.vertex_groups) if o.type=='MESH' else '', 'mats', [m.name for m in o.data.materials] if o.type=='MESH' else '')
arm = next(o for o in sc.objects if o.type == 'ARMATURE')
print('ARM', arm.name, len(arm.data.bones), 'mw', [tuple(round(x,4) for x in r) for r in arm.matrix_world])
def walk(b, d=0):
    print('  '*d + b.name, 'head', tuple(round(x,4) for x in b.head_local), 'tail', tuple(round(x,4) for x in b.tail_local), 'deform', b.use_deform, 'connect', b.use_connect)
    for c in b.children: walk(c, d+1)
for b in arm.data.bones:
    if b.parent is None: walk(b)
for a in bpy.data.actions:
    print('ACT', a.name, tuple(a.frame_range), 'curvas', sum(len(cb.fcurves) for l in a.layers for s in l.strips for cb in s.channelbags) if hasattr(a,'layers') else len(a.fcurves))
for o in sc.objects:
    if o.type=='MESH':
        from collections import Counter
        c = Counter()
        for v in o.data.vertices:
            for g in v.groups:
                if g.weight>0: c[o.vertex_groups[g.group].name]+=1
        print('PESOS', o.name, dict(c.most_common(80)))
        print('  mods', [(m.type, getattr(m,'object',None).name if getattr(m,'object',None) else None) for m in o.modifiers], 'uv', [u.name for u in o.data.uv_layers], 'attrs', [a.name for a in o.data.attributes], 'loops', len(o.data.loops), 'polys', len(o.data.polygons))
