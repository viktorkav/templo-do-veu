extends Node3D
## Golpes do Guardião: clarão, poeira, lascas, faíscas e as marcas que ficam no piso.
## Cada momento da luta tem assinatura própria; pisadas, joelhos e a lâmina
## que raspa a laje saem da leitura dos ossos, sem depender do clipe.

## Cada batida avisa onde foi e com que força (0 a ~1): a câmera lê daqui o tranco.
## Os mesmos valores ficam em `ultimo_impacto` (onde, forca, relogio).
signal impacto(onde: Vector3, forca: float)

const Malhas := preload("res://render/golpe_malhas.gd")
const Voo := preload("res://render/golpe_voo.gdshader")
const DUST_SLOTS := 10
const DUST_COUNT := 28
const ROCK_SLOTS := 6
const ROCK_COUNT := 22
const SPARK_SLOTS := 4
const SPARK_COUNT := 56
const MARK_SLOTS := 14
const GROOVE_SLOTS := 16
const WARM := Color(1., .80, .56)
const WAVE_HEIGHT := 7.
const WAVE_REACH := 12.
const WAVE_ENERGY := 4.2
# A poeira fica numa camada própria: a luz do anel passa por baixo dela.
const DUST_LAYER := 64
const COLD := Color(.62, .80, 1.)
# Osso, altura em que conta como apoiado, tipo de batida.
const CONTACTS := [["pe_l", 1.02, "passo"], ["pe_r", 1.02, "passo"], ["canela_l", .78, "joelho"], ["canela_r", .78, "joelho"],
	["peito", 1.62, "tronco"], ["mascara", 1.10, "cabeca"], ["punho_l", .48, "punho"], ["ponta_veda", .10, "ponta"]]

var host: Node3D
var boss: Node3D
var floor_y := .016
var floor_layer := 8
var clock := 0.
var dust: Array[GPUParticles3D] = []
var rocks: Array[GPUParticles3D] = []
var sparks: Array[GPUParticles3D] = []
var next := {"dust": 0, "rocks": 0, "sparks": 0, "marks": 0, "grooves": 0}
var grit: GPUParticles3D
var trail: GPUParticles3D
var dust_mesh := QuadMesh.new()
var glow_mesh := QuadMesh.new()
var dust_look := ShaderMaterial.new()
var glow_look := ShaderMaterial.new()
var spark_look := ShaderMaterial.new()
var trail_look := ShaderMaterial.new()
var stone := StandardMaterial3D.new()
var paving := StandardMaterial3D.new()
var flash := OmniLight3D.new()
# O clarão chega aos atores por uma luz à parte, mais fraca, para o bronze não estourar.
var flash_actor := OmniLight3D.new()
var ultimo_impacto := {"onde": Vector3.ZERO, "forca": 0., "relogio": -99.}
var ashes: GPUParticles3D
const GAME_BODY_REST := .65
const GAME_ASH_DURATION := 3.4
const GAME_SWORD_REST := 1.7
const GAME_SWORD_FADE := .9

var death_age := 0.
var ash_start := -1.0
var ash_duration := 3.0
var ash_edge := 1.0
var ash_density := 1.0
var dust_ceiling := -1.0
var phase_embers: GPUParticles3D
var omen_at := Vector3.ZERO
var omen_radius := 0.
var omen_left := 0.
var omen_length := 1.
var flare := MeshInstance3D.new()
var flare_look := ShaderMaterial.new()
var flash_peak := 0.
var flash_time := .09
var flash_age := 9.
var parry_ring := MeshInstance3D.new()
var parry_ring_material := StandardMaterial3D.new()
var parry_ring_age := 0.0
var scrape_light := OmniLight3D.new()
var scrape_glow := MeshInstance3D.new()
var scrape_look := ShaderMaterial.new()
var chest_light := OmniLight3D.new()
var sky_beam := SpotLight3D.new()
var wave_light := SpotLight3D.new()
var tremor: Node
var phase_age := 99.
var phase_at := Vector3.ZERO
var marks: Array[Dictionary] = []
var grooves: Array[Decal] = []
var fields := {}
var queue: Array[Dictionary] = []
var tracked: Array[Dictionary] = []
var muted_until := 0.
var muted_at := Vector3.ZERO
var muted_radius := 0.
var last_tip := Vector3.INF
var groove_from := Vector3.INF
var wake_travel := 0.
var blast_age := 9.
var blast_power := 0.
var blast_at := Vector3.ZERO
var lens := true
# Luz assada média de cada quadrante do piso, lida do lightmap em uso.
var baked_floor: Array[Dictionary] = []

func prepare(render: Node3D, guardian: Node3D, arena_surfaces: Array, fallback_scenery: bool) -> void:
	host = render
	boss = guardian
	if fallback_scenery:
		floor_layer = 1
	var fumo: Texture2D = load("res://render/texturas/fumo.png")
	for look: ShaderMaterial in [dust_look, glow_look]:
		look.shader = preload("res://render/golpe_poeira.gdshader")
		look.set_shader_parameter("fumo", fumo)
		look.set_shader_parameter("floor_y", floor_y)
	glow_look.set_shader_parameter("tint", Color(.50, .56, .66))
	dust_mesh.material = dust_look
	glow_mesh.material = glow_look
	spark_look.shader = preload("res://render/golpe_faisca.gdshader")
	var streak := QuadMesh.new()
	streak.material = spark_look
	prepare_stone(arena_surfaces)
	for index in DUST_SLOTS:
		dust.append(emitter(DUST_COUNT, 4.4, dust_mesh, AABB(Vector3(-26, -1, -26), Vector3(52, 24, 52))))
		dust[index].layers = DUST_LAYER
	for index in ROCK_SLOTS:
		var chip := Malhas.shard(5501 + index * 37)
		chip.surface_set_material(0, stone)
		rocks.append(emitter(ROCK_COUNT, 12., chip, AABB(Vector3(-24, -1, -24), Vector3(48, 22, 48))))
	for index in SPARK_SLOTS:
		sparks.append(emitter(SPARK_COUNT, 1.15, streak, AABB(Vector3(-14, -1, -14), Vector3(28, 14, 28))))
	var pebble := Malhas.shard(7103)
	pebble.surface_set_material(0, stone)
	grit = emitter(64, 6.2, pebble, AABB(Vector3(-12, -2, -12), Vector3(24, 72, 24)))
	trail_look.shader = spark_look.shader
	trail_look.set_shader_parameter("gain", 11.)
	trail_look.set_shader_parameter("ember", Color(1., .50, .14))
	var scrape_streak := QuadMesh.new()
	scrape_streak.material = trail_look
	trail = emitter(128, 1.05, scrape_streak, AABB(Vector3(-14, -1, -14), Vector3(28, 12, 28)))
	trail.one_shot = false
	trail.explosiveness = 0.
	(trail.process_material as ShaderMaterial).set_shader_parameter("kind", 3)
	ashes = emitter(72, 2.6, scrape_streak, AABB(Vector3(-12, -1, -12), Vector3(24, 12, 24)))
	ashes.one_shot = false
	ashes.explosiveness = 0.
	(ashes.process_material as ShaderMaterial).set_shader_parameter("kind", 8)
	for lamp: OmniLight3D in [flash, flash_actor, scrape_light, chest_light]:
		lamp.shadow_enabled = false
		lamp.light_volumetric_fog_energy = .35
		lamp.omni_attenuation = 1.25
		lamp.hide()
		add_child(lamp)
	flash.light_cull_mask = 0xFFFFF & ~2
	flash_actor.light_cull_mask = 2
	flash_actor.light_specular = .35
	scrape_light.light_color = Color(1., .62, .30)
	scrape_light.omni_range = 9.
	chest_light.light_color = COLD
	# Fonte fria no peito, de alcance curto: longe dele a arena continua quente.
	chest_light.omni_range = 8.5
	chest_light.omni_attenuation = 2.2
	chest_light.light_volumetric_fog_energy = 2.4
	chest_light.light_specular = .9
	sky_beam.light_color = Color(.70, .84, 1.)
	sky_beam.spot_range = 44.
	sky_beam.spot_angle = 11.
	sky_beam.spot_angle_attenuation = .7
	sky_beam.spot_attenuation = .25
	sky_beam.light_volumetric_fog_energy = 10.
	sky_beam.rotation.x = -PI * .5
	sky_beam.hide()
	add_child(sky_beam)
	var card := QuadMesh.new()
	flare_look.shader = preload("res://render/golpe_clarao.gdshader")
	card.material = flare_look
	flare.mesh = card
	flare.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	flare.extra_cull_margin = 8.
	flare.hide()
	add_child(flare)
	var ring := TorusMesh.new()
	ring.inner_radius = 0.974
	ring.outer_radius = 1.0
	parry_ring_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	parry_ring_material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	parry_ring_material.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	ring.material = parry_ring_material
	parry_ring.mesh = ring
	parry_ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parry_ring.hide()
	add_child(parry_ring)
	var ember_card := QuadMesh.new()
	scrape_look.shader = flare_look.shader
	scrape_look.set_shader_parameter("colour", Color(1., .58, .24))
	ember_card.material = scrape_look
	scrape_glow.mesh = ember_card
	scrape_glow.scale = Vector3.ONE * 1.5
	scrape_glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	scrape_glow.extra_cull_margin = 4.
	scrape_glow.hide()
	add_child(scrape_glow)
	# A onda da troca de fase é luz de verdade: um anel projetado que corre o piso,
	# sobe pelos pés e acende a poeira, em vez de uma placa pintada.
	wave_light.light_projector = load("res://render/texturas/onda_anel.png")
	wave_light.light_color = Color(.44, .66, 1.)
	# No Godot 4.7 o projetor só é amostrado com a sombra ligada; sem projetores
	# de sombra (máscara 0) o passe sai vazio.
	wave_light.shadow_enabled = true
	wave_light.shadow_caster_mask = 0
	wave_light.light_cull_mask = 0xFFFFF & ~DUST_LAYER
	wave_light.spot_range = 60.
	wave_light.spot_attenuation = 0.
	wave_light.spot_angle_attenuation = .05
	wave_light.light_specular = .35
	wave_light.light_volumetric_fog_energy = 0.
	wave_light.rotation.x = -PI * .5
	wave_light.hide()
	add_child(wave_light)
	tremor = preload("res://render/refraction_patch.gd").new()
	get_viewport().add_child(tremor)
	tremor.prepare(true)
	prepare_marks()
	read_baked_floor()
	for entry: Array in CONTACTS:
		tracked.append({"bone": entry[0], "limit": entry[1], "kind": entry[2], "height": INF, "peak": 0., "at": Vector3.INF})
	clear()

func prepare_stone(arena_surfaces: Array) -> void:
	var albedo: Texture2D
	var relief: Texture2D
	for surface: ShaderMaterial in arena_surfaces:
		albedo = surface.get_shader_parameter("base_color")
		relief = surface.get_shader_parameter("cut_normal")
		if albedo != null:
			break
	if albedo == null and ResourceLoader.exists("res://assets/cenario/texturas/piso_arena_albedo.png"):
		albedo = load("res://assets/cenario/texturas/piso_arena_albedo.png")
	for look: StandardMaterial3D in [stone, paving]:
		look.albedo_texture = albedo
		look.albedo_color = Color(1., .98, .95)
		look.vertex_color_use_as_albedo = true
		look.roughness = .93
		look.metallic_specular = .32
		look.uv1_triplanar = true
		look.uv1_triplanar_sharpness = 4.
		look.emission_enabled = true
		look.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
		look.emission_texture = albedo
		look.emission = Color(.02, .022, .026)
		if relief != null:
			look.normal_enabled = true
			look.normal_texture = relief
			look.normal_scale = .8
	# A face pisada das lajes soltas acompanha o piso em volta; a quebra é que clareia.
	paving.albedo_color = Color(.80, .79, .78)
	stone.uv1_scale = Vector3.ONE * .11
	stone.uv1_offset = Vector3(.37, .21, .53)
	paving.uv1_world_triplanar = true
	paving.uv1_scale = Vector3.ONE * .085

func read_baked_floor() -> void:
	baked_floor.clear()
	if host == null or host.mapped.is_empty() or not FileAccess.file_exists("res://render/texturas/lightmaps.json"):
		return
	var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://render/texturas/lightmaps.json"))
	var size := int(manifest.atlas)
	var pixels := FileAccess.get_file_as_bytes("res://render/texturas/lightmaps.bin").decompress(size * size * 4 * int(manifest.pages), FileAccess.COMPRESSION_DEFLATE)
	for mesh: MeshInstance3D in host.mapped:
		var key := String(mesh.name)
		if not key.to_lower().begins_with("arena_pavimento") or not manifest.users.has(key):
			continue
		var user: Array = manifest.users[key]
		var from := Vector2i(int(float(user[1]) * size), int(float(user[2]) * size))
		var side := int(float(user[3]) * size)
		var page := int(user[0]) * size * size * 4
		var total := Vector3.ZERO
		var count := 0
		for y in range(from.y, from.y + side, 2):
			for x in range(from.x, from.x + side, 2):
				var i := page + 4 * (y * size + x)
				var texel := Vector3(pixels[i], pixels[i + 1], pixels[i + 2]) / 255.
				if texel.x + texel.y + texel.z > .004:
					total += texel
					count += 1
		if count > 0:
			var mean := total / count
			baked_floor.append({"centre": (mesh.global_transform * mesh.get_aabb()).get_center(), "light": Color(mean.x, mean.y, mean.z)})

func bounce_at(point: Vector3) -> Color:
	var best := INF
	var light := Color.BLACK
	for entry: Dictionary in baked_floor:
		var distance := (entry.centre as Vector3).distance_squared_to(point)
		if distance < best:
			best = distance
			light = entry.light
	if is_finite(best):
		return light
	if host != null and host.probes != null:
		var sampled: Color = host.probes.at(point + Vector3.UP * .4)
		return Color(sampled.r, sampled.g, sampled.b) * 1.75
	return Color(.05, .055, .065)

func emitter(amount: int, lifetime: float, pass_mesh: Mesh, bounds: AABB) -> GPUParticles3D:
	var particles := GPUParticles3D.new()
	var motion := ShaderMaterial.new()
	motion.shader = Voo
	motion.set_shader_parameter("floor_y", floor_y)
	particles.process_material = motion
	particles.amount = amount
	particles.lifetime = lifetime
	particles.one_shot = true
	particles.explosiveness = 1.
	particles.emitting = false
	particles.fixed_fps = 60
	particles.interpolate = false
	particles.local_coords = false
	particles.draw_pass_1 = pass_mesh
	particles.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	particles.visibility_aabb = bounds
	particles.hide()
	add_child(particles)
	return particles

func prepare_marks() -> void:
	var names := ["racha", "fenda", "sulco"]
	var library := {}
	for label: String in names:
		var prefix := "res://render/texturas/" + label
		library[label] = [load(prefix + "_cor.png"), load(prefix + "_normal.png"), load(prefix + "_mascara.png")]
	set_meta("texturas", library)
	fields = {
		"cratera": [Malhas.crater(1., 311), Malhas.crater(1., 977)],
		"fenda": [Malhas.seam(3.6, 1.9, 127), Malhas.seam(3.6, 1.9, 541)],
		"lamina": [Malhas.seam(6.2, 1.25, 733)],
	}
	for list: Array in fields.values():
		for mesh: ArrayMesh in list:
			mesh.surface_set_material(0, paving)
	for index in MARK_SLOTS:
		var relief := Decal.new()
		var ink := Decal.new()
		for layer: Decal in [relief, ink]:
			layer.cull_mask = floor_layer
			layer.upper_fade = .3
			layer.lower_fade = .3
			layer.normal_fade = .25
			layer.hide()
			add_child(layer)
		relief.albedo_mix = 0.
		ink.albedo_mix = 1.
		var rubble := MeshInstance3D.new()
		rubble.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		rubble.hide()
		add_child(rubble)
		marks.append({"relief": relief, "ink": ink, "rubble": rubble, "born": -99., "glow": 0., "rise": 1.})
	for index in GROOVE_SLOTS:
		var cut := Decal.new()
		cut.cull_mask = floor_layer
		cut.texture_albedo = library.sulco[0]
		cut.texture_normal = library.sulco[1]
		cut.upper_fade = .3
		cut.lower_fade = .3
		cut.normal_fade = .25
		cut.hide()
		add_child(cut)
		grooves.append(cut)

# ---------------------------------------------------------------- emissão

func configure_film(ash: Dictionary, dust_height: float) -> void:
	dust_ceiling = dust_height
	if ash.is_empty():
		return
	ash_start = ash.get("inicio_s", -1.0)
	ash_duration = ash.get("duracao_s", 3.0)
	ash_edge = ash.get("borda", 1.0)
	ash_density = ash.get("particulas", 1.0)
	ashes.amount = maxi(72, ceili(72.0 * ash_density))
	var mesh := QuadMesh.new()
	var look := trail_look.duplicate() as ShaderMaterial
	look.set_shader_parameter("gain", 11.0 * float(ash.get("brilho_particulas", 1.0)))
	mesh.material = look
	ashes.draw_pass_1 = mesh

func take(pool: Array, key: String) -> GPUParticles3D:
	var chosen: GPUParticles3D = pool[next[key]]
	next[key] = (next[key] + 1) % pool.size()
	return chosen

func fire(particles: GPUParticles3D, at: Vector3, count: int, settings: Dictionary) -> void:
	var motion := particles.process_material as ShaderMaterial
	for key: String in ["kind", "power", "heading", "spread", "span", "stagger", "opacity", "dust_scale", "dust_ceiling"]:
		if settings.has(key):
			motion.set_shader_parameter(key, settings[key])
	particles.amount_ratio = clampf(float(count) / particles.amount, .04, 1.)
	particles.global_position = at
	particles.show()
	particles.restart()
	particles.emitting = true

func puff(kind: int, at: Vector3, count: int, power: float, settings := {}, dust_scale := 1.0) -> void:
	if dust_scale <= 0.0:
		return
	var particles := take(dust, "dust")
	particles.draw_pass_1 = glow_mesh if settings.get("glow", false) else dust_mesh
	var merged := {"kind": kind, "power": power, "heading": Vector3.ZERO, "spread": 0., "span": 1., "stagger": 0., "opacity": .50}
	merged.merge(settings, true)
	merged.dust_scale = dust_scale
	if dust_ceiling > 0.0:
		merged.dust_ceiling = dust_ceiling
	merged.opacity = float(merged.opacity) * sqrt(dust_scale)
	fire(particles, Vector3(at.x, floor_y, at.z), maxi(1, roundi(count * dust_scale)), merged)

func debris(at: Vector3, count: int, power: float, push := Vector3.ZERO, stagger := 0., at_contact := false) -> void:
	var left := count
	var origin := at if at_contact else Vector3(at.x, floor_y, at.z)
	while left > 0:
		var share := mini(left, ROCK_COUNT)
		fire(take(rocks, "rocks"), origin, share, {"kind": 2, "power": power, "heading": push, "spread": 1. if push != Vector3.ZERO else 0., "stagger": stagger})
		left -= share

func spray(at: Vector3, count: int, power: float, heading := Vector3.UP, spread := .9, cold := false, seconds := 1.15) -> void:
	spark_look.set_shader_parameter("ember", Color(.42, .66, 1.) if cold else Color(1., .42, .10))
	var particles := take(sparks, "sparks")
	particles.lifetime = seconds
	fire(particles, at, count, {"kind": 3, "power": power, "heading": heading.normalized(), "spread": spread, "stagger": .045})

func light_up(at: Vector3, colour: Color, energy: float, reach: float, seconds := .09, glare := true) -> void:
	flash.light_color = colour
	flash.omni_range = reach
	flash.global_position = at
	flash_actor.light_color = colour
	flash_actor.omni_range = reach
	flash_actor.global_position = at
	flash_actor.show()
	flash_peak = energy
	flash_time = seconds
	flash_age = 0.
	flare.global_position = at
	flare.scale = Vector3.ONE * reach * .26
	flare_look.set_shader_parameter("colour", colour)
	flash.show()
	flare.visible = glare
	advance_flash(0.)

func shake(at: Vector3, strength: float) -> void:
	ultimo_impacto = {"onde": at, "forca": strength, "relogio": clock}
	impacto.emit(at, strength)
	var camera := get_viewport().get_camera_3d()
	if camera != null and camera.has_method("kick") and camera.get("directed_impacts") != true:
		camera.contact_point = at
		camera.contact_left = .26
		camera.kick(strength / (1. + camera.global_position.distance_to(at) * .045))

func later(seconds: float, action: Callable) -> void:
	queue.append({"at": clock + seconds, "do": action})

func ambient_at(point: Vector3) -> void:
	# Poeira e pedra solta recebem o rebote assado que o piso guarda no lightmap.
	var lift := bounce_at(point)
	for look: ShaderMaterial in [dust_look, glow_look]:
		look.set_shader_parameter("ambient", Vector3(lift.r, lift.g, lift.b))
	for look: StandardMaterial3D in [stone, paving]:
		look.emission = lift

func mute(at: Vector3, radius: float, seconds := .45) -> void:
	muted_at = at
	muted_radius = radius
	muted_until = clock + seconds

# ------------------------------------------------------------------ marcas

func stamp(label: String, at: Vector3, direction: Vector3, size: Vector2, rubble := "", glow := 0.) -> void:
	var slot: Dictionary = marks[next.marks]
	next.marks = (next.marks + 1) % marks.size()
	var library: Dictionary = get_meta("texturas")
	var maps: Array = library[label]
	var relief: Decal = slot.relief
	var ink: Decal = slot.ink
	var heading := direction.slide(Vector3.UP)
	heading = Vector3.FORWARD if heading.length_squared() < .0001 else heading.normalized()
	var facing := Basis.looking_at(heading, Vector3.UP)
	relief.texture_albedo = maps[2]
	relief.texture_normal = maps[1]
	ink.texture_albedo = maps[0]
	ink.texture_emission = maps[2] if glow > 0. else null
	ink.emission_energy = glow
	for layer: Decal in [relief, ink]:
		layer.size = Vector3(size.x, .6, size.y)
		layer.global_transform = Transform3D(facing, Vector3(at.x, floor_y - .04, at.z))
		layer.modulate = Color(1., 1., 1., 0.)
		layer.show()
	if glow > 0.:
		ink.modulate = Color(.55, .76, 1., 0.)
	var piece: MeshInstance3D = slot.rubble
	piece.visible = not rubble.is_empty()
	if piece.visible:
		var options: Array = fields[rubble]
		piece.mesh = options[next.marks % options.size()]
		var reach := size.x * .5 if rubble == "cratera" else 1.
		piece.global_transform = Transform3D(facing.scaled(Vector3(reach, .02, reach)), Vector3(at.x, floor_y, at.z))
		slot.reach = reach
		slot.facing = facing
	slot.born = clock
	slot.glow = glow
	slot.rise = 0.

func advance_marks() -> void:
	for slot: Dictionary in marks:
		var age: float = clock - float(slot.born)
		if age > 9. or float(slot.rise) >= 1. and float(slot.glow) <= 0.:
			continue
		# As rachaduras abrem em três quadros; a laje sobe, passa do ponto e assenta.
		var open := clampf(age / .05, 0., 1.)
		(slot.relief as Decal).modulate.a = open
		(slot.ink as Decal).modulate.a = open
		var piece: MeshInstance3D = slot.rubble
		if piece.visible and slot.has("facing"):
			var t := clampf(age / .16, 0., 1.)
			var lift := 1. - pow(1. - t, 3.) + sin(t * PI) * .22
			var reach: float = slot.reach
			piece.global_basis = (slot.facing as Basis).scaled(Vector3(reach, maxf(.02, lift * reach), reach))
			slot.rise = t
		else:
			slot.rise = open
		if float(slot.glow) > 0.:
			(slot.ink as Decal).emission_energy = float(slot.glow) * (.10 + .90 * exp(-age * 1.5)) * (1. - smoothstep(6., 9., age))

func gouge(from: Vector3, to: Vector3, width: float) -> void:
	var cut := grooves[next.grooves]
	next.grooves = (next.grooves + 1) % grooves.size()
	var run := (to - from).slide(Vector3.UP)
	if run.length() < .05:
		return
	var middle := (from + to) * .5
	cut.size = Vector3(width, .6, run.length() + width * .7)
	cut.global_transform = Transform3D(Basis.looking_at(run.normalized(), Vector3.UP), Vector3(middle.x, floor_y - .04, middle.z))
	cut.show()

# ----------------------------------------------------------------- golpes

func boss_dust_scale() -> float:
	if boss == null or not boss.directed:
		return 1.0
	if boss.state == "leap" and boss.directed_cinematic_jump and not boss.directed_dust_explicit:
		return 0.22
	return boss.directed_dust

func event(which: StringName, where: Vector3, direction: Vector3, measure: float) -> void:
	var ground := Vector3(where.x, floor_y, where.z)
	var aim := direction.slide(Vector3.UP)
	aim = Vector3.FORWARD if aim.length_squared() < .0001 else aim.normalized()
	match which:
		&"boss_hit":
			strike_feedback(where, measure)
		&"boss_mask_hit":
			spray(where, 56, 1.65, Vector3.UP, 1.55, true, 1.4)
			debris(where, 26, 0.82, Vector3.ZERO, 0.0, true)
			light_up(where, Color("#b6dfff"), 19.0, 9.4, 0.15)
		&"hero_hit":
			spray(where, 30, .62, Vector3.UP, 1.4)
			light_up(where, WARM, 5.5, 6.5, .075)
		&"slam":
			slam(ground, aim, boss_dust_scale())
		&"sweep_pass":
			sweep(where, aim, boss_dust_scale())
		&"leap":
			leap(ground, aim, measure, boss_dust_scale())
		&"phase2":
			second_phase(ground)
		&"death_impact":
			if boss != null and boss.death_clip == "death_prostrado":
				thud("tronco", ground, 6.0, {})
			else:
				fall_of_blade(ground, aim)

func strike_feedback(at: Vector3, accent: float) -> void:
	if accent >= 3.0:
		spray(at, 56, 1.48, Vector3.UP, 1.5)
		debris(at, 32, 0.82, Vector3.ZERO, 0.0, true)
		light_up(at, Color("#fff0cf"), 21.0, 9.0, 0.16)
	elif accent >= 2.0:
		spray(at, 53, 1.22, Vector3.UP, 1.3, true)
		debris(at, 24, 0.82, Vector3.ZERO, 0.0, true)
		light_up(at, Color("#e1eaff"), 14.0, 8.4, 0.14)
	else:
		spray(at, 34, 0.72, Vector3.UP, 1.0)
		debris(at, 9, 0.38, Vector3.ZERO, 0.0, true)
		light_up(at, WARM, 8.5, 6.4, 0.095)

func parry_feedback(at: Vector3) -> void:
	spray(at, 56, 1.65, Vector3.UP + Vector3.RIGHT * 0.6, 1.5, false, 1.55)
	spray(at, 48, 1.4, Vector3.UP - Vector3.RIGHT * 0.6, 1.4, false, 1.45)
	light_up(at, Color("#fff3de"), 16.0, 8.8, 0.11)
	parry_ring.global_position = at
	parry_ring_age = 0.0
	parry_ring.show()
	update_parry_ring(0.0, get_viewport().get_camera_3d())

func update_parry_ring(delta: float, eye: Camera3D) -> void:
	if not parry_ring.visible or eye == null:
		return
	parry_ring_age += delta
	var phase := parry_ring_age / 0.12
	if phase >= 1.0:
		parry_ring.hide()
		return
	var towards := eye.global_position - parry_ring.global_position
	if towards.length_squared() < 0.01:
		return
	var radius := lerpf(0.25, 1.28, 1.0 - pow(1.0 - phase, 2.0))
	var up := Vector3.FORWARD if absf(towards.normalized().dot(Vector3.UP)) > 0.99 else Vector3.UP
	parry_ring.global_basis = (Basis.looking_at(towards, up) * Basis(Vector3.RIGHT, PI * 0.5)).scaled(Vector3.ONE * radius)
	parry_ring_material.albedo_color = Color(1.0, 0.83, 0.61, 0.52 * (1.0 - phase))

func potion_feedback(at: Vector3) -> void:
	spray(at, 18, 0.29, Vector3.UP, 0.95)
	light_up(at, Color("#ffcc77"), 2.4, 2.7, 0.34, false)

func blast(at: Vector3, power: float) -> void:
	blast_at = at
	blast_power = power
	blast_age = 0.
	if host != null:
		host.impact.global_position = at
		host.water_material.set_shader_parameter("shock", Vector4(at.x, power, at.z, host.age))

func slam(at: Vector3, aim: Vector3, dust_scale := 1.0) -> void:
	ambient_at(at)
	mute(at, 3.5)
	var floor_only: bool = boss != null and boss.directed
	if not floor_only:
		light_up(at + Vector3.UP * 1.1, WARM, 22., 17., .095)
	shake(at, .55)
	blast(at, 1.04)
	stamp("racha", at, aim.rotated(Vector3.UP, 1.1), Vector2(5.4, 5.4), "cratera")
	# Anel rasteiro que corre a arena, coluna no contato e um véu fino por cima.
	puff(0, at, 28, 1.5, {"opacity": .70}, dust_scale)
	puff(1, at, 16, 1.25, {"opacity": .62}, dust_scale)
	puff(7, at, 8, 1.3, {"opacity": .32}, dust_scale)
	debris(at, 44, 1.1, aim * .22)
	if not floor_only:
		spray(at + Vector3.UP * .35, 44, 1.0, (Vector3.UP + aim * .6), .85)
	# A fissura corre pela laje à frente do punho, trecho a trecho.
	for index in 3:
		var centre := at + aim * (3.6 + index * 3.5)
		later(.11 + index * .07, func() -> void:
			stamp("fenda", centre, aim, Vector2(1.9, 3.75), "fenda")
			puff(6, centre, 10, 1.05, {"opacity": .80, "heading": Vector3.UP, "spread": .9}, dust_scale)
			debris(centre, 9, .62, aim * .3)
			if not floor_only:
				spray(centre + Vector3.UP * .15, 9, .50, Vector3.UP + aim * .5, 1.1)
				light_up(centre + Vector3.UP * .8, WARM, 5., 8., .07, false))

func sweep(at: Vector3, aim: Vector3, dust_scale := 1.0) -> void:
	ambient_at(at)
	var ground := Vector3(at.x, floor_y, at.z)
	shake(ground, .16)
	blast(ground + Vector3.UP * (at.y - floor_y), .5)
	# O fio passa rente ao piso: o ar arrasta a poeira em leque.
	var side := aim.cross(Vector3.UP)
	for index in 3:
		var centre := ground + aim.rotated(Vector3.UP, (index - 1) * .5) * -1.6
		puff(6, centre, 9, 1.25, {"opacity": .66, "heading": side, "spread": 3.2}, dust_scale)

func leap(at: Vector3, aim: Vector3, reach: float, dust_scale := 1.0) -> void:
	ambient_at(at)
	mute(at, 7.5, .6)
	var floor_only: bool = boss != null and boss.directed
	if not floor_only:
		light_up(at + Vector3.UP * 1.4, Color(1., .86, .68), 28., 20., .10)
	shake(at, .70)
	blast(at, 1.32)
	stamp("racha", at, aim.rotated(Vector3.UP, -.7), Vector2(8.2, 8.2), "cratera")
	puff(0, at, 28, 1.9, {"opacity": .74}, dust_scale)
	puff(1, at, 18, 1.7, {"opacity": .66}, dust_scale)
	puff(7, at, 10, 1.8, {"opacity": .34}, dust_scale)
	later(.07, func() -> void: puff(0, at, 22, 1.1, {"opacity": .70}, dust_scale))
	debris(at, 66, 1.35)
	if not floor_only:
		spray(at + Vector3.UP * .4, 50, 1.15, Vector3.UP, 1.3)
	rain(at, 1.3)
	if boss != null and boss.has_rig():
		var tip: Vector3 = boss.visual.bone("ponta_veda")
		if tip.y - floor_y < .6 and tip.distance_to(at) < reach * 1.6:
			later(.03, func() -> void:
				stamp("fenda", tip, aim.rotated(Vector3.UP, .4), Vector2(1.5, 3.2), "")
				if not floor_only:
					spray(Vector3(tip.x, floor_y + .15, tip.z), 26, .9)
				puff(6, tip, 8, 1., {"opacity": .74}, dust_scale))

func second_phase(at: Vector3) -> void:
	ambient_at(at)
	mute(at, 3.)
	phase_at = at
	phase_age = 0.
	shake(at, .47)
	blast(at, .88)
	light_up(at + Vector3.UP * 1., COLD, 11., 11., .11)
	stamp("racha", at, Vector3.FORWARD, Vector2(3.6, 3.6), "", 5.)
	spray(at + Vector3.UP * .2, 20, .7)
	debris(at, 12, .6)
	puff(0, at, 28, 1.25, {"opacity": .60, "glow": true})
	later(.16, func() -> void: puff(0, at, 22, .8, {"opacity": .52, "glow": true}))
	wave_light.global_position = Vector3(at.x, floor_y + WAVE_HEIGHT, at.z)
	wave_light.show()
	chest_light.show()
	sky_beam.show()
	advance_phase(0.)

func fall_of_blade(at: Vector3, aim: Vector3) -> void:
	var centre := at
	var axis := aim
	if boss != null and boss.has_rig():
		var tip: Vector3 = boss.visual.bone("ponta_veda")
		var hilt: Vector3 = boss.visual.bone("mao_d_arma")
		var run := (tip - hilt).slide(Vector3.UP)
		if run.length() > 1.:
			axis = run.normalized()
			centre = (tip + hilt) * .5
	centre.y = floor_y
	ambient_at(centre)
	mute(centre, 4.)
	light_up(centre + Vector3.UP * .7, WARM, 7., 11., .085, false)
	shake(centre, .5)
	blast(centre, 1.2)
	stamp("fenda", centre, axis, Vector2(1.5, 6.6), "lamina")
	puff(4, centre, 20, 1.0, {"opacity": .58, "heading": axis, "span": 6.2, "stagger": .10})
	debris(centre, 24, .8)
	for step: float in [-.38, 0., .38]:
		spray(centre + axis * step * 6. + Vector3.UP * .15, 18, .8, Vector3.UP, 1.5)
	rain(centre, 1.2)

func rain(at: Vector3, power: float, ceiling := 99.) -> void:
	var height := 43.
	if host != null:
		for span: AABB in host.overhead_spans:
			if at.z >= span.position.z and at.z <= span.end.z:
				height = clampf(span.end.y - at.y, 16., 65.)
				break
	height = minf(height, ceiling)
	grit.lifetime = sqrt(2. * height / 17.) + 1.6
	fire(grit, Vector3(at.x, floor_y, at.z), 64, {"kind": 5, "power": power, "span": height})

func thud(kind: String, at: Vector3, speed: float, entry: Dictionary) -> void:
	if clock < muted_until and at.distance_to(muted_at) < muted_radius:
		return
	var force := clampf(speed / 6., .35, 1.5)
	var dust_scale := boss_dust_scale()
	ambient_at(at)
	match kind:
		"passo":
			var toe: Vector3 = boss.visual.bone("ponta_" + String(entry.bone))
			var sole := Vector3((at.x + toe.x) * .5, floor_y, (at.z + toe.z) * .5)
			puff(6, sole, 10, 1.15 + .35 * force, {"opacity": .58}, dust_scale)
			debris(sole, 5, .42)
			shake(sole, .05 + .05 * force)
		"joelho":
			puff(6, at, 10, 1.2 + .2 * force, {"opacity": .62}, dust_scale)
			debris(at, 10, .6)
			stamp("racha", at, Vector3.FORWARD.rotated(Vector3.UP, speed), Vector2(2.6, 2.6), "")
			spray(at + Vector3.UP * .12, 8, .45, Vector3.UP, 1.4)
			shake(at, .20 * force)
		"tronco":
			var hips: Vector3 = boss.visual.bone("bacia")
			var axis := (at - hips).slide(Vector3.UP).normalized()
			puff(4, at, 18, 1.2, {"opacity": .56, "heading": axis, "span": 5.5, "stagger": .08}, dust_scale)
			puff(7, at, 5, 1.0, {"opacity": .20}, dust_scale)
			debris(at, 16, .8)
			stamp("racha", at, axis, Vector2(4.4, 4.4), "")
			spray(at + Vector3.UP * .15, 14, .55, Vector3.UP + axis * .4, 1.4)
			shake(at, .36)
			blast(at, .9)
		"cabeca":
			puff(6, at, 10, 1.1, {"opacity": .62}, dust_scale)
			debris(at, 6, .5)
			shake(at, .12)
		"ponta":
			# A ponta da lâmina crava na laje: lasca, risco de faísca e um estalo de luz.
			spray(at + Vector3.UP * .08, 22, .62, Vector3.UP, 1.2)
			puff(6, at, 6, .7, {"opacity": .60}, dust_scale)
			debris(at, 6, .5)
			stamp("fenda", at, Vector3.FORWARD.rotated(Vector3.UP, speed * 1.7), Vector2(.9, 1.8), "")
			light_up(at + Vector3.UP * .4, Color(1., .66, .34), 3.2, 6., .07, false)
			shake(at, .08 * force)
		"punho":
			puff(6, at, 9, 1., {"opacity": .66}, dust_scale)
			debris(at, 5, .45)
			shake(at, .10 * force)

# --------------------------------------------------------------- por quadro

func update(delta: float) -> void:
	clock += delta
	while not queue.is_empty() and float(queue[0].at) <= clock:
		var entry: Dictionary = queue.pop_front()
		(entry.do as Callable).call()
	advance_flash(delta)
	advance_marks()
	advance_omen(delta)
	advance_death(delta)
	if phase_age < 3.:
		advance_phase(delta)
	if boss != null and (boss.state == "phase2" or boss.directed_phase_light > 0.0 or phase_embers != null):
		update_phase_aura()
	var eye := get_viewport().get_camera_3d()
	update_parry_ring(delta, eye)
	if eye != null and host != null:
		blast_age += delta
		if blast_age < .17 and lens:
			host.shock_blur.place(eye, blast_at + Vector3.UP * .7, Vector2(3.8, 2.8) * blast_power, blast_power * exp(-blast_age * 20.), host.age)
		else:
			host.shock_blur.hide()
	if boss != null and boss.has_rig():
		# Quadro repetido (captura parada) não mede velocidade nem apaga o rastro.
		if delta > 0.:
			follow_blade(delta)
			follow_contacts(delta)
	else:
		trail.emitting = false
		scrape_light.hide()
		scrape_glow.hide()

## Aviso do salto sem interface: o teto solta pó e grão sobre o ponto de queda e a
## sombra do Guardião fecha no piso até ele chegar.
func omen(at: Vector3, radius: float, seconds: float) -> void:
	omen_at = Vector3(at.x, floor_y, at.z)
	omen_radius = maxf(2.5, radius)
	omen_length = maxf(.05, seconds)
	omen_left = omen_length
	ambient_at(omen_at)
	rain(omen_at, clampf(radius / 6., .5, 1.), 7.)

func advance_omen(delta: float) -> void:
	if omen_left <= 0. or host == null:
		return
	omen_left -= delta
	if omen_left <= 0.:
		host.contact_shade.omen(omen_at, 0., 0.)
		return
	var t := 1. - omen_left / omen_length
	host.contact_shade.omen(omen_at, omen_radius * lerpf(1.9, 1.05, t), lerpf(.12, .82, t * t))

## Morte: depois que o corpo assenta, a pedra vira cinza de cima para baixo.
func set_dissolve(amount: float) -> void:
	if boss == null or not boss.has_rig() or boss.visual.model == null:
		return
	var model: Node3D = boss.visual.model
	for look: ShaderMaterial in model.get_meta("cinza", []):
		look.set_shader_parameter("dissolve", amount)
		look.set_shader_parameter("dissolve_floor", floor_y)
		if ash_edge != 1.0:
			look.set_shader_parameter("dissolve_edge_gain", ash_edge)
	for piece: MeshInstance3D in model.get_meta("some", []):
		piece.visible = amount < .35
	if host != null:
		host.contact_shade.set_gain(boss, 1. - smoothstep(.2, .9, amount))

func game_death_tail() -> float:
	return GAME_BODY_REST + GAME_ASH_DURATION + GAME_SWORD_REST + GAME_SWORD_FADE

func advance_death(delta: float) -> void:
	if boss == null or not boss.has_rig():
		return
	if boss.state != "death":
		if death_age > 0.:
			death_age = 0.
			set_dissolve(0.)
			if not boss.directed and boss.visual.weapon != null:
				boss.visual.weapon.transparency = 0.
			ashes.emitting = false
		return
	death_age = boss.elapsed if boss.directed else death_age + delta
	var settle: float = ash_start if ash_start >= 0.0 else boss.death_duration() * 0.82
	var duration := ash_duration
	if not boss.directed:
		# The coda runs after the pose has settled, even while the victory overlay is up.
		settle = boss.death_duration() + GAME_BODY_REST
		duration = GAME_ASH_DURATION
		var sword: MeshInstance3D = boss.visual.weapon
		if sword != null:
			var rest_until := settle + duration + GAME_SWORD_REST
			sword.transparency = smoothstep(rest_until, rest_until + GAME_SWORD_FADE, death_age)
	var amount := clampf((death_age - settle) / duration, 0.0, 1.0)
	if amount <= 0.:
		return
	set_dissolve(amount)
	if ash_density <= 0.0:
		return
	var hips: Vector3 = boss.visual.bone("bacia")
	var chest: Vector3 = boss.visual.bone("peito")
	var axis := (chest - hips).slide(Vector3.UP)
	var motion := ashes.process_material as ShaderMaterial
	motion.set_shader_parameter("heading", axis.normalized() if axis.length() > .1 else Vector3.FORWARD)
	motion.set_shader_parameter("span", 4.2)
	ashes.global_position = Vector3((hips.x + chest.x) * .5, floor_y, (hips.z + chest.z) * .5)
	ashes.amount_ratio = clampf(sin(amount * PI) * 1.3, 0.05, 1.0) * (ash_density * 72.0 / ashes.amount)
	if amount < 1. and not ashes.emitting:
		ashes.show()
		ashes.emitting = true
	elif amount >= 1.:
		ashes.emitting = false

func advance_flash(delta: float) -> void:
	flash_age += delta
	if not flash.visible:
		return
	var left := maxf(0., 1. - flash_age / flash_time)
	flash.light_energy = flash_peak * left * left
	flash_actor.light_energy = flash.light_energy * .36
	flare_look.set_shader_parameter("intensity", flash_peak * .05 * left * left)
	if left <= 0.:
		flash.hide()
		flash_actor.hide()
		flare.hide()

func advance_phase(delta: float) -> void:
	phase_age += delta
	# Pulso frio: sobe em dois quadros, cai em um segundo e meio.
	var beat := smoothstep(0., .05, phase_age) * exp(-phase_age * 2.1)
	var chest := phase_at + Vector3.UP * 7.
	if boss != null and boss.has_rig():
		chest = boss.visual.bone("peito") + boss.global_basis.z * -1.9
	chest_light.global_position = chest
	chest_light.light_energy = 5. * beat
	sky_beam.global_position = Vector3(chest.x, floor_y + 40., chest.z)
	sky_beam.light_energy = 7. * beat
	var progress := clampf(phase_age / 1.25, 0., 1.)
	# O anel fica a 80% do cone: abrir o ângulo faz a frente correr o piso.
	var front := .7 + WAVE_REACH * (1. - pow(1. - progress, 2.2))
	wave_light.spot_angle = minf(82., rad_to_deg(atan(front / (.8 * WAVE_HEIGHT))))
	var slant := sqrt(WAVE_HEIGHT * WAVE_HEIGHT + front * front) / WAVE_HEIGHT
	wave_light.light_energy = WAVE_ENERGY * minf(slant, 3.2) * smoothstep(0., .04, phase_age) * (1. - smoothstep(.50, 1., progress))
	var eye := get_viewport().get_camera_3d()
	if eye != null and phase_age < 1.3 and lens:
		tremor.place(eye, chest, Vector2(7., 7.), 2.6 * exp(-phase_age * 2.6), clock)
	else:
		tremor.hide()
	if phase_age >= 3.:
		chest_light.hide()
		sky_beam.hide()
		wave_light.hide()
	elif progress >= 1.:
		wave_light.hide()

func update_phase_aura() -> void:
	var roar: float = boss.phase_roar_strength()
	var aura: float = boss.directed_phase_light if boss.state != "death" else 0.0
	var strength := aura + roar * (aura if boss.directed else 1.0)
	if strength <= 0.0:
		if phase_embers != null:
			phase_embers.emitting = false
		if phase_age >= 3.0:
			chest_light.hide()
		return
	if phase_embers == null:
		var look := trail_look.duplicate() as ShaderMaterial
		look.set_shader_parameter("ember", Color("#7baaff"))
		look.set_shader_parameter("gain", 12.0)
		var mesh := QuadMesh.new()
		mesh.material = look
		phase_embers = emitter(48, 2.6, mesh, AABB(Vector3(-4, -3, -4), Vector3(8, 8, 8)))
		phase_embers.one_shot = false
		phase_embers.explosiveness = 0.0
		var motion := phase_embers.process_material as ShaderMaterial
		motion.set_shader_parameter("kind", 8)
		motion.set_shader_parameter("span", 1.0)
	var chest: Vector3 = boss.chest() - boss.global_basis.z * 1.3
	chest_light.global_position = chest
	var pulse := chest_light.light_energy if phase_age < 3.0 else 0.0
	chest_light.light_energy = pulse + strength * (2.6 + sin(clock * 6.0) * 0.35)
	chest_light.show()
	phase_embers.global_position = chest - Vector3.UP * 1.1
	phase_embers.amount_ratio = clampf(strength * 0.46, 0.04, 1.0)
	phase_embers.show()
	phase_embers.emitting = true

func follow_blade(delta: float) -> void:
	var dust_scale := boss_dust_scale()
	var tip: Vector3 = boss.visual.bone("ponta_veda")
	if not last_tip.is_finite():
		last_tip = tip
		return
	var travel := (tip - last_tip).slide(Vector3.UP)
	if travel.length() > 2.5:
		# Troca de estado ou recomeço: a ponta mudou de lugar, não raspou.
		last_tip = tip
		trail.emitting = false
		scrape_light.hide()
		scrape_glow.hide()
		groove_from = Vector3.INF
		return
	var speed := travel.length() / delta
	var height := tip.y - floor_y
	var ground := Vector3(tip.x, floor_y, tip.z)
	if height < .32 and speed > .9:
		# Bronze raspando pedra: fagulhas para trás do movimento, sulco e luz.
		var motion := trail.process_material as ShaderMaterial
		motion.set_shader_parameter("heading", (Vector3.UP * .55 - travel.normalized()).normalized())
		motion.set_shader_parameter("spread", .62)
		motion.set_shader_parameter("power", clampf(speed / 6.5, .60, 1.55))
		trail.global_position = ground + Vector3.UP * .06
		trail.amount_ratio = clampf(speed / 6., .40, 1.)
		if not trail.emitting:
			trail.show()
			trail.emitting = true
			groove_from = ground
		var flicker := 1. + .45 * sin(clock * 71.) * sin(clock * 113.)
		var heat := clampf(speed / 6., .5, 1.6) * flicker
		scrape_light.global_position = ground + Vector3.UP * .5
		scrape_light.light_energy = 4.6 * heat
		scrape_light.show()
		scrape_glow.global_position = ground + Vector3.UP * .10
		scrape_look.set_shader_parameter("intensity", .85 * heat)
		scrape_glow.show()
		if groove_from.distance_to(ground) > .9:
			gouge(groove_from, ground, .62)
			puff(6, ground, 4, .7, {"opacity": .55, "heading": travel.normalized(), "spread": 1.4}, dust_scale)
			groove_from = ground
	else:
		if trail.emitting and groove_from.is_finite() and groove_from.distance_to(ground) > .2:
			gouge(groove_from, ground, .62)
		trail.emitting = false
		scrape_light.hide()
		scrape_glow.hide()
		groove_from = Vector3.INF
	# Lâmina veloz perto do piso levanta poeira no caminho.
	if height < 2.4 and height >= .32 and speed > 9.:
		wake_travel += travel.length()
		if wake_travel > 1.5:
			wake_travel = 0.
			# A poeira nasce sob a ponta e é puxada pelo fio.
			puff(6, tip, 7, 1.25, {"opacity": .56, "heading": travel.normalized(), "spread": 3.0}, dust_scale)
	last_tip = tip

func follow_contacts(delta: float) -> void:
	for entry: Dictionary in tracked:
		var at: Vector3 = boss.visual.bone(entry.bone)
		var height := at.y - floor_y
		var previous: float = entry.height
		var before: Vector3 = entry.at
		entry.height = height
		entry.at = at
		if not is_finite(previous) or at.is_equal_approx(before):
			continue
		if before.distance_to(at) > 4.:
			entry.peak = 0.
			continue
		var fall := (previous - height) / delta
		if fall > float(entry.peak):
			entry.peak = fall
		if height < float(entry.limit) and fall < .35 and float(entry.peak) > 1.3:
			thud(entry.kind, Vector3(at.x, floor_y, at.z), entry.peak, entry)
			entry.peak = 0.
		elif fall < -.5 or (fall < .35 and height >= float(entry.limit)):
			entry.peak = 0.

func clear() -> void:
	queue.clear()
	for pool: Array in [dust, rocks, sparks]:
		for particles: GPUParticles3D in pool:
			particles.emitting = false
			particles.hide()
	for particles: GPUParticles3D in [grit, trail]:
		particles.emitting = false
		particles.hide()
	for slot: Dictionary in marks:
		(slot.relief as Decal).hide()
		(slot.ink as Decal).hide()
		(slot.rubble as MeshInstance3D).hide()
		slot.born = -99.
		slot.glow = 0.
		slot.rise = 1.
	for cut in grooves:
		cut.hide()
	omen_left = 0.
	if host != null:
		host.contact_shade.omen(Vector3.ZERO, 0., 0.)
	set_dissolve(0.)
	if boss != null and not boss.directed and boss.visual.weapon != null:
		boss.visual.weapon.transparency = 0.
	death_age = 0.
	ashes.emitting = false
	ashes.hide()
	if phase_embers != null:
		phase_embers.emitting = false
		phase_embers.hide()
	for node: Node3D in [flash, flash_actor, flare, scrape_light, scrape_glow, chest_light, sky_beam, wave_light, parry_ring]:
		node.hide()
	if tremor != null:
		tremor.hide()
	phase_age = 99.
	flash_age = 9.
	blast_age = 9.
	last_tip = Vector3.INF
	groove_from = Vector3.INF
	muted_until = 0.
	for entry: Dictionary in tracked:
		entry.height = INF
		entry.peak = 0.
		entry.at = Vector3.INF

## Primeiro uso de cada partícula, decalque e luz acontece no carregamento.
func warm(at: Vector3) -> void:
	var aim := Vector3.FORWARD
	var rehearsal: Array[Callable] = [
		func() -> void: slam(at, aim),
		func() -> void: leap(at, aim, 8.5),
		func() -> void: second_phase(at),
		func() -> void: fall_of_blade(at, aim),
		func() -> void:
			sweep(at + Vector3.UP, aim)
			gouge(at, at + aim * 2., .62)
			for kind: String in ["passo", "joelho", "tronco", "cabeca", "punho", "ponta"]:
				muted_until = 0.
				if boss != null and boss.has_rig():
					thud(kind, at, 4., {"bone": "pe_l"})
			trail.global_position = at
			trail.show()
			trail.emitting = true
			scrape_light.global_position = at
			scrape_light.light_energy = 1.
			scrape_light.show()
			scrape_glow.global_position = at
			scrape_look.set_shader_parameter("intensity", .2)
			scrape_glow.show()
			event(&"boss_hit", at + Vector3.UP, aim, 0.)
			omen(at, 4., .3)
			ashes.global_position = at
			ashes.show()
			ashes.emitting = true,
	]
	for act: Callable in rehearsal:
		act.call()
		for frame in 5:
			update(1. / 60.)
			for pool: Array in [dust, rocks, sparks]:
				for particles: GPUParticles3D in pool:
					if particles.visible and frame == 0:
						particles.request_particles_process(.12)
			RenderingServer.force_draw(false, 1. / 60.)
	clear()
