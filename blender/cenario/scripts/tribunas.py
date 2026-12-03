"""Cantaria votiva. Cada implantação preserva a mesa que recebe a peça contratual."""

import math
import random
import bpy
from mathutils import Vector
from cantaria import Pedras, S, R, B, inst


def dress_plinths(m, cols):
    for side in (-1, 1):
        for j in range(5):
            ob = bpy.data.objects[f"Tribuna_de_oferendas_{side}_{j}"]
            rng = random.Random(776 + side * 31 + j)
            p = Pedras()
            variant = (j + (2 if side > 0 else 0)) % 4
            count = (8, 11, 6, 14)[variant]
            yaw = rng.uniform(-0.47, 0.47)
            outline = []
            for k in range(count):
                a = yaw + math.tau * k / count
                shift = rng.uniform(-0.06, 0.065)
                r = (1.45 + shift) * (1.0 if variant != 2 else 1.07)
                outline.append(Vector((r * math.cos(a), r * math.sin(a))))
            for i, (z0, z1, rad) in enumerate(
                [(-1.64, -0.27, 1.07), (-0.27, -0.12, 1.02), (-0.12, 0.29, 0.89), (0.29, 0.43, 0.94)]
            ):
                if variant == 1 and i in (1, 2):
                    p.lathe(
                        0, 0, [(z0, rad * 1.48), (z0 + 0.04, rad * 1.44), (z1, rad * 1.42)], S, 16, 8, 0.04
                    )
                    continue
                for k in range(count):
                    a, b = outline[k] * rad, outline[(k + 1) % count] * rad
                    a, b = a.lerp(b, 0.01), b.lerp(a, 0.012)
                    if variant in (0, 3) and k in (1, 2) and i in (1, 2):
                        a *= 0.77 if i == 2 else 0.91
                    verts = [tuple(a * 0.60), tuple(a), tuple(b), tuple(b * 0.60)]
                    p.solid(verts, z0, z1, S if i else R, 0.018)
            # Same bearing perimeter and 61 cm level as the seated original figure.
            p.lathe(0, 0, [(0.404, 1.207), (0.451, 1.291), (0.553, 1.275), (0.61, 1.237)], S, 48)
            # Lascas e entulho miúdo no pé da estátua, em quantidade diferente em cada soclo.
            from fraturas import rock

            for k in range(rng.randint(3, 10)):
                a = rng.uniform(0, math.tau)
                r = rng.uniform(1.04, 1.2)
                w = rng.uniform(0.05, 0.14)
                rock(p, r * math.cos(a), r * math.sin(a), 0.598, w, w * rng.uniform(0.5, 0.9), w * rng.uniform(0.4, 0.7), rng, S, rng.random() * 3)
            if variant == 3:
                for k in (3, 4):
                    a = yaw + math.tau * k / count
                    pt = Vector((math.cos(a), math.sin(a), 0)) * 1.236
                    tangent = Vector((-math.sin(a), math.cos(a), 0))
                    p.tube(
                        [
                            pt - tangent * 0.17 + Vector((0, 0, 0.15)),
                            pt + tangent * 0.18 + Vector((0, 0, 0.18)),
                        ],
                        0.024,
                        B,
                        5,
                    )
            ob.data = p.mesh(f"Soclo_votivo_{side}_{j}", m)
    # The camera skims this buttress just above the water. Its battered corner recedes at the foot.
    ob = bpy.data.objects["Nicho_de_procissao_-1_1"]
    mesh = ob.data.copy()
    mesh.name = "Tabernaculo_quina_abatida"
    ob.data = mesh
    for v in mesh.vertices:
        x, y, z = v.co
        if z < 2.44 and y < -0.3:
            cut = max(0.0, min(1.0, (2.44 - z) / 1.70))
            v.co.y += cut * (-y - 0.30) * 0.30
            v.co.x *= 1 - 0.11 * cut
    mesh.update()
