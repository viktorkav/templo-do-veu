"""python3 conferir.py. Verifica imagens, encaixes, UV2 por triângulo e orçamento do GLB."""

from pathlib import Path
from collections import Counter, defaultdict
import json, struct, math, os

R = Path(__file__).resolve().parents[3]
assets = Path(os.environ.get("TEMPLO_JOGO", R / "jogo")) / "assets/cenario"
with (assets / "templo.glb").open("rb") as f:
    magic, version, total = struct.unpack("<4sII", f.read(12))
    assert magic == b"glTF" and version == 2
    size, kind = struct.unpack("<I4s", f.read(8))
    doc = json.loads(f.read(size))
    size, kind = struct.unpack("<I4s", f.read(8))
    buf = f.read(size)
markers = json.loads((assets / "marcadores.json").read_text())


def values(i):
    a = doc["accessors"][i]
    bv = doc["bufferViews"][a["bufferView"]]
    start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    dim = {"VEC2": 2, "SCALAR": 1}[a["type"]]
    fmt = "<" + {5126: "f", 5123: "H", 5125: "I", 5121: "B"}[a["componentType"]] * dim
    size = struct.calcsize(fmt)
    stride = bv.get("byteStride", size)
    return [struct.unpack_from(fmt, buf, start + j * stride) for j in range(a["count"])]


def side(a, b, p):
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def overlaps(a, b):
    for src, dst in ((a, b), (b, a)):
        for i in range(3):
            if max(side(src[i], src[(i + 1) % 3], p) for p in dst) <= 1e-13:
                return False
    return True


count = []
invalid = []
uv_tris = 0
degenerate_uv = 0
for mesh in doc["meshes"]:
    seen = {}
    grid = defaultdict(list)
    mt = 0
    degenerate = 0
    for p in mesh["primitives"]:
        assert "TEXCOORD_1" in p["attributes"]
        uv = values(p["attributes"]["TEXCOORD_1"])
        assert all(-1e-6 <= i <= 1.000001 for pt in uv for i in pt)
        ix = [v[0] for v in values(p["indices"])]
        mt += len(ix) // 3
        for j in range(0, len(ix), 3):
            t = tuple(uv[ix[j + k]] for k in range(3))
            area = side(*t)
            if abs(area) < 1e-13:
                degenerate += 1
                continue
            if area < 0:
                t = t[::-1]
            x, y = zip(*t)
            lo, hi, bottom, top = min(x), max(x), min(y), max(y)
            keys = [
                (a, b)
                for a in range(int(lo * 80), int(hi * 80) + 1)
                for b in range(int(bottom * 80), int(top * 80) + 1)
            ]
            nearby = {v for k in keys for v in grid[k]}
            for v in nearby:
                o, ox, ex, oy, ey = seen[v]
                if lo < ex and hi > ox and bottom < ey and top > oy and overlaps(t, o):
                    invalid.append((mesh["name"], len(seen), v))
            idx = len(seen)
            seen[idx] = (t, lo, hi, bottom, top)
            for k in keys:
                grid[k].append(idx)
    count.append(mt)
    uv_tris += len(seen)
    degenerate_uv += degenerate
    if degenerate:
        print("UV2 degeneradas", mesh["name"], degenerate)
nodes = doc["nodes"]
static = [n for n in nodes if "mesh" in n]
parts = [n for n in static if not n["name"].endswith("-colonly")]
phys = [n for n in static if n not in parts]
names = {n["name"] for n in nodes}
expected = {p["encaixe"] for p in markers["pecas"]}
assert {n for n in names if n.startswith("PECA_")} == expected
assert markers["props"] == markers["pecas"]
by_name = {n["name"]: n for n in nodes}
for p in markers["pecas"]:
    n = by_name[p["encaixe"]]
    assert max(abs(a - b) for a, b in zip(n.get("translation", [0, 0, 0]), p["position"])) < 0.00010, p
    assert max(abs(a - b) for a, b in zip(n.get("scale", [1, 1, 1]), p["scale"])) < 0.00010, p
    quaternion = n.get("rotation", [0, 0, 0, 1])
    assert (
        abs(abs(quaternion[1] * math.sin(p["yaw"] / 2) + quaternion[3] * math.cos(p["yaw"] / 2)) - 1)
        < 0.00002
    ), p
assert "agua" in names and "teto_nebulosa" in names and not any("Estudo_" in n for n in names)
assert len(markers["poses_critico"]) == 6 and len(markers["percurso_60s"]) >= 2
for im in doc["images"]:
    if im.get("uri"):
        data = (assets / im["uri"]).read_bytes()
    else:
        bv = doc["bufferViews"][im["bufferView"]]
        start = bv.get("byteOffset", 0)
        data = buf[start : start + bv["byteLength"]]
    # A rocha da caverna é o único material em 4K: cobre 10 m por repetição e vai até 60 m de altura.
    side = 4096 if Path(im.get("uri", "")).name.startswith("rocha_") else 2048
    assert data.startswith(b"\x89PNG") and struct.unpack_from(">II", data, 16) == (side, side), im
mats = [m["name"] for m in doc["materials"]]
assert all(m.startswith("M_") for m in mats)
assert len(doc["images"]) == 21
for mat in doc["materials"]:
    if mat["name"] not in ("M_nebulosa", "M_agua"):
        prm = mat["pbrMetallicRoughness"]
        assert (
            "baseColorTexture" in prm
            and "normalTexture" in mat
            and prm["metallicRoughnessTexture"]["index"] == mat["occlusionTexture"]["index"]
        )
ntri = sum(count[n["mesh"]] for n in parts)
print('TRIANGULOS', ntri)
assert ntri <= 1750000
sg_folder = R / "blender/cenario/triposg-leves"
sg_metrics = json.loads((sg_folder / "medidas.json").read_text())
positions = json.loads((sg_folder / "implantacao.json").read_text())
group = by_name["FUNDO_TRIPOSG"]
children = [nodes[j] for j in group["children"]]
assert {n["name"] for n in children} == {p["objeto"] for p in positions}
assert len({n["mesh"] for n in children}) == len(sg_metrics) == 8
for pos in positions:
    measured = count[by_name[pos["objeto"]]["mesh"]]
    assert measured == sg_metrics[pos["peca"]]["reduzida"] and measured <= 6000, (pos, measured)
report = {
    "instancias_triposg": len(children),
    "triangulos_triposg_instanciados": sum(count[n["mesh"]] for n in children),
    "triangulos_visuais": ntri,
    "triangulos_colisao": sum(count[n["mesh"]] for n in phys),
    "total_com_instancias": sum(count[n["mesh"]] for n in static),
    "malhas_unicas": len(count),
    "objetos_visuais": len(parts),
    "objetos_colisao": len(phys),
    "encaixes": len(expected),
    "fogos": len(markers["fogos"]),
    "materiais": mats,
    "mapas": len(doc["images"]),
    "bytes_glb": total,
    "triangulos_uv_verificados_em_malhas_unicas": uv_tris,
    "sobreposicoes_uv2": len(invalid),
    "triangulos_uv2_degenerados": degenerate_uv,
}
print(json.dumps(report, indent=2))
print("sobreposições por malha", Counter(item[0] for item in invalid))
assert not invalid and not degenerate_uv
