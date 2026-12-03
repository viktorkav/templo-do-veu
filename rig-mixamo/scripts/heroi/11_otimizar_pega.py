"""Procura a orientação ÚNICA da espada na mão (giro em torno do centro do punho) que dá a maior folga da lâmina até
pernas, braço esquerdo, tronco e cabeça no conjunto de clipes escolhidos. Ângulos em relação ao eixo do punho fechado
(Sword And Shield): a = em torno do eixo Y da mão (lâmina para fora/dentro), b = em torno do eixo Z da mão (lâmina
para os dedos/para o pulso). Uso: blender -b <pacote>/heroi-mixamo.blend -P 11_otimizar_pega.py"""
import bpy, sys, json, math, numpy as np
from pathlib import Path
from mathutils import Vector, Matrix
sys.path.insert(0, str(Path(__file__).parent))
import cena
R = Path(__file__).resolve().parents[3]; TRAB = R / 'rig-mixamo/heroi'
sc = bpy.context.scene; A = bpy.data.objects['Cavaleiro']
S = next(o for o in sc.objects if o.name.startswith('Espada'))
BASE = Vector((-0.725, -0.089, 0.971)); TIP = Vector((-1.4388, -0.1301, 1.3628))
rig = json.loads((TRAB / 'rig.json').read_text())['espada']
# transformação atual malha->mão (constante): mão^-1 @ mundo da espada, medida em repouso
A.animation_data.action = None
for pb in A.pose.bones: pb.matrix_basis = Matrix.Identity(4)
bpy.context.view_layer.update()
T0 = A.pose.bones['mao_r'].matrix.inverted() @ S.matrix_world
p_h = Vector(rig['centro_punho_mao'])
CAPS = [('coxa_l', 'canela_l', 0.09), ('canela_l', 'pe_l', 0.07), ('coxa_r', 'canela_r', 0.09), ('canela_r', 'pe_r', 0.07),
        ('pe_l', 'ponta_pe_l', 0.05), ('pe_r', 'ponta_pe_r', 0.05), ('braco_l', 'antebraco_l', 0.06), ('antebraco_l', 'mao_l', 0.05),
        ('pelve', 'coluna_3', 0.14), ('coluna_3', 'cabeca', 0.12), ('cabeca', 'cabeca_fim', 0.11)]
CLIPES = ['idle', 'walk', 'run', 'walk_guarda', 'attack_1', 'attack_2', 'hit', 'death', 'drink', 'roll']
dados = {}
for nome in CLIPES:
    act = cena.acao(A, nome); n = int(round(act.frame_range[1])); fr = []
    for k in range(n + 1):
        sc.frame_set(k); bpy.context.view_layer.update()
        fr.append((A.pose.bones['mao_r'].matrix.copy(), [(np.array(A.pose.bones[a].head), np.array(A.pose.bones[b].head), r) for a, b, r in CAPS]))
    dados[nome] = fr
def seg_dist(p0, p1, q0, q1):
    ts = np.linspace(0, 1, 17)[:, None]; P = p0 + (p1 - p0) * ts
    d = q1 - q0; t = np.clip(((P - q0) @ d) / max(1e-9, d @ d), 0, 1)[:, None]
    return float(np.linalg.norm(P - (q0 + d * t), axis=1).min())
def avaliar(a, b):
    Rot = Matrix.Translation(p_h) @ (Matrix.Rotation(math.radians(a), 4, 'Y') @ Matrix.Rotation(math.radians(b), 4, 'Z')) @ Matrix.Translation(-p_h)
    T = Rot @ T0; res = {}
    for nome, fr in dados.items():
        pior = 1e9; piso = 1e9
        for Hm, caps in fr:
            b0 = np.array(Hm @ T @ BASE); b1 = np.array(Hm @ T @ TIP)
            piso = min(piso, b0[2], b1[2])
            for q0, q1, r in caps: pior = min(pior, seg_dist(b0, b1, q0, q1) - r - 0.025)
        res[nome] = (round(float(pior), 3), round(float(piso), 3))
    return res
print('ATUAL', avaliar(0, 0))
tab = []
for a in range(0, 41, 5):
    for b in range(-25, 11, 5):
        r = avaliar(a, b)
        sem_rolar = min(v[0] for k, v in r.items() if k != 'roll')
        tab.append((sem_rolar, a, b, r))
tab.sort(key=lambda t: -t[0])
for t in tab[:14]: print('CAND a', t[1], 'b', t[2], 'folga', round(t[0], 3), '|', ' '.join(f"{k}:{v[0]:+.2f}/{v[1]:+.2f}" for k, v in t[3].items()))
json.dump([{'a': t[1], 'b': t[2], 'folga': t[0], 'por_clipe': t[3]} for t in tab], open(TRAB / 'pega_busca.json', 'w'))
