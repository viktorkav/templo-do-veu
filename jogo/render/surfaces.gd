extends RefCounted

const Stone := preload("res://render/stone.gdshader")
const Relief := preload("res://render/texturas/estrato.png")
var materials := {}
var probes: RefCounted
var gain := 1.5
var lightmapped := Shader.new()
var authored_shaders := {}
var arena_shaders := {}
var arena_surfaces: Array[ShaderMaterial] = []

func _init(volume: RefCounted, energy: float) -> void:
	probes = volume
	gain = energy
	lightmapped.code = Stone.code.replace("shader_type spatial;","shader_type spatial;\n#define UV_LIGHTMAP")

func dress(item: MeshInstance3D, baked: bool) -> void:
	if item.mesh == null:
		return
	var study := String(item.get_meta("estudo", ""))
	for surface in item.mesh.get_surface_count():
		var source := item.mesh.surface_get_material(surface) as BaseMaterial3D
		if source == null:
			continue
		var label := source.resource_name.to_lower().trim_prefix("base_")
		if label in ["estudo_chama", "estudo_brasa"]:
			var candle := StandardMaterial3D.new()
			candle.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			candle.albedo_color = Color(2.9, 1.2, .24)
			item.set_surface_override_material(surface, candle)
			continue
		if not label.begins_with("m_") and study.is_empty():
			continue
		var key := label + ("/votive" if study in ["idolo", "adorador_a", "adorador_b"] else "")
		var floor_panel := String(item.name).to_lower().begins_with("arena_pavimento")
		if floor_panel:
			item.layers |= 8
			key += "/arena"
		key += "/uv2" if baked else ""
		if not materials.has(key):
			materials[key] = make_surface(label, study, source, baked)
			if floor_panel:
				var mat: ShaderMaterial = materials[key]
				var shader_key := mat.shader.get_instance_id()
				if not arena_shaders.has(shader_key):
					var shader := Shader.new()
					shader.code = mat.shader.code.replace("shader_type spatial;","shader_type spatial;\n#define ARENA_DAMAGE")
					arena_shaders[shader_key] = shader
				mat.shader = arena_shaders[shader_key]
				mat.set_shader_parameter("fault_map", preload("res://render/texturas/fratura_cor.png"))
				arena_surfaces.append(mat)
		item.set_surface_override_material(surface, materials[key])

func make_surface(label: String, study: String, source: BaseMaterial3D, baked: bool) -> Material:
	if label.begins_with("m_"):
		return authored(source,baked,label)
	var family := label
	var material := ShaderMaterial.new()
	if label == "estudo_tecido":
		material.shader = preload("res://render/textile.gdshader")
		material.set_shader_parameter("relief", Relief)
		return material
	material.shader = lightmapped if baked else Stone
	material.set_shader_parameter("bedding", Relief)
	probes.bind(material, gain)
	var metal := 0.0
	var polish := .10
	var metres := 3.45
	var tint := Color("#6b6260")
	match family:
		"estudo_basaltico":
			metal=.42
			polish=.57
			tint=Color("#70614c")
			metres=1.53
		"estudo_cera":
			tint = Color("#cec0a4")
			polish = .67
			metres = 1.20
		"estudo_tecido":
			tint = Color("#78463b")
			metres = 1.41
		_:
			if label.contains("ouro") or label.contains("bronze"):
				metal = .85
			elif label.begins_with("m_"):
				tint = source.albedo_color.darkened(.18) if source.albedo_texture == null else Color("#767066")
	if study == "idolo":
		tint = Color("#b9b2a2")
	elif study.begins_with("adorador"):
		tint = Color("#9b8d7f")
	material.set_shader_parameter("metal", metal)
	material.set_shader_parameter("metres", metres)
	material.set_shader_parameter("mineral", tint)
	material.set_shader_parameter("polish", polish)
	material.set_shader_parameter("base_mix", .54 if source.albedo_texture != null else 0.0)
	if source.albedo_texture != null:
		material.set_shader_parameter("base_color", source.albedo_texture)
	if source.normal_enabled and source.normal_texture != null:
		material.set_shader_parameter("has_cut",true)
		material.set_shader_parameter("cut_normal",source.normal_texture)
	var packed_map: Texture2D
	if source is StandardMaterial3D:
		packed_map = (source as StandardMaterial3D).roughness_texture
	if source is ORMMaterial3D:
		packed_map = (source as ORMMaterial3D).orm_texture
	if packed_map != null:
		material.set_shader_parameter("has_orm",true)
		material.set_shader_parameter("packed_orm",packed_map)
	return material

func authored(source: BaseMaterial3D, baked: bool, label: String) -> ShaderMaterial:
	if not authored_shaders.has(baked):
		var shader := Shader.new()
		var base := lightmapped if baked else Stone
		shader.code = base.code.replace("shader_type spatial;", "shader_type spatial;\n#define AUTHORED")
		authored_shaders[baked] = shader
	var material := ShaderMaterial.new()
	material.shader = authored_shaders[baked]
	material.set_shader_parameter("authored_color",source.albedo_color)
	material.set_shader_parameter("authored_metallic",source.metallic)
	material.set_shader_parameter("authored_roughness",source.roughness)
	material.set_shader_parameter("min_roughness",.72 if "rocha" in label else (.32 if "molhada" in label else .14))
	material.set_shader_parameter("shore",.70 if "molhada" in label else 0.)
	material.set_shader_parameter("floor_wear",1. if "piso" in label else 0.)
	material.set_shader_parameter("albedo_scale",.76 if "pedra_talhada" in label else (.86 if "rocha" in label else (.88 if "friso" in label else 1.0)))
	material.set_shader_parameter("micro_detail",.72 if "rocha" in label else (.46 if "pedra_talhada" in label or "molhada" in label or "friso" in label else 0.0))
	material.set_shader_parameter("bedding",Relief)
	if source.albedo_texture: material.set_shader_parameter("base_color",source.albedo_texture)
	if source.normal_enabled and source.normal_texture:
		material.set_shader_parameter("normal_strength",source.normal_scale)
		material.set_shader_parameter("has_cut",true)
		material.set_shader_parameter("cut_normal",source.normal_texture)
	var orm := (source as ORMMaterial3D).orm_texture if source is ORMMaterial3D else (source as StandardMaterial3D).roughness_texture
	# Study only: --piso-orm=ARQUIVO.png previews a paving ORM before the scenery ships it.
	var trial := preload("res://render/quality.gd").option("--piso-orm=","")
	if "piso" in label and not trial.is_empty():
		var picture := Image.load_from_file(trial)
		if picture != null:
			picture.generate_mipmaps()
			orm = ImageTexture.create_from_image(picture)
	if orm:
		material.set_shader_parameter("packed_orm",orm)
		material.set_shader_parameter("has_orm",true)
	probes.bind(material,gain)
	return material

func install_grime(fires: Array, placements: Array) -> void:
	# One world mask shared across slabs and their neighbouring plinths. Red is soot, green is wax.
	var mask := Image.create_empty(256,512,false,Image.FORMAT_RGBA8)
	mask.fill(Color(0,0,0,1))
	for marker in fires:
		stain(mask,preload("res://world/assets.gd").vector(marker),1.75,false)
	for entry: Dictionary in placements:
		if String(entry.get("asset","")).contains("velas"):
			stain(mask,preload("res://world/assets.gd").vector(entry),.88,true)
	mask.generate_mipmaps()
	var texture := ImageTexture.create_from_image(mask)
	for surface: Material in materials.values():
		if surface is ShaderMaterial and surface.shader != preload("res://render/textile.gdshader"):
			surface.set_shader_parameter("stains",texture)

func stain(mask: Image, point: Vector3, radius: float, wax: bool) -> void:
	var scale_uv := Vector2(256./92.,512./216.)
	var at := (Vector2(point.x,point.z)+Vector2(46,78))*scale_uv
	var extent := Vector2.ONE*radius*scale_uv
	for y in range(maxi(0,floori(at.y-extent.y)),mini(512,ceili(at.y+extent.y)+1)):
		for x in range(maxi(0,floori(at.x-extent.x)),mini(256,ceili(at.x+extent.x)+1)):
			var mask_value := 1.-smoothstep(.16,1.,((Vector2(x,y)-at)/extent).length())
			var color := mask.get_pixel(x,y)
			if wax:
				color.g = maxf(color.g,mask_value)
			else:
				color.r = maxf(color.r,mask_value)
			mask.set_pixel(x,y,color)

static func tone_banner(instance: Node3D) -> void:
	var meshes := instance.find_children("*","MeshInstance3D",true,false)
	if instance is MeshInstance3D:
		meshes.append(instance)
	for item: MeshInstance3D in meshes:
		for i in item.mesh.get_surface_count():
			var source := item.get_active_material(i) as BaseMaterial3D
			if source != null and source.albedo_texture != null:
				var packed: Texture2D
				if source is StandardMaterial3D: packed = (source as StandardMaterial3D).roughness_texture
				elif source is ORMMaterial3D: packed = (source as ORMMaterial3D).orm_texture
				if packed == null or source.normal_texture == null: continue
				var cloth := ShaderMaterial.new()
				cloth.resource_name = source.resource_name
				cloth.shader = preload("res://render/banner.gdshader")
				cloth.set_shader_parameter("dye",source.albedo_texture)
				cloth.set_shader_parameter("orm",packed)
				cloth.set_shader_parameter("stitches",source.normal_texture)
				cloth.set_shader_parameter("fibres",Relief)
				item.set_surface_override_material(i,cloth)

# Banners are props without a lightmap: they read the same baked bounce as the actors.
static func light_banners(stage: Node3D, volume: RefCounted, gain: float) -> void:
	var cloth := preload("res://render/banner.gdshader")
	var done := {}
	for item: MeshInstance3D in stage.find_children("*","MeshInstance3D",true,false):
		if item.mesh == null: continue
		for i in item.mesh.get_surface_count():
			var material := item.get_surface_override_material(i) as ShaderMaterial
			if material != null and material.shader == cloth and not done.has(material):
				volume.bind(material,gain)
				done[material] = true

# Upgrade all placed Tripo props to sample the baked 3D irradiance field and box reflections,
# fixing pitch-black shadowed niches/portals, mirror-glossy stalagmites, and orange clay wax.
static func dress_props(stage: Node3D, volume: RefCounted, gain: float, atlas: Texture2DArray) -> Array[ShaderMaterial]:
	var shader := preload("res://render/prop_pbr.gdshader")
	var converted := {}
	var prop_materials: Array[ShaderMaterial] = []
	for child: Node in stage.get_children():
		if child == stage.scenery or not child is Node3D:
			continue
		var meshes := child.find_children("*", "MeshInstance3D", true, false)
		if child is MeshInstance3D:
			meshes.append(child)
		for item: MeshInstance3D in meshes:
			if item.mesh == null or item.name == &"SombraDaPeca":
				continue
			if item.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
				continue
			for i in item.mesh.get_surface_count():
				var src := item.get_active_material(i) as BaseMaterial3D
				if src == null or src.albedo_texture == null:
					continue
				if src.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED:
					continue
				var key := src.get_instance_id()
				if not converted.has(key):
					var mat := ShaderMaterial.new()
					mat.resource_name = src.resource_name
					mat.shader = shader
					mat.set_shader_parameter("albedo_map", src.albedo_texture)
					if src.normal_texture != null:
						mat.set_shader_parameter("normal_map", src.normal_texture)
					var packed: Texture2D
					if src is ORMMaterial3D:
						packed = (src as ORMMaterial3D).orm_texture
					elif src is StandardMaterial3D:
						packed = (src as StandardMaterial3D).roughness_texture
					if packed != null:
						mat.set_shader_parameter("orm_map", packed)
					mat.set_shader_parameter("grain", Relief)
					var label := src.resource_name.to_lower()
					var tint := Color(src.albedo_color.r, src.albedo_color.g, src.albedo_color.b)
					var lift := 0.0
					var metal_scale := src.metallic
					var rough_scale := src.roughness
					var rough_min := 0.24
					var rough_max := 0.96
					var spec := 0.42
					var norm_depth := 1.05
					var micro := 0.16
					var mscale := 2.4
					var refl_gain := 0.50
					var sky_amb := 0.85
					var local_gain := gain * 0.95
					if "estalagmit" in label:
						# Fix mirror-glossy ORM green channel (~0.12) into matte moonlit cave limestone.
						tint = Color(0.92, 0.92, 0.94)
						lift = 0.012
						metal_scale = 0.0
						rough_scale = 2.6
						rough_min = 0.78
						rough_max = 0.96
						spec = 0.20
						micro = 0.24
						mscale = 1.4
						refl_gain = 0.18
						sky_amb = 1.35
						local_gain = gain * 0.95
					elif "relevo" in label:
						# Lift dark carved stone reliefs inside shadowed pillar niches so art reads cleanly.
						tint = Color(1.22, 1.20, 1.18)
						lift = 0.022
						metal_scale = 0.35
						rough_min = 0.56
						norm_depth = 1.25
						micro = 0.12
						sky_amb = 0.75
						local_gain = gain * 1.45
					elif "portal" in label:
						# Keep the entrance portal monumentally carved and readable from both sides.
						tint = Color(1.18, 1.14, 1.10)
						lift = 0.020
						metal_scale = 0.30
						rough_min = 0.62
						norm_depth = 1.15
						micro = 0.18
						sky_amb = 0.75
						local_gain = gain * 1.35
					elif "velas" in label:
						# Aged ivory beeswax instead of flat saturated orange clay.
						tint = Color(0.84, 0.82, 0.78)
						metal_scale = 0.0
						rough_min = 0.42
						rough_max = 0.78
						spec = 0.26
						micro = 0.06
						refl_gain = 0.22
						sky_amb = 0.55
						mat.set_shader_parameter("wax_emission", Color("#7a461e"))
						mat.set_shader_parameter("wax_energy", 0.16)
					elif "braseiro" in label or "incensario" in label:
						tint = Color(0.96, 0.94, 0.92)
						rough_min = 0.30
						refl_gain = 0.78
						sky_amb = 0.65
						local_gain = gain * 1.10
					elif "adorador" in label or "estatua" in label:
						tint = Color(1.06, 1.04, 1.02)
						lift = 0.008
						rough_min = 0.46
						norm_depth = 1.10
						sky_amb = 0.85
						local_gain = gain * 1.15
					elif "idolo" in label:
						tint = Color(1.04, 1.03, 1.01)
						lift = 0.010
						rough_min = 0.60
						norm_depth = 1.0
						micro = 0.10
						mscale = 0.7
						sky_amb = 1.25
						local_gain = gain * 1.15
					elif "capitel" in label or "altar" in label or "escombro" in label or "ossario" in label or "urnas" in label:
						tint = Color(0.98, 0.97, 0.96)
						rough_min = 0.52
						micro = 0.16
						sky_amb = 0.95
						local_gain = gain * 1.05
					mat.set_shader_parameter("albedo_tint", tint)
					mat.set_shader_parameter("albedo_lift", lift)
					mat.set_shader_parameter("uv_scale", Vector2(src.uv1_scale.x, src.uv1_scale.y))
					mat.set_shader_parameter("uv_offset", Vector2(src.uv1_offset.x, src.uv1_offset.y))
					mat.set_shader_parameter("metallic_scale", metal_scale)
					mat.set_shader_parameter("roughness_scale", rough_scale)
					mat.set_shader_parameter("roughness_min", rough_min)
					mat.set_shader_parameter("roughness_max", rough_max)
					mat.set_shader_parameter("specular_level", spec)
					mat.set_shader_parameter("normal_strength", norm_depth)
					mat.set_shader_parameter("micro_strength", micro)
					mat.set_shader_parameter("micro_scale", mscale)
					mat.set_shader_parameter("reflection_gain", refl_gain)
					mat.set_shader_parameter("sky_ambient", sky_amb)
					volume.bind(mat, local_gain)
					if atlas != null:
						mat.set_shader_parameter("surroundings", atlas)
						mat.set_shader_parameter("local_reflections", true)
					converted[key] = mat
					prop_materials.append(mat)
				item.set_surface_override_material(i, converted[key])
	return prop_materials
