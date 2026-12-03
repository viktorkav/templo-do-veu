"""Análise dos clipes do confronto (ainda com nomes mxNN): arco da lâmina no aparo e na reação de bloqueio, e o
encaixe entre o fim da queda e o começo de cada levantar (rumo do corpo deitado, de costas ou de bruços, diferença
das juntas depois de alinhar posição e giro em torno da vertical).
Uso: blender -b rig-mixamo/heroi/rig.blend -P 30_confronto_analise.py"""
import bpy, sys, json, math, numpy as np
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).parent))
import cena
R = Path(__file__).resolve().parents[3]
sc = bpy.context.scene; A = bpy.data.objects['Cavaleiro']; S = next(o for o in sc.objects if o.name.startswith('Espada'))
BASE = Vector((-0.725, -0.089, 0.971)); TIP = Vector((-1.4388, -0.1301, 1.3628))
info = json.loads((R / 'rig-mixamo/heroi/transferencia.json').read_text())
J = ['pelve', 'coluna_3', 'cabeca', 'braco_l', 'antebraco_l', 'mao_l', 'braco_r', 'antebraco_r', 'mao_r', 'coxa_l', 'canela_l', 'pe_l', 'coxa_r', 'canela_r', 'pe_r']
def pose(clip, k):
    cena.acao(A, clip); sc.frame_set(k); bpy.context.view_layer.update()
    P = np.array([A.pose.bones[j].head[:] for j in J])
    pel = A.pose.bones['pelve']
    frente = np.array(pel.matrix.to_3x3() @ Vector((0, 0, 1)))        # frente do quadril (eixo Z do osso)
    eixo = P[2] - P[0]                                                 # quadril -> cabeça
    return P, frente, eixo
def rumo(v): return math.degrees(math.atan2(v[0], -v[1]))               # 0 = frente (−Y), + = esquerda
for clip in ('mx80', 'mx81', 'mx72', 'mx77', 'mx79'):
    cena.acao(A, clip); n = info[clip]['quadros']; prev = None; linhas = []
    for k in range(n + 1):
        sc.frame_set(k); bpy.context.view_layer.update()
        t = S.matrix_world @ TIP; b = S.matrix_world @ BASE; h = A.pose.bones['pelve'].head; mr = A.pose.bones['mao_r'].head
        v = (t - prev).length * 30 if prev is not None else 0.0; prev = t.copy()
        d = (t - b).normalized()
        linhas.append(f"q{k:2d} v {v:4.1f} ponta ({t.x:+.2f},{-t.y:+.2f},{t.z:.2f}) mãoD ({mr.x:+.2f},{-mr.y:+.2f},{mr.z:.2f}) elev {math.degrees(math.asin(d.z)):+4.0f} rumo {rumo(d):+5.0f} quadril z {h.z:.2f} y {-h.y:+.2f}")
    print('ARCO', clip, info[clip]['arquivo'], '| (lado +esq, frente, altura)'); print('\n'.join('   ' + l for l in linhas[::2]))
def descrever(clip, k):
    P, fr, ex = pose(clip, k)
    return f"{clip} q{k}: quadril z {P[0][2]:.2f} cabeça z {P[2][2]:.2f} | corpo aponta (quadril→cabeça) rumo {rumo(ex):+.0f}° | peito para {'cima' if fr[2] > 0.3 else ('baixo' if fr[2] < -0.3 else 'o lado')} ({fr[2]:+.2f}) | quadril em ({P[0][0]:+.2f},{-P[0][1]:+.2f})"
def encaixe(c1, k1, c2, k2):
    P1, f1, e1 = pose(c1, k1); P2, f2, e2 = pose(c2, k2)
    best = None
    for ang in np.arange(-180, 180, 1.0):
        a = math.radians(ang); Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        Q = (P2 - P2[0]) @ Rz.T; D = Q - (P1 - P1[0]); D[:, 2] += P2[0][2] - P1[0][2]
        e = float(np.sqrt((D ** 2).sum(1).mean()))
        if best is None or e < best[0]: best = (e, ang, float(np.linalg.norm(D, axis=1).max()), J[int(np.linalg.norm(D, axis=1).argmax())])
    return best
for c, ks in (('mx82', (40, 50, 58, 64)), ('mx83', (70, 84)), ('mx84', (0, 5)), ('mx85', (0, 60, 90, 100, 110))): 
    for k in ks: print('DEITADO', descrever(c, k))
for (c1, k1) in (('mx82', 50), ('mx82', 58), ('mx82', 64)):
    for (c2, k2) in (('mx84', 0), ('mx84', 4), ('mx85', 0), ('mx85', 90), ('mx85', 100)):
        e, ang, mx, onde = encaixe(c1, k1, c2, k2)
        print(f"ENCAIXE {c1} q{k1} -> {c2} q{k2}: giro {ang:+.0f}° | diferença RMS das juntas {e * 100:.1f} cm, pior {mx * 100:.1f} cm ({onde})")
for c in ('mx82', 'mx84', 'mx85', 'mx86', 'mx80', 'mx81'):
    n = info[c]['quadros']; P0, f0, _ = pose(c, 0); Pn, fn, _ = pose(c, n)
    print(f"FRENTE {c}: quadril olha rumo {rumo(f0):+.0f}° no início e {rumo(fn):+.0f}° no fim | deslocamento do quadril (lado {Pn[0][0] - P0[0][0]:+.2f}, frente {-(Pn[0][1] - P0[0][1]):+.2f})")
# 85: quando começa a mexer e quando fica de pé
cena.acao(A, 'mx85'); prev = None; mov = []
for k in range(info['mx85']['quadros'] + 1):
    sc.frame_set(k); bpy.context.view_layer.update(); P = np.array([A.pose.bones[j].head[:] for j in J])
    if prev is not None: mov.append((k, float(np.linalg.norm(P - prev, axis=1).max()) * 30, P[0][2]))
    prev = P
print('MX85 velocidade máx das juntas (m/s) e altura do quadril a cada 10 q:', [(k, round(v, 2), round(z, 2)) for k, v, z in mov[::10]])
for c in ('mx84', 'mx82', 'mx86'):
    cena.acao(A, c); prev = None; mov = []
    for k in range(info[c]['quadros'] + 1):
        sc.frame_set(k); bpy.context.view_layer.update(); P = np.array([A.pose.bones[j].head[:] for j in J])
        if prev is not None: mov.append((k, float(np.linalg.norm(P - prev, axis=1).max()) * 30, P[0][2], P[2][2]))
        prev = P
    print(c.upper(), 'vel máx das juntas, quadril z, cabeça z a cada 6 q:', [(k, round(v, 2), round(z, 2), round(hz, 2)) for k, v, z, hz in mov[::6]])
