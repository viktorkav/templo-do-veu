"""Abóbadas com aduelas de seção composta, panos quebrados, galerias e entulho de queda."""

from cantaria import *
from arquitetura import arch


def archblocks(p, pts, width, height, rnd, mat=S, omit=()):
    # Every voussoir follows the intrados. A recessed joint separates adjacent curved blocks.
    pts = list(map(Vector, pts))
    simple = [
        (-0.88, 0.65),
        (0.88, 0.65),
        (0.88, 0.1),
        (0.55, 0.0),
        (0.50, -0.30),
        (0.22, -0.40),
        (0, -0.72),
        (-0.22, -0.40),
        (-0.50, -0.30),
        (-0.55, 0),
        (-0.88, 0.1),
    ]
    for j, (a, b) in enumerate(zip(pts, pts[1:])):
        if j in omit:
            continue
        first = len(p.verts)
        section(
            p, [a.lerp(b, 0.009), a.lerp(b, 0.991)], width * rnd.uniform(0.984, 1.016), height, mat, simple
        )
        # Cada aduela tem o seu tom e algumas foram repostas ou escureceram: de 50 m de distância
        # é o que desenha as juntas (o rebaixo de 2 cm some).
        tone = random.Random(int(a.x * 131 + a.y * 71 + a.z * 37) + j * 977)
        shade = (tone.uniform(0.62, 0.96), tone.uniform(0.40, 0.56), tone.uniform(0.98, 1.08))[
            tone.choices((0, 1, 2), (0.64, 0.26, 0.10))[0]
        ]
        for i in range(first, len(p.verts)):
            p.tint[i] = shade


def vault(m, cols, ys, px):
    for i, y in enumerate(ys):
        p = Pedras()
        rnd = random.Random(3117 + i)
        span = px(y)

        def point(side, t, off):
            dx = (1 - cos(pi * 0.47 * t)) / (1 - cos(pi * 0.47))
            return Vector(
                (
                    side * span * (1 - dx),
                    off * dx,
                    42.80 + (22.65 + 1.8 * abs(off) / 10.5) * sin(pi * 0.48 * t) / sin(pi * 0.48),
                )
            )

        for side in (-1, 1):
            for off in (-10.5, 0, 10.5):
                path = [point(side, j / 21, off) for j in range(22)]
                broken = i in (2, 5) and side == (-1 if i == 2 else 1) and off == 10.5
                archblocks(
                    p,
                    path,
                    1.25 if off else 1.54,
                    1.77 if off else 2.22,
                    rnd,
                    omit=range(11, 18) if broken else (),
                )
            # Stone cells laid on the fan. The remaining lengths differ by windward side and collapse.
            for sign in (-1, 1):
                cells = 7
                for j in range(cells):
                    rlo = 0.10
                    end = (
                        0.41
                        + 0.12 * sin(i * 1.78 + side * 1.3 + sign * 0.8)
                        + 0.15 * cos(j * 0.79 + sign * 1.2)
                    )
                    if (i == 2 and side < 0 or i == 5 and side > 0) and sign == 1:
                        end = 0.29 + 0.045 * cos(j)
                    if (i + sign) % 4 == 1:
                        end += 0.24
                    layers = max(2, round((end - rlo) * 12))
                    for k in range(layers):
                        t0 = rlo + (end - rlo) * k / layers + 0.0005
                        t1 = rlo + (end - rlo) * (k + 1) / layers - 0.0005
                        off0 = sign * (10.5 * j / cells + 0.013)
                        off1 = sign * (10.5 * (j + 1) / cells - 0.013)

                        def web(t, off):
                            a = point(side, t, off)
                            a.z += 0.58 + 0.6 * sin(pi * abs(off) / 10.5) * sin(pi * t)
                            return a

                        verts = [web(t0, off0), web(t0, off1), web(t1, off1), web(t1, off0)]
                        if k == layers - 1:
                            verts[2] += (verts[1] - verts[2]) * rnd.uniform(0, 0.18) + (
                                verts[3] - verts[2]
                            ) * rnd.uniform(0, 0.23)
                        # Surface faces outward toward the nave underside.
                        if (verts[1] - verts[0]).cross(verts[2] - verts[0]).z > 0:
                            verts.reverse()
                        stone = R if k == layers - 1 and rnd.random() < 0.28 else S
                        for face in ((0, 1, 2), (0, 2, 3)):
                            p.face([verts[j] for j in face], stone)
                        up = Vector((0, 0, 0.42 + rnd.random() * 0.28))
                        for face in ((2, 1, 0), (3, 2, 0)):
                            p.face([verts[j] + up for j in face], R)
                        for a, b in zip(verts, verts[1:] + verts[:1]):
                            p.face([b, a, a + up, b + up], R)
            for off in (-8, 8):
                outer = arch((side * span, 0, 42.8), (side * 39, off, 43.8), 12, 15)
                archblocks(p, outer, 0.93, 1.22, rnd)
        # Boss as a carved, pendant corolla, at each crossing and along the decorative ridge.
        for off, z in [(0, 65.45), (10.5, 67.25)]:
            p.lathe(
                0,
                off,
                [
                    (z - 2.35, 0.19),
                    (z - 2.04, 0.56),
                    (z - 1.62, 0.70),
                    (z - 1.28, 1.10),
                    (z - 0.94, 1.48),
                    (z - 0.49, 1.64),
                    (z + 0.26, 1.36),
                ],
                S,
                24,
                8,
                0.126,
            )
            for j in range(8):
                a = tau * j / 8

                def on(u, zz, r):
                    return (r * cos(a) - u * sin(a), off + r * sin(a) + u * cos(a), zz)

                leaf(p, on, -0.13, z - 2.02, 0.52, 0.36, 1.13)
            if off:
                path = [(0, off * j / 11, 65.45 + 1.8 * (j / 11) ** 1.15) for j in range(12)]
                section(p, path, 0.53, 0.86)
        inst(f"Nervuras_tramo_{i:02}", p.mesh(f"Abobada_de_pedra_{i}", m), cols["nave"], (0, y, 0))
        if i in (2, 5):
            # Fallen voussoirs kept out of the travel lanes.
            sign = -1 if i == 2 else 1
            cx = sign * max(7, span * 0.48)
            cy = y + 6.3
            p = Pedras()
            for j in range(32):
                w = rnd.uniform(0.25, 1.64)
                rock(
                    p,
                    rnd.gauss(0, 2.05),
                    rnd.gauss(0, 1.35),
                    -1.50,
                    w,
                    w * 0.69,
                    w * 0.96,
                    rnd,
                    S if j % 3 else R,
                    rnd.random() * pi,
                )
            for j in range(4):
                xx = rnd.uniform(-2.3, 2.3)
                yy = rnd.uniform(-1.3, 1.3)
                section(
                    p, [(xx, yy, -0.62 + j * 0.16), (xx + 1.14, yy + 0.51, -0.39 + j * 0.16)], 0.73, 1.01
                )
            inst(f"Queda_da_nervura_{i:02}", p.mesh(f"Queda_{i}", m), cols["casca"], (cx, cy, 0))


def balcony(m, cols, ys, px):
    for variant in range(4):
        p = Pedras()
        rnd = random.Random(538 + variant)
        for k in range(3):
            yy = k * 7
            broken = variant == 2 and k == 1
            p.lathe(0, yy, [(-1.75, 1.26), (-0.62, 1.29), (-0.27, 1.15), (0.10, 1.12), (0.39, 0.87)], W, 16)
            z = 0.4
            for lev in range(10):
                rr = 0.78 if lev < 8 else 0.92
                p.lathe(
                    0, yy, [(z, rr - 0.03), (z + 0.05, rr), (z + 0.70, rr), (z + 0.75, rr - 0.035)], S, 14
                )
                z += 0.78
            p.box(0.52, yy, 8.13, 2.72, 1.94, 0.49, S, 0.09)
            path = arch((0, yy, 8.52), (0, yy + 7, 8.52), 4.63, 14)
            archblocks(p, path, 0.95, 1.0, rnd, omit=range(5, 12) if broken else ())
            for j, (a, b) in enumerate(zip(path, path[1:])):
                if broken and 4 <= j <= 11:
                    continue
                ya, yb = a[1] + 0.012, b[1] - 0.012
                za, zb = a[2] + 0.32, b[2] + 0.32
                rows = [
                    [(xx, ya, za), (xx, yb, zb), (xx, yb, 14.01), (xx, ya, 14.01)] for xx in (-0.71, 1.30)
                ]
                for row in rows:
                    p.face(row, S)
                p.face([rows[0][2], rows[1][2], rows[1][3], rows[0][3]], S)
            # Back of the ambulatory is a dry-laid retaining wall, sunk into the quarry.
            for j in range(4):
                for level in range(5):
                    y0 = yy + j * 1.75 + (level % 2) * 0.62
                    p.box(4.28, y0, 10.1 + level * 0.80, 3.2, 1.71, 0.76, S, 0.069)
            for j in range(4):
                if broken and j in (1, 2):
                    continue
                y0 = yy + (j + 0.5) * 1.75
                p.box(1.48, y0, 14.04, 4.65, 1.71, 0.46, S, 0.057)
                p.box(1.4, y0, 14.51, 4.8, 1.71, 0.24, S, 0.036)
                p.box(-0.71, y0, 14.74, 0.57, 1.71, 0.18, S, 0.027)
                p.lathe(
                    -0.72,
                    y0 - 0.78,
                    [
                        (14.91, 0.22),
                        (15.03, 0.21),
                        (15.20, 0.15),
                        (15.62, 0.11),
                        (15.81, 0.21),
                        (15.87, 0.22),
                    ],
                    S,
                    10,
                    smooth=True,
                )
                p.box(-0.71, y0, 15.88, 0.51, 1.72, 0.22, S, 0.046)
            # The projecting floor is carried on a stepped corbel, connected to a lower pier and rock.
            for j in range(4):
                p.box(
                    1.32 - j * 0.24, yy, 11.71 + j * 0.54, 2.45 + j * 0.46, 1.36 + j * 0.15, 0.56, S, 0.072
                )
            if k == 0:
                # Side door, screwed into the backwall with real, human-sized steps and jambs.
                for j in range(3):
                    p.box(1.55 + j * 0.36, yy + 2.8, 14.70, 1.5 - j * 0.31, 1.84, 0.18 * (j + 1), S, 0.025)
                p.face(
                    [
                        (2.58, yy + 2.13, 15.21),
                        (2.58, yy + 3.47, 15.21),
                        (2.58, yy + 3.47, 17.45),
                        (2.58, yy + 2.13, 17.45),
                    ],
                    W,
                )
                for s in (-1, 1):
                    for j in range(5):
                        p.box(2.64, yy + 2.8 + s * 0.79, 15.18 + j * 0.38, 0.70, 0.31, 0.35, S, 0.035)
                archblocks(
                    p, arch((2.63, yy + 2.02, 17.05), (2.63, yy + 3.58, 17.05), 0.76, 10), 0.34, 0.38, rnd
                )
            # Fallen masonry banks over the lower feet, tying each bay to the floor.
            for j in range(12):
                w = rnd.uniform(0.32, 1.1)
                rock(
                    p,
                    rnd.uniform(1.1, 6),
                    yy + rnd.uniform(-2, 4),
                    -1.56,
                    w,
                    w * 0.7,
                    w * 1.6,
                    rnd,
                    W,
                    0.25,
                )
        mesh = p.mesh(f"Galeria_apoiada_{variant}", m)
        for side in (-1, 1):
            for i in range(7):
                if (i + (1 if side > 0 else 3)) % 4 != variant:
                    continue
                yy = -99 + i * 21
                inst(
                    f"Galeria_lateral_{side}_{i}",
                    mesh,
                    cols["nave"],
                    (side * 31.2, yy if side == 1 else yy + 21, 0),
                    pi if side < 0 else 0,
                )
    # Clerestory arcade: archivolts, solid tympana and traceried parapets.
    p = Pedras()
    rnd = random.Random(1333)
    pts = arch((0, 0, 38.8), (0, 21, 38.8), 10.9, 24)
    archblocks(p, pts, 0.93, 1.28, rnd)
    for j in range(12):
        ya = j * 1.75 + 0.03
        yb = ya + 1.69
        za = pts[j * 2][2] + 0.57
        zb = pts[(j + 1) * 2][2] + 0.57
        for x in (-0.58, 0.58):
            p.face([(x, ya, za), (x, yb, zb), (x, yb, 51.13), (x, ya, 51.13)], S)
        p.box(0, (ya + yb) / 2, 51.13, 1.65, 1.72, 0.37, S, 0.07)
        p.lathe(0, ya, [(51.48, 0.25), (51.61, 0.27), (51.75, 0.17), (53.03, 0.17), (53.17, 0.26)], S, 10)
        archblocks(p, arch((0, ya, 53.16), (0, ya + 1.75, 53.16), 0.94, 8), 0.22, 0.33, rnd)
    mesh = p.mesh("Clerestorio_de_cantaria", m)
    for side in (-1, 1):
        for i, y in enumerate(ys[:-1]):
            dx = side * (px(ys[i + 1]) - px(y))
            inst(
                f"Clerestorio_{side}_{i}",
                mesh,
                cols["nave"],
                (side * px(y), y, 0),
                -math.atan2(dx, 21),
                (1, math.hypot(dx, 21) / 21, 1),
            )


def panos_longitudinais(m, cols, ys, px):
    for i, y in enumerate(ys[:-1]):
        p = Pedras()
        rnd = random.Random(77 + i)
        for side in (-1, 1):

            def web(t, f):
                dx = (1 - cos(pi * 0.47 * t)) / (1 - cos(pi * 0.47))
                longitudinal = f * (21 - 21 * dx) + 10.5 * dx
                rootx = blend(px(y), px(ys[i + 1]), f)
                height = 42.80 + 24.45 * sin(pi * 0.48 * t) / sin(pi * 0.48)
                height += ((1 - dx) ** 1.27) * sin(pi * f) ** 0.76 * 10.1 + 0.64
                return Vector((side * rootx * (1 - dx), longitudinal, height))

            for j in range(12):
                end = 0.60 + 0.12 * cos(j * 0.53 + i * 1.71 + side) + 0.10 * sin(i * 2.05 + j * 0.41)
                if i == 2 and side < 0 or i == 5 and side > 0:
                    end -= 0.13
                if i in (1, 4) and j > 5:
                    end += 0.10
                layers = max(5, round(end * 14))
                for k in range(layers):
                    t0 = 0.018 + (end - 0.018) * k / layers + 0.0008
                    t1 = 0.018 + (end - 0.018) * (k + 1) / layers - 0.0008
                    f0 = j / 12 + 0.0009
                    f1 = (j + 1) / 12 - 0.0009
                    verts = [web(t0, f0), web(t0, f1), web(t1, f1), web(t1, f0)]
                    if k == layers - 1:
                        verts[2] = verts[2].lerp(verts[1], rnd.uniform(0.08, 0.81))
                    if (verts[1] - verts[0]).cross(verts[2] - verts[0]).z > 0:
                        verts.reverse()
                    mat = R if k == layers - 1 and rnd.random() < 0.24 else S
                    up = Vector((0, 0, 0.54 + rnd.random() * 0.31))
                    for ids in ((0, 1, 2), (2, 3, 0)):
                        p.face([verts[n] for n in ids], mat)
                        p.face([verts[n] + up for n in reversed(ids)], R)
                    for a, b in zip(verts, verts[1:] + verts[:1]):
                        p.face([b, a, a + up, b + up], R)
                # Subordinate liernes follow the ashlar web and terminate in the broken edge.
                if j in (2, 5, 8):
                    path = [web(t * 0.88 * end / 11, j / 12) - Vector((0, 0, 0.18)) for t in range(12)]
                    archblocks(p, path, 0.44, 0.64, rnd)
        for off, z in [(0, 65.45), (10.5, 67.25)]:
            p.lathe(
                0,
                off,
                [
                    (z - 2.89, 0.16),
                    (z - 2.57, 0.45),
                    (z - 2.29, 0.68),
                    (z - 1.99, 0.89),
                    (z - 1.74, 0.88),
                    (z - 1.49, 1.42),
                ],
                S,
                24,
                8,
                0.13,
            )
            for j in range(8):
                a = tau * j / 8
                p.tube(
                    [
                        (0.55 * cos(a), off + 0.55 * sin(a), z - 2.34),
                        (1.19 * cos(a + 0.12), off + 1.19 * sin(a + 0.12), z - 1.75),
                        (1.44 * cos(a + 0.16), off + 1.44 * sin(a + 0.16), z - 1.28),
                    ],
                    [0.12, 0.22, 0.10],
                    S,
                    7,
                )
            p.lathe(0, off, [(z - 1.75, 0.91), (z - 1.70, 1.01), (z - 1.62, 0.98)], B, 24)
        path = [(0, 10.5 + 10.5 * j / 11, 67.25 - 1.8 * j / 11) for j in range(12)]
        section(p, path, 0.54, 0.86)
        inst(f"Panos_longitudinais_{i}", p.mesh(f"Abobada_sobre_galeria_{i}", m), cols["nave"], (0, y, 0))


def medalhoes(m, cols, ys):
    # Large foliate bosses are read from underneath. The corolla crosses the voussoir seams.
    p = Pedras()
    for n, (radius, drop) in enumerate([(2.75, 2.05), (1.64, 2.69)]):
        p.lathe(
            0,
            0,
            [
                (-drop - 0.14, radius * 0.80),
                (-drop - 0.11, radius * 0.94),
                (-drop - 0.03, radius),
                (-drop + 0.12, radius * 0.97),
                (-drop + 0.16, radius * 0.79),
            ],
            B if n else S,
            48,
            8,
            0.047,
        )
    for j in range(10):
        a = tau * j / 10
        rows = []
        for k, (rr, w, zz) in enumerate(
            [
                (0.45, 0.10, -2.92),
                (0.88, 0.34, -3.05),
                (1.34, 0.46, -2.90),
                (1.82, 0.39, -2.69),
                (2.18, 0.34, -2.50),
                (2.39, 0.19, -2.47),
                (2.65, 0.015, -2.27),
            ]
        ):
            row = []
            for v in (-1, -0.55, 0, 0.55, 1):
                y = v * w + 0.11 * sin(k * 0.74)
                z = zz + 0.19 * abs(v) - 0.12 * (1 - abs(v))
                row.append((rr * cos(a) - y * sin(a), rr * sin(a) + y * cos(a), z))
            rows.append(row)
        p.grid(rows, S, reverse=False)
        line = [
            (rr * cos(a) - yy * sin(a), rr * sin(a) + yy * cos(a), zz)
            for rr, yy, zz in [
                (0.78, 0.05, -3.13),
                (1.33, 0.10, -3.06),
                (1.83, 0.09, -2.83),
                (2.19, 0.00, -2.61),
                (2.47, -0.04, -2.47),
            ]
        ]
        p.tube(line, [0.046, 0.061, 0.052, 0.039, 0.014], B, 7)
    p.lathe(
        0, 0, [(-3.48, 0.14), (-3.32, 0.43), (-3.12, 0.66), (-3.00, 0.66), (-2.84, 0.49)], B, 24, 8, 0.12
    )
    mesh = p.mesh("Flor_com_disco_velado", m)
    for i, y in enumerate(ys):
        inst(f"Chave_do_tramo_{i}", mesh, cols["nave"], (0, y, 65.45), i * 0.35)
        inst(f"Chave_diagonal_{i}", mesh, cols["nave"], (0, y + 10.5, 67.25), i * 0.22, (0.86, 0.86, 1))
