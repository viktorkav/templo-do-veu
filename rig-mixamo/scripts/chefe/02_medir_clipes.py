"""Mede cada clipe transferido (escala do jogo): deslocamento, giro, alturas, distância entre as mãos,
e a diferença das poses inicial e final contra a guarda (Great Sword Idle q0). Uso: python3 02_medir_clipes.py"""
import numpy as np, json
from pathlib import Path
R = Path(__file__).resolve().parents[3]
D = R / 'rig-mixamo/chefe'
S = 1 / 0.14999859905254792
rep = np.load(D / 'clipes/repouso.npz')
nomes = [str(n).split(':')[1] for n in rep['nomes']]
ix = {n: i for i, n in enumerate(nomes)}
log = json.loads((D / 'transferencia.json').read_text())
def P(M, n): return M[:, ix[n], :3, 3] * S
def rel(M, f):
    p = M[f, :, :3, 3] * S
    h = p[ix['Hips']]
    # remove guinada da pelve
    fw = M[f, ix['Hips'], :3, 2]  # eixo Z local da pelve aponta para a frente no Mixamo
    a = np.arctan2(fw[0], -fw[1])
    c, s = np.cos(-a), np.sin(-a)
    q = p - h
    return np.stack([c * q[:, 0] - s * q[:, 1], s * q[:, 0] + c * q[:, 1], q[:, 2]], 1), h, a
guard = np.load(D / 'clipes/27.npz')['M']
g0, gh, ga = rel(guard, 0)
print('guarda: pelve', gh.round(2), 'guinada', round(np.degrees(ga), 1))
print('%-3s %-46s %4s %6s | %-22s %6s | %11s | %5s %5s %5s %5s | %5s %5s | %5s %5s' % ('nn', 'clipe', 'q', 's', 'desloc. final (x,y)', 'giro', 'pelve z', 'mãoE', 'mãoD', 'péE', 'péD', 'dmin', 'dmed', 'Δini', 'Δfim'))
out = {}
for nn in sorted(log):
    M = np.load(D / f'clipes/{nn}.npz')['M']
    n = len(M) - 1
    h = P(M, 'Hips'); lh = P(M, 'LeftHand'); rh = P(M, 'RightHand'); lf = P(M, 'LeftToeBase'); rf = P(M, 'RightToeBase')
    la = P(M, 'LeftFoot'); ra = P(M, 'RightFoot')
    fw = M[:, ix['Hips'], :3, 2]
    yaw = np.degrees(np.unwrap(np.arctan2(fw[:, 0], -fw[:, 1])))
    d = np.linalg.norm(lh - rh, axis=1)
    a0, _, _ = rel(M, 0); a1, _, _ = rel(M, n)
    di = np.abs(a0 - g0).max(); df = np.abs(a1 - g0).max()
    out[nn] = dict(q=n, desloc=(h[-1] - h[0])[:2].round(2).tolist(), giro=round(float(yaw[-1] - yaw[0]), 1))
    print('%-3s %-46s %4d %6.2f | (%6.2f,%6.2f) max %5.2f %6.1f | %5.2f %5.2f | %5.2f %5.2f %5.2f %5.2f | %5.2f %5.2f | %5.2f %5.2f' % (
        nn, log[nn]['arquivo'][11:-4][:46], n, n / 30, h[-1, 0] - h[0, 0], h[-1, 1] - h[0, 1], np.linalg.norm((h - h[0])[:, :2], axis=1).max(), yaw[-1] - yaw[0],
        h[:, 2].min(), h[:, 2].max(), lh[:, 2].min(), rh[:, 2].min(), min(lf[:, 2].min(), la[:, 2].min()), min(rf[:, 2].min(), ra[:, 2].min()), d.min(), d.mean(), di, df))
