"""Fontes fotogramétricas CC0 e composição com o relevo de cinzel. Chamado por litologia.py."""

import concurrent.futures, hashlib, json
from pathlib import Path
from urllib.request import Request, urlopen
from PIL import Image
import numpy as np

D = Path(__file__).resolve().parent.parent
OUT = D / "fontes-pbr"
SCAN = {
    "rocha": ("rock_face_03", 0.87),
    "pedra_molhada": ("rock_face_03", 0.51),
    "pedra_talhada": ("sandstone_cracks", 0.67),
    "piso_arena": ("sandstone_cracks", 0.41),
}


def fetch():
    OUT.mkdir(exist_ok=True)

    def read(url):
        with urlopen(Request(url, headers={"User-Agent": "ViktorKav temple art study"}), timeout=35) as f:
            return f.read()

    def artist(asset):
        data = json.loads(read("https://api.polyhaven.com/files/" + asset))
        for channel in (("Diffuse", "nor_gl", "arm", "Displacement") if asset=="rock_face_03" else ("Diffuse", "nor_gl", "arm")):
            desc = data[channel]["2k"]["jpg"]
            file = OUT / (asset + "_" + channel + ".jpg")
            if file.exists() and hashlib.md5(file.read_bytes()).hexdigest() == desc["md5"]:
                continue
            contents = read(desc["url"])
            assert hashlib.md5(contents).hexdigest() == desc["md5"]
            file.write_bytes(contents)

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(artist, sorted({name for name, _ in SCAN.values()})))
    credit = {
        "licenca": "CC0",
        "url_licenca": "https://polyhaven.com/license",
        "fontes": [
            {"url": "https://polyhaven.com/a/rock_face_03", "autores": ["Dario Barresi", "Rico Cilliers"]},
            {"url": "https://polyhaven.com/a/sandstone_cracks", "autores": ["Rob Tuytel"]},
        ],
    }
    (OUT / "fontes.json").write_text(json.dumps(credit, ensure_ascii=False, indent=2) + "\n")


def apply(kind, color, normal, orm):
    if kind not in SCAN:
        return color, normal, orm
    name, w = SCAN[kind]

    def load(channel):
        im = Image.open(OUT / (name + "_" + channel + ".jpg")).convert("RGB")
        return np.asarray(im.resize((2048, 2048), Image.Resampling.LANCZOS), dtype="f") / 255

    photo = load("Diffuse")
    # Retain the temple's stone palette and the scan's spatial colour variation.
    lum = photo @ np.array([0.30, 0.55, 0.15], dtype="f")
    ratio = np.clip(lum / max(lum.mean(), 0.01), 0.34, 1.70)
    grain = photo / (np.maximum(0.045, lum)[:, :, None])
    color = color * (1 - w * 0.85 + w * 0.85 * ratio[:, :, None]) * (1 - w * 0.22 + w * 0.22 * grain)
    old = 2 * normal - 1
    scan = 2 * load("nor_gl") - 1
    ds = scan[:, :, :2] / np.maximum(0.21, scan[:, :, 2:])
    dg = old[:, :, :2] / np.maximum(0.22, old[:, :, 2:])
    slope = ds * (w * 1.12) + dg * (1 - 0.71 * w)
    n = np.concatenate((slope, np.ones_like(old[:, :, 2:])), axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    arm = load("arm")
    orm[:, :, 0] *= (1 - w) + w * arm[:, :, 0]
    orm[:, :, 1] = np.clip(orm[:, :, 1] + 0.47 * w * (arm[:, :, 1] - arm[:, :, 1].mean()), 0.09, 0.96)
    return color, 0.5 + n * 0.5, orm


if __name__ == "__main__":
    fetch()
