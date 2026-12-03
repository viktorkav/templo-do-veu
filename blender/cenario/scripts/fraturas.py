"""Leitos fraturados, blocos de queda e borda de tálus. Coordenadas em metros."""

from pedraria import *
import random

R, S, W = "rocha", "pedra_talhada", "pedra_molhada"


def rock(p, x, y, z, w, d, h, rand, mat=R, strike=0):
    """Prisma quebrado: sola horizontal, clivagem oblíqua e faceta nova no topo."""
    n = rand.choice((5, 6, 7, 8))
    phase = rand.random() * tau
    ang = [phase + tau * (i + rand.uniform(-0.18, 0.18)) / n for i in range(n)]
    outline = [(cos(a) * rand.uniform(0.78, 1), sin(a) * rand.uniform(0.8, 1)) for a in ang]
    ca, sa = cos(strike), sin(strike)

    def pt(u, v, zz):
        return (x + u * w * ca - v * d * sa, y + u * w * sa + v * d * ca, z + zz * h)

    slope = rand.uniform(-0.22, 0.22)
    rings = []
    for layer in range(4):
        row = []
        for u, v in outline:
            if layer == 0:
                t, dx, dy, zz = 0.78, 0, 0, 0
            if layer == 1:
                t, dx, dy, zz = 1, 0, 0, 0.13 + rand.uniform(-0.07, 0.07)
            if layer == 2:
                t, dx, dy, zz = 0.96, 0.09, 0.02, 0.65 + slope * u + 0.15 * v + rand.uniform(-0.08, 0.08)
            if layer == 3:
                t, dx, dy, zz = rand.uniform(0.64, 0.76), 0.16, -0.04, 0.90 + slope * u + 0.13 * v
            row.append(pt(u * t + dx, v * t + dy, zz))
        rings.append(row + [row[0]])
    p.grid(rings, mat)
    center = pt(0.16, -0.04, 0.9)
    for j in range(n):
        p.face([center, rings[-1][j], rings[-1][j + 1]], mat)
    return max(q[2] for q in rings[-1])


def bedx(side, y, z):
    # Two long sets of bedding planes meet at an oblique shear.
    return 38.4 + 1.6 * sin(y * 0.071 + side) + 1.2 * sin(z * 0.094 + y * 0.073) + 0.085 * z


def bedz(y, k):
    return -3 + 2.68 * k + 0.105 * y + 1.43 * sin(y * 0.071) + 0.33 * sin(k * 0.77 + y * 0.11)


def cliffs(m, cols):
    for side in (-1, 1):
        for cell in range(8):
            p = Pedras()
            rand = random.Random(10100 + cell + side * 100)
            y0 = -105 + cell * 21.5
            # A continuous plane behind the scarps closes the cavern at every joint.
            rows = [[(side * (bedx(side, y, z) + 2.7), y, z) for y in (y0, y0 + 21.5)] for z in (-8, 82)]
            p.grid(rows, R, reverse=side == 1)
            for k in range(-4, 33):
                cut = [y0]
                while cut[-1] < y0 + 21.5 - 0.01:
                    cut.append(min(y0 + 21.5, cut[-1] + rand.uniform(3.1, 11.8)))
                for a, b in zip(cut, cut[1:]):
                    if b - a < 0.24:
                        continue
                    protrude = rand.uniform(0.5, 2.8)
                    drift = rand.uniform(-1.15, 1.15)
                    sections = []
                    for lev, inset in [(0, 1.4), (0.15, 0.15), (0.80, 0), (1, 0.61), (1.06, 2.2)]:
                        row = []
                        for j, t in enumerate((0, 0.16, 0.72, 1)):
                            y = a + (b - a) * t + drift * (lev - 0.2)
                            z = blend(bedz(y, k), bedz(y, k + 1), lev) + 0.12 * sin(y * 2 + k)
                            turn = (abs(t - 0.53) * 1.7) ** 2
                            x = bedx(side, y, z) - protrude + inset + 0.77 * turn + 0.19 * sin(y * 0.84 + k)
                            row.append((side * x, y, z))
                        sections.append(row)
                    p.grid(sections, R, reverse=side == 1)
                    for j in (0, -1):
                        rim = [row[j] for row in sections]
                        p.grid(
                            [rim, [(side * (bedx(side, y, z) + 2.8), y, z) for x, y, z in rim]],
                            R,
                            reverse=(j == 0) == (side < 0),
                        )
            # Buttresses are fragments of the same strata, interlocking with the shell.
            for i in range(9):
                y = y0 + rand.uniform(0, 21.5)
                x = side * rand.uniform(33, 38)
                base = -1.58
                for h in range(rand.randint(2, 6)):
                    width = rand.uniform(2.8, 4.9) * (1 - 0.06 * h)
                    top = rock(
                        p,
                        x + side * h * 0.41,
                        y + 0.12 * h,
                        base,
                        width,
                        rand.uniform(2.4, 5.5),
                        rand.uniform(1.5, 3.8),
                        rand,
                        W if h == 0 else R,
                        0.21 * side,
                    )
                    base = top - 0.75
            for j in range(85):
                y = y0 + rand.random() * 21.5
                x = side * rand.uniform(27.4, 36.6)
                w = 0.11 + rand.random() ** 2 * 2.8
                base = -1.60
                rock(
                    p,
                    x,
                    y,
                    base,
                    w,
                    w * rand.uniform(0.55, 1.2),
                    w * rand.uniform(0.5, 1.1),
                    rand,
                    W if w < 1.6 else R,
                    rand.random() * pi,
                )
            # The basal end is inserted into a ledge; each tooth grows sideways out of rock.
            for j in range(9):
                y = y0 + rand.random() * 21.5
                z = rand.uniform(42, 62)
                x = bedx(side, y, z)
                l = rand.uniform(2, 9)
                r = rand.uniform(0.44, 1.4)
                path = [
                    (side * (x - 3.5), y + 0.65, z - l),
                    (side * (x - 3.0), y + 0.32, z - l * 0.36),
                    (side * (x - 1.55), y, z),
                    (side * (x + 1.2), y - 0.42, z + 1.25),
                ]
                p.tube(path, [0.035, 0.32 * r, 1.3 * r, 1.48 * r], R, rand.choice((5, 6, 7)))
            mesh = p.mesh(f"Leitos_{side}_{cell}", m)
            inst(f"Estrato_{side}_{cell:02}", mesh, cols["casca"])


def blend(a, b, t):
    return a + (b - a) * t


def apse(m, cols):
    p = Pedras()
    rand = random.Random(268)
    # Build stepped buttresses into the rear cliff, enclosing the idol's throne on three sides.
    for side in (-1, 1):
        for j in range(5):
            x = side * (13.2 + j * 5.3)
            y = 58.8 + 0.6 * j
            z = -1.4
            for k in range(7 + j % 3):
                w = max(1.5, 4.8 - k * 0.26)
                top = rock(
                    p,
                    x + side * k * 0.36,
                    y + k * 0.34,
                    z,
                    w,
                    w * 1.13,
                    rand.uniform(2.5, 5.4),
                    rand,
                    R,
                    0.2 * side,
                )
                z = top - 0.9
    inst("Encaixe_talhado_do_trono", p.mesh("Falha_da_abside", m), cols["altar"])
