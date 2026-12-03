extends SceneTree
## Bancada da frente A: dispara cada golpe do Guardião na arena e grava a
## evolução quadro a quadro de duas câmeras próprias (larga e rente ao impacto).
##
##   godot --path jogo --fixed-fps 60 --script res://tools/golpes.gd -- \
##       --res=1920x1080 --golpes=slam,sweep,leap,phase2,death --saida=critico/frente-a/rodada-01
##
## Opções: --jpg (grava JPEG, mais rápido para iterar), --apoio (imprime a folga de apoio do chefe por estado, sem PNG de golpe),
## --chefe (voltas de câmera em torno do chefe para conferir material e espada),
## --contato (pés, joelhos, mãos e tronco do chefe e do herói rente ao piso;
## com --sem-contato as manchas ficam desligadas, para a prova antes × depois).

const EVENTS := {"slam": &"slam", "sweep": &"sweep_pass", "leap": &"leap", "phase2": &"phase2_impact", "death": &"death_impact"}
const AFTER := [0, 1, 2, 3, 4, 5, 6, 7, 10, 14, 20, 30, 45, 70, 110, 170]

var game: Node
var boss: CharacterBody3D
var hero: CharacterBody3D
var eye: Camera3D
var out := "critico/frente-a/rodada-atual"
var hit := Vector3.INF
var hit_event := &""
var wanted := &""
var failures := 0
var log_rows: Array[Dictionary] = []

func option(prefix: String, fallback: String) -> String:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with(prefix):
			return arg.trim_prefix(prefix)
	return fallback

func _initialize() -> void:
	run.call_deferred()

func run() -> void:
	out = option("--saida=", out)
	game = load("res://Templo.tscn").instantiate()
	root.add_child(game)
	game.set_physics_process(false)
	game.hide_interface = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	boss = game.guardian
	hero = game.hero
	RenderingServer.set_render_loop_enabled(false)
	DirAccess.make_dir_recursive_absolute(game.output_path(out))
	eye = Camera3D.new()
	eye.near = .08
	eye.far = 240.
	game.arena_world.add_child(eye)
	eye.current = true
	boss.cue.connect(on_cue)
	# A lente de refração depende da câmera do jogo; --lente a mantém ligada para conferência.
	game.effects.strikes.lens = "--lente" in OS.get_cmdline_user_args()
	if "--sem-contato" in OS.get_cmdline_user_args():
		# Só para a prova antes × depois: desliga as manchas de contato.
		game.effects.contact_shade.field.visible_instance_count = 0
	for i in 12:
		await step_only()
	var args := OS.get_cmdline_user_args()
	if "--apoio" in args:
		await support_report()
	elif "--chefe" in args:
		await boss_turntable()
	elif "--contato" in args:
		await contact_views()
	else:
		for kind: String in option("--golpes=", "slam,sweep,leap,phase2,death").split(",", false):
			await strike(kind)
	game.write_json(out + "/indice.json", {"frames": log_rows})
	print("Bancada: %d quadros em %s, %d falhas." % [log_rows.size(), game.output_path(out), failures])
	quit(0 if failures == 0 else 1)

func on_cue(event: StringName, where: Vector3, _direction: Vector3, _measure: float) -> void:
	if event == wanted and not hit.is_finite():
		hit = where
		hit_event = event

func arrange(kind: String) -> void:
	game.reset(false)
	game.status = "playing"
	var centre: Vector3 = game.stage.arena
	hero.reset(centre + Vector3(3.2, .05, 8.6))
	hero.invulnerable = true
	game.last_hero_position = hero.global_position
	boss.global_position = centre + Vector3(0., 0., -3.5 if kind != "leap" else -9.)
	boss.rotation.y = boss.yaw_for(Vector3.BACK)
	boss.phase = 2 if kind in ["leap", "phase2"] else 1
	if kind == "death":
		boss.hp = 0
	boss.enter(kind)
	hit = Vector3.INF
	wanted = EVENTS[kind]

func strike(kind: String) -> void:
	arrange(kind)
	var guard := 0
	# A varrida mostra também o raspar da lâmina antes do cruzamento.
	var early: float = 0.9 if kind == "sweep" else INF
	var shot := 0
	while not hit.is_finite() and guard < 900:
		await step_only()
		guard += 1
		if boss.elapsed >= early and guard % 6 == 0:
			wide(boss.global_position + Vector3.BACK * 4.)
			await shoot("%s-antes-%02d" % [kind, shot], kind)
			shot += 1
	if not hit.is_finite():
		printerr("Bancada: o golpe %s não emitiu %s." % [kind, wanted])
		failures += 1
		return
	var previous := 0
	for index in AFTER.size():
		for i in AFTER[index] - previous:
			await step_only()
		previous = AFTER[index]
		wide(hit)
		await shoot("%s-larga-%02d" % [kind, index], kind, AFTER[index])
		near(hit)
		await shoot("%s-perto-%02d" % [kind, index], kind, AFTER[index], true)

func front() -> Vector3:
	return -boss.global_basis.z.slide(Vector3.UP).normalized()

func wide(point: Vector3) -> void:
	eye.fov = 60.
	eye.global_position = point + front().rotated(Vector3.UP, -.62) * 17.5 + Vector3.UP * 4.4
	eye.look_at(point.lerp(boss.global_position, .4) + Vector3.UP * 3.2, Vector3.UP)

func near(point: Vector3) -> void:
	eye.fov = 50.
	eye.global_position = point + front().rotated(Vector3.UP, .72) * 7.6 + Vector3.UP * 2.0
	eye.look_at(point + Vector3.UP * .7, Vector3.UP)

func step_only() -> void:
	await physics_frame
	var delta := 1. / Engine.physics_ticks_per_second
	game.tick(delta, {})
	game.effects.update(delta, hero.global_position, 0., eye.global_position)
	await process_frame
	RenderingServer.force_draw(false, delta)

func shoot(label: String, kind: String, offset := -1, _redraw := true) -> void:
	# A transformada da câmera só chega ao servidor na volta seguinte do laço.
	await process_frame
	game.effects.update(0., hero.global_position, 0., eye.global_position)
	RenderingServer.force_draw(false, 0.)
	var picture: Image = game.view.get_texture().get_image()
	if picture == null or picture.is_empty():
		failures += 1
		return
	picture.convert(Image.FORMAT_RGB8)
	# --jpg grava mais depressa para iterar; a prova final sai em PNG.
	var quick := "--jpg" in OS.get_cmdline_user_args()
	var file := label + (".jpg" if quick else ".png")
	var path: String = game.output_path(out + "/" + file)
	if (picture.save_jpg(path, .93) if quick else picture.save_png(path)) != OK:
		failures += 1
	log_rows.append({"file": file, "kind": kind, "frames_after": offset, "state": boss.state, "elapsed": boss.elapsed})

func support_report() -> void:
	var rig: Skeleton3D = boss.visual.skeleton
	var joints := ["pe_l", "ponta_pe_l", "pe_r", "ponta_pe_r", "canela_l", "canela_r", "mao_l", "mao_r", "punho_l", "peito", "bacia", "mascara", "ponta_veda", "mao_d_arma"]
	for state: String in ["idle", "walk", "slam", "sweep", "phase2", "stagger", "death", "kneel_idle"]:
		arrange("slam")
		boss.hp = 0 if state == "death" else boss.max_hp
		boss.enter(state)
		var duration := float(boss.moves[state].duration)
		var samples := 9
		for s in samples + 1:
			var t := duration * s / samples
			boss.visual.seek(state, minf(t, duration - .001), boss.moves[state])
			var row := "%-10s %5.2fs" % [state, t]
			for joint: String in joints:
				if rig.find_bone(joint) >= 0:
					row += "  %s %.2f" % [joint, boss.visual.bone(joint).y - game.stage.arena.y]
			print(row)
		if state == "death":
			for back in [0., 1.2]:
				boss.visual.seek(state, duration - .001, boss.moves[state])
				for i in 3:
					await process_frame
					game.effects.update(1. / 60., hero.global_position, 0., eye.global_position)
					RenderingServer.force_draw(false, 1. / 60.)
				var around: Vector3 = boss.visual.bone("peito")
				for index in 4:
					var angle := index * TAU / 4. + .5
					eye.fov = 55.
					eye.global_position = Vector3(around.x, game.stage.arena.y, around.z) + Vector3(cos(angle) * 11., 2.2 + back, sin(angle) * 11.)
					eye.look_at(Vector3(around.x, game.stage.arena.y + 1., around.z), Vector3.UP)
					game.effects.update(0., hero.global_position, 0., eye.global_position)
					RenderingServer.force_draw(false, 0.)
					await shoot("apoio-morte-%d-%d" % [int(back > 0.), index], "apoio")

func boss_turntable() -> void:
	var shots := [["idle", 1.0], ["slam", 2.9], ["sweep", 2.3], ["death", 6.4]]
	for entry: Array in shots:
		var state: String = entry[0]
		arrange("slam")
		boss.hp = 0 if state == "death" else boss.max_hp
		boss.enter(state)
		boss.visual.seek(state, minf(float(entry[1]), float(boss.moves[state].duration) - .001), boss.moves[state])
		for i in 3:
			await process_frame
			game.effects.update(1. / 60., hero.global_position, 0., eye.global_position)
			RenderingServer.force_draw(false, 1. / 60.)
		var chest: Vector3 = boss.visual.bone("peito")
		var blade: Vector3 = boss.visual.bone("ponta_veda").lerp(boss.visual.bone("mao_d_arma"), .45)
		for index in 4:
			var angle := index * TAU / 4. + .6
			eye.fov = 52.
			eye.global_position = chest + Vector3(cos(angle) * 15., -1.5, sin(angle) * 15.)
			# Com o chefe caído o peito fica rente ao piso: a câmera não desce abaixo de 1,6 m.
			eye.global_position.y = maxf(eye.global_position.y, game.stage.arena.y + 1.6)
			eye.look_at(Vector3(chest.x, maxf(chest.y - 1.2, game.stage.arena.y + .8), chest.z), Vector3.UP)
			await shoot("chefe-%s-%d" % [state, index], "chefe")
		for index in 2:
			var side := Vector3(1., 0., 0.) if index == 0 else Vector3(-1., 0., 0.)
			var reach: Vector3 = boss.visual.bone("ponta_veda") - boss.visual.bone("mao_d_arma")
			var normal := reach.cross(Vector3.UP).normalized()
			if normal.is_zero_approx(): normal = side
			eye.fov = 40.
			eye.global_position = blade + normal * (5.5 if index == 0 else -5.5) + Vector3.UP * .8
			eye.look_at(blade, Vector3.UP)
			game.effects.update(0., hero.global_position, 0., eye.global_position)
			RenderingServer.force_draw(false, 0.)
			await shoot("espada-%s-%d" % [state, index], "chefe")

func contact_views() -> void:
	var shots := [["idle", 1.0], ["walk", .9], ["kneel_idle", .5], ["slam", 3.4], ["death", 6.4]]
	for entry: Array in shots:
		var state: String = entry[0]
		arrange("slam")
		boss.hp = 0 if state == "death" else boss.max_hp
		boss.enter(state)
		boss.visual.seek(state, minf(float(entry[1]), float(boss.moves[state].duration) - .001), boss.moves[state])
		for i in 3:
			await process_frame
			game.effects.update(1. / 60., hero.global_position, 0., eye.global_position)
			RenderingServer.force_draw(false, 1. / 60.)
		var floor_y: float = game.stage.arena.y
		var feet: Vector3 = (boss.visual.bone("pe_l") + boss.visual.bone("pe_r")) * .5
		var body: Vector3 = boss.visual.bone("bacia")
		var views := [[Vector3(feet.x, floor_y, feet.z), 9., 2.4, 48.], [Vector3(body.x, floor_y, body.z), 16., 5.5, 55.], [Vector3(feet.x, floor_y, feet.z), 6.5, 1.1, 50.]]
		for index in views.size():
			var view: Array = views[index]
			var angle := .9 + index * 2.1
			eye.fov = view[3]
			eye.global_position = (view[0] as Vector3) + Vector3(cos(angle) * float(view[1]), float(view[2]), sin(angle) * float(view[1]))
			eye.look_at((view[0] as Vector3) + Vector3.UP * .6, Vector3.UP)
			await shoot("contato-chefe-%s-%d" % [state, index], "contato")
	# Herói: parado, e a mesma vista com ele de frente para a luz.
	for index in 3:
		var angle := .4 + index * 2.2
		var at := hero.global_position
		eye.fov = 42.
		eye.global_position = at + Vector3(cos(angle) * 3.4, 1.1, sin(angle) * 3.4)
		eye.look_at(at + Vector3.UP * .55, Vector3.UP)
		await shoot("contato-heroi-%d" % index, "contato")
