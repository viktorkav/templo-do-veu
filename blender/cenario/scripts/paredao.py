"""Pé de escarpa: leque de detritos, blocos caídos e cascalho. O paredão está em falesia.py."""

from functools import lru_cache
import math
import random

import numpy as np
from mathutils import Matrix, Vector

import rocha_viva as rv
from pedraria import Pedras, n3

R = "rocha"
Z0 = -4.0
DENSIDADE = 1.0


def fold(u, side, rear):
    return 1.5 * line(u, 26, 112 + side + 5 * rear) + 0.4 * line(u, 7.3, 582 + side)


def faixa(z):
    if z < 11:
        return 0.42
    if z < 21:
        return 0.52
    if z < 31:
        return 0.70
    return 0.92


def cor_rocha(u, z, recess, nz, shade=1.0):
    # recess: profundidade do vértice além da frente média da vizinhança. Negativo nas arestas salientes.
    ao = 1.06 - 0.66 * rv.passo(-0.35, 1.25, recess)
    if nz < -0.5:
        ao = ao * 0.72
    c = 0.88 * shade * ao
    pale = rv.passo(0.60, 0.80, rv.ruido(u * 0.55 + 3.1, z * 0.045 + 1.7)) * rv.passo(
        0.30, 0.6, rv.ruido(u * 0.21, z * 0.6 + 9)
    )
    dark = rv.passo(0.62, 0.82, rv.ruido(u * 0.8 + 31.4, z * 0.05 + 7.2))
    damp = np.clip((2.4 - z) / 3.0, 0, 1)
    warm = rv.ruido(u * 0.045 + 11, z * 0.06 + 5) - 0.5
    rgb = np.repeat(np.asarray(c, dtype="f")[:, None], 3, axis=1)
    rgb *= 1 + pale[:, None] * np.array([0.30, 0.27, 0.15], "f")
    rgb *= 1 - dark[:, None] * np.array([0.40, 0.31, 0.34], "f")
    rgb *= 1 - damp[:, None] * np.array([0.52, 0.43, 0.45], "f")
    rgb *= 1 + warm[:, None] * np.array([0.11, 0.02, -0.09], "f")
    return np.clip(rgb, 0.04, 1.0)


def leque(side):
    """Leque de detritos: devolve apron(u, t) → (profundidade, cota) e ground(x, y) → cota."""
    import falesia

    @lru_cache(maxsize=None)
    def face(k):
        # Frente da rocha na faixa que o leque cobre, em passos de meio metro.
        return float(falesia.profundidade(side, False, np.full(4, k * 0.5), np.array([-1.0, 0.0, 1.0, 2.0])).max())

    def wall(u):
        f = u / 0.5
        k = math.floor(f)
        t = f - k
        return face(k) * (1 - t) + face(k + 1) * t + 0.35

    def apron(u, t):
        outer = wall(u) + 0.75
        inner = outer - 5.4
        rise = 2.0 + 1.0 * n3(u * 0.11, 3.7, side)
        z = -1.32 + rise * t**1.5 + 0.2 * n3(u * 0.9, t * 4.1, 3.0 + side) * t
        return inner + (outer - inner) * t, z

    def ground(x, y):
        outer = wall(y) + 0.75
        t = (side * x - (outer - 5.4)) / 5.4
        return apron(y, min(1.0, t))[1] if t > 0 else -1.5

    return apron, ground


def pedestal(p, x, y, top, radius, rnd):
    """Bloco caído de topo plano sob uma peça que ficaria submersa."""
    planes = [(Vector((0, 0, 1)), 1.0), (Vector((0, 0, -1)), 1.0)]
    for k in range(rnd.choice((5, 6, 7))):
        a = math.tau * (k + rnd.uniform(-0.25, 0.25)) / 6
        planes.append((Vector((math.cos(a), math.sin(a), rnd.uniform(-0.45, 0.1))), rnd.uniform(0.78, 1.0)))
    half = (top + 1.6) * 0.5
    chunks = rv.poliedro(
        p, (x, y, top - half), (radius, radius * rnd.uniform(0.85, 1.0), half), (0, 0, rnd.uniform(0, 6)),
        planes, R, 0.36 * DENSIDADE, keep=lambda n, q: n.z > -0.5, amp=rv.AMP * 0.5,
    )
    for first, X, n in chunks:
        p.cor.append((first, cor_rocha(X[:, 1] + 40 * (1 if x > 0 else -1), X[:, 2], np.zeros(len(X), "f"), n.z, 0.9)))


def pe(p, start, end, side, avoid):
    """Leque de detritos na base, blocos caídos assentados nele e na água, e cascalho."""
    rnd = random.Random(40213 + side * 97 + int(start * 7))
    apron, _ = leque(side)

    step = (end - start) / 36
    rows = []
    for t in (0.0, 0.2, 0.38, 0.52, 0.64, 0.75, 0.85, 0.93, 1.0):
        row = []
        for i in range(37):
            u = start + i * step
            d, z = apron(u, t)
            row.append((side * d, u, z))
        rows.append(row)
    first = len(p.verts)
    p.grid(rows, R, True, reverse=side == -1)
    X = np.array(p.verts[first:], dtype="f")
    p.cor.append((first, cor_rocha(X[:, 1] + 40 * side, X[:, 2], np.zeros(len(X), "f") + 0.25, 1.0, 0.9)))

    def free(x, y, radius):
        if math.hypot(x, y) < 25.4 + radius:
            return False
        return all(math.hypot(x - ax, y - ay) > ar + radius for ax, ay, ar in avoid)

    def boulder(x, y, ground, m, soak=0.2):
        a = m * rnd.uniform(0.95, 1.5)
        b = m * rnd.uniform(0.7, 1.1)
        c = m * rnd.uniform(0.48, 0.85)
        if not free(x, y, max(a, b)):
            return
        s = max(0.24, min(0.44, 0.2 + 0.13 * m)) * DENSIDADE
        chunks = rv.poliedro(
            p,
            (x, y, ground + c * (1 - 2 * soak)),
            (a, b, c),
            (rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), rnd.uniform(0, math.tau)),
            rv.seixo_planes(rnd, rnd.randint(6, 10)),
            R,
            s,
            keep=lambda n, q: n.z > -0.5,
            amp=rv.AMP * min(1.0, 0.35 + 0.5 * m),
        )
        shade = rnd.uniform(0.84, 1.06)
        for first, X, n in chunks:
            contact = rv.passo(0.0, 0.3 + 0.25 * c, X[:, 2] - ground)
            rgb = cor_rocha(X[:, 1] + 40 * side, X[:, 2], np.zeros(len(X), "f"), n.z, shade)
            p.cor.append((first, rgb * (0.55 + 0.45 * contact)[:, None]))

    for _ in range(22):
        u = rnd.uniform(start, end)
        t = rnd.uniform(0.3, 0.97)
        d, z = apron(u, t)
        m = max(0.2, min(1.45, rnd.lognormvariate(-0.9, 0.55)))
        boulder(side * d, u, z, m, 0.22)
    # Blocos maiores rolaram até a água, antes da arcada.
    for _ in range(5):
        u = rnd.uniform(start, end)
        m = rnd.uniform(0.85, 1.7)
        boulder(side * rnd.uniform(25.9, 29.5), u, -1.5, m, 0.08)
    for _ in range(3):
        u0 = rnd.uniform(start + 1, end - 1)
        t0 = rnd.uniform(0.62, 0.95)
        for _ in range(12):
            u = u0 + rnd.gauss(0, 0.8)
            t = min(0.99, max(0.4, t0 + rnd.gauss(0, 0.07)))
            d, z = apron(u, t)
            w = rnd.uniform(0.07, 0.24)
            matrix = (
                Matrix.Translation((side * d, u, z + w * 0.18))
                @ Matrix.Rotation(rnd.uniform(0, math.tau), 4, "Z")
                @ Matrix.Rotation(rnd.uniform(-0.3, 0.3), 4, "X")
                @ Matrix.Diagonal((w * rnd.uniform(0.9, 1.5), w, w * rnd.uniform(0.4, 0.7), 1.0))
            )
            begin = len(p.verts)
            for _, poly in rv.recorta(rv.seixo_planes(rnd, 3)):
                pts = [matrix @ q for q in poly]
                n = rv.newell(pts)
                if n.length < 1e-7:
                    continue
                n.normalize()
                if n.dot(sum(pts, Vector()) / len(pts) - matrix @ Vector()) < 0:
                    n = -n
                pts = rv.limpa(pts, n)
                if pts and n.z > -0.4:
                    p.face(pts, R)
            shade = rnd.uniform(0.55, 0.85)
            for i in range(begin, len(p.verts)):
                p.tint[i] = shade


def entulho_do_balcao(p, start, end, side, floor):
    """Entulho caído da falésia sobre o balcão da galeria, na junção da rocha com a alvenaria.
    floor(side, u) devolve (profundidade, cota) do piso do balcão junto ao fundo, ou None."""
    import falesia

    rnd = random.Random(77123 + side * 13 + int(start * 3))
    u = start + rnd.uniform(0.2, 1.2)
    while u < end:
        hit = floor(side, u)
        if hit:
            back, z = hit
            face = float(falesia.profundidade(side, False, u, z + 0.5)[0])
            m = max(0.16, min(0.95, rnd.lognormvariate(-1.15, 0.55)))
            d = min(face + 0.25 * m, back) - rnd.uniform(0.0, 0.75)
            c = m * rnd.uniform(0.45, 0.8)
            chunks = rv.poliedro(
                p,
                (side * d, u, z + c * 0.55),
                (m * rnd.uniform(0.9, 1.4), m * rnd.uniform(0.7, 1.1), c),
                (rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25), rnd.uniform(0, math.tau)),
                rv.seixo_planes(rnd, rnd.randint(5, 9)),
                R,
                max(0.26, min(0.42, 0.2 + 0.25 * m)) * DENSIDADE,
                keep=lambda n, q: n.z > -0.5,
                amp=rv.AMP * min(0.8, 0.3 + 0.5 * m),
            )
            shade = rnd.uniform(0.78, 1.02)
            for first, X, n in chunks:
                rgb = cor_rocha(X[:, 1] + 40 * side, X[:, 2] - z + 4.0, np.zeros(len(X), "f"), n.z, shade)
                p.cor.append((first, rgb * (0.5 + 0.5 * rv.passo(0.0, 0.35, X[:, 2] - z))[:, None]))
        u += rnd.uniform(0.45, 2.3)
