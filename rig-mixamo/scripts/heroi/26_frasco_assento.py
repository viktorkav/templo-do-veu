"""Avalia lugares para assentar o frasco no cinto, preso à pelve: para cada candidato (ângulo a partir da frente, para a
esquerda; altura do centro; quanto embute na armadura), percorre quadros de todos os clipes menos o drink e mede a folga
entre as costas do frasco e a armadura, e em quantos quadros o corpo engole a frente do frasco.
Uso: blender -b <pacote>/heroi-mixamo.blend -P 26_frasco_assento.py [-- atual]"""
import bpy, sys, math, json, numpy as np
from pathlib import Path
from mathutils import Vector, Matrix
sys.path.insert(0, str(Path(__file__).parent))
import cena, espada
sc = bpy.context.scene
Mo = espada.Modelo(); A = Mo.A
F = next(o for o in sc.objects if o.name.startswith('Frasco'))
fco = np.array([v.co[:] for v in F.data.vertices]); c_f = (fco.min(0) + fco.max(0)) / 2; meia = (fco.max(0) - fco.min(0)) / 2
A.animation_data.action = None
for pb in A.pose.bones: pb.matrix_basis.identity()
bpy.context.view_layer.update()
co0 = Mo.corpo(); corpo0, _ = Mo.arvores(co0)
pel0 = np.array(A.pose.bones['pelve'].matrix)
W_atual = np.array(F.matrix_world)
def colocar(ang, z, embutir):
    d = Vector((math.sin(math.radians(ang)), -math.cos(math.radians(ang)), 0))
    hit = corpo0.ray_cast(Vector((0, 0, z)) + d * 0.6, -d, 0.6)
    centro = hit[0] + d * (meia[1] - embutir)
    return np.array(Matrix.Translation(centro) @ Matrix.Rotation(math.radians(ang), 4, 'Z') @ Matrix.Translation(Vector(-c_f)))
cands = {'atual': W_atual}
for ang in (0, 10, 20, 30, 40):
    for z in (1.00, 1.02, 1.04, 1.06):
        for emb in (0.006, 0.012): cands[f'ang{ang:02d}_z{z:.2f}_e{emb * 1000:.0f}'] = colocar(ang, z, emb)
# pontos de teste no espaço dos dados do frasco: centro das costas (+Y) e centro da frente (−Y), e 4 cantos das costas
pt_costas = np.array([c_f + [0, meia[1], 0]] + [c_f + [sx * meia[0] * 0.6, meia[1] * 0.8, sz * meia[2] * 0.6] for sx in (-1, 1) for sz in (-1, 1)])
pt_frente = np.array([c_f - [0, meia[1], 0]])
quadros = []
for act in bpy.data.actions:
    if act.name.startswith('mx') or act.name == 'drink': continue
    n = int(round(act.frame_range[1]))
    for k in range(0, n + 1, 3): quadros.append((act.name, k))
res = {k: {'folga': [], 'engolido': 0, 'por_clipe': {}} for k in cands}
for nome, k in quadros:
    cena.acao(A, nome); sc.frame_set(k); bpy.context.view_layer.update()
    co = Mo.corpo(); corpo, _ = Mo.arvores(co)
    pel = np.array(A.pose.bones['pelve'].matrix) @ np.linalg.inv(pel0)
    for nm, W in cands.items():
        M = pel @ W
        pc = pt_costas @ M[:3, :3].T + M[:3, 3]; pf = pt_frente @ M[:3, :3].T + M[:3, 3]
        d, _ = espada.distancias(corpo, pc, 0.5)
        w = espada.voltas(np.vstack([pc[:1], pf]), co, Mo.tris_corpo)
        folga = float(d[0]) if abs(w[0]) < 0.5 else -float(d[0])      # costas: positiva = ar entre frasco e armadura
        eng = abs(w[1]) > 0.5
        r = res[nm]; r['folga'].append(folga); r['engolido'] += int(eng)
        pc_ = r['por_clipe'].setdefault(nome, [0.0, 0]); pc_[0] = max(pc_[0], folga); pc_[1] += int(eng)
linhas = []
for nm, r in res.items():
    f = np.array(r['folga'])
    linhas.append((r['engolido'], float(f.max()), nm, float(np.percentile(f, 90)), float(f.min()), r['por_clipe']))
linhas.sort()
for eng, fmax, nm, p90, fmin, pc in linhas[:14] + [l for l in linhas if l[2] == 'atual']:
    print(f"ASSENTO {nm:20s} engolido {eng:3d} q de {len(quadros)} | folga máx {fmax * 100:5.1f} cm p90 {p90 * 100:5.1f} mín {fmin * 100:5.1f} | pior por clipe: " + ' '.join(f"{c}:{v[0] * 100:.1f}/{v[1]}" for c, v in pc.items()))
json.dump({'candidatos': {k: v.tolist() for k, v in cands.items()}}, open(Path(bpy.data.filepath).parents[2] / 'heroi/frasco_candidatos.json', 'w'))
