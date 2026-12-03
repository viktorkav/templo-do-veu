"""Acha o eixo do cabo que os clipes Great Sword pressupõem: posição da palma esquerda no referencial da mão direita."""
import numpy as np, json
from pathlib import Path
R = Path(__file__).resolve().parents[3]
D = R / 'rig-mixamo/chefe'
S = 1 / 0.14999859905254792
rep = np.load(D / 'clipes/repouso.npz')
nomes = [str(n).split(':')[1] for n in rep['nomes']]
ix = {n: i for i, n in enumerate(nomes)}
log = json.loads((D / 'transferencia.json').read_text())
def palma(M, lado):
    return (M[:, ix[lado + 'Hand'], :3, 3] + M[:, ix[lado + 'HandMiddle1'], :3, 3]) * .5 * S
todos = []
for nn in sorted(log):
    M = np.load(D / f'clipes/{nn}.npz')['M']
    Rr = M[:, ix['RightHand'], :3, :3]
    Rr = Rr / np.linalg.norm(Rr[:, :, :1], axis=1, keepdims=True)
    v = np.einsum('fji,fj->fi', Rr, palma(M, 'Left') - palma(M, 'Right'))
    d = np.linalg.norm(v, axis=1)
    ok = d < 2.4
    if ok.sum() < 3: print(nn, log[nn]['arquivo'][11:-4][:40], 'sem duas mãos'); continue
    u = v[ok] / d[ok, None]; m = u.mean(0); m /= np.linalg.norm(m)
    ang = np.degrees(np.arccos(np.clip(u @ m, -1, 1)))
    print('%s %-40s 2mãos %3d/%3d dist %.2f±%.2f dir local %s desvio médio %.1f° máx %.1f°' % (nn, log[nn]['arquivo'][11:-4][:40], ok.sum(), len(d), d[ok].mean(), d[ok].std(), m.round(3), ang.mean(), ang.max()))
    if nn in ('27', '28', '31', '33', '38'): todos.append(u)
u = np.concatenate(todos); m = u.mean(0); m /= np.linalg.norm(m)
print('eixo médio (27,28,31,33,38) no referencial da mão direita:', m.round(4), 'desvio médio', np.degrees(np.arccos(np.clip(u @ m, -1, 1))).mean().round(1))
# eixos da mão direita em repouso
rest = rep['rest']
print('mão direita em repouso: X', rest[ix['RightHand'], :3, 0].round(3), 'Y', rest[ix['RightHand'], :3, 1].round(3), 'Z', rest[ix['RightHand'], :3, 2].round(3))
for n in ('RightHand', 'RightHandMiddle1', 'RightHandIndex1', 'RightHandPinky1', 'RightHandThumb1', 'RightHandMiddle2', 'RightHandMiddle3','RightHandMiddle4'):
    q = np.linalg.inv(rest[ix['RightHand']]) @ rest[ix[n]]
    print('  ', n, 'no referencial da mão (m, jogo):', (q[:3, 3] * S).round(3))
