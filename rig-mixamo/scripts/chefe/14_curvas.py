"""Curvas de um clipe de origem: pelve (x, y, z), guinada, pés e joelhos, para escolher trecho. Uso: python 14_curvas.py NN [passo]"""
import sys, numpy as np
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from comum import *
nn = sys.argv[1]; passo = int(sys.argv[2]) if len(sys.argv) > 2 else 4
nomes, pais, rest, comp = repouso(); ix = {n: i for i, n in enumerate(nomes)}
M = clipe(nn); N = len(M)
P = M[:, :, :3, 3]
fr = M[:, ix['bacia'], :3, 1]   # eixo Y da bacia
print(nn, 'quadros', N - 1)
print('  q   pelve x     y     z | guin | pe_l y   z  pe_r y   z | joelho l z  r z | mao_r z  mao_l z | cabeca z')
for f in list(range(0, N, passo)) + [N - 1]:
    R3 = M[f, ix['bacia'], :3, :3]; g = np.degrees(np.arctan2(R3[0, 2], -R3[1, 2])) if abs(R3[2, 2]) < 0.99 else 0
    fwd = M[f, ix['bacia'], :3, 2]; g = np.degrees(np.arctan2(fwd[0], -fwd[1]))
    print('%4d %8.2f %6.2f %5.2f | %5.0f | %6.2f %4.2f %6.2f %4.2f | %5.2f %5.2f | %5.2f %5.2f | %5.2f' % (f, *P[f, ix['bacia']], g, P[f, ix['pe_l'], 1], P[f, ix['pe_l'], 2], P[f, ix['pe_r'], 1], P[f, ix['pe_r'], 2],
          P[f, ix['canela_l'], 2], P[f, ix['canela_r'], 2], P[f, ix['mao_r'], 2], P[f, ix['mao_l'], 2], P[f, ix['mascara'], 2]))
