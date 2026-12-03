extends Node3D

const Assets := preload("res://world/assets.gd")
const Masonry := preload("res://world/masonry.gd")
const SkyShader := preload("res://render/sky.gdshader")
const Ceiling := preload("res://render/ceiling.gdshader")
const Water := preload("res://render/water.gdshader")
const Flame := preload("res://render/flame.gdshader")
const Smoke := preload("res://render/smoke.gdshader")
const Quality := preload("res://render/quality.gd")
const ProbeVolume := preload("res://render/probes.gd")
const Surfaces := preload("res://render/surfaces.gd")
const Galaxy := preload("res://render/texturas/galaxia.jpg")
const Stars := preload("res://render/texturas/estrelas.png")
const Relief := preload("res://render/texturas/estrato.png")
const ACTORS := 2
const WATER_LAYER := 4

var ceiling_material := ShaderMaterial.new()
var water_material := ShaderMaterial.new()
var sky_material := ShaderMaterial.new()
var lights: Array[OmniLight3D] = []
var hearths: Array[Vector3] = []
var strengths: Array[float] = []
var footsteps := PackedVector4Array()
var next_step := 0
var last_step := Vector3(999,999,999)
var water_height := -.7
var fissures: Array[BaseMaterial3D] = []
var pulse := 0.0
var pulse_light: DirectionalLight3D
var rim_light := DirectionalLight3D.new()
var fill: OmniLight3D
var age := 0.0
var dust_mesh: Mesh
var spark_mesh: Mesh
var overhead_spans: Array[AABB] = []
var to_reflect := PackedVector3Array()
var reflection_timer := 0.0
var probes := ProbeVolume.new()
var bronze_bounce := OmniLight3D.new()
var actor_bounce: Array[OmniLight3D] = []
var smoke_material := ShaderMaterial.new()
var reflection_mode := Quality.option("--reflexo=", "sonda")
var omit := Quality.option("--sem=", "").split(",")
var volume_gain := 1.75
var mapped := {}
var views_to_warm: Array = []
var grading := Environment.new()
var fire_mat:=ShaderMaterial.new()
var smoke_mesh := QuadMesh.new()
var ember_mesh := QuadMesh.new()
var shock_blur := preload("res://render/refraction_patch.gd").new()
var heat_patches: Array = []
var heat_sources: Array[Vector3] = []
var contact_shade := preload("res://render/contact_shade.gd").new()
var descent := SpotLight3D.new()
var descent_left := 0.
var descent_length := 1.
var descent_radius := 1.
# Âncora do último impacto (lida pelo percurso) e o módulo dos golpes.
var impact := Node3D.new()
var strikes := preload("res://render/golpes.gd").new()
var arena_surfaces: Array[ShaderMaterial] = []
var shadow_indices := PackedInt32Array()
var coal_field := MultiMesh.new()
var polished: Array[ShaderMaterial] = []
var sky_light := {}
# The core of the galaxy is a wide source. Most of it reaches the architecture through
# the lightmap, with the broad penumbra of the ribs; only this share is cast hard.
var key_energy := .5
var key_on_actors := .5
var bowl_shades: Array[SpotLight3D] = []
var beam_feet := PackedVector4Array()
var beam_axes := PackedVector3Array()
var pillars := PackedVector4Array()
var ground_mist := ShaderMaterial.new()
var web_mist_materials: Array[ShaderMaterial] = []
var east_veil := float(Quality.option("--veu-leste=", "8"))

func build(stage: Node3D) -> void:
	preload("res://render/roof.gd").frame(stage.markers)
	var cameras: Variant = stage.value_of(["poses_critico","cameras"])
	if cameras is Array:
		views_to_warm = cameras
	Quality.configure(get_viewport())
	Quality.configure.call_deferred(get_viewport())
	ceiling_material.shader = Ceiling
	water_material.shader = Water
	sky_material.shader = SkyShader
	# The vault, its reflection and every light below read the same orientation and colours,
	# measured from the panorama by render/bake/luz_do_ceu.gd.
	sky_light = JSON.parse_string(FileAccess.get_file_as_string("res://render/texturas/ceu.json"))
	for surface: ShaderMaterial in [sky_material, ceiling_material, water_material]:
		surface.set_shader_parameter("galaxy", Galaxy)
		surface.set_shader_parameter("stars", Stars)
		for axis: String in ["centre","along","pole"]:
			surface.set_shader_parameter("sky_"+axis, Assets.vector(sky_light[axis]))
	var key_from := Assets.vector(sky_light.key_direction)
	var fill_from := Assets.vector(sky_light.fill_direction)
	var key_tint := sky_tint(sky_light.key_color_linear,.78)
	var fill_tint := sky_tint(sky_light.fill_color_linear,1.)
	water_material.set_shader_parameter("waves", preload("res://render/texturas/ondas.png"))
	water_material.set_shader_parameter("reflection_mode", 0 if reflection_mode == "ceu" else 1 if reflection_mode == "sonda" else 2)
	smoke_material.shader = Smoke
	smoke_material.set_shader_parameter("turbulence", Relief)
	smoke_mesh.size = Vector2(2.3,6.4)
	smoke_mesh.material = smoke_material
	var backdrop := Sky.new()
	backdrop.sky_material = sky_material
	backdrop.process_mode = Sky.PROCESS_MODE_QUALITY
	backdrop.radiance_size = Sky.RADIANCE_SIZE_256
	grading.background_mode = Environment.BG_SKY
	grading.sky = backdrop
	# Props and actors take their ambient from the blurred panorama: warm faces toward
	# the core, cool ones toward the far arm. Architecture gets the same sky through UV2.
	grading.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	grading.ambient_light_color = fill_tint
	grading.ambient_light_energy = 2.4
	grading.ambient_light_sky_contribution = 1.
	grading.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	grading.tonemap_mode = Environment.TONE_MAPPER_ACES
	grading.tonemap_exposure = 1.28
	grading.tonemap_white = 6.0
	grading.glow_enabled = not "pos" in omit
	grading.glow_intensity = .48
	grading.glow_bloom = .005
	grading.glow_hdr_threshold = 1.15
	grading.glow_hdr_scale = 1.65
	grading.adjustment_enabled = true
	grading.adjustment_contrast = 1.05
	grading.adjustment_saturation = .97
	# Distance takes contrast away toward a dark, cold tone and a little of the sky
	# behind it. The air itself stays dark: only lit volumes show.
	var gl_compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	grading.fog_enabled = not "nevoa" in omit
	if gl_compat:
		# Compensate for absence of Volumetric Fog in WebGL 2 / Compatibility with tuned depth + height fog.
		grading.fog_light_color = Color("#243144")
		grading.fog_light_energy = 1.05
		grading.fog_sun_scatter = 0.08
		grading.fog_density = 0.0082
		grading.fog_aerial_perspective = 0.28
		grading.fog_sky_affect = 0.0
		grading.fog_height = water_height + 5.5
		grading.fog_height_density = 0.065
	else:
		grading.fog_light_color = Color("#16202f")
		grading.fog_light_energy = 1.
		grading.fog_sun_scatter = 0.
		grading.fog_density = .0064
		grading.fog_aerial_perspective = .25
		grading.fog_sky_affect = 0.0
	grading.volumetric_fog_enabled = not OS.has_feature("web") and not gl_compat and not "nevoa" in omit
	grading.volumetric_fog_density = .0052
	grading.volumetric_fog_length = 168
	grading.volumetric_fog_albedo = Color("#8794a3")
	grading.volumetric_fog_ambient_inject = .02
	grading.volumetric_fog_sky_affect = 0.
	grading.volumetric_fog_anisotropy = .62
	grading.volumetric_fog_detail_spread = 2.6
	grading.volumetric_fog_temporal_reprojection_amount = .82
	grading.ssao_enabled = false
	grading.ssr_enabled = not gl_compat and reflection_mode == "ssr"
	grading.ssr_max_steps = 40
	var environment_node := WorldEnvironment.new()
	environment_node.environment = grading
	add_child(environment_node)
	pulse_light = DirectionalLight3D.new()
	pulse_light.light_color = key_tint
	pulse_light.light_energy = key_energy
	pulse_light.light_volumetric_fog_energy = .84
	pulse_light.shadow_enabled = not "sombra" in omit
	pulse_light.directional_shadow_max_distance = 86
	pulse_light.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	pulse_light.directional_shadow_blend_splits = true
	pulse_light.directional_shadow_split_1 = 0.22
	pulse_light.directional_shadow_fade_start = 0.86
	pulse_light.shadow_bias = 0.06
	pulse_light.shadow_normal_bias = 1.05
	pulse_light.shadow_opacity = .86
	add_child(pulse_light)
	pulse_light.look_at(-key_from, Vector3.UP)
	# The far arm of the band is the cool counter-light. It has no shadow, so it stays
	# low enough that a camera facing the entrance never sees it as a front light.
	rim_light.light_color = fill_tint
	rim_light.light_energy = .34
	rim_light.light_cull_mask = 16 | ACTORS
	rim_light.light_specular = .71
	rim_light.light_volumetric_fog_energy = 0.
	add_child(rim_light)
	rim_light.look_at(-fill_from,Vector3.UP)
	# The knight and the Guardian have no lightmap: they take the soft share of the core directly.
	var actor_key := DirectionalLight3D.new()
	actor_key.light_color = key_tint
	actor_key.light_energy = key_on_actors
	actor_key.light_cull_mask = ACTORS
	actor_key.light_volumetric_fog_energy = 0.
	add_child(actor_key)
	actor_key.look_at(-key_from,Vector3.UP)
	var imported_water := false
	if stage.scenery != null:
		var signature := Assets.source_md5(Assets.SCENERY)
		var banks: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://render/texturas/margens.json"))
		if banks.get("source_md5","")==signature and ResourceLoader.exists("res://render/texturas/margens.png"):
			water_material.set_shader_parameter("shore_map",load("res://render/texturas/margens.png"))
			water_material.set_shader_parameter("baked_banks",true)
		preload("res://render/roof.gd").open(stage.scenery,signature)
		if Quality.option("--sombras=", "cascas") == "cascas":
			preload("res://render/static_lighting.gd").shadow_casters(self,stage.scenery,signature)
		if Quality.option("--gi=", "lightmap") == "lightmap" and not "rebote" in omit:
			mapped = preload("res://render/static_lighting.gd").lightmaps(self,stage.scenery,signature)
	var surfaces := Surfaces.new(probes, 0.0 if "rebote" in omit else volume_gain)
	Surfaces.light_banners(stage, probes, 0.0 if "rebote" in omit else volume_gain)
	var reflection_atlas: Texture2DArray = null
	if reflection_mode == "sonda" and ResourceLoader.exists("res://render/texturas/reflexos.res"):
		reflection_atlas = load("res://render/texturas/reflexos.res") as Texture2DArray
	if not "pedra" in omit:
		Surfaces.dress_props(stage, probes, 0.0 if "rebote" in omit else volume_gain, reflection_atlas)
	for item: MeshInstance3D in stage.find_children("*", "MeshInstance3D", true, false):
		var label := String(item.name).to_lower()
		var bounds := item.global_transform*item.get_aabb()
		if bounds.get_center().y>15. and item.cast_shadow!=GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
			item.layers |= 16
		if label.begins_with("nervuras_tramo"):
			overhead_spans.append(item.global_transform*item.get_aabb())
		if label.begins_with("pilar_") and pillars.size() < 14:
			# Centre, shaft radius and capital height, for the mirror image in the water.
			pillars.append(Vector4(bounds.get_center().x,bounds.get_center().z,2.5,bounds.end.y))
		if label.begins_with("teto_nebulosa"):
			item.material_override = ceiling_material
			item.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		elif label == "agua" or label.begins_with("agua_"):
			item.material_override = water_material
			item.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			item.layers = WATER_LAYER
			water_height = (item.global_transform * item.get_aabb()).get_center().y
			imported_water = true
		elif not "pedra" in omit and (item.has_meta("estudo") or (stage.scenery != null and stage.scenery.is_ancestor_of(item))):
			surfaces.dress(item,mapped.has(item))
	if not imported_water:
		add_water()
	if stage.scenery != null:
		seal_portal_backing(stage, surfaces)
	while pillars.size() < 14:
		pillars.append(Vector4(0,0,.01,-900))
	water_material.set_shader_parameter("pillars", pillars)
	water_material.set_shader_parameter("key_from", key_from)
	water_material.set_shader_parameter("fill_from", fill_from)
	water_material.set_shader_parameter("key_light", Vector3(sky_light.key_color_linear[0],sky_light.key_color_linear[1],sky_light.key_color_linear[2]))
	water_material.set_shader_parameter("fill_light", Vector3(sky_light.fill_color_linear[0],sky_light.fill_color_linear[1],sky_light.fill_color_linear[2]))
	var markers: Variant = stage.value_of(["luzes","lights"])
	add_marker_lights(markers if markers != null else [])
	for z: float in [59.,-4.]:
		# Diffuse cold light from a vault opening grazing the ribs across the nave.
		var breach := SpotLight3D.new()
		breach.position = Vector3(-21,38,z+8.)
		breach.light_color = fill_tint
		breach.light_energy = 2.6
		breach.spot_range = 64.
		breach.spot_attenuation = .60
		breach.spot_angle = 51.
		breach.spot_angle_attenuation = 1.6
		breach.light_volumetric_fog_energy = .08
		add_child(breach)
		breach.add_to_group("contraluz_das_aberturas")
		breach.look_at(Vector3(10,32,z-6.),Vector3.UP)
	var skylights: Array = JSON.parse_string(FileAccess.get_file_as_string("res://render/claraboias.json"))
	for lamp: Dictionary in skylights:
		add_spot(Assets.vector(lamp),Assets.vector(lamp.target),lamp.range,lamp.angle,lamp.energy,Color(lamp.color),lamp.fog)
	fill = OmniLight3D.new()
	fill.light_color = Color("#ffd7aa")
	fill.light_energy = 2.0
	fill.light_cull_mask = ACTORS
	fill.light_volumetric_fog_energy = 0.0
	fill.omni_range = 4.8
	fill.omni_attenuation = 1.18
	add_child(fill)
	get_viewport().add_child(shock_blur)
	shock_blur.prepare(false)
	for index in 2:
		var patch := preload("res://render/refraction_patch.gd").new()
		get_viewport().add_child(patch)
		patch.prepare(true)
		heat_patches.append(patch)
	add_child(contact_shade)
	descent.rotation.x = -PI*.5
	descent.light_color = Color("#9dc6df")
	descent.spot_angle = 25.
	descent.spot_range = 32.
	descent.spot_attenuation = .36
	descent.light_volumetric_fog_energy = .24
	descent.shadow_enabled = true
	descent.shadow_bias = .025
	descent.shadow_normal_bias = .35
	add_child(descent)
	descent.hide()
	for actor_name: String in ["Heroi","Guardiao"]:
		var actor := get_parent().get_node(actor_name) as Node3D
		for mesh: MeshInstance3D in actor.find_children("*","MeshInstance3D",true,false):
			mesh.layers = ACTORS
			if actor_name=="Guardiao":
				for i in mesh.mesh.get_surface_count():
					var mat:=mesh.get_active_material(i) as BaseMaterial3D
					if mat!=null and mat.emission_enabled and mat not in fissures:
						mat.set_meta("idle_color",mat.emission)
						mat.set_meta("idle_energy",mat.emission_energy_multiplier)
						fissures.append(mat)
		contact_shade.prepare(actor,actor_name == "Guardiao")
		var ambient := OmniLight3D.new()
		ambient.light_cull_mask = ACTORS
		ambient.light_specular = .12
		ambient.light_volumetric_fog_energy = 0.
		ambient.omni_range = 16.0 if actor_name == "Guardiao" else 4.0
		ambient.omni_attenuation = .45
		actor.add_child(ambient)
		ambient.position = Vector3(0,5.3,3.0) if actor_name == "Guardiao" else Vector3(0,1.4,.85)
		actor_bounce.append(ambient)
	bronze_bounce.light_cull_mask=ACTORS
	bronze_bounce.light_color=Color("#ffcb93")
	# O Guardião já recebe o campo de sondas no próprio shader; aqui fica só um resto quente.
	bronze_bounce.light_energy=.8
	bronze_bounce.light_specular=.62
	bronze_bounce.omni_range=18.
	bronze_bounce.omni_attenuation=.42
	bronze_bounce.light_volumetric_fog_energy=0.
	add_child(bronze_bounce)
	var ember_material := ShaderMaterial.new()
	ember_material.shader = preload("res://render/ember.gdshader")
	ember_mesh.size = Vector2(.030,.065)
	ember_mesh.material = ember_material
	if grading.volumetric_fog_enabled:
		add_atmosphere()
	elif not "nevoa" in omit:
		add_web_atmosphere()
	prepare_coals()
	surfaces.install_grime(stage.fires,stage.markers.get("props",[]))
	var iron := Masonry.material(Color("#423b31"), .53, .64)
	var soot := Masonry.material(Color("#201a15"), .71)
	var coal := emissive(Color("#7a1c05"), 1.0)
	fire_mat.shader=Flame
	fire_mat.set_shader_parameter("turbulence",Relief)
	for marker: Variant in stage.fires:
		var point := Assets.vector(marker)
		var settings: Dictionary = marker if marker is Dictionary else {}
		var radius := float(settings.get("radius", settings.get("raio", 7.0)))
		var small: bool = settings.get("small", false)
		var intensity := float(settings.get("intensity", 3.2 if small else 5.2))
		add_hearth(point, radius, intensity, small, stage.fire_support(settings, point), iron, soot, coal, hearth_vigour(settings, point))
	var shared_fire:=QuadMesh.new()
	shared_fire.size=Vector2.ONE
	shared_fire.material=fire_mat
	preload("res://render/hearth_batches.gd").install(self,shared_fire,smoke_mesh,coal_field)
	spark_mesh=ember_mesh
	add_child(impact)
	arena_surfaces = surfaces.arena_surfaces
	strikes.floor_y = stage.arena.y + .016
	add_child(strikes)
	strikes.prepare(self,get_parent().get_node("Guardiao"),arena_surfaces,stage.scenery_is_fallback)
	for i in 4:
		footsteps.append(Vector4(0,0,0,-100.))
	water_material.set_shader_parameter("footsteps", footsteps)
	for entry: Material in surfaces.materials.values():
		if entry is ShaderMaterial and entry.shader != preload("res://render/textile.gdshader"):
			polished.append(entry)
			entry.set_shader_parameter("waterline", water_height)
	if reflection_mode == "sonda":
		if reflection_atlas != null:
			water_material.set_shader_parameter("surroundings", reflection_atlas)
			for surface in polished:
				surface.set_shader_parameter("surroundings", reflection_atlas)
				surface.set_shader_parameter("local_reflections", true)
		else:
			water_material.set_shader_parameter("reflection_mode", 0)
	if not "particulas" in omit:
		add_motes()
	preload("res://render/camera_blockers.gd").install(stage)
	if not OS.has_feature("web"):
		prewarm.call_deferred()

# Seal the sky leak behind the carved entrance portal when looking back down the nave (+Z),
# using one-sided -Z-facing rock panels at z=95.55 so they never obstruct the staircase descent.
func seal_portal_backing(_stage: Node3D, surfaces: RefCounted) -> void:
	var rock_mat: ShaderMaterial = null
	for key: String in surfaces.materials:
		if key.begins_with("m_rocha"):
			var src := surfaces.materials[key] as ShaderMaterial
			if src != null:
				rock_mat = src.duplicate() as ShaderMaterial
				var no_uv2 := Shader.new()
				no_uv2.code = preload("res://render/stone.gdshader").code.replace("shader_type spatial;", "shader_type spatial;\n#define AUTHORED")
				rock_mat.shader = no_uv2
				rock_mat.set_shader_parameter("albedo_scale", 0.52)
				probes.bind(rock_mat, 0.0 if "rebote" in omit else volume_gain)
				break
	if rock_mat == null:
		rock_mat = ShaderMaterial.new()
		rock_mat.shader = preload("res://render/stone.gdshader")
		rock_mat.set_shader_parameter("bedding", Relief)
		rock_mat.set_shader_parameter("mineral", Color("#2a2829"))
		rock_mat.set_shader_parameter("metres", 4.5)
		probes.bind(rock_mat, 0.0 if "rebote" in omit else volume_gain)
	# Panels face -Z (rotation.y = PI), sealing left/right flanks and upper lintel of the cutout in Rocha_da_entrada.
	var panels := [
		[Vector3(-4.4, 5.2, 95.55), Vector2(4.1, 13.0)],
		[Vector3(4.4, 5.2, 95.55), Vector2(4.1, 13.0)],
		[Vector3(0.0, 9.0, 95.55), Vector2(12.8, 7.2)],
	]
	for spec: Array in panels:
		var quad := QuadMesh.new()
		quad.size = spec[1]
		var wall := MeshInstance3D.new()
		wall.name = "VedacaoPortal"
		wall.mesh = quad
		wall.material_override = rock_mat
		wall.position = spec[0]
		wall.rotation.y = PI
		wall.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(wall)

# Colours measured from the panorama arrive in linear light.
func sky_tint(rgb: Array, saturation: float) -> Color:
	var linear := Color(rgb[0],rgb[1],rgb[2])
	var grey := linear.get_luminance()
	linear = Color(lerpf(grey,linear.r,saturation),lerpf(grey,linear.g,saturation),lerpf(grey,linear.b,saturation))
	var peak := maxf(linear.r,maxf(linear.g,linear.b))
	return (linear/peak).linear_to_srgb()

func add_atmosphere() -> void:
	# Every beam follows the direction of the core, as the realtime key does.
	var toward_core := Assets.vector(sky_light.key_direction)
	var warm := sky_tint(sky_light.key_color_linear,.85)
	var cool := sky_tint(sky_light.fill_color_linear,.75)
	# Foot on the floor, radius there, energy, share of the cool arm in the tint.
	var shafts := [
		[Vector3(-8,-1,76),8.5,.20,.30],
		[Vector3(9,-1,51),7.5,.17,.10],
		[Vector3(-11,-1,29),9.,.20,.35],
		[Vector3(4,0,4),13.,.21,.0],
		[Vector3(-15,0,-18),9.,.19,.15],
		[Vector3(7,8,-45),11.,.26,.0],
	]
	beam_feet.clear()
	beam_axes.clear()
	for entry: Array in shafts:
		var foot: Vector3 = entry[0]
		var opening := foot + toward_core*((54.-foot.y)/toward_core.y)
		var axis := opening - foot
		var tint := warm.lerp(cool,entry[3])
		beam_feet.append(Vector4(foot.x,foot.y,foot.z,entry[1]))
		beam_axes.append(toward_core)
		var volume := FogVolume.new()
		volume.size = Vector3(2.0*entry[1],axis.length(),2.0*entry[1])
		volume.position = (opening+foot)*.5
		volume.quaternion = Quaternion(Vector3.UP,axis.normalized())
		var material := ShaderMaterial.new()
		material.shader = load("res://render/shaft.gdshader")
		material.set_shader_parameter("dust", Relief)
		material.set_shader_parameter("tint", tint)
		material.set_shader_parameter("energy", entry[2])
		volume.material = material
		add_child(volume)
		var veil := QuadMesh.new()
		veil.size = Vector2.ONE
		var shaft := ShaderMaterial.new()
		shaft.shader = preload("res://render/shaft_slice.gdshader")
		shaft.set_shader_parameter("dust", Relief)
		shaft.set_shader_parameter("tint", tint)
		var scattering := Masonry.mesh(self,veil,shaft,(opening+foot)*.5)
		scattering.add_to_group("fachos_translucidos")
		scattering.quaternion = volume.quaternion
		scattering.scale = Vector3(2.*entry[1],axis.length(),1.)
		scattering.extra_cull_margin = 8.
		scattering.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# Three banks of haze hang at different heights and separate the bays of the nave.
	for center in [Vector3(-13,27,58),Vector3(12,33,6),Vector3(-4,24,-44)]:
		var layer := FogVolume.new()
		layer.shape = RenderingServer.FOG_VOLUME_SHAPE_ELLIPSOID
		layer.position = center
		layer.size = Vector3(80,15,40)
		var haze := FogMaterial.new()
		haze.density = .011
		haze.albedo = Color("#7c8ea3")
		haze.edge_fade = 1.8
		layer.material = haze
		add_child(layer)
	# Low mist lies on the water, spills over the causeway and pools on the arena.
	var ground := FogVolume.new()
	ground.shape = RenderingServer.FOG_VOLUME_SHAPE_BOX
	ground.size = Vector3(84.,2.6,168.)
	ground.position = Vector3(0,water_height+1.15,18)
	ground_mist.shader = load("res://render/mist.gdshader")
	ground_mist.set_shader_parameter("drift", Relief)
	ground_mist.set_shader_parameter("tint", cool.lerp(Color("#8d98a6"),.6))
	ground.material = ground_mist
	add_child(ground)
	# Faintly lit air between the pillars and the rock of each side of the nave.
	for side: float in [-1.,1.]:
		var curtain := FogVolume.new()
		curtain.shape = RenderingServer.FOG_VOLUME_SHAPE_BOX
		curtain.size = Vector3(24.,36.,176.)
		curtain.position = Vector3(side*32.,water_height+17.,14.)
		if side > 0.: curtain.rotation.y = PI
		var haze := ShaderMaterial.new()
		haze.shader = load("res://render/side_haze.gdshader")
		haze.set_shader_parameter("drift", Relief)
		haze.set_shader_parameter("tint", cool.lerp(Color("#8d98a6"),.45))
		# The west side already catches the key and the two openings of the vault.
		haze.set_shader_parameter("thickness", .038 if side < 0. else .085)
		curtain.material = haze
		add_child(curtain)
	# The east aisle has no opening above it. Three cold lamps light its air and nothing
	# else: no surface is on their mask, only the haze answers them.
	for z: float in [78.,34.,-10.]:
		var veil := SpotLight3D.new()
		veil.position = Vector3(27.,44.,z)
		veil.light_color = cool.lerp(Color("#9aa3ad"),.5)
		veil.light_energy = 1.
		veil.light_cull_mask = 0
		veil.light_specular = 0.
		veil.light_volumetric_fog_energy = east_veil
		veil.spot_range = 62.
		veil.spot_attenuation = .5
		veil.spot_angle = 50.
		veil.spot_angle_attenuation = 1.4
		add_child(veil)
		veil.add_to_group("veu_do_lado_leste")
		veil.look_at(Vector3(31.,-1.,z-9.),Vector3.UP)

# WebGL 2 / Compatibility atmospheric parity: replaces Forward+ FogVolumes with
# volumetric godray slices, multi-layer drifting ground mist with hearth scatter, and soft side-aisle haze.
func add_web_atmosphere() -> void:
	var toward_core := Assets.vector(sky_light.key_direction)
	var warm := sky_tint(sky_light.key_color_linear, .85)
	var cool := sky_tint(sky_light.fill_color_linear, .75)
	var shafts := [
		[Vector3(-8, -1, 76), 8.5, .20, .30],
		[Vector3(9, -1, 51), 7.5, .17, .10],
		[Vector3(-11, -1, 29), 9., .20, .35],
		[Vector3(4, 0, 4), 13., .21, .0],
		[Vector3(-15, 0, -18), 9., .19, .15],
		[Vector3(7, 8, -45), 11., .26, .0],
	]
	beam_feet.clear()
	beam_axes.clear()
	for entry: Array in shafts:
		var foot: Vector3 = entry[0]
		var opening := foot + toward_core * ((54. - foot.y) / toward_core.y)
		var axis := opening - foot
		var tint := warm.lerp(cool, entry[3])
		beam_feet.append(Vector4(foot.x, foot.y, foot.z, entry[1]))
		beam_axes.append(toward_core)
		var veil := QuadMesh.new()
		veil.size = Vector2.ONE
		var shaft := ShaderMaterial.new()
		shaft.shader = preload("res://render/shaft_slice.gdshader")
		shaft.set_shader_parameter("dust", Relief)
		shaft.set_shader_parameter("tint", tint)
		shaft.set_shader_parameter("gain", 1.75)
		var scattering := Masonry.mesh(self, veil, shaft, (opening + foot) * .5)
		scattering.add_to_group("fachos_translucidos")
		scattering.quaternion = Quaternion(Vector3.UP, axis.normalized())
		scattering.scale = Vector3(2.2 * entry[1], axis.length(), 1.)
		scattering.extra_cull_margin = 10.
		scattering.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# Multi-layer drifting low ground mist over water, causeway, and arena rim.
	var mist_shader := preload("res://render/web_mist.gdshader")
	var mist_tint := cool.lerp(Color("#8d98a6"), .6)
	var layers := [
		[water_height + 0.32, 0.24, 1.00],
		[water_height + 0.88, 0.17, 0.78],
		[water_height + 1.55, 0.11, 0.56],
	]
	for spec: Array in layers:
		var plane := PlaneMesh.new()
		plane.size = Vector2(84.0, 168.0)
		var mat := ShaderMaterial.new()
		mat.shader = mist_shader
		mat.set_shader_parameter("drift", Relief)
		mat.set_shader_parameter("tint", mist_tint)
		mat.set_shader_parameter("opacity", spec[1])
		mat.set_shader_parameter("height_factor", spec[2])
		mat.render_priority = -4
		var sheet := Masonry.mesh(self, plane, mat, Vector3(0.0, spec[0], 18.0))
		sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		web_mist_materials.append(mat)
	# Soft side-aisle haze curtains separating the colossal pillars from the cavern cliffs.
	var haze_shader := preload("res://render/web_haze.gdshader")
	var haze_tint := cool.lerp(Color("#8d98a6"), .45)
	for side: float in [-1.0, 1.0]:
		for z_pos: float in [66.0, 24.0, -20.0]:
			var quad := QuadMesh.new()
			quad.size = Vector2(56.0, 34.0)
			var mat := ShaderMaterial.new()
			mat.shader = haze_shader
			mat.set_shader_parameter("drift", Relief)
			mat.set_shader_parameter("tint", haze_tint)
			mat.set_shader_parameter("opacity", 0.14 if side < 0.0 else 0.20)
			mat.render_priority = -5
			var curtain := Masonry.mesh(self, quad, mat, Vector3(side * 28.0, water_height + 16.0, z_pos))
			curtain.rotation.y = PI * 0.5
			curtain.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# Cross-nave atmospheric depth veils mirroring the three FogVolume haze banks.
	for bank: Array in [[Vector3(0.0, 22.0, 56.0), Vector2(68.0, 34.0), 0.10], [Vector3(0.0, 24.0, 10.0), Vector2(74.0, 36.0), 0.10], [Vector3(0.0, 22.0, -34.0), Vector2(74.0, 38.0), 0.13]]:
		var quad := QuadMesh.new()
		quad.size = bank[1]
		var mat := ShaderMaterial.new()
		mat.shader = haze_shader
		mat.set_shader_parameter("drift", Relief)
		mat.set_shader_parameter("tint", haze_tint)
		mat.set_shader_parameter("opacity", bank[2])
		mat.render_priority = -6
		var veil := Masonry.mesh(self, quad, mat, bank[0])
		veil.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func prepare_coals() -> void:
	# Broken charcoal: a jittered six-sided lump with flat faces, in three sizes.
	var rng := RandomNumberGenerator.new()
	rng.seed = 4903
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var corners: Array[Vector3] = []
	for corner in 8:
		var sign := Vector3(1. if corner&1 else -1.,1. if corner&2 else -1.,1. if corner&4 else -1.)
		corners.append(sign*Vector3(.048,.032,.040)*Vector3(rng.randf_range(.55,1.25),rng.randf_range(.55,1.3),rng.randf_range(.55,1.25)))
	for quad: Array in [[0,2,3,1],[4,5,7,6],[0,1,5,4],[2,6,7,3],[0,4,6,2],[1,3,7,5]]:
		for index: int in [0,1,2,0,2,3]:
			tool.add_vertex(corners[quad[index]])
	tool.generate_normals()
	var coal := tool.commit()
	var coal_shader := ShaderMaterial.new()
	coal_shader.shader = preload("res://render/coal.gdshader")
	coal_shader.set_shader_parameter("relief", Relief)
	coal.surface_set_material(0,coal_shader)
	coal_field.transform_format = MultiMesh.TRANSFORM_3D
	coal_field.mesh = coal
	coal_field.instance_count = 96
	for i in coal_field.instance_count:
		var rho := sqrt((i+.5)/coal_field.instance_count)*.40
		var a := i * 2.399963
		# A shallow mound: the lumps overlap and tip against each other.
		var at := Vector3(cos(a)*rho,.055*(1.-rho*rho*5.)+rng.randf_range(-.010,.022),sin(a)*rho)
		var tumble := Basis.from_euler(Vector3(rng.randf_range(-.9,.9),a*1.7,rng.randf_range(-.9,.9)))
		var size := rng.randf_range(.55,1.45)*(1.25 if i%7==0 else 1.)
		coal_field.set_instance_transform(i,Transform3D(tumble.scaled(Vector3.ONE*size),at))

func add_motes() -> void:
	var motes := GPUParticles3D.new()
	var mist := ParticleProcessMaterial.new()
	mist.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	mist.emission_box_extents = Vector3(22,9,70)
	mist.gravity = Vector3(.012,-.012,.005)
	mist.direction = Vector3(.1,-1.,0.)
	mist.spread = 60.
	mist.initial_velocity_min = .05
	mist.initial_velocity_max = .20
	mist.scale_min = .30
	mist.scale_max = 1.35
	motes.process_material = mist
	motes.amount = 3200
	motes.lifetime = 26.
	motes.preprocess = 4.0
	motes.position = Vector3(0,8,24)
	motes.visibility_aabb = AABB(Vector3(-26,-12,-76),Vector3(52,26,152))
	motes.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var speck := QuadMesh.new()
	speck.size = Vector2(.024,.030)
	var material := ShaderMaterial.new()
	material.shader = preload("res://render/dust.gdshader")
	# Dust that drifts through a beam lights up; outside it stays a dim grey.
	var feet := beam_feet.duplicate()
	var axes := beam_axes.duplicate()
	while feet.size() < 6:
		feet.append(Vector4(0,-900,0,1))
		axes.append(Vector3.UP)
	material.set_shader_parameter("beam_foot", feet)
	material.set_shader_parameter("beam_axis", axes)
	material.set_shader_parameter("beam_tint", sky_tint(sky_light.key_color_linear,.85))
	speck.material = material
	motes.draw_pass_1 = speck
	add_child(motes)

func prewarm() -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	if "--assar-reflexos" in OS.get_cmdline_user_args():
		return
	if reflection_mode == "sonda":
		var atlas := load("res://render/texturas/reflexos.res") as Texture2DArray if ResourceLoader.exists("res://render/texturas/reflexos.res") else null
		if atlas != null:
			water_material.set_shader_parameter("surroundings", atlas)
			for surface in polished:
				surface.set_shader_parameter("surroundings", atlas)
				surface.set_shader_parameter("local_reflections", true)
		else:
			water_material.set_shader_parameter("reflection_mode", 0)
	var saved := camera.global_transform
	for entry: Dictionary in views_to_warm:
		var at := Assets.vector(entry.get("position",entry.get("camera",[])))
		var target_point := Assets.vector(entry.get("target",[]))
		if at.distance_squared_to(target_point) < .01:
			continue
		camera.global_position = at
		camera.look_at(target_point,Vector3.UP if absf((at-target_point).normalized().y)<.98 else Vector3.FORWARD)
		sample_reflections(at)
		RenderingServer.force_draw(false,1./60.)
	var target := get_parent().get_node("Guardiao") as Node3D
	camera.global_position = target.global_position + Vector3(6,3.6,8)
	camera.look_at(target.global_position + Vector3.UP * 3.,Vector3.UP)
	var p := camera.global_position - camera.global_basis.z * 3.0
	var floor_point:=ground_at(target.global_position+Vector3(1.4,.1,1.8))
	shock_blur.place(camera,p,Vector2(1.,1.),.4,age)
	overlay(1,floor_point,Vector2.ONE,.3,Color.ORANGE)
	RenderingServer.force_draw(false,1./60.)
	strikes.warm(floor_point)
	camera.global_transform = saved
	sample_reflections(camera.global_position)
	reset_effects()
	for i in 3:
		RenderingServer.force_draw(false, 1./60.)

func add_spot(point: Vector3, target: Vector3, reach: float, angle: float, energy: float, tint: Color, fog: float) -> void:
	var spot := SpotLight3D.new()
	spot.position = point
	spot.light_color = tint
	spot.light_energy = energy
	spot.light_bake_mode = Light3D.BAKE_STATIC
	spot.spot_range = reach
	spot.spot_angle = angle
	spot.spot_angle_attenuation = 2.3
	spot.spot_attenuation = .45
	spot.light_volumetric_fog_energy = fog
	add_child(spot)
	spot.look_at(target, Vector3.FORWARD if absf((target-point).normalized().y)>.98 else Vector3.UP)

func add_marker_lights(markers: Array) -> void:
	for entry: Dictionary in markers:
		var point := Assets.vector(entry)
		var target := Assets.vector(entry.get("target", null),point+Vector3.DOWN)
		add_spot(point,target,entry.get("range",75.),entry.get("angle",25.)*.64,entry.get("energy",3.)*1.48,Color("#bfd7e9"),.30)

func add_water() -> void:
	var pool := PlaneMesh.new()
	pool.size = Vector2(79.3, 170.0)
	var water := Masonry.mesh(self, pool, water_material, Vector3(0.0, -0.44, 9.0))
	water.layers = WATER_LAYER
	water_height = water.position.y
	water.name = "agua"
	water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

# 1 burns full, between 0 and 1 burns low, 0 is a cold bowl with a last glow in the ash.
func hearth_vigour(settings: Dictionary, point: Vector3) -> float:
	var label := String(settings.get("nome",""))
	if label in ["PECA_braseiro_03","PECA_braseiro_16"]: return 0.
	if label in ["PECA_braseiro_14","PECA_braseiro_05","PECA_braseiro_09","PECA_braseiro_20"]: return .42
	var noise := fposmod(sin(point.x*12.9898+point.z*78.233)*43758.5453,1.)
	return lerpf(.80,1.22,noise)

func add_hearth(point: Vector3, radius: float, intensity: float, small: bool, support_y: float, iron: Material, soot: Material, coal: Material, vigour := 1.) -> void:
	var scale_factor := (0.58 if small else 1.0) * (.89+.19*(sin(point.z*.87+point.x*4.)*.5+.5))
	if is_finite(support_y):
		var bowl_bottom := point.y - 0.29 * scale_factor
		var post_height := maxf(0.1, bowl_bottom - support_y)
		var post_center := Vector3(point.x, bowl_bottom - post_height * 0.5, point.z)
		Masonry.column(self, 0.23 * scale_factor, post_height, post_center, iron, 8, 0.16 * scale_factor)
		Masonry.column(self, 0.28 * scale_factor, 0.25 * scale_factor, point - Vector3.UP * 0.22 * scale_factor, soot, 10, 0.59 * scale_factor)
		Masonry.column(self, 0.47 * scale_factor, 0.07 * scale_factor, point - Vector3.UP * 0.085 * scale_factor, coal, 10)
	var charcoal := MultiMeshInstance3D.new()
	charcoal.multimesh = coal_field
	charcoal.position = point - Vector3.UP * .049 * scale_factor
	charcoal.scale = Vector3.ONE * scale_factor
	charcoal.rotation.y = point.x*1.7+point.z*.61
	charcoal.set_meta("calor", .16 if vigour <= 0. else lerpf(.55,1.,minf(1.,vigour)))
	charcoal.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(charcoal)
	if not "particulas" in omit and vigour < .6:
		# A dying bowl still gives off a thread of smoke.
		var thread := Masonry.mesh(self, smoke_mesh, smoke_material, point + Vector3.UP * (smoke_mesh.size.y*.5*.62+.05) * scale_factor)
		thread.scale = Vector3(.55,.62,1.)*scale_factor
		thread.add_to_group("fumaca")
		thread.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if vigour <= 0.:
		return
	var burn := sqrt(vigour)
	var flame := QuadMesh.new()
	flame.size = Vector2(1.05, 1.42) * scale_factor * Vector2(lerpf(.7,1.,burn),burn)
	for index in 3:
		var shape := Masonry.mesh(self, flame, fire_mat, point + Vector3.UP * (flame.size.y*.5-.06*scale_factor))
		shape.add_to_group("linguas_do_fogo")
		shape.rotation.y = index * PI / 3.0 + 0.34 + point.z
		shape.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if not "particulas" in omit and vigour >= .6:
		var smoke := Masonry.mesh(self, smoke_mesh, smoke_material, point + Vector3.UP * (smoke_mesh.size.y*.5+.55) * scale_factor)
		smoke.scale = Vector3.ONE*scale_factor
		smoke.add_to_group("fumaca")
		smoke.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var sparks := GPUParticles3D.new()
	sparks.amount = int((11 if small else 24)*burn)
	sparks.lifetime = 2.6
	sparks.randomness = 0.84
	sparks.preprocess = 2.6
	sparks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sparks.position = point + Vector3.UP * 0.22 * scale_factor
	var process := ParticleProcessMaterial.new()
	process.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	process.emission_sphere_radius = 0.24 * scale_factor
	process.direction = Vector3.UP
	process.spread = 21.0
	# Embers leave fast, slow in the cooler air and drift with the smoke.
	process.gravity = Vector3(.11,.42,-.07)
	process.damping_min = .35
	process.damping_max = .9
	process.initial_velocity_min = 0.55
	process.initial_velocity_max = 2.1
	process.scale_min = 0.22 * scale_factor
	process.scale_max = 0.95 * scale_factor
	var cooling := Gradient.new()
	cooling.offsets = PackedFloat32Array([0.,.12,.55,1.])
	cooling.colors = PackedColorArray([Color(1,1,1,0),Color(1,1,1,1),Color(1,.55,.3,.75),Color(.7,.2,.1,0)])
	var ramp := GradientTexture1D.new()
	ramp.gradient = cooling
	process.color_ramp = ramp
	sparks.process_material = process
	sparks.draw_pass_1 = ember_mesh
	sparks.visibility_aabb = AABB(Vector3(-2.5, -0.4, -2.5), Vector3(5.0, 7.0, 5.0))
	sparks.visibility_range_end = 60.
	if "particulas" in omit:
		sparks.free()
	else:
		add_child(sparks)
	var light := OmniLight3D.new()
	light.position = point + Vector3.UP * 0.55 * scale_factor
	light.light_color = Color("#ffa45e")
	light.light_energy = intensity * 2.1 * vigour
	light.light_volumetric_fog_energy = 1.25
	# Fire falls off fast: a warm pool around each bowl, darkness between two of them.
	light.omni_range = radius * 1.75
	light.omni_attenuation = 1.72
	light.omni_shadow_mode = OmniLight3D.SHADOW_CUBE if RenderingServer.get_current_rendering_method() == "gl_compatibility" else OmniLight3D.SHADOW_DUAL_PARABOLOID
	# Layer 128 holds the brazier bowls (world/stage.gd): a flame does not light its own bowl.
	light.light_cull_mask = 0xFFFFF & ~128
	add_child(light)
	lights.append(light)
	strengths.append(light.light_energy)
	# The bowl stands between the flame and its own foot. A matching negative cone
	# removes the light the iron would block, with the wide penumbra of a flame.
	var shade := SpotLight3D.new()
	shade.position = light.position
	shade.rotation.x = -PI*.5
	shade.light_negative = true
	shade.light_cull_mask = 0xFFFFF & ~128
	var gl_compat_bowl := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	shade.light_color = Color("#9e948c") if gl_compat_bowl else light.light_color
	shade.light_energy = light.light_energy*(.46 if gl_compat_bowl else .72)
	shade.light_specular = 1.
	shade.light_volumetric_fog_energy = 0.
	shade.spot_range = light.omni_range
	shade.spot_attenuation = light.omni_attenuation
	shade.spot_angle = 44.
	shade.spot_angle_attenuation = .34
	add_child(shade)
	bowl_shades.append(shade)
	hearths.append(point + Vector3.UP * (0.65 * scale_factor))

func emissive(color: Color, energy: float) -> StandardMaterial3D:
	var material := Masonry.material(color)
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.emission_enabled = true
	material.emission = color
	material.emission_energy_multiplier = energy
	return material

func update(delta: float, hero: Vector3, hero_speed: float, about: Vector3) -> void:
	contact_shade.follow(about)
	# The mist thins around the lens, so it reads as banks ahead and never as a grey veil.
	ground_mist.set_shader_parameter("lens", about)
	for wm in web_mist_materials:
		wm.set_shader_parameter("lens", about)
	update_descent(delta)
	strikes.update(delta)
	var eye := get_viewport().get_camera_3d()
	if eye != null:
		for i in heat_patches.size():
			if i < heat_sources.size():
				heat_patches[i].place(eye,heat_sources[i],Vector2(.54,1.06),clampf((15.-eye.global_position.distance_to(heat_sources[i]))/7.,0.,1.),age+i)
			else: heat_patches[i].hide()
	age += delta
	RenderingServer.global_shader_parameter_set("veil_clock", age)
	var previous_pulse:=pulse
	pulse = move_toward(pulse, 0.0, delta * 0.9)
	if pulse!=previous_pulse:
		for mat in fissures:
			var normal_color:Color=mat.get_meta("idle_color")
			mat.emission=normal_color.lerp(Color("#b3d6ff"),pulse)
			mat.emission_energy_multiplier=float(mat.get_meta("idle_energy"))+pulse*4.5
	RenderingServer.global_shader_parameter_set("veil_pulse", pulse)
	# A troca de fase não acende a arena inteira: a luz fria fica no peito do Guardião (golpes.gd).
	var energy := key_energy + pulse * .06
	if not is_equal_approx(energy,pulse_light.light_energy):
		pulse_light.light_energy = energy
	ceiling_material.set_shader_parameter("pulse", pulse)
	water_material.set_shader_parameter("glow_pulse", pulse)
	var to_camera := (about - hero).slide(Vector3.UP).normalized()
	fill.global_position = hero + Vector3.UP * 2.28 + to_camera * 1.5 + to_camera.cross(Vector3.UP) * .76
	if hero.y <= water_height + .34 and hero_speed > .35 and hero.distance_to(last_step) > .54:
		footsteps[next_step] = Vector4(hero.x, hero.y, hero.z, age)
		water_material.set_shader_parameter("footsteps", footsteps)
		next_step = (next_step + 1) % footsteps.size()
		last_step = hero
	var bowl_scale := .46 if RenderingServer.get_current_rendering_method() == "gl_compatibility" else .72
	for index in lights.size():
		var rhythm := age * (9.0 + float(index % 5) * 0.38) + float(index) * 7.41
		lights[index].light_energy = strengths[index] * (0.88 + sin(rhythm) * 0.075 + sin(rhythm * 2.49) * 0.05)
		bowl_shades[index].light_energy = lights[index].light_energy * bowl_scale
	reflection_timer -= delta
	if reflection_timer <= 0.0:
		reflection_timer = 0.18
		for lamp in actor_bounce:
			var color := probes.at(lamp.global_position)
			var peak := maxf(color.r, maxf(color.g, color.b))
			lamp.light_color = (color / maxf(.001, peak)).linear_to_srgb()
			# No Guardião (alcance 16 m) o ambiente vem do shader; a lâmpada só abre o lado da câmera.
			lamp.light_energy = 0.0 if "rebote" in omit else peak * (3.5 if lamp.omni_range < 10. else .9)
		sample_reflections(about)

func sample_reflections(about: Vector3) -> void:
	var nearest: Array[int] = []
	if not "sombra" in omit:
		var indices := range(hearths.size())
		indices.sort_custom(func(a: int, b: int) -> bool: return hearths[a].distance_squared_to(about) < hearths[b].distance_squared_to(about))
		for i: int in indices.slice(0,1 if descent.visible else 2):
			if hearths[i].distance_squared_to(about) < 18.*18.:
				nearest.append(i)
	for i in shadow_indices:
		if i not in nearest:
			lights[i].shadow_enabled = false
			bowl_shades[i].show()
	for i in nearest:
		if i not in shadow_indices:
			lights[i].shadow_enabled = true
			# The real shadow of the bowl replaces its stand-in.
			bowl_shades[i].hide()
			lights[i].shadow_opacity = .80
			lights[i].shadow_bias = .08
	shadow_indices = PackedInt32Array(nearest)
	var boss:=get_parent().get_node("Guardiao") as Node3D
	var warm_side:=Vector3(-1,0,0)
	var nearest_dist:=INF
	for fire in hearths:
		var d:=boss.global_position.distance_squared_to(fire)
		if d<nearest_dist:
			nearest_dist=d
			warm_side=(fire-boss.global_position).slide(Vector3.UP).normalized()
	bronze_bounce.global_position=boss.global_position+warm_side*5.2+Vector3.UP*6.
	var nearby := hearths.duplicate()
	nearby.sort_custom(func(a: Vector3, b: Vector3) -> bool: return a.distance_squared_to(about) < b.distance_squared_to(about))
	heat_sources.clear()
	var camera := get_viewport().get_camera_3d()
	if camera != null:
		for p in nearby:
			if about.distance_squared_to(p)>225. or heat_sources.size()==heat_patches.size(): break
			var heat_center: Vector3 = p + Vector3.UP*1.09
			if not camera.is_position_in_frustum(heat_center): continue
			var ray := PhysicsRayQueryParameters3D.create(about,heat_center,7)
			if get_world_3d().direct_space_state.intersect_ray(ray).is_empty(): heat_sources.append(heat_center)
	to_reflect.resize(6)
	for index in 6:
		to_reflect[index] = nearby[index] if index < nearby.size() else Vector3(0.0, 1000.0, 0.0)
	water_material.set_shader_parameter("hearth", to_reflect)
	for wm in web_mist_materials:
		wm.set_shader_parameter("hearth", to_reflect)

func event(which: StringName, where: Vector3, direction: Vector3, measure: float) -> void:
	match which:
		&"sweep":
			burst(where, spark_mesh, 25, 0.48, 8.8, true)
		&"landing_mark":
			overlay(1, where + Vector3.UP * 0.083, Vector2.ONE * measure * 1.63, 0.75, Color("#bf6a62"))
		&"phase2":
			pulse = 1.0
			var boss: Node = get_parent().get_node("Guardiao")
			strikes.event(which, boss.visual.bone("ponta_veda") if boss.has_rig() else where, direction, measure)
		_:
			strikes.event(which, where, direction, measure)

func ground_at(point: Vector3) -> Vector3:
	var ray := PhysicsRayQueryParameters3D.create(point + Vector3.UP*2.,point + Vector3.DOWN*15.,1)
	var hit := get_world_3d().direct_space_state.intersect_ray(ray)
	return hit.get("position",point)

func update_descent(delta: float) -> void:
	if not descent.visible: return
	descent_left = maxf(0.,descent_left-delta)
	var phase := 1.-descent_left/descent_length
	var glow := (.6+.4*sin(phase*TAU*2.5))*(.5+phase)
	descent.light_energy = 8.*glow
	descent.spot_angle = lerpf(22.,13.,phase)
	for m in arena_surfaces:
		m.set_shader_parameter("landing_glow",Vector4(descent.position.x,descent.position.z,descent_radius,glow*2.))
	if descent_left<=0.: end_descent()

func end_descent() -> void:
	descent.hide()
	for m in arena_surfaces: m.set_shader_parameter("landing_glow",Vector4.ZERO)

func reset_effects() -> void:
	strikes.clear()
	shock_blur.hide()
	end_descent()
	pulse = 0.0

# The gameplay cue supplies the actual takeoff-to-contact duration.
func overlay(_form: int, point: Vector3, _size: Vector2, duration: float, _color: Color) -> void:
	var floor_point := ground_at(point)
	descent.position = floor_point + Vector3.UP*22.
	descent_length = maxf(.02,duration)
	descent_left = descent_length
	descent_radius = maxf(2.,_size.x*.5)
	# Aviso do salto sem grade luminosa: pó do teto e a sombra que fecha no piso.
	strikes.omen(floor_point, descent_radius, descent_length)

# O jogo pede por aqui as rajadas avulsas de faísca; só valem rente ao piso.
func burst(point: Vector3, _particle: Mesh, count: int, _life: float, speed: float, sparks: bool, _delay := 0.0) -> void:
	if sparks and point.y - strikes.floor_y < .6:
		strikes.spray(point, count, speed / 9., Vector3.UP, 1.3)
