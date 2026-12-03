"""Reconstrói o .blend e o GLB com as texturas em assets/cenario/texturas.
Para reassar piso e rocha, execute atlas_da_pedra.py no Python de scratch/py.
"""

from pathlib import Path
import time, sys, os, json, struct
import bpy
from mathutils import Vector
from math import radians, tan, atan

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
import arquitetura, encaixes, fogo, figurantes
from pedraria import collection, object_in
from materiais import basic, stone, preview_cosmos, water_preview

R = D.parents[2]
# TEMPLO_JOGO aponta para um espelho do projeto durante a iteração; a entrega usa R/jogo.
# A 5ª passada (rocha_viva, paredao) ainda não foi validada: sem TEMPLO_JOGO, só instala em R/jogo
# e grava o templo.blend oficial com TEMPLO_INSTALAR=1. Ver ../ESTADO.md.
if "TEMPLO_JOGO" not in os.environ and os.environ.get("TEMPLO_INSTALAR") != "1":
    raise SystemExit("templo.py: defina TEMPLO_JOGO (espelho) ou TEMPLO_INSTALAR=1. Leia blender/cenario/ESTADO.md")
ASSETS = Path(os.environ.get("TEMPLO_JOGO", R / "jogo")) / "assets/cenario"
start = time.monotonic()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
cols = {
    k: collection(v)
    for k, v in [
        ("casca", "01 · Casca e margens"),
        ("entrada", "02 · Escadaria"),
        ("nave", "03 · Ordem arquitetônica"),
        ("piso", "04 · Via e arena"),
        ("altar", "05 · Abside"),
        ("agua", "06 · Água e céu"),
        ("encaixes", "07 · Encaixes"),
        ("triposg", "FUNDO_TRIPOSG"),
        ("colisao", "08 · Colisão"),
        ("prev", "PROVISORIO"),
        ("luz", "Estudo · luz, atmosfera e câmeras"),
    ]
}
m = {
    k: stone(k, ASSETS / "texturas")
    for k in ("rocha", "pedra_talhada", "piso_arena", "bronze", "pedra_molhada", "friso", "ceramica")
}
m["agua"] = basic("M_agua", (0.004, 0.013, 0.017), 0.16, 0.5)
m["nebulosa"] = basic("M_nebulosa", (0.03, 0.045, 0.07), 1)
m["ferro"] = basic("Estudo_basaltico", (0.061, 0.057, 0.049), 0.52, 0.33)
m["pano"] = basic("Estudo_tecido", (0.092, 0.043, 0.036), 0.9)
m["volume"] = fogo.chama()
m["carvao"] = basic("Estudo_carvao", (0.016, 0.007, 0.005), 0.86)
m["cera"] = basic("Estudo_cera", (0.58, 0.44, 0.28), 0.72)
for k, color, e in [("chama", (1, 0.26, 0.023), 7), ("brasa", (1, 0.66, 0.17), 13)]:
    m[k] = basic("Estudo_" + k, color)
    bs = m[k].node_tree.nodes.get("Principled BSDF")
    bs.inputs["Emission Color"].default_value = (*color, 1)
    bs.inputs["Emission Strength"].default_value = e
print("Geometria", flush=True)
arquitetura.build(m, cols)
data = encaixes.build(m, cols, None)
import pecas

pecas.assentar(data, cols, ASSETS, m)
import fundo_triposg

fundo_triposg.montar(data, cols, m)
import acabamento
acabamento.apply(m, cols, data)
print("Geometria e marcadores", round(time.monotonic() - start, 2), flush=True)
bpy.ops.object.select_all(action="DESELECT")
for k, col in cols.items():
    if k not in ("prev", "luz"):
        for ob in col.objects:
            ob.select_set(True)
# Use a scratch file and rename atomically so concurrent importers cannot load a partial GLB.
tmp = D.parent / "scratch/templo.glb"
tmp.parent.mkdir(exist_ok=True)
# Keep the tiled maps external. Godot can share their imports with other scene assets.
gltf = tmp.with_suffix(".gltf")
bpy.ops.export_scene.gltf(
    filepath=str(gltf),
    export_format="GLTF_SEPARATE",
    use_selection=True,
    export_animations=False,
    export_lights=False,
    export_cameras=False,
    export_vertex_color="ACTIVE",
    export_texcoords=True,
    export_keep_originals=True,
    export_shared_accessors=True,
)
doc = json.loads(gltf.read_text())
binary = (gltf.parent / doc["buffers"][0].pop("uri")).read_bytes()
for im in doc["images"]:
    path = Path(im["uri"])
    dest = ASSETS / "texturas" / path.name
    assert dest.is_file(), dest
    im["uri"] = "texturas/" + dest.name
payload = json.dumps(doc, separators=(",", ":")).encode()
payload += b" " * (-len(payload) % 4)
binary += bytes(-len(binary) % 4)
with tmp.open("wb") as fp:
    fp.write(struct.pack("<4sIII4s", b"glTF", 2, 28 + len(payload) + len(binary), len(payload), b"JSON"))
    fp.write(payload)
    fp.write(struct.pack("<I4s", len(binary), b"BIN\0"))
    fp.write(binary)
os.replace(tmp, ASSETS / "templo.glb")
markers = ASSETS / "marcadores.json"
published = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
if not markers.exists() or markers.read_text() != published:
    staged = markers.with_suffix(".json.tmp")
    staged.write_text(published)
    os.replace(staged, markers)
print("GLB", round(time.monotonic() - start, 2), flush=True)
figurantes.freeze(ASSETS.parent / "personagens/heroi.glb", "Escala_1m80", "idle", cols["prev"], 1.8)
figurantes.freeze(
    ASSETS.parent / "personagens/chefe.glb", "Escala_guardiao_ajoelhado", "kneel_idle", cols["prev"]
)

# The native study keeps the custom shader material names. The GLB uses their untextured slots.
for name, func, key in [("agua", water_preview, "agua"), ("teto_nebulosa", preview_cosmos, "nebulosa")]:
    old = m[key]
    original = old.name
    old.name = "Slot_" + key
    new = func()
    new.name = original
    bpy.data.objects[name].data.materials[0] = new
    if not old.users:
        bpy.data.materials.remove(old)
for ob in cols["colisao"].objects:
    ob.display_type = "WIRE"
    ob.hide_render = True
    ob.hide_set(True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "METAL"
prefs.refresh_devices()
for dev in prefs.devices:
    dev.use = dev.type == "METAL"
scene.cycles.device = "GPU"
scene.cycles.samples = 20
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 5
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 3
scene.cycles.volume_bounces = 1
scene.cycles.sample_clamp_indirect = 5
scene.world = bpy.data.worlds.new("Luz difusa da caverna")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.114, 0.143, 0.207, 1)
bg.inputs[1].default_value = 0.09
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "AgX"
scene.view_settings.exposure = -0.96
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.film_transparent = False


def light(name, kind, pos, color, power, size, target=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = power * (0.088 if kind == "AREA" else 1)
    ld.color = color
    if kind == "AREA":
        ld.shape = "DISK"
        ld.size = size
    if kind == "POINT":
        ld.shadow_soft_size = size
    ob = object_in(name, ld, cols["luz"])
    ob.location = pos
    if target is not None:
        ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()
    return ob


def bz(g):
    return (g[0], -g[2], g[1])


for i, fire in enumerate(data["fogos"]):
    x, y, z = bz(fire["position"])
    sz = fire["radius"] / 8
    light("Braseiro_%02d" % i, "POINT", (x, y, z + 0.4 * sz), (1, 0.317, 0.078), 1080 * sz**2, 0.28 * sz)
for i, (pos, dest, power, size, col) in enumerate(
    [
        ((-16, -74, 45), (4, -58, 2), 137000, 10, (0.56, 0.72, 1)),
        ((16, -47, 49), (-8, -30, 4), 131000, 11, (0.51, 0.73, 0.93)),
        ((-22, -2, 48), (7, 10, 1), 188000, 13, (0.56, 0.74, 1)),
        ((4, 32, 43), (-2, 54, 19), 190000, 9, (0.81, 0.78, 0.70)),
        ((-11, 54, 54), (1, 43, 20), 110000, 8, (0.62, 0.68, 1)),
        ((-27, 42, 18), (0, 52, 11), 41000, 8, (0.49, 0.66, 0.78)),
        ((4, -82, 17), (-15, -64, 11), 25000, 6, (0.55, 0.69, 0.83)),
    ]
):
    light("Clarabóia_%02d" % i, "AREA", pos, col, power, size, dest)
# A broad upper-wall bounce lets the moulded soffits be judged in the six Blender stills.
for i, yy in enumerate((-73, -28, 16)):
    light(
        "Rebote_de_inspecao_%02d" % i, "AREA", (7, yy - 2, 38), (0.67, 0.78, 1), 27300, 18, (0, yy + 4, 65)
    )
for name, pos, target, energy, color, angle in [
    ("Facho_na_bacia", (-8, -7, 60), (4, 4, -1), 59000, (0.52, 0.70, 1), 12),
    ("Facho_da_travessia", (9, -64, 56), (-2, -48, -1), 39000, (0.52, 0.73, 0.96), 9),
    ("Fresta_na_face", (-9, 32, 32), (0, 52, 28), 29000, (0.74, 0.84, 1), 47),
    ("Contorno_do_guardiao", (4, 12, 15), (0, 6, 5), 7800, (0.77, 0.72, 0.64), 49),
    ("Luz_do_portico", (-5, -83, 13), (-1, -87, 1), 3500, (0.56, 0.69, 0.92), 55),
]:
    lamp = light(name, "SPOT", pos, color, energy, 1.5, target)
    lamp.data.spot_size = radians(angle)
    lamp.data.spot_blend = 0.70
    lamp.data.shadow_soft_size = 1.5
# Thin, bounded volume lets light pools and the apse recede in depth.
bpy.ops.mesh.primitive_cube_add(size=2, location=(0, -20, 31))
fog = bpy.context.object
fog.name = "Névoa_do_estudo"
fog.scale = (44, 89, 37)
for c in list(fog.users_collection):
    c.objects.unlink(fog)
cols["luz"].objects.link(fog)
fog.display_type = "WIRE"
vol = bpy.data.materials.new("Estudo_nevoa")
vol.use_nodes = True
nt = vol.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
sc = nt.nodes.new("ShaderNodeVolumeScatter")
sc.inputs["Color"].default_value = (0.57, 0.67, 0.78, 1)
sc.inputs["Density"].default_value = 0.00155
sc.inputs["Anisotropy"].default_value = 0.38
nt.links.new(sc.outputs[0], out.inputs["Volume"])
fog.data.materials.append(vol)
# Filtration halation at flames, kept out of the game assets.
tree = bpy.data.node_groups.new("Difusão_do_fogo", "CompositorNodeTree")
scene.compositing_node_group = tree
tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
rl = tree.nodes.new("CompositorNodeRLayers")
gl = tree.nodes.new("CompositorNodeGlare")
gl.inputs["Type"].default_value = "Fog Glow"
gl.inputs["Quality"].default_value = "Medium"
if gl.inputs.get("Threshold"):
    gl.inputs["Threshold"].default_value = 2.1
if gl.inputs.get("Strength"):
    gl.inputs["Strength"].default_value = 0.22
oo = tree.nodes.new("NodeGroupOutput")
tree.links.new(rl.outputs["Image"], gl.inputs["Image"])
tree.links.new(gl.outputs["Image"], oo.inputs[0])
for i, pose in enumerate(data["poses_critico"]):
    cam = bpy.data.cameras.new(pose["nome"])
    cam.clip_start = 0.035
    cam.clip_end = 330
    cam.sensor_fit = "HORIZONTAL"
    cam.lens = cam.sensor_width / (2 * tan(radians(pose["fov"]) / 2) * 16 / 9)
    ob = object_in("CAM_" + pose["nome"], cam, cols["luz"])
    ob.location = bz(pose["position"])
    ob.rotation_euler = (Vector(bz(pose["target"])) - ob.location).to_track_quat("-Z", "Y").to_euler()
    if i == 0:
        scene.camera = ob
scene.unit_settings.system = "METRIC"
scene.render.use_persistent_data = True
for im in bpy.data.images:
    if im.filepath and im.source == "FILE" and not im.packed_file:
        im.pack()
bpy.ops.object.select_all(action="DESELECT")
bpy.ops.wm.save_as_mainfile(filepath=os.environ.get("TEMPLO_BLEND", str(D.parent / "templo.blend")), compress=True)
print("TEMPO_GERACAO", round(time.monotonic() - start, 2), flush=True)
