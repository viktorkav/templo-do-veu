extends Node3D

# The WebGL path keeps the original meshes, rigs and combat timings and lights the
# nave with baked stone, a moon key and the four fires closest to the player.
const Assets := preload("res://world/assets.gd")
var fires := PackedVector3Array()
var lamps: Array[OmniLight3D] = []
var hero: Node3D
var last_selection := Vector3.INF
var elapsed := 0.

func build(stage: Node3D, knight: Node3D, guardian: Node3D) -> void:
	hero = knight
	var sky_material := PanoramaSkyMaterial.new()
	sky_material.panorama = preload("res://render/texturas/galaxia.jpg")
	var env := Environment.new()
	env.sky = Sky.new()
	env.sky.sky_material = sky_material
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#a7b2cb")
	env.ambient_light_energy = .66
	env.fog_enabled = true
	env.fog_density = .003
	env.fog_light_color = Color("#272538")
	env.fog_sky_affect = 0.
	var world_env := WorldEnvironment.new()
	world_env.environment = env
	add_child(world_env)
	var key := DirectionalLight3D.new()
	key.light_color = Color("#ced9fc")
	key.light_energy = 1.0
	key.rotation_degrees = Vector3(-55, -32, 0)
	add_child(key)
	var galaxy := StandardMaterial3D.new()
	galaxy.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	galaxy.cull_mode = BaseMaterial3D.CULL_DISABLED
	galaxy.albedo_texture = sky_material.panorama
	if stage.scenery != null:
		for mesh in stage.scenery.find_children("Teto_nebulosa*", "MeshInstance3D", true, false):
			mesh.material_override = galaxy
		preload("res://render/static_lighting.gd").lightmaps(self, stage.scenery, Assets.source_md5(Assets.SCENERY))
	var flame := QuadMesh.new()
	flame.size = Vector2(.65, 1.15)
	var flame_material := ShaderMaterial.new()
	flame_material.shader = preload("res://render/flame.gdshader")
	flame_material.set_shader_parameter("turbulence", preload("res://render/texturas/estrato.png"))
	flame.material = flame_material
	for marker: Variant in stage.fires:
		var point := Assets.vector(marker)
		fires.append(point)
		var fire := MeshInstance3D.new()
		fire.mesh = flame
		fire.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(fire)
		fire.position = point
	for i in mini(4, fires.size()):
		var lamp := OmniLight3D.new()
		lamp.light_color = Color("#ffaf71")
		lamp.light_energy = 3.5
		lamp.omni_range = 10.
		add_child(lamp)
		lamps.append(lamp)
	preload("res://render/camera_blockers.gd").install(stage)
	guardian.cue.connect(impact)

func _process(delta: float) -> void:
	elapsed += delta
	RenderingServer.global_shader_parameter_set("veil_clock", elapsed)
	if hero == null or hero.global_position.distance_squared_to(last_selection) < 1.: return
	last_selection = hero.global_position
	var points := Array(fires)
	points.sort_custom(func(a: Vector3, b: Vector3) -> bool:
		return a.distance_squared_to(last_selection) < b.distance_squared_to(last_selection))
	for i in lamps.size():
		lamps[i].global_position = points[i]

func impact(event: StringName, where: Vector3, _direction: Vector3, measure: float) -> void:
	if event not in [&"landing_mark", &"slam", &"leap", &"parry"]: return
	var mark := MeshInstance3D.new()
	var ring := TorusMesh.new()
	ring.inner_radius = .83
	ring.outer_radius = 1.
	ring.rings = 32
	ring.ring_segments = 6
	var ink := StandardMaterial3D.new()
	ink.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ink.albedo_color = Color("#ffcf83") if event == &"parry" else Color("#eb8755")
	ring.material = ink
	mark.mesh = ring
	add_child(mark)
	mark.global_position = where + Vector3.UP * .09
	mark.scale = Vector3(.3, .05, .3)
	var radius := 8. if event == &"landing_mark" or event == &"leap" else 3.
	var duration := clampf(measure, .15, 2.) if event == &"landing_mark" else .32
	var tween := mark.create_tween()
	tween.tween_property(mark, "scale", Vector3(radius, .06, radius), duration)
	tween.tween_callback(mark.queue_free)
