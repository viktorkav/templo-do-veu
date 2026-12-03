"""blender -b ../blender/cenario/templo.blend -P render/bake/estudos.py. Exports only the original studies."""
import bpy
from pathlib import Path

palette = {}
for mat in bpy.data.materials:
    if mat.name.startswith(('Estudo_','M_')):
        basic=bpy.data.materials.new('Base_'+mat.name)
        bs=mat.node_tree.nodes.get('Principled BSDF') if mat.node_tree else None
        if bs:
            basic.diffuse_color=bs.inputs['Base Color'].default_value
            basic.metallic=bs.inputs['Metallic'].default_value
            basic.roughness=bs.inputs['Roughness'].default_value
        palette[mat.name]=basic
bpy.ops.object.select_all(action='DESELECT')
catalog=[]
for mesh in list(bpy.data.meshes):
    if not mesh.name.startswith('Estudo_') or mesh.name.startswith(('Estudo_do','Estudo_real')):continue
    obj=bpy.data.objects.new(mesh.name.removeprefix('Estudo_'),mesh.copy())
    for i,m in enumerate(obj.data.materials):
        if m and m.name in palette: obj.data.materials[i]=palette[m.name]
    bpy.context.scene.collection.objects.link(obj)
    obj.select_set(True)
    catalog.append(obj.name)
bpy.ops.export_scene.gltf(filepath=str(Path(__file__).resolve().parents[1]/'estudos.glb'),
    use_selection=True, export_animations=False, export_cameras=False, export_lights=False,
    export_texcoords=False,export_yup=True)
print(sorted(catalog))
