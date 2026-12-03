"""blender -b templo.blend --python-exit-code 1 -P conferir_blend.py"""

from pathlib import Path
from collections import Counter
import json, math, os, sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

D = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(D / "scripts"))
from pecas import altura_do_piso

assets = Path(os.environ.get("TEMPLO_JOGO", D.parents[1] / "jogo")) / "assets"
markers = json.loads((assets / "cenario/marcadores.json").read_text())
sources = {f.stem for f in (assets / "props").glob("*.glb")}
target = bpy.data.collections["PECAS_TRIPO"]
cols = {
    key: next(c for c in bpy.data.collections if c.name.startswith(prefix))
    for key, prefix in [("entrada", "02 ·"), ("piso", "04 ·"), ("altar", "05 ·"), ("casca", "01 ·")]
}
probe = altura_do_piso(cols)
shelf_probe = altura_do_piso(cols, excluir=("Calcario_da_margem_",))
embedded = {}
locations = Counter()
supports = {}
missing = set()
bounds = {}
mounts = {}
mount_samples = {}
interfaces = {"capitel": "Pilar_", "incensario": "Corrente_do_turibulo_", "relevo": "Nicho_de_procissao_"}
targets = {kind: [] for kind in interfaces}
for kind, prefix in interfaces.items():
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or not obj.name.startswith(prefix):
            continue
        box = [obj.matrix_world @ Vector(v) for v in obj.bound_box]
        targets[kind].append((obj, sum(box, Vector()) / len(box)))
tree_cache = {}
deps = bpy.context.evaluated_depsgraph_get()
for marker in markers["pecas"]:
    name = marker["nome"]
    label = marker["encaixe"]
    o = target.objects.get("Tripo_" + label[5:])
    if name not in sources:
        missing.add(name)
        assert o is None
        continue
    assert o and o.instance_type == "COLLECTION" and o.instance_collection.library
    lib = Path(bpy.path.abspath(o.instance_collection.library.filepath))
    assert lib.exists() and lib.stem == name
    assert not bpy.data.objects.get("Estudo_" + label[5:])
    x, z, gz = marker["position"]
    assert (o.location - Vector((x, -gz, z))).length < 0.0001
    sx, sz, sy = marker["scale"]
    assert (o.scale - Vector((sx, sy, sz))).length < 0.00001
    assert abs(math.remainder(o.rotation_euler.z - marker["yaw"], math.tau)) < 0.00001
    locations[name] += 1
    if name in targets:
        target_obj, _ = min(targets[name], key=lambda pair: (pair[1].xy - o.location.xy).length)
        if target_obj.data not in tree_cache:
            tree_cache[target_obj.data] = BVHTree.FromObject(target_obj, deps)
        if name not in mount_samples:
            vs = [
                child.matrix_world @ v.co
                for child in o.instance_collection.all_objects
                if child.type == "MESH"
                for v in child.data.vertices
            ]
            if name == "incensario":
                hi = max(v.z for v in vs)
                vs = [v for v in vs if v.z >= hi - 0.035]
            mount_samples[name] = vs[:: max(1, len(vs) // 1600)]
        relative = target_obj.matrix_world.inverted() @ o.matrix_world
        tree = tree_cache[target_obj.data]
        nearest = min(tree.find_nearest(relative @ v)[3] for v in mount_samples[name])
        mounts[label] = round(100 * nearest, 3)
        continue
    if name not in bounds:
        vs = [
            child.matrix_world @ v.co
            for child in o.instance_collection.all_objects
            if child.type == "MESH"
            for v in child.data.vertices
        ]
        low = min(v.z for v in vs)
        contacts = [v for v in vs if v.z < low + 0.015]
        bounds[name] = contacts[:: max(1, len(contacts) // 13)]
    distances = []
    shell_depths = []
    for local in bounds[name]:
        p = o.matrix_world @ local
        headroom = 2.3 if name in {"escombro", "estalagmites", "ossario"} else 0.35
        surface = probe(p.x, p.y, z, headroom)
        if name == "estalagmites":
            if surface is not None:
                shell_depths.append(surface - p.z)
            # Verify two different physical interfaces: the unshifted load-bearing bed
            # and the partial encasement created by the new calcite on its edges.
            surface = shelf_probe(p.x, p.y, z, headroom)
        if surface is not None:
            distances.append(p.z - surface)
    if shell_depths:
        embedded[label] = round(max(shell_depths) * 100, 2)
    if distances:
        supports[label] = {
            "min_cm": round(100 * min(distances), 2),
            "median_cm": round(100 * sorted(distances)[len(distances) // 2], 2),
            "probes": len(distances),
        }
    else:
        supports[label] = {"probes": 0}
unseated = [tag for tag, d in supports.items() if not d["probes"] or d["min_cm"] > 3.0]
assert all(bpy.data.objects.get("CAM_" + p["nome"]) for p in markers["poses_critico"])
print("PECAS NATIVAS", dict(locations), "PENDENTES", sorted(missing), "SEM CONTATO", unseated, flush=True)
(D / "scratch/validacao-encaixes.json").write_text(
    json.dumps(
        {
            "instancias": dict(locations),
            "ausentes": sorted(missing),
            "sem_contato": unseated,
            "calcita_sobre_borda_cm": embedded,
            "apoios": supports,
            "encaixes_arquitetonicos_cm": mounts,
        },
        ensure_ascii=False,
        indent=2,
    )
    + "\n"
)
buried = [tag for tag, d in supports.items() if d.get("min_cm", 0) < -5.0 or abs(d.get("median_cm", 0)) > 3.0]
assert len(embedded) == 14 and min(embedded.values()) > 5.0, embedded
assert not unseated
assert not buried, buried
assert max(mounts.values(), default=0) < 6.0, mounts

# Probe the rendered surface as well as the independent Godot physics disc. At every
# design radius, a ray must meet bed or flag within two centimetres of the walking plane.
arena_bvhs = [
    (o.name, BVHTree.FromObject(o, deps))
    for o in cols["piso"].objects
    if o.name == "Fundacao_da_arena" or o.name.startswith("Arena_pavimento_")
]
bed_hits = 0
height_range = []
for ri in (0.67, 1.57, 2.60, 3.71, 4.97, 5.34, 8.6, 9.71, 11.23, 13.51, 15.76, 16.94, 18.45, 21.79, 22.18):
    for j in range(192):
        a = (j + 0.312) * math.tau / 192
        radius = ri + 0.018 * math.sin(j * 1.21)
        origin = Vector((math.cos(a) * radius, math.sin(a) * radius, 0.2))
        hits = []
        for label, tree in arena_bvhs:
            loc, *_ = tree.ray_cast(origin, Vector((0, 0, -1)))
            if loc is not None:
                hits.append((loc.z, label))
        assert hits, (ri, j)
        z, label = max(hits)
        assert -0.020 <= z <= 0.024, (ri, j, z)
        height_range.append(z)
        bed_hits += int(label == "Fundacao_da_arena")
assert bed_hits > 100
print(
    "JUNTAS_VISUAIS raios=%d argamassa=%d min_mm=%.2f max_mm=%.2f"
    % (len(height_range), bed_hits, 1000 * min(height_range), 1000 * max(height_range))
)


# Repaired and missing flags on the processional way must reveal a continuous mortar bed.
via_samples=[]
for ob in cols["piso"].objects:
    if not ob.name.startswith("Via_processional_"):
        continue
    # Gravel on the verge is a separate surface. Cast against the flags and the
    # mortar underneath it, so every probe measures the walkable masonry.
    polys=[tuple(face.vertices) for face in ob.data.polygons
           if ob.data.materials[face.material_index].name == "M_piso_arena"]
    tree=BVHTree.FromPolygons([v.co.copy() for v in ob.data.vertices],polys)
    for ix in range(17):
        for iy in range(29):
            x=-3.62+ix*.451; y=-4.34+iy*.31
            hit,*_=tree.ray_cast(Vector((x,y,.16)),Vector((0,0,-1)))
            assert hit is not None and -.033 <= hit.z <= .021,(ob.name,x,y,hit)
            via_samples.append(hit.z)
print("VIA_VISUAL raios=%d min_mm=%.2f max_mm=%.2f"%(len(via_samples),min(via_samples)*1000,max(via_samples)*1000))
