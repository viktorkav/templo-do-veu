extends SceneTree
## Standalone capture of the real scene and camera. Also runs headless without PNGs.

const OUT := "critico/heroi-no-jogo"

var game: Node
var hero: CharacterBody3D
var step := 0
var rows: Array[Dictionary] = []
var failures: Array[String] = []
var visible_render := false

func _initialize() -> void:
	run.call_deferred()

func run() -> void:
	visible_render = DisplayServer.get_name() != "headless"
	game = load("res://Templo.tscn").instantiate()
	root.add_child(game)
	game.set_physics_process(false)
	game.reset(false)
	game.hide_interface = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	hero = game.hero
	if hero.visual.model == null:
		fail("herói importado indisponível")
		quit(1)
		return
	if visible_render:
		RenderingServer.set_render_loop_enabled(false)
		DirAccess.make_dir_recursive_absolute(game.output_path(OUT))
	var toward_nave: Vector3 = (game.stage.threshold - game.stage.arena).slide(Vector3.UP).normalized()
	# Leave the second braking clip room to finish before reaching the Guardian's leg.
	hero.reset(game.stage.arena + toward_nave * 8.0 + Vector3.UP * 0.05)
	game.last_hero_position = hero.global_position
	await hold(0.5)
	await hold(float(hero.moves.walk.duration) * 1.3, {"move": Vector2.UP})
	if hero.state != "walk":
		fail("andar")
	await hold(float(hero.moves.run.duration) * 1.4, {"move": Vector2.UP, "sprint": true})
	if hero.state != "run":
		fail("corrida")
	await brake()
	await hold(0.45)
	var origin: Vector3 = hero.global_position
	await pulse({"attack": true})
	var first: Dictionary = hero.moves.attack_1
	var chain: Array = first.chain_window
	await hold((float(chain[0]) + float(chain[1])) * 0.5)
	await pulse({"attack": true})
	await hold(float(first.duration) - hero.elapsed + delta())
	if hero.state != "attack_2":
		fail("encadeamento")
	check_travel("passo do primeiro golpe", origin, first)
	origin = hero.global_position
	await hold(float(hero.moves.attack_2.duration) + 0.28)
	check_travel("passo do segundo golpe", origin, hero.moves.attack_2)
	origin = hero.global_position
	await pulse({"roll": true})
	await hold(float(hero.moves.roll.duration) + 0.28)
	check_travel("rolamento", origin, hero.moves.roll)
	if hero.offers("run_start"):
		await pulse({"move": Vector2.UP, "sprint": true})
		if hero.state != "run_start":
			fail("arrancada")
		else:
			origin = hero.global_position
			while hero.state == "run_start":
				await pulse({"move": Vector2.UP, "sprint": true})
			check_travel("raiz da arrancada", origin, hero.moves.run_start)
	await hold(float(hero.moves.run.duration) * 0.5, {"move": Vector2.UP, "sprint": true})
	await brake()
	await hold(0.45)
	await hold(0.67, {"move": Vector2.LEFT})
	await hold(0.45)
	game.locked = true
	await hold(0.45)
	var forward_clip := "walk_guarda" if hero.offers("walk_guarda") else "walk"
	for entry: Array in [[Vector2.UP, forward_clip], [Vector2.LEFT, "guarda_esq"],
			[Vector2.RIGHT, "guarda_dir"], [Vector2.DOWN, "guarda_re"]]:
		var expected: String = entry[1] if hero.offers(entry[1]) else forward_clip
		await hold(0.4, {"move": entry[0]})
		if hero.state != expected:
			fail("andar travado %s: %s, esperado %s" % [entry[0], hero.state, expected])
	await hold(0.4)
	game.locked = false
	origin = hero.global_position
	hero.damage(70, origin + hero.facing)
	await hold(float(hero.moves.hit.duration) + 0.2)
	check_travel("recuo do golpe", origin, hero.moves.hit)
	await pulse({"potion": true})
	await hold(float(hero.moves.drink.duration) + 0.2)
	if hero.state != "idle" or hero.hp != hero.MAX_HP:
		fail("poção retorna à guarda após curar")
	if visible_render:
		game.write_json(OUT + "/indice.json", {"physics_fps": Engine.physics_ticks_per_second, "frames": rows})
	print("Herói: %d passos, %d quadros, %d falhas." % [step, rows.size(), failures.size()])
	quit(0 if failures.is_empty() else 1)

func brake() -> void:
	var origin: Vector3 = hero.global_position
	await pulse({})
	var expected := "run_stop" if hero.offers("run_stop") else "idle"
	if hero.state != expected:
		fail("frenagem")
	elif expected == "run_stop":
		while hero.state == "run_stop":
			await pulse({})
		check_travel("raiz da frenagem", origin, hero.moves.run_stop)

func check_travel(label: String, origin: Vector3, move: Dictionary) -> void:
	if not move.has("travel"):
		return
	var distance: float = move.travel
	var actual: float = (hero.global_position - origin).slide(Vector3.UP).length()
	if absf(actual - absf(distance)) > hero.moves.run.speed * delta() * 1.5:
		fail("%s: %.3f m, esperado %.3f m" % [label, actual, distance])

func hold(seconds: float, command := {}) -> void:
	for frame in ceili(seconds / delta()):
		await pulse(command)

func pulse(command: Dictionary) -> void:
	await physics_frame
	game.tick(delta(), command)
	step += 1
	if not visible_render or step % 2 != 0:
		return
	game.effects.update(delta() * 2.0, hero.global_position, hero.velocity.slide(Vector3.UP).length(), game.camera.global_position)
	await process_frame
	RenderingServer.force_draw(false, delta() * 2.0)
	var file := "%04d.png" % rows.size()
	var picture: Image = game.view.get_texture().get_image()
	if picture == null or picture.is_empty():
		fail("viewport sem imagem " + file)
		return
	picture.convert(Image.FORMAT_RGB8)
	if picture.save_png(game.output_path(OUT + "/" + file)) != OK:
		fail("captura " + file)
	rows.append({"file": file, "step": step, "state": hero.state,
		"elapsed": hero.elapsed, "clip_time": hero.visual.hero_time(),
		"position": vec(hero.global_position), "yaw": hero.rotation.y,
		"feet": [vec(hero.visual.bone("pe_l")), vec(hero.visual.bone("pe_r"))]})

func vec(value: Vector3) -> Array[float]:
	return [value.x, value.y, value.z]

func delta() -> float:
	return 1.0 / Engine.physics_ticks_per_second

func fail(reason: String) -> void:
	failures.append(reason)
	printerr("Herói: " + reason)
