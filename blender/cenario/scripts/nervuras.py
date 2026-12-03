"""Nervuras em aduelas e bossagem dos fechos.

Cada aduela é uma pedra: perfil moldurado (tardoz, pingadeira, filete, toro, caveto e quilha), junta
aberta de 7 a 9 cm sobre um miolo recuado e escuro, tamanho e assento ligeiramente diferentes da
vizinha, tom próprio, e algumas com a quilha partida ou um canto lascado. Vista do chão, a 50 m, a
junta ocupa de 5 a 7 pixels em 4K: a de 2 cm das aduelas antigas sumia.

Uma nervura inteira é uma só ilha de UV2 (perímetro × comprimento): o jogo dá 64 × 64 texels de
lightmap por malha e centenas de ilhas pequenas virariam retalhos de luz. A UV da textura é o
mesmo desdobramento, em metros / 4, igual à cantaria dos pilares.
"""

import math
import random

import numpy as np
from mathutils import Vector

from pedraria import n3

S = "pedra_talhada"

# Meio perfil, do topo à quilha: (x, z, oclusão). Cada lista é um grupo de sombreamento suave; entre
# grupos a aresta é viva. x em larguras, z em alturas da nervura.
MEIO = [
    [(0.88, 0.60, 0.58), (0.88, 0.14, 0.80)],  # face do tardoz
    [(0.88, 0.14, 0.62), (0.72, 0.07, 0.52)],  # pingadeira
    [(0.72, 0.07, 0.62), (0.60, -0.03, 0.44)],  # filete
    [(0.60, -0.03, 0.60), (0.68, -0.16, 1.00), (0.54, -0.30, 0.64)],  # toro
    [(0.54, -0.30, 0.48), (0.35, -0.30, 0.33), (0.26, -0.40, 0.46)],  # caveto
]
QUILHA = [(0.26, -0.40, 0.60), (0.29, -0.56, 0.93), (0.15, -0.78, 1.00), (0.0, -0.86, 1.06)]
MIOLO = [(0.76, 0.52), (0.76, 0.10), (0.50, -0.06), (0.44, -0.27), (-0.44, -0.27), (-0.50, -0.06), (-0.76, 0.10), (-0.76, 0.52)]
EIXO = -0.10  # cota do centro do leque das faces de junta


def _contorno():
    runs = [list(r) for r in MEIO]
    runs.append(QUILHA + [(-x, z, ao) for x, z, ao in QUILHA[-2::-1]])
    runs += [[(-x, z, ao) for x, z, ao in reversed(r)] for r in reversed(MEIO)]
    runs.append([(-0.88, 0.60, 0.50), (0.88, 0.60, 0.50)])
    X, Z, AO, G, pairs = [], [], [], [], []
    for g, run in enumerate(runs):
        first = len(X)
        for x, z, ao in run:
            X.append(x)
            Z.append(z)
            AO.append(ao)
            G.append(g)
        pairs += [(first + k, first + k + 1) for k in range(len(run) - 1)]
    unique = []
    for k in range(len(X)):
        if not unique or (X[unique[-1]], Z[unique[-1]]) != (X[k], Z[k]):
            unique.append(k)
    if (X[unique[-1]], Z[unique[-1]]) == (X[unique[0]], Z[unique[0]]):
        unique.pop()
    return np.array(X), np.array(Z), np.array(AO), np.array(G), pairs, unique, len(MEIO)


X0, Z0, AO0, GRUPO, PARES, UNICOS, G_QUILHA = _contorno()


def _mancha(q):
    """Umidade em manchas largas e escorridos escuros na vertical."""
    patch = n3(q[0] * 0.11 + 3.1, q[1] * 0.11, q[2] * 0.13 + 7.7)
    run = n3(q[0] * 0.85 + 5.0, q[1] * 0.85, q[2] * 0.07)
    f = 1 - 0.44 * max(0.0, min(1.0, patch * 2.4 - 0.05))
    return f * (1 - 0.40 * max(0.0, min(1.0, run * 1.9 - 0.12)))


def aduelas(p, path, width, height, rnd, mat=S, junta=None, nucleo=True, falha=0.07, lasca=0.18, tom=1.05):
    a = [Vector(q) for q in path]
    n = len(a) - 1
    if n < 1:
        return
    horizontal = a[-1] - a[0]
    horizontal.z = 0
    across = Vector((-horizontal.y, horizontal.x, 0))
    across = across.normalized() if across.length > 0.1 else Vector((1, 0, 0))
    ups = []
    for i in range(n + 1):
        t = (a[min(n, i + 1)] - a[max(0, i - 1)]).normalized()
        ups.append(t.cross(across).normalized())
    junta = junta or 0.05 + 0.02 * width
    # Desdobramento: u pelo perímetro, v pelo comprimento.
    U = np.zeros(len(X0))
    for k in range(1, len(X0)):
        step = math.hypot((X0[k] - X0[k - 1]) * width, (Z0[k] - Z0[k - 1]) * height)
        U[k] = U[k - 1] + (step if GRUPO[k] == GRUPO[k - 1] else 0.0)
    V = [0.0]
    for i in range(n):
        V.append(V[-1] + (a[i + 1] - a[i]).length)
    perimeter = U[-1]
    ou, ov = rnd.random(), rnd.random()
    verts, faces, uvs, tex, rgb = [], [], [], [], []
    flip = None

    def quad(ids, corners):
        faces.append(tuple(ids if not flip else ids[::-1]))
        uvs.append(list(corners if not flip else corners[::-1]))
        tex.append([(u / 4 + ou, v / 4 + ov) for u, v in uvs[-1]])

    for j in range(n):
        d = a[j + 1] - a[j]
        length = d.length
        dn = d / length
        g = min(junta, length * 0.2)
        broken = n > 3 and 0 < j < n - 1 and rnd.random() < falha
        chipped = (not broken) and rnd.random() < lasca
        chip_end, chip_side, chip_keel = rnd.randint(0, 1), rnd.choice((-1, 1)), rnd.random() < 0.55
        sx, sz, dz = rnd.uniform(0.975, 1.03), rnd.uniform(0.975, 1.03), rnd.uniform(-0.012, 0.012)
        tone = (rnd.uniform(0.64, 1.0), rnd.uniform(0.38, 0.55), rnd.uniform(1.0, 1.1))[
            rnd.choices((0, 1, 2), (0.60, 0.30, 0.10))[0]
        ]
        pig = rnd.choice(((1.05, 1.0, 0.93), (0.97, 0.99, 1.03), (1.0, 1.0, 1.0), (1.02, 1.0, 0.97)))
        base = len(verts)
        rings = []
        for end, (o, up, v) in enumerate(
            ((a[j] + dn * (g / 2), ups[j], V[j] + g / 2), (a[j + 1] - dn * (g / 2), ups[j + 1], V[j + 1] - g / 2))
        ):
            x = X0 * sx
            z = Z0 * sz + dz
            ao = AO0.copy()
            if broken:
                # A quilha partiu rente ao caveto: fica um coto áspero de fratura mais clara.
                low = Z0 < -0.31
                k = np.array([rnd.uniform(0.04, 0.30) for _ in X0])
                z = np.where(low, -0.30 - (-0.30 - Z0) * k, z)
                x = np.where(low, x * np.array([rnd.uniform(0.74, 1.0) for _ in X0]), x)
                ao = np.where(low, 0.92, ao)
            elif chipped and end == chip_end:
                if chip_keel:
                    low = Z0 < -0.45
                    z = np.where(low, z * rnd.uniform(0.70, 0.88), z)
                    x = np.where(low, x * 0.82, x)
                else:
                    low = (np.abs(Z0 + 0.16) < 0.01) & (np.sign(X0) == chip_side)
                    x = np.where(low, x * rnd.uniform(0.80, 0.90), x)
                ao = np.where(low, np.minimum(1.1, ao * 1.15), ao)
            ring = [o + across * float(x[k] * width) + up * float(z[k] * height) for k in range(len(X0))]
            rings.append((ring, o + up * (EIXO * height), v, ao, x, z))
            for k, q in enumerate(ring):
                verts.append(tuple(q))
                c = tom * tone * ao[k] * _mancha(q) * rnd.uniform(0.96, 1.04)
                rgb.append((c * pig[0], c * pig[1] * 0.975, c * pig[2] * 0.93))
        nv = len(X0)
        if flip is None:
            ka, kb = PARES[len(PARES) // 2]
            q0, q1, q2 = rings[0][0][ka], rings[0][0][kb], rings[1][0][kb]
            flip = (q1 - q0).cross(q2 - q0).dot((q0 + q1) * 0.5 - rings[0][1]) < 0
        va, vb = rings[0][2], rings[1][2]
        for ka, kb in PARES:
            quad((base + ka, base + kb, base + nv + kb, base + nv + ka), ((U[ka], va), (U[kb], va), (U[kb], vb), (U[ka], vb)))
        # Faces de junta: leque a partir do eixo, escuro, numa faixa da carta dentro do vão da junta.
        for end, (ring, centre, v, ao, x, z) in enumerate(rings):
            first = len(verts)
            for k in UNICOS:
                verts.append(tuple(ring[k]))
                rgb.append((0.27 * tone,) * 3)
            verts.append(tuple(centre))
            rgb.append((0.15,) * 3)
            c = first + len(UNICOS)
            rim = (V[j] + g / 2 - g * 0.08) if end == 0 else (V[j + 1] - g / 2 + g * 0.08)
            apex = (V[j] + g * 0.06) if end == 0 else (V[j + 1] - g * 0.06)
            tu, tv = rnd.random(), rnd.random()
            for i, k in enumerate(UNICOS):
                last = i + 1 == len(UNICOS)
                k2 = UNICOS[0] if last else UNICOS[i + 1]
                u0, u1 = U[k], (perimeter if last else U[k2])
                ids = (first + i, first + (0 if last else i + 1), c)
                corners = ((u0, rim), (u1, rim), ((u0 + u1) / 2, apex))
                plan = (
                    (x[k] * width / 4 + tu, z[k] * height / 4 + tv),
                    (x[k2] * width / 4 + tu, z[k2] * height / 4 + tv),
                    (tu, EIXO * height / 4 + tv),
                )
                # A face da ponta inicial olha para trás; a da final, para a frente.
                turn = (end == 0) != bool(flip)
                faces.append(ids[::-1] if turn else ids)
                uvs.append(list(corners[::-1] if turn else corners))
                tex.append(list(plan[::-1] if turn else plan))
    first_vertex, first_face = len(p.verts), len(p.faces)
    p.surface(verts, faces, uvs, mat, True)
    for i, t in enumerate(tex):
        p.authored_uv[first_face + i] = t
    p.cor.append((first_vertex, np.clip(np.array(rgb, dtype="f"), 0.03, 1.0)))
    if nucleo and n >= 2:
        verts, faces, uvs, rgb = [], [], [], []
        m = len(MIOLO)
        uc = [0.0]
        for k in range(1, m + 1):
            x0, z0 = MIOLO[k - 1]
            x1, z1 = MIOLO[k % m]
            uc.append(uc[-1] + math.hypot((x1 - x0) * width, (z1 - z0) * height))
        for i in range(n + 1):
            for x, z in MIOLO:
                verts.append(tuple(a[i] + across * (x * width) + ups[i] * (z * height)))
                rgb.append((0.085, 0.082, 0.078))
        for i in range(n):
            for k in range(m):
                ids = (i * m + k, i * m + (k + 1) % m, (i + 1) * m + (k + 1) % m, (i + 1) * m + k)
                corners = ((uc[k], V[i]), (uc[k + 1], V[i]), (uc[k + 1], V[i + 1]), (uc[k], V[i + 1]))
                faces.append(ids if not flip else ids[::-1])
                uvs.append(list(corners if not flip else corners[::-1]))
        first_vertex = len(p.verts)
        p.surface(verts, faces, uvs, mat, False)
        p.cor.append((first_vertex, np.array(rgb, dtype="f")))


def bossagem(p, x, y, zk, radius, rnd, mat=S):
    """Fecho esculpido sob o cruzamento: colar torneado, coroa de oito folhas que passam do colar e
    desenham a silhueta, oito folhas curtas entre elas e um pendente. zk é o fundo da quilha."""
    R = radius

    def shade(first, fn):
        for i in range(first, len(p.verts)):
            q = p.verts[i]
            p.tint[i] = fn(math.hypot(q[0] - x, q[1] - y) / R, (q[2] - zk) / R)

    first = len(p.verts)
    p.lathe(
        x, y,
        [(zk - 0.07 * R, 0.46 * R), (zk - 0.02 * R, 0.80 * R), (zk + 0.06 * R, 0.93 * R), (zk + 0.16 * R, 0.97 * R),
         (zk + 0.26 * R, 0.92 * R), (zk + 0.33 * R, 0.82 * R), (zk + 0.40 * R, 0.86 * R), (zk + 0.72 * R, 0.80 * R)],
        mat, 32, smooth=True, caps=False,
    )
    shade(first, lambda r, h: (0.50 + 0.50 * max(0.0, min(1.0, (r - 0.70) / 0.25))) * (1.0 - 0.5 * max(0.0, min(1.0, (h - 0.26) / 0.12))))
    phase = rnd.uniform(0, math.tau)

    def folha(angle, r0, r1, wide, belly, tip, rows, cols):
        grid = []
        for t in rows:
            r = R * (r0 + (r1 - r0) * t)
            w = R * wide * max(0.04, math.sin(math.pi * min(1.0, 0.12 + 0.86 * t)) ** 0.7)
            row = []
            for v in cols:
                z = zk - R * (0.06 + belly * math.sin(math.pi * t) * (1 - 0.3 * t)) + R * tip * t * t + R * 0.12 * abs(v) ** 1.6
                row.append((x + r * math.cos(angle) - v * w * math.sin(angle), y + r * math.sin(angle) + v * w * math.cos(angle), z))
            grid.append(row)
        a, b, c = (Vector(grid[0][0]), Vector(grid[0][-1]), Vector(grid[-1][0]))
        down = (b - a).cross(c - a).z > 0
        nc = len(cols)
        # Duas faces: de baixo vê-se o ventre da folha; de lado e de longe, o dorso.
        for lift, rev, dark in ((0.0, down, 1.0), (0.035 * R, not down, 0.62)):
            first = len(p.verts)
            p.grid([[(q[0], q[1], q[2] + lift) for q in row] for row in grid], mat, True, reverse=rev)
            for i in range(first, len(p.verts)):
                v = cols[(i - first) % nc]
                t = rows[(i - first) // nc]
                p.tint[i] = dark * (0.46 + 0.54 * min(1.0, t * 1.8)) * (1.0 - 0.36 * abs(v) ** 1.3)

    for k in range(8):
        folha(phase + math.tau * k / 8, 0.26, 1.34, 0.36, 0.30, 0.17, (0, 0.18, 0.4, 0.62, 0.82, 1.0), (-1, -0.5, 0, 0.5, 1))
        folha(phase + math.tau * (k + 0.5) / 8, 0.50, 1.10, 0.20, 0.12, 0.05, (0, 0.5, 1.0), (-1, 0, 1))
    first = len(p.verts)
    p.lathe(
        x, y,
        [(zk - 1.15 * R, 0.03 * R), (zk - 1.08 * R, 0.16 * R), (zk - 0.96 * R, 0.24 * R), (zk - 0.86 * R, 0.17 * R),
         (zk - 0.72 * R, 0.36 * R), (zk - 0.50 * R, 0.46 * R), (zk - 0.28 * R, 0.44 * R), (zk - 0.10 * R, 0.34 * R)],
        mat, 20, smooth=True, caps=False,
    )
    shade(first, lambda r, h: 0.52 + 0.48 * max(0.0, min(1.0, r / 0.40)))
