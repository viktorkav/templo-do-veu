from arquitetura import *
from collections import Counter
from mathutils import Vector
import json


# Folds follow the outer surface of the garment along its full fall.
def drape(p, levels, mat, seed, pleats=14):
    rows = []
    n = pleats * 6
    for j, (z, w, d, cx, cy) in enumerate(levels):
        row = []
        for k in range(n):
            a = tau * k / n
            q = j / (len(levels) - 1)
            fold = sin(a * pleats + 1.2 * q + 0.6 * sin(a * 3 + seed) + 0.24 * sin(q * 5 + a)) + 0.33 * sin(
                a * pleats * 2 + 0.85 * q
            )
            r = 1 + 0.098 * fold + 0.028 * n3(cos(a) * 2, 5 * q + seed, sin(a) * 2)
            row.append(
                (cx + w * r * cos(a), cy + d * r * sin(a), z + 0.023 * w * sin(3 * a + seed) * (1 - q))
            )
        rows.append(row + [row[0]])
    p.grid(rows, mat, True)
    p.face(rows[-1][:-1], mat)


def hand(p, root, side, size, mat, up=1):
    x, y, z = root
    p.blob(root, (size * 0.72, size * 0.39, size * 0.89), mat, 12 + side, 12, 8, 0.09)
    for j in range(4):
        xx = x + side * size * (0.42 - j * 0.28)
        length = size * (1.10 + 0.18 * sin(j * 1.3))
        p.tube(
            [
                (xx, y, z + size * 0.43),
                (xx + side * 0.12 * size, y - size * 0.07, z + length),
                (xx - side * 0.09 * size, y + 0.09 * size, z + length * 1.51),
                (xx - side * 0.34 * size, y + 0.18 * size, z + length * 1.68),
            ],
            [0.14 * size, 0.12 * size, 0.095 * size, 0.043 * size],
            mat,
            7,
            True,
        )
    p.tube(
        [
            (x - side * 0.4 * size, y, z),
            (x - side * 0.85 * size, y - 0.18 * size, z + 0.26 * size),
            (x - side * 1.01 * size, y - 0.19 * size, z + 0.74 * size),
        ],
        [0.21 * size, 0.15 * size, 0.07 * size],
        mat,
        7,
    )


def ring_halo(p, cx, cy, cz, r, rr, mat, n=72):
    pts = [(cx + r * cos(tau * i / n), cy, cz + r * sin(tau * i / n)) for i in range(n + 1)]
    p.tube(pts, rr, mat, 8, True)


def idol():
    p = Pedras()
    drape(
        p,
        [
            (0.1, 7.4, 5.0, 0, -0.3),
            (0.48, 7.15, 5.05, 0, -0.45),
            (3, 6.55, 4.63, 0, -0.37),
            (6.3, 6.24, 4.86, 0, -0.8),
            (9, 6.63, 5.32, 0, -1.03),
            (11.6, 6.57, 4.54, 0, -0.6),
            (14.2, 4.62, 3.6, 0, 0.15),
            (17.4, 4.25, 3.32, 0, 0.47),
            (21.5, 5.21, 3.32, 0, 0.46),
            (24.0, 6.65, 3.2, 0, 0.28),
            (25.4, 5.48, 3.02, 0, 0.28),
            (27, 3.05, 2.40, 0, 0.1),
            (28, 1.83, 1.69, 0, -0.22),
        ],
        S,
        1,
        23,
    )
    # An eyeless veil, and overlapping gorgets echo the sections of the nave.
    drape(
        p,
        [
            (23.8, 3.0, 2.0, 0, -0.41),
            (25.6, 3.17, 2.1, 0, -0.69),
            (27.8, 2.54, 2.40, 0, -0.83),
            (29.9, 2.37, 2.19, 0, -0.50),
            (31.8, 1.8, 1.9, 0, 0.02),
            (33.1, 0.9, 0.94, 0, 0.44),
            (33.5, 0.25, 0.25, 0, 0.69),
        ],
        S,
        3,
        15,
    )
    for j in range(6):
        path = []
        for i in range(29):
            f = i / 28
            xx = -4.4 + 8.8 * f
            path.append(
                (
                    xx,
                    -1.65 - 1.84 * sin(pi * f),
                    24.6 - 2.7 * sin(pi * f) - j * 0.37 + 0.13 * cos(4 * pi * f),
                )
            )
        p.tube(path, 0.12 if j % 2 else 0.16, B, 7)
    for s in (-1, 1):
        p.blob((s * 4.22, -3.95, 9.52), (2.4, 2.44, 2.08), S, 45 + s, 18, 10, 0.13)
        for j, (elbow, palm) in enumerate(
            [
                ((8.5, -1.2, 19.0), (10.8, -2.8, 27.3)),
                ((10.3, 1.9, 24.4), (12.25, 0.8, 32.35)),
                ((8.2, 4.0, 27.8), (9.5, 3.5, 35.0)),
            ]
        ):
            ex, ey, ez = elbow
            hx, hy, hz = palm
            p.tube(
                [
                    (s * 4.6, j * 0.85, 23.2 + j * 0.67),
                    (s * 6.3, j * 0.66, 23.3 + j * 0.41),
                    (s * ex, ey, ez),
                    (s * (ex * 0.55 + hx * 0.45), ey * 0.6 + hy * 0.4, ez * 0.57 + hz * 0.43),
                    (s * hx, hy, hz),
                ],
                [2.15 - j * 0.19, 1.92 - j * 0.17, 1.26 - j * 0.1, 1.42 - j * 0.12, 0.69 - j * 0.045],
                S,
                14,
                True,
            )
            p.blob((s * 6.4, j * 0.66, 23.2 + j * 0.55), (1.89, 1.9, 1.85), S, 62 + j, 14, 8, 0.18)
            hand(p, (s * hx, hy, hz + 0.69), s, 1.24 - j * 0.16, S)
        for j in range(8):
            x = s * (3.0 + j * 0.43)
            p.tube(
                [
                    (x, -2.04, 23.5),
                    (s * (4.2 + j * 0.51), -1.19, 22.6),
                    (s * (5.8 + j * 0.51), -0.66, 21.7 + j * 0.14),
                ],
                [0.26, 0.32, 0.11],
                B,
                7,
            )
    # Mineral tears branch across the veil, and run off the flanks of the throne.
    for ss in (-1, 1):
        for j in range(7):
            xx = ss * (1.2 + 0.33 * j)
            dd = j * 0.278
            pts = [
                (xx, -2.1 - dd * 0.36, 26.2 - j * 0.22),
                (xx + ss * 0.24, -2.55 - dd * 0.23, 24.8 - j * 0.3),
                (xx + ss * 0.13, -2.99 - dd * 0.29, 22.9 - j * 0.42),
                (xx + ss * 0.43, -3.06 - dd * 0.23, 21.8 - j * 0.55),
            ]
            p.tube(pts, [0.032, 0.075, 0.053, 0.014], B if j % 3 else R, 7)
            p.tube(
                [
                    (ss * (5.8 + j * 0.16), -2.48, 13.7 - j * 0.35),
                    (ss * (5.86 + j * 0.19), -3.25, 10.2 - j * 0.29),
                    (ss * (5.5 + j * 0.19), -3.94, 7.6 - j * 0.24),
                    (ss * (5.18 + j * 0.19), -3.88, 3.3 - j * 0.31),
                ],
                [0.15, 0.19, 0.11, 0.025],
                R,
                7,
            )
    for r, thick, mat in [(7.8, 0.45, S), (8.43, 0.18, B), (8.91, 0.49, S)]:
        ring_halo(p, 0, 2.08, 30.05, r, thick, mat)
    for i in range(45):
        a = tau * i / 45
        rr = 9.0 + 1.05 * (i % 3 == 0) + 0.4 * sin(i * 2)
        axis = Vector((cos(a), 0, sin(a)))
        c = Vector((0, 2.1, 30.05))
        p.tube([c + axis * 8.35, c + axis * 8.91, c + axis * rr], [0.28, 0.24, 0.055], B if i % 3 else S, 7)
    return p


def votary(tall=False, chief=False):
    p = Pedras()
    mat = "ferro" if chief else S
    drape(
        p,
        [
            (0.03, 0.58, 0.55, 0, 0.13),
            (0.11, 0.6, 0.54, 0, 0.12),
            (0.27, 0.44, 0.46, 0, 0.13),
            (0.48, 0.42, 0.46, 0, 0.05),
            (0.64, 0.5, 0.38, 0, -0.02),
            (0.79, 0.36, 0.25, 0, 0.01),
            (1.02, 0.36, 0.25, 0, 0.025),
            (1.2, 0.46, 0.26, 0, 0.015),
            (1.3, 0.32, 0.19, 0, -0.01),
            (1.4, 0.16, 0.14, 0, -0.06),
        ],
        mat,
        8,
        13,
    )
    drape(
        p,
        [
            (1.22, 0.27, 0.18, 0, -0.09),
            (1.36, 0.24, 0.22, 0, -0.14),
            (1.48, 0.21, 0.22, 0, -0.17),
            (1.64, 0.17, 0.16, 0, -0.1),
            (1.73, 0.09, 0.10, 0, -0.01),
            (1.79, 0.02, 0.03, 0, 0.06),
        ],
        mat,
        2,
        8,
    )
    for side in (-1, 1):
        p.tube(
            [
                (side * 0.34, -0.04, 1.22),
                (side * 0.46, -0.21, 0.99),
                (side * 0.39, -0.42, 0.93),
                (side * 0.15, -0.46, 1.14),
            ],
            [0.14, 0.122, 0.108, 0.07],
            mat,
            11,
            True,
        )
        p.blob((side * 0.117, -0.46, 1.18), (0.073, 0.065, 0.095), B if chief else mat, 5, 10, 6, 0.10)
        p.blob((side * 0.31, -0.28, 0.49), (0.20, 0.29, 0.19), mat, 16, 10, 7, 0.1)
    if chief or tall:
        for i in range(7):
            a = pi * i / 6
            p.tube(
                [
                    (0.18 * cos(a), -0.1 + 0.15 * sin(a), 1.59),
                    (0.21 * cos(a), -0.08 + 0.18 * sin(a), 1.73),
                    (0.29 * cos(a), -0.04 + 0.21 * sin(a), 1.86 + 0.13 * sin(a)),
                ],
                [0.05, 0.035, 0.005],
                B,
                5,
            )
        for j in range(3):
            p.blob(
                (-0.4, -0.02, 1.24 + j * 0.026),
                (0.23 - j * 0.024, 0.28 - j * 0.02, 0.115),
                B,
                12 + j,
                12,
                7,
                0.09,
            )
    if chief:
        p.tube(
            [
                (0.32, -0.54, 0),
                (0.32, -0.54, 0.12),
                (0.32, -0.54, 1.0),
                (0.32, -0.54, 1.13),
                (0.32, -0.54, 1.4),
            ],
            [0.012, 0.073, 0.092, 0.036, 0.028],
            B,
            4,
        )
        p.tube(
            [(0.12, -0.54, 1.105), (0.32, -0.54, 1.15), (0.52, -0.54, 1.105)],
            [0.012, 0.04, 0.012],
            B,
            6,
        )
    return p


def construtor():
    p = Pedras()
    drape(
        p,
        [
            (0.03, 0.42, 0.29, 0, 0),
            (0.21, 0.39, 0.24, 0, 0),
            (0.49, 0.32, 0.23, 0, 0),
            (0.83, 0.37, 0.25, 0, 0),
            (1.08, 0.47, 0.27, 0, 0),
            (1.19, 0.30, 0.20, 0, 0),
            (1.26, 0.17, 0.16, 0, 0),
        ],
        S,
        5,
        11,
    )
    drape(
        p,
        [
            (1.19, 0.17, 0.16, 0, 0),
            (1.34, 0.16, 0.184, 0, -0.037),
            (1.49, 0.15, 0.15, 0, -0.012),
            (1.59, 0.09, 0.10, 0, 0),
            (1.62, 0.03, 0.04, 0, 0.03),
        ],
        S,
        2,
        9,
    )
    p.tube(
        [(-0.38, 0, 1.09), (-0.48, -0.21, 0.8), (-0.37, -0.39, 0.89), (-0.28, -0.42, 1.07)],
        [0.13, 0.106, 0.084, 0.057],
        S,
        12,
        True,
    )
    hand(p, (-0.27, -0.42, 1.09), -1, 0.073, B)
    ring_halo(p, -0.25, -0.45, 1.05, 0.061, 0.012, B, 22)
    p.tube([(-0.25, -0.45, 1), (-0.25, -0.45, 0.49)], 0.008, B, 5)
    p.tube([(-0.25, -0.45, 0.29), (-0.25, -0.45, 0.43), (-0.25, -0.45, 0.49)], [0.005, 0.077, 0.018], B, 6)
    p.blob((0.37, 0, 1.0), (0.21, 0.20, 0.18), R, 47, 10, 6, 0.5)
    return p


def brazier():
    p = Pedras()
    p.lathe(
        0,
        0,
        [
            (0, 0.56),
            (0.12, 0.59),
            (0.16, 0.52),
            (0.24, 0.53),
            (0.32, 0.38),
            (0.7, 0.22),
            (0.81, 0.3),
            (0.87, 0.36),
            (0.99, 0.52),
            (1.19, 0.75),
            (1.27, 0.83),
            (1.33, 0.8),
            (1.35, 0.70),
        ],
        B,
        20,
        10,
        0.046,
    )
    for i in range(8):
        a = tau * i / 8
        c, s = cos(a), sin(a)
        p.tube(
            [
                (c * 0.19, s * 0.19, 0.51),
                (c * 0.43, s * 0.43, 0.81),
                (c * 0.66, s * 0.66, 0.93),
                (c * 0.8, s * 0.8, 1.29),
                (c * 0.77, s * 0.77, 1.53),
            ],
            [0.085, 0.095, 0.058, 0.057, 0.011],
            B,
            7,
        )
    return p


def misc(k):
    p = Pedras()
    if k == "portal":
        for s in (-1, 1):
            for j in range(3):
                x = s * (2.36 + j * 0.37)
                p.lathe(
                    x,
                    0,
                    [
                        (-0.04, 0.54),
                        (0.41, 0.56),
                        (0.62, 0.42),
                        (0.74, 0.35),
                        (3.05, 0.3),
                        (3.2, 0.42),
                        (3.45, 0.49),
                    ],
                    S,
                    12,
                    6,
                    0.07,
                )
                p.tube(arch((x, 0, 3.25), (-x, 0, 3.25), 1.79 + j * 0.32, 22), 0.29, S, 9)
    elif k in ("incensario", "urnas"):
        for j in range(1 if k == "incensario" else 3):
            x, y, r = [(0, 0, 1), (0.47, 0.33, 0.7), (-0.38, 0.15, 0.54)][j]
            p.lathe(
                x,
                y,
                [
                    (z * r, rr * r)
                    for z, rr in [
                        (0, 0.24),
                        (0.07, 0.28),
                        (0.18, 0.19),
                        (0.28, 0.27),
                        (0.45, 0.39),
                        (0.68, 0.37),
                        (0.82, 0.24),
                        (0.87, 0.19),
                        (0.94, 0.23),
                        (0.98, 0.24),
                    ]
                ],
                B if k == "incensario" else S,
                16,
                8,
                0.06,
            )
        if k == "incensario":
            for j in range(3):
                a = tau * j / 3
                p.tube(
                    [
                        (0.33 * cos(a), 0.33 * sin(a), 0.58),
                        (0.09 * cos(a), 0.09 * sin(a), 1.9),
                        (0, 0, 2.45),
                    ],
                    0.018,
                    B,
                    6,
                )
    elif k == "estandarte":
        p.tube([(0, 0, 0), (0, 0, 4.9)], 0.047, B)
        p.tube([(-0.82, 0, 4.54), (0.82, 0, 4.54)], 0.051, B)
        rows = []
        for j in range(15):
            q = j / 14
            rows.append(
                [
                    (
                        -0.68 + 1.36 * i / 20,
                        0.085 * sin(i * 0.82 + q * 3) + 0.19 * q,
                        4.5 - q * (2.45 + 0.58 * sin(pi * i / 20) + (0.35 if i in (3, 4, 13) else 0.0)),
                    )
                    for i in range(21)
                ]
            )
        p.grid(rows, "pano", True)
    elif k == "capitel":
        p.lathe(0, 0, [(0, 2.74), (0.46, 3.08), (0.87, 3.41), (1.43, 3.55)], S, 20, 10, 0.13)
    elif k == "altar":
        p.box(0, 0, 0, 3.5, 1.8, 0.22, S)
        p.box(0, 0, 0.22, 2.8, 1.33, 1.15, S)
        p.box(0, 0, 1.37, 3.46, 1.67, 0.25, S)
    elif k == "relevo":
        p.box(0, 0, 0, 1.9, 0.28, 3.2, S)
        ring_halo(p, 0, -0.19, 2.1, 0.66, 0.072, B, 28)
        p.tube([(-0.52, -0.17, 0.35), (0, -0.26, 1.46), (0.52, -0.17, 0.35)], 0.09, S)
    elif k == "velas":
        for j in range(12):
            x, y = rng.uniform(-0.34, 0.34), rng.uniform(-0.34, 0.34)
            h = rng.uniform(0.11, 0.48)
            r = rng.uniform(0.028, 0.057)
            p.lathe(x, y, [(0, r * 1.2), (0.02, r), (h, r * 0.93)], "cera", 8)
            p.blob((x, y, h + 0.026), (0.018, 0.018, 0.053), "chama", 6, 6, 4)
    elif k == "estalagmites":
        for j in range(10):
            x, y = rng.uniform(-2.2, 2.2), rng.uniform(-1.8, 1.8)
            r = rng.uniform(0.23, 0.83)
            h = rng.uniform(1.2, 5.4)
            p.tube(
                [(x, y, 0), (x, y, 0.45), (x + 0.22, y, h * 0.71), (x + 0.28, y - 0.1, h)],
                [r * 1.43, r, r * 0.34, 0.02],
                R,
                8,
            )
    else:
        for j in range(15):
            x, y = rng.uniform(-1.2, 1.2), rng.uniform(-0.83, 0.83)
            r = rng.uniform(0.12, 0.47)
            p.blob(
                (x, y, r * 0.54),
                (r * 1.2, r, r * 0.82),
                R if k == "escombro" else S,
                rng.random() * 50,
                9,
                5,
                0.24,
            )
    return p


def fire_mesh():
    p = Pedras()
    p.box(0, 0, -0.08, 1.24, 1.24, 1.27, "volume", 0.004)
    return p


def embers():
    p = Pedras()
    for j in range(23):
        a = rng.random() * tau
        r = 0.64 * math.sqrt(rng.random())
        x = r * cos(a)
        y = r * sin(a)
        p.blob(
            (x, y, -0.015),
            (rng.uniform(0.055, 0.128), rng.uniform(0.05, 0.107), rng.uniform(0.04, 0.092)),
            "carvao" if j % 4 else "brasa",
            j + 61,
            8,
            5,
            0.21,
        )
    for j in range(15):
        x, y, z = rng.uniform(-0.36, 0.36), rng.uniform(-0.36, 0.36), rng.uniform(0.53, 1.97)
        p.blob((x + 0.2 * z * z, y, z), (0.008, 0.009, rng.uniform(0.014, 0.032)), "chama", 2, 5, 3, 0.06)
    return p


def human():
    p = Pedras()
    p.blob((0, 0, 1.62), (0.116, 0.12, 0.156), "ferro", 1, 12, 8, 0.06)
    drape(
        p,
        [
            (0.64, 0.27, 0.18, 0, 0.10),
            (0.91, 0.23, 0.17, 0, 0.07),
            (1.25, 0.197, 0.138, 0, 0),
            (1.42, 0.255, 0.145, 0, 0),
            (1.49, 0.13, 0.10, 0, 0),
        ],
        "pano",
        4,
        9,
    )
    for s in (-1, 1):
        p.tube(
            [(s * 0.116, 0, 1), (s * 0.13, -0.055, 0.51), (s * 0.156, 0.01, 0.1)],
            [0.115, 0.087, 0.06],
            "ferro",
            9,
        )
        p.blob((s * 0.155, -0.068, 0.085), (0.077, 0.14, 0.082), "ferro", 2, 9, 6, 0.08)
        p.tube(
            [(s * 0.212, 0, 1.4), (s * 0.27, -0.01, 1.11), (s * 0.291, -0.065, 0.93)],
            [0.091, 0.073, 0.052],
            "ferro",
            9,
        )
    p.tube([(0.29, -0.08, 0.96), (0.36, -0.15, 0.76), (0.64, -0.31, 0.18)], [0.036, 0.055, 0.008], B, 4)
    return p


def gd(pos):
    return [round(float(v), 5) for v in (pos[0], pos[2], -pos[1])]


def build(m, cols, out):
    makers = {
        "idolo": idol,
        "adorador_a": votary,
        "adorador_b": lambda: votary(True),
        "estatua_construtor": construtor,
        "braseiro": brazier,
    }
    for k in [
        "portal",
        "altar",
        "incensario",
        "urnas",
        "estandarte",
        "capitel",
        "relevo",
        "escombro",
        "velas",
        "estalagmites",
        "ossario",
    ]:
        makers[k] = lambda k=k: misc(k)
    prototypes = {k: f().mesh("Estudo_" + k, m) for k, f in makers.items()}
    from mathutils import Matrix

    heights = {
        "idolo": 42.0,
        "portal": 10.0,
        "adorador_a": 2.4,
        "adorador_b": 2.4,
        "estatua_construtor": 1.6,
        "braseiro": 2.2,
        "altar": 1.35,
        "incensario": 1.2,
        "urnas": 1.0,
        "estandarte": 5.0,
        "capitel": 3.0,
        "relevo": 6.0,
        "escombro": 1.5,
        "velas": 0.6,
        "estalagmites": 4.0,
        "ossario": 1.5,
    }
    for k, mesh in prototypes.items():
        zs = [v.co.z for v in mesh.vertices]
        lo, hi = min(zs), max(zs)
        mesh.transform(Matrix.Scale(heights[k] / (hi - lo), 4) @ Matrix.Translation((0, 0, -lo)))
        widths = {"capitel": 6.0, "relevo": 4.0, "altar": 3.0, "escombro": 3.0}
        if k in widths:
            xs = [v.co.x for v in mesh.vertices]
            xy = widths[k] / (max(xs) - min(xs))
            mesh.transform(Matrix.Diagonal((xy, xy, 1.0, 1.0)))
    counts = Counter()
    pieces = []
    fires = []
    flame = fire_mesh().mesh("Fogo_de_estudo", m)
    coals = embers().mesh("Brasas_de_estudo", m)

    from pathlib import Path

    margem = json.loads(Path(__file__).with_name("encaixes-margens.json").read_text())

    def mark(k, loc, yaw=0, sz=1, apoio=None):
        presentation = sz
        if k == "braseiro":
            sz = round(sz * 0.68, 5)
        counts[k] += 1
        label = "PECA_%s_%02d" % (k, counts[k])
        if label in margem:
            (gx, gy, gz), yaw, sz = margem[label]
            loc = (gx, -gz, gy)
        o = object_in(label, None, cols["encaixes"])
        o.empty_display_type = "ARROWS"
        o.empty_display_size = 0.46
        o.location = loc
        o.rotation_euler.z = yaw
        o.scale = (sz,) * 3
        inst("Estudo_" + label[5:], prototypes[k], cols["prev"], loc, yaw, (sz,) * 3)
        pieces.append(
            dict(nome=k, asset=k, encaixe=label, position=gd(loc), yaw=round(yaw, 6), scale=[sz] * 3)
        )
        if apoio:
            # Lido e removido por pecas.support_shell; não chega ao marcadores.json.
            pieces[-1]["_apoio"] = apoio
        if k == "braseiro":
            x, y, z = loc
            pos = (x, y, z + 2.12 * sz)
            inst("Chama_" + label[5:], flame, cols["prev"], pos, yaw, (presentation,) * 3)
            inst("Brasas_" + label[5:], coals, cols["prev"], pos, yaw, (presentation,) * 3)
            fires.append(
                dict(
                    nome=label,
                    position=gd(pos),
                    radius=round(8 * presentation, 2),
                    intensity=round(5.2 * presentation, 2),
                    small=presentation < 0.7,
                )
            )

    mark("idolo", (0, 52.4, 2.24))
    mark("portal", (0, -93.65, 0))
    import estacoes

    for s in (-1, 1):
        for x, y, yaw, size in estacoes.BRASEIROS:
            if x * s > 0:
                mark("braseiro", (x, y, 0.024), yaw, size)
        for j, (x, y, kind, yaw, size, lift) in enumerate(estacoes.TRIBUNAS[s]):
            p = Pedras()
            p.lathe(
                0,
                0,
                [
                    (-1.62, 1.48),
                    (-0.33, 1.51),
                    (-0.22, 1.45),
                    (-0.15, 1.47),
                    (0.01, 1.39),
                    (0.15, 1.24),
                    (0.36, 1.16),
                    (0.49, 1.27),
                    (0.61, 1.24),
                ],
                S,
                60,
                6,
                0.024,
                smooth=True,
            )
            inst(
                "Tribuna_de_oferendas_%d_%d" % (s, j),
                p.mesh("Tribuna_%d_%d" % (s, j), m),
                cols["piso"],
                (x, y, lift),
            )
            mark(kind, (x, y, 0.61 + lift), yaw, size)
        for x, y, z, yaw, size, apoio in estacoes.VELAS:
            if x * s > 0:
                mark("velas", (x, y, z), yaw, size, apoio)
        for x, y, z, yaw, size, apoio in estacoes.URNAS:
            if x * s > 0:
                mark("urnas", (x, y, z), yaw, size, apoio)
        for x, y, yaw, size in estacoes.ESTANDARTES:
            if x * s > 0:
                mark("estandarte", (x, y, 0.07), yaw, size)
        for i, y in enumerate(PYS):
            x = s * pier_x(y)
            mark("capitel", (x, y, 39.95), i * 0.31, 0.98)
            mark("relevo", (x - s * 2.5, y, 5.35), -s * pi * 0.5, 1.12)
            if i in (0, 2, 4, 6):
                # Bronze suspensions converge on a ring at the shaft. The hanging piece is pivoted at its foot.
                loc = (x - s * 3.9, y - 1.45, 7.1 + i * 0.35)
                mark("incensario", loc, i * 0.24, 1.55)
            mark(
                "estalagmites",
                (s * rng.uniform(27, 31), y - 5.8, -1.08),
                rng.random() * tau,
                rng.uniform(0.72, 1.55),
            )
            mark(
                "escombro",
                (s * rng.uniform(26, 28.7), y + 3.7, -0.98),
                rng.random() * tau,
                rng.uniform(1.2, 2.8),
            )
            if i % 2 == 0:
                mark("ossario", (s * 31.3, y - 0.9, -0.94), s * pi * 0.5, 1.2)
        for j, ang in enumerate([0.43, 1.02, 1.68, 2.29, 2.85]):
            x = s * 21.3 * sin(ang)
            y = -21.3 * cos(ang)
            mark("braseiro", (x, y, 0.025), s * ang, 1.27)
            if j % 2:
                mark("velas", (x + s * 0.91, y + 0.27, 0.02), ang, 1.5)
        for yy in [-121.7, -106.4]:
            i = int((yy + 135) / 0.53)
            mark("braseiro", (s * 1.72, yy, (77 - i) * 0.172), 0, 0.46)
        mark("altar", (s * 5.0, 45.3, 2.25), 0.21 * s)
    chief = votary(chief=True).mesh("Estudo_do_guardiao_ajoelhado", m)
    inst("Escala_guardiao_ajoelhado", chief, cols["prev"], (0.4, 7.7, 0.025), -1.73, (4.9, 4.9, 4.9))
    ref = human().mesh("Escala_humana_180cm", m)
    inst("Escala_1m80", ref, cols["prev"], (-0.92, -86.4, 0.01), pi, (1, 1, 1.012))
    poses = [
        ("01-soleira", (0.96, -92.45, 1.93), (-0.8, -13.5, 17.6), 61, (-0.92, -86.4, 0.015)),
        ("02-processao", (1.36, -56.2, 2.18), (-0.45, 39.8, 15.8), 51, (-1.1, -50.2, 0.015)),
        ("03-adoradores", (2.26, -72.95, 1.49), (8.7, -66.3, 4.0), 60, (3.15, -67, 0.015)),
        ("04-arena", (-4.45, -23.8, 2.5), (1.0, 27, 13.65), 50, (-2.6, -17.8, 0.015)),
        ("05-abobada", (4.4, 2, 1.9), (-4, 16, 55), 76, (4.2, 8, 0.015)),
        ("06-espelho", (-9.35, -66.2, -0.41), (-0.2, 22.3, 11.0), 60, (-2.8, -56, 0.015)),
    ]
    cameras = [
        dict(
            nome=n,
            position=gd(pos),
            target=gd(target),
            fov=fov,
            hero=gd(hero),
            hero_anim="idle",
            boss_anim="kneel_idle",
            boss=gd((0.4, 7.7, 0.025)),
            boss_yaw=-1.73,
        )
        for n, pos, target, fov, hero in poses
    ]
    cold = [
        ((-9, -74, 56), (4, -63, 0), "#b3c5dd", 85, 29, 2.85),
        ((13, -36, 55), (-5, -24, 1), "#a9bfd2", 82, 23, 3.0),
        ((-12, 15, 55), (8, -3, 1), "#bacddd", 82, 28, 3.4),
        ((12, 35, 48), (0, 51, 23), "#c7beb5", 70, 32, 4.0),
    ]
    lights = [
        dict(position=gd(pos), target=gd(t), color=color, range=r, angle=ang, energy=e, shadow=False)
        for pos, t, color, r, ang, e in cold
    ]
    boss = dict(position=gd((0.4, 7.7, 0.025)), yaw=-1.73, direcao=gd((sin(-1.73), -cos(-1.73), 0)))
    spawn = gd((0, -125, (77 - int(10 / 0.53)) * 0.172 + 0.12))
    threshold = gd((0, -22.65, 0.025))
    data = dict(
        sistema="Godot · metros · +Y para cima · yaw em radianos; FOV vertical em graus",
        spawn=spawn,
        soleira_arena=threshold,
        soleira=threshold,
        centro_arena=[0, 0, 0],
        chefe_inicio=boss,
        pose_inicial_chefe=boss,
        fogos=fires,
        luzes=lights,
        pecas=pieces,
        props=pieces,
        poses_critico=cameras,
        percurso_60s=[
            dict(t_s=t, position=gd((x, y, z)))
            for t, x, y, z in [
                (0, 0, -125, spawn[1]),
                (6, 0, -109, 5.1),
                (12, 0.3, -93.5, 0.05),
                (20, -0.6, -74, 0.04),
                (29, 0.8, -53, 0.04),
                (39, -0.3, -32, 0.04),
                (44, 0, -22, 0.03),
                (51, 1, -11, 0.03),
                (60, 0, 0, 0.03),
            ]
        ],
    )
    if out:
        temp = out.with_suffix(".json.tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        temp.replace(out)
    return data
