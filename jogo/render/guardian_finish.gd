extends RefCounted
## Acabamento do Guardião: troca os materiais com mapas pelo shader próprio,
## liga o campo de sondas e tira o brilho vítreo das peças de basalto sem mapa.

const Probes := preload("res://render/probes.gd")
const FIELD_GAIN := 1.75
const FACE_COLOUR := "res://render/texturas/veda_face_cor.png"
const FACE_RELIEF := "res://render/texturas/veda_face_relevo.png"
const FACE_NOTE := "res://render/texturas/veda_face.json"

static func apply(model: Node3D) -> void:
	var cache := {}
	var atlas: Texture2DArray
	if ResourceLoader.exists("res://render/texturas/reflexos.res"):
		atlas = load("res://render/texturas/reflexos.res")
	var field := Probes.new()
	# Para a morte: materiais que se desfazem em cinza e malhas que só somem (brasas, pano).
	var ashes: Array[ShaderMaterial] = []
	var loose: Array[MeshInstance3D] = []
	for mesh: MeshInstance3D in model.find_children("*","MeshInstance3D",true,false):
		var sword := String(mesh.name).to_lower().contains("veda")
		var burns := false
		for i in mesh.mesh.get_surface_count():
			var src := mesh.get_active_material(i) as BaseMaterial3D
			if src == null: continue
			var key := [src, sword]
			if not cache.has(key):
				cache[key] = finish(src,atlas,field,sword)
			if cache[key] != src: mesh.set_surface_override_material(i,cache[key])
			var done := cache[key] as ShaderMaterial
			if done != null and done.shader != null and not sword:
				burns = true
				if done not in ashes: ashes.append(done)
		if not burns and not sword:
			loose.append(mesh)
	model.set_meta("cinza",ashes)
	model.set_meta("some",loose)

static func plain(source: BaseMaterial3D, stone: bool) -> Material:
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://render/guardian_liso.gdshader")
	var tone := source.albedo_color
	if stone:
		# Rebaixos e arestas sem mapa: pedra fosca, sem metal.
		var grey := tone.get_luminance()
		tone = Color(grey,grey*.985,grey*.965)
	mat.set_shader_parameter("colour",tone)
	if source.albedo_texture != null: mat.set_shader_parameter("pigment",source.albedo_texture)
	mat.set_shader_parameter("roughness",maxf(.82,source.roughness) if stone else source.roughness)
	mat.set_shader_parameter("metallic",0. if stone else source.metallic)
	mat.set_shader_parameter("specular",.3 if stone else source.metallic_specular)
	mat.set_shader_parameter("grain",preload("res://render/texturas/estrato.png"))
	return mat

static func finish(source: BaseMaterial3D, atlas: Texture2DArray, field: RefCounted, sword: bool) -> Material:
	var label := source.resource_name.to_lower()
	if "brasa" in label or "vigília" in label and source.emission_enabled:
		var vein := source.duplicate() as BaseMaterial3D
		vein.emission_energy_multiplier = maxf(1.8,source.emission_energy_multiplier)
		return vein
	if source.albedo_texture == null or source.normal_texture == null:
		if source.emission_enabled or source.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED or source.roughness_texture != null:
			return source
		return plain(source,"basalto" in label)
	var orm: Texture2D
	if source is StandardMaterial3D: orm = (source as StandardMaterial3D).roughness_texture
	elif source is ORMMaterial3D: orm = (source as ORMMaterial3D).orm_texture
	if orm == null: return source
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://render/guardian_pbr.gdshader")
	mat.set_shader_parameter("pigment",source.albedo_texture)
	mat.set_shader_parameter("carving",source.normal_texture)
	mat.set_shader_parameter("orm",orm)
	mat.set_shader_parameter("grain",preload("res://render/texturas/estrato.png"))
	field.bind(mat,FIELD_GAIN)
	if atlas:
		mat.set_shader_parameter("surroundings",atlas)
		mat.set_shader_parameter("local_reflections",true)
	if sword and ResourceLoader.exists(FACE_COLOUR) and ResourceLoader.exists(FACE_RELIEF) and FileAccess.file_exists(FACE_NOTE):
		# render/bake/veda_face.gd grava qual face é a fonte, a caixa e o desvio entre os contornos.
		var note: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(FACE_NOTE))
		var box: Array = note.caixa
		mat.set_shader_parameter("blade",true)
		mat.set_shader_parameter("face_colour",load(FACE_COLOUR))
		mat.set_shader_parameter("face_relief",load(FACE_RELIEF))
		mat.set_shader_parameter("face_box",Vector4(box[0],box[1],box[2],box[3]))
		mat.set_shader_parameter("face_shift",Vector2(note.desvio[0],note.desvio[1]))
		mat.set_shader_parameter("face_side",-float(note.lado_fonte))
	return mat
