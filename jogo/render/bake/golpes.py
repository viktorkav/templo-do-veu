"""Texturas dos golpes do Guardião: fumaça ladrilhável e relevos de fratura.

    uv run --with numpy --with pillow --with scipy python render/bake/golpes.py

Saída em render/texturas/: fumo.png (ruído de fumaça em quatro canais),
racha_* (cratera radial), fenda_* (fissura em linha, emenda pelas pontas),
sulco_* (risco de lâmina, ladrilha no comprimento), onda_anel.png (projetor
da luz que corre o piso na troca de fase). Cada relevo tem três
mapas: _cor (rachadura escura e poeira clara, com alfa), _normal e _mascara
(alfa = área onde a normal vale; o vermelho guarda o brilho das frestas).
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, label
from scipy.ndimage import sum as ndsum
from scipy.spatial import cKDTree

OUT = Path(__file__).resolve().parents[1] / "texturas"


def spectral(shape, beta, seed, low_cut=0.0):
    """Ruído periódico com espectro 1/f^beta."""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(shape[0])[:, None] * shape[0]
    fx = np.fft.fftfreq(shape[1])[None, :] * shape[1]
    f = np.hypot(fx, fy)
    amp = np.where(f > low_cut, 1.0 / np.maximum(f, 1.0) ** beta, 0.0)
    amp[0, 0] = 0.0
    field = np.fft.ifft2(amp * np.exp(2j * np.pi * rng.random(shape))).real
    lo, hi = np.percentile(field, [0.5, 99.5])
    return np.clip((field - lo) / (hi - lo), 0, 1)


def worley(size, points, seed):
    rng = np.random.default_rng(seed)
    sites = rng.random((points, 2))
    yy, xx = np.mgrid[0:size, 0:size] / size
    d, _ = cKDTree(sites, boxsize=1.0).query(np.stack([xx.ravel(), yy.ravel()], 1) % 1.0)
    d = d.reshape(size, size)
    return 1.0 - np.clip(d / np.percentile(d, 99.5), 0, 1)


def save(name, array):
    data = np.clip(array * 255.0 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(data, "RGBA" if data.shape[2] == 4 else "RGB").save(OUT / name)
    print(name, data.shape)


def smoke():
    n = 512
    channels = []
    for seed, cells in [(11, 18), (23, 30)]:
        billow = 0.52 * worley(n, cells, seed) ** 1.4 + 0.30 * worley(n, cells * 5, seed + 1) ** 1.2
        billow += 0.42 * spectral((n, n), 1.75, seed + 2)
        lo, hi = np.percentile(billow, [1, 99])
        channels.append(np.clip((billow - lo) / (hi - lo), 0, 1))
    channels.append(spectral((n, n), 1.15, 41, 3.0))
    channels.append(spectral((n, n), 2.5, 53))
    save("fumo.png", np.stack(channels, 2))


def normal_from(height, strength):
    gy, gx = np.gradient(height)
    n = np.stack([-gx * strength, gy * strength, np.ones_like(height)], 2)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def jagged(a, b, rng, rough, levels=5):
    """Linha quebrada por deslocamento do ponto médio: trechos retos e quinas."""
    pts = [np.asarray(a, float), np.asarray(b, float)]
    for level in range(levels):
        out = [pts[0]]
        for p, q in zip(pts[:-1], pts[1:]):
            d = q - p
            mid = (p + q) * 0.5 + np.array([-d[1], d[0]]) * rng.normal(0, rough) * (1.0 if level < 3 else 0.55)
            out += [mid, q]
        pts = out
    return np.array(pts)


class Sheet:
    """Folha de rachaduras desenhada com o dobro da resolução e reduzida no fim."""

    def __init__(self, height, width, to_pixel):
        self.ink = Image.new("L", (width * 2, height * 2))
        self.brush = ImageDraw.Draw(self.ink)
        self.to_pixel = to_pixel

    def crack(self, path, wide, thin, rng, gaps=0.0):
        """Largura (em pixels finais) que afina de `wide` a `thin` e respira no caminho."""
        count = len(path) - 1
        swell = 1.0
        for k in range(count):
            t = k / max(1, count - 1)
            swell = np.clip(swell + rng.normal(0, 0.16), 0.55, 1.5)
            if gaps > 0 and rng.random() < gaps:
                continue
            width = (wide + (thin - wide) * t ** 0.8) * swell
            a, b = self.to_pixel(path[k]), self.to_pixel(path[k + 1])
            self.brush.line([(a[0] * 2, a[1] * 2), (b[0] * 2, b[1] * 2)], fill=255, width=max(1, int(round(width * 2))))

    def result(self):
        small = self.ink.resize((self.ink.width // 2, self.ink.height // 2), Image.LANCZOS)
        return np.clip(np.asarray(small, dtype=float) / 255.0, 0, 1)


def shards(crack, weight, rng, sink, lean):
    """Cada caco fechado pelas rachaduras afunda e inclina por conta própria."""
    labels, count = label(crack < 0.35)
    height = np.zeros_like(crack)
    if count == 0:
        return height, np.zeros_like(crack)
    yy, xx = np.mgrid[0:crack.shape[0], 0:crack.shape[1]].astype(float)
    index = np.arange(1, count + 1)
    area = ndsum(np.ones_like(crack), labels, index)
    cy = ndsum(yy, labels, index) / area
    cx = ndsum(xx, labels, index) / area
    mean_weight = ndsum(weight, labels, index) / area
    loose = np.zeros_like(crack)
    limit = crack.size * 0.06
    for i in np.argsort(-mean_weight)[:90]:
        if area[i] > limit or area[i] < 40 or mean_weight[i] < 0.05:
            continue
        inside = labels == i + 1
        drop = -sink * mean_weight[i] * rng.uniform(0.45, 1.25)
        slope = rng.normal(0, lean, 2) * mean_weight[i]
        height[inside] = drop + ((xx[inside] - cx[i]) * slope[0] + (yy[inside] - cy[i]) * slope[1]) / crack.shape[0]
        loose[inside] = mean_weight[i]
    return height, loose


def compose(name, crack, weight, falloff, dust_shape, seed, scale):
    """Monta cor, normal e máscara. `scale` são os pixels por unidade de altura."""
    rng = np.random.default_rng(seed)
    shape = crack.shape
    fine = spectral(shape, 1.1, seed + 3, 6.0)
    coarse = spectral(shape, 2.1, seed + 4)
    patch = spectral(shape, 1.5, seed + 5, 2.0)
    crack = crack * falloff
    height, loose = shards(crack, weight, rng, 0.050, 0.55)
    height = gaussian_filter(height, 1.0)
    # A pedra cede em bacia rasa sob o golpe e esfarela onde quebrou mais.
    height -= 0.030 * gaussian_filter(weight, shape[0] / 40.0) * falloff
    height += ((fine - 0.5) * 0.0035 + (patch - 0.5) * 0.012) * np.clip(weight * 1.6, 0, 1) * falloff
    # A fresta é funda: a normal só marca a quina, sem aba levantada.
    height -= 0.060 * gaussian_filter(crack, 1.1)
    normal = normal_from(height, scale * 2.3)
    # Tinta: o fundo da fresta, a sombra junto à quina e o escuro dos cacos afundados.
    shade = np.clip(gaussian_filter(crack, 3.0) * 1.3, 0, 1) * 0.42
    pit = np.clip(gaussian_filter(loose, 2.0), 0, 1) * 0.30 * (0.6 + 0.4 * coarse)
    a_dark = np.clip(np.maximum(crack ** 0.8, shade + pit), 0, 1)
    # Pó de pedra: manchas soltas e veios, sem acompanhar o desenho das frestas.
    grit = np.clip((patch - 0.46) * 3.2, 0, 1) * (0.35 + 0.65 * fine)
    a_pale = np.clip(dust_shape * grit * 0.62, 0, 0.42) * falloff * (1.0 - np.clip(crack * 3.0, 0, 1))
    pale = np.array([0.455, 0.440, 0.410])[None, None, :] * (0.86 + 0.28 * coarse[..., None])
    dark = np.array([0.020, 0.018, 0.017])[None, None, :] * (1.0 + 2.2 * (1.0 - crack[..., None]) * coarse[..., None])
    alpha = a_dark + a_pale * (1.0 - a_dark)
    colour = (dark * a_dark[..., None] + pale * (a_pale * (1.0 - a_dark))[..., None]) / np.maximum(alpha, 1e-4)[..., None]
    colour = np.where(alpha[..., None] > 1e-3, colour, pale)
    save(name + "_cor.png", np.concatenate([colour, alpha[..., None]], 2))
    save(name + "_normal.png", normal)
    relief = np.clip(np.maximum(gaussian_filter(np.clip(weight * 2.2, 0, 1), 12.0), gaussian_filter(np.clip(crack * 2.0, 0, 1), 4.0) * 3.0), 0, 1) * falloff
    glow = np.clip(gaussian_filter(crack, 1.6) * 1.5, 0, 1) ** 1.4
    save(name + "_mascara.png", np.stack([glow, glow, glow, relief], 2))


def crater():
    n = 2048
    rng = np.random.default_rng(7301)
    py, px = np.mgrid[-1:1:complex(n), -1:1:complex(n)]
    radius = np.hypot(px, py)
    angle = np.arctan2(py, px)
    sheet = Sheet(n, n, lambda p: ((p[0] * 0.5 + 0.5) * (n - 1), (p[1] * 0.5 + 0.5) * (n - 1)))
    spokes = 11
    paths = []
    turn = rng.uniform(0, 2 * np.pi)
    for i in range(spokes):
        a = turn + i * 2 * np.pi / spokes + rng.uniform(-0.19, 0.19)
        reach = rng.uniform(0.50, 0.93) * (1.0 + 0.16 * np.sin(3 * a + 0.8))
        start = rng.uniform(0.015, 0.05)
        bend = a + rng.normal(0, 0.16)
        path = jagged((start * np.cos(a), start * np.sin(a)), (reach * np.cos(bend), reach * np.sin(bend)), rng, 0.085)
        paths.append(path)
        sheet.crack(path, rng.uniform(8.0, 13.0), 1.0, rng)
        # Ramos: saem em ângulo, mais finos, e alguns voltam a se dividir.
        for _ in range(rng.integers(2, 5)):
            k = rng.integers(6, len(path) - 4)
            heading = np.arctan2(*(path[k + 1] - path[k - 1])[::-1]) + rng.choice([-1, 1]) * rng.uniform(0.35, 0.95)
            length = rng.uniform(0.07, 0.24)
            tip = path[k] + length * np.array([np.cos(heading), np.sin(heading)])
            branch = jagged(path[k], tip, rng, 0.11, 4)
            sheet.crack(branch, rng.uniform(2.2, 4.4), 0.8, rng)
            if rng.random() < 0.45:
                j = rng.integers(4, len(branch) - 3)
                heading += rng.choice([-1, 1]) * rng.uniform(0.4, 0.8)
                twig = jagged(branch[j], branch[j] + rng.uniform(0.04, 0.10) * np.array([np.cos(heading), np.sin(heading)]), rng, 0.12, 3)
                sheet.crack(twig, 1.2, 0.6, rng, 0.12)
    # Anéis partidos: cordas entre raios vizinhos fecham os cacos do miolo.
    for ring, chance, wide in [(0.09, 0.95, 6.5), (0.17, 0.92, 5.6), (0.27, 0.85, 4.6), (0.39, 0.62, 3.4), (0.56, 0.30, 2.2)]:
        for i in range(spokes):
            if rng.random() > chance:
                continue
            ends = []
            for path in (paths[i], paths[(i + 1) % spokes]):
                reach = np.hypot(path[:, 0], path[:, 1])
                wanted = ring * rng.uniform(0.74, 1.30)
                if reach.max() < wanted:
                    break
                ends.append(path[np.argmin(np.abs(reach - wanted))])
            if len(ends) == 2:
                sheet.crack(jagged(ends[0], ends[1], rng, 0.10, 4), wide * rng.uniform(0.7, 1.2), wide * 0.55, rng)
    # Fios soltos no entorno.
    for _ in range(26):
        a, r = rng.uniform(0, 2 * np.pi), rng.uniform(0.10, 0.62)
        at = np.array([r * np.cos(a), r * np.sin(a)])
        heading = rng.uniform(0, 2 * np.pi)
        sheet.crack(jagged(at, at + rng.uniform(0.03, 0.10) * np.array([np.cos(heading), np.sin(heading)]), rng, 0.13, 3), 1.0, 0.6, rng, 0.10)
    crack = sheet.result()
    lobes = 1.0 + 0.22 * np.sin(3 * angle + 1.3) + 0.12 * np.sin(5 * angle + 0.4)
    weight = np.clip((0.50 * lobes - radius) / 0.36, 0, 1) ** 0.85
    falloff = 1.0 - np.clip((radius - 0.84) / 0.13, 0, 1) ** 1.5
    polar = np.interp((angle + np.pi) / (2 * np.pi) * 255.0, np.arange(256), gaussian_filter(rng.random(256) ** 2.0, 1.2, mode="wrap") * 2.2)
    dust_shape = np.exp(-(radius / 0.30) ** 2) * 0.75 + np.clip(polar, 0, 1) * np.exp(-((radius - 0.46) / 0.26) ** 2) * 0.95
    compose("racha", crack, weight, falloff, dust_shape, 7311, n / 2.0)


def fissure():
    h, w = 2048, 1024
    rng = np.random.default_rng(4407)
    py, px = np.mgrid[0:2:complex(h), -0.5:0.5:complex(w)]
    sheet = Sheet(h, w, lambda p: ((p[0] + 0.5) * (w - 1), p[1] / 2.0 * (h - 1)))
    # A linha entra e sai pelo centro para os trechos emendarem.
    knots = np.linspace(0, 2, 9)
    drift = rng.normal(0, 0.070, len(knots))
    drift[0] = drift[-1] = 0.0
    spine = []
    for k in range(len(knots) - 1):
        piece = jagged((drift[k], knots[k]), (drift[k + 1], knots[k + 1]), rng, 0.11, 3)
        spine.extend(piece if k == 0 else piece[1:])
    spine = np.array(spine)
    swell = 0.0
    for k in range(len(spine) - 1):
        swell = np.clip(swell + rng.normal(0, 0.22), -1, 1)
        width = 7.0 + 3.4 * swell
        a, b = sheet.to_pixel(spine[k]), sheet.to_pixel(spine[k + 1])
        sheet.brush.line([(a[0] * 2, a[1] * 2), (b[0] * 2, b[1] * 2)], fill=255, width=max(2, int(round(width * 2))))
    # Lascas em lente: uma segunda fresta sai da linha e volta a ela.
    for _ in range(9):
        k = rng.integers(2, len(spine) - 12)
        j = k + rng.integers(4, 10)
        side = rng.choice([-1, 1])
        mid = (spine[k] + spine[j]) * 0.5 + np.array([side * rng.uniform(0.035, 0.105), 0.0])
        sheet.crack(np.concatenate([jagged(spine[k], mid, rng, 0.14, 3), jagged(mid, spine[j], rng, 0.14, 3)[1:]]), 2.6, 2.0, rng)
    for _ in range(22):
        k = rng.integers(2, len(spine) - 2)
        heading = rng.choice([0.0, np.pi]) + rng.uniform(-0.95, 0.95)
        length = rng.uniform(0.06, 0.30)
        tip = spine[k] + length * np.array([np.cos(heading), np.sin(heading)])
        branch = jagged(spine[k], tip, rng, 0.12, 4)
        sheet.crack(branch, rng.uniform(1.4, 3.0), 0.7, rng)
        if rng.random() < 0.4:
            m = rng.integers(4, len(branch) - 3)
            heading += rng.choice([-1, 1]) * rng.uniform(0.5, 0.9)
            sheet.crack(jagged(branch[m], branch[m] + rng.uniform(0.03, 0.09) * np.array([np.cos(heading), np.sin(heading)]), rng, 0.12, 3), 1.1, 0.6, rng, 0.12)
    crack = sheet.result()
    order = np.argsort(spine[:, 1])
    line_x = gaussian_filter(np.interp(py[:, 0], spine[order, 1], spine[order, 0]), 30.0, mode="nearest")
    offset = np.abs(px - line_x[:, None])
    weight = np.clip(1.0 - offset / 0.15, 0, 1) ** 0.8
    falloff = 1.0 - np.clip((np.abs(px) - 0.40) / 0.085, 0, 1) ** 1.5
    along = spectral((h, 1), 1.6, 77)
    dust_shape = np.exp(-(offset / 0.16) ** 2) * (0.35 + 0.9 * along)
    compose("fenda", crack, weight, falloff, dust_shape, 4417, w / 1.0)


def ring():
    """Projetor da onda da fase 2: frente fina e rasgada, cauda em línguas."""
    n = 512
    py, px = np.mgrid[-1:1:complex(n), -1:1:complex(n)]
    radius = np.hypot(px, py)
    turn = (np.arctan2(py, px) + np.pi) / (2 * np.pi) * 1023.0

    def around(seed, beta, low_cut=0.0):
        return np.interp(turn, np.arange(1024), spectral((1024, 1), beta, seed, low_cut)[:, 0])

    edge = 0.80 + (around(1, 1.5) - 0.5) * 0.115 + (around(2, 1.0, 10.0) - 0.5) * 0.028
    strength = np.clip(around(3, 1.4) * 1.9 - 0.30, 0.0, 1.25)
    behind = edge - radius
    front = np.clip(1.0 + behind / 0.012, 0, 1) * np.exp(-np.maximum(behind, 0) / 0.058)
    grain = spectral((n, n), 1.3, 6, 3.0)
    tongues = np.clip(around(4, 1.0, 5.0) * 2.0 - 0.55, 0, 1) * (0.35 + 0.65 * grain)
    tail = (behind > 0) * np.exp(-np.maximum(behind, 0) / 0.13) * 0.20 * tongues
    value = np.clip((front * (0.55 + 0.45 * grain) + tail) * strength, 0, 1)
    # O atlas de projetores lê a textura como sRGB: grava-se a curva inversa.
    save("onda_anel.png", np.repeat((value ** (1.0 / 2.2))[..., None], 3, 2))


def groove():
    h, w = 512, 256
    rng = np.random.default_rng(3319)
    py, px = np.mgrid[0:1:complex(h), -1:1:complex(w)]
    wobble = (spectral((h, 1), 1.6, 5)[:, 0] - 0.5) * 0.16
    half = 0.105 + (spectral((h, 1), 1.3, 6)[:, 0] - 0.5) * 0.085
    offset = px - wobble[:, None]
    trench = np.clip((half[:, None] - np.abs(offset)) / 0.035, 0, 1)
    burr = np.exp(-((np.abs(offset) - half[:, None] - 0.035) / 0.035) ** 2)
    chatter = spectral((h, w), 1.0, 7, 6.0)
    scratch = np.zeros((h, w))
    for i in range(9):
        at = rng.uniform(-0.62, 0.62)
        scratch = np.maximum(scratch, np.exp(-((offset - at) / 0.011) ** 2) * (spectral((h, 1), 1.8, 20 + i) > rng.uniform(0.45, 0.7)))
    scratch *= 1.0 - trench
    height = -0.5 * trench * (0.75 + 0.5 * chatter) + 0.16 * burr * (0.4 + chatter) - 0.07 * scratch
    falloff = 1.0 - np.clip((np.abs(px) - 0.78) / 0.2, 0, 1)
    height *= falloff
    dust = np.clip(np.exp(-(offset / 0.42) ** 2) * (0.16 + 0.34 * chatter) + burr * 0.36, 0, 0.6) * falloff
    pale = np.array([0.66, 0.62, 0.55])
    dark = np.array([0.045, 0.040, 0.036])
    cut = np.clip(trench * 0.95 + scratch * 0.5, 0, 1)
    colour = pale[None, None, :] * (1 - cut[..., None]) + dark[None, None, :] * cut[..., None]
    alpha = np.clip(np.maximum(cut, dust), 0, 1)
    save("sulco_cor.png", np.concatenate([colour, alpha[..., None]], 2))
    save("sulco_normal.png", normal_from(height, h * 0.05))
    mask = np.clip(np.maximum(trench, burr) + scratch, 0, 1) * falloff
    save("sulco_mascara.png", np.stack([trench, trench, trench, mask], 2))


if __name__ == "__main__":
    smoke()
    crater()
    fissure()
    ring()
    groove()
