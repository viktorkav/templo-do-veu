"""Cantaria por aduelas, cursos, molduras e baixos-relevos. Cada junta é um vão geométrico."""

from pedraria import *
from fraturas import rock, blend
import random

S, F, R, B, W = "pedra_talhada", "piso_arena", "rocha", "bronze", "pedra_molhada"


def polar(r, a, z):
    return (r * cos(a), r * sin(a), z)


def voussoir(p, profile, a, b, mat, rnd, n=5, damage=0.035):
    # Faces curvas contínuas dentro da aduela, cortes planos nas duas juntas.
    wob = rnd.uniform(-damage, damage)
    ts = [a + (b - a) * i / n for i in range(n + 1)]
    rows = []
    for i, (z, r) in enumerate(profile):
        row = []
        for j, t in enumerate(ts):
            corner = j == 0 and i == len(profile) - 1
            row.append(
                polar(
                    r - (damage * 0.65 if corner else 0),
                    t,
                    z + wob * (j / n - 0.5) - (damage if corner else 0),
                )
            )
        rows.append(row)
    for ra, rb in zip(rows, rows[1:]):
        p.grid([ra, rb], mat, True)
    inner = min(r for z, r in profile) - 0.17
    for end in (0, -1):
        edge = [row[end] for row in rows]
        inside = [polar(inner, ts[end], pt[2]) for pt in edge]
        p.grid([edge, inside], mat, reverse=end == 0)
    # The upper bedding of high courses is inside the next course.
    for i in (0,) if profile[0][0] > 3.5 else (0, -1):
        old = rows[i]
        q = [polar(inner, t, pt[2]) for t, pt in zip(ts, old)]
        p.grid([old, q], mat, reverse=i == 0)


def ring(p, profile, count, offset, mat, rnd, n=4, damage=0.025):
    for k in range(count):
        a = tau * (k + offset) / count
        gap = 0.012 / profile[0][1]
        voussoir(p, profile, a + gap, a + tau / count - gap, mat, rnd, n, damage)


def section(p, path, width, height, mat=S, shape=None):
    # Moulded soffit cut perpendicular to the arch tangent: web, quirk, rolls and keel.
    shape = shape or [
        (-0.88, 0.62),
        (0.88, 0.62),
        (0.88, 0.20),
        (0.72, 0.16),
        (0.75, 0.04),
        (0.6, -0.04),
        (0.5, -0.06),
        (0.46, -0.32),
        (0.28, -0.38),
        (0.17, -0.69),
        (0, -0.84),
        (-0.17, -0.69),
        (-0.28, -0.38),
        (-0.46, -0.32),
        (-0.5, -0.06),
        (-0.6, -0.04),
        (-0.75, 0.04),
        (-0.72, 0.16),
        (-0.88, 0.20),
    ]
    a = [Vector(q) for q in path]
    horizontal = a[-1] - a[0]
    horizontal.z = 0
    across = Vector((-horizontal.y, horizontal.x, 0)).normalized()
    if across.length < 0.1:
        across = Vector((1, 0, 0))
    rows = []
    for i, o in enumerate(a):
        tangent = (a[min(len(a) - 1, i + 1)] - a[max(0, i - 1)]).normalized()
        up = tangent.cross(across).normalized()
        row = [xyz(o + across * (x * width) + up * (z * height)) for x, z in shape]
        rows.append(row + [row[0]])
    p.grid(rows, mat, reverse=True)
    p.face(rows[0][:-1], mat)
    p.face(rows[-1][-2::-1], mat)


def leaf(p, on, u, z, r, w, h):
    rows = []
    for t, wd, ridge in [
        (0, 0.07, 0),
        (0.23, 0.7, 0.45),
        (0.43, 1, 0.75),
        (0.60, 0.66, 0.9),
        (0.73, 0.52, 0.87),
        (0.89, 0.33, 0.56),
        (1, 0.018, 0.22),
    ]:
        row = []
        for v in (-1, -0.5, 0, 0.5, 1):
            row.append(
                on(
                    u + t * t * w * 0.58 + v * w * wd,
                    z + h * t,
                    r + 0.045 + (0.16 * ridge) * (1 - abs(v)) + 0.07 * sin(pi * t),
                )
            )
        rows.append(row)
    p.grid(rows, S)
    return rows


def niche(p, a, r, z, w, h, mode=0):
    radial = Vector((cos(a), sin(a), 0))
    tang = Vector((-sin(a), cos(a), 0))

    def on(u, zz, rr):
        return xyz(radial * rr + tang * u + Vector((0, 0, zz)))

    for sign in (-1, 1):
        pts = [
            on(sign * w * u, z + h * v, r + dep * w)
            for u, v, dep in [
                (1, 0, 0.03),
                (1, 0.42, 0.03),
                (0.97, 0.60, 0.03),
                (0.82, 0.73, 0.05),
                (0.54, 0.83, 0.07),
                (0, 1, 0.11),
            ]
        ]
        p.tube(pts, [w * 0.105, w * 0.108, w * 0.105, w * 0.10, w * 0.105, w * 0.125], S, 7, True)
    if mode == 0:
        # Kneeling, hooded devotee. Cut the veil into folding planes underneath the arch.
        rows = []
        for t, ww, off, pr in [
            (0, 0.68, 0, 0.02),
            (0.10, 0.70, 0, 0.07),
            (0.26, 0.47, -0.12, 0.14),
            (0.43, 0.33, -0.18, 0.18),
            (0.58, 0.23, -0.20, 0.1),
            (0.63, 0.04, -0.19, 0.015),
        ]:
            row = []
            for j in range(9):
                f = j / 4 - 1
                row.append(
                    on(
                        (off + f * ww) * w,
                        z + h * (0.04 + t),
                        r + 0.018 + w * pr * (1 - f * f) + w * 0.036 * cos(j * pi) * sin(pi * t / 0.65),
                    )
                )
            rows.append(row)
        p.grid(rows, S)
        for s in (-1, 1):
            p.tube(
                [
                    on(w * -0.14, z + h * 0.42, r + w * 0.14),
                    on(w * 0.16, z + h * (0.35 + s * 0.045), r + w * 0.20),
                    on(w * (0.40 + s * 0.05), z + h * 0.50, r + w * 0.19),
                ],
                [w * 0.10, w * 0.075, w * 0.042],
                S,
                6,
            )
    else:
        for sign in (-1, 1):
            leaf(p, on, sign * w * 0.23, z + h * 0.09, r, w * 0.28 * sign, h * 0.61)
        leaf(p, on, -w * 0.06, z + h * 0.12, r + 0.04, w * 0.24, h * 0.76)


def strip(p, z0, z1, r, repeat):
    n = 96
    verts = [polar(r, tau * j / n, z) for z in (z0, z1) for j in range(n + 1)]
    faces = [(j, j + 1, n + 2 + j, n + 1 + j) for j in range(n)]
    uv = [
        [(j / n * repeat, 0), ((j + 1) / n * repeat, 0), ((j + 1) / n * repeat, 1), (j / n * repeat, 1)]
        for j in range(n)
    ]
    p.surface(verts, faces, uv, "friso", True)


def pier(m, cols, ys, px):
    for variant in range(3):
        rnd = random.Random(5142 + variant)
        p = Pedras()
        # Basal drum closes the joints. The actual mouldings are cut course by course.
        p.lathe(
            0,
            0,
            [
                (-1.7, 3.65),
                (-0.18, 3.45),
                (0.58, 3.05),
                (1.1, 2.69),
                (2.54, 2.54),
                (5, 2.29),
                (21, 2.03),
                (36, 2.02),
                (41, 2.33),
                (44.9, 3.08),
            ],
            R,
            64,
            smooth=True,
        )
        layers = [
            [(-1.65, 4.03), (-0.84, 4.03), (-0.78, 3.98)],
            [(-0.75, 3.97), (-0.52, 3.96), (-0.44, 3.83)],
            [(-0.415, 3.84), (-0.32, 3.82), (-0.24, 3.67), (-0.12, 3.66)],
            [(-0.10, 3.65), (0.18, 3.62), (0.25, 3.52)],
            [(0.28, 3.52), (0.40, 3.50), (0.48, 3.40)],
            [(0.505, 3.40), (0.73, 3.40), (0.78, 3.31)],
            [(0.8, 3.29), (0.85, 3.34), (0.95, 3.29), (1.04, 3.16)],
            [(1.065, 3.13), (1.17, 3.13), (1.25, 2.95)],
            [(1.27, 2.94), (2.18, 2.90)],
            [(2.20, 2.91), (2.25, 2.98), (2.34, 3.0), (2.39, 2.93)],
            [(2.414, 2.94), (2.5, 2.94), (2.58, 2.63)],
        ]
        for i, l in enumerate(layers):
            ring(
                p, l, 16 if i > 2 else 18, (i % 2) * 0.5 + variant * 0.24, W if i == 0 else R if i <= 2 else S, rnd, 3, 0.018
            )
        for z0, z1, r, repeat in [
            (0.515, 0.72, 3.415, 8),
            (2.222, 2.36, 3.017, 10),
            (39.8, 40.12, 2.78, 8),
            (43.37, 43.64, 3.69, 11),
        ]:
            strip(p, z0, z1, r, repeat)
        for i in range(16):
            niche(p, tau * (i + 0.24 * variant) / 16, 2.931, 1.30, 0.51, 0.84, i % 4 == 2)
        from fustes import body, abacus
        body(p,variant)
        for i, (z, r1, r2) in enumerate(
            [
                (39.55, 2.56, 2.72),
                (39.80, 2.71, 2.76),
                (42.48, 3.02, 3.45),
                (42.89, 3.44, 3.59),
                (43.28, 3.58, 3.70),
                (43.75, 3.70, 3.84),
                (44.22, 3.83, 3.87),
            ]
        ):
            ring(p, [(z, r1), (z + 0.08, r1 + 0.06), (z + 0.38, r2)], 14, 0.5 * (i % 2), S, rnd)
        abacus(p,variant)
        if variant==2:
            # A plane sheared the two lowest courses. At water level the lens sees the
            # cavity and the bank through it, rather than a polished plinth cutting the frame.
            nx,ny=cos(.32),sin(.32)
            for k,(x,y,z) in enumerate(p.verts):
                if z < .71:
                    d=max(0.,x*nx+y*ny-(2.87+max(0,z+.14)*.60))
                    p.verts[k]=(x-.85*nx*d,y-.85*ny*d,z)
        mesh = p.mesh("Pilar_assentado_%d" % variant, m)
        for side in (-1, 1):
            for i, yy in enumerate(ys):
                if (i + (side < 0)) % 3 == variant:
                    inst(
                        "Pilar_%s_%02d" % ("O" if side < 0 else "L", i),
                        mesh,
                        cols["nave"],
                        (side * px(yy), yy, 0),
                        0.07 * (i % 3),
                    )
