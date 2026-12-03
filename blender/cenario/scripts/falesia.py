"""Falésia contínua da caverna.

Uma só superfície por parede, sem peça solta: leitos de espessura desigual que mergulham com a
dobra, cortados por duas famílias de juntas oblíquas. Cada bloco entre juntas é um plano de fratura
com a sua inclinação; a malha é uma grade cujos vértices são levados até as juntas e os planos de
acamamento, de modo que cada degrau tem um espelho de poucos centímetros e a quina fica viva. A
crista arredonda para trás e vira o topo do maciço.

Cada tramo é uma única ilha de UV2: o lightmap do jogo dá 64 × 64 texels por malha e centenas de
ilhas pequenas viravam retalhos de luz.
"""

from functools import lru_cache
import math
import random

import numpy as np

import rocha_viva as rv

R = "rocha"
DU = 21.5 / 48  # passo ao longo da parede; os tramos de 21,5 m dividem em 48
ZB = -2.2  # a malha começa abaixo do leque de detritos
EPS = 0.03
ESPELHO = 0.11  # largura do espelho de um degrau
VIVA = math.cos(math.radians(30))  # acima deste ângulo a aresta não é suavizada
RELEVO = 0.8  # metros entre vale e crista da banda larga do escaneamento
ENTRADA = 2  # terceiro valor de rear: a parede transversal da entrada, com o vão da porta
PORTA = (6.3, 9.0)  # meia largura e altura do vão
GALERIA = 33.75  # a rocha não entra na arcada abaixo de 10 m
INCLINA = 0.16  # acima do guarda-corpo a rocha só avança isto por metro de altura (9°)
BALANCO = 0.9  # metros que um bloco pode avançar sem apoio no leito de baixo


def linha(x, step, seed):
    """escarpa_exposta.line para vetores: perfil linear por trechos com os mesmos nós."""
    x = np.asarray(x, dtype="d")
    i = np.floor(x / step).astype(np.int64)
    t = x / step - i
    lo = int(i.min())
    hi = int(i.max()) + 1
    knots = np.array([random.Random(seed + k * 773).uniform(-1, 1) for k in range(lo, hi + 1)])
    return knots[i - lo] * (1 - t) + knots[i - lo + 1] * t


def dobra(u, side, rear):
    # Na parede da entrada, vista de frente e de longe, os leitos mergulham mais: linhas quase
    # horizontais liam como fiadas de alvenaria.
    gain = 2.3 if rear == ENTRADA else 1.0
    return gain * (1.5 * linha(u, 26, 112 + side + 5 * int(rear)) + 0.4 * linha(u, 7.3, 582 + side))


def topo(u, side, rear):
    salt = 354 + side * 19 + 911 * int(rear)
    if rear == ENTRADA:
        return 50 + 9 * np.minimum(1.0, np.abs(u) / 30) + 5 * linha(u, 9, salt + 1)
    if rear:
        shoulder = np.minimum(1.0, np.abs(u) / 25)
        return 23 + 13 * shoulder + 6 * linha(u, 9, salt + 1)
    arena = np.clip((u + 39) / 26, 0, 1)
    return 32 - 8 * arena + 5.9 * linha(u, 13, salt + 1) + 2.4 * linha(u, 4.8, salt + 2)


def frente(u, z, side, rear):
    """escarpa_exposta.front_depth para vetores. É a superfície da colisão."""
    salt = 354 + side * 19 + 911 * int(rear)
    if rear == ENTRADA:
        # Parede da entrada, medida para −Y. Fica aquém do fim das paredes laterais (y = −106,5).
        folded = u + 0.24 * z
        return 101.5 + 1.2 * linha(u, 14, salt) + 0.02 * z + 1.4 * linha(folded, 9.7, 271) + 0.6 * linha(folded, 4.2, 195)
    if rear:
        base = 66 - 7 * np.minimum(1.0, np.abs(u) / 25) + 1.9 * linha(u, 14, salt)
    else:
        base = 38.4 + 2.2 * linha(u, 22, salt)
    folded = u + (0.24 if rear else 0.38 * side) * z
    return base + 0.038 * z + 2.7 * linha(folded, 9.7, 271 + side) + 1.1 * linha(folded, 4.2, 195 + side)


@lru_cache(maxsize=None)
def estrutura(side, rear):
    """Leitos e blocos de uma parede. Coordenadas: u ao longo, s = z − dobra(u)."""
    rnd = random.Random(7741 + 31 * side + 977 * int(rear))
    ua, ub = (-70.0, 70.0) if rear else (-130.0, 92.0)
    seed = 17.3 * side + 53.9 * int(rear)
    beds = []
    s = -9.0
    previous = None
    while s < 78:
        kind = rnd.choices(("medio", "grosso", "macico"), (0.36, 0.40, 0.24))[0]
        if kind == previous == "medio":
            kind = "grosso"
        previous = kind
        t = {"medio": rnd.uniform(2.1, 3.1), "grosso": rnd.uniform(3.4, 5.6), "macico": rnd.uniform(6.0, 9.2)}[kind]
        ledge = {"medio": 0.30, "grosso": -0.05, "macico": -0.38}[kind] + rnd.uniform(-0.16, 0.16)
        family = rnd.choices((0, 1, 2), (0.42, 0.40, 0.18))[0]
        slope = (rnd.uniform(0.20, 0.42), rnd.uniform(-0.48, -0.24), rnd.uniform(-0.07, 0.07))[family]
        mid = s + t * 0.5
        # Espaçamento de junta muito desigual: blocos de 3 m ao lado de panos de mais de 20 m.
        joints = [ua - rnd.uniform(0, 6)]
        while joints[-1] < ub:
            ratio = (rnd.uniform(0.7, 1.4), rnd.uniform(1.4, 3.2), rnd.uniform(3.2, 6.5))[rnd.choices((0, 1, 2), (0.34, 0.40, 0.26))[0]]
            joints.append(joints[-1] + min(27.0, max(2.7, t * ratio)))
        joints = np.array(joints)
        centre = (joints[:-1] + joints[1:]) * 0.5
        width = joints[1:] - joints[:-1]
        n = len(centre)
        mass = 2 * rv.ruido(centre / 15.0 + seed, np.full(n, mid / 24.0 + 3.3)) - 1
        mass2 = 2 * rv.ruido(centre / 5.3 + seed + 40, np.full(n, mid / 9.0 + 8.1)) - 1
        big = 2.3 if rear == ENTRADA else 1.25
        off = ledge - big * mass - 0.34 * mass2 + np.array([rnd.uniform(-0.22, 0.22) for _ in range(n)])
        # Blocos que caíram deixam um nicho; alguns ficaram salientes.
        for j in range(n):
            roll = rnd.random()
            if roll < 0.07:
                off[j] += rnd.uniform(0.6, 1.15)
            elif roll < 0.12:
                off[j] -= rnd.uniform(0.35, 0.7)
        tu = np.array([rnd.uniform(-0.24, 0.24) for _ in range(n)])
        tu = np.clip(tu, -1.5 / width, 1.5 / width)
        ts = np.array([rnd.uniform(-0.13, 0.17) for _ in range(n)])
        ts = np.clip(ts, -0.9 / t, 0.9 / t)
        # A crista quebra pelos planos de acamamento e pelas juntas: no leito que a linha do topo
        # atravessa, cada bloco está inteiro ou caiu.
        target = topo(centre, side, rear) - dobra(centre, side, rear)
        target = target + np.array([rnd.uniform(-4.2, 1.2) for _ in range(n)])
        exist = target >= s + 0.55 * t
        beds.append(
            dict(
                lo=s, hi=s + t, mid=mid, slope=slope, joints=joints, off=np.clip(off, -1.75 * big / 1.25, 1.55 * big / 1.25), tu=tu, ts=ts,
                exist=exist, qc=centre, target=target,
                shade=np.array([rnd.uniform(0.90, 1.07) for _ in range(n)]) * rnd.uniform(0.93, 1.06),
            )
        )
        s += t
    if rear != ENTRADA:
        beds = subdivide(beds, side, rear)
    bounds = np.array([b["lo"] for b in beds] + [beds[-1]["hi"]])
    return beds, bounds


def subdivide(parents, side, rear):
    """Lâminas e subjuntas dentro de cada leito.

    Os leitos de 2 a 9 m com blocos de 3 a 27 m davam bancadas contínuas e uma crista de trechos
    retos. Cada leito grosso ganha planos de acamamento internos e cada bloco, juntas secundárias de
    1,9 a 10 m. Metade dos sub-blocos fica no plano do bloco (a junta não aparece); os outros
    recuam, avançam ou deixam um nicho. Na crista cada sub-bloco existe ou caiu por conta própria,
    e nenhum fica no ar: quem não tem apoio no leito de baixo cai junto.
    """
    rnd = random.Random(55021 + 31 * side + 977 * int(rear))
    beds = []
    for b in parents:
        t = b["hi"] - b["lo"]
        if t >= 6.4 and rnd.random() < 0.85:
            cuts = [rnd.uniform(0.30, 0.36), rnd.uniform(0.64, 0.70)]
        elif t >= 4.1 and rnd.random() < 0.8:
            cuts = [rnd.uniform(0.45, 0.55)]
        else:
            cuts = []
        levels = [b["lo"]] + [b["lo"] + f * t for f in cuts] + [b["hi"]]
        pj = b["joints"]
        for lo, hi in zip(levels, levels[1:]):
            joints = [pj[0]]
            parent = []
            for j in range(len(pj) - 1):
                pos = pj[j]
                while True:
                    step = (rnd.uniform(1.9, 3.2), rnd.uniform(3.2, 5.5), rnd.uniform(5.5, 10.0))[
                        rnd.choices((0, 1, 2), (0.42, 0.38, 0.20))[0]
                    ]
                    if pj[j + 1] - (pos + step) < 1.9:
                        break
                    pos += step
                    joints.append(pos)
                    parent.append(j)
                joints.append(pj[j + 1])
                parent.append(j)
            parent = np.array(parent)
            n = len(parent)
            delta = np.zeros(n)
            for i in range(n):
                roll = rnd.random()
                if roll < 0.50:
                    continue
                if roll < 0.78:
                    delta[i] = rnd.uniform(-0.38, 0.38)
                elif roll < 0.85:
                    delta[i] = rnd.uniform(0.40, 0.85)  # bloco que caiu: nicho
                elif roll < 0.93:
                    delta[i] = -rnd.uniform(0.25, 0.60)  # bloco saliente
            wants = b["target"][parent] + np.array([rnd.uniform(-2.6, 2.6) for _ in range(n)]) >= lo + 0.5 * (hi - lo)
            # Nos cantos da abside (fim das paredes laterais e pontas do fundo, atrás delas) a
            # crista fica como era: mais baixa, deixava à vista um pedaço do fundo sem luz assada.
            centre = (np.array(joints)[:-1] + np.array(joints)[1:]) * 0.5
            lock = (np.abs(centre) > 36.0) if rear else (centre > 50.0)
            wants = np.where(lock, b["exist"][parent], wants)
            beds.append(
                dict(
                    lo=lo, hi=hi, mid=b["mid"], slope=b["slope"], joints=np.array(joints), off=b["off"][parent] + delta,
                    tu=b["tu"][parent], ts=b["ts"][parent], qc=b["qc"][parent], exist=wants, lock=lock,
                    shade=b["shade"][parent] * np.array([rnd.uniform(0.95, 1.05) for _ in range(n)]),
                )
            )
    for k in range(1, len(beds)):
        b, below = beds[k], beds[k - 1]
        level = b["lo"] - 0.02
        for i in np.nonzero(b["exist"] & ~b["lock"])[0]:
            q = np.arange(b["joints"][i] + 0.15, b["joints"][i + 1] - 0.14, 0.3)
            u = q + b["slope"] * (b["lo"] - b["mid"])
            qq = u - below["slope"] * (level - below["mid"])
            j = np.clip(np.searchsorted(below["joints"], qq, side="right") - 1, 0, len(below["joints"]) - 2)
            if (~below["exist"][j]).sum() * 0.3 > BALANCO:
                b["exist"][i] = False
        # Um sub-bloco estreito sozinho no alto, sem vizinho de nenhum lado, lia como um cubo
        # pousado na crista.
        e = b["exist"].copy()
        width = np.diff(b["joints"])
        for i in np.nonzero(e)[0]:
            left = e[i - 1] if i > 0 else True
            right = e[i + 1] if i + 1 < len(e) else True
            if not left and not right and width[i] < 5.0 and not b["lock"][i]:
                b["exist"][i] = False
    # Onde a crista coincide com o topo de um leito inteiro ela saía reta por 20 m. De cima para
    # baixo, parte dos sub-blocos expostos (sem nada em cima) cai e abre entalhes de um leito.
    for k in range(len(beds) - 2, 0, -1):
        b, above = beds[k], beds[k + 1]
        level = b["hi"] + 0.02
        width = np.diff(b["joints"])
        for i in np.nonzero(b["exist"] & ~b["lock"])[0]:
            q = np.arange(b["joints"][i] + 0.15, b["joints"][i + 1] - 0.14, 0.3)
            u = q + b["slope"] * (b["hi"] - b["mid"])
            qq = u - above["slope"] * (level - above["mid"])
            j = np.clip(np.searchsorted(above["joints"], qq, side="right") - 1, 0, len(above["joints"]) - 2)
            if not above["exist"][j].any() and rnd.random() < 0.22:
                b["exist"][i] = False
        e = b["exist"].copy()
        for i in np.nonzero(e)[0]:
            left = e[i - 1] if i > 0 else True
            right = e[i + 1] if i + 1 < len(e) else True
            if not left and not right and width[i] < 5.0 and not b["lock"][i]:
                b["exist"][i] = False
    return beds


@lru_cache(maxsize=None)
def fendas_de(side, rear):
    rnd = random.Random(8803 + 17 * side + 311 * int(rear))
    u, end = ((-70.0, 70.0) if rear else (-110.0, 75.0))
    u += rnd.uniform(2, 10)
    out = []
    while u < end:
        start = -5.0 if rnd.random() < 0.6 else rnd.uniform(4, 17)
        out.append((u, rnd.uniform(-0.22, 0.22), rnd.uniform(1.1, 3.0), rnd.uniform(0.7, 1.9), start))
        u += rnd.uniform(7, 21)
    return out


def fendas(side, rear, U, Z):
    """Juntas mestras: fendas a prumo, de 1 a 3 m de largura, que atravessam vários leitos. Sem
    elas a parede era só linhas horizontais e, de frente, lia como uma escadaria de fiadas."""
    F = np.zeros(np.shape(U), "d")
    if rear == ENTRADA:
        return F
    for u0, slope, width, depth, start in fendas_de(side, rear):
        x = U - u0 - slope * Z + 0.9 * (rv.ruido(Z * 0.30 + u0 * 1.7, np.full(np.shape(U), 0.5)) - 0.5)
        gain = 0.6 + 0.8 * rv.ruido(Z * 0.12 + u0, np.full(np.shape(U), 3.3))
        F += depth * gain * np.clip((width / 2 - np.abs(x)) / 0.4, 0, 1) * np.clip((Z - start) / 2.5, 0, 1)
    return F


def leito(bounds, S):
    return np.clip(np.searchsorted(bounds, S, side="right") - 1, 0, len(bounds) - 2)


def campo(side, rear, U, S, snap=None):
    """Recuo do bloco em (u, s) → (recuo, tom, aresta). Com snap=(du, ds) os pontos vizinhos de uma
    junta são levados até ela; devolve também U e S ajustados."""
    beds, bounds = estrutura(side, rear)
    U = np.array(U, dtype="d")
    S = np.array(S, dtype="d")
    edge = np.zeros(U.shape, "f")
    NBF = np.zeros(U.shape, "d")
    NBE = np.zeros(U.shape, bool)
    if snap is not None:
        _, ds = snap
        k = leito(bounds, S)
        lo = bounds[k]
        hi = bounds[k + 1]
        sa = S - lo
        sb = hi - S
        top = sb <= ds * 0.5
        down = ~top & (sa < ds * 0.5)
        riser = ~top & ~down & (sa < ds * 1.5)
        # Sc, Uc: as mesmas juntas na carta do lightmap, com o espelho reduzido a 6 mm. O jogo dá
        # 64 × 64 texels por malha; com o espelho do tamanho de um texel, a luz de uma face de lado
        # vazava como uma tira clara sobre a frente da rocha.
        Sc = np.where(top, hi - 0.004, np.where(down, lo - 0.002, np.where(riser, lo + 0.002, S)))
        # A largura do espelho varia de ponto a ponto: a quina do degrau fica lascada, ora viva,
        # ora em chanfro, e a luz rasante não desenha tiras retas.
        esp = ESPELHO * (0.6 + 2.8 * rv.ruido(U * 0.9 + 13.0, S * 0.9 + 7.0))
        S = np.where(top, hi - EPS, np.where(down, lo - EPS, np.where(riser, lo + esp, S)))
        Uc = U.copy()
        edge = np.where(top | down, 1.0, np.where(riser, 0.75, edge)).astype("f")
    k = leito(bounds, S)
    F = np.zeros(U.shape, "d")
    shade = np.ones(U.shape, "f")
    for kk in np.unique(k):
        m = k == kk
        bed = beds[kk]
        q = U[m] - bed["slope"] * (S[m] - bed["mid"])
        joints = bed["joints"]
        j = np.clip(np.searchsorted(joints, q, side="right") - 1, 0, len(joints) - 2)
        if snap is not None:
            du = snap[0][m] if isinstance(snap[0], np.ndarray) else snap[0]
            qa = q - joints[j]
            qb = joints[j + 1] - q
            ahead = qb <= du * 0.5
            behind = ~ahead & (qa < du * 0.5)
            riser = ~ahead & ~behind & (qa < du * 1.5)
            qc = np.where(ahead, joints[j + 1] - 0.004, np.where(behind, joints[j] - 0.002, np.where(riser, joints[j] + 0.002, q)))
            Uc[m] = qc + bed["slope"] * (Sc[m] - bed["mid"])
            esp = ESPELHO * (0.6 + 2.8 * rv.ruido(U[m] * 0.9 + 3.0, S[m] * 0.9 + 29.0))
            q = np.where(ahead, joints[j + 1] - EPS, np.where(behind, joints[j] - EPS, np.where(riser, joints[j] + esp, q)))
            j = np.clip(np.searchsorted(joints, q, side="right") - 1, 0, len(joints) - 2)
            U[m] = q + bed["slope"] * (S[m] - bed["mid"])
            edge[m] = np.maximum(edge[m], np.where(ahead | behind, 1.0, np.where(riser, 0.75, 0.0)))
            # Vizinho do outro lado da junta, para a coluna colada a ela: se o bloco deste ponto
            # caiu e o vizinho ficou, o ponto vira o fundo da face lateral do vizinho.
            nb = np.where(riser, j - 1, np.where(ahead | behind, j + 1, -1))
            ok = (nb >= 0) & (nb <= len(joints) - 2)
            nbc = np.clip(nb, 0, len(joints) - 2)
            NBF[m] = bed["off"][nbc] + bed["tu"][nbc] * (q - bed["qc"][nbc]) + bed["ts"][nbc] * (S[m] - bed["mid"])
            NBE[m] = ok & bed["exist"][nbc]
        F[m] = bed["off"][j] + bed["tu"][j] * (q - bed["qc"][j]) + bed["ts"][j] * (S[m] - bed["mid"])
        shade[m] = bed["shade"][j]
    if snap is not None:
        return F, shade, edge, U, S, np.stack((Uc, Sc), -1), NBF, NBE
    return F, shade, edge


def presente(side, rear, U, S):
    """O bloco que contém (u, s) existe? Acima da crista os blocos caíram."""
    beds, bounds = estrutura(side, rear)
    k = leito(bounds, S)
    out = np.zeros(U.shape, bool)
    for kk in np.unique(k):
        m = k == kk
        bed = beds[kk]
        q = U[m] - bed["slope"] * (S[m] - bed["mid"])
        j = np.clip(np.searchsorted(bed["joints"], q, side="right") - 1, 0, len(bed["joints"]) - 2)
        out[m] = bed["exist"][j]
    return out, k


def sobra(side, rear, U, S):
    """(altura acima do topo da rocha, distância até o topo) em cada ponto. Só uma é positiva."""
    _, bounds = estrutura(side, rear)
    inside, k = presente(side, rear, U, S)
    # Dentro da rocha: o bloco de cima existe? Se não, este é o topo.
    above, _ = presente(side, rear, U, bounds[k + 1] + EPS)
    under = np.where(inside & ~above, bounds[k + 1] - S, 99.0)
    over = np.zeros(U.shape, "d")
    probe = np.array(S, dtype="d")
    open_ = ~inside
    for _ in range(24):
        if not open_.any():
            break
        kk = leito(bounds, probe)
        floor = bounds[kk]
        over = np.where(open_, S - floor, over)
        probe = np.where(open_, floor - EPS, probe)
        below, _ = presente(side, rear, U, probe)
        open_ = open_ & ~below
    return over, under


def profundidade(side, rear, u, z):
    """Profundidade da rocha sem o relevo fino. Usada pelo leque de detritos e pelo assentamento."""
    u = np.atleast_1d(np.asarray(u, dtype="d"))
    z = np.atleast_1d(np.asarray(z, dtype="d"))
    F, _, _ = campo(side, rear, u, z - dobra(u, side, rear))
    D = frente(u, z, side, rear) + F + fendas(side, rear, u, z)
    if not rear:
        D = np.maximum(D, GALERIA - INCLINA * np.maximum(0.0, z - 16.4))
    return D


def linhas(top):
    zs = [ZB]
    while zs[-1] < top:
        z = zs[-1]
        zs.append(z + (0.40 if z < 15 else 0.47 if z < 24 else 0.56))
    return np.array(zs)


@lru_cache(maxsize=None)
def grade(side, rear):
    """Grade inteira de uma parede: posições, normais por canto, UV, cor e os parâmetros da ilha."""
    if rear == ENTRADA:
        # Vista de longe (a luta olha para cá a mais de 100 m): grade de 0,9 m, com colunas e
        # uma linha exatamente na moldura do vão.
        half, lintel = PORTA
        cols = np.concatenate((np.linspace(-44, -half, 43), np.linspace(-half, half, 15)[1:], np.linspace(half, 44, 43)[1:]))
        rows = list(np.linspace(-3.0, lintel, 16))
        top = float(topo(cols, side, rear).max()) + 9.5
        while rows[-1] < top:
            rows.append(rows[-1] + (0.85 if rows[-1] < 30 else 1.1))
        rows = np.array(rows)
    elif rear:
        cols = np.linspace(-48.0, 48.0, 4 * 54 + 1)
        rows = linhas(float(topo(cols, side, rear).max()) + 9.5)
    else:
        cols = np.concatenate(([-106.5, -106.0, -105.5], -105 + DU * np.arange(8 * 48 + 1), [68.0, 68.5]))
        rows = linhas(float(topo(cols, side, rear).max()) + 9.5)
    U0, Z0 = np.meshgrid(cols, rows)
    du = np.gradient(cols)[None, :].repeat(len(rows), 0)
    dz = np.gradient(rows)[:, None].repeat(len(cols), 1)
    F, shade, edge, U, S, CH, NBF, NBE = campo(side, rear, U0, Z0 - dobra(U0, side, rear), snap=(du, dz))
    # As pontas da parede não se deslocam: o tramo vizinho e a parede do fundo encostam nelas.
    U[:, 0] = U0[:, 0]
    U[:, -1] = U0[:, -1]
    CH[:, 0, 0] = U0[:, 0]
    CH[:, -1, 0] = U0[:, -1]
    door = np.zeros(U0.shape, bool)
    if rear == ENTRADA:
        # O vão e a sua moldura ficam na grade, planos: o portal encosta neles.
        door = (np.abs(U0) <= PORTA[0] + 1e-6) & (Z0 <= PORTA[1] + 1e-6)
        U = np.where(door, U0, U)
        CH[..., 0] = np.where(door, U0, CH[..., 0])
        CH[..., 1] = np.where(door, Z0 - dobra(U0, side, rear), CH[..., 1])
        S = np.where(door, Z0 - dobra(U0, side, rear), S)
        F = np.where(door, 0.0, F)
        edge = np.where(door, 0.0, edge).astype("f")
    Z = S + dobra(U, side, rear)
    F = F + fendas(side, rear, U, Z)
    if rear != ENTRADA:
        # À altura do herói a rocha não passa à frente da colisão (front_depth − 1,15).
        F = np.where(Z < 3.6, np.maximum(F, -1.05), F)
    D = frente(U, Z, side, rear) + F
    if rear == ENTRADA:
        # Sem colisão própria: grandes contrafortes e reentrâncias, legíveis a 100 m.
        D = D + 4.4 * (rv.ruido(U / 23.0 + 7.7, Z / 41.0 + 2.9) - 0.5) * (~door)
    # A banda larga do escaneamento desloca a malha com a mesma UV que leva o mapa normal nas
    # faces voltadas para a nave.
    shift = 0.37 * side + 0.11 * int(rear)
    relief = rv.amostra(rv.relevo(), U / rv.TILE + shift, Z / rv.TILE) * RELEVO
    D = D + relief * (1 - 0.6 * edge)
    # Topo: a quina de cima arredonda pouco; o que está acima da rocha deita para trás e vira o
    # topo do maciço, que sobe devagar e some no escuro.
    over, under = sobra(side, rear, U, S)
    if rear == ENTRADA:
        t = np.clip(1 - under / 1.1, 0, 1)
        D = D + 0.55 * t * t
        D = D + np.where(over > 0, 0.45 + 1.7 * (1 - np.exp(-over / 0.7)) + 0.30 * over, 0.0)
        Z = np.where(over > 0, Z - 0.90 * over, Z)
        wall = np.zeros(U.shape, bool)
    else:
        # A quina do topo é viva (o arredondado de 1,1 m fazia cada bancada ler como um rolo);
        # só em trechos ela está lascada.
        D = D + 0.30 * rv.passo(0.60, 0.90, rv.ruido(U * 0.45 + 31.0, S * 0.45 + 5.0)) * (under < 0.3)
        # Onde o bloco caiu fica um patamar de 2,2 a 3,1 m de fundo e, atrás dele, um coto baixo.
        # Todos os pontos do bloco caído recuam o mesmo: com recuos diferentes por linha a malha
        # torcia e o canto do vizinho fechava num triângulo inclinado (a "lasca plana solta").
        # A coluna colada à junta de um vizinho que ficou guarda a altura: é o fundo da face
        # lateral dele, a prumo.
        ghost = over > 0
        wall = ghost & NBE
        step = 2.2 + 0.9 * rv.ruido(U * 0.13 + 3.0, np.full(U.shape, 0.5))
        stump = 0.35 * np.minimum(over, 2.6) + 0.06 * np.maximum(0.0, over - 2.6)
        back = np.where(ghost, step + 0.5 * np.maximum(0.0, over - 2.6), 0.0)
        D = D + np.where(wall, back + np.maximum(0.0, NBF - F), back)
        Z = np.where(wall, Z, np.where(ghost, Z - over + stump, Z))
    alive = over <= 0
    if not rear:
        # A rocha é a parede de fundo da arcada e do balcão (piso a 14,75 m, guarda-corpo até
        # ~16 m). Acima deles só avança 9° e por inteiro: o limite antigo (1,3 m por metro até
        # 19,5 m, livre daí para cima) deixava lajes em balanço sobre a galeria.
        lean = np.maximum(0.0, Z - 16.4)
        limit = GALERIA + relief * (0.05 + 0.40 * np.clip(lean / 1.5, 0, 1)) - INCLINA * lean
        soft = 0.32 * np.clip((Z - 16.6) / 2.5, 0, 1)
        D = np.where(D < limit, limit + soft * (D - limit), D)
    if rear == ENTRADA:
        P = np.stack((U, -D, Z), axis=-1)
        inward = np.array((0, 1, 0), dtype="d")
    elif rear:
        P = np.stack((U, D, Z), axis=-1)
        inward = np.array((0, -1, 0), dtype="d")
    else:
        P = np.stack((side * D, U, Z), axis=-1)
        inward = np.array((-side, 0, 0), dtype="d")
    # Triângulos: a diagonal curta de cada quadrilátero. Num degrau oblíquo à grade a diagonal
    # longa atravessaria o espelho e deixaria uma serrilha de barbatanas.
    nr, nc = U.shape
    idx = np.arange(nr * nc).reshape(nr, nc)
    a, b, c, d = idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]
    flat = P.reshape(-1, 3)
    short = np.linalg.norm(flat[c] - flat[a], axis=-1) <= np.linalg.norm(flat[d] - flat[b], axis=-1)
    # A diagonal também tem de servir à carta do lightmap: nenhum triângulo invertido nela.
    ch = CH.reshape(-1, 2)

    def area(p, q, r):
        return (ch[q, 0] - ch[p, 0]) * (ch[r, 1] - ch[p, 1]) - (ch[q, 1] - ch[p, 1]) * (ch[r, 0] - ch[p, 0])

    tiny = -2e-6
    grid = np.stack((U0, Z0 - dobra(U0, side, rear)), -1).reshape(-1, 2)
    redone = 0
    for _ in range(40):
        ok_ac = (area(a, b, c) < tiny) & (area(a, c, d) < tiny)
        ok_bd = (area(a, b, d) < tiny) & (area(b, c, d) < tiny)
        bad = ~ok_ac & ~ok_bd
        if not bad.any():
            break
        # Cela sem diagonal boa na carta apertada: volta à grade regular nos quatro vértices.
        redone += int(bad.sum())
        for corner in (a, b, c, d):
            ch[corner[bad]] = grid[corner[bad]]
    assert not bad.any(), "carta do lightmap com triângulo invertido"
    short = np.where(ok_ac & ok_bd, short, ok_ac)
    print("FALESIA carta", side, rear, "celas na grade regular", redone, flush=True)
    CH = ch.reshape(CH.shape)
    T = np.where(
        short[:, :, None, None],
        np.stack((np.stack((a, b, c), -1), np.stack((a, c, d), -1)), 2),
        np.stack((np.stack((a, b, d), -1), np.stack((b, c, d), -1)), 2),
    )
    tri = T.reshape(-1, 3)
    TN = np.cross(flat[tri[:, 1]] - flat[tri[:, 0]], flat[tri[:, 2]] - flat[tri[:, 0]])
    flip = float(np.sign((TN @ inward).sum()))
    if flip < 0:
        T = T[..., ::-1]
        tri = T.reshape(-1, 3)
        TN = -TN
    unit = TN / np.maximum(np.linalg.norm(TN, axis=-1, keepdims=True), 1e-12)
    # Normal por canto: soma dos triângulos vizinhos que não fazem aresta viva com o do canto.
    nt = len(tri)
    owner = np.repeat(np.arange(nt), 3)
    vert = tri.reshape(-1)
    order = np.argsort(vert, kind="stable")
    sv = vert[order]
    rank = np.arange(len(sv)) - np.searchsorted(sv, sv, side="left")
    inc = np.full((nr * nc, 8), nt, dtype=np.int64)
    inc[sv, rank] = owner[order]
    TNz = np.concatenate((TN, np.zeros((1, 3))))
    Uz = np.concatenate((unit, np.zeros((1, 3))))
    CN = np.zeros((nt * 3, 3))
    for lo in range(0, nt * 3, 200000):
        hi = min(nt * 3, lo + 200000)
        cand = inc[vert[lo:hi]]
        near = np.einsum("ckj,cj->ck", Uz[cand], unit[owner[lo:hi]]) > VIVA
        CN[lo:hi] = (TNz[cand] * near[:, :, None]).sum(1)
    CN /= np.maximum(np.linalg.norm(CN, axis=-1, keepdims=True), 1e-12)
    CN = CN.reshape(nr - 1, nc - 1, 2, 3, 3)
    # Textura em caixa, por triângulo: frente (u, z), espelho de junta (profundidade, z) e leito
    # ou topo (u, profundidade). Uma projeção só esticava o mapa até 13 vezes nos espelhos.
    Uf, Df, Zf = U.reshape(-1), D.reshape(-1), Z.reshape(-1)
    maps = np.stack(
        (
            np.stack((Uf / rv.TILE + shift, Zf / rv.TILE), -1),
            np.stack((Df / rv.TILE + 0.63, Zf / rv.TILE + 0.21), -1),
            np.stack((Uf / rv.TILE + 0.19, Df / rv.TILE + 0.57), -1),
        )
    )
    facing = np.stack((np.abs(unit @ inward) * 1.25, np.abs(unit[:, 0 if rear else 1]), np.abs(unit[:, 2])))
    TEX = maps[facing.argmax(0)[:, None], tri].reshape(nr - 1, nc - 1, 2, 3, 2)
    keep = ~door.reshape(-1)[tri].all(axis=1).reshape(nr - 1, nc - 1, 2)
    # Cavidade: quanto o ponto está atrás da frente média da vizinhança.
    blur = D.copy()
    for _ in range(6):
        pad = np.pad(blur, 1, mode="edge")
        blur = (pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:] + 4 * pad[1:-1, 1:-1]) / 8
    recess = D - blur
    # A linha escura da junta acompanha a altura do degrau: onde os dois lados estão no mesmo
    # plano a junta some, como na rocha, e não desenha fiada.
    pad = np.pad(D, 1, mode="edge")
    step = np.maximum.reduce([np.abs(D - pad[:-2, 1:-1]), np.abs(D - pad[2:, 1:-1]), np.abs(D - pad[1:-1, :-2]), np.abs(D - pad[1:-1, 2:])])
    edge = edge * rv.passo(0.10, 0.55, step)
    # A face lateral de um bloco de crista não é fundo de junta: sem isto saía quase preta e, vista
    # de viés, lia como um recorte escuro contra o céu.
    rgb = cor(U + 40 * side + 300 * int(rear), Z, np.where(wall, 0.15, recess), shade, np.where(wall, 0.0, edge), np.where(wall, 0.3, over))
    return dict(P=P, CH=CH, TEX=TEX, T=T, CN=CN, keep=keep,
                rgb=rgb, alive=alive, cols=cols, rows=rows)


def cor(u, z, recess, shade, edge, over):
    """Cor por vértice: oclusão das reentrâncias, leitos de tom diferente, juntas escuras,
    escorridos claros e escuros e a faixa úmida junto à água."""
    ao = 1.05 - 0.62 * rv.passo(-0.25, 1.1, recess)
    # O espelho de um degrau é fundo de junta: escuro, com terra. Claro, virava uma tira de papel
    # quando só ele pegava a luz direta.
    c = 0.90 * shade * ao * (1 - 0.74 * edge)
    pale = rv.passo(0.60, 0.80, rv.ruido(u * 0.55 + 3.1, z * 0.045 + 1.7)) * rv.passo(
        0.30, 0.6, rv.ruido(u * 0.21, z * 0.6 + 9)
    )
    dark = rv.passo(0.62, 0.82, rv.ruido(u * 0.8 + 31.4, z * 0.05 + 7.2))
    damp = np.clip((2.4 - z) / 3.0, 0, 1)
    warm = rv.ruido(u * 0.045 + 11, z * 0.06 + 5) - 0.5
    rgb = np.repeat(np.asarray(c, dtype="f")[..., None], 3, axis=-1)
    rgb *= 1 + pale[..., None] * np.array([0.26, 0.23, 0.13], "f")
    rgb *= 1 - dark[..., None] * np.array([0.38, 0.30, 0.33], "f")
    rgb *= 1 - damp[..., None] * np.array([0.50, 0.42, 0.44], "f")
    rgb *= 1 + warm[..., None] * np.array([0.10, 0.02, -0.08], "f")
    rgb *= (1 - 0.30 * np.clip(over, 0, 1))[..., None]
    return np.clip(rgb, 0.04, 1.0).astype("f")


def tramo(p, side, rear, c0, c1):
    """Emite as colunas c0..c1 da grade como uma superfície e devolve as normais por canto."""
    g = grade(side, rear)
    live = np.nonzero(g["alive"][:, c0 : c1 + 1].any(axis=1))[0]
    r1 = int(min(len(g["rows"]) - 1, live.max() + 3))
    width = g["CH"].shape[1]
    P = g["P"][: r1 + 1, c0 : c1 + 1]
    nc = c1 - c0 + 1
    keep = g["keep"][:r1, c0:c1].reshape(-1)
    tri = g["T"][:r1, c0:c1].reshape(-1, 3)[keep]
    tri = (tri // width) * nc + (tri % width - c0)
    chart = g["CH"][: r1 + 1, c0 : c1 + 1].reshape(-1, 2).tolist()
    tex = g["TEX"][:r1, c0:c1].reshape(-1, 3, 2)[keep].tolist()
    first_vertex = len(p.verts)
    first_face = len(p.faces)
    faces = [tuple(t) for t in tri.tolist()]
    p.surface(P.reshape(-1, 3).tolist(), faces, [[tuple(chart[i]) for i in t] for t in faces], R, True)
    for n, t in enumerate(faces):
        p.authored_uv[first_face + n] = [tuple(q) for q in tex[n]]
    p.cor.append((first_vertex, g["rgb"][: r1 + 1, c0 : c1 + 1].reshape(-1, 3)))
    return g["CN"][:r1, c0:c1].reshape(-1, 3, 3)[keep].reshape(-1, 3)


def malha(name, m, side, rear, c0, c1):
    from pedraria import Pedras

    p = Pedras()
    normals = tramo(p, side, rear, c0, c1)
    mesh = p.mesh(name, m)
    mesh.normals_split_custom_set([tuple(map(float, n)) for n in normals])
    return mesh, len(p.faces)
