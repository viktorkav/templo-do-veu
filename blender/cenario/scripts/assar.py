"""Reconstrói os ladrilhos 2K. Uso: blender -b -P assar.py [-- material ...].

Os seis JPEGs fotogramétricos e a atribuição CC0 ficam em fontes-pbr/.
A composição métrica e o cinzel do friso são assados fora da cena de produção.
"""

from pathlib import Path
import shutil, subprocess, sys

D = Path(__file__).resolve().parent
args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
runner = D.parent / "scratch/py/bin/python"
if runner.exists():
    cmd = [str(runner)]
else:
    cmd = [
        shutil.which("uv") or "uv",
        "run",
        "--with",
        "numpy",
        "--with",
        "scipy",
        "--with",
        "pillow",
        "python",
    ]
if not (D.parent / "fontes-pbr/fontes.json").exists():
    subprocess.run(cmd + [str(D / "fotogrametria.py")], check=True)
if not args or any(name != "friso" for name in args):
    subprocess.run(cmd + [str(D / "litologia.py"), *args], check=True)
if not args or "friso" in args:
    subprocess.run(cmd + [str(D / "relevo_assado.py")], check=True)
