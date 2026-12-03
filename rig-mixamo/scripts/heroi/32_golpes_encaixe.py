"""Encaixe das poses de início e fim dos candidatos a golpe com a guarda parada (mx01 q0) e com a corrida (mx03, mx63),
no espaço do quadril (posição horizontal do quadril alinhada, sem giro). Uso: blender -b rig-mixamo/heroi/rig.blend -P 32_golpes_encaixe.py -- mx06 ..."""
import bpy, sys, json, math, numpy as np
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).parent))
import cena
R = Path(__file__).resolve().parents[3]
sc = bpy.context.scene; A = bpy.data.objects['Cavaleiro']
info = json.loads((R / 'rig-mixamo/heroi/transferencia.json').read_text())
J = ['pelve', 'coluna_3', 'cabeca', 'braco_l', 'antebraco_l', 'mao_l', 'braco_r', 'antebraco_r', 'mao_r', 'coxa_l', 'canela_l', 'pe_l', 'coxa_r', 'canela_r', 'pe_r']
def pose(clip, k):
    cena.acao(A, clip); sc.frame_set(k); bpy.context.view_layer.update()
    P = np.array([A.pose.bones[j].head[:] for j in J]); P[:, :2] -= P[0, :2]
    fr = A.pose.bones['pelve'].matrix.to_3x3() @ Vector((0, 0, 1))
    return P, math.degrees(math.atan2(fr[0], -fr[1]))
def dif(P, Q):
    D = np.linalg.norm(P - Q, axis=1); return float(np.sqrt((D ** 2).mean())) * 100, float(D[11]) * 100, float(D[14]) * 100, float(D[8]) * 100
G, yg = pose('mx01', 0)
corr = [(c, k) + pose(c, k) for c in ('mx03', 'mx63') for k in range(info[c]['quadros'])]
for clip in sys.argv[sys.argv.index('--') + 1:]:
    n = info[clip]['quadros']
    for rot, ks in (('início', range(0, 13)), ('fim', range(n - 12, n + 1))):
        out = []
        for k in ks:
            P, y = pose(clip, k); r, pl, pr, md = dif(P, G); out.append(f"q{k}: {r:.0f} cm (pés {pl:.0f}/{pr:.0f}, mão D {md:.0f}, rumo {y:+.0f})")
        print('GUARDA', clip, rot, '(rumo da guarda %+.0f) |' % yg, ' | '.join(out[::2]))
    P, y = pose(clip, 0); best = min(corr, key=lambda c: dif(P, c[2])[0]); r, pl, pr, md = dif(P, best[2])
    print(f"CORRIDA {clip} q0 casa melhor com {best[0]} q{best[1]}: {r:.0f} cm (pés {pl:.0f}/{pr:.0f}, mão D {md:.0f}); rumo {y:+.0f} contra {best[3]:+.0f}")
