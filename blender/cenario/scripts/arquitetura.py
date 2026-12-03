from pedraria import *
import ornamentos

R = "rocha"
S = "pedra_talhada"
F = "piso_arena"
B = "bronze"
PYS = [-86 + 21 * i for i in range(7)]
PX = 15.2


def pier_x(y):
    return dict(zip(PYS, [PX, PX, PX, 20.1, 28.8, 23.8, PX]))[y]


def arch(a, b, h, n=20):
    a, b = Vector(a), Vector(b)

    def lift(t):
        x = abs(2 * t - 1)
        return math.sqrt(max(0, 1.65**2 - (x + 0.65) ** 2)) / math.sqrt(2.3)

    return [xyz(a.lerp(b, i / n) + Vector((0, 0, h * lift(i / n)))) for i in range(n + 1)]


def drum(p, r, z0, z1, mat, ns=96):
    p.lathe(0, 0, [(z0, r - 0.12), (z0 + 0.08, r), (z1 - 0.05, r), (z1, r - 0.045)], mat, ns)


def worn_rect(x, y, w, d, r=0.11):
    x0 = x - w / 2
    x1 = x + w / 2
    y0 = y - d / 2
    y1 = y + d / 2
    return [
        (x0 + r * 0.8, y0),
        (x1 - r * 0.75, y0 + 0.013),
        (x1, y0 + r),
        (x1 - 0.012, y1 - r * 0.7),
        (x1 - r, y1),
        (x0 + r * 0.5, y1 - 0.008),
        (x0, y1 - r),
        (x0 + 0.018, y0 + r * 0.6),
    ]


def wallx(side, y, z):
    from fraturas import bedx

    return side * (bedx(side, y, z) - 1.55)


def build(m, cols):
    def put(p, name, c="nave", loc=(0, 0, 0), rot=0, colors=True):
        return inst(name, p.mesh(name, m, colors), cols[c], loc, rot)

    import fraturas, pavimentos, cantaria, abobadas, vestigios, escarpas

    fraturas.cliffs(m, cols)
    escarpas.bedding(m, cols)
    fraturas.apse(m, cols)
    for back in (False, True):
        p = Pedras()
        rows = []
        for k in range(59 if back else 36):
            row = []
            z = -3 + 2 * k
            for j in range(57):
                x = -44 + 88 * j / 56
                y = (65 if back else -103) + (1 if back else -1) * (
                    1.7 * sin(x * 0.12 + z * 0.16) + 2.2 * n3(x * 0.13, z * 0.24, 2.1)
                )
                if back:
                    top = 45 + 11 * abs(x / 44) + 3.2 * sin(x * 0.31) + 3.8 * n3(x * 0.19, 11, 9)
                    zz = -3 + (top + 3) * k / 58
                    yy = (
                        66
                        - 5.3 * (abs(x) / 44) ** 1.65
                        + 2.1 * sin(x * 0.21 + zz * 0.12)
                        + 1.4 * sin(zz * 0.83 + x * 0.15)
                        + 2.55 * n3(x * 0.23, zz * 0.24, 7)
                    )
                    row.append((x, yy, zz))
                else:
                    row.append((x, y, z))
            rows.append(row)
        # Entrance opening behind the processional door, on southern transverse wall.
        if back:
            p.grid(rows, R)
        else:
            p.grid([r[:25] for r in rows], R, reverse=True)
            p.grid([r[32:] for r in rows], R, reverse=True)
            p.grid([r[24:33] for r in rows[6:]], R, reverse=True)
        put(p, "Fundo_da_abside" if back else "Rocha_da_entrada", "casca")
    pavimentos.ruins(m, cols)
    # Stairs and the low vaulted throat. Blocks follow the descent.
    p = Pedras()
    n = 78
    start = -135
    step = 0.53
    rise = 0.172
    for i in range(n):
        z = (n - 1 - i) * rise
        y = start + (i + 0.5) * step
        for side in (-1, 1):
            p.solid(
                worn_rect(side * 1.08, y, 2.15, 0.525, 0.045),
                z - 0.48,
                z + rng.uniform(-0.009, 0.009),
                S,
                0.033,
            )
    put(p, "Descida_78_degraus", "entrada")
    for side in (-1, 1):
        p = Pedras()
        rows = []
        for k in range(11):
            row = []
            for i in range(80):
                y = -135 + i * 0.53
                z = max(0, (77 - i) * rise)
                row.append((side * (2.24 + 0.24 * n3(y * 1.1, k * 0.55, side * 3)), y, z - 0.45 + k * 0.49))
            rows.append(row)
        p.grid(rows, R, reverse=side == 1)
        put(p, "Galeria_da_descida_%d" % side, "entrada")
    p = Pedras()
    rows = []
    for i in range(80):
        y = -135 + i * 0.53
        z = max(0, (77 - i) * rise)
        rows.append(
            [
                (
                    2.4 * cos(pi * j / 15),
                    y,
                    z + 2.84 + 1.45 * sin(pi * j / 15) + 0.12 * n3(j * 0.52, y * 0.41, 5),
                )
                for j in range(16)
            ]
        )
    p.grid(rows, R)
    for i in range(0, 78, 8):
        y = -135 + i * 0.53
        z = (77 - i) * rise
        v = (
            [(-2.13, y, z - 0.15), (-2.13, y, z + 2.65)]
            + [(-2.13 * cos(pi * j / 16), y, z + 2.65 + 1.32 * sin(pi * j / 16)) for j in range(1, 17)]
            + [(2.13, y, z - 0.15)]
        )
        p.tube(v, 0.155, S, 8)
    put(p, "Abobada_baixa_e_arcos", "entrada")
    pavimentos.paving(m, cols)
    import marcos

    marcos.build(m, cols)
    p = Pedras()
    p.box(0, -94.1, -0.62, 7.8, 1.22, 0.615, S)
    put(p, "Soleira_da_nave", "entrada")
    # Water and the inner membrane form separate shader slots.
    p = Pedras()
    p.face([(-42, -104, -0.72), (42, -104, -0.72), (42, 66, -0.72), (-42, 66, -0.72)], "agua")
    put(p, "agua", "agua", colors=False)
    p = Pedras()
    rows = []
    for i in range(28):
        y = -105 + i * 172 / 27
        rows.append(
            [
                (
                    42 * cos(pi * j / 48),
                    y,
                    43.3 + 26.6 * sin(pi * j / 48) + 0.42 * sin(y * 0.067) * sin(pi * j / 48),
                )
                for j in range(49)
            ]
        )
    for k in range(1, 16):
        a = pi * 0.5 * k / 15
        rows.append(
            [
                (
                    42 * cos(pi * j / 48),
                    67 + 22 * sin(a),
                    43.3 + 26.6 * sin(pi * j / 48) - 65 * (1 - cos(a)),
                )
                for j in range(49)
            ]
        )
    p.grid(rows, "nebulosa", True)
    put(p, "teto_nebulosa", "agua", colors=False)
    cantaria.pier(m, cols, PYS, pier_x)
    import abobada_rompida
    abobada_rompida.build(m, cols, PYS, pier_x)
    abobadas.balcony(m, cols, PYS, pier_x)
    vestigios.shrine(m, cols, PYS, pier_x)
    vestigios.porta_da_cripta(m, cols)
    # Throne quarried directly into the apse. Tall retable like a stone instrument behind the guardian.
    p = Pedras()
    for j in range(7):
        w = 24.6 - j * 1.72
        d = 17.6 - j * 1.29
        yy = 50.3 + j * 0.28
        p.solid(worn_rect(0, yy, w, d, 0.95), j * 0.48 - 1.18, j * 0.48 - 0.64, S, 0.12)
    for side in (-1, 1):
        for j in range(8):
            x = side * (5.1 + j * 1.48)
            y = 59.3 - 6 * (j / 7) ** 1.7
            h = 53 - 2.6 * j + 2 * cos(j * 1.5)
            r = 0.98 - j * 0.035
            p.lathe(
                x,
                y,
                [
                    (-1.1, r * 1.58),
                    (1.4, r * 1.58),
                    (2.1, r * 1.17),
                    (9, r),
                    (h * 0.72, r * 0.91),
                    (h - 4, r * 0.69),
                    (h - 1.5, r * 0.33),
                    (h, 0.035),
                ],
                S,
                14,
                7,
                0.125,
            )
            p.tube(
                [(x, y - 0.92, 4), (x, y - 0.91, h * 0.66), (x, y - 0.46, h - 2)],
                [0.15, 0.14, 0.04],
                B,
                7,
            )
        for k in range(3):
            xx = (12.6 + k * 1.5) * side
            if side == 1:
                # Arquivoltas da moldura: as mesmas aduelas das nervuras da nave (nervuras.py).
                import nervuras

                nervuras.aduelas(
                    p,
                    arch((xx, 56 - k * 0.8, 17), (-xx, 56 - k * 0.8, 17), 29 + k * 1.7, 36),
                    1.15 if k else 1.95,
                    1.35 if k else 2.3,
                    random.Random(8841 + k),
                )
    ornamentos.retable(p)
    put(p, "Retabulo_do_deus_velado", "altar")
    collision(m, cols, put)


def collision(m, cols, put):
    # Physical floor is continuous across the 3–6 cm visual joints.
    def emit(p, name):
        put(p, name + "-colonly", "colisao", colors=False)

    p = Pedras()
    p.box(0, -58.8, -1.7, 8.0, 71.2, 1.7, R, 0.001)
    import estacoes

    for ss in (-1, 1):
        for xx, yy, _, _, _, lift in estacoes.TRIBUNAS[ss]:
            p.lathe(xx, yy, [(-1.6, 1.48), (-0.12, 1.45), (0.15 + lift, 1.24), (0.61 + lift, 1.23)], R, 12)
    for side in (-1, 1):
        p.box(side * 4.04, -93.70, -1.54, 3.47, 4.78, 1.535, R, 0.018)
    import marcos

    for xx, yy, _, _ in marcos.MARCOS:
        p.lathe(xx, yy, [(-1.6, marcos.RAIO), (1.25, marcos.RAIO * 0.8)], R, 10)
    emit(p, "Via")
    p = Pedras()
    drum(p, 23.04, -1, 0, R, 96)
    drum(p, 23.59, -1, -0.16, R, 96)
    drum(p, 24.12, -1, -0.33, R, 96)
    emit(p, "Arena")
    p = Pedras()
    p.box(0, 0, -2.45, 93, 144, 0.95, R, 0.001)
    p.box(0, -87.5, -2.45, 93, 35.2, 0.95, R, 0.001)
    # Submerged gallery footings and the fallen ribs/drums carry simple proxies.
    for side in (-1, 1):
        for j in range(21):
            p.lathe(
                side * 31.2, -99 + j * 7, [(-1.55, 1.23), (-0.35, 1.12), (0.39, 0.81), (8.25, 0.78)], R, 8
            )
    for xx, yy, h in [
        (-12.45, -50.3, 0.75),
        (9.4, -77.3, 0.70),
        (-24, 11, 0.92),
        (20.7, 30, 0.75),
    ]:
        p.box(xx + 0.55, yy, -1.5, 2.6, 1.66, 1.5 + h, R, 0.17)
    from abobada_rompida import fall_center

    for i in (2, 5):
        xx, yy = fall_center(i, PYS, pier_x)
        p.lathe(xx, yy, [(-1.52, 2.63), (-0.94, 2.36), (-0.54, 1.21)], R, 12, scale_y=0.72)
    emit(p, "Leito")
    p = Pedras()
    for i in range(78):
        yy = -135 + (i + 0.5) * 0.53
        z = (77 - i) * 0.172
        p.box(0, yy, z - 0.6, 4.44, 0.53, 0.6, R, 0.001)
    emit(p, "Degraus")
    for s in (-1, 1):
        p = Pedras()
        p.grid(
            [[(s * 2.22, -135 + i * 0.53, (77 - i) * 0.172 + dz) for i in range(79)] for dz in (-0.5, 4.6)],
            R,
            reverse=s == 1,
        )
        emit(p, "Parede_escada_%d" % s)
        p = Pedras()
        from escarpa_exposta import front_depth, shape

        p.grid(
            [
                [
                    (s * (front_depth(u, z, s) - 1.15), u, z)
                    for u in [-105 + i * 2.15 for i in range(81)]
                    for z in [(-3 + band * (shape(u, s)[1] + 3))]
                ]
                for band in (0.0, 0.18, 0.53, 1.0)
            ],
            R,
            reverse=s == 1,
        )
        emit(p, "Parede_nave_%d" % s)
        p = Pedras()
        for y in PYS:
            p.lathe(
                s * pier_x(y),
                y,
                [(-2, 4), (-0.2, 3.6), (1.5, 2.9), (3, 2.65), (40, 2.38), (45, 3.8)],
                R,
                12,
            )
        emit(p, "Bases_pilares_%d" % s)
    p = Pedras()
    p.grid(
        [
            [
                (x, front_depth(x, z, 0, True) - 1.15, z)
                for x in [-46 + j * 2 for j in range(47)]
                for z in [-3 + band * (shape(x, 0, True)[1] + 3)]
            ]
            for band in (0.0, 0.18, 0.53, 1.0)
        ],
        R,
    )
    emit(p, "Fundo")
