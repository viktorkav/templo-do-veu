"""Talhe da caverna. Os planos de acamamento e as duas famílias de juntas atravessam os tramos."""

import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Vector

from pedraria import Pedras, inst
from cantaria import R, S
from escarpas import polyhedron
from pele_da_escarpa import carve


def remove_upper(mesh, height):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > height], context="VERTS")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def line(u, step, seed):
    """Piecewise planar profile. Corners coincide across adjacent sectors and beds."""
    i = math.floor(u / step)
    t = u / step - i
    a = random.Random(seed + i * 773).uniform(-1, 1)
    b = random.Random(seed + (i + 1) * 773).uniform(-1, 1)
    return a + (b - a) * t


def shape(u, side, rear=False):
    salt = 354 + side * 19 + 911 * rear
    if rear:
        shoulder = min(1.0, abs(u) / 25)
        return 66 - 7 * shoulder + 1.9 * line(u, 14, salt), 23 + 13 * shoulder + 6 * line(u, 9, salt + 1)
    arena = max(0.0, min(1.0, (u + 39) / 26))
    top = 32 - 8 * arena + 5.9 * line(u, 13, salt + 1) + 2.4 * line(u, 4.8, salt + 2)
    return 38.4 + 2.2 * line(u, 22, salt), top


def front_depth(u, z, side, rear=False):
    base, _ = shape(u, side, rear)
    folded = u + (0.24 if rear else 0.38 * side) * z
    return base + 0.038 * z + 2.7 * line(folded, 9.7, 271 + side) + 1.1 * line(folded, 4.2, 195 + side)


def point(u, d, z, side, rear):
    return Vector((u, d, z) if rear else (side * d, u, z))


def orient(p, pts, towards, mat=R):
    a, b, c = pts[:3]
    if (b - a).cross(c - a).dot(towards) < 0:
        pts = pts[::-1]
    p.face(pts, mat)


def outcrop(p, start, end, side, seed, rear=False):
    rnd = random.Random(seed)
    inward = Vector((0, -1, 0) if rear else (-side, 0, 0))

    def pos(u, z, depth):
        return point(u, front_depth(u, z, side, rear) + depth, z, side, rear)

    # A master sequence with true pinch-outs and persistent oblique joint sets.
    # Adjacent blocks are separated by a recessed fracture with its own dark return face.
    beds = [-7, -3.4, 0, 1.8, 5.7, 7.05, 11.6, 17.5, 19.2, 22.3, 28.4, 31, 35.4, 39, 45, 49, 55, 66]

    def elevation(u, k):
        v = beds[k]
        fold = 4.9 * line(u, 22, 112 + side) + 1.55 * line(u, 6.7, 582 + side)
        return v + fold + 0.8 * line(u + v * 0.2, 14, 921 + k // 3)

    def upper(u):
        return shape(u, side, rear)[1]

    samples = [start + (end - start) * i / 12 for i in range(13)]
    for j, (u0, u1) in enumerate(zip(samples, samples[1:])):
        pts = [pos(u0, -8, 2.8), pos(u1, -8, 2.8), pos(u1, upper(u1), 2.8), pos(u0, upper(u0), 2.8)]
        for ids in ((0, 1, 2), (0, 2, 3)):
            orient(p, [pts[a] for a in ids], inward)
    for k in range(len(beds) - 1):
        left = start
        while left < end - 0.01:
            span = rnd.uniform(3.1, 12.6) * (0.75 if k in (4, 7, 11) else 1.14)
            right = min(end, left + span)
            if end - right < 1.55:
                right = end
            lo, hi = left, right
            left = right
            mid = (lo + hi) * 0.5
            if elevation(mid, k) > upper(mid) + 4:
                continue
            # Off-axis joint plane; clipped at the sector boundary.
            slope = rnd.uniform(-0.30, 0.58)
            h = beds[k + 1] - beds[k]
            lip = rnd.uniform(0.43, 1.46) + (0.86 if k in (2, 4, 7, 9) else 0)
            strike = rnd.uniform(-0.22, 0.24)
            rake = rnd.uniform(-0.29, 0.26)
            chip = rnd.uniform(0.07, 0.29)
            contour = [
                (0, 0.19),
                (0.035, 0),
                (0.65, 0),
                (1 - chip * 0.6, 0.035),
                (1, 0.23),
                (1, 0.88),
                (1 - chip, 1),
                (0.27, 1),
                (0.03, 0.96),
                (0, 0.72),
            ]

            def at(t, v):
                u = max(start, min(end, lo + (hi - lo) * t + slope * h * (v - 0.5)))
                z0 = elevation(u, k)
                z1 = min(upper(u), elevation(u, k + 1))
                if z1 <= z0 + 0.12:
                    z0 = z1 - 0.12
                z = z0 + (z1 - z0) * v
                depth = -lip + strike * (u - mid) + rake * (v - 0.5) * h
                return u, z, depth

            # Front cleaves along a diagonal. Broad faces take the grazing light from the nave.
            ring = [at(t, v) for t, v in contour]
            tip = at(rnd.uniform(0.28, 0.68), rnd.uniform(0.31, 0.72))
            q = pos(tip[0], tip[1], tip[2] - rnd.uniform(0.15, 0.85))
            start_index = len(p.verts)
            for j, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
                v0, v1 = pos(*a), pos(*b)
                if (v1 - v0).length < 0.006:
                    continue
                if (v1 - v0).cross(q - v0).length > 0.003:
                    carve(p, [v0, v1, q], inward, side, rear, R)
                # Rock has thickness, including the crown against the sky.
                a1 = pos(a[0], a[1], 3.05)
                b1 = pos(b[0], b[1], 3.05)
                outward = (v0 + v1) * 0.5 - q
                outward -= inward * outward.dot(inward)
                for tri in ((v0, a1, b1), (v0, b1, v1)):
                    if (tri[1] - tri[0]).cross(tri[2] - tri[0]).length > 0.001:
                        carve(p, tri, outward, side, rear, R, 2.65)
            shade = rnd.uniform(0.84, 1.18) * (0.79 if k in (4, 7, 11) else 1)
            for i in range(start_index, len(p.verts)):
                p.tint[i] = shade
            # A splintered lip along occasional weak beds: beds bifurcate and die into the wall.
            if h > 3.6 and rnd.random() < 0.44 and elevation(mid, k + 1) < upper(mid) - 1:
                ua = lo + 0.10 * (hi - lo)
                ub = right - 0.09 * (hi - lo)
                zz = elevation(mid, k + 1) - 0.28 * h
                polyhedron(
                    p,
                    pos(mid, zz, -lip),
                    (
                        (ub - ua) * 0.49 if rear else 0.60,
                        0.68 if rear else (ub - ua) * 0.49,
                        rnd.uniform(0.23, 0.57),
                    ),
                    (0.20 if not rear else 0, 0.22 if rear else 0.08, 0),
                    rnd,
                )


def escarpment(m, cols, data=None):
    import falesia
    import paredao
    import rocha_viva as rv
    from arquitetura import PYS, pier_x

    # O que a nave vê de perto é refeito depois do assentamento das peças: os leitos e as frentes
    # antigas davam o apoio de sondagem e deixam o lugar ao pé de escarpa.
    avoid = [(s * pier_x(y), y, 4.7) for s in (-1, 1) for y in PYS]
    avoid += [(s * 31.2, -99 + j * 7, 1.9) for s in (-1, 1) for j in range(21)]
    avoid += [(-12.45, -50.3, 3.6), (9.4, -77.3, 3.6), (-24, 11, 4.6), (20.7, 30, 4.2)]
    for record in (data or {}).get("pecas", []):
        if record["nome"] in ("estalagmites", "escombro", "ossario"):
            x, _, gz = record["position"]
            reach = {"estalagmites": 3.3, "escombro": 4.5, "ossario": 1.6}[record["nome"]]
            avoid.append((x, -gz, reach * max(record["scale"][0], record["scale"][2]) + 0.35))
    # As peças de fundo do TripoSG na margem foram sondadas sobre os leitos antigos. Descem para o
    # leque novo; as baixas que ficariam submersas ganham um bloco caído de topo plano.
    import json
    from pathlib import Path

    report_file = Path(__file__).resolve().parent.parent / "triposg-leves/implantacao.json"
    report = json.loads(report_file.read_text())
    pedestals = {}
    rnd = random.Random(60119)
    for entry in report:
        if entry["tipo"] != "margem":
            continue
        ob = bpy.data.objects[entry["objeto"]]
        x, y, _ = ob.location
        side = 1 if x > 0 else -1
        reach = {"escombro": 3.4, "estalagmites": 2.6}.get(entry["peca"], 1.1) * entry["escala"]
        ground = paredao.leque(side)[1](x, y)
        if ground < -0.5 and entry["peca"] not in ("escombro", "estalagmites"):
            ground = rnd.uniform(0.05, 0.32)
            sector = max(0, min(7, int((y + 105) / 21.5)))
            pedestals.setdefault((side, sector), []).append((x, y, ground, reach + 0.45))
        entry["assento"] = round(ground, 3)
        ob.location.z = ground - entry["embutido_m"]
        avoid.append((x, y, reach + 0.3))
    report_file.write_text(json.dumps(report, indent=2) + "\n")
    from mathutils.bvhtree import BVHTree

    bpy.context.view_layer.update()
    verts, polys = [], []
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.name.startswith("Galeria_lateral_"):
            base = len(verts)
            verts.extend(ob.matrix_world @ v.co for v in ob.data.vertices)
            polys.extend(tuple(base + i for i in poly.vertices) for poly in ob.data.polygons)
    galleries = BVHTree.FromPolygons(verts, polys)

    def balcony(side, u):
        for k in range(12):
            x = 34.7 - 0.28 * k
            loc, nrm, *_ = galleries.ray_cast(Vector((side * x, u, 15.7)), Vector((0, 0, -1)), 1.6)
            if loc is not None and nrm.z > 0.8 and 14.2 < loc.z < 15.55:
                return x, loc.z
        return None

    for side in (-1, 1):
        for sector in range(8):
            u0 = -105 + 21.5 * sector
            c0 = 0 if sector == 0 else 3 + 48 * sector
            c1 = 3 + 48 * (sector + 1) + (2 if sector == 7 else 0)
            mesh, count = falesia.malha(f"Rocha_viva_{side}_{sector}", m, side, False, c0, c1)
            inst(f"Escarpa_exposta_{side}_{sector}", mesh, cols["casca"])
            foot = Pedras()
            paredao.pe(foot, u0, u0 + 21.5, side, avoid)
            paredao.entulho_do_balcao(foot, u0, u0 + 21.5, side, balcony)
            for x, y, top, radius in pedestals.get((side, sector), []):
                paredao.pedestal(foot, x, y, top, radius, rnd)
            bpy.data.objects[f"Estrato_{side}_{sector:02}"].data = foot.mesh(f"Pe_de_escarpa_{side}_{sector}", m)
            old = bpy.data.objects[f"Frente_de_falha_{side}_{sector}"]
            bpy.data.objects.remove(old, do_unlink=True)
            print("PAREDAO", side, sector, count, len(foot.faces), flush=True)
    # Reuse the nodes that enclosed the old apse. All changes happen after prop seating.
    # O fundo vai em quatro malhas: cada uma tem o seu ladrilho de lightmap.
    for k in range(4):
        mesh, count = falesia.malha(f"Falha_mestra_da_abside_{k}", m, 0, True, 54 * k, 54 * (k + 1))
        if k == 0:
            bpy.data.objects["Fundo_da_abside"].data = mesh
        else:
            inst(f"Fundo_da_abside_{k}", mesh, cols["casca"])
        print("FUNDO", k, count, flush=True)
    # A parede da entrada, atrás do portal, com o mesmo maciço.
    last = len(falesia.grade(0, falesia.ENTRADA)["cols"]) - 1
    mesh, count = falesia.malha("Rocha_viva_da_entrada", m, 0, falesia.ENTRADA, 0, last)
    bpy.data.objects["Rocha_da_entrada"].data = mesh
    print("ENTRADA", count, flush=True)
    ribs = Pedras()
    talus = Pedras()
    rnd = random.Random(1859)

    def paint(target, chunks, shade, ground=None):
        for first, X, n in chunks:
            rgb = paredao.cor_rocha(X[:, 0] + 300, X[:, 2], np.zeros(len(X), "f") + 0.12, n.z, shade)
            if ground is not None:
                rgb = rgb * (0.55 + 0.45 * rv.passo(0.0, 0.5, X[:, 2] - ground))[:, None]
            target.cor.append((first, rgb))

    for side in (-1, 1):
        # Near the image, orthogonal quarry cuts are visible around undressed rock pillars.
        # Farther out the same layer remains as a detached flute, undercut at its heel.
        for j, (ux, y, z, width, depth, height, angle) in enumerate(
            [
                (12, 59, 10, 2.3, 2.8, 9, 0.04),
                (15.3, 57.4, 16, 2.1, 3.0, 14, 0.12),
                (21, 55.8, 10, 3, 3.3, 10, 0.31),
                (27, 57.0, 14, 3.4, 4, 14, 0.28),
                (32, 55, 11, 1.8, 3.1, 11, 0.21),
                (37, 53, 11.5, 3.3, 4.3, 12.3, 0.34),
            ]
        ):
            for q in range(2 if j % 3 else 3):
                at = (side * (ux + q * 1.2), y + q * 0.8, z + side * 0.92 * q)
                size = (width * (1 - 0.16 * q), depth, height * (1 - 0.18 * q))
                turn = (0.08, -side * angle, side * (0.12 + 0.03 * q))
                # Só o corte de lavra junto à imagem fica; as lascas soltas liam como portas.
                if j == 0:
                    polyhedron(ribs, at, size, turn, rnd, S)
                rv.lasca_planes(rnd)
        for j in range(22):
            u = rnd.uniform(13, 40)
            size = rnd.uniform(0.47, 2.75)
            ground = -0.87 - size * 0.17
            chunks = rv.poliedro(
                talus,
                (side * u, rnd.uniform(49.9, 57.4), -0.87 + size * 0.40),
                (size * 1.22, size * 0.86, size * 0.57),
                (0.14, rnd.uniform(-0.64, 0.63), rnd.uniform(-0.6, 0.63)),
                rv.seixo_planes(rnd, rnd.randint(5, 9)),
                R,
                max(0.26, min(0.46, 0.2 + 0.11 * size)) * paredao.DENSIDADE,
                keep=lambda n, c: n.z > -0.5,
                along=(1, 0, 0),
            )
            paint(talus, chunks, rnd.uniform(0.82, 1.04), ground)
    bpy.data.objects["Escarpa_da_abside"].data = ribs.mesh("Colunas_naturais_do_nicho", m)
    bpy.data.objects["Encaixe_talhado_do_trono"].data = talus.mesh("Blocos_da_lavra", m)
