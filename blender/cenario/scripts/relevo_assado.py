"""Cinzel em alto-relevo. O desenho é uma placa periódica de 2,4 × 0,8 m, assada a 2K."""

from pathlib import Path
import os, math
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from PIL import Image, ImageDraw

N = 2048
root = Path(__file__).resolve().parents[3]
rng = np.random.default_rng(763)
v, u = np.mgrid[0:N, 0:N].astype("f") / N


def noise(n, m):
    return map_coordinates(
        rng.uniform(-1, 1, (m, n)).astype("f"), (v * m, u * n), order=3, mode="grid-wrap"
    )


h = np.zeros((N, N), dtype="f")


def sculpt(paths, width, depth, fill=False):
    mask = Image.new("L", (N, N))
    d = ImageDraw.Draw(mask)
    for pts in paths:
        for off in (-1, 0, 1):
            p = [(int((x + off) * N), int(y * N)) for x, y in pts]
            if fill:
                d.polygon(p, fill=255)
            else:
                d.line(p, fill=255, width=round(width * N), joint="curve")
    field = distance_transform_edt(np.tile(np.asarray(mask) > 0, (1, 3)), sampling=(0.8 / N, 2.4 / N))[
        :, N : N * 2
    ]
    radius = max(0.0006, width * 0.43)
    h[:] += depth * np.minimum(1, field / radius) ** 0.71


def bez(a, b, c, d):
    return [
        tuple(
            (1 - t) ** 3 * x + 3 * (1 - t) ** 2 * t * y + 3 * (1 - t) * t * t * z + t**3 * w
            for x, y, z, w in zip(a, b, c, d)
        )
        for t in np.linspace(0, 1, 38)
    ]


def ellipse(cx, cy, rx, ry, n=64):
    return [(cx + rx * math.cos(t), cy + ry * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n)]


# Astragal, bead-and-reel, then a carved ribbon of curling acanthus round veiled disks.
lines = [[(0, y), (1, y)] for y in (0.045, 0.119, 0.867, 0.946)]
sculpt(lines, 0.021, 0.010)
sculpt([ellipse(i / 24, 0.079, 0.0075, 0.013) for i in range(24)], 0.009, 0.009, True)
stems = []
leaves = []
ribs = []
disks = []
for i in range(4):
    q = i / 4
    for s in (-1, 1):
        curve = bez((q, 0.69), (q + s * 0.047, 0.79), (q + s * 0.125, 0.45), (q + s * 0.105, 0.275))
        stems.append(curve)
        for m in range(3):
            x = q + s * (0.025 + m * 0.025)
            y = 0.67 - m * 0.073
            tip = (x + s * 0.039, y - 0.20)
            leaves.append(
                bez((x, y), (x - s * 0.006, y - 0.12), (x + s * 0.035, y - 0.12), tip)
                + bez(tip, (x + s * 0.036, y - 0.069), (x + s * 0.015, y + 0.018), (x, y))
            )
            ribs.append(bez((x, y), (x + s * 0.012, y - 0.046), (x + s * 0.025, y - 0.09), tip))
    disks.append(ellipse(q, 0.425, 0.039, 0.116))
    ribs.extend(
        [
            bez((q + dx, 0.34), (q + dx - 0.011, 0.42), (q + dx + 0.013, 0.48), (q + dx * 0.6, 0.518))
            for dx in (-0.018, 0, 0.018)
        ]
    )
sculpt(stems, 0.020, 0.021)
sculpt(leaves, 0.051, 0.030, True)
sculpt(disks, 0.020, 0.021)
sculpt(ribs, 0.009, 0.010)
macro = noise(11, 4)
grain = noise(143, 53)
h = (
    gaussian_filter(h, 1, mode="wrap")
    + 0.0016 * grain
    + 0.0023 * macro
    + 0.00028 * rng.normal(0, 1, h.shape)
)
dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * N / 4.8
dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * N / 1.6
normal = np.stack((-dx, dy, np.ones_like(dx)), axis=-1)
normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
cav = np.clip(0.88 + np.minimum(0, h - gaussian_filter(h, 10, mode="wrap")) * 18, 0, 1)
tone = 0.89 + 0.13 * macro + 0.12 * grain + 0.28 * np.clip(h / 0.039, 0, 1)
color = np.clip(tone * cav, 0, 1.35)[:, :, None] * np.array([0.61, 0.55, 0.44])
for chan, arr in [
    ("albedo", color),
    ("normal", 0.5 + normal * 0.5),
    (
        "orm",
        np.stack((cav, 0.70 + 0.08 * macro - 0.16 * np.clip(h / 0.042, 0, 1), np.zeros_like(h)), axis=-1),
    ),
]:
    f = "friso_" + chan + ".png"
    tmp = root / "blender/cenario/scratch" / f
    Image.fromarray(np.uint8(np.clip(arr, 0, 1) * 255 + 0.5)).save(tmp, compress_level=3)
    os.replace(tmp, root / "jogo/assets/cenario/texturas" / f)
