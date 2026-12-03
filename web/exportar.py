"""Exporta uma cópia do projeto para WebGL 2 com texturas adequadas à web."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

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
        if "process/size_limit=0" in settings:
            limit = 1024 if "personagens" in preset.parts or "galaxia" in preset.name else 512
            preset.write_text(settings.replace("process/size_limit=0", f"process/size_limit={limit}")
                              .replace("compress/mode=0", "compress/mode=1")
                              .replace("detect_3d/compress_to=1", "detect_3d/compress_to=0"))
    signatures = {"res://" + p.relative_to(project).as_posix(): hashlib.md5(p.read_bytes()).hexdigest()
                  for p in (project / "assets").rglob("*.glb")}
    (project / "render/fontes-web.json").write_text(json.dumps(signatures))
    subprocess.run(["godot", "--headless", "--import"], cwd=project, check=True)
    subprocess.run(["godot", "--headless", "--export-release", "Web", str(output / "jogo.html")], cwd=project, check=True)
