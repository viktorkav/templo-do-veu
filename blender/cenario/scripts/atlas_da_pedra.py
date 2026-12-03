"""Assa o piso (2K) e a rocha (4K). Executar com o Python de scratch/py: atlas_da_pedra.py [piso_arena] [rocha]."""

from pathlib import Path
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates

D = Path(__file__).resolve().parent.parent
OUT = Path(os.environ.get("TEMPLO_JOGO", D.parents[1] / "jogo")) / "assets/cenario/texturas"
rng = np.random.default_rng(14126)


def field(x, y, cells):
    knots = rng.normal(size=(cells, cells)).astype("f")
    return map_coordinates(knots, (y * cells, x * cells), order=3, mode="grid-wrap")


def normal(h, samples_per_m):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * samples_per_m * 0.5
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * samples_per_m * 0.5
    n = np.stack((-dx, dy, np.ones_like(h)), -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True) * 0.5 + 0.5


def store(name, channels):
    for channel, a in zip(("albedo", "normal", "orm"), channels):
        file = f"{name}_{channel}.png"
        tmp = D / "scratch" / file
        Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype("uint8")).save(tmp, compress_level=3)
        os.replace(tmp, OUT / file)


def passo(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# Cada ladrilho do atlas parte de um tom e de uma temperatura próprios.
TOM = (0, -8, 7, -3, 5, -10, 10, 1, -6, 3, -12, 8, 0, -5, 6, 0)
QUENTE = (0.0, 0.016, -0.012, 0.022, -0.018, 0.008, 0.02, -0.01, 0.012, -0.02, 0.004, 0.018, 0.0, 0.01, -0.008, 0.0)


def flags(write=True):
    size = 512
    atlas = [np.empty((2048, 2048, 3), "f") for _ in range(3)]
    y, x = np.mgrid[:size, :size].astype("f") / (size - 1)
    scan = Image.open(D / "fontes-pbr/sandstone_cracks_Diffuse.jpg").convert("L")
    for index in range(16):
        left = index % 4 * 512
        top = index // 4 * 512
        raw = np.asarray(scan.crop((left, top, left + size, top + size)), dtype="f") / 255
        # The scan supplies the grain alone; broad pale veins never enter the floor atlas.
        grit = np.clip(raw - gaussian_filter(raw, 2.2), -0.10, 0.10)
        macro = field(x, y, 4)
        flecks = field(x, y, 61)
        pits = np.maximum(0, -flecks - 1.12)
        noise = rng.normal(0, 1, x.shape).astype("f")
        # Reserve a gutter for mip sampling. The authored sides use the same edge as the top.
        dist = np.minimum.reduce([x, 1 - x, y, 1 - y]) - 0.032
        dirt = np.exp(-np.maximum(0, dist) / (0.018 + 0.015 * np.clip(0.7 + field(x, y, 6), 0, 2)))
        wash = np.clip(0.11 + 0.42 * macro + 0.14 * field(x, y, 11), 0, 1)
        wear = (1 - dirt) * np.clip(0.55 + 0.29 * macro, 0, 1)
        # Limiares do shader do jogo: poça abaixo de 0,40, pedra úmida de 0,52 a 0,93, seca acima.
        rough = 0.955 + 0.02 * field(x, y, 9) + 0.012 * flecks
        value = 90 + TOM[index] + 8.0 * macro + 3.0 * field(x, y, 2) + 3.0 * flecks + 86 * grit + 1.35 * noise - 8 * pits
        value -= dirt * (28 + 9 * field(x, y, 7))
        rough += 0.02 * dirt
        if index in range(4, 8):
            value += 5 * wear
            rough -= 0.02 * wear
        if index in range(8, 12):
            value -= 30 * wash
            rough -= 0.40 * wash
        wax = np.zeros_like(x)
        if index in (12, 13, 14):
            cx, cy = rng.uniform(0.18, 0.81, 2)
            for drop in range(13):
                sx, sy = rng.uniform(0.007, 0.035, 2)
                if drop < 3:
                    sx *= 2
                    sy *= 1.8
                ux = cx + rng.normal(0, 0.089)
                uy = cy + rng.normal(0, 0.083)
                d = ((x - ux) / sx) ** 2 + ((y - uy) / sy) ** 2 + 0.16 * field(x, y, 15)
                wax = np.maximum(wax, np.clip((1.03 - d) * 5, 0, 1))
            rough -= 0.02 * wax
        cracks = Image.new("L", (size, size))
        pen = ImageDraw.Draw(cracks)
        if index in (0, 2, 5, 9, 11, 13):
            # Ancient hairlines enter from an arris, taper and fork inside one stone.
            at = np.array([rng.integers(40, 400), 8.0])
            vec = np.array([rng.uniform(-1, 1), 1.0])
            for step in range(int(rng.integers(5, 13))):
                end = at + vec * rng.uniform(13, 32) + rng.normal(0, 6, 2)
                pen.line([tuple(at), tuple(end)], fill=int(240 - 13 * step), width=2 if step < 4 else 1)
                if step in (2, 5):
                    branch = end + np.array([rng.uniform(-42, 42), rng.uniform(9, 30)])
                    pen.line([tuple(end), tuple(branch)], fill=112, width=1)
                at = end
        fissure = gaussian_filter(np.asarray(cracks, dtype="f") / 255, 0.55)
        value -= 37 * fissure
        # Powdered stone at the perimeter and tide marks where a shallow puddle dried.
        powder = dirt * np.clip(0.28 + 0.6 * field(x, y, 13) + 0.23 * flecks, 0, 1)
        value += 18 * powder
        if index in (8, 10, 11):
            tide = np.exp(-(((wash - 0.44) / 0.042) ** 2)) * np.clip(0.25 + 0.55 * field(x, y, 16), 0, 1)
            value += 11 * tide
        if index == 15:
            value = 47 + 4 * macro + 4.3 * flecks + 4.0 * noise
            rough = 0.96 + np.zeros_like(x)
        # Poça de verdade em dois ladrilhos: água parada (rugosidade 0,06, normal plano, pedra
        # escurecida), halo úmido e a linha clara de sais onde a água já recuou.
        pool = np.zeros_like(x)
        halo = np.zeros_like(x)
        if index in (8, 10):
            # Mancha de água de contorno irregular que ocupa a parte baixa da laje, sem forma
            # reconhecível de um ladrilho para o outro.
            cx, cy = rng.uniform(0.40, 0.60, 2)
            ang = rng.uniform(0, np.pi)
            ux = (x - cx) * np.cos(ang) + (y - cy) * np.sin(ang)
            uy = -(x - cx) * np.sin(ang) + (y - cy) * np.cos(ang)
            blob = np.exp(-((ux / 0.34) ** 2 + (uy / 0.22) ** 2))
            blob = blob + 0.20 * field(x, y, 3) + 0.10 * field(x, y, 7) + 0.03 * field(x, y, 19)
            pool = passo(0.40, 0.46, blob) * passo(0.0, 0.06, dist)
            halo = passo(0.18, 0.40, blob) * passo(0.0, 0.05, dist)
            value = value * (1 - 0.16 * halo) * (1 - 0.14 * pool)
            value += 3.5 * np.exp(-(((blob - 0.19) / 0.03) ** 2)) * (1 - pool)
            rough = rough * (1 - halo) + 0.62 * halo
            rough = rough * (1 - pool) + 0.06 * pool
        w = QUENTE[index]
        alb = np.stack((value * (1.025 + w) + 9 * wax, value * 1.008 + 5 * wax, value * (0.965 - w)), axis=-1) / 255
        alb += (0.09 * wax)[:, :, None]
        height = (
            0.00024 * flecks
            + 0.00013 * noise
            + 0.0032 * grit
            - 0.00082 * pits
            - 0.0018 * fissure
            + 0.0016 * wax
        ) * (1 - pool)
        norm = normal(height, 400.0)
        orm = np.stack(
            (
                np.clip(0.98 - 0.13 * dirt - 0.083 * pits - 0.22 * fissure, 0, 1) * (1 - pool) + pool,
                np.where(pool + halo > 0.01, np.clip(rough, 0.05, 0.99), np.clip(rough, 0.55, 0.99)),
                np.zeros_like(x),
            ),
            axis=-1,
        )
        for image, tile in zip(atlas, (alb, norm, orm)):
            image[top : top + size, left : left + size] = tile
    if write:
        store("piso_arena", atlas)


def borra(a, sigma):
    """Gaussiana periódica pela FFT: a mesma de rocha_viva.relevo, barata com sigma grande."""
    fy = np.fft.fftfreq(a.shape[0])[:, None]
    fx = np.fft.rfftfreq(a.shape[1])[None, :]
    kernel = np.exp(-2 * (np.pi * sigma) ** 2 * (fx * fx + fy * fy))
    return np.fft.irfft2(np.fft.rfft2(a) * kernel, s=a.shape).astype("f")


def cliff():
    """Rocha em 4096 px para um ladrilho de 10 m (rocha_viva.TILE). A banda larga do relevo está na
    malha (rocha_viva.relevo, SIGMA = 0,40 m); o mapa normal guarda só o que fica abaixo dela."""
    n = 4096
    tile, sigma = 10.0, 0.40

    def scan(channel, mode):
        image = Image.open(D / f"fontes-pbr/rock_face_03_{channel}_4k.jpg").convert(mode)
        assert image.size == (n, n), image.size
        return np.asarray(image, dtype="f") / 255

    rgb = scan("Diffuse", "RGB")
    lum = rgb @ np.array((0.2126, 0.7152, 0.0722), "f")
    arm = scan("arm", "RGB")
    occlusion = arm[:, :, 0]
    rough = arm[:, :, 1]
    scanned = scan("nor_gl", "RGB") * 2 - 1
    # Albedo: cinza frio. As manchas de mais de um metro saem quase todas (denunciam a repetição
    # do ladrilho), o grão e as fissuras ficam, os veios claros são comprimidos e sobra um quarto
    # do croma do escaneamento.
    broad = borra(lum, 1.1 / tile * n)
    value = 0.44 + 1.0 * (lum - broad) + 0.30 * (broad - broad.mean())
    value = np.where(value > 0.58, 0.58 + (value - 0.58) * 0.30, value)
    value = np.where(value < 0.16, 0.16 + (value - 0.16) * 0.5, value)
    tint = 1 + 0.25 * (rgb / np.maximum(lum, 0.02)[:, :, None] - 1)
    alb = value[:, :, None] * tint * np.array((0.985, 1.0, 1.035), "f") * (0.80 + 0.20 * occlusion)[:, :, None]
    # Normal: declives do escaneamento menos a gaussiana de sigma, que já é geometria.
    xy = scanned[:, :, :2] / np.maximum(0.30, scanned[:, :, 2:])
    for c in range(2):
        xy[:, :, c] -= borra(xy[:, :, c], sigma / tile * n)
    # Declive limitado: um texel quase de perfil cintila sob a luz rasante da galáxia.
    xy *= 0.85
    steep = np.linalg.norm(xy, axis=-1, keepdims=True)
    xy *= np.minimum(1.0, 0.9 / np.maximum(steep, 1e-6))
    nrm = np.concatenate((xy, np.ones((n, n, 1), "f")), axis=-1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    roughness = np.clip(0.88 + 0.45 * (rough - rough.mean()), 0.80, 0.98)
    orm = np.stack((np.clip(0.18 + 0.82 * occlusion, 0, 1), roughness, np.zeros((n, n), "f")), axis=-1)
    store("rocha", (alb, nrm * 0.5 + 0.5, orm))
    print("ROCHA 4K albedo médio", float(alb.mean()), "croma", float(np.abs(alb - alb.mean(-1, keepdims=True)).mean()), flush=True)


def bake(kinds):
    # The same sequence yields identical tiles when re-baking only the cliff.
    flags(write="piso_arena" in kinds)
    if "rocha" in kinds:
        cliff()


if __name__ == "__main__":
    import sys

    bake(set(sys.argv[1:]) or {"piso_arena", "rocha"})
