"""Procura a orientação constante da lâmina na mão direita (até 14 graus da atual) que mais baixa a varrida agachada (clipe 72)
sem a ponta atravessar o piso nos outros clipes do conjunto e mantendo a mão esquerda no cabo no clipe de duas mãos (35)."""
import sys, json
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from comum import *
mont = json.loads((D / 'montagem.json').read_text()); PG = mont['pegada']; L = mont['comprimento_lamina_m']
nomes, pais, rest, comp = repouso(); ix = {n: i for i, n in enumerate(nomes)}
a0 = np.array([0.93, 0.10, -0.33]); a0 /= np.linalg.norm(a0)
centro = np.array(PG['centro']); alt = PG['altura_no_cabo']
USADOS = ['49', '50', '42', '41', '79', '80', '74', '78', '72', '43', '35', '40', '45', '55']
dados = {nn: clipe(nn) for nn in USADOS}
def lamina(M, a):
    Rh = M[:, ix['mao_r'], :3, :3]; org = np.einsum('fij,j->fi', Rh, centro + a * alt) + M[:, ix['mao_r'], :3, 3]
    d = np.einsum('fij,j->fi', Rh, a); return org, org + d * L
def avaliar(a):
    org, tip = lamina(dados['72'], a)
    p90 = org + (tip - org) * 0.914
    passe1 = p90[18:22, 2]; passe2 = p90[27:35, 2]
    piso = min(lamina(dados[nn], a)[1][:, 2].min() for nn in USADOS if nn not in ('55',))
    M = dados['35']; o, t = lamina(M, a); d = (t - o) / L
    gl = np.einsum('fij,j->fi', M[:, ix['mao_l'], :3, :3], np.array([0, 0.42, 0.30])) + M[:, ix['mao_l'], :3, 3]
    v = gl - o; fora = np.linalg.norm(v - np.einsum('fi,fi->f', v, d)[:, None] * d, axis=1).mean()
    return passe1, passe2, piso, fora
# base ortonormal em torno de a0
u = np.cross(a0, [0, 1, 0]); u /= np.linalg.norm(u); w = np.cross(a0, u)
res = []
for ang in np.arange(0, 14.1, 2):
    for az in (np.arange(0, 360, 20) if ang > 0 else [0]):
        t = np.radians(ang); p = np.radians(az)
        a = a0 * np.cos(t) + (u * np.cos(p) + w * np.sin(p)) * np.sin(t)
        p1, p2, piso, fora = avaliar(a)
        res.append((ang, az, a, p1, p2, piso, fora))
p1, p2, piso, fora = avaliar(a0)
print('atual %s: passe 1 (q18-21) alt. do ponto a 90%%: %s | passe 2 (q27-34): %s | ponta mínima nos outros clipes %.2f | mão E fora do cabo (35) %.2f' % (a0.round(3), p1.round(2), p2.round(2), piso, fora))
ok = [r for r in res if r[5] >= 0.30 and r[6] <= 0.55]
for r in sorted(ok, key=lambda r: r[4].max())[:8]:
    print('ang %2d az %3d eixo %s: passe 1 %s | passe 2 máx %.2f mín %.2f | ponta mín %.2f | mão E fora %.2f' % (r[0], r[1], r[2].round(3), r[3].round(2), r[4].max(), r[4].min(), r[5], r[6]))
print('--- melhores para o passe 1 no eixo (q18):')
for r in sorted(ok, key=lambda r: r[3][0])[:5]:
    print('ang %2d az %3d eixo %s: passe 1 %s | passe 2 máx %.2f | ponta mín %.2f | mão E fora %.2f' % (r[0], r[1], r[2].round(3), r[3].round(2), r[4].max(), r[5], r[6]))
