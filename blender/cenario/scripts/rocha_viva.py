"""Rocha de caverna por blocos de fratura.

Cada bloco é um poliedro convexo: as quinas entre faces ficam vivas. Dentro de cada face a malha é
subdividida, recebe a banda larga do relevo fotogramétrico e é sombreada suave. A banda fina do
mesmo relevo está no mapa normal de 4K (atlas_da_pedra.cliff). A UV é a projeção planar da própria
face, ancorada no mundo, em metros / TILE: planos coplanares de blocos vizinhos continuam a textura
e nenhuma face estica.
"""

from functools import lru_cache
from pathlib import Path
import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.geometry import delaunay_2d_cdt

D = Path(__file__).resolve().parent.parent
TILE = 10.0  # metros por repetição do mapa M_rocha
AMP = 0.85  # metros entre o vale e a crista do escaneamento, na malha
SIGMA = 0.40  # metros. Abaixo disso o relevo é do mapa normal (atlas_da_pedra.cliff usa o mesmo)
R = "rocha"


@lru_cache(maxsize=1)
def relevo():
    """Banda larga da altura do escaneamento, periódica, em 128 × 128 amostras."""
    file = D / "fontes-pbr/rock_face_03_Displacement.jpg"
    image = bpy.data.images.load(str(file))
    image.colorspace_settings.name = "Non-Color"
    w, h = image.size
    pixels = np.empty(w * h * 4, "f")
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    field = pixels.reshape(h, w, 4)[:, :, 0]
    n = 256
    field = field.reshape(n, h // n, n, w // n).mean(axis=(1, 3))
    # Gaussiana periódica no domínio da frequência: a mesma do bake (scipy, mode="wrap").
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.fftfreq(n)[None, :]
    sigma = SIGMA / TILE * n
    field = np.fft.ifft2(np.fft.fft2(field) * np.exp(-2 * (math.pi * sigma) ** 2 * (fx * fx + fy * fy))).real
    field = field.reshape(128, 2, 128, 2).mean(axis=(1, 3))
    return (field - field.mean()).astype("f")


def amostra(field, u, v):
    n = field.shape[0]
    x = u * n - 0.5
    y = v * n - 0.5
    x0 = np.floor(x).astype(np.int64)
    y0 = np.floor(y).astype(np.int64)
    fx = x - x0
    fy = y - y0
    x1 = (x0 + 1) % n
    y1 = (y0 + 1) % n
    x0 %= n
    y0 %= n
    return (field[y0, x0] * (1 - fx) + field[y0, x1] * fx) * (1 - fy) + (
        field[y1, x0] * (1 - fx) + field[y1, x1] * fx
    ) * fy


_lattice = np.random.default_rng(90211).random((256, 256)).astype("f")


def ruido(x, y):
    """Ruído de valor em 0..1, vetorizado, período de 256 células."""
    x0 = np.floor(x).astype(np.int64)
    y0 = np.floor(y).astype(np.int64)
    fx = x - x0
    fy = y - y0
    fx = fx * fx * (3 - 2 * fx)
    fy = fy * fy * (3 - 2 * fy)
    x1 = (x0 + 1) % 256
    y1 = (y0 + 1) % 256
    x0 %= 256
    y0 %= 256
    return (_lattice[y0, x0] * (1 - fx) + _lattice[y0, x1] * fx) * (1 - fy) + (
        _lattice[y1, x0] * (1 - fx) + _lattice[y1, x1] * fx
    ) * fy


def passo(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ondula(q):
    """Deformação contínua no espaço: as arestas retas dos blocos ganham uma curva comum às duas faces."""
    a = noise.noise_vector(Vector((q[0] * 0.19, q[1] * 0.19, q[2] * 0.19)))
    b = noise.noise_vector(Vector((q[0] * 0.71 + 9.1, q[1] * 0.71, q[2] * 0.71 + 3.3)))
    return a * 0.26 + b * 0.055


def face(p, pts, normal, mat=R, s=0.5, along=(0, 1, 0), amp=AMP, tile=TILE, warp=True, sb=None, hidden=None):
    """Subdivide um polígono convexo plano. Devolve (primeiro vértice, posições Nx3) ou None.

    sb é o passo da borda, igual em todas as faces de um mesmo bloco para que as arestas comuns
    coincidam. hidden(X) marca os vértices enterrados em outro bloco: triângulo todo enterrado sai.
    """
    sb = sb or s
    n = Vector(normal).normalized()
    if abs(n.z) < 0.82:
        va = (Vector((0, 0, 1)) - n * n.z).normalized()
    else:
        a = Vector(along)
        va = (a - n * a.dot(n)).normalized()
    ua = va.cross(n)
    d = sum(n.dot(q) for q in pts) / len(pts)
    P = np.array([(ua.dot(q), va.dot(q)) for q in pts], dtype="d")
    x, y = P[:, 0], P[:, 1]
    area = 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))
    if area < 0:
        P = P[::-1].copy()
        area = -area
    if area < 0.012:
        return None
    k = len(P)
    A = P
    B = np.roll(P, -1, axis=0)
    E = B - A
    L = np.hypot(E[:, 0], E[:, 1])
    border = []
    for i in range(k):
        m = max(1, int(math.ceil(L[i] / sb - 1e-6)))
        for j in range(m):
            border.append(A[i] + E[i] * (j / m))
    border = np.array(border)
    # Rede hexagonal presa às coordenadas do plano, com um tremor estável.
    lo = P.min(axis=0)
    hi = P.max(axis=0)
    dy = s * 0.866
    jj = np.arange(math.floor(lo[1] / dy), math.ceil(hi[1] / dy) + 1)
    ii = np.arange(math.floor(lo[0] / s) - 1, math.ceil(hi[0] / s) + 1)
    gi, gj = np.meshgrid(ii, jj)
    h1 = np.modf(np.sin(gi * 12.9898 + gj * 78.233) * 43758.5453)[0]
    h2 = np.modf(np.sin(gi * 39.3468 + gj * 11.135) * 24634.6345)[0]
    gx = (gi + 0.5 * (gj & 1) + 0.19 * h1) * s
    gy = (gj + 0.19 * h2) * dy
    Q = np.stack((gx.ravel(), gy.ravel()), axis=1)

    def border_distance(points):
        rel = points[:, None, :] - A[None, :, :]
        return ((E[None, :, 0] * rel[:, :, 1] - E[None, :, 1] * rel[:, :, 0]) / np.maximum(L, 1e-9)[None, :]).min(
            axis=1
        )

    Q = Q[border_distance(Q) > 0.46 * max(s, sb)]
    count = len(border)
    allpts = np.concatenate((border, Q)) if len(Q) else border
    coords, _, tris, *_ = delaunay_2d_cdt(
        [Vector((float(a), float(b))) for a, b in allpts], [], [list(range(count))], 1, 1e-7
    )
    if not tris:
        return None
    V = np.array([(c.x, c.y) for c in coords], dtype="d")
    T = []
    for t in tris:
        if len(t) != 3:
            continue
        a, b, c = V[t[0]], V[t[1]], V[t[2]]
        z = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(z) < 2e-6:
            continue
        T.append(tuple(t) if z > 0 else (t[0], t[2], t[1]))
    if not T:
        return None
    U = np.array(ua)
    W = np.array(va)
    N = np.array(n)
    if hidden is not None:
        buried = hidden(V[:, :1] * U + V[:, 1:] * W + N * d)
        T = [t for t in T if not (buried[t[0]] and buried[t[1]] and buried[t[2]])]
        if not T:
            return None
    used = sorted({i for t in T for i in t})
    remap = {old: new for new, old in enumerate(used)}
    V = V[used]
    T = [(remap[a], remap[b], remap[c]) for a, b, c in T]
    edge = np.clip(border_distance(V), 0, None)
    uv = V / tile
    height = amostra(relevo(), uv[:, 0], uv[:, 1]) * passo(0.0, 0.34, edge) * amp if amp else 0.0
    X = V[:, :1] * U + V[:, 1:] * W + N * d
    if warp:
        X = X + np.array([ondula(q) for q in X])
    X = X + N * (np.asarray(height)[:, None] if amp else 0.0)
    first_vertex = len(p.verts)
    first_face = len(p.faces)
    metric = [(float(a), float(b)) for a, b in V]
    albedo = [(float(a), float(b)) for a, b in uv]
    p.surface([tuple(map(float, q)) for q in X], T, [[metric[i] for i in t] for t in T], mat, True)
    for i, t in enumerate(T):
        p.authored_uv[first_face + i] = [albedo[j] for j in t]
    return first_vertex, X


BOX = [
    (Vector((-1, 0, 0)), [(-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)]),
    (Vector((1, 0, 0)), [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)]),
    (Vector((0, -1, 0)), [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)]),
    (Vector((0, 1, 0)), [(-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)]),
    (Vector((0, 0, -1)), [(-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1)]),
    (Vector((0, 0, 1)), [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]),
]


def recorta(planes, size=1.7):
    """Interseção de semiespaços n·x ≤ h dentro de uma caixa. Devolve [(normal, pontos)]."""
    size = Vector((size,) * 3 if isinstance(size, (int, float)) else size)
    faces = [(n.copy(), [Vector(q) * size for q in pts]) for n, pts in BOX]
    for n, h in planes:
        n = Vector(n).normalized()
        new = []
        cuts = []
        for fn, poly in faces:
            out = []
            for a, b in zip(poly, poly[1:] + poly[:1]):
                da = n.dot(a) - h
                db = n.dot(b) - h
                if da <= 0:
                    out.append(a)
                if (da < 0) != (db < 0) and da != db:
                    q = a.lerp(b, da / (da - db))
                    out.append(q)
                    cuts.append(q)
            if len(out) >= 3:
                new.append((fn, out))
        unique = {tuple(round(x, 4) for x in q): q for q in cuts}
        if len(unique) >= 3:
            new.append((n, list(unique.values())))
        faces = new
    return faces


def limpa(pts, n):
    """Ordena em torno da normal e remove pontos repetidos ou colineares."""
    center = sum(pts, Vector()) / len(pts)
    ref = (pts[0] - center)
    ref -= n * ref.dot(n)
    if ref.length < 1e-6:
        return []
    u = ref.normalized()
    v = n.cross(u)
    pts = sorted(pts, key=lambda q: math.atan2((q - center).dot(v), (q - center).dot(u)))
    loop = []
    for q in pts:
        if not loop or (q - loop[-1]).length > 0.004:
            loop.append(q)
    if len(loop) > 2 and (loop[0] - loop[-1]).length < 0.004:
        loop.pop()
    clean = [
        q
        for j, q in enumerate(loop)
        if (q - loop[j - 1]).cross(loop[(j + 1) % len(loop)] - q).length > 0.0004
    ]
    return clean if len(clean) >= 3 else []


def newell(pts):
    n = Vector()
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    return n


def laje_planes(rnd, tilt=0.07, chanfros=2, forte=1.0):
    """Paralelepípedo de juntas quase ortogonais, com a frente (−Y) lascada."""
    planes = []
    for n in (-1, 0, 0), (1, 0, 0), (0, -1, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1):
        planes.append(
            (Vector(n) + Vector((rnd.uniform(-tilt, tilt), rnd.uniform(-tilt, tilt), rnd.uniform(-tilt, tilt))), 1.0)
        )
    options = [
        ((0, -1, 1), (0.10, 0.42)),  # aresta de cima gasta
        ((0, -1, -1.2), (0.12, 0.62)),  # sola escavada
        ((1, -1, 0), (0.08, 0.38)),
        ((-1, -1, 0), (0.08, 0.38)),
        ((1, -1, 1), (0.18, 0.55)),
        ((-1, -1, -1), (0.18, 0.55)),
        ((-1, -1, 1), (0.18, 0.55)),
        ((1, -1, -1), (0.18, 0.55)),
        ((0.35, -1, 0.1), (0.03, 0.2)),  # plano de clivagem oblíquo que corta a frente inteira
        ((-0.3, -1, -0.15), (0.03, 0.2)),
    ]
    for base, (a, b) in rnd.sample(options, min(chanfros, len(options))):
        n = Vector(base) + Vector((rnd.uniform(-0.2, 0.2), 0, rnd.uniform(-0.2, 0.2)))
        support = abs(n.x) + abs(n.y) + abs(n.z)
        planes.append((n, (support - rnd.uniform(a, b) * forte) / n.length))
    return planes


def seixo_planes(rnd, cortes=9):
    """Bloco caído: quinas e arestas quebradas em todas as direções."""
    planes = laje_planes(rnd, 0.16, 0)
    for _ in range(cortes):
        n = Vector((rnd.choice((-1, 1)) * rnd.uniform(0.3, 1), rnd.choice((-1, 1)) * rnd.uniform(0.3, 1), rnd.uniform(-0.5, 1)))
        support = abs(n.x) + abs(n.y) + abs(n.z)
        planes.append((n, (support - rnd.uniform(0.2, 0.62)) / n.length))
    return planes


def lasca_planes(rnd):
    """Prisma de clivagem com dez cortes diagonais: colunas naturais e lascas encostadas."""
    planes = [(Vector(n), 1.0) for n in ((-1, 0, 0), (1, 0, 0), (0, -1, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1))]
    for ax, ay, az in (
        (-1, -1, 0), (-1, 1, 0), (1, -1, 0), (1, 1, 0), (1, 0, 1),
        (-1, 0, 1), (0, 1, -1), (0, -1, 1), (-1, -1, -1), (1, 1, 1),
    ):
        n = Vector((ax + rnd.uniform(-0.24, 0.24), ay + rnd.uniform(-0.22, 0.22), az + rnd.uniform(-0.22, 0.22)))
        planes.append((n, rnd.uniform(0.84, 1.17)))
    return planes


def bloco(
    p, planes, matrix, mat=R, s=0.5, keep=None, along=(0, 1, 0), amp=AMP, tile=TILE, density=None,
    size=1.7, hidden=None,
):
    """Emite as faces de um poliedro. keep(normal, centro) filtra; density(normal, centro) → (s, amp)."""
    chunks = []
    for _, poly in recorta(planes, size):
        pts = [matrix @ q for q in poly]
        n = newell(pts)
        if n.length < 1e-5:
            continue
        n.normalize()
        center = sum(pts, Vector()) / len(pts)
        # O recorte guarda as faces viradas para fora do sólido.
        solid = matrix @ Vector((0, 0, 0))
        if n.dot(center - solid) < 0:
            n = -n
        pts = limpa(pts, n)
        if not pts:
            continue
        if keep and not keep(n, center):
            continue
        fs, fa = density(n, center) if density else (s, amp)
        out = face(p, pts, n, mat, fs, along, fa, tile, sb=s, hidden=hidden)
        if out:
            chunks.append((out[0], out[1], n))
    return chunks


def poliedro(p, at, sizes, angles, planes, mat=R, s=0.5, **kw):
    rx, ry, rz = angles
    matrix = (
        Matrix.Translation(Vector(at))
        @ Matrix.Rotation(rz, 4, "Z")
        @ Matrix.Rotation(ry, 4, "Y")
        @ Matrix.Rotation(rx, 4, "X")
        @ Matrix.Diagonal((*sizes, 1.0))
    )
    return bloco(p, planes, matrix, mat, s, **kw)


def pinta(p, chunks, rgb):
    for first, X, _ in chunks:
        p.cor.append((first, np.broadcast_to(np.asarray(rgb, dtype="f"), (len(X), 3)).copy()))
