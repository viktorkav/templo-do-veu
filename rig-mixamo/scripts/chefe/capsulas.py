"""Miolo do corpo do chefe: um perfil de raio por osso, sempre dentro da armadura visível.
A medida por malha (vértice mais próximo + normal) subnotifica quando a lâmina está dentro de peças com cascas e cavidades
(joelheira, greva, coxa): ali o vértice mais próximo pode ser uma face interna, virada para a lâmina. O miolo não tem esse engano:
ponto dentro do miolo está dentro do corpo, seja qual for a casca.
Cada osso é cortado em 6 fatias ao longo do eixo; o raio de cada fatia é 0,9 x o percentil 35 da distância ao eixo dos vértices que
o osso domina naquela fatia (fica por dentro da superfície; os ornamentos ficam por fora). Fatia com menos de 15 vértices não entra.
Não há calota nas pontas (a calota do quadril sairia para fora da coxa). As joelheiras entram como esferas na junta do joelho."""
import numpy as np

# (parte, osso de onde sai, osso onde chega, isento para cabo/pomo)
CAPS = [('coxa esquerda', 'femur_l', 'canela_l', False), ('coxa direita', 'femur_r', 'canela_r', False),
        ('canela esquerda', 'canela_l', 'pe_l', False), ('canela direita', 'canela_r', 'pe_r', False),
        ('pé esquerdo', 'pe_l', 'ponta_pe_l', False), ('pé direito', 'pe_r', 'ponta_pe_r', False),
        ('bacia e saiote', 'bacia', 'lombar', False), ('tronco', 'lombar', 'torax', False), ('tronco', 'torax', 'pescoco', False),
        ('cabeça e chifres', 'mascara', 'topo_mascara', False),
        ('braço esquerdo', 'braco_l', 'antebraco_l', False), ('antebraço esquerdo', 'antebraco_l', 'mao_l', True),
        ('braço direito', 'braco_r', 'antebraco_r', True),
        ('joelho esquerdo', 'canela_l', 'canela_l', False), ('joelho direito', 'canela_r', 'canela_r', False)]
K = 6


def _eixo(p, a, b):
    ab = b - a; L2 = max(float(ab @ ab), 1e-12)
    t = ((p - a) @ ab) / L2
    return t, np.linalg.norm(p - a - np.outer(t, ab), axis=1)


def raios(arm, corpo, verbose=False):
    """Perfil [C, K] de raios do miolo, medido na malha em repouso (coordenadas do objeto = do esqueleto). 0 = fatia sem miolo."""
    B = arm.data.bones
    co = np.array([list(v.co) for v in corpo.data.vertices])
    gn = [g.name for g in corpo.vertex_groups]
    dom = np.array([gn[max(v.groups, key=lambda g: g.weight).group] if v.groups else '' for v in corpo.data.vertices])
    out = np.zeros((len(CAPS), K))
    for c, (parte, a, b, _) in enumerate(CAPS):
        pa = np.array(B[a].head_local); pb = np.array(B[b].head_local)
        if a == b:        # esfera na junta (joelheira): vértices da coxa e da canela a até 1,1 m da junta
            lado = a[-2:]; perto = co[np.isin(dom, ('femur' + lado, 'canela' + lado))]
            dj = np.linalg.norm(perto - pa, axis=1); dj = dj[dj < 1.1]
            out[c, :] = 0.9 * float(np.percentile(dj, 35))
        else:
            sel = co[dom == a]
            if len(sel) < 20: continue
            t, d = _eixo(sel, pa, pb)
            for k in range(K):
                m = (t >= k / K) & (t < (k + 1) / K)
                if m.sum() >= 15: out[c, k] = 0.9 * float(np.percentile(d[m], 35))
        if verbose: print('MIOLO %-20s %-12s -> %-12s raios por fatia %s' % (parte, a, b, ' '.join('%.2f' % r for r in out[c])), flush=True)
    return out


def pontas(arm):
    """Extremos dos ossos do miolo no mundo, na pose atual -> (a[C,3], b[C,3])."""
    w = np.array(arm.matrix_world); pb = arm.pose.bones
    a = np.array([list(pb[x[1]].head) for x in CAPS]); b = np.array([list(pb[x[2]].head) for x in CAPS])
    return a @ w[:3, :3].T + w[:3, 3], b @ w[:3, :3].T + w[:3, 3]


def profundidade(p, ca, cb, perfil, folga=None):
    """Quanto cada ponto p[P,3] está dentro do miolo de cada osso -> [P, C] (negativo = fora; -9 = fora do alcance do osso).
    folga[P] soma-se ao raio (o resolvedor pede folga para a lâmina e a guarda)."""
    P = len(p); out = np.full((P, len(CAPS)), -9.0)
    f = np.zeros(P) if folga is None else folga
    for c, (_, a, b, _) in enumerate(CAPS):
        if a == b:
            out[:, c] = perfil[c, 0] + f - np.linalg.norm(p - ca[c], axis=1)
            continue
        if not perfil[c].any(): continue
        t, d = _eixo(p, ca[c], cb[c])
        k = np.clip(np.floor(t * K).astype(int), 0, K - 1); r = perfil[c][k]
        ok = (t >= 0) & (t < 1) & (r > 0)
        out[ok, c] = (r + f - d)[ok]
    return out
