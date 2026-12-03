"""uv run --with numpy --with scipy --with scikit-image --with pymeshlab reduzir_triposg.py. Mantém os GLBs de origem intactos."""

from pathlib import Path
import struct, json, math
import numpy as np
from scipy import ndimage
from skimage.measure import marching_cubes
import pymeshlab as ml

D = Path(__file__).resolve().parent.parent
R = D.parents[1]
OUT = D / "triposg-leves"
TARGET = {
    "estatua_construtor": 4250,
    "urnas": 4000,
    "escombro": 3500,
    "velas": 2350,
    "estalagmites": 4200,
    "ossario": 5100,
    "braseiro": 4700,
    "adorador_a": 4500,
}


def read(f):
    with f.open("rb") as stream:
        stream.seek(12)
        size, _ = struct.unpack("<I4s", stream.read(8))
        doc = json.loads(stream.read(size))
        stream.read(8)
        buf = stream.read()

    def arr(i):
        a = doc["accessors"][i]
        v = doc["bufferViews"][a["bufferView"]]
        dtype = np.dtype({5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]])
        k = {"VEC3": 3, "SCALAR": 1}[a["type"]]
        return np.ndarray(
            (a["count"], k),
            dtype,
            buf,
            offset=v.get("byteOffset", 0) + a.get("byteOffset", 0),
            strides=(v.get("byteStride", dtype.itemsize * k), dtype.itemsize),
        )

    pr = doc["meshes"][0]["primitives"][0]
    return np.ascontiguousarray(arr(pr["attributes"]["POSITION"])), np.ascontiguousarray(
        arr(pr["indices"]).reshape(-1, 3), dtype=np.uint32
    )


def topology(faces, nv):
    edges = np.empty((3, len(faces)), dtype=np.uint64)
    for i in range(3):
        a = faces[:, i]
        b = faces[:, (i + 1) % 3]
        edges[i] = np.minimum(a, b).astype(np.uint64) * nv + np.maximum(a, b)
    keys = edges.ravel()
    keys.sort()
    offsets = np.flatnonzero(np.r_[True, keys[1:] != keys[:-1], True])
    counts = np.diff(offsets)
    return dict(
        abertas=int(np.sum(counts == 1)),
        nao_manifold=int(np.sum(counts > 2)),
        euler=int(nv - len(counts) + len(faces)),
    )


def reduce(name, count):
    v, f = read(R / "abertos/saidas/triposg" / (name + ".glb"))
    t0 = topology(f, len(v))
    # Reconstruct from the densely sampled source surface to remove zero-thickness sheets.
    pitch = float(np.ptp(v, axis=0).max()) / 192
    bottom = v.min(0) - pitch * 4
    shape = np.ceil((v.max(0) - bottom) / pitch).astype(int) + 5
    shell = np.zeros(shape, dtype=bool)
    for part in np.array_split(f, max(1, len(f) // 150000)):
        tri = v[part]
        for cloud in [tri[:, 0], tri.mean(1), (tri[:, 0] + tri[:, 1]) * 0.5, (tri[:, 1] + tri[:, 2]) * 0.5]:
            ix = np.rint((cloud - bottom) / pitch).astype(np.int32)
            shell[ix[:, 0], ix[:, 1], ix[:, 2]] = True
    shell = ndimage.binary_closing(shell, structure=ndimage.generate_binary_structure(3, 1))
    solid = ndimage.binary_fill_holes(shell)
    labs, _ = ndimage.label(solid)
    areas = np.bincount(labs.ravel())
    keep = areas > max(20, int(areas[1:].max() * 0.00008))
    keep[0] = False
    density = ndimage.gaussian_filter(keep[labs].astype("f"), 0.81)
    hi, fi, _, _ = marching_cubes(density, level=0.483, allow_degenerate=False)
    closed = ml.MeshSet()
    closed.add_mesh(ml.Mesh(vertex_matrix=hi.astype(float), face_matrix=fi.astype(np.int32)))
    closed.meshing_decimation_quadric_edge_collapse(
        targetfacenum=count,
        preservetopology=True,
        preservenormal=True,
        qualitythr=0.28,
        optimalplacement=True,
        autoclean=True,
    )
    result = closed.current_mesh()
    xyz = (result.vertex_matrix() * pitch + bottom).astype("f")
    faces = result.face_matrix().astype("I")
    volume = np.einsum("ij,ij->i", xyz[faces[:, 0]], np.cross(xyz[faces[:, 1]], xyz[faces[:, 2]])).sum()
    if volume < 0:
        faces = faces[:, ::-1].copy()
    if len(faces) > count:
        raise ValueError((name, len(faces), count))
    t1 = topology(faces, len(xyz))
    assert not t1["abertas"] and not t1["nao_manifold"], (name, t1)
    heights = json.loads((R / "tripo/referencias/v2/fila" / (name + ".json")).read_text())
    # glTF Y up to Blender Z up. Preserve the forward direction and the metric aspect ratio.
    xyz = xyz[:, [0, 2, 1]].copy()
    xyz[:, 1] *= -1
    low = xyz.min(axis=0)
    high = xyz.max(axis=0)
    xyz -= np.array([(low[0] + high[0]) * 0.5, (low[1] + high[1]) * 0.5, low[2]])
    xyz *= heights["altura_m"] / (high[2] - low[2])
    np.savez_compressed(OUT / (name + ".npz"), p=xyz, f=faces)
    return dict(
        origem=len(f),
        reduzida=len(faces),
        altura_m=heights["altura_m"],
        antes=t0,
        depois=t1,
        voxel_normalizado=round(pitch, 7),
        faces_apos_reconstrucao=len(fi),
    )


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    results = {}
    for name, limit in TARGET.items():
        results[name] = reduce(name, limit)
        print("REDUCAO", name, results[name], flush=True)
    (OUT / "medidas.json").write_text(json.dumps(results, indent=2) + "\n")
