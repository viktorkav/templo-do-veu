"""Construção por perfis. Cada superfície recebe um desdobramento métrico e uma ilha própria no atlas de luz."""

import math, random
from mathutils import Vector, noise
import bpy
from math import sin, cos, pi, tau
from collections import defaultdict

rng = random.Random(61031)
# Faces com UV de textura autorada, por malha: acabamento.metric_uv não as reprojeta.
UV_AUTORADA = {}


def n3(x, y, z):
    return noise.noise_vector(Vector((x, y, z)), noise_basis="PERLIN_ORIGINAL").x


def unit(v):
    return Vector(v).normalized()


def xyz(v):
    return tuple(float(i) for i in v)


def collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def object_in(name, data, col):
    o = bpy.data.objects.new(name, data)
    col.objects.link(o)
    return o


class Pedras:
    def __init__(self):
        self.tint = {}
        self.pigment = {}
        self.verts = []
        self.faces = []
        self.mats = []
        self.smooth = []
        self.uv = []
        self.chart = []
        self.chart_dims = []
        self.authored_uv = {}
        self.cor = []

    def surface(self, verts, faces, uvs, mat, smooth=False):
        if not faces:
            return
        offset = len(self.verts)
        self.verts.extend(verts)
        us = [p[0] for u in uvs for p in u]
        vs = [p[1] for u in uvs for p in u]
        minx, miny = min(us), min(vs)
        w = max(us) - minx
        h = max(vs) - miny
        c = len(self.chart_dims)
        self.chart_dims.append((minx, miny, max(w, 0.001), max(h, 0.001)))
        for f, uv in zip(faces, uvs):
            self.faces.append(tuple(i + offset for i in f))
            self.uv.append(uv)
            self.chart.append(c)
            self.mats.append(mat)
            self.smooth.append(smooth)

    def face(self, pts, mat):
        # Planar projection in the face plane. The first non-collinear edge defines the second axis.
        pts = [Vector(p) for p in pts]
        u = unit(pts[1] - pts[0])
        normal = Vector((0, 0, 0))
        for p in pts[2:]:
            normal = u.cross(p - pts[0])
            if normal.length > 1e-7:
                break
        if normal.length < 1e-7:
            return
        v = normal.normalized().cross(u)
        self.surface(
            pts,
            [tuple(range(len(pts)))],
            [[((p - pts[0]).dot(u), (p - pts[0]).dot(v)) for p in pts]],
            mat,
        )

    def grid(self, rows, mat, smooth=False, reverse=False):
        rows = [[Vector(p) for p in row] for row in rows]
        nr = len(rows)
        nc = len(rows[0])
        ux = [0]
        vy = [0]
        for j in range(1, nc):
            ux.append(ux[-1] + sum((row[j] - row[j - 1]).length for row in rows) / nr)
        for k in range(1, nr):
            vy.append(vy[-1] + sum((a - b).length for a, b in zip(rows[k], rows[k - 1])) / nc)
        faces = []
        uvs = []
        for i in range(nr - 1):
            for j in range(nc - 1):
                pairs = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
                if reverse:
                    pairs.reverse()
                faces.append(tuple(k * nc + l for k, l in pairs))
                uvs.append([(ux[l], vy[k]) for k, l in pairs])
        self.surface([p for row in rows for p in row], faces, uvs, mat, smooth)

    def solid(self, foot, base, top, mat, bevel=0.04):
        """Convex footprint, CCW seen from above; bevels and slightly uneven top accepted."""
        start = len(self.verts)
        xy = [Vector((x, y)) for x, y in foot]
        if sum(a.x * b.y - a.y * b.x for a, b in zip(xy, xy[1:] + xy[:1])) < 0:
            xy.reverse()
        center = sum(xy, Vector((0, 0))) / len(xy)
        zz = top if isinstance(top, (list, tuple)) else [top] * len(xy)
        rings = []
        for z, inset in [(base, bevel * 0.35), (base + bevel * 0.45, 0), (None, 0), ("top", bevel)]:
            row = []
            for i, p in enumerate(xy):
                q = p + (center - p).normalized() * inset
                v = zz[i] if z == "top" else zz[i] - bevel if z is None else z
                row.append((q.x, q.y, v))
            rings.append(row + [row[0]])
        self.grid(rings, mat)
        self.face(rings[-1][:-1], mat)
        self.face(list(reversed(rings[0][:-1])), mat)
        weather = 0.84 + 0.16 * sin(center.x * 33.13 + center.y * 11.85)
        for i in range(start, len(self.verts)):
            self.tint[i] = weather

    def box(self, x, y, z, w, d, h, mat, bevel=0.045):
        self.solid(
            [
                (x - w / 2, y - d / 2),
                (x + w / 2, y - d / 2),
                (x + w / 2, y + d / 2),
                (x - w / 2, y + d / 2),
            ],
            z,
            z + h,
            mat,
            min(bevel, h * 0.3, min(w, d) * 0.25),
        )

    def lathe(
        self, x, y, profile, mat, ns=24, flutes=0, amp=0.035, phase=0, scale_y=1, smooth=False, caps=True
    ):
        rows = []
        for item in profile:
            z, r = item[:2]
            sy = item[2] if len(item) > 2 else scale_y
            row = []
            for i in range(ns):
                t = tau * i / ns + phase
                radius = r * (1 + (amp * cos(t * flutes) if flutes else 0))
                row.append((x + radius * cos(t), y + radius * sin(t) * sy, z))
            rows.append(row + [row[0]])
        self.grid(rows, mat, smooth)
        if caps:
            self.face(list(reversed(rows[0][:-1])), mat)
            self.face(rows[-1][:-1], mat)

    def tube(self, path, radii, mat, ns=8, smooth=False):
        pts = [Vector(p) for p in path]
        if isinstance(radii, (float, int)):
            radii = [radii] * len(pts)
        rows = []
        previous = None
        basis = None
        for i, (p, r) in enumerate(zip(pts, radii)):
            t = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(0, i - 1)])
            if previous is None:
                basis = t.cross(Vector((0, 0, 1) if abs(t.z) < 0.85 else (0, 1, 0))).normalized()
            else:
                basis = previous.rotation_difference(t) @ basis
            previous = t
            side = t.cross(basis).normalized()
            row = [xyz(p + r * (cos(tau * j / ns) * basis + sin(tau * j / ns) * side)) for j in range(ns)]
            rows.append(row + [row[0]])
        self.grid(rows, mat, smooth)
        self.face(list(reversed(rows[0][:-1])), mat)
        self.face(rows[-1][:-1], mat)

    def blob(self, center, scale, mat, seed, ns=12, nz=8, rough=0.18):
        x, y, z = center
        a, b, c = scale
        rows = []
        for k in range(nz + 1):
            lat = -pi / 2 + 0.035 + (pi - 0.07) * k / nz
            row = []
            for j in range(ns):
                ang = tau * j / ns
                dx = cos(lat) * cos(ang)
                dy = cos(lat) * sin(ang)
                dz = sin(lat)
                r = (
                    1
                    + rough * n3(dx * 2.8 + seed, dy * 2.8, dz * 2.8)
                    + 0.035 * cos(ang * 5 + lat * 6) * cos(lat)
                )
                row.append((x + a * dx * r + 0.12 * a * dz, y + b * dy * r, z + c * dz * r))
            rows.append(row + [row[0]])
        self.grid(rows, mat, smooth=mat == "rocha")
        # The irregular poles can tip sideways. Close them with individual triangular UV islands.
        for ring in (rows[-1][:-1], list(reversed(rows[0][:-1]))):
            pole = sum((Vector(q) for q in ring), Vector((0, 0, 0))) / len(ring)
            for i in range(len(ring)):
                self.face([pole, ring[i], ring[(i + 1) % len(ring)]], mat)

    def mesh(self, name, mats, colors=True):
        mesh = bpy.data.meshes.new(name)
        UV_AUTORADA[mesh.name] = set(self.authored_uv)
        mesh.from_pydata(self.verts, [], self.faces)
        mesh.update()
        used = list(dict.fromkeys(self.mats))
        for m in used:
            mesh.materials.append(mats[m])
        mesh.polygons.foreach_set("material_index", [used.index(m) for m in self.mats])
        mesh.polygons.foreach_set("use_smooth", self.smooth)
        tile = mesh.uv_layers.new(name="Pedra_4m")
        light = mesh.uv_layers.new(name="Lightmap")
        # Shelf-pack charts with a real gutter. Extremely slender profiles retain at least two texels.
        area = sum(w * h for _, _, w, h in self.chart_dims)
        norm = max(math.sqrt(area), 0.01)
        gutter = 0.002
        sizes = [
            (max(w / norm, 0.004) + 2 * gutter, max(h / norm, 0.004) + 2 * gutter)
            for _, _, w, h in self.chart_dims
        ]
        order = sorted(range(len(sizes)), key=lambda i: -sizes[i][1])
        total_w = max(max(w for w, h in sizes), 1.16 * math.sqrt(sum(w * h for w, h in sizes)))
        x = y = row = 0
        loc = [None] * len(sizes)
        for i in order:
            w, h = sizes[i]
            if x and x + w > total_w:
                y += row
                x = row = 0
            loc[i] = (x + gutter, y + gutter)
            x += w
            row = max(row, h)
        extent = max(total_w, y + row)
        from array import array

        a = array("f")
        b = array("f")
        for face_no, (uv, i, material) in enumerate(zip(self.uv, self.chart, self.mats)):
            u0, v0, w, h = self.chart_dims[i]
            lx, ly = loc[i]
            sw, sh = sizes[i]
            # Different charts begin at different texels; tile density remains in meters.
            off = (i * 0.61803399) % 1
            authored = self.authored_uv.get(face_no)
            for corner, (u, v) in enumerate(uv):
                if authored:
                    a.extend(authored[corner])
                else:
                    a.extend((u, v) if material == "friso" else (u / 4 + off, v / 4 + off * 0.37))
                b.extend(
                    (
                        (lx + (u - u0) / w * (sw - 2 * gutter)) / extent,
                        (ly + (v - v0) / h * (sh - 2 * gutter)) / extent,
                    )
                )
        tile.uv.foreach_set("vector", a)
        light.uv.foreach_set("vector", b)
        mesh.uv_layers.active_index = 0
        tile.active_render = True
        if colors:
            color = mesh.color_attributes.new(name="Minerais", type="BYTE_COLOR", domain="POINT")
            vals = array("f")
            for i, (x, y, z) in enumerate(self.verts):
                v = n3(x * 0.23 + 12, y * 0.23, z * 0.21)
                v2 = n3(x * 0.073, y * 0.073 + 4, z * 0.09)
                damp = max(0, min(1, (1.1 - z) * 0.65))
                patina = max(0, v2 + 0.18)
                f = max(0.23, min(0.98, 0.75 + 0.23 * v + 0.17 * v2 - 0.17 * damp))
                f *= self.tint.get(i, 1)
                # Carbon rises in local plumes. Capillary stains carry the green of copper.
                angle = math.atan2(y, x)
                if name.startswith(("Pilar_assentado", "Tabernaculo_embutido")):
                    soot = (
                        max(0, 1 - abs(z - 5.6) / 5.5) * max(0, sin(angle * 3.0 + z * 0.21 + v * 0.34)) ** 3
                    )
                    f *= 1.0 - 0.46 * soot
                if name.startswith(("Galeria_da_descida", "Abobada_baixa")):
                    f *= 1 - 0.57 * max(0, 1 - min(abs(y + 121.7), abs(y + 106.4)) / 3.0)
                if name.startswith(("Abobada_de_pedra", "Retabulo_do_deus", "Clerestorio_de", "Abobada_sobre_galeria",
                                    "Arco_formeiro", "Velas_de_pedra", "Fratura_do_nascimento")):
                    # Escorridos escuros de cima a baixo e manchas largas de umidade na cantaria alta.
                    run = n3(x * 0.8 + 5, y * 0.8, z * 0.05)
                    f *= 1 - 0.46 * max(0.0, min(1.0, run * 1.7 - 0.08))
                    f *= 0.86 + 0.16 * n3(x * 0.3, y * 0.3, z * 0.3)
                if name.startswith("Tribuna"):
                    f *= 0.87 - 0.09 * max(0, v)
                if -0.86 < z < -0.40:
                    f *= 0.9 + max(0, 1 - abs(z + 0.64) / 0.20) * (0.15 + 0.27 * max(0, v2))
                pigment = self.pigment.get(i, (1, 1, 1))
                vals.extend(
                    (
                        f * (1 - 0.14 * patina) * pigment[0],
                        f * (0.96 + 0.035 * patina) * pigment[1],
                        f * 0.92 * pigment[2],
                        1,
                    )
                )
            if self.cor:
                # Cor autorada por vértice (rocha_viva): oclusão, escorridos e umidade já resolvidos.
                import numpy as np

                table = np.frombuffer(vals, dtype="f").reshape(-1, 4).copy()
                for first, rgb in self.cor:
                    table[first : first + len(rgb), :3] = rgb
                vals = table.ravel()
            color.data.foreach_set("color", vals)
        return mesh


def inst(name, mesh, col, loc=(0, 0, 0), rot=0, scale=(1, 1, 1)):
    o = object_in(name, mesh, col)
    o.location = loc
    o.rotation_euler.z = rot
    o.scale = scale
    return o


def pointed(a, b, rise, n=22):
    a, b = Vector(a), Vector(b)
    return [
        xyz(
            a.lerp(b, i / n)
            + Vector(
                (
                    0,
                    0,
                    rise
                    * math.sin(pi * (i / n if i / n <= 0.5 else 1 - i / n)) ** 0.57
                    * (1 - 0.23 * (1 - abs(2 * i / n - 1)))
                    / 0.77,
                )
            )
        )
        for i in range(n + 1)
    ]
