"""Amostragem ortográfica da abertura efetiva entre impostas e sobre o disco da arena."""

from pathlib import Path
import json
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from arquitetura import PYS, pier_x

dep = bpy.context.evaluated_depsgraph_get()
parts = []
for obj in bpy.context.scene.objects:
    if obj.type != "MESH" or not obj.name.startswith(
        ("Nervuras_tramo", "Panos_longitudinais", "Partida_fraturada", "Pilar_")
    ):
        continue
    pts = [obj.matrix_world @ Vector(q) for q in obj.bound_box]
    limits = [(min(q[i] for q in pts), max(q[i] for q in pts)) for i in range(2)]
    inv = obj.matrix_world.inverted()
    parts.append((limits, inv, inv.to_3x3() @ Vector((0, 0, 1)), BVHTree.FromObject(obj, dep)))


def clear(x, y):
    for ((x0, x1), (y0, y1)), inv, ray, tree in parts:
        if x0 <= x <= x1 and y0 <= y <= y1:
            if tree.ray_cast(inv @ Vector((x, y, 1.8)), ray)[0] is not None:
                return False
    return True


stats = {}
for region in ("nave", "arena"):
    rays = opened = 0
    for ix in range(-120, 120):
        x = (ix + 0.5) * 0.25
        for iy in range(-344, 168):
            y = (iy + 0.5) * 0.25
            if region == "arena":
                if x * x + y * y > 23**2:
                    continue
            else:
                if y >= -23:
                    continue
                idx = min(5, int((y - PYS[0]) / 21))
                start = PYS[idx]
                t = (y - start) / 21
                if abs(x) > pier_x(start) * (1 - t) + pier_x(PYS[idx + 1]) * t:
                    continue
            rays += 1
            opened += int(clear(x, y))
    stats[region] = {"raios": rays, "abertos": opened, "fracao": round(opened / rays, 6)}
print("ABERTURAS", json.dumps(stats))
assert all(st["fracao"] >= 0.50 for st in stats.values())
