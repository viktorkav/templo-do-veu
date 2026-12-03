"""Abóbada quadripartida. As costelas e os panos usam a mesma superfície de intradorso."""

import math
import random
from mathutils import Vector
from cantaria import Pedras, S, R, inst, section
import nervuras
from fraturas import rock

# Alcance angular do pano a partir do pé. 0 é a imposta, 1 é a cumeeira.
# Leituras em seis tramos: a lacuna muda de lado, profundidade e forma.
REMNANTS = [
    ((0.83, 0.77, 0.64, 0.37, 0.29, 0.37, 0.64), (0.56, 0.44, 0.31, 0.33, 0.53, 0.65, 0.80)),
    ((0.63, 0.48, 0.23, 0.19, 0.27, 0.44, 0.58), (0.81, 0.94, 0.79, 0.49, 0.34, 0.27, 0.49)),
    ((0.55, 0.38, 0.24, 0.27, 0.24, 0.37, 0.48), (0.78, 0.69, 0.43, 0.51, 0.71, 0.85, 0.57)),
    ((0.77, 0.86, 0.72, 0.48, 0.30, 0.39, 0.47), (0.61, 0.39, 0.29, 0.23, 0.37, 0.66, 0.77)),
    ((0.55, 0.42, 0.35, 0.21, 0.20, 0.30, 0.48), (0.89, 0.80, 0.68, 0.40, 0.32, 0.35, 0.57)),
    ((0.46, 0.39, 0.47, 0.64, 0.77, 0.82, 0.92), (0.72, 0.54, 0.41, 0.35, 0.43, 0.58, 0.74)),
]
DIAGONALS = [
    ((-1, 0), (1, 1)),
    ((-1, 1), (1, 0)),
    ((1, 1),),
    ((-1, 1), (1, 0)),
    (),  # Entire crown above the arena is open between two full transverse arches.
    ((-1, 1), (1, 0)),
]
RIB = [
    (-0.87, 0.54),
    (0.87, 0.54),
    (0.87, 0.12),
    (0.64, 0.06),
    (0.60, -0.19),
    (0.39, -0.24),
    (0.28, -0.46),
    (0.13, -0.58),
    (0, -0.66),
    (-0.13, -0.58),
    (-0.28, -0.46),
    (-0.39, -0.24),
    (-0.60, -0.19),
    (-0.64, 0.06),
    (-0.87, 0.12),
]


def surface(y, span, following, side, t, v):
    angle = math.pi * 0.5 * t
    rise = math.sin(angle)
    span_here = span + (following - span) * v
    longitudinal = math.sin(math.pi * v)
    height = 42.8 + 22.65 * rise + longitudinal * (10.12 * (1 - rise) + 1.8 * rise**2)
    return Vector((side * span_here * math.cos(angle), y + 21 * v, height))


def backbone(p, path, w, h, rnd, **kw):
    # Era uma moldura contínua, sem junta: do chão lia como tubo. Agora cada trecho é uma aduela.
    nervuras.aduelas(p, path, w, h, rnd, **kw)


def key(p, y, z, radius, height, rnd):
    # Era um torno facetado de 32 lados (lia como cubo). Bossagem sob o fundo da quilha.
    nervuras.bossagem(p, 0, y, z - 0.86 * height * 1.03, radius, rnd)


def webbing(p, at, profile, seed):
    rnd = random.Random(seed)
    rows = 12

    def limit(v):
        q = v * (len(profile) - 1)
        i = min(int(q), len(profile) - 2)
        return (profile[i] + (profile[i + 1] - profile[i]) * (q - i)) * 0.58

    # The masonry itself ends at the breach. Each terminal stone exposes a bed
    # and a broken end, so no continuous web or sawtooth cutout fills the opening.
    for course in range(8):
        cuts = [0.0]
        shift = 0.5 if course % 2 else 0
        for j in range(1, 11):
            v = (j - shift + rnd.uniform(-0.13, 0.13)) / 10.0
            if v < 0.975:
                cuts.append(v)
        cuts.append(1.0)
        for left, right in zip(cuts, cuts[1:]):
            middle = (left + right) / 2
            reach = limit(middle) * rows
            if course + 0.43 > reach:
                continue
            terminal = course + 1.43 > reach
            t0 = (course + 0.009) / rows
            t1 = (course + 1.015) / rows
            v0, v1 = left + 0.0008, right - 0.0008
            # Stretcher coursing with a chipped corner and one split face across the last course.
            chip = rnd.uniform(0.10, 0.32) if terminal else 0.045
            split = rnd.uniform(0.06, 0.37) if terminal else 0.014
            outline = [(0, 0), (1, 0), (1, 1 - split), (1 - chip, 1), (0, 1)]
            thickness = rnd.uniform(0.97, 1.67)

            def mapped(a, b, inset):
                t = t0 + (t1 - t0) * b
                v = v0 + (v1 - v0) * a
                q = at(t, v)
                axis = (at(t + 0.0003, v) - q).cross(at(t, v + 0.0003) - q).normalized()
                if axis.z < 0:
                    axis.negate()
                return q + axis * inset

            bed = [mapped(a, b, 0.51) for a, b in outline]
            rim = [mapped(0.018 + 0.964 * a, 0.012 + 0.976 * b, 0.42) for a, b in outline]
            top = [mapped(a, b, 0.50 + thickness + (0.18 * b * a if terminal else 0)) for a, b in outline]
            # Use independent triangular charts on the curved haunch, maintaining proper winding.
            if (rim[1] - rim[0]).cross(rim[-1] - rim[0]).z > 0:
                bed.reverse()
                rim.reverse()
                top.reverse()
            for ring, material in ((rim, S), (top[::-1], R)):
                for k in range(1, len(ring) - 1):
                    p.face([ring[0], ring[k], ring[k + 1]], material)
            for k, next_k in zip(range(len(rim)), list(range(1, len(rim))) + [0]):
                p.grid([[rim[next_k], rim[k]], [bed[next_k], bed[k]]], S)
                p.grid([[bed[next_k], bed[k]], [top[next_k], top[k]]], R)


def fall_center(i, ys, px):
    y = ys[i]
    side = -1 if i == 2 else 1
    t = 0.34
    end = 1
    tip = surface(y, px(y), px(ys[i + 1]), side, t, end + (0.5 - end) * (1 - math.cos(t * math.pi * 0.5)))
    x = side * math.sqrt(max(0, 25**2 - tip.y**2)) if math.hypot(tip.x, tip.y) < 25 else tip.x
    return x, tip.y


def build(m, cols, ys, px):
    for i, y in enumerate(ys):
        w = px(y)
        following = px(ys[min(len(ys) - 1, i + 1)])

        def at(side, t, v):
            return surface(y, w, following, side, t, v)

        p = Pedras()
        rnd = random.Random(7121 + i * 13)
        cross = [at(-1, j / 26, 0) for j in range(27)]
        cross += [at(1, j / 26, 0) for j in range(25, -1, -1)]
        if i in (2, 5):
            # A surviving springer on either side carries the lateral loads of the open bay.
            backbone(p, cross[: 13 if i == 2 else 9], 1.50, 2.14, rnd)
            backbone(p, cross[-9 if i == 2 else -15 :], 1.50, 2.14, rnd)
        else:
            backbone(p, cross, 1.52, 2.14, rnd)
            key(p, y, 65.45, 1.85, 2.14, rnd)
        inst(f"Nervuras_tramo_{i:02}", p.mesh(f"Arco_formeiro_{i}", m), cols["nave"])
        if i == len(ys) - 1:
            break
        p = Pedras()
        for side in (-1, 1):
            # A longitudinal arch shares the springing of both transverse arches.
            backbone(p, [at(side, 0, j / 22) for j in range(23)], 1.0, 1.26, rnd)
            webbing(p, lambda t, v: at(side, t, v), REMNANTS[i][side == 1], 441 + i * 7 + side)
        for side, end in DIAGONALS[i]:
            path = []
            reach = 0.28 if len(DIAGONALS[i]) == 1 else 1.0
            pieces = 24 if reach == 1.0 else 8
            for k in range(pieces + 1):
                t = reach * k / pieces
                v = end + (0.5 - end) * (1 - math.cos(t * math.pi * 0.5))
                path.append(at(side, t, v))
            backbone(p, path, 0.96, 1.49, rnd)
        if len(DIAGONALS[i]) == 2:
            key(p, y + 10.5, 67.25, 1.45, 1.49, rnd)
        inst(f"Panos_longitudinais_{i}", p.mesh(f"Velas_de_pedra_{i}", m), cols["nave"])
        if i in (2, 5):
            # Only the springing of the missing diagonal survives. The break stays low on the web.
            side, end = (-1, 1) if i == 2 else (1, 1)

            def broken(t):
                return at(side, t, end + (0.5 - end) * (1 - math.cos(t * math.pi * 0.5)))

            stub = Pedras()
            path = [broken(0.34 * k / 8) for k in range(9)]
            backbone(stub, path, 0.83, 1.20, rnd)
            tip = path[-1]
            ahead = (tip - path[-2]).normalized()
            for k in range(3):
                p0 = tip + Vector((0.13 * k - 0.17, 0.25 * k - 0.25, 0.14 * k))
                section(
                    stub,
                    [p0 - ahead * 0.68, p0 + ahead * (0.12 + 0.23 * k)],
                    0.42 - 0.055 * k,
                    0.61 - 0.09 * k,
                    R,
                    RIB,
                )
            inst(f"Partida_fraturada_{i}", stub.mesh(f"Fratura_do_nascimento_{i}", m), cols["nave"])
            rubble = Pedras()
            rnd = random.Random(405 + i)
            # The rubble field lies on the bed below the failing springing, outside the fighting disc.
            cx, cy = fall_center(i, ys, px)
            for k in range(6):
                a = Vector(
                    (
                        cx + rnd.uniform(-2.8, 2.8),
                        cy + rnd.uniform(-2.1, 2.1),
                        -0.94 + rnd.uniform(-0.22, 0.07),
                    )
                )
                axis = Vector((rnd.uniform(-1.6, 1.6), rnd.uniform(0.6, 2.2), rnd.uniform(0.05, 0.38)))
                backbone(rubble, [a, a + axis], rnd.uniform(0.48, 0.71), 0.98, rnd, nucleo=False, falha=0, lasca=0.6)
            for k in range(19):
                size = rnd.uniform(0.18, 1.26)
                rock(
                    rubble,
                    cx + rnd.uniform(-3.1, 3.1),
                    cy + rnd.uniform(-2.5, 2.5),
                    -1.49,
                    size,
                    0.64 * size,
                    0.83 * size,
                    rnd,
                    R,
                )
            inst(f"Queda_da_nervura_{i:02}", rubble.mesh(f"Queda_{i}", m), cols["casca"])
