"""Bakes métricos ladrilháveis. uv run --with numpy --with scipy --with pillow litologia.py"""

from pathlib import Path
import os, sys
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from PIL import Image
import fotogrametria

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "jogo/assets/cenario/texturas"
N = 2048
v, u = np.mgrid[0:N, 0:N].astype("f") / N
rnd = np.random.default_rng(314159)


def field(nx, ny=None):
    ny = ny or nx
    points = rnd.uniform(-1, 1, (ny, nx)).astype("f")
    return map_coordinates(points, (v * ny, u * nx), order=3, mode="grid-wrap", prefilter=True)


def clip(a):
    return np.clip(a, 0, 1)


def blend(a, b, t):
    return a + (b - a) * t


def save(kind, channel, a):
    file = OUT / f"{kind}_{channel}.png"
    temp = ROOT / "blender/cenario/scratch" / file.name
    Image.fromarray(np.uint8(clip(a) * 255 + 0.5)).save(temp, compress_level=3)
    os.replace(temp, file)


def normals(h):
    # Heights in metres. Centred differences on the periodic 4 m tile.
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * N / 8
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * N / 8
    n = np.stack((-dx, dy, np.ones_like(dx)), axis=-1)
    return n / np.sqrt((n * n).sum(axis=-1, keepdims=True)) * 0.5 + 0.5


palettes = {
    "rocha": ([87, 83, 79], [131, 123, 102], 0.81),
    "pedra_talhada": ([144, 131, 112], [192, 176, 145], 0.73),
    "piso_arena": ([119, 123, 118], [167, 156, 135], 0.55),
    "pedra_molhada": ([57, 63, 61], [104, 108, 92], 0.26),
    "bronze": ([110, 72, 42], [184, 139, 79], 0.31),
    "ceramica": ([92, 61, 45], [137, 98, 66], 0.39),
}
for kind, (base, mineral, rough) in palettes.items():
    macro = field(4) * 0.62 + field(9) * 0.26 + field(19) * 0.12
    freckle = field(72) * 0.55 + field(195) * 0.3 + field(446) * 0.15
    grain = rnd.normal(0, 1, (N, N)).astype("f")
    weather = field(13) * 0.62 + field(44) * 0.25 + field(111) * 0.13
    shift = field(5) * 0.06 + field(14) * 0.014 + field(41) * 0.0028
    phase = v * 15 + u * 3 + shift * 4
    lamina = 0.5 + 0.5 * np.cos(2 * np.pi * phase)
    vein = np.exp(-(((np.abs(weather - 0.07)) / 0.072) ** 2))
    seam = np.exp(-((np.abs(macro + 0.10) / 0.028) ** 2)) * clip(0.3 + field(8))
    pore = clip((-field(180) - 0.35) * 2.5)
    tooth = np.sin(2 * np.pi * (u * 126 + v * 37 + field(11) * 0.35))
    tool = clip(tooth * 0.83 + 0.2) * clip(field(10) * 1.8 + 0.05)
    patina = clip((macro * 0.64 + weather * 0.76 + 0.04) * 3)
    h = 0.013 * macro + 0.003 * freckle + 0.00031 * grain - 0.0022 * pore - 0.009 * seam
    tone = 0.55 + macro * 0.29 + freckle * 0.19
    if kind in ("rocha", "pedra_molhada"):
        h += 0.021 * lamina**5 + 0.023 * weather + 0.008 * vein
        tone += lamina**10 * 0.10
    if kind == "pedra_talhada":
        h = 0.82 * h + 0.00125 * tool - 0.0016 * vein + 0.0011 * pore
        tone += 0.06 * tool
    if kind == "piso_arena":
        h = h * 0.68 - 0.0018 * tool + 0.002 * vein
    metallic = np.zeros_like(h)
    r = rough + weather * 0.10 + freckle * 0.05
    color = blend(np.array(base) / 255.0, np.array(mineral) / 255.0, clip(tone)[:, :, None])
    pock = 0.095 if kind == "pedra_talhada" else 0.19
    color *= (1 + 0.21 * macro + 0.10 * freckle + 0.021 * grain - pock * pore - 0.22 * seam)[:, :, None]
    if kind == "bronze":
        color = blend(color, np.array([48, 91, 75]) / 255.0, patina[:, :, None] * 0.95)
        metallic = 0.96 - 0.72 * patina
        r = 0.245 + 0.45 * patina + 0.12 * freckle
        h = 0.0014 * weather + 0.00028 * grain + 0.0038 * patina - 0.0008 * pore
    if kind == "ceramica":
        # Mineral glaze survives on broad faces; chipped zones expose porous red clay.
        glaze = clip(0.66 + macro * 0.49 + weather * 0.33)
        color = blend(color, np.array([0.28, 0.30, 0.25]), (glaze * 0.57)[:, :, None])
        r = 0.66 - 0.44 * glaze + 0.04 * freckle
        h = 0.0009 * grain + 0.0014 * freckle - 0.0028 * pore + 0.003 * seam
    if kind == "pedra_molhada":
        r = 0.18 + 0.15 * clip(weather + 0.5)
        color = blend(
            color, np.array([117, 127, 107]) / 255.0, (vein * clip(weather + 0.65) * 0.35)[:, :, None]
        )
    # Broad undercuts and fine pores feed occlusion independently of base colour.
    cavity = clip(0.95 + np.minimum(h - gaussian_filter(h, 3, mode="wrap"), 0) * 27 - 0.12 * pore)
    if kind in ("rocha","piso_arena") or (sys.argv[1:] and kind not in sys.argv[1:]):
        continue
    color, normal, orm = fotogrametria.apply(
        kind, color, normals(h), np.stack((cavity, clip(r), metallic), axis=-1)
    )
    if kind in ("pedra_talhada", "piso_arena"):
        # The same quarry under daylight and fire. Compress the scan's broad tonal swings
        # while preserving grain in the albedo, chisel relief in the normal and pore occlusion.
        luma = color @ np.array([.30,.57,.13], dtype="f")
        broad = gaussian_filter(luma, 14, mode="wrap")
        target = (np.array([134,131,124]) if kind=="pedra_talhada" else np.array([117,116,111])) / 255.
        mottling = (broad-broad.mean()) * (.36 if kind=="pedra_talhada" else .44)
        detail = (luma-broad)*.74
        color = target + (detail+mottling)[:,:,None] + (color-luma[:,:,None])*.09
        orm[:,:,1] = np.clip(.80 + (orm[:,:,1]-.72)*.46, .65,.94)
    save(kind, "albedo", color)
    save(kind, "orm", orm)
    save(kind, "normal", normal)
    print("BAKE 2048", kind, flush=True)


from atlas_da_pedra import bake

selected = {"rocha", "piso_arena"}.intersection(sys.argv[1:] or palettes.keys())
if selected:
    bake(selected)
