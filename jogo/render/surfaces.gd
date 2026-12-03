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
	material.set_shader_parameter("min_roughness",.72 if "rocha" in label else .10)
	material.set_shader_parameter("shore",.70 if "molhada" in label else 0.)
	material.set_shader_parameter("floor_wear",1. if "piso" in label else 0.)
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
