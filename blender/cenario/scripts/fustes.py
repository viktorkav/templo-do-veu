"""Fustes de calcário com juntas esculpidas num perfil contínuo, lidas mesmo sem lightmap."""

from math import cos, sin, tau, pi, exp
from cantaria import S, polar, leaf, section


def body(p, variant):
    samples = 72
    courses = 16
    base_z = 2.58
    crowns = [
        base_z + (39.75 - base_z) * j / courses + (0.21 * sin(j * 1.73 + variant) if 0 < j < courses else 0)
        for j in range(courses + 1)
    ]
    grooves = 6
    rows = []
    for j in range(courses):
        low, high = crowns[j : j + 2]
        for u, inset in [(0, 0.025), (0.027, 0.009), (0.078, 0), (0.94, 0), (0.982, 0.013)]:
            row = []
            for k in range(samples):
                a = tau * k / samples
                z = low * (1 - u) + high * u + 0.016 * sin(3 * a + j + 0.5 * variant)
                flute = (0.5 + 0.5 * cos(8 * a)) ** 3
                course_phase = (k - (j % 2) * 6 - variant * 2) % (samples // grooves)
                cut = 0.027 * exp(-((min(course_phase, samples // grooves - course_phase) / 0.8) ** 2))
                r = 2.30 + 0.19 * ((z - 21) / 19) ** 2 + (0.185 + 0.048 * sin(pi * (z - 2.58) / 37.2)) * flute
                erosion = 0.015 * sin(3 * a + variant + z * 0.33) + 0.007 * sin(9 * a - z * 0.22)
                row.append(polar(r - inset - cut + erosion, a, z))
            rows.append(row + [row[0]])
    p.grid(rows, S, True)
    # Three impost treatments: bundled shafts, a basket of crochets and a squared abacus.
    petals = [8, 6, 4][variant]
    for j in range(petals):
        a = tau * j / petals + variant * 0.23

        def on(u, z, r):
            return (r * cos(a) - u * sin(a), r * sin(a) + u * cos(a), z)

        if variant == 1 and j == 4:
            continue
        start = 36.0 + 0.42 * cos(3 * a + 0.7 * variant)
        leaf(p, on, -0.17, start, 2.46, 0.58 if variant == 0 else 0.76, 3.32 + 0.38 * variant)
        if variant == 2:
            for hand in (-1, 1):
                leaf(p, on, hand * 0.23, start + 0.52, 2.53, hand * 0.68, 2.51)
        if variant == 1:
            path = [
                on(0, 38.05, 2.46),
                on(0.17, 38.93, 2.62),
                on(0.37, 39.59, 2.83),
                on(0.51, 39.78, 2.94),
                on(0.58, 39.53, 3.01),
            ]
            p.tube(path, [0.17, 0.22, 0.26, 0.24, 0.11], S, 10, True)
    # A few thin torus mouldings reinforce the rise. The large drums stay a single stone.
    for z in (3.12, 12.55 + variant * 1.18, 29.20 - variant * 0.91, 39.31):
        r = 2.30 + 0.19 * ((z - 21) / 19) ** 2 + 0.20
        p.lathe(
            0,
            0,
            [(z, r - 0.09), (z + 0.05, r + 0.018), (z + 0.13, r + 0.021), (z + 0.19, r - 0.054)],
            S,
            80,
            smooth=True,
            caps=False,
        )


def abacus(p, variant):
    if variant == 0:
        # Round annular abacus, carved with eight flutes beneath a faceted lip.
        p.lathe(
            0,
            0,
            [(43.94, 3.76), (44.35, 3.91), (44.58, 4.02), (44.77, 3.94)],
            S,
            56,
            8,
            0.041,
            smooth=True,
            caps=False,
        )
        return
    if variant == 1:
        # Four overhanging volutes, with a shortened roll on one corner.
        for i in range(4):
            a = pi / 4 + i * pi / 2
            extent = 0.67 if i == 1 else 1.0
            path = [
                polar(r, a, z)
                for r, z in [(2.88, 42.45), (3.32, 42.82), (3.89, 43.27), (3.89 + 0.39 * extent, 43.82)]
            ]
            section(p, path, 0.63, 0.66, S)
            p.lathe(
                path[-1][0],
                path[-1][1],
                [(43.45, 0.31), (43.71, 0.53), (44.07, 0.52), (44.26, 0.31)],
                S,
                16,
                6,
                0.068,
                smooth=True,
            )
    else:
        # Octagonal abacus with one sheared corner, immediately above the retained H3.5 carving.
        corners = []
        for j in range(8):
            a = pi / 8 + tau * j / 8
            if j == 5:
                corners.extend(
                    [
                        (3.81 * cos(a - 0.11), 3.81 * sin(a - 0.11)),
                        (3.77 * cos(a + 0.16), 3.77 * sin(a + 0.16)),
                    ]
                )
            else:
                corners.append((4.35 * cos(a), 4.35 * sin(a)))
        for z, h, f in [(43.71, 0.35, 0.94), (44.02, 0.48, 1), (44.48, 0.27, 0.977)]:
            p.solid([(x * f, y * f) for x, y in corners], z, z + h, S, 0.07)
