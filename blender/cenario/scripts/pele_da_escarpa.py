"""Mesorrelevo fotogramétrico sobre os planos de fratura, com UVs contínuas e silhueta lascada."""

from functools import lru_cache
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector


@lru_cache(maxsize=1)
def heights():
    file = Path(__file__).resolve().parents[1] / "fontes-pbr/rock_face_03_Displacement.jpg"
    image = bpy.data.images.load(str(file))
    image.colorspace_settings.name = "Non-Color"
    image.scale(256, 256)
    pixels = np.empty(256 * 256 * 4, "f")
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    return pixels.reshape(256, 256, 4)[:, :, 0]


def texture_uv(q, side, rear):
    u = q.x if rear else side * q.y
    d = q.y if rear else side * q.x
    # A slight oblique projection lets the same bed wrap onto small cleavage returns.
    return ((u + 0.28 * d) / 8.6, (q.z - 0.19 * u + 0.17 * d) / 8.6)


def carve(p, pts, facing, side, rear, mat, target=2.02):
    a, b, c = pts
    if (b - a).cross(c - a).dot(facing) < 0:
        b, c = c, b
    axis = (b - a).normalized()
    n = axis.cross(c - a)
    if n.length < 1e-6:
        return
    axis_v = n.normalized().cross(axis)
    verts = []
    uvs = []
    albedo_uv = []
    faces = []
    indices = {}
    scan = heights()

    def vertex(q):
        sig = tuple(q)
        if sig in indices:
            return indices[sig]
        idx = len(verts)
        indices[sig] = idx
        u, v = texture_uv(q, side, rear)
        h = float(scan[int(v * 256) % 256, int(u * 256) % 256]) - 0.49
        # Displace in a common direction at shared edges, independent of the local shading normal.
        carved = q + Vector((0, -1, 0.26) if rear else (-side, 0, 0.26)) * (1.47 * h)
        verts.append(carved)
        uvs.append(((q - a).dot(axis), (q - a).dot(axis_v)))
        albedo_uv.append((u, v))
        return idx

    def chop(a0, b0, c0):
        ab = (a0 - b0).length_squared
        bc = (b0 - c0).length_squared
        ca = (c0 - a0).length_squared
        if max(ab, bc, ca) <= target * target:
            faces.append((vertex(a0), vertex(b0), vertex(c0)))
            return
        if bc > ab and bc >= ca:
            a0, b0, c0 = b0, c0, a0
        elif ca > ab:
            a0, b0, c0 = c0, a0, b0
        mid = (a0 + b0) * 0.5
        chop(a0, mid, c0)
        chop(mid, b0, c0)

    chop(a, b, c)
    first = len(p.faces)
    p.surface(verts, faces, [[uvs[j] for j in face] for face in faces], mat, True)
    for i, face in enumerate(faces):
        p.authored_uv[first + i] = [albedo_uv[j] for j in face]
