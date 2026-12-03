"""Objetos estruturais de escala humana e vestígios de uso: baldaquinos, correntes, cera e depósitos."""

from cantaria import *
from arquitetura import arch


def chain(p, a, b, link=0.22):
    a, b = Vector(a), Vector(b)
    axis = (b - a).normalized()
    u = axis.cross(Vector((0, 1, 0))).normalized()
    v = axis.cross(u).normalized()
    count = max(1, round((b - a).length / (link * 1.45)))
    for j in range(count):
        c = a.lerp(b, (j + 0.5) / count)
        side = u if j % 2 else v
        path = [
            c + axis * (link * cos(tau * k / 10)) + side * (link * 0.49 * sin(tau * k / 10))
            for k in range(11)
        ]
        p.tube(path, link * 0.14, B, 5, True)


def shrine(m, cols, ys, px):
    p = Pedras()
    rnd = random.Random(2681)
    # A radial buttress makes the rectangular relief an inset reredos, with a projecting hood.
    # Battered bearing below the tabernacle. Splayed sides carry the stone down into the plinth.
    for j in range(13):
        z = -0.68 + j * 0.46
        w = 2.29 + 0.43 * max(0, 1 - (z + 0.7) / 2.9)
        front = 2.66 + 0.70 * max(0, 1 - (z + 0.7) / 2.9)
        outline = [
            (-w * 0.79, -front),
            (w * 0.79, -front),
            (w, -front + 0.52),
            (w, -0.22),
            (-w, -0.22),
            (-w, -front + 0.52),
        ]
        p.solid(outline, z, z + 0.445, W if z < -0.15 else S, 0.035)
    # A row of recessed pointed niches in the predella below the large ritual panel.
    carvings = []
    for j in range(5):
        first = len(p.faces)
        x = (j - 2) * 0.73
        path = arch((x - 0.33, -2.74, 3.39), (x + 0.33, -2.74, 3.39), 0.72, 10)
        section(p, path, 0.12, 0.155)
        for sign in (-1, 1):
            p.lathe(
                x + sign * 0.32,
                -2.73,
                [(2.67, 0.115), (2.76, 0.12), (2.85, 0.08), (3.38, 0.08), (3.45, 0.12)],
                S,
                10,
                smooth=True,
            )

        def on(u, z, r):
            return (x + u, -r, z)

        leaf(p, on, -0.045, 2.77, 2.714, 0.13, 0.85)
        carvings.append(range(first, len(p.faces)))
    for z in (2.47, 4.17, 4.57):
        p.box(0, -1.40, z, 4.57, 2.85, 0.13, S, 0.032)
    # The frieze is continuous across the ashlar, with its own tangent-space bake.
    for z0, z1 in [(2.49, 2.62), (4.23, 4.53), (5.03, 5.18)]:
        p.surface(
            [(-2.19, -2.865, z0), (2.19, -2.865, z0), (2.19, -2.865, z1), (-2.19, -2.865, z1)],
            [(0, 1, 2, 3)],
            [[(0, 0), (2, 0), (2, 1), (0, 1)]],
            "friso",
        )
    for j in range(10):
        z = 5.32 + j * 0.64
        p.box(0, -1.344, z, 4.38, 2.694, 0.616, S, 0.045)
        for s in (-1, 1):
            p.box(s * 2.20, -1.59, z, 0.49, 2.15, 0.617, S, 0.046)
    for s in (-1, 1):
        x = s * 2.25
        p.lathe(
            x,
            -2.57,
            [
                (4.91, 0.38),
                (5.17, 0.42),
                (5.36, 0.34),
                (5.45, 0.26),
                (8.02, 0.25),
                (8.10, 0.29),
                (8.20, 0.25),
                (11.40, 0.26),
                (11.64, 0.39),
                (11.79, 0.41),
            ],
            S,
            14,
            smooth=True,
        )
    for yaw in (-1, 1):
        path = arch((yaw * 2.32, -2.59, 11.71), (0, -2.59, 13.21), 1.06, 10)
        section(p, path, 0.41, 0.49)
    for j in range(12):
        a = tau * j / 12
        p.tube(
            [(0.73 * cos(a), -2.53, 12.12 + 0.73 * sin(a)), (0.88 * cos(a), -2.5, 12.12 + 0.88 * sin(a))],
            0.054,
            B,
            6,
        )
    # Continuous sill has a cornice and drip course. Bed sits behind the actual relief.
    for z, w, depth, h in [(5.0, 4.82, 2.93, 0.19), (5.21, 4.68, 2.76, 0.14), (11.68, 4.94, 2.91, 0.19)]:
        p.box(0, -depth / 2, z, w, depth, h, S, 0.05)
    for j in range(26):
        xx = rnd.uniform(-2.02, 2.02)
        length = rnd.uniform(0.14, 0.56)
        start = len(p.verts)
        rows = [
            [(xx + dx, -2.869, z) for dx in (0, w)]
            for z, w in [(4.56, 0.017), (4.48, 0.027), (4.34, 0.013), (4.56 - length, 0.002)]
        ]
        p.grid(rows, W)
        for k in range(start, len(p.verts)):
            p.pigment[k] = (0.33, 0.86, 0.63)
    from copy import copy

    variants = []
    for version in range(3):
        work = copy(p)
        if version:
            missing = set(carvings[1 if version == 1 else 4])
            for field in ("faces", "mats", "smooth", "uv", "chart"):
                setattr(work, field, [v for j, v in enumerate(getattr(p, field)) if j not in missing])
            work.tint = p.tint.copy()
            for j, (x, y, z) in enumerate(p.verts):
                plume = math.exp(-(((x + (1.4 if version == 1 else -0.85)) / (0.35 + z * 0.09)) ** 2))
                work.tint[j] = work.tint.get(j, 1) * max(
                    0.40, 1 - 0.60 * plume * max(0, 1 - abs(z - 6 * version) / 5.1)
                )
        variants.append(work.mesh("Tabernaculo_embutido_%d" % version, m))
    for side in (-1, 1):
        for i, y in enumerate(ys):
            inst(
                f"Nicho_de_procissao_{side}_{i}",
                variants[(i + side) % 3],
                cols["nave"],
                (side * px(y), y, 0),
                -side * pi / 2,
            )
            if i not in (0, 2, 4, 6):
                continue
            p = Pedras()
            x = side * px(y)
            z = 7.1 + i * 0.35 + 1.2 * 1.55
            # Wall bracket in compression, suspension chain works in tension.
            path = [(x - side * 2.2, y, 17.5), (x - side * 3.9, y - 1.45, 16.4)]
            p.tube(path, [0.14, 0.106], B, 9)
            chain(p, path[-1], (x - side * 3.9, y - 1.45, z), 0.16)
            p.tube([(x - side * 2.18, y, 15.2), path[-1]], [0.10, 0.072], B, 8)
            inst(f"Corrente_do_turibulo_{side}_{i}", p.mesh(f"Corrente_{side}_{i}", m), cols["nave"])
    # Wax over drip edges of the offering tribunes. Merged feet and strands catch the fire.
    p = Pedras()
    for j in range(21):
        a = -pi * 0.70 + j * 0.13 + rnd.random() * 0.14
        r = 1.22
        length = rnd.uniform(0.12, 0.62)
        path = [
            polar(r - 0.20, a, 0.616),
            polar(r - 0.05, a, 0.631),
            polar(r + 0.024, a, 0.575),
            polar(r - 0.024, a + 0.015, 0.51),
            polar(r - 0.045, a + 0.014, 0.60 - length),
        ]
        p.tube(path, [0.037, 0.055, 0.045, 0.032, 0.011], S, 6, True)
    mesh = p.mesh("Cera_mineralizada", m)
    for side in (-1, 1):
        import estacoes

        # A cera escorre dos soclos onde há velas (estacoes.VELAS); acompanha o soclo erguido.
        for j, (x, y, _, _, _, lift) in enumerate(estacoes.TRIBUNAS[side]):
            if any(abs(v[0] - x) < 2.2 and abs(v[1] - y) < 2.2 for v in estacoes.VELAS):
                inst(f"Cera_{side}_{j}", mesh, cols["piso"], (x, y, lift), pi * (side > 0) + j * 0.46)


def porta_da_cripta(m, cols):
    # Service door under the side arcade. The submerged stair determines its scale from the nave.
    p = Pedras()
    rnd = random.Random(273)
    for i in range(9):
        y = -2.86 + i * 0.35
        z = -0.55 + i * 0.165
        p.box(0, y, -1.55, 2.66, 0.36, z + 1.55, W if i < 5 else S, 0.032)
    p.box(0, 0.32, -1.54, 3.26, 0.84, 2.34, W, 0.049)
    for lev in range(7):
        z = 0.79 + lev * 0.40
        for side in (-1, 1):
            for j in range(2):
                p.box(side * (1.04 + j * 0.78), 0.48, z, 0.76, 1.15, 0.379, S, 0.037)
    for j in range(7):
        x = (j - 3) * 0.19
        rise = 0.40 * math.sqrt(max(0, 1 - (x / 0.72) ** 2))
        p.box(x, -0.045, 0.80, 0.183, 0.13, 1.63 + rise, W, 0.016)
    for side in (-1, 1):
        for i in range(6):
            p.box(side * 0.78, -0.08, 0.79 + i * 0.294, 0.32, 0.56, 0.278, S, 0.023)
    path = arch((-0.79, -0.08, 2.56), (0.79, -0.08, 2.56), 0.70, 16)
    from abobadas import archblocks

    archblocks(p, path, 0.29, 0.43, rnd)
    for z in (1.28, 2.11):
        p.box(0, -0.13, z, 1.42, 0.089, 0.08, B, 0.017)
    p.tube(
        [(0.29 + 0.085 * cos(tau * j / 15), -0.199, 1.62 + 0.10 * sin(tau * j / 15)) for j in range(16)],
        0.019,
        B,
        7,
    )
    # Steps sink into the talus on both sides.
    for j in range(19):
        w = rnd.uniform(0.13, 0.55)
        sgn = 1 if j % 2 else -1
        rock(
            p,
            sgn * rnd.uniform(1.15, 2.30),
            rnd.uniform(-2.4, 0.55),
            -1.02,
            w,
            w * 0.74,
            w * 1.35,
            rnd,
            W,
            0.39,
        )
    mesh = p.mesh("Porta_de_servico_2m", m)
    for side, y in ((1, -54.10), (-1, -72.6)):
        inst(f"Porta_da_cripta_{side}", mesh, cols["nave"], (side * 33.6, y, 0), -side * pi / 2)
