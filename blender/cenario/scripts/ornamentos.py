"""Cantaria da ordem inferior, incrustações de calendário e concreções minerais."""

from pedraria import *

S = "pedra_talhada"
B = "bronze"
F = "piso_arena"
R = "rocha"


def arcpath(cx, cy, z, rad, a, b, n):
    return [
        (cx + rad * cos(a + (b - a) * i / n), cy + rad * sin(a + (b - a) * i / n), z)
        for i in range(n + 1)
    ]


def pier(p):
    # Double string of pointed niches with incised inner frames and projecting keystones.
    for k in range(16):
        a = tau * (k + 0.5) / 16
        rad = Vector((cos(a), sin(a), 0))
        tan = Vector((-sin(a), cos(a), 0))

        def on(u, z, r):
            return xyz(rad * r + tan * u + Vector((0, 0, z)))

        for sign in (-1, 1):
            p.tube(
                [
                    on(sign * 0.53, 1.37, 2.86),
                    on(sign * 0.51, 1.72, 2.86),
                    on(sign * 0.38, 1.93, 2.86),
                    on(0, 2.16, 2.81),
                ],
                [0.065, 0.056, 0.056, 0.068],
                S,
                7,
            )
        for q in (-1, 0, 1):
            path = [
                on(q * 0.145 - 0.06, 1.51 + abs(q) * 0.04, 2.86),
                on(q * 0.145 + 0.05, 1.66, 2.88),
                on(q * 0.145 - 0.01, 1.84 - abs(q) * 0.05, 2.86),
            ]
            p.tube(path, 0.022, B, 5)
        for z, r in ((2.47, 2.97), (20.69, 2.38), (41.61, 2.95)):
            p.blob(on(0, z, r), (0.062, 0.062, 0.066), B, 21 + k, 7, 4, 0.07)
    for j in range(10):
        a = tau * j / 10
        c, s = cos(a), sin(a)
        # Carved drop and radiating leaves below each capital.
        for k in (-1, 1):
            path = []
            for i in range(11):
                f = i / 10
                t = a + k * (0.02 + 0.18 * sin(pi * 0.7 * f))
                r = 2.44 + 0.89 * f
                path.append((cos(t) * r, sin(t) * r, 38.6 + 4.25 * f))
            p.tube(path, [0.06 + 0.21 * sin(pi * (i + 0.5) / 11) for i in range(11)], S, 7)


def retable(p):
    def ring(r, rad, mat, cy=59.15):
        path = [(r * cos(tau * i / 112), cy, 30.7 + r * sin(tau * i / 112)) for i in range(113)]
        p.tube(path, rad, mat, 10, True)

    ring(13.1, 0.47, S)
    ring(12.72, 0.13, B)
    ring(14.5, 0.36, S)
    ring(14.08, 0.12, B)
    ring(10.95, 0.17, B)
    for j in range(72):
        a = tau * j / 72
        c, s = cos(a), sin(a)
        rad = Vector((c, 0, s))
        t = Vector((-s, 0, c))
        o = Vector((0, 58.81, 30.7))
        p.tube(
            [o + rad * 13.08, o + rad * 13.82 + t * 0.18, o + rad * 14.24], [0.12, 0.095, 0.046], B, 6
        )
        if j % 3 == 0:
            p.tube(
                [o + rad * 11.01, o + rad * 12.08 - t * 0.31, o + rad * 12.7], [0.09, 0.13, 0.08], B, 7
            )
        if j % 6 == 0:
            p.blob(o + rad * 14.49, (0.36, 0.34, 0.36), B, 129 + j, 10, 6, 0.10)
    # Housed tablets within the high screen.
    for s in (-1, 1):
        for j in range(4):
            x = s * (8.6 + 2.1 * j)
            y = 58.8 - j * 0.93
            p.tube(
                [(x, y, 3), (x + s * 0.14, y, 12.5), (x + s * 0.51, y, 16.1), (x + s * 0.89, y, 17.3)],
                [0.29, 0.22, 0.16, 0.06],
                B,
                7,
            )


def paving(p):
    # Interrupted brass gnomons. The middle of each flagstone stays free of relief.
    for j in range(6):
        y = -3.55 + j * 1.42
        for s in (-1, 1):
            x = s * 3.62
            p.tube([(x, y - 0.24, 0.018), (x - s * 0.13, y, 0.019), (x, y + 0.24, 0.019)], 0.017, B, 5)
    for y in (-2.03, 2.37):
        for i in range(4):
            a = i * pi / 2 + 0.07
            b = (i + 1) * pi / 2 - 0.07
            p.tube(arcpath(0, y, 0.017, 0.25, a, b, 8), 0.014, B, 5)


def mantle(p, side, y0, wallx):
    # Broken brows of sedimentary rock follow the bedding, each with a chipped lip.
    for j in range(8):
        y = y0 + 1.2 + ((j * 3.77) % 18)
        z = 5.5 + ((13.38 * j + 2.7 * y0) % 41)
        ln = 3.4 + ((j * 1.19 + y0 * 1.1) % 5.3)
        amp = 0.6 + ((j * 0.39) % 1.1)
        rows = []
        for dep, dz in (
            (-0.45, 0.46),
            (0.15, 0.12),
            (amp, -0.23),
            (amp + 0.35, -0.71),
            (0.32, -1.20),
            (-0.55, -1.38),
        ):
            rr = []
            for k in range(18):
                f = k / 17
                yy = y + (f - 0.5) * ln
                zz = z + (f - 0.5) * ln * 0.16 + 0.18 * sin(f * 8 + j) + dz * sin(pi * f) ** 0.65
                xx = wallx(side, yy, zz) - side * (
                    max(0.04, sin(pi * f)) ** 0.65 * (dep + 0.21 * n3(yy * 0.8, zz * 0.7, 9))
                )
                rr.append((xx, yy, zz))
            rows.append(rr)
        p.grid(rows, R, True, reverse=side < 0)
