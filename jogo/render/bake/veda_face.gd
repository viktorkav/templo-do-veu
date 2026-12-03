extends SceneTree
## Grava a face da frente da lâmina VEDA no plano dela (cor e relevo em eixos
## da malha), para o shader do Guardião repetir a inscrição de pé na face de
## trás em vez do espelho que veio na textura.
##
##   godot --path . -s res://render/bake/veda_face.gd -- [--lado=1|-1] [--saida=res://render/texturas/veda_face]
##
## A face certa do GLB atual é a de normal +Y (--lado=1, o padrão); a −Y traz o espelho
## (conferido fotografando as duas de frente, por fora).
## Saída: _cor.png (com alfa do contorno), _relevo.png e .json com a caixa e o desvio.

const SIZE := Vector2i(704, 2048)

func option(prefix: String, fallback: String) -> String:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with(prefix):
			return arg.trim_prefix(prefix)
	return fallback

func _initialize() -> void:
	run.call_deferred()

func run() -> void:
	var side := float(option("--lado=", "1"))
	var out := option("--saida=", "res://render/texturas/veda_face")
	var model: Node3D = (load("res://assets/personagens/chefe.glb") as PackedScene).instantiate()
	var blade: MeshInstance3D
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		if String(mesh.name).to_lower().contains("veda"):
			blade = mesh
	if blade == null:
		printerr("Lâmina VEDA não encontrada no GLB.")
		quit(1)
		return
	var source := blade.mesh.surface_get_material(0) as BaseMaterial3D
	var view := SubViewport.new()
	view.size = SIZE
	view.own_world_3d = true
	view.transparent_bg = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	var camera := Camera3D.new()
	view.add_child(camera)
	var copy := MeshInstance3D.new()
	copy.mesh = blade.mesh
	copy.custom_aabb = AABB(Vector3.ONE * -1000., Vector3.ONE * 2000.)
	var look := ShaderMaterial.new()
	look.shader = load("res://render/bake/veda_face.gdshader")
	look.set_shader_parameter("pigment", source.albedo_texture)
	look.set_shader_parameter("carving", source.normal_texture)
	look.set_shader_parameter("side", side)
	copy.material_override = look
	view.add_child(copy)
	copy.position = Vector3(0., 0., -5.)
	# A face de trás entra só para medir o contorno: as duas não são simétricas ao milímetro.
	var centres := {}
	for pass_name: String in ["cor", "relevo", "destino"]:
		look.set_shader_parameter("relief", pass_name == "relevo")
		look.set_shader_parameter("side", -side if pass_name == "destino" else side)
		for i in 12:
			await process_frame
		var picture := view.get_texture().get_image()
		picture.convert(Image.FORMAT_RGBA8)
		centres[pass_name] = centre_of(picture)
		if pass_name == "destino":
			continue
		picture.fix_alpha_edges()
		if pass_name == "relevo":
			for i in 3:
				grow(picture)
			picture.convert(Image.FORMAT_RGB8)
		var path := ProjectSettings.globalize_path(out + "_" + pass_name + ".png")
		print("veda_face: ", path, " ", picture.save_png(path))
	# Deslocamento, em fração da caixa, que leva o contorno de trás ao da frente espelhado.
	var from: Vector2 = centres.cor
	var to: Vector2 = centres.destino
	var shift := Vector2(from.x + to.x - 1., from.y - to.y)
	var note := FileAccess.open(ProjectSettings.globalize_path(out + ".json"), FileAccess.WRITE)
	note.store_string(JSON.stringify({"lado_fonte": side, "caixa": [-.77, .70, 1.54, 4.45], "desvio": [shift.x, shift.y]}, "\t") + "\n")
	print("veda_face: centro da fonte ", from, ", do destino ", to, ", desvio ", shift)
	quit()

func centre_of(picture: Image) -> Vector2:
	var total := Vector2.ZERO
	var weight := 0.
	for y in range(0, picture.get_height(), 2):
		for x in range(0, picture.get_width(), 2):
			var a := picture.get_pixel(x, y).a
			total += Vector2(x, y) * a
			weight += a
	return total / maxf(1., weight) / Vector2(picture.get_size())

## Estende a cor para fora do contorno, para o filtro não puxar preto na borda.
func grow(picture: Image) -> void:
	var before := picture.duplicate() as Image
	for y in picture.get_height():
		for x in picture.get_width():
			if before.get_pixel(x, y).a > 0.:
				continue
			var total := Color(0, 0, 0, 0)
			var count := 0
			for step: Vector2i in [Vector2i(4, 0), Vector2i(-4, 0), Vector2i(0, 4), Vector2i(0, -4)]:
				var at := Vector2i(x, y) + step
				if at.x < 0 or at.y < 0 or at.x >= picture.get_width() or at.y >= picture.get_height():
					continue
				var near := before.get_pixel(at.x, at.y)
				if near.a > 0.:
					total += near
					count += 1
			if count > 0:
				picture.set_pixel(x, y, Color(total.r / count, total.g / count, total.b / count, 1.))
