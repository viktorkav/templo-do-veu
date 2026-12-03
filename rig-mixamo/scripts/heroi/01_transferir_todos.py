"""Passo 1 do herói: importa o FBX com pele do Mixamo, aplica a escala (metros, objeto na identidade) e transfere
os 32 clipes com scripts/transferir.py. Grava rig-mixamo/heroi/base.blend e rig-mixamo/heroi/transferencia.json.
Uso: blender -b -P 01_transferir_todos.py"""
import bpy, sys, json, time, re
from pathlib import Path
from mathutils import Matrix
R = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(R / 'rig-mixamo/scripts'))
from transferir import transferir
FBX = R / 'rig-mixamo/fbx/heroi'
OUT = R / 'rig-mixamo/heroi'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(FBX / 'heroi__00__T_Pose.fbx'), use_anim=False)
sc = bpy.context.scene
A = next(o for o in sc.objects if o.type == 'ARMATURE')
M = next(o for o in sc.objects if o.type == 'MESH')
print('IMPORT arm escala', tuple(A.scale), 'rot', tuple(A.rotation_euler), 'malha mw', [tuple(round(x, 4) for x in r) for r in M.matrix_world])
# aplica as transformações: malha e esqueleto em metros, objetos na identidade
mw = M.matrix_world.copy(); M.parent = None; M.data.transform(mw); M.matrix_world = Matrix.Identity(4)
aw = A.matrix_world.copy(); A.data.transform(aw); A.matrix_world = Matrix.Identity(4)
M.parent = A; M.matrix_parent_inverse = Matrix.Identity(4)
A.name = 'MixamoHeroi'; M.name = 'MalhaMixamo'
bpy.context.view_layer.update()
if A.animation_data: A.animation_data.action = None
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
res = {}
for p in sorted(FBX.glob('heroi__*.fbx')):
    m = re.match(r'heroi__(\d+)__(.+)\.fbx', p.name)
    if m.group(1) == '00': continue
    nome = f'mx{m.group(1)}'
    t = time.time()
    act, erro, n = transferir(A, p, nome)
    res[nome] = {'arquivo': p.name, 'quadros': int(n), 'erro_max_m': erro}
    print(f'TRANSFERIDO {nome} {p.name} quadros {n} erro {erro*1000:.4f} mm em {time.time()-t:.1f}s', flush=True)
A.animation_data.action = None
for pb in A.pose.bones:
    pb.matrix_basis = Matrix.Identity(4)
(OUT / 'transferencia.json').write_text(json.dumps(res, indent=1, ensure_ascii=False))
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'base.blend'))
print('PIOR', max(res.items(), key=lambda kv: kv[1]['erro_max_m']))
