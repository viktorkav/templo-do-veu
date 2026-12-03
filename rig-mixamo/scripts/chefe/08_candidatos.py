"""Tabela dos clipes de origem para escolher golpes: deslocamento, giro, diferença de postura contra a espera (Mutant Breathing Idle q0),
altura mínima da ponta da lâmina, dos nós dos dois punhos e dos pés. Uso: python 08_candidatos.py [NN ...]"""
import sys, json
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from comum import *
mont = json.loads((D / 'montagem.json').read_text()); PG = mont['pegada']; L = mont['comprimento_lamina_m']
nomes, pais, rest, comp = repouso(); ix = {n: i for i, n in enumerate(nomes)}
a = np.array(PG['lamina']); a /= np.linalg.norm(a); c0 = np.array(PG['centro']) + a * PG['altura_no_cabo']
log = json.loads((D / 'transferencia.json').read_text())
base = clipe('42')[0]
def pos(P, n): return P[..., ix[n], :3, 3]
print('%-3s %-46s %4s | %-16s %5s | %-21s | %-21s | %-13s | %-11s %-11s | %5s' % ('nn', 'clipe', 'q', 'desloc. fim x,y', 'giro', 'pés ini Δl Δr pelveΔ', 'pés fim Δl Δr pelveΔ', 'ponta mín (q)', 'nóE mín (q)', 'nóD mín (q)', 'pelve'))
for nn in (sys.argv[1:] or sorted(log)):
    M = clipe(nn); n = len(M) - 1
    h = pos(M, 'bacia'); fw = M[:, ix['bacia'], :3, 2]; yaw = np.degrees(np.unwrap(np.arctan2(fw[:, 0], -fw[:, 1])))
    def d(f): return tuple(float(np.linalg.norm(pos(M[f], k) - pos(base, k))) for k in ('pe_l', 'pe_r', 'bacia'))
    Rh = M[:, ix['mao_r'], :3, :3]; org = np.einsum('fij,j->fi', Rh, c0) + pos(M, 'mao_r'); tip = org + np.einsum('fij,j->fi', Rh, a) * L
    nos = {}
    for s in ('l', 'r'):
        Hm = M[:, ix[f'mao_{s}']]; off = np.linalg.inv(rest[ix[f'mao_{s}']]) @ np.append(rest[ix[f'medio1_{s}'], :3, 3], 1)
        nos[s] = np.einsum('fij,j->fi', Hm, off)[:, :3]
    print('%-3s %-46s %4d | (%6.2f,%6.2f) %6.1f | %5.2f %5.2f %5.2f     | %5.2f %5.2f %5.2f     | %5.2f (%3d)   | %5.2f (%3d) %5.2f (%3d) | %5.2f' % (
        nn, log[nn]['arquivo'][11:-4][:46], n, h[-1, 0] - h[0, 0], h[-1, 1] - h[0, 1], yaw[-1] - yaw[0], *d(0), *d(n), tip[:, 2].min(), tip[:, 2].argmin(),
        nos['l'][:, 2].min(), nos['l'][:, 2].argmin(), nos['r'][:, 2].min(), nos['r'][:, 2].argmin(), h[:, 2].min()))
