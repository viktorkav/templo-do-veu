"""Create UV-preserving display and shadow LODs. Input GLBs and their texture sets stay untouched."""
import json
import hashlib
import struct
from pathlib import Path
import bpy
from mathutils import Matrix

root=Path(__file__).resolve().parents[2]
dest=root/'render/distancia'
dest.mkdir(exist_ok=True)
scratch=root.parent/'.imagem'
sources=sorted((root/'assets/props').glob('*.glb'))
for path in sources:
    signature=hashlib.md5(path.read_bytes()).hexdigest()
    key=dest/(path.stem+'.json')
    if key.exists() and json.loads(key.read_text())['md5']==signature:continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with path.open('rb') as stream:
        stream.seek(12)
        size,_=struct.unpack('<II',stream.read(8));glb=json.loads(stream.read(size))
        stream.read(8);bin_chunk=stream.read()
    for mat in glb.get('materials',[]):
        name=mat.get('name','Material');mat.clear();mat.update(name=name)
    for k in ('images','textures','samplers'):glb.pop(k,None)
    for mesh in glb['meshes']:
        for primitive in mesh['primitives']:
            primitive['attributes'].pop('TEXCOORD_1',None)
    glb['buffers'][0]['uri']='lod-source.bin'
    (scratch/'lod-source.gltf').write_text(json.dumps(glb))
    (scratch/'lod-source.bin').write_bytes(bin_chunk)
    bpy.ops.import_scene.gltf(filepath=str(scratch/'lod-source.gltf'),merge_vertices=True)
    parts=[obj for obj in bpy.context.scene.objects if obj.type=='MESH' and not 'colonly' in obj.name.lower()]
    bpy.ops.object.select_all(action='DESELECT')
    outputs=[]
    for part in parts:
        original_name=part.name
        for level,ratio in [('medio',.24),('longe',.065)]:
            obj=part.copy();obj.data=part.data.copy()
            obj.parent=None;obj.matrix_world=Matrix.Identity(4)
            obj.name=level+'__'+original_name
            bpy.context.scene.collection.objects.link(obj)
            mod=obj.modifiers.new('Distancia','DECIMATE')
            mod.ratio=ratio
            mod.use_collapse_triangulate=True
            bpy.context.view_layer.objects.active=obj
            bpy.ops.object.modifier_apply(modifier=mod.name)
            outputs.append(obj)
    for obj in outputs:obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(dest/(path.stem+'.glb')),use_selection=True,
        export_cameras=False,export_lights=False,export_animations=False,export_yup=True,
        export_texcoords=True,export_normals=True,export_vertex_color='NONE')
    key.write_text(json.dumps({'md5':signature,'bytes':path.stat().st_size}))
    print('LOD',path.stem,[len(obj.data.polygons) for obj in outputs],flush=True)
