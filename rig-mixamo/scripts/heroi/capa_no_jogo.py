"""Lê a captura do jogo (poses dos ossos) e diz, por trecho, quanto as 12 juntas da capa se afastam do repouso
(se as molas do jogo estão movendo a capa) e a altura da ponta. Uso: blender -b -P capa_no_jogo.py -- <pasta da captura>"""
import json, sys, numpy as np
CAP = sys.argv[-1] + '/'
meta = json.load(open(CAP + 'ossos.json')); idx = json.load(open(CAP + 'indice.json'))['frames']
nb = len(meta['bones']); P = np.fromfile(CAP + 'poses.f32', dtype=np.float32).reshape(-1, nb, 12).astype(float)
ib = {n: i for i, n in enumerate(meta['bones'])}
def rot(v): return np.array([v[0:3], v[3:6], v[6:9]]).T
R0 = {n: rot(np.array(meta['rests'][i])) for n, i in ib.items()}
capa = [n for n in meta['bones'] if n.startswith('capa_')]
pai = {n: ('coluna_3' if n.endswith('_1') else n[:-1] + str(int(n[-1]) - 1)) for n in capa}
def ang(k, n):
    L = rot(P[k, ib[pai[n]]]).T @ rot(P[k, ib[n]]); L0 = R0[pai[n]].T @ R0[n]
    return np.degrees(np.arccos(np.clip((np.trace(L0.T @ L) - 1) / 2, -1, 1)))
segs = []; ini = 0
for i in range(1, len(idx) + 1):
    if i == len(idx) or (idx[i]['label'], idx[i]['state']) != (idx[ini]['label'], idx[ini]['state']): segs.append((ini, i - 1)); ini = i
print('CAPA desvio das 12 juntas em relação ao repouso (graus) por trecho; junta 4 mais baixa (m; piso = 0)')
for a, b in segs:
    if b - a > 10:
        A = np.array([[ang(k, n) for n in capa] for k in range(a, b + 1)])
        ymin = min(P[k, ib[n], 10] for k in range(a, b + 1) for n in capa if n.endswith('_4'))
        print(f"CAPA {a:4d}-{b:4d} {idx[a]['label'][:30]:30s} {idx[a]['state']:11s} média {A.mean():5.1f} máx {A.max():5.1f} | junta 4 mais baixa {ymin:+.2f}")
a, b = [s for s in segs if idx[s[0]]['state'] == 'death'][0]
print('CAPA morte, a cada 6 quadros')
for k in range(a, b + 1, 6):
    A = [ang(k, n) for n in capa]
    print(f"CAPA   q{k - a:3d} desvio médio {np.mean(A):5.1f} máx {np.max(A):5.1f} | capa_centro_1 y {P[k, ib['capa_centro_1'], 10]:+.2f} capa_centro_4 y {P[k, ib['capa_centro_4'], 10]:+.2f} | coluna_3 y {P[k, ib['coluna_3'], 10]:+.2f}")
