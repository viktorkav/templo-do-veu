extends RefCounted

const Data := preload("res://tools/confronto/dados.gd")
const CameraTrack := preload("res://tools/confronto/planos.gd")
const Report := preload("res://tools/confronto/relatorio.gd")
const Route := preload("res://tools/route.gd")
const Options := preload("res://render/quality.gd")
const Delta := 1.0 / Data.RATE
const VALIDATION_SPEED := 12

var game: Node
var data := Data.new()
var shots := CameraTrack.new()
var report := Report.new()
var timeline: Dictionary
var step := 0
var total := 0
var cursor := {}
var mode := ""
var output := ""
var capture_steps: Array[int] = []
var files: Array[String] = []
var capture_index := 0
var next_draw := -1
var draw_wait := false
var finished := false

var path: Array[Vector3] = []
var running := false
var guarded := false
var chain_from := ""
var chain_to := ""
var guard_step := ""
var parry_options := {}
var parry_start := -1
var parry_timing := {}
var hero_damage_scale := 1.0
var guardian_damage_scale := 1.0
var scripted_action := {}
var saw_dodge := false
var boss_contact := false
var boss_action := ""
var boss_queue: Array[Dictionary] = []

var bars := 0.0
var hud_alpha := 0.0
var dark := 0.0
var card := ""
var card_alpha := 0.0
var card_start := 0
var card_spec := {}
var tracks := {"faixas": {}, "escuro": {}, "tempo": {}, "hud": {}}
var scale := 1.0

func prepare(runtime: Node) -> void:
	game = runtime
	var source := Options.option("--roteiro=", "res://tools/confronto/confronto.json")
	if not source.is_absolute_path():
		source = "res://".path_join(source)
	if not data.load_timeline(game, source):
		fail(data.error)
		return
	timeline = data.timeline
	total = Data.tick(timeline.duracao_s)
	mode = "quadros" if "--quadros-confronto" in game.args else ("validar" if "--validar" in game.args else "janela")
	output = Options.option("--saida=", "medicao/confronto" if mode != "quadros" else "critico/confronto")
	if game.headless and mode != "validar":
		fail("A janela e os quadros do confronto precisam do renderizador.")
		return
	if mode == "quadros" and not prepare_capture():
		fail("Use --de, --ate e --cada em segundos, com 0 ≤ de ≤ até ≤ duração e cada > 0.")
		return

	game.reset(false)
	game.guardian.directed = true
	game.guardian.directed_follow_up = play_queued_boss_order
	game.hide_interface = true
	configure_drink()
	if game.effects != null:
		game.effects.strikes.configure_film(timeline.get("cinzas", {}), timeline.get("poeira_teto_m", -1.0))
	for actor: String in ["heroi", "chefe"]:
		configure_actor(actor, timeline.get("inicio", {}).get(actor, {}))
	game.last_hero_position = game.hero.global_position
	shots.prepare(game, data)
	match mode:
		"validar":
			# Faster wall clock, same 1/60 s physics delta and one server tick per step.
			Engine.physics_ticks_per_second = Data.RATE * VALIDATION_SPEED
			Engine.time_scale = VALIDATION_SPEED
			Engine.max_physics_steps_per_frame = 64
		"janela":
			DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED)
		"quadros":
			Engine.max_physics_steps_per_frame = 1
			RenderingServer.set_render_loop_enabled(false)

func prepare_capture() -> bool:
	var start := Options.option("--de=", "0")
	var finish := Options.option("--ate=", str(float(total) / Data.RATE))
	var every := Options.option("--cada=", "1")
	if not start.is_valid_float() or not finish.is_valid_float() or not every.is_valid_float():
		return false
	var first := Data.tick(float(start))
	var last := Data.tick(float(finish))
	var stride := Data.tick(float(every))
	if first < 0 or last < first or last > total or stride < 1:
		return false
	for tick: int in range(first, last + 1, stride):
		capture_steps.append(tick)
	return true

func configure_drink() -> void:
	var drink: Dictionary = game.hero.moves.drink
	var flask: Variant = drink.get("flask")
	if not flask is Dictionary:
		return
	var mouth: Variant = flask.get("at_mouth_s")
	if mouth is Array and mouth.size() == 2 and Data.number(mouth[0]) and Data.number(mouth[1]) and mouth[0] <= mouth[1]:
		drink.heal_at = clampf(drink.heal_at, mouth[0], mouth[1])

func configure_actor(actor: String, config: Dictionary) -> void:
	var character: CharacterBody3D = game.hero if actor == "heroi" else game.guardian
	var at: Vector3 = character.global_position
	if config.has("posicao"):
		at = data.marker(config.posicao)
	var yaw := deg_to_rad(float(config.yaw_graus)) if config.has("yaw_graus") else character.rotation.y
	if actor == "chefe":
		character.reset(at, yaw)
	else:
		character.reset(at)
		character.rotation.y = yaw
		character.facing = -character.basis.z
	character.max_hp = roundi(float(config.get("vida_max", character.max_hp)))
	character.hp = clampi(roundi(float(config.get("vida", character.max_hp))), 1, character.max_hp)

func physics_step(_delta: float) -> void:
	if finished or draw_wait:
		return
	if step == 0 and shots.index < 0:
		for track: String in ["atos", "tela", "tempo"]:
			apply_track(track)
		update_screen()
		update_camera()
		report.sample(step, game, shots, bars, scale)
		if request_draw():
			return
	advance()
	if not request_draw() and step >= total:
		finish.call_deferred()
		finished = true

func advance() -> void:
	for track: String in ["atos", "tela", "tempo"]:
		apply_track(track)
	update_screen()
	var delta := Delta * scale
	game.guardian.directed_cinematic_jump = shots.shot_at(step + 1).tipo == "salto"
	if delta > game.hitstop + 0.0001:
		scripted_action.clear()
		apply_track("chefe")
		apply_track("heroi")
		var commands := hero_commands()
		var started_at: float = game.hero.elapsed
		game.tick(delta, commands)
		check_hero_command()
		if commands.has("chain_clip") and (game.hero.state != chain_from or game.hero.elapsed < started_at):
			chain_from = ""
			chain_to = ""
		if not boss_action.is_empty() and game.guardian.state != boss_action \
				and game.guardian.pending_order.get("move") != boss_action:
			if not boss_contact:
				event(&"boss_miss", game.hero.global_position, {"golpe": boss_action})
			boss_action = ""
	else:
		game.tick(delta, {})
	step += 1
	update_screen()
	update_camera()
	if step % 6 == 0 or step == total:
		report.sample(step, game, shots, bars, scale)
	if game.effects != null:
		var speed: float = game.hero.velocity.slide(Vector3.UP).length()
		game.effects.update(delta, game.hero.global_position, speed, game.camera.global_position)

func apply_track(track: String) -> void:
	var rows: Array = timeline.get(track, [])
	var index: int = cursor.get(track, 0)
	while index < rows.size() and Data.tick(rows[index].em) <= step:
		var entry: Dictionary = rows[index]
		match track:
			"heroi": hero_order(entry)
			"chefe": boss_order(entry)
			"atos": apply_act(entry)
			"tela": apply_screen(entry)
			"tempo": ramp("tempo", entry.escala, entry.get("rampa_s", 0.0), entry.get("curva", "suave"))
		index += 1
	cursor[track] = index

func hero_order(entry: Dictionary) -> void:
	var action: String = entry.acao
	var details := {"acao": action, "agendada_s": entry.em}
	for key: String in ["golpe", "encadear", "dano", "mira_osso", "lenta", "passo"]:
		if entry.has(key):
			details[key] = entry[key]
	report.event(step, &"ordem_heroi", details)
	match action:
		"andar", "correr":
			guard_step = ""
			path.clear()
			for point: Variant in entry.get("caminho", [entry.get("ate")]):
				path.append(data.marker(point))
			running = action == "correr"
		"parar":
			guard_step = ""
			path.clear()
			if game.hero.state == "kneel":
				game.hero.enter(game.hero.idle_clip(game.locked or guarded))
		"mira":
			game.locked = entry.ligada
		"guarda":
			guarded = entry.ligada
			if not guarded:
				guard_step = ""
		"encarar":
			path.clear()
			running = false
			guard_step = entry.get("passo", "parado")
		_:
			if not scripted_action.is_empty():
				report.event(step, &"ordem_heroi_recusada", {"acao": scripted_action.acao, "motivo": "outra ação no mesmo passo"})
			scripted_action = entry

func boss_order(entry: Dictionary) -> void:
	var move: String = entry.movimento
	var options := entry.duplicate()
	options.goal = data.marker(entry.get("alvo"))
	options.contact = contact_override(entry)
	options.poeira = entry.get("poeira", timeline.get("poeira_padrao", 1.0))
	options.poeira_explicita = entry.has("poeira") or timeline.has("poeira_padrao")
	options.velocidade = entry.get("velocidade", 1.0)
	options.intensidade = entry.get("intensidade", timeline.get("fase2_intensidade", 1.0))
	var details := {"movimento": move, "agendada_s": entry.em, "contato": entry.get("contato", "natural")}
	for key: String in ["virar_s", "poeira", "velocidade", "intensidade"]:
		if entry.has(key) or (key == "poeira" and timeline.has("poeira_padrao") and move in game.guardian.ATTACKS):
			details[key] = options[key]
	if entry.get("encadear", false) and game.guardian.awaits_follow_up():
		boss_queue.append(options)
		details.enfileirada = true
		report.event(step, &"ordem_chefe", details)
		return
	if move not in ["encarar", "fase2_visual"]:
		boss_queue.clear()
	start_boss_order(options, details)

func play_queued_boss_order() -> bool:
	if boss_queue.is_empty():
		return false
	var order: Dictionary = boss_queue.pop_front()
	order.emendando = true
	report.event(step, &"encadeamento_chefe", {"de": game.guardian.state, "movimento": order.movimento,
		"agendada_s": order.em, "velocidade": order.velocidade})
	start_boss_order(order)
	return true

func start_boss_order(order: Dictionary, details := {}) -> void:
	var move: String = order.movimento
	if not boss_action.is_empty() and move not in ["encarar", "fase2_visual"] and not boss_contact:
		event(&"boss_miss", game.hero.global_position, {"golpe": boss_action})
	if not details.is_empty():
		report.event(step, &"ordem_chefe", details)
	if move in game.guardian.ATTACKS:
		boss_action = move
		boss_contact = false
		saw_dodge = false
	elif move not in ["encarar", "fase2_visual"]:
		boss_action = ""
	game.guardian.direct(order, game.hero.global_position)

func hero_commands() -> Dictionary:
	var hero: CharacterBody3D = game.hero
	var commands := {"guard": guarded or not guard_step.is_empty(), "world_move": true}
	var march := Vector3.ZERO
	if not guard_step.is_empty():
		commands.face_guard = true
		var heading: Vector3 = hero.toward(game.guardian.chest())
		match guard_step:
			"recuar": march = -heading
			"esquerda": march = Vector3.UP.cross(heading)
			"direita": march = heading.cross(Vector3.UP)
	while not path.is_empty():
		var remaining := Route.flat(path.front() - hero.global_position)
		if remaining.length() > 0.16:
			march = remaining.normalized()
			commands.remaining_m = remaining.length()
			break
		event(&"ponto_heroi", hero.global_position)
		path.pop_front()
	commands.march = march
	commands.sprint = running and (hero.stamina > 7.0 if hero.state in ["run", "run_start"] else hero.stamina > 32.0)

	if not chain_from.is_empty() and hero.state == chain_from:
		commands.chain_clip = chain_to
	else:
		chain_from = ""
		chain_to = ""
	if scripted_action.is_empty():
		return commands
	if not hero.state in hero.LOCOMOTION:
		reject_hero_order()
		scripted_action.clear()
		return commands
	match String(scripted_action.acao):
		"golpe":
			var kind: Variant = scripted_action.get("tipo", 1)
			commands.attack = true
			var default := "attack_2" if Data.number(kind) and float(kind) == 2.0 else "attack_1"
			var requested: String = scripted_action.get("golpe", default)
			commands.attack_clip = hero.attack_clip(requested)
			if requested != commands.attack_clip:
				report.event(step, &"clipe_substituto", {"ator": "heroi", "pedido": requested, "clipe": commands.attack_clip})
			var follow_up: Variant = scripted_action.get("encadear")
			if follow_up == null and kind is String:
				follow_up = hero.moves[commands.attack_clip].get("chains_to", "attack_2" if commands.attack_clip == "attack_1" else "")
			chain_from = commands.attack_clip
			chain_to = hero.attack_clip(follow_up) if follow_up is String else ""
			if follow_up is String and not chain_to.is_empty() and follow_up != chain_to:
				report.event(step, &"clipe_substituto", {"ator": "heroi", "pedido": follow_up, "clipe": chain_to})
			game.directed_hero_contact = contact_override(scripted_action)
			game.directed_hero_damage = scripted_action.get("dano", -1.0)
			game.directed_hero_bone = scripted_action.get("mira_osso", "")
			commands.attack_target = game.attack_target()
		"rolar":
			commands.roll = true
			if scripted_action.has("direcao"):
				commands.march = Route.flat(Data.vector(scripted_action.direcao)).normalized()
		"beber":
			commands.potion = true
		"parry":
			commands.parry = true
		"kneel":
			commands.kneel = true
	return commands

func check_hero_command() -> void:
	if scripted_action.is_empty():
		return
	var states := {"rolar": "roll", "beber": "drink", "parry": "parry", "kneel": "kneel"}
	var action: String = scripted_action.acao
	var expected: String = chain_from if action == "golpe" else states[action]
	if game.hero.state != expected:
		reject_hero_order()
	elif action == "parry":
		parry_options = scripted_action.get("lenta", {})
		if scripted_action.has("lenta"):
			parry_options = {"escala": 0.22, "duracao_s": 0.9, "entrada_s": 0.04, "saida_s": 0.28}
			parry_options.merge(scripted_action.lenta, true)

func reject_hero_order() -> void:
	report.event(step, &"ordem_heroi_recusada", {"acao": scripted_action.acao,
		"estado": game.hero.state, "stamina": game.hero.stamina})

func contact_override(entry: Dictionary) -> String:
	var choice: String = entry.get("contato", "natural")
	return "" if choice == "natural" else choice

func apply_act(entry: Dictionary) -> void:
	game.hero.hp_floor = clampi(int(entry.get("piso_heroi", 0)), 0, game.hero.max_hp)
	game.guardian.hp_floor = clampi(int(entry.get("piso_chefe", 0)), 0, game.guardian.max_hp)
	hero_damage_scale = entry.get("dano_heroi", 1.0)
	guardian_damage_scale = entry.get("dano_chefe", 1.0)
	report.event(step, &"ato", {"id": entry.id, "piso_heroi": game.hero.hp_floor, "piso_chefe": game.guardian.hp_floor,
		"dano_heroi": hero_damage_scale, "dano_chefe": guardian_damage_scale})

func apply_screen(entry: Dictionary) -> void:
	if entry.has("hud"):
		game.hide_interface = not entry.hud
		ramp("hud", 1.0 if entry.hud else 0.0, entry.get("hud_transicao_s", entry.get("transicao_s", 0.0)), "suave")
	for key: String in ["faixas", "escuro"]:
		if entry.has(key):
			ramp(key, clampf(float(entry[key]), 0.0, 1.0), entry.get("transicao_s", 0.0), "suave")
	if entry.has("cartela"):
		card_spec = entry.cartela
		card_start = step
		card = card_spec.texto
	report.event(step, &"tela", entry.duplicate())

func ramp(key: String, to: float, seconds: float, easing: String) -> void:
	var fallback := 1.0 if key == "tempo" else 0.0
	tracks[key] = {"de": track_value(key, fallback), "ate": to, "inicio": step,
		"fim": step + maxi(0, Data.tick(seconds)), "curva": easing}

func track_value(key: String, fallback: float) -> float:
	var jump: Dictionary = tracks[key]
	if jump.is_empty():
		return fallback
	if step >= int(jump.fim):
		return jump.ate
	var t := float(step - int(jump.inicio)) / float(int(jump.fim) - int(jump.inicio))
	return lerpf(jump.de, jump.ate, Data.curve(t, jump.curva))

func update_screen() -> void:
	bars = track_value("faixas", 0.0) * 0.105
	hud_alpha = track_value("hud", 0.0)
	dark = track_value("escuro", 0.0)
	scale = track_value("tempo", 1.0) * parry_scale()
	card_alpha = 0.0
	if card_spec.is_empty():
		return
	var at := float(step - card_start) * Delta
	var duration: float = card_spec.duracao_s
	var enter_for := maxf(0.001, card_spec.get("entrada_s", 0.5))
	var exit_for := maxf(0.001, card_spec.get("saida_s", 0.6))
	if at < duration:
		card_alpha = smoothstep(0.0, enter_for, at) * smoothstep(0.0, exit_for, duration - at)

func parry_scale() -> float:
	if parry_start < 0:
		return 1.0
	var elapsed := float(step - parry_start) * Delta
	var duration: float = parry_timing.duracao_s
	if elapsed >= duration:
		return 1.0
	var enter_for := minf(float(parry_timing.entrada_s), duration * 0.5)
	var exit_for := minf(float(parry_timing.saida_s), duration * 0.5)
	var entry := smoothstep(0.0, enter_for, elapsed) if enter_for > 0.0 else 1.0
	var exit := smoothstep(0.0, exit_for, duration - elapsed) if exit_for > 0.0 else 1.0
	return lerpf(1.0, float(parry_timing.escala), entry * exit)

func parry_is_accented() -> bool:
	return not parry_options.is_empty()

func update_camera() -> void:
	if shots.update(step, Delta, bars):
		var shot: Dictionary = shots.list[shots.index]
		report.event(step, &"plano", {"id": shot.id, "camera": shot.tipo, "mescla_s": shots.blend_duration(shot)})

func event(which: StringName, point: Vector3, details: Dictionary = {}) -> void:
	if which == &"contato_sem_dano":
		boss_contact = true
	elif which == &"dodge":
		boss_contact = true
		details.golpe = boss_action
		if saw_dodge:
			return
		saw_dodge = true
	elif which == &"boss_death" and game.guardian.death_entry_s > 0.0:
		details.inicio_clipe_s = game.guardian.death_entry_s
	elif which == &"parry":
		boss_contact = true
		details.golpe = &"sweep"
		details.postura = game.guardian.poise
		details.clipe_chefe = game.guardian.visual.clip
		if parry_is_accented():
			parry_start = step
			parry_timing = parry_options
			details.lenta = parry_timing
		if shots.aparo(step + 1, point):
			details.corte = shots.shot_at(step + 1).id
	details.posicao = Route.as_array(point)
	report.event(step, which, details)

func damage(target: StringName, attack: String, before: int, after: int, point: Vector3, critical: bool, contact_detail := {}) -> void:
	if target == &"heroi":
		boss_contact = true
	var details := {"alvo": String(target), "golpe": attack, "vida_antes": before, "vida_depois": after,
		"quantidade": before - after, "critico": critical, "reacao": game.hero.state if target == &"heroi" else game.guardian.state}
	if target == &"chefe":
		details.parte = contact_detail.get("parte", "")
		details.contato_visual = contact_detail
	else:
		details.parte = "corpo"
	event(&"dano", point, details)

func request_draw() -> bool:
	if mode != "quadros" or capture_index >= capture_steps.size():
		return false
	next_draw = step
	draw_wait = true
	return true

func process_step(_delta: float) -> void:
	if not draw_wait:
		return
	RenderingServer.force_draw(false, Delta)
	if next_draw == capture_steps[capture_index]:
		var path_out := "%s/quadro-%06d.png" % [output, next_draw]
		var absolute: String = game.output_path(path_out)
		DirAccess.make_dir_recursive_absolute(absolute.get_base_dir())
		var image := game.view.get_texture().get_image() as Image
		if image == null or image.is_empty() or image.get_size() != game.resolution or image.save_png(absolute) != OK:
			fail("Falhou ao gravar " + absolute)
			return
		files.append(path_out)
		capture_index += 1
		if capture_index == capture_steps.size():
			finished = true
			finish.call_deferred()
	draw_wait = false

func finish() -> void:
	if mode == "janela":
		game.get_tree().quit()
		return
	var path_out := output.path_join("eventos.json")
	if not game.write_json(path_out, report.result(game, shots, step, files)):
		fail("Falhou ao gravar " + path_out)
		return
	print("Confronto: %d passos, %d eventos, %d amostras, %d PNGs em %s." % [
		step, report.events.size(), report.positions.size(), files.size(), game.output_path(output)])
	game.get_tree().quit()

func fail(message: String) -> void:
	finished = true
	draw_wait = false
	printerr("Confronto: ", message)
	game.get_tree().quit(2)
