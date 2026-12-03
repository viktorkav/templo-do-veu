"""Comum às etapas do chefe no rig do Mixamo: escala, tabela de nomes, leitura dos clipes transferidos,
decomposição em rotações locais, reamostragem e gravação de ações no esqueleto do jogo."""
import json
import numpy as np
from pathlib import Path

R = Path(__file__).resolve().parents[3]
D = R / 'rig-mixamo/chefe'
ENVIO = json.loads((R / 'rig-mixamo/envio/chefe.json').read_text())
S = 1.0 / ENVIO['escala_de_envio']          # envio (1,80 m) -> jogo (12 m)
ZOFF = ENVIO['bbox_antes'][4]               # o envio assentou a malha em z=0; no jogo o mínimo era este
FPS = 30

DEDOS = {'Thumb': 'polegar', 'Index': 'indicador', 'Middle': 'medio', 'Ring': 'anelar', 'Pinky': 'minimo'}
NOMES = {'Hips': 'bacia', 'Spine': 'lombar', 'Spine1': 'peito', 'Spine2': 'torax', 'Neck': 'pescoco', 'Head': 'mascara',
         'HeadTop_End': 'topo_mascara'}
for lado, s in (('Left', 'l'), ('Right', 'r')):
    NOMES.update({f'{lado}Shoulder': f'clavicula_{s}', f'{lado}Arm': f'braco_{s}', f'{lado}ForeArm': f'antebraco_{s}',
                  f'{lado}Hand': f'mao_{s}', f'{lado}UpLeg': f'femur_{s}', f'{lado}Leg': f'canela_{s}',
                  f'{lado}Foot': f'pe_{s}', f'{lado}ToeBase': f'ponta_pe_{s}', f'{lado}Toe_End': f'biqueira_{s}'})
    for mx, pt in DEDOS.items():
        for k in (1, 2, 3, 4):
            NOMES[f'{lado}Hand{mx}{k}'] = f'{pt}{k}_{s}'


def jogo(nome_mixamo):
    return NOMES[str(nome_mixamo).split(':')[-1]]


def repouso():
    """Nomes (do jogo, na ordem do Mixamo), pais e matrizes de repouso no espaço do mundo, em metros do jogo."""
    z = np.load(D / 'clipes/repouso.npz')
    nomes = [jogo(n) for n in z['nomes']]
    rest = z['rest'].copy()
    rest[:, :3, 3] = rest[:, :3, 3] * S + np.array([0, 0, ZOFF])
    return nomes, [int(p) for p in z['pais']], rest, z['comprimento'] * S


def clipe(nn):
    """Matrizes [quadro, osso, 4, 4] no mundo, em metros do jogo."""
    M = np.load(D / f'clipes/{nn}.npz')['M'].copy()
    M[:, :, :3, 3] = M[:, :, :3, 3] * S + np.array([0, 0, ZOFF])
    return M


# ---------- quaternions (w, x, y, z) em numpy ----------
def mat2quat(m):
    m = np.asarray(m)[..., :3, :3]
    t = m[..., 0, 0] + m[..., 1, 1] + m[..., 2, 2]
    q = np.empty(m.shape[:-2] + (4,))
    w = np.sqrt(np.maximum(0, 1 + t)) / 2
    x = np.sqrt(np.maximum(0, 1 + m[..., 0, 0] - m[..., 1, 1] - m[..., 2, 2])) / 2
    y = np.sqrt(np.maximum(0, 1 - m[..., 0, 0] + m[..., 1, 1] - m[..., 2, 2])) / 2
    z = np.sqrt(np.maximum(0, 1 - m[..., 0, 0] - m[..., 1, 1] + m[..., 2, 2])) / 2
    x = np.copysign(x, m[..., 2, 1] - m[..., 1, 2]); y = np.copysign(y, m[..., 0, 2] - m[..., 2, 0]); z = np.copysign(z, m[..., 1, 0] - m[..., 0, 1])
    q[..., 0], q[..., 1], q[..., 2], q[..., 3] = w, x, y, z
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def quat2mat(q):
    q = np.asarray(q); w, x, y, z = q[..., 0], q[..., 1], q[..., 2], q[..., 3]
    m = np.empty(q.shape[:-1] + (3, 3))
    m[..., 0, 0] = 1 - 2 * (y * y + z * z); m[..., 0, 1] = 2 * (x * y - z * w); m[..., 0, 2] = 2 * (x * z + y * w)
    m[..., 1, 0] = 2 * (x * y + z * w); m[..., 1, 1] = 1 - 2 * (x * x + z * z); m[..., 1, 2] = 2 * (y * z - x * w)
    m[..., 2, 0] = 2 * (x * z - y * w); m[..., 2, 1] = 2 * (y * z + x * w); m[..., 2, 2] = 1 - 2 * (x * x + y * y)
    return m


def continuo(q):
    """Mantém o mesmo hemisfério ao longo do tempo (eixo 0)."""
    q = q.copy()
    for f in range(1, len(q)):
        s = np.sign(np.sum(q[f] * q[f - 1], axis=-1, keepdims=True)); s[s == 0] = 1
        q[f] *= s
    return q


def catmull(x, t):
    """Amostra x[quadro, ...] em tempos fracionários t (quadros) com Catmull-Rom; extremos presos."""
    n = len(x) - 1
    t = np.clip(np.asarray(t, float), 0, n)
    i = np.minimum(np.floor(t).astype(int), n - 1) if n > 0 else np.zeros(len(t), int)
    u = (t - i).reshape((-1,) + (1,) * (x.ndim - 1))
    p0 = x[np.maximum(i - 1, 0)]; p1 = x[i]; p2 = x[np.minimum(i + 1, n)]; p3 = x[np.minimum(i + 2, n)]
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


def catmull_ciclico(x, t):
    """Idem, para clipes cíclicos em que x[0] == x[-1] (período = len(x) - 1)."""
    n = len(x) - 1
    t = np.mod(np.asarray(t, float), n)
    i = np.floor(t).astype(int) % n
    u = (t - np.floor(t)).reshape((-1,) + (1,) * (x.ndim - 1))
    p0 = x[(i - 1) % n]; p1 = x[i]; p2 = x[(i + 1) % n]; p3 = x[(i + 2) % n]
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


def nlerp(a, b, w):
    w = np.asarray(w, float)
    while w.ndim < a.ndim: w = w[..., None]
    s = np.sign(np.sum(a * b, axis=-1, keepdims=True)); s[s == 0] = 1
    q = a * (1 - w) + b * s * w
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


class Movimento:
    """Um clipe decomposto: pelve no mundo (posição e rotação) e rotação local de cada osso (relativa ao pai)."""

    def __init__(self, pos, rot, loc):
        self.pos = pos      # [N, 3] posição da pelve relativa à raiz (mundo = pos + raiz)
        self.rot = rot      # [N, 4] quaternion da pelve no mundo
        self.loc = loc      # [N, osso, 4] quaternion local (pai^-1 * osso); o índice da pelve não é usado
        self.raiz = np.zeros_like(pos)   # deslocamento da raiz no mundo

    @property
    def n(self): return len(self.pos) - 1

    def copia(self):
        m = Movimento(self.pos.copy(), self.rot.copy(), self.loc.copy()); m.raiz = self.raiz.copy(); return m


def decompor(M, pais):
    q = mat2quat(M)
    loc = np.zeros_like(q); loc[..., 0] = 1
    R3 = M[..., :3, :3]
    for b, p in enumerate(pais):
        if p >= 0:
            loc[:, b] = mat2quat(np.einsum('fji,fjk->fik', R3[:, p], R3[:, b]))
    hip = pais.index(-1)
    return Movimento(M[:, hip, :3, 3].copy(), continuo(q[:, hip]), continuo(loc))


def amostra_quat(x, t, ciclico):
    """Catmull-Rom em quaternions x[quadro, ..., 4], com os quatro pontos de controle no hemisfério do ponto central."""
    n = len(x) - 1
    t = np.asarray(t, float)
    if ciclico:
        t = np.mod(t, n); i = np.floor(t).astype(int) % n
        idx = [(i - 1) % n, i, (i + 1) % n, (i + 2) % n]
    else:
        t = np.clip(t, 0, n); i = np.minimum(np.floor(t).astype(int), max(n - 1, 0))
        idx = [np.maximum(i - 1, 0), i, np.minimum(i + 1, n), np.minimum(i + 2, n)]
    u = (t - np.floor(t) if ciclico else t - i).reshape((-1,) + (1,) * (x.ndim - 1))
    p1 = x[idx[1]]
    def alinhado(p):
        s = np.sign(np.sum(p * p1, axis=-1, keepdims=True)); s[s == 0] = 1
        return p * s
    p0, p2, p3 = alinhado(x[idx[0]]), alinhado(x[idx[2]]), alinhado(x[idx[3]])
    q = 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def reamostrar(m, t, ciclico=False):
    f = catmull_ciclico if ciclico else catmull
    return Movimento(f(m.pos, t), continuo(amostra_quat(m.rot, t, ciclico)), continuo(amostra_quat(m.loc, t, ciclico)))


def compor(m, pais, rest):
    """Matrizes no mundo [N, osso, 4, 4] a partir do movimento (comprimentos do repouso)."""
    N = len(m.pos); nb = len(pais)
    P = np.zeros((N, nb, 4, 4)); P[..., 3, 3] = 1
    hip = pais.index(-1)
    Rl = quat2mat(m.loc)
    for b, p in enumerate(pais):
        if p < 0:
            P[:, b, :3, :3] = quat2mat(m.rot); P[:, b, :3, 3] = m.pos
        else:
            off = np.linalg.inv(rest[p])[:3, :] @ rest[b][:, 3]      # posição do osso no referencial do pai (repouso)
            P[:, b, :3, :3] = P[:, p, :3, :3] @ Rl[:, b]
            P[:, b, :3, 3] = np.einsum('fij,j->fi', P[:, p, :3, :3], off) + P[:, p, :3, 3]
    return P

