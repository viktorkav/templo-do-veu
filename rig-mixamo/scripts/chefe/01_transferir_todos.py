"""Transfere os 34 clipes do Mixamo para o esqueleto com pele (pose de bind) por scripts/transferir.py
e guarda, por clipe, a matriz de cada osso no espaço do mundo, quadro a quadro (escala de envio).
Uso: blender -b -P 01_transferir_todos.py [-- NN NN ...]"""
import bpy, sys, json, time
import numpy as np
from pathlib import Path
R = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(R / 'rig-mixamo/scripts'))
from transferir import transferir, ordem
FBX = R / 'rig-mixamo/fbx/chefe'
OUT = R / 'rig-mixamo/chefe/clipes'; OUT.mkdir(parents=True, exist_ok=True)
quais = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(FBX / 'chefe__00__T_Pose.fbx'), use_anim=False)
sc = bpy.context.scene
A = next(o for o in sc.objects if o.type == 'ARMATURE')
for o in list(sc.objects):
    if o.type == 'MESH': bpy.data.objects.remove(o, do_unlink=True)
nomes = ordem(A)
mw = A.matrix_world.copy()
rest = np.array([[list(r) for r in (mw @ A.data.bones[n].matrix_local)] for n in nomes])
comp = np.array([A.data.bones[n].length for n in nomes])
pais = [nomes.index(A.data.bones[n].parent.name) if A.data.bones[n].parent else -1 for n in nomes]
np.savez(OUT / 'repouso.npz', nomes=np.array(nomes), rest=rest, comprimento=comp, pais=np.array(pais))
log_path = R / 'rig-mixamo/chefe/transferencia.json'
log = json.loads(log_path.read_text()) if log_path.exists() else {}
for clip in sorted(FBX.glob('chefe__*.fbx')):
    nn = clip.name.split('__')[1]
    if nn == '00' or (quais and nn not in quais): continue
    t = time.time()
    act, erro, n = transferir(A, clip, 'c' + nn)
    M = np.zeros((n + 1, len(nomes), 4, 4))
    for f in range(n + 1):
        sc.frame_set(f)
        for i, nome in enumerate(nomes):
            M[f, i] = np.array([list(r) for r in (mw @ A.pose.bones[nome].matrix)])
    np.savez_compressed(OUT / f'{nn}.npz', M=M)
    log[nn] = {'arquivo': clip.name, 'quadros': n, 'erro_max_m_escala_envio': erro}
    print('CLIPE', nn, clip.name, 'quadros', n, 'erro (mm)', round(erro * 1000, 4), 'tempo', round(time.time() - t, 1), flush=True)
    A.animation_data.action = None
    bpy.data.actions.remove(act)
    log_path.write_text(json.dumps(log, indent=1, ensure_ascii=False))
