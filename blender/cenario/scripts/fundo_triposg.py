"""Modelos abertos do TripoSG. O mesmo Mesh do Blender é partilhado por cada família."""

from pathlib import Path
import json, math, random
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pedraria import Pedras, inst, object_in

D = Path(__file__).resolve().parent.parent
MATERIAL = {
    "estatua_construtor": "pedra_talhada",
    "urnas": "ceramica",
    "velas": "pedra_talhada",
    "ossario": "pedra_talhada",
    "escombro": "rocha",
    "estalagmites": "rocha",
    "adorador_a": "pedra_talhada",
    "braseiro": "bronze",
}


def game_mesh(name, materials):
    with np.load(D / "triposg-leves" / (name + ".npz")) as data:
        positions = data["p"]
        faces = data["f"]
    mesh = bpy.data.meshes.new("TripoSG_" + name)
    mesh.from_pydata(positions.tolist(), [], faces.tolist())
    mesh.update()
    mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    main = MATERIAL[name]
    mesh.materials.append(materials[main])
    tri = positions[faces]
    center = tri.mean(axis=1)
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    axis = np.argmax(abs(normal), axis=1)
    # Dominant-plane projection in metres, continuous around chips on a given stone face.
    uv = np.zeros((len(faces), 3, 2), dtype=np.float32)
    for direction, (a, b) in enumerate([(1, 2), (0, 2), (0, 1)]):
        mask = axis == direction
        uv[mask] = tri[mask][:, :, [a, b]] / (2.4 if main in ("bronze", "ceramica") else 3.2)
    mesh.uv_layers.new(name="Pedra_metrica").uv.foreach_set("vector", uv.ravel())
    # Each triangle has an independent positive-area chart, with gutters at all four cell edges.
    # The affine chart preserves its aspect where space permits; the thinnest faces get a texel.
    sides = np.stack([np.linalg.norm(tri[:, (j + 1) % 3] - tri[:, j], axis=1) for j in range(3)], axis=1)
    longest = np.argmax(sides, axis=1)
    shift = (longest[:, None] + np.arange(3)[None, :]) % 3
    ordered = tri[np.arange(len(faces))[:, None], shift]
    a = ordered[:, 1] - ordered[:, 0]
    b = ordered[:, 2] - ordered[:, 0]
    aa = np.maximum(np.sum(a * a, axis=1), 1.0e-12)
    xx = np.clip(np.sum(a * b, axis=1) / aa, 0.001, 0.999)
    yy = np.clip(np.linalg.norm(np.cross(a, b), axis=1) / aa, 0.06, 1)
    atlas = np.zeros_like(uv)
    atlas[np.arange(len(faces)), shift[:, 1], 0] = 1
    atlas[np.arange(len(faces)), shift[:, 2], 0] = xx
    atlas[np.arange(len(faces)), shift[:, 2], 1] = yy
    width = math.ceil(math.sqrt(len(faces)))
    tile = np.arange(len(faces))
    atlas = ((0.07 + 0.86 * atlas) + np.stack((tile % width, tile // width), axis=1)[:, None, :]) / width
    mesh.uv_layers.new(name="Lightmap").uv.foreach_set("vector", np.asarray(atlas, dtype="f").ravel())
    mesh.uv_layers.active_index = 0
    mesh.uv_layers[0].active_render = True
    h = positions[:, 2] / max(positions[:, 2].max(), 0.01)
    color = np.ones((len(h), 4), dtype=np.float32)
    grain = np.sin(positions[:, 0] * 13 + positions[:, 1] * 7 + h * 4) * 0.047
    wear = 0.60 + 0.21 * h + grain
    tint = {
        "urnas": (1, 0.87, 0.74),
        "velas": (1, 0.91, 0.72),
        "ossario": (0.99, 0.90, 0.72),
        "braseiro": (1, 0.90, 0.70),
    }.get(name, (0.96, 0.97, 0.94))
    color[:, :3] = wear[:, None] * np.array(tint)
    attr = mesh.color_attributes.new(name="Minerais", type="BYTE_COLOR", domain="POINT")
    attr.data.foreach_set("color", color.ravel())
    if name in ("urnas", "braseiro", "ossario", "velas"):
        extra = "pedra_molhada" if name != "ossario" else "ceramica"
        mesh.materials.append(materials[extra])
        nh = center[:, 2] / positions[:, 2].max()
        ids = (nh < 0.17) if name != "braseiro" else ((nh > 0.88) & (normal[:, 2] > 0))
        mesh.polygons.foreach_set("material_index", ids.astype(np.int32))
    return mesh, positions


def surfaces(cols):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    cache = {}
    entries = []
    for k in ("casca", "altar", "nave", "colisao"):
        for ob in cols[k].objects:
            if ob.type != "MESH":
                continue
            gallery = ob.name.startswith("Galeria_lateral_")
            if k == "nave" and not gallery or k == "colisao" and not ob.name.startswith("Leito-colonly"):
                continue
            b = [ob.matrix_world @ Vector(q) for q in ob.bound_box]
            entries.append(
                (
                    min(v.x for v in b),
                    max(v.x for v in b),
                    min(v.y for v in b),
                    max(v.y for v in b),
                    gallery,
                    ob,
                )
            )

    def height(x, y, upper):
        best = -2
        for l, r, b, t, gal, ob in entries:
            if x < l or x > r or y < b or y > t or upper != gal:
                continue
            if ob.data not in cache:
                cache[ob.data] = BVHTree.FromObject(ob, dg)
            inv = ob.matrix_world.inverted()
            hit, n, _, _ = cache[ob.data].ray_cast(
                inv @ Vector((x, y, 15.02 if upper else 4.4)), Vector((0, 0, -1))
            )
            if hit is not None and n.z > 0.53:
                z = (ob.matrix_world @ hit).z
                if not upper or 14.30 < z < 15.02:
                    best = max(best, z)
        return best

    return height


def montar(data, cols, m):
    metrics = json.loads((D / "triposg-leves/medidas.json").read_text())
    rnd = random.Random(891)
    height = surfaces(cols)
    sources = {name: game_mesh(name, m) for name in metrics}
    root = object_in("FUNDO_TRIPOSG", None, cols["triposg"])
    plinths = Pedras()
    report = []
    occupied = []
    # Upper groups sit on the ambulatory; lower groups collect on the bank and on either side of the throne.
    groups = [
        (-1, -83, True, ["urnas", "velas", "adorador_a"]),
        (1, -74, True, ["braseiro", "estatua_construtor"]),
        (-1, -59, True, ["adorador_a", "velas"]),
        (1, -46, True, ["urnas", "ossario", "velas"]),
        (-1, -31, True, ["braseiro", "adorador_a"]),
        (1, -18, True, ["estatua_construtor", "urnas"]),
        (-1, 13, True, ["ossario", "velas", "braseiro"]),
        (1, 29, True, ["adorador_a", "velas"]),
        (-1, 38, True, ["urnas", "estatua_construtor"]),
        (1, 3, True, ["braseiro", "adorador_a"]),
        (-1, -91, False, ["estalagmites", "escombro"]),
        (1, -82, False, ["escombro", "estalagmites"]),
        (-1, -51, False, ["escombro", "ossario"]),
        (1, -40, False, ["estalagmites", "escombro"]),
        (-1, -20, False, ["estalagmites", "escombro"]),
        (1, 8, False, ["escombro", "estalagmites"]),
        (-1, 34, False, ["escombro", "urnas"]),
        (1, 47, False, ["estalagmites", "ossario", "escombro"]),
        (-1, 52, False, ["estatua_construtor", "adorador_a", "velas"]),
        (1, 55, False, ["urnas", "braseiro"]),
    ]
    # Reserve real transformed H3.5 bounds and the thickness of each low offering shelf.
    bpy.context.view_layer.update()
    reserved = []
    for marker in data["pecas"]:
        instance = bpy.data.objects.get("Tripo_" + marker["encaixe"][5:])
        if not instance or not instance.instance_collection:
            continue
        corners = [
            instance.matrix_world @ child.matrix_world @ Vector(v)
            for child in instance.instance_collection.all_objects
            if child.type == "MESH"
            for v in child.bound_box
        ]
        if corners:
            reserved.append(
                (
                    min(v.x for v in corners),
                    max(v.x for v in corners),
                    min(v.y for v in corners),
                    max(v.y for v in corners),
                    min(v.z for v in corners),
                    max(v.z for v in corners),
                )
            )
    for group, (side, yy, upper, kinds) in enumerate(groups):
        for j, name in enumerate(kinds):
            mesh, pts = sources[name]
            scale = 1 if not any(r["peca"] == name for r in report) else rnd.uniform(0.86, 1.16)
            radius = max(0.3, float(np.ptp(pts[:, :2], axis=0).max()) * scale * 0.44)
            y0 = yy + (j - (len(kinds) - 1) * 0.5) * (2.3 if upper else 3.65)
            x0 = side * (32.0 if upper else rnd.uniform(26.5, 30.6))
            if yy > 42:
                x0 = side * rnd.uniform(23.2, 29.1)
            z = -2
            for attempt in range(360):
                spread = 1.0 if attempt < 90 else 2.8
                dx = rnd.uniform(-0.5, 0.65) if upper else rnd.uniform(-3.1, 3.1)
                x = x0 + (0 if attempt == 0 else dx * spread)
                y = y0 + (0 if attempt == 0 else rnd.uniform(-3.0, 3.0) * spread)
                if not upper and math.hypot(x, y) < 23.8 + radius:
                    continue
                z = height(x, y, upper)
                if upper and z < 14.3:
                    continue
                if any(
                    abs(oz - z) < 2.4 and (ox - x) ** 2 + (oy - y) ** 2 < (radius + rr) ** 2
                    for ox, oy, oz, rr in occupied
                ):
                    continue
                if any(
                    low < max(z + 2.4, 0.4)
                    and high > z - 1.2
                    and max(left - x, 0, x - right) ** 2 + max(front - y, 0, y - back) ** 2
                    < (radius + 0.55) ** 2
                    for left, right, front, back, low, high in reserved
                ):
                    continue
                if not upper and z < -0.72 and metrics[name]["altura_m"] < 2 and attempt < 65:
                    continue
                break
            else:
                raise ValueError(f"Sem assento de fundo para {name} no grupo {group}")
            if not upper and z < -0.70 and name not in ("escombro", "estalagmites"):
                z = -0.25 + rnd.uniform(0, 0.30)
                rad = radius + 0.40
                outline = [
                    (x + rad * math.cos(k * math.tau / 8), y + rad * 0.81 * math.sin(k * math.tau / 8))
                    for k in range(8)
                ]
                plinths.solid(outline, -1.58, z, "pedra_molhada", 0.105)
            if not upper and z < -1.55:
                z = -1.50
            embed = (0.025 if upper else 0.08) * scale
            if name == "estatua_construtor":
                embed = 0.18 * scale
            yaw = (
                side * math.pi * 0.5 + rnd.uniform(-0.17, 0.17)
                if name == "estatua_construtor"
                else rnd.uniform(-math.pi, math.pi)
            )
            if name == "escombro":
                yaw = math.pi * 0.5 + rnd.uniform(-0.54, 0.54)
            ob = inst(
                f"Fundo_TripoSG_{name}_{group:02}_{j}",
                mesh,
                cols["triposg"],
                (x, y, z - embed),
                yaw,
                (scale,) * 3,
            )
            ob.parent = root
            ob["modelo"] = "TripoSG"
            ob["altura_ficha_m"] = metrics[name]["altura_m"]
            occupied.append((x, y, z, radius))
            report.append(
                dict(
                    peca=name,
                    grupo=group,
                    objeto=ob.name,
                    escala=round(scale, 4),
                    assento=round(z, 3),
                    embutido_m=round(embed, 3),
                    tipo="galeria" if upper else "margem",
                )
            )
    if plinths.faces:
        inst("Ofertorios_da_margem", plinths.mesh("Apoio_dos_ofertorios", m), cols["casca"])
    (D / "triposg-leves/implantacao.json").write_text(json.dumps(report, indent=2) + "\n")
