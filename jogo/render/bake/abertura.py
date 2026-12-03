"""Preserve rib voussoirs and remove fallen vault infill from the upper openings."""
from pathlib import Path
import hashlib
import math
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assinaturas import signatures
import json
import bpy
import bmesh

root=Path(__file__).resolve().parents[2]
source=root/'assets/cenario/templo.glb'
signature=hashlib.md5(source.read_bytes()).hexdigest()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source),merge_vertices=True,import_pack_images=False)
roof=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith(('Nervuras_tramo_','Panos_longitudinais_','Estrato_','Frente_de_falha_','Fundo_da_abside'))]
bpy.ops.object.select_all(action='DESELECT')
names=[]
for obj in roof:
    name=obj.name
    obj.data=obj.data.copy()
    if name.startswith(('Estrato_','Frente_de_falha_','Fundo_da_abside')):
        # Lower the upper rock rim behind the clerestory. The original nave base
        # and gallery foundations retain their positions and collision surfaces.
        matrix=obj.matrix_world
        inverse=matrix.inverted()
        for vert in obj.data.vertices:
            pos=matrix@vert.co
            if pos.z>24:
                wave=.5+.5*math.sin(pos.y*.083+.4*math.sin(pos.y*.23)+.002*pos.x*pos.x)
                factor=.25+.14*wave
                if name=='Fundo_da_abside':factor=.45+.19*wave
                pos.z=24.+(pos.z-24.)*factor
                vert.co=inverse@pos
        obj.data.update()
        obj.name='Abertura__'+name
        obj.select_set(True);names.append(name)
        continue
    materials=[m.name for m in obj.data.materials]
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00035)
    seen=set()
    remove=[]
    for seed in bm.verts:
        if seed in seen:continue
        stack=[seed];seen.add(seed);island=[]
        while stack:
            v=stack.pop();island.append(v)
            for edge in v.link_edges:
                b=edge.other_vert(v)
                if b not in seen:seen.add(b);stack.append(b)
        faces={f for v in island for f in v.link_faces}
        has_backing=any('rocha' in materials[f.material_index].lower() for f in faces)
        x=sum(abs((obj.matrix_world@v.co).x) for v in island)/len(island)
        if has_backing and x<29.5:remove.extend(island)
    bmesh.ops.delete(bm,geom=remove,context='VERTS')
    bm.to_mesh(obj.data);bm.free()
    obj.name='Abertura__'+name
    obj.select_set(True);names.append(name)
    print(name,'removed vertices',len(remove),flush=True)
# Preserve only material slot names for rebinding to current 2K source textures.
stubs={}
for obj in roof:
    for slot in obj.material_slots:
        old=slot.material
        if old is None:continue
        if old not in stubs:
            label=old.name
            old.name='Fonte__'+label
            stub=bpy.data.materials.new(label)
            stub.diffuse_color=(.5,.5,.5,1.)
            stubs[old]=stub
        slot.material=stubs[old]
target=root/'render/texturas/aberturas.glb'
bpy.ops.export_scene.gltf(filepath=str(target),use_selection=True,export_animations=False,export_cameras=False,export_lights=False,export_yup=True,export_materials='EXPORT',export_vertex_color='ACTIVE')
(root/'render/texturas/aberturas.json').write_text(json.dumps({'source_md5':signature,'nodes':names,'keys':{k:v for k,v in signatures(source).items() if k in names}}))
