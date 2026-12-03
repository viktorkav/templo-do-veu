"""Altura da ponta e do meio da lâmina, do punho esquerdo e do erro da mão esquerda ao cabo, por clipe de origem."""
import sys, json
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from comum import *
mont = json.loads((D / 'montagem.json').read_text()); PG = mont['pegada']; L = mont['comprimento_lamina_m']
nomes, pais, rest, comp = repouso(); ix = {n: i for i, n in enumerate(nomes)}
a = np.array(PG['lamina']); a /= np.linalg.norm(a); c0 = np.array(PG['centro']) + a * PG['altura_no_cabo']
log = json.loads((D / 'transferencia.json').read_text())
quais = sys.argv[1:] or sorted(log)
for nn in quais:
    M = clipe(nn)
    Rh = M[:, ix['mao_r'], :3, :3]; ph = M[:, ix['mao_r'], :3, 3]
    org = np.einsum('fij,j->fi', Rh, c0) + ph
    d = np.einsum('fij,j->fi', Rh, a)
    tip = org + d * L; mid = org + d * L * .5
    # mão esquerda: centro da pegada e distância ao eixo do cabo
    Lh = M[:, ix['mao_l'], :3, :3]; pl = M[:, ix['mao_l'], :3, 3]
    gl = np.einsum('fij,j->fi', Lh, np.array([0, 0.42, 0.30])) + pl
    v = gl - org; ax = np.einsum('fi,fi->f', v, d); fora = np.linalg.norm(v - ax[:, None] * d, axis=1)
    punho = np.einsum('fij,j->fi', Lh, np.array([0, 0.66, -0.14])) + pl
    print('%s %-42s ponta z min %6.2f (q%3d) max %5.2f | meio z min %5.2f | mão D z min %5.2f | punho E z min %5.2f (q%3d) | mão E ao eixo: fora %4.2f±%4.2f, ao longo %5.2f..%5.2f' % (
        nn, log[nn]['arquivo'][11:-4][:42], tip[:, 2].min(), tip[:, 2].argmin(), tip[:, 2].max(), mid[:, 2].min(), org[:, 2].min(), punho[:, 2].min(), punho[:, 2].argmin(), fora.mean(), fora.std(), -ax.max(), -ax.min()))
    if len(sys.argv) > 1:
        for f in range(len(M)):
            print('    q%3d ponta %s meio z %5.2f mãoD %s dir %s punhoE z %5.2f' % (f, tip[f].round(2), mid[f, 2], org[f].round(2), d[f].round(2), punho[f, 2]))
