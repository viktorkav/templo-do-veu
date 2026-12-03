"""Marcos da soleira: um par de pilastras baixas com bacia de bronze apagada, de um lado e do outro
do fim da via, fora do disco da arena. São a referência de escala do Guardião (menor 19 do parecer
44): batem no peito do herói, que passa entre elas com o chefe ajoelhado ao fundo. Ficam abaixo de
1,6 m e dentro d'água, ao lado do meio-fio, para não entrar entre a câmera e o herói na luta."""

import math
import random

from cantaria import Pedras, S, B, W, inst

# (x, y, giro, bacia inteira?)
# Dois na boca da arena e dois iguais do outro lado do disco, atrás do lugar do chefe: o mesmo
# objeto visto de perto, junto ao herói, e ao fundo, junto ao joelho do Guardião.
MARCOS = [(-5.45, -25.9, 0.06, True), (5.30, -26.3, -0.09, False), (-7.6, 25.6, 0.10, True), (7.4, 25.9, -0.05, True)]
RAIO = 0.98  # cilindro de colisão


def quadrado(x, y, lado, giro, canto=0.0):
    h = lado / 2
    pts = [(-h + canto, -h), (h - canto, -h), (h, -h + canto), (h, h - canto), (h - canto, h), (-h + canto, h), (-h, h - canto), (-h, -h + canto)]
    if not canto:
        pts = [(-h, -h), (h, -h), (h, h), (-h, h)]
    c, s = math.cos(giro), math.sin(giro)
    return [(x + c * u - s * v, y + s * u + c * v) for u, v in pts]


def build(m, cols):
    p = Pedras()
    for k, (x, y, giro, inteira) in enumerate(MARCOS):
        rnd = random.Random(431 + k)
        # Sapata que sai do leito, plinto ao nível da via, base, fuste de quinas chanfradas com um
        # painel rebaixado por face, colarinho e ábaco.
        p.solid(quadrado(x, y, 1.95, giro, 0.16), -1.52, -0.52, W, 0.07)
        p.solid(quadrado(x, y, 1.66, giro, 0.12), -0.54, -0.06, W, 0.05)
        p.solid(quadrado(x, y, 1.42, giro, 0.08), -0.08, 0.12, S, 0.04)
        p.solid(quadrado(x, y, 1.20, giro, 0.06), 0.12, 0.26, S, 0.045)
        p.solid(quadrado(x, y, 0.78, giro), 0.26, 1.00, S, 0.01)
        c, s = math.cos(giro), math.sin(giro)
        for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            u, v = du * 0.36, dv * 0.36
            p.solid(quadrado(x + c * u - s * v, y + s * u + c * v, 0.21, giro, 0.045), 0.26, 1.00, S, 0.012)
        for du, dv in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            # Travessa e peitoril do painel: a sombra do rebaixo é o que se lê a 20 m.
            for z0, z1 in ((0.26, 0.36), (0.88, 1.00)):
                u, v = du * 0.40, dv * 0.40
                foot = quadrado(0, 0, 1.0, 0)
                wu, wv = (0.52, 0.10) if du == 0 else (0.10, 0.52)
                pts = [(u - wu / 2, v - wv / 2), (u + wu / 2, v - wv / 2), (u + wu / 2, v + wv / 2), (u - wu / 2, v + wv / 2)]
                p.solid([(x + c * a - s * b, y + s * a + c * b) for a, b in pts], z0, z1, S, 0.01)
        p.solid(quadrado(x, y, 1.04, giro, 0.05), 1.00, 1.09, S, 0.03)
        top = [1.21 + (rnd.uniform(-0.05, 0.0) if not inteira else 0.0) for _ in range(8)]
        p.solid(quadrado(x, y, 1.26, giro, 0.07), 1.09, top, S, 0.04)
        # Bacia de bronze, grande e apagada, com cinza no fundo. A do marco leste está tombada
        # para dentro d'água: fica só o pé preso ao ábaco.
        if inteira:
            first = len(p.verts)
            p.lathe(x, y, [(1.21, 0.20), (1.25, 0.34), (1.30, 0.38), (1.36, 0.50), (1.47, 0.66), (1.55, 0.70), (1.57, 0.66),
                           (1.50, 0.58), (1.43, 0.42), (1.41, 0.02)], B, 20, 10, 0.03, smooth=True, caps=False)
            for i in range(first, len(p.verts)):
                q = p.verts[i]
                if math.hypot(q[0] - x, q[1] - y) < 0.6 and q[2] < 1.52 and q[2] > 1.40:
                    p.tint[i] = 0.30
        else:
            p.lathe(x, y, [(1.19, 0.20), (1.23, 0.34), (1.28, 0.38), (1.31, 0.30), (1.32, 0.03)], B, 16, smooth=True, caps=False)
            first = len(p.verts)
            cx, cy = x + 1.15 * c - 0.5 * s, y + 1.15 * s + 0.5 * c
            p.lathe(0, 0, [(-0.10, 0.02), (-0.08, 0.42), (-0.01, 0.58), (0.12, 0.69), (0.20, 0.71), (0.21, 0.66), (0.13, 0.58),
                           (0.05, 0.42), (0.03, 0.02)], B, 20, 10, 0.03, smooth=True, caps=False)
            # Deitada de lado no leito, meio afundada (a água está em −0,72).
            ct, st = math.cos(1.25), math.sin(1.25)
            for i in range(first, len(p.verts)):
                qx, qy, qz = p.verts[i]
                p.verts[i] = (cx + qx * ct + qz * st, cy + qy, -1.02 - qx * st + qz * ct + 0.45)
                p.tint[i] = 0.7
    inst("Marcos_da_soleira", p.mesh("Marcos_da_soleira", m), cols["piso"])
