"""Build a low-poly, spatially batched shadow caster from the current source GLB.
Run blender -b -P render/bake/sombras.py. Never writes to the architecture package.
"""
from pathlib import Path
import hashlib
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assinaturas import signatures
import json
import math
import bpy
from mathutils import Vector

root=Path(__file__).resolve().parents[2]
source=root/"assets/cenario/templo.glb"
signature=hashlib.md5(source.read_bytes()).hexdigest()
keys=signatures(source)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source),import_pack_images=False)
if hashlib.md5(source.read_bytes()).hexdigest()!=signature:
    raise RuntimeError('O cenário mudou durante a importação. Repita o bake.')
roof=root/'render/texturas/aberturas.glb'
roof_info=root/'render/texturas/aberturas.json'
if roof_info.exists() and json.loads(roof_info.read_text())['source_md5']==signature:
    bpy.ops.import_scene.gltf(filepath=str(roof),import_pack_images=False)
    for substitute in list(bpy.context.scene.objects):
        if substitute.name.startswith('Abertura__'):
            original=bpy.data.objects.get(substitute.name.removeprefix('Abertura__'))
            if original:original.data=substitute.data
            bpy.data.objects.remove(substitute,do_unlink=True)
buckets={}
for obj in list(bpy.context.scene.objects):
    label=obj.name.lower()
    if obj.type!='MESH' or any(s in label for s in ('colonly','teto_nebulosa','agua')):continue
    if any(s in label for s in ('arena_anel','via_lajes','soleira','leito','pavimento','degrau','entulho')):
        continue
    center=obj.matrix_world @ (sum((Vector(x) for x in obj.bound_box),Vector())/8)
    key=(math.floor(center.x/20),math.floor(center.y/25))
    buckets.setdefault(key,[]).append(obj)
for obj in list(bpy.context.scene.objects):
    if obj.type=='MESH' and not any(obj in group for group in buckets.values()):
        bpy.data.objects.remove(obj,do_unlink=True)
bpy.ops.object.select_all(action='DESELECT')
out=[]; triangles=0
sectors={}
for (x,y),group in buckets.items():
    sectors[f'Casca_{x}_{y}']=[ob.name for ob in group]
    for obj in group:
        # Discard material and UV discontinuities before dissolving invisible edges.
        obj.data=obj.data.copy()
        obj.data.materials.clear()
        obj.select_set(True)
    bpy.context.view_layer.objects.active=group[0]
    if len(group)>1:bpy.ops.object.join()
    obj=bpy.context.view_layer.objects.active
    obj.name=f'Casca_{x}_{y}'
    for uv in list(obj.data.uv_layers):obj.data.uv_layers.remove(uv)
    mod=obj.modifiers.new('sombra','DECIMATE')
    mod.ratio=.072
    mod.use_collapse_triangulate=True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    triangles+=len(obj.data.polygons)
    obj.select_set(False)
    out.append(obj)
for obj in out:obj.select_set(True)
target=root/'render/texturas/cascas.glb'
bpy.ops.export_scene.gltf(filepath=str(target),use_selection=True,export_animations=False,
    export_cameras=False,export_lights=False,export_texcoords=False,export_normals=False,
    export_materials='NONE',export_vertex_color='NONE')
(root/'render/texturas/cascas.json').write_text(json.dumps({'source_md5':signature,'triangles':triangles,'chunks':len(out),'sectors':sectors,'keys':keys}))
print('SOMBRA',triangles,'triangles in',len(out),'spatial chunks')
