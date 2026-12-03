"""UVs métricas de cantaria, máscaras contínuas e calcário depositado sobre a margem."""

import math
import random
import bpy
from array import array
from mathutils import Vector
from cantaria import S, R, Pedras, inst
from pedraria import n3
from fraturas import rock
from escarpa_exposta import escarpment


def metric_uv(mesh):
    vertices = [v.co.copy() for v in mesh.vertices]
    # Array write keeps the second, independently packed lightmap UV untouched.
    old = mesh.uv_layers[0].uv
    uv = array("f", [0]) * (len(old) * 2)
    old.foreach_get("vector", uv)
    pillar = mesh.name.startswith("Pilar_assentado")
    import pedraria

    authored = pedraria.UV_AUTORADA.get(mesh.name, ())
    for face in mesh.polygons:
        mat = mesh.materials[face.material_index].name
        if mat in ("M_friso", "M_bronze", "M_piso_arena") or face.index in authored:
            continue
        n = face.normal
        axis = max(range(3), key=lambda i: abs(n[i]))
        loops = face.loop_indices
        points = [vertices[i] for i in face.vertices]
        if pillar and abs(n.z) < 0.70:
            angles = [math.atan2(q.y, q.x) / math.tau for q in points]
            if max(angles) - min(angles) > 0.5:
                angles = [t + 1 if t < 0 else t for t in angles]
            coords = [(4 * t, q.z / 3.97) for t, q in zip(angles, points)]
        elif axis == 2:
            coords = [((q.x + 0.18 * q.y) / 4.72, (q.y - 0.18 * q.x) / 4.72) for q in points]
        elif axis == 0:
            coords = [(q.y / 4.5, (q.z - 0.092 * q.y) / 4.5) for q in points]
        else:
            coords = [(q.x / 4.5, (q.z - 0.092 * q.y) / 4.5) for q in points]
        for i, pair in zip(loops, coords):
            uv[2 * i : 2 * i + 2] = array("f", pair)
    old.foreach_set("vector", uv)
    attr = mesh.color_attributes.get("Minerais")
    # As nervuras e os panos da abóbada trazem a cor por aduela e os escorridos (nervuras.py, pedraria.py).
    if not attr or mesh.name.startswith(
        ("Quadrante_de_lajes", "Lajes_da_via", "Arco_formeiro", "Velas_de_pedra", "Fratura_do_nascimento")
    ):
        return
    data = array("f")
    for q in vertices:
        x, y, z = q
        stain = n3(x * 0.29, y * 0.29, z * 0.082)
        run = n3(x * 1.23 + 6.3, y * 1.23, z * 0.073)
        lower = math.exp(-abs(z - 0.52) / 2.45)
        damp = max(0, min(1, (0.61 - z) * 0.76))
        f = 0.84 + 0.060 * stain + 0.030 * run - 0.14 * lower - 0.081 * damp
        if mesh.name.startswith("Leito_da_arena"):
            f = 0.35 + 0.042 * stain
        if mesh.name.startswith("Assentos_"):
            # Pedra de assento escurecida: fuligem sob os braseiros, cera e mão sob o resto.
            f *= (0.46 if "braseiro" in mesh.name else 0.60) + 0.10 * run
        data.extend((f, f * (0.986 - 0.015 * damp), f * (0.961 - 0.014 * damp), 1))
    attr.data.foreach_set("color", data)


def calcite(p, x, y, z, h, r, yaw, rnd, material):
    """Lasca de desabamento cravada no leque: prisma de fratura de quina viva, em pé ou tombado.
    (Eram cones lisos de calcita; no jogo liam como dentes.)"""
    import numpy as np
    import paredao
    import rocha_viva as rv

    h *= 0.5
    r *= 1.5
    if rnd.random() < 0.45:
        sizes = (r * rnd.uniform(1.0, 1.5), r * rnd.uniform(0.8, 1.1), h * rnd.uniform(0.22, 0.36))
        planes = rv.seixo_planes(rnd, rnd.randint(6, 9))
        tilt = (rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25))
    else:
        sizes = (r * rnd.uniform(0.7, 1.0), r * rnd.uniform(0.42, 0.66), h * rnd.uniform(0.42, 0.60))
        planes = rv.lasca_planes(rnd)
        tilt = (rnd.uniform(-0.38, 0.38), rnd.uniform(-0.22, 0.22))
    chunks = rv.poliedro(
        p, (x, y, z + sizes[2] * 0.78), sizes, (tilt[0], tilt[1], yaw), planes, material,
        max(0.28, min(0.46, 0.22 + 0.09 * r)), keep=lambda n, q: n.z > -0.5, amp=rv.AMP * 0.45,
    )
    shade = rnd.uniform(0.84, 1.04)
    for first, X, n in chunks:
        rgb = paredao.cor_rocha(X[:, 1] + 40 * (1 if x > 0 else -1), X[:, 2], np.zeros(len(X), "f"), n.z, shade)
        p.cor.append((first, rgb * (0.55 + 0.45 * rv.passo(0.0, 0.6, X[:, 2] - z))[:, None]))


def banks(m, cols, data):
    # H3.5 mounts are contractual. Re-cut the mineral shore around each actual weighted base.
    # In the foreground a matte fan intersects the basal ledges and breaks their terraced contour.
    for sign in (-1, 1):
        p = Pedras()
        group = 0
        for record in data["pecas"]:
            x, z, gz = record["position"]
            if record["nome"] != "estalagmites" or x * sign <= 0:
                continue
            y = -gz
            rnd = random.Random(9413 + group * 177 + sign * 34)
            span = record["scale"][0]
            count = (7, 4, 9, 4, 7, 6, 3)[(group + (3 if sign > 0 else 0)) % 7]
            yaw = rnd.uniform(-1.1, 1.1)
            # A tilted family of needle-like concretions grows through old flowstone.
            for k in range(count):
                dx = -sign * rnd.uniform(0.12, 2.35) * span
                dy = rnd.uniform(-2.4, 2.3) * span
                h = rnd.uniform(1.6, 4.8) * span * (1.34 if (group + sign) % 3 == 1 else 0.81)
                radius = rnd.uniform(0.28, 0.67) * span
                calcite(
                    p,
                    x + dx,
                    y + dy,
                    z - 0.29,
                    h + 0.45,
                    radius,
                    yaw + rnd.uniform(-1.4, 1.4),
                    rnd,
                    R,
                )
            # A continuous sinter foot covers the join even in small, submerged groups.
            base = []
            for j in range(28):
                a = math.tau * j / 28
                r = 2.25 * span * (1 + 0.13 * math.sin(3 * a + yaw) + 0.084 * math.cos(5 * a - 0.5 * yaw))
                base.append((x + r * math.cos(a), y + 0.84 * r * math.sin(a)))
            layers = []
            for factor, zz in [(1.11, -0.36), (1.0, -0.05), (0.73, 0.17), (0.43, 0.25), (0.09, 0.28)]:
                row = [
                    (
                        x + (xx - x) * factor,
                        y + (yy - y) * factor,
                        z + zz + 0.047 * n3(xx * 0.64, yy * 0.64, 1.2),
                    )
                    for xx, yy in base
                ]
                layers.append(row + [row[0]])
            p.grid(layers, R, True)
            ring = layers[-1][:-1]
            center = sum((Vector(q) for q in ring), Vector()) / len(ring)
            for k, q in enumerate(ring):
                p.face([center, q, ring[(k + 1) % len(ring)]], R)
            # Low banks bank up against the sides, leaving the central contact footprint stable.
            for k in range(9):
                dx = -sign * rnd.uniform(1.65, 3.15) * span
                dy = rnd.uniform(-2.15, 2.15) * span
                rock(
                    p,
                    x + dx,
                    y + dy,
                    z - 0.58,
                    rnd.uniform(0.48, 1.13) * span,
                    rnd.uniform(0.43, 0.99) * span,
                    rnd.uniform(0.76, 1.28) * span,
                    rnd,
                    R,
                    rnd.uniform(-1, 1),
                )
            # Collapse the high glossy tiers into a basal deposit; the matte mineral teeth
            # now make the silhouette. Socket translations and the original bed stay fixed.

            mount = bpy.data.objects[record["encaixe"]]
            instance = bpy.data.objects["Tripo_" + record["encaixe"][5:]]
            wide = rnd.uniform(0.57, 0.72)
            depth = rnd.uniform(0.64, 0.76)
            tall = rnd.uniform(0.24, 0.46)
            mount.scale.x *= wide
            mount.scale.y *= depth
            mount.scale.z *= tall
            mount.rotation_euler.z += rnd.uniform(-1.24, 1.24)
            instance.scale = mount.scale
            instance.rotation_euler = mount.rotation_euler
            record["scale"] = [round(mount.scale.x, 6), round(mount.scale.z, 6), round(mount.scale.y, 6)]
            record["yaw"] = round(mount.rotation_euler.z, 6)
            group += 1
        inst(f"Calcario_da_margem_{sign}", p.mesh(f"Leques_de_calcita_{sign}", m), cols["casca"])


def braseiro_tombado(cols):
    """Um braseiro caiu do meio-fio e ficou de lado na água. É outra instância da malha leve do
    TripoSG (a mesma das galerias), sem encaixe: o marcador do jogo só gira no eixo vertical."""
    import json
    from pathlib import Path
    import estacoes

    mesh = bpy.data.meshes.get("TripoSG_braseiro")
    if mesh is None:
        return
    height = json.loads((Path(__file__).resolve().parent.parent / "triposg-leves/medidas.json").read_text())["braseiro"]["altura_m"]
    ob = inst("Braseiro_tombado", mesh, cols["piso"], (*estacoes.BRASEIRO_TOMBADO, -1.02))
    ob.scale = (1.5 / height,) * 3
    ob.rotation_euler = (1.83, 0.20, 2.25)


def apply(m, cols, data):
    escarpment(m, cols, data)
    banks(m, cols, data)
    braseiro_tombado(cols)
    from tribunas import dress_plinths
    dress_plinths(m, cols)
    prefixes = (
        "Pilar_assentado",
        "Fratura_sedimentar",
        "Planos_de_falha",
        "Quadrante_de_lajes",
        "Leito_da_arena",
        "Lajes_da_via",
        "Assentos_",
        "Tribuna_",
        "Tabernaculo_",
        "Arco_formeiro",
        "Velas_de_pedra",
        "Fratura_do_nascimento",
    )
    seen = set()
    for col in cols.values():
        for ob in col.objects:
            if ob.type == "MESH" and ob.data.name.startswith(prefixes) and ob.data not in seen:
                metric_uv(ob.data)
                seen.add(ob.data)
