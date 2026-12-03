"""blender -b templo.blend -P renderizar.py -- rodada-01 [1 2 ...]. FOV vertical igual ao do Godot."""

import bpy, json, sys, time
from pathlib import Path
from mathutils import Vector

d = Path(__file__).resolve().parent.parent
args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else ["rodada-01"]
out = d / "renders" / args[0]
out.mkdir(parents=True, exist_ok=True)
data = json.loads((d.parents[1] / "jogo/assets/cenario/marcadores.json").read_text())
scene = bpy.context.scene
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "METAL"
prefs.refresh_devices()
for dev in prefs.devices:
    dev.use = dev.type == "METAL"
scene.cycles.device = "GPU"
for i in [int(a) - 1 for a in args[1:]] if args[1:] else range(6):
    pose = data["poses_critico"][i]
    scene.camera = bpy.data.objects["CAM_" + pose["nome"]]
    x, y, z = pose["hero"]
    bpy.data.objects["Escala_1m80"].location = (x, -z, y)
    scene.render.filepath = str(out / (pose["nome"] + ".png"))
    started = time.monotonic()
    bpy.ops.render.render(write_still=True)
    print("POSE", pose["nome"], round(time.monotonic() - started, 2), "segundos", flush=True)
