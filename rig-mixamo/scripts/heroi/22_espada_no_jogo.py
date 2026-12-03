"""Reproduz no Blender as poses que o jogo mostrou (captura_transicoes.gd com --poses-dos-ossos: 79 ossos por quadro,
inclusive a capa movida pelas molas e as misturas entre clipes) e mede a espada contra corpo, capa e piso.
Uso: blender -b <pacote>/heroi-mixamo.blend -P 22_espada_no_jogo.py -- <pasta da captura> <saida.json> [parte i n]"""
import bpy, sys, json, numpy as np
from pathlib import Path
from mathutils import Matrix
sys.path.insert(0, str(Path(__file__).parent))
import espada
args = sys.argv[sys.argv.index('--') + 1:]
CAP = Path(args[0]); saida = Path(args[1])
parte_i, parte_n = (int(args[2]), int(args[3])) if len(args) > 3 else (0, 1)
meta = json.loads((CAP / 'ossos.json').read_text()); idx = json.loads((CAP / 'indice.json').read_text())['frames']
nb = len(meta['bones']); P = np.fromfile(CAP / 'poses.f32', dtype=np.float32).reshape(-1, nb, 12).astype(float)
assert len(P) == len(idx)
def mat(v):
    m = np.eye(4); m[:3, 0] = v[0:3]; m[:3, 1] = v[3:6]; m[:3, 2] = v[6:9]; m[:3, 3] = v[9:12]; return m
C = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])     # glTF (Y para cima) -> Blender (Z para cima)
Ci = np.linalg.inv(C)
Mo = espada.Modelo(); A = Mo.A
if A.animation_data: A.animation_data.action = None
rest_b = {b.name: np.array(b.matrix_local) for b in A.data.bones}
pai = {b.name: (b.parent.name if b.parent else None) for b in A.data.bones}
rest_g = {n: mat(meta['rests'][i]) for i, n in enumerate(meta['bones'])}
# conferência: o repouso do Godot, convertido, é o repouso do arquivo
dif = max(np.abs(C @ rest_g[n] - rest_b[n]).max() for n in rest_b)
print('REPOUSO Godot × Blender, maior diferença:', round(float(dif), 6), flush=True)
delta_rest = {n: np.linalg.inv(rest_g[n]) @ Ci @ rest_b[n] for n in rest_b}
ordem = []
def walk(b):
    ordem.append(b.name)
    for c in b.children: walk(c)
for b in A.data.bones:
    if b.parent is None: walk(b)
ib = {n: i for i, n in enumerate(meta['bones'])}
fr = []
for k in range(parte_i, len(P), parte_n):
    pose = {n: C @ mat(P[k, ib[n]]) @ delta_rest[n] for n in ordem}
    for n in ordem:
        if pai[n] is None: basis = np.linalg.inv(rest_b[n]) @ pose[n]
        else: basis = np.linalg.inv(np.linalg.inv(rest_b[pai[n]]) @ rest_b[n]) @ (np.linalg.inv(pose[pai[n]]) @ pose[n])
        A.pose.bones[n].matrix_basis = Matrix(basis.tolist())
    bpy.context.view_layer.update()
    if k == parte_i:
        e = max(np.abs(np.array(A.pose.bones[n].matrix) - pose[n]).max() for n in ordem); print('POSE aplicada, maior diferença:', round(float(e), 6), flush=True)
    r = espada.medir_quadro(Mo, k, piso=float(idx[k].get('floor_y', 0.0)))
    r['label'] = idx[k]['label']; r['state'] = idx[k]['state']; r['no_chao'] = idx[k].get('on_floor', True)
    fr.append(r)
saida.write_text(json.dumps(fr))
print('QUADROS', len(fr))
