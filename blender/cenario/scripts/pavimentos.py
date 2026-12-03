"""Pavimento reparado, canais radiais e juntas cheias de terra."""

from cantaria import *

import numpy as np
from mathutils.geometry import delaunay_2d_cdt

import rocha_viva as rv

LAMPS = [(21.1 * math.cos(i * math.pi / 4 + 0.12), 21.1 * math.sin(i * math.pi / 4 + 0.12)) for i in range(8)]


def tampo(p, ring, top, mat, rng, centre, family, shade, puddle):
    """Topo de laje da arena em malha. Os vértices de dentro levam a pintura (sujeira nas juntas,
    fuligem junto aos braseiros, manchas, limo na borda) e a bacia rasa das lajes gastas."""
    B = np.array([(q[0], q[1]) for q in ring], dtype="d")
    s = 0.33 if centre.length < 17.5 else 0.5
    lo = B.min(0)
    hi = B.max(0)
    dy = s * 0.866
    jj = np.arange(math.floor(lo[1] / dy), math.ceil(hi[1] / dy) + 1)
    ii = np.arange(math.floor(lo[0] / s) - 1, math.ceil(hi[0] / s) + 1)
    gi, gj = np.meshgrid(ii, jj)
    h1 = np.modf(np.sin(gi * 12.9898 + gj * 78.233) * 43758.5453)[0]
    h2 = np.modf(np.sin(gi * 39.3468 + gj * 11.135) * 24634.6345)[0]
    Q = np.stack((((gi + 0.5 * (gj & 1) + 0.2 * h1) * s).ravel(), ((gj + 0.2 * h2) * dy).ravel()), 1)
    A = B
    C = np.roll(B, -1, 0)
    E = C - A
    L = np.maximum(np.hypot(E[:, 0], E[:, 1]), 1e-9)

    def border(P):
        rel = P[:, None, :] - A[None]
        t = np.clip((rel * E[None]).sum(-1) / (L * L)[None], 0, 1)
        d = np.linalg.norm(rel - t[..., None] * E[None], axis=-1).min(1)
        x, y = P[:, :1], P[:, 1:]
        y0, y1 = A[None, :, 1], C[None, :, 1]
        span = np.where(y1 == y0, 1e-12, y1 - y0)
        cross = ((y0 > y) != (y1 > y)) & (x < A[None, :, 0] + (y - y0) / span * E[None, :, 0])
        return d, cross.sum(1) % 2 == 1

    d, inside = border(Q)
    Q = Q[inside & (d > 0.45 * s)]
    pts = [Vector((float(a), float(b))) for a, b in B] + [Vector((float(a), float(b))) for a, b in Q]
    coords, _, tris, *_ = delaunay_2d_cdt(pts, [], [list(range(len(B)))], 1, 1e-6)
    V = np.array([(c.x, c.y) for c in coords], dtype="d")
    T = []
    for t in tris:
        if len(t) != 3:
            continue
        a, b, c = V[t[0]], V[t[1]], V[t[2]]
        z = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(z) > 1e-7:
            T.append(tuple(t) if z > 0 else (t[0], t[2], t[1]))
    if not T:
        p.face(ring, mat)
        return
    d, _ = border(V)
    x, y = V[:, 0], V[:, 1]
    wear = {4: rng.uniform(0.006, 0.013), 8: rng.uniform(0.003, 0.008)}.get(family, rng.uniform(0.001, 0.004))
    if puddle:
        wear = rng.uniform(0.009, 0.013)
    z = top - wear * (1 - np.exp(-d / 0.28)) + 0.0011 * (rv.ruido(x * 5.1 + 3, y * 5.1 + 9) - 0.5)
    first = len(p.verts)
    p.surface(
        [(float(a), float(b), float(c)) for a, b, c in zip(x, y, z)],
        T,
        [[(float(V[i][0]), float(V[i][1])) for i in t] for t in T],
        mat,
        True,
    )
    # Pintura. Fica entre 0,3 e 0,9: o albedo do atlas é multiplicado por ela no jogo.
    n1 = rv.ruido(x * 0.23 + 31, y * 0.23 + 7)
    n2 = rv.ruido(x * 0.9 + 3, y * 0.9 + 11)
    n3_ = rv.ruido(x * 3.1 + 17, y * 3.1 + 5)
    c = shade * (0.80 + 0.30 * (n1 - 0.5) + 0.09 * (n2 - 0.5) + 0.05 * (n3_ - 0.5))
    # Terra só em parte das juntas: escurecer a borda de toda laje fazia cada uma parecer almofada.
    grime = rv.passo(0.40, 0.75, rv.ruido(x * 0.55 + 71, y * 0.55 + 13))
    c *= 1 - (0.14 + 0.36 * grime) * np.exp(-d / 0.09)
    soot = np.zeros(len(V))
    for lx, ly in LAMPS:
        soot = np.maximum(soot, np.exp(-((x - lx) ** 2 + (y - ly) ** 2) / (1.7 + 0.9 * n1) ** 2))
    c *= 1 - 0.58 * soot * (0.55 + 0.45 * n2)
    r = np.hypot(x, y)
    moss = rv.passo(0.52, 0.70, n1) * rv.passo(17.0, 21.5, r)
    warm = rng.uniform(-0.035, 0.05)
    rgb = c[:, None] * np.array([1 + warm, 1.0, 1 - 1.2 * warm])[None]
    rgb *= 1 - moss[:, None] * np.array([0.30, 0.20, 0.34])[None]
    p.cor.append((first, np.clip(rgb, 0.10, 0.95).astype("f")))


def chipped(pts, rnd, wear):
    out = []
    for i, q in enumerate(pts):
        q = Vector(q)
        prev = Vector(pts[i - 1])
        nxt = Vector(pts[(i + 1) % len(pts)])
        amt = min((q - prev).length * 0.17, (nxt - q).length * 0.17, wear * rnd.uniform(0.35, 1.85))
        if rnd.random() < 0.19:
            amt *= 0.16
        out.extend(
            [
                tuple(q + (prev - q).normalized() * amt),
                tuple(q + (nxt - q).normalized() * amt * rnd.uniform(0.6, 1.35)),
            ]
        )
    return out


def face_atlas(p, first, ref, index, flip=0):
    origin = Vector(ref[0])
    u = Vector(ref[1]) - origin
    v = Vector(ref[3]) - origin
    det = u.x * v.y - u.y * v.x
    for j in range(first, len(p.faces)):
        coords = []
        for vert in p.faces[j]:
            x, y, z = p.verts[vert]
            dx, dy = x - origin.x, y - origin.y
            a = max(0.0, min(1.0, (dx * v.y - dy * v.x) / det))
            b = max(0.0, min(1.0, (u.x * dy - u.y * dx) / det))
            # Espelhar o ladrilho por laje: a mesma poça ou fissura não se repete na mesma posição.
            if flip & 1:
                a = 1.0 - a
            if flip & 2:
                b = 1.0 - b
            coords.append(((index % 4 + 0.032 + 0.936 * a) / 4, 1 - (index // 4 + 0.032 + 0.936 * b) / 4))
        p.authored_uv[j] = coords


def slab(p, outline, ref, top, mat, bevel, arena):
    # Faces hidden by the bedding are omitted. Even the narrow fracture lip has its own UV2 chart.
    first = len(p.faces)
    ref = [Vector(v) for v in ref]
    xy = [Vector(v) for v in outline]
    if sum(a.x * b.y - b.x * a.y for a, b in zip(xy, xy[1:] + xy[:1])) < 0:
        xy.reverse()
    center = sum(ref, Vector((0, 0))) / len(ref)
    rng = random.Random(round(center.x * 92131) + round(center.y * 31321))
    radius = center.length
    traffic = (
        abs(radius - 10.1) < 2.9 or abs(center.x + 0.17 * center.y) < 2.2 if arena else abs(center.x) < 1.92
    )
    if arena:
        lamps = [
            (21.1 * math.cos(i * math.pi / 4 + 0.12), 21.1 * math.sin(i * math.pi / 4 + 0.12))
            for i in range(8)
        ]
        votive = min((center - Vector(q)).length for q in lamps) < 1.68
    else:
        votive = abs(center.x) > 2.7 and center.y > 1.4
    family = 12 if votive and rng.random() < 0.44 else (4 if traffic else 8 if rng.random() < 0.42 else 0)
    tile = family + rng.randrange(3 if family == 12 else 4)
    # Os ladrilhos 8 e 10 do atlas têm poça (rugosidade baixa no ORM): só em algumas lajes fora do miolo.
    puddle = False
    if family == 8:
        puddle = arena and radius > 6 and rng.random() < 0.15
        tile = rng.choice((8, 10)) if puddle else rng.choice((9, 11))
    corners = []
    for i, q in enumerate(xy):
        following = xy[(i + 1) % len(xy)]
        corners.append(q)
        if (following - q).length > 0.43 and rng.random() < 0.40:
            at = q.lerp(following, rng.uniform(0.26, 0.69))
            tangent = (following - q).normalized()
            inward = Vector((-tangent.y, tangent.x))
            chip = rng.uniform(0.012, 0.069)
            corners.extend([at - tangent * chip, at + inward * chip * 0.56, at + tangent * chip * 0.76])
    centroid = sum(corners, Vector((0, 0))) / len(corners)
    rings = []
    for k in range(3):
        row = []
        for q in corners:
            delta = (centroid - q).normalized()
            a = q + (delta * bevel if k == 2 else Vector((0, 0)))
            z = top if k == 2 else (top - bevel if k == 1 else min(-0.09, top - 0.04))
            row.append((a.x, a.y, z))
        rings.append(row + [row[0]])
    p.grid(rings, mat)
    # Mais variação entre lajes: a maioria no meio, algumas repostas (claras) e algumas escuras.
    shade = (rng.uniform(0.68, 0.90), rng.uniform(0.52, 0.64), rng.uniform(0.90, 0.99))[
        rng.choices((0, 1, 2), (0.80, 0.12, 0.08))[0]
    ]
    # Triangulate in the walking plane; the long through-fractures share the parent stone's atlas.
    if arena and mat == F:
        tampo(p, rings[-1][:-1], top, mat, rng, center, family, shade, puddle)
    else:
        p.face(rings[-1][:-1], mat)
    if mat == F:
        face_atlas(p, first, ref, tile, rng.randrange(4) if arena else 0)
    for face in p.faces[first:]:
        for v in face:
            p.tint[v] = shade * (0.52 if p.verts[v][2] < top - 0.004 else 1.0)


def split_flag(p, pts, top, mat, rnd, split, arena=False):
    if not split:
        slab(
            p,
            chipped(pts, rnd, 0.048),
            pts,
            top,
            mat,
            rnd.uniform(0.009, 0.017) if arena else rnd.uniform(0.014, 0.034),
            arena,
        )
        return
    a, b, c, d = map(Vector, pts)
    f = rnd.uniform(0.27, 0.7)
    l = a.lerp(b, f)
    h = d.lerp(c, min(0.87, max(0.15, f + rnd.uniform(-0.24, 0.24))))
    mid = l.lerp(h, 0.45) + ((b - a).normalized() * rnd.uniform(-0.08, 0.08))
    e = (b - a).normalized() * rnd.uniform(0.012, 0.031)
    for poly, level in [
        ([a, l - e, mid - e, h - e, d], top),
        (
            [l + e, b, c, h + e, mid + e],
            top - (rnd.uniform(0.003, 0.007) if arena else rnd.uniform(0.009, 0.038)),
        ),
    ]:
        outline = chipped(poly, rnd, 0.03)
        if arena:
            # A nearly straight shear can leave two points only millimetres apart.
            # Remove redundant collinear cuts before bevel and ngon triangulation.
            keep = []
            for i, pt in enumerate(outline):
                a, b, c = Vector(outline[i - 1]), Vector(pt), Vector(outline[(i + 1) % len(outline)])
                before, after = (b - a).normalized(), (c - b).normalized()
                if before.dot(after) < 0.9988:
                    keep.append(pt)
            if len(keep) >= 3:
                outline = keep
        slab(p, outline, pts, level, mat, 0.011 if arena else 0.022, arena)


def mortar(p, rows, reverse=False):
    first = len(p.faces)
    p.grid(rows, F, True, reverse)
    # Each face samples the same material, but the coarse and fine dirt are continuous inside the face.
    for j in range(first, len(p.faces)):
        uv = p.uv[j]
        u0 = min(u for u, v in uv)
        v0 = min(v for u, v in uv)
        u1 = max(u for u, v in uv)
        v1 = max(v for u, v in uv)
        p.authored_uv[j] = [
            (0.757 + 0.236 * (u - u0) / max(0.001, u1 - u0), 0.007 + 0.236 * (v - v0) / max(0.001, v1 - v0))
            for u, v in uv
        ]


def paving(m, cols):
    mod = 8.8
    for variant in range(4):
        rnd = random.Random(74871 + variant)
        p = Pedras()
        p.box(0, 0, -1.48, 8, mod, 1.411, R, 0.022)
        # Continuous ash and stone dust between the laid flags. Height follows local compaction.
        rows = [
            [
                (x, y, -0.026 + 0.003 * n3(x * 0.63, y * 0.71, variant))
                for x in (-3.97, -3.0, -2.0, -1.0, 0.0, 1.0, 2.0, 3.0, 3.97)
            ]
            for y in [-mod / 2 + mod * i / 10 for i in range(11)]
        ]
        mortar(p, rows)
        line = -mod / 2
        while line < mod / 2 - 0.09:
            d = min(mod / 2 - line, rnd.uniform(0.62, 1.20))
            if mod / 2 - line - d < 0.28:
                d = mod / 2 - line
            cuts = [-3.67]
            while cuts[-1] < 3.66:
                x = min(3.67, cuts[-1] + rnd.uniform(0.78, 1.7))
                cuts.append(3.67 if 3.67 - x < 0.37 else x)
            for j, (a, b) in enumerate(zip(cuts, cuts[1:])):
                q = rnd.uniform(0.014, 0.035)
                top = rnd.uniform(-0.019, 0.020)
                mat = F
                if rnd.random() < 0.08:
                    top -= rnd.uniform(0.017, 0.04)
                    mat = F
                pts = [(a + q, line + q), (b - q, line + q), (b - q, line + d - q), (a + q, line + d - q)]
                if j == 0 and rnd.random() < 0.075:
                    rock(p, (a + b) / 2, line + d / 2, -0.095, 0.23, 0.16, 0.083, rnd, W, 0.75)
                    continue
                split_flag(p, pts, top, mat, rnd, rnd.random() < 0.2)
            line += d
        for s in (-1, 1):
            for k in range(9):
                y = -mod / 2 + k * mod / 9 + 0.018
                a, b = sorted([s * 3.69, s * 3.99])
                d = mod / 9 - 0.039
                p.solid(
                    chipped([(a, y), (b, y), (b, y + d), (a, y + d)], rnd, 0.037),
                    -0.38,
                    0.06 + rnd.uniform(-0.014, 0.012),
                    S,
                    0.025,
                )
        # Shingles, dirt and flakes get trapped on the verge instead of all over the worn centre.
        for side in (-1, 1):
            for patch in range(3):
                yj = rnd.uniform(-3.8, 3.8)
                for j in range(rnd.randint(11, 23)):
                    xx = side * (3.65 - abs(rnd.gauss(0, 0.27)))
                    yy = yj + rnd.gauss(0, 0.23)
                    if not -4.35 < yy < 4.35:
                        continue
                    w = rnd.uniform(0.017, 0.105)
                    rock(
                        p,
                        xx,
                        yy,
                        0.013,
                        w,
                        w * rnd.uniform(0.40, 0.91),
                        w * rnd.uniform(0.29, 0.57),
                        rnd,
                        W if j % 5 else S,
                        rnd.random() * pi,
                    )
        mesh = p.mesh("Lajes_da_via_%d" % variant, m)
        for i in range(8):
            if i % 4 == variant:
                inst(
                    f"Via_processional_{i:02}",
                    mesh,
                    cols["piso"],
                    (0, -93.94 + (i + 0.5) * mod, 0),
                    pi * (i // 4),
                )
    # The ring-shaped bedding joints are cut into the same radii as the slab edges.
    p = Pedras()
    p.lathe(0, 0, [(-1.88, 23), (-0.20, 23), (-0.056, 22.98)], R, 128)
    first = len(p.faces)
    p.lathe(0, 0, [(-0.16, 0.63), (0.007, 0.61)], F, 24)
    face_atlas(p, first, [(-0.64, -0.64), (0.64, -0.64), (0.64, 0.64), (-0.64, 0.64)], 5)
    radii = [
        0.67,
        1.57,
        2.60,
        3.71,
        4.97,
        5.34,
        6.55,
        7.41,
        8.68,
        9.71,
        10.84,
        11.23,
        12.55,
        13.51,
        14.65,
        15.76,
        16.94,
        17.28,
        18.45,
        19.57,
        20.67,
        21.79,
        22.18,
        22.98,
    ]
    # Independent bedding remains continuous under chipped corners, split flags and every ring.
    # At grazing angles even a six-centimetre recess reads as a free-standing slab.
    rows = []
    for radius in [0.48] + radii:
        row = []
        for j in range(144):
            angle = tau * j / 144
            x, y = radius * cos(angle), radius * sin(angle)
            row.append((x, y, -0.009 + 0.0028 * n3(x * 1.6, y * 1.6, 8.2)))
        rows.append(row + [row[0]])
    mortar(p, rows, True)
    inst("Fundacao_da_arena", p.mesh("Leito_da_arena", m), cols["piso"])
    for quad in range(4):
        rnd = random.Random(861 + quad)
        p = Pedras()
        for k, (inner, outer) in enumerate(zip(radii, radii[1:])):
            narrow = outer - inner < 0.5
            n = max(1, round((inner + outer) * 0.5 * pi / 2 / (1.7 if narrow else 1.46)))
            offset = ((k * 7) % 11) / 11
            for j in range(n):
                a = (quad + (j + offset) / n) * pi / 2 + 0.009 / inner
                b = (quad + (j + 1 + offset) / n) * pi / 2 - 0.009 / inner
                r0 = inner + (0.016 if narrow else 0.011)
                r1 = outer - 0.010

                def xy(r, t):
                    return (r * cos(t), r * sin(t))

                pts = [xy(r0, a), xy(r1, a), xy(r1, b), xy(r0, b)]
                z = rnd.uniform(0.004, 0.012) - (0.003 if narrow else 0)
                split_flag(p, pts, z, F, rnd, rnd.random() < 0.15 and not narrow, arena=True)
        silt = random.Random(63004 + quad)
        for patch in range(25):
            rr = silt.choice(radii[3:-1])
            t0 = (quad + silt.random()) * pi / 2
            for k in range(silt.randrange(4, 13)):
                angle = t0 + silt.gauss(0, 0.22) / rr
                distance = rr + silt.gauss(0, 0.027)
                xx, yy = distance * cos(angle), distance * sin(angle)
                size = silt.uniform(0.012, 0.059)
                z = 0.012 + silt.uniform(-0.003, 0.003)
                # Denser near the gap, with a thin lip below the sole and decal plane.
                outline = [(xx + size * cos(a), yy + size * 0.56 * sin(a)) for a in (0.3, 1.74, 3.3, 4.91)]
                first = len(p.faces)
                p.face([(x, y, z + 0.0013 * (j == 0)) for j, (x, y) in enumerate(outline)], F)
                face_atlas(p, first, outline, 15)
        inst(f"Arena_pavimento_{quad}", p.mesh(f"Quadrante_de_lajes_{quad}", m), cols["piso"])
    for k, (inner, outer, z) in enumerate([(22.89, 23.57, -0.16), (23.54, 24.10, -0.33)]):
        p = Pedras()
        rnd = random.Random(91 + k)
        for j in range(24):
            a = tau * j / 96 + 0.00065
            b = tau * (j + 1) / 96 - 0.00065
            pts = [(r * cos(t), r * sin(t)) for r, t in [(inner, a), (outer, a), (outer, b), (inner, b)]]
            p.solid(chipped(pts, rnd, 0.036), z - 0.29, z, S, 0.03)
        mesh = p.mesh(f"Marches_{k}", m)
        for i in range(4):
            inst(f"Degrau_{k}_{i}", mesh, cols["piso"], rot=i * pi / 2)


def ruins(m, cols):
    for idx, (x, y, l, az) in enumerate(
        [(-12.45, -50.3, 3.0, 0.65), (9.4, -77.3, 3.1, 1.48), (-24, 11, 4.2, 2.5), (20.7, 30, 3.8, 1.8)]
    ):
        p = Pedras()
        rnd = random.Random(819 + idx)
        # A broken section of bundled shaft on its side. The sheared end is an inclined stepped fracture.
        n = 56
        aa = [tau * (j + 0.15) / n for j in range(n)]
        end = [l * (0.82 + 0.12 * cos(t) + 0.075 * sin(3 * t) + 0.028 * rnd.random()) for t in aa]

        def pt(t, axis, r):
            lateral = r * cos(t)
            return (
                axis * cos(az) - lateral * sin(az),
                axis * sin(az) + lateral * cos(az),
                r * sin(t) + 0.95,
            )

        rows = []
        for frac, rad in [(0, 0.81), (0.045, 1.05), (0.10, 1.1), (0.17, 1.00), (0.84, 0.94), (1, 0.92)]:
            row = [
                pt(
                    t,
                    (1 - frac) * (0.21 * sin(t + 0.41) + 0.09 * sin(3 * t)) + frac * end[j],
                    rad * (1 + 0.091 * cos(8 * t)),
                )
                for j, t in enumerate(aa)
            ]
            rows.append(row + [row[0]])
        p.grid(rows, S, True)
        inner = [pt(t, end[j] * 0.99 + 0.075 * sin(2 * t), 0.55) for j, t in enumerate(aa)]
        p.grid([rows[-1], inner + [inner[0]]], R)
        for j in range(n):
            p.face([pt(0, l * 0.85, 0.045), inner[j], inner[(j + 1) % n]], R)
        outer = rows[0][:-1]
        core = [pt(t, 0.23 * sin(t + 0.18) - 0.14, 0.54 * (1 + 0.07 * cos(3 * t))) for t in aa]
        p.grid([outer + [outer[0]], core + [core[0]]], R)
        for j in range(n):
            p.face([pt(0, -0.20, 0), core[(j + 1) % n], core[j]], R)
        for axial, rad, mat in [(0.31, 1.10, S), (0.42, 1.06, B), (0.53, 1.01, S)]:
            for k in range(8):
                if k in (1, 6):
                    continue
                ts = [tau * (k + (j + 0.035) / 7) / 8 for j in range(8)]
                rows = [
                    [pt(t, axial + dx, rad + dr) for t in ts]
                    for dx, dr in [(-0.044, 0), (-0.027, 0.041), (0.024, 0.042), (0.048, 0)]
                ]
                p.grid(rows, mat)
        for j in range(6):
            ww = rnd.uniform(0.28, 0.69)
            rock(
                p,
                l * 0.91 + rnd.uniform(-0.5, 0.67),
                rnd.uniform(-0.78, 0.99),
                0.19,
                ww,
                ww * 0.65,
                ww * 0.94,
                rnd,
                R,
                rnd.random() * pi,
            )
        for j in range(17):
            w = rnd.uniform(0.14, 0.64)
            rock(
                p,
                rnd.uniform(-0.8, l + 0.45),
                rnd.uniform(-1.1, 1.2),
                0,
                w,
                w * rnd.uniform(0.45, 0.85),
                w * 0.72,
                rnd,
                W,
                rnd.random() * tau,
            )
        inst(f"Tambor_cisalhado_{idx}", p.mesh(f"Tambor_cisalhado_{idx}", m), cols["casca"], (x, y, -1.50))
