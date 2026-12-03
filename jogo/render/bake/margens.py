"""Bake submerged depth, distance to the nearest stone surface and the height of the stone above the water for the water shader."""
import hashlib
import json
import struct
import zlib
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root = Path(__file__).resolve().parents[2]
source = root / "assets/cenario/templo.glb"
stamp = hashlib.md5(source.read_bytes()).hexdigest()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source), import_pack_images=False)
objects = [o for o in bpy.context.scene.objects if o.type == "MESH"]
pool = next(o for o in objects if o.name.lower() == "agua")
surface = (pool.matrix_world @ Vector(pool.bound_box[0])).z
vertices = []
faces = []
for obj in objects:
    if obj == pool or "colonly" in obj.name.lower():
        continue
    z = [(obj.matrix_world @ Vector(v)).z for v in obj.bound_box]
    if min(z) > surface + 1.8 or max(z) < surface - 5:
        continue
    mesh = obj.data
    mesh.calc_loop_triangles()
    xyz = np.empty(len(mesh.vertices) * 3, np.float32)
    tri = np.empty(len(mesh.loop_triangles) * 3, np.int32)
    mesh.vertices.foreach_get("co", xyz)
    mesh.loop_triangles.foreach_get("vertices", tri)
    matrix = np.asarray(obj.matrix_world)
    faces.extend((tri.reshape(-1, 3) + len(vertices)).tolist())
    vertices.extend((xyz.reshape(-1, 3) @ matrix[:3,:3].T + matrix[:3,3]).tolist())
tree = BVHTree.FromPolygons(vertices, faces, all_triangles=True)
size = (256, 512)
bounds = (-46., -78., 92., 216.)  # Godot xz
pixels = bytearray()
for row in range(size[1]):
    pixels.append(0)  # PNG None filter
    z = bounds[1] + (row+.5)*bounds[3]/size[1]
    for col in range(size[0]):
        x = bounds[0] + (col+.5)*bounds[2]/size[0]
        at = Vector((x,-z,surface))
        near = tree.find_nearest(at, 1.8)[3]
        bed = tree.ray_cast(at+Vector((0,0,.12)), Vector((0,0,-1)), 5.)[0]
        depth = max(0., surface-bed.z) if bed is not None else 5.
        # Blue: how far the stone stands above the water here, up to 4 m. The water shader
        # marches its mirror ray over it to reflect kerbs, banks and plinths.
        # Cast from four metres up: a pillar or a cliff that starts above it has its own reflection.
        top = tree.ray_cast(Vector((x,-z,surface+4.)), Vector((0,0,-1)), 4.)[0]
        height = max(0., top.z-surface) if top is not None else 0.
        pixels.extend((round(255*(1.-min(1.,near/1.8))) if near is not None else 0,
                       round(255*min(1.,depth/3.)), round(255*min(1.,height/4.))))
def chunk(tag, payload):
    return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag+payload))
header = struct.pack(">IIBBBBB", *size, 8, 2, 0, 0, 0)
out = root / "render/texturas"
(out/"margens.png").write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",header)+chunk(b"IDAT",zlib.compress(pixels,9))+chunk(b"IEND",b""))
(out/"margens.json").write_text(json.dumps({"source_md5":stamp,"bounds_xz":bounds,"water_y":surface}))
print("Margens", size, "nível", surface, "fonte", stamp)
