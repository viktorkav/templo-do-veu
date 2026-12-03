"""Exporta uma cópia do projeto para WebGL 2 preservando a qualidade visual da edição local."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

HERO_PROPS = ("idolo", "relevo", "portal", "estandarte")

def size_limit_for(preset: Path) -> int:
    name = preset.name.lower()
    parts = {p.lower() for p in preset.parts}
    if name == "margens.png.import":
        return 0
    is_orm = "_orm" in name or "_rm" in name or "-orm" in name
    if "galaxia" in name or "estrelas" in name:
        return 2048
    if "personagens" in parts:
        return 1024 if is_orm else 2048
    if "cenario" in parts and "texturas" in parts:
        return 1024 if is_orm else 2048
    if "props" in parts and any(h in name for h in HERO_PROPS):
        return 1024 if is_orm else 2048
    if "props" in parts:
        return 512 if is_orm else 1024
    return 1024

root = Path(__file__).resolve().parents[1]
output = root / "build" / "web"
output.mkdir(parents=True, exist_ok=True)
if not (root / "jogo/assets/cenario/templo.glb").is_file():
    raise SystemExit("Extraia o pacote de modelos em jogo/ antes de exportar.")

with tempfile.TemporaryDirectory(dir=output.parent) as temp:
    project = Path(temp) / "project"
    shutil.copytree(root / "jogo", project, ignore=shutil.ignore_patterns(".godot", ".git", ".DS_Store"))
    config = project / "project.godot"
    config.write_text(config.read_text().replace('"forward_plus"', '"gl_compatibility"'))
    for preset in project.rglob("*.import"):
        settings = preset.read_text()
        if 'importer="texture"' not in settings:
            continue
        name = preset.name.lower()
        if name == "margens.png.import":
            # Baked shore depth/height lookup must remain exact and lossless.
            continue
        limit = size_limit_for(preset)
        is_normal = "normal" in name or "relevo" in name and "veda_face" in name
        quality = 0.92 if is_normal else 0.88
        settings = re.sub(r"process/size_limit=\d+", f"process/size_limit={limit}", settings)
        settings = re.sub(r"compress/mode=\d+", "compress/mode=1", settings)
        settings = re.sub(r"compress/lossy_quality=[0-9.]+", f"compress/lossy_quality={quality}", settings)
        settings = re.sub(r"mipmaps/generate=(true|false)", "mipmaps/generate=true", settings)
        settings = re.sub(r"detect_3d/compress_to=\d+", "detect_3d/compress_to=0", settings)
        preset.write_text(settings)
    signatures = {"res://" + p.relative_to(project).as_posix(): hashlib.md5(p.read_bytes()).hexdigest()
                  for p in (project / "assets").rglob("*.glb")}
    (project / "render/fontes-web.json").write_text(json.dumps(signatures))
    subprocess.run(["godot", "--headless", "--import"], cwd=project, check=True)
    subprocess.run(["godot", "--headless", "--export-release", "Web", str(output / "jogo.html")], cwd=project, check=True)
