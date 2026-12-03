extends RefCounted

const Hero := preload("res://combat/hero.gd")
const Boss := preload("res://combat/guardian.gd")
const Route := preload("res://tools/route.gd")
const MOUSE_DEVICE := 73
var checks: Dictionary = {}
var held_movement_keys: Array[Key] = []

func run(game: Node) -> void:
	Input.use_accumulated_input = false
	game.get_window().focus_exited.connect(restore_held_movement.call_deferred)
	game.get_window().focus_entered.connect(restore_held_movement.call_deferred)
	Engine.max_physics_steps_per_frame = 1
	await ticks(game, 5)
	key(KEY_ENTER, true)
	await ticks(game, 1)
	key(KEY_ENTER, false)
	verify("início", game.status == "playing")
	var walk_speed: float = game.hero.moves.walk.speed
	var run_speed: float = game.hero.moves.run.speed
	var roll: Dictionary = game.hero.moves.roll
	var windows: Array = roll.iframes
	var roll_mid := frames((float(windows[0]) + float(windows[1])) * 0.5)
	var roll_late := frames(float(windows[1]) + 0.065)
	var attack_1: Dictionary = game.hero.moves.attack_1
	# The marker puts the capsule above the first tread. Exclude the spawn
	# fall from the walking measurement and start the clock on a physics tick.
	for tick in Engine.physics_ticks_per_second:
		if game.hero.is_on_floor():
			break
		await game.stepped
	var on_stairs: bool = game.hero.is_on_floor()
	var walked := await stair_input(game, KEY_W, "walk", walk_speed, 0.70)
	verify("W anda e desce", on_stairs and walked)
	var ran := await stair_input(game, KEY_SHIFT, "run", run_speed, 41.0 / Engine.physics_ticks_per_second)
	verify("Shift corre", ran)
	key(KEY_W, false)
	key(KEY_SHIFT, false)
	await ticks(game, 70)
	var balance: float = game.hero.stamina
	var before_roll: Vector3 = game.hero.global_position
	key(KEY_SPACE, true)
	await ticks(game, 1)
	key(KEY_SPACE, false)
	verify("Espaço rola e gasta 28", game.hero.state == "roll" and is_equal_approx(game.hero.stamina, balance - 28.0))
	verify("rolagem começa vulnerável", not game.hero.has_iframes())
	await ticks(game, roll_mid)
	verify("meio da rolagem é invulnerável", game.hero.has_iframes() and not game.hero.damage(10))
	await ticks(game, roll_late - roll_mid)
	verify("rolagem termina vulnerável", not game.hero.has_iframes())
	verify("rolagem desloca", game.hero.global_position.distance_to(before_roll) > float(roll.get("travel", 2.7)) * 0.53)
	await ticks(game, maxi(9, frames(roll.duration + 0.48) - roll_late))
	balance = game.hero.stamina
	click(true)
	await ticks(game, 1)
	click(false)
	verify("mouse ataca e gasta 24", game.hero.state == "attack_1" and is_equal_approx(game.hero.stamina, balance - 24.0))
	await check_combo(game, attack_1, balance)
	await ticks(game, frames(game.hero.moves.attack_2.duration + 0.27))
	game.hero.damage(69)
	await ticks(game, frames(game.hero.moves.hit.duration + 0.06))
	key(KEY_E, true)
	await ticks(game, 1)
	key(KEY_E, false)
	verify("E usa uma das 3 poções", game.hero.potions == 2 and game.hero.state == "drink")
	await ticks(game, frames(game.hero.moves.drink.heal_at + 0.15))
	verify("poção recupera vida", game.hero.hp == Hero.MAX_HP)
	var yaw: float = game.camera.yaw
	var mouse := InputEventMouseMotion.new()
	mouse.device = MOUSE_DEVICE
	mouse.relative = Vector2(108.0, -43.0)
	Input.parse_input_event(mouse)
	await ticks(game, 1)
	verify("giro mantém o peito do herói na tela", game.camera.is_position_in_frustum(game.hero.global_position + Vector3.UP * 1.4))
	verify("mouse gira a câmera", absf(angle_difference(yaw, game.camera.yaw)) > 0.10)
	var middle := InputEventMouseButton.new()
	middle.button_index = MOUSE_BUTTON_MIDDLE
	middle.pressed = true
	Input.parse_input_event(middle)
	await ticks(game, 1)
	verify("roda trava no Guardião ajoelhado", game.locked)
	middle.pressed = false
	Input.parse_input_event(middle)
	await ticks(game, 1)
	pad(JOY_BUTTON_RIGHT_STICK, true)
	await ticks(game, 1)
	pad(JOY_BUTTON_RIGHT_STICK, false)
	verify("R3 libera o alvo antes do combate", not game.locked)
	axis(JOY_AXIS_TRIGGER_LEFT, 1.0)
	await ticks(game, 1)
	verify("LT levanta a guarda", game.hero.guarding)
	axis(JOY_AXIS_TRIGGER_LEFT, 0.0)
	await ticks(game, frames(game.hero.moves.drink.duration + 0.15))
	axis(JOY_AXIS_TRIGGER_RIGHT, 1.0)
	await ticks(game, 1)
	verify("RT ataca", game.hero.state == "attack_1")
	axis(JOY_AXIS_TRIGGER_RIGHT, 0.0)
	key(KEY_ESCAPE, true)
	await ticks(game, 1)
	key(KEY_ESCAPE, false)
	verify("Esc pausa", game.status == "paused")
	await ticks(game, 2)
	key(KEY_ESCAPE, true)
	await ticks(game, 1)
	key(KEY_ESCAPE, false)
	verify("Esc retoma", game.status == "playing")
	key(KEY_H, true)
	await ticks(game, 1)
	key(KEY_H, false)
	verify("H esconde interface", game.hide_interface)
	game.hero.damage(Hero.MAX_HP)
	await ticks(game, frames(game.hero.moves.death.duration + 0.12))
	verify("morte mostra tela", game.status == "dead" and game.hero.hp == 0)
	key(KEY_ENTER, true)
	await ticks(game, 1)
	key(KEY_ENTER, false)
	verify("recomeço restaura vida e chefe", game.status == "playing" and game.hero.hp == Hero.MAX_HP and game.hero.potions == 3 and game.guardian.state == "kneel_idle" and game.guardian.hp == Boss.MAX_HP)
	verify("recomeço na soleira", game.hero.global_position.distance_to(game.stage.retry_position()) < 0.6)
	key(KEY_W, true)
	await ticks(game, frames(2.36 / walk_speed))
	key(KEY_W, false)
	verify("cruzar a soleira aciona chefe", game.guardian.state == "rise")
	key(KEY_Q, true)
	await ticks(game, 1)
	key(KEY_Q, false)
	var manifest := Hero.Data.read_manifest("res://assets/personagens/heroi_anims.json")
	var guard := Hero.Data.move_set(manifest, {}, ["idle_guarda", "walk_guarda", "guarda_esq"])
	var clips: Dictionary = game.hero.visual.clip_names
	var left_clip := "walk"
	if guard.has("guarda_esq") and clips.has("guarda_esq"):
		left_clip = "guarda_esq"
	elif guard.has("walk_guarda") and clips.has("walk_guarda"):
		left_clip = "walk_guarda"
	game.hero.invulnerable = true
	key(KEY_A, true)
	await ticks(game, 1)
	key(KEY_A, false)
	verify("Q trava a mira e A usa o passo de guarda", game.locked and game.hero.visual.clip == left_clip)
	await ticks(game, 1)
	pad(JOY_BUTTON_RIGHT_STICK, true)
	await ticks(game, 1)
	pad(JOY_BUTTON_RIGHT_STICK, false)
	verify("R3 destrava a mira", not game.locked)
	await ticks(game, frames(game.guardian.moves.rise.duration + 0.34))
	pad(JOY_BUTTON_B, true)
	await ticks(game, 1)
	pad(JOY_BUTTON_B, false)
	verify("B rola", game.hero.state == "roll")
	await ticks(game, frames(roll.duration + 0.26))
	pad(JOY_BUTTON_RIGHT_SHOULDER, true)
	await ticks(game, 1)
	pad(JOY_BUTTON_RIGHT_SHOULDER, false)
	var single_attack: bool = game.hero.state == "attack_1"
	var before_end := frames(attack_1.duration) - 2
	await ticks(game, before_end)
	single_attack = single_attack and game.hero.state == "attack_1"
	var recovery := 0.22
	if game.hero.offers("idle_guarda"):
		# An unlocked attack finishes mixing into guard before relaxing to idle.
		recovery = maxf(recovery, game.hero.blend_time("attack_1", "idle_guarda") + 0.05)
	await ticks(game, frames(attack_1.duration + recovery) - before_end)
	verify("RB ataca até o fim sem buffer", single_attack and game.hero.state == "idle")
	game.hero.invulnerable = false
	game.hero.damage(30)
	game.hero.invulnerable = true
	await ticks(game, frames(game.hero.moves.hit.duration + 0.06))
	pad(JOY_BUTTON_X, true)
	await ticks(game, 1)
	pad(JOY_BUTTON_X, false)
	verify("X bebe poção", game.hero.state == "drink" and game.hero.potions == 2)
	await ticks(game, frames(game.hero.moves.drink.duration + 0.16))
	var lateral: Vector3 = game.hero.global_position
	axis(JOY_AXIS_LEFT_X, 1.0)
	await ticks(game, 18)
	axis(JOY_AXIS_LEFT_X, 0.0)
	verify("analógico esquerdo move", lateral.distance_to(game.hero.global_position) > walk_speed * 0.12)
	yaw = game.camera.yaw
	axis(JOY_AXIS_RIGHT_X, 1.0)
	await ticks(game, 18)
	axis(JOY_AXIS_RIGHT_X, 0.0)
	verify("analógico direito gira câmera", absf(angle_difference(yaw, game.camera.yaw)) > 0.3)
	for entry: Array in [
		[KEY_A, Vector3.LEFT, "A desloca à esquerda"],
		[KEY_S, Vector3.BACK, "S recua"],
		[KEY_D, Vector3.RIGHT, "D desloca à direita"],
	]:
		var origin: Vector3 = game.hero.global_position
		var direction: Vector3 = entry[1].rotated(Vector3.UP, game.camera.yaw)
		key(entry[0], true)
		await ticks(game, 19)
		key(entry[0], false)
		var displacement: Vector3 = game.hero.global_position - origin
		verify(entry[2], displacement.dot(direction) > walk_speed * 0.13)
		await ticks(game, 12)
	# Start this contact check from a known idle pose, independent of the
	# preceding camera, strafe, poise and potion tests.
	battle_setup(game, attack_1.reach)
	game.guardian.enter("idle")
	game.guardian.visual.snap("idle", game.guardian.moves.idle)
	game.guardian.patrol_clock = game.guardian.moves.idle.duration
	var foot: Vector3 = game.guardian.foot(-1)
	var approach: Vector3 = game.guardian.global_basis.z.rotated(Vector3.UP, float(attack_1.get("half_angle", 0.0)) * 0.45)
	var test_spot: Vector3 = foot - approach * float(attack_1.reach) * 0.78
	if game.graybox:
		test_spot.x = game.guardian.global_position.x
	test_spot.y = game.stage.arena.y + 0.05
	game.hero.reset(test_spot)
	game.locked = true
	await ticks(game, 5)
	var hp_before: int = game.guardian.hp
	var confirmed_before: int = game.hit_stop_count
	var stamina_before: float = game.hero.stamina
	click(true)
	await ticks(game, 1)
	click(false)
	var spent: bool = is_equal_approx(game.hero.stamina, stamina_before - Hero.ATTACK_COST)
	var observed_stop := 0.0
	for tick in frames(attack_1.active[1]) + 2:
		await ticks(game, 1)
		observed_stop = maxf(observed_stop, game.hitstop)
	var confirmed: bool = spent and game.guardian.hp == hp_before - int(attack_1.damage) \
		and game.hit_stop_count == confirmed_before + 1 and is_equal_approx(observed_stop, 0.055)
	var idle_clip := "idle_guarda" if guard.has("idle_guarda") and game.hero.visual.clip_names.has("idle_guarda") else "idle"
	game.hero.invulnerable = true
	await ticks(game, frames(float(attack_1.duration) - float(game.hero.elapsed) + 0.10))
	game.hero.invulnerable = false
	verify("golpe confirmado com hit-stop de 55 ms e retorno ao parado com mira", confirmed
		and game.locked and game.hero.visual.clip == idle_clip)
	game.guardian.enter("idle")
	game.guardian.take_damage(ceili(float(Boss.MAX_HP) * 0.5), game.guardian.global_position)
	await ticks(game, 9)
	verify("vida pela metade aciona fase 2", game.guardian.phase == 2 and game.guardian.state == "phase2"
		and game.guardian.visual.clip == "phase2")
	game.guardian.take_damage(Boss.MAX_HP, game.guardian.global_position)
	await ticks(game, ceili(float(game.guardian.moves.death.duration) * 60.0) + 16)
	verify("chefe a 0 encerra em vitória", game.status == "won" and game.guardian.hp == 0
		and game.guardian.visual.clip == "death")
	if not game.graybox:
		await front_foot_strike(game)
		await real_guardian(game)
	await confrontation_mechanics(game)
	if not game.graybox:
		await guardian_low_clips(game)
	var passed := not checks.values().has(false)
	game.write_json("medicao/controles.json", {"passed": passed, "checks": checks, "checks_passed": checks.values().count(true), "checks_total": checks.size()})
	print("Controles: %d/%d verificações." % [checks.values().count(true), checks.size()])
	game.get_tree().quit(0 if passed else 1)

func stair_input(game: Node, code: Key, state: String, speed: float, budget: float) -> bool:
	var hero: CharacterBody3D = game.hero
	var origin := hero.global_position
	key(code, true)
	Input.flush_buffered_events()
	var moved := false
	for tick in frames(budget):
		await game.stepped
		var travelled := origin - hero.global_position
		var descended := state == "run" or travelled.y > speed * 0.125
		if hero.state == state and travelled.z > speed * 0.48 and descended:
			moved = true
			break
	if not moved:
		print("Escada ", state, " de ", origin, " até ", hero.global_position, " em ", frames(budget),
			" passos físicos. Estado ", hero.state, ", W ", Input.is_action_pressed("forward"),
			", Shift ", Input.is_action_pressed("sprint"), ", chão ", hero.is_on_floor(), ", yaw ", game.camera.yaw)
	await game.get_tree().process_frame
	return moved

func check_combo(game: Node, first: Dictionary, initial_stamina: float) -> void:
	var hero: Node = game.hero
	var window: Array = first.get("chain_window", first.active)
	var chain_at: float = first.get("chain_cut_s", first.duration)
	var press_at := (float(window[0]) + minf(float(window[1]), chain_at)) * 0.5
	var delta := 1.0 / Engine.physics_ticks_per_second
	var sent := false
	var sampled_lockout := false
	var held_stamina := true
	var paid_second := false
	var cut_on_time := false
	for tick in frames(first.duration) + 3:
		var stamina_before: float = hero.stamina
		var since: float = hero.since_action
		var before: float = hero.elapsed
		var press := not sent and before + delta >= press_at
		if press:
			click(true)
			sent = true
		await ticks(game, 1)
		if press:
			click(false)
		if hero.state == "attack_2":
			var regen := maxf(0.0, since + delta - maxf(since, Hero.STAMINA_WAIT)) * Hero.STAMINA_RATE
			var before_cost := minf(Hero.MAX_STAMINA, stamina_before + regen)
			paid_second = is_equal_approx(hero.stamina, before_cost - Hero.ATTACK_COST)
			cut_on_time = before < chain_at and before + delta + 0.000001 >= chain_at
			break
		if hero.state != "attack_1":
			break
		if hero.since_action < Hero.STAMINA_WAIT:
			sampled_lockout = true
			held_stamina = held_stamina and is_equal_approx(hero.stamina, initial_stamina - Hero.ATTACK_COST)
	verify("stamina respeita 0,6 s", sampled_lockout and held_stamina)
	verify("ataque em buffer encadeia no tempo do manifesto", sent and hero.state == "attack_2" and paid_second and cut_on_time)

func front_foot_strike(game: Node) -> void:
	battle_setup(game, 0.0)
	var boss: CharacterBody3D = game.guardian
	var hero: CharacterBody3D = game.hero
	boss.enter("idle")
	boss.visual.snap("idle", boss.moves.idle)
	boss.directed = true
	var ankle: Vector3 = boss.visual.bone("pe_l")
	var toe: Vector3 = boss.visual.bone("ponta_pe_l")
	var tip: Vector3 = boss.visual.bone("biqueira_l") if boss.visual.skeleton.find_bone("biqueira_l") >= 0 else toe
	var front := (toe - ankle).slide(Vector3.UP).normalized()
	hero.reset(Vector3(tip.x, game.stage.arena.y + 0.03, tip.z) + front * 1.5)
	game.locked = true
	await ticks(game, 5)
	var before: int = boss.hp
	click(true)
	await ticks(game, 1)
	click(false)
	await ticks(game, frames(hero.moves.attack_1.active[1]) + 2)
	verify("golpe 1 acerta a biqueira de frente", boss.hp == before - int(hero.moves.attack_1.damage))
	boss.directed = false

func real_guardian(game: Node) -> void:
	var boss: CharacterBody3D = game.guardian
	var hero: CharacterBody3D = game.hero
	var clips := true
	for state: String in Boss.Data.BOSS:
		clips = clips and boss.visual.clip_names.has(state)
	verify("Guardião importado tem os 12 clipes", boss.visual.model != null and clips)
	battle_setup(game, float(boss.moves.slam.reach) * 1.25)
	verify("Guardião ajoelha no clipe real", boss.state == "kneel_idle" and boss.visual.clip == boss.state)
	boss.spawn_intro(hero.global_position)
	verify("plateia vê o clipe rise", boss.state == "rise" and boss.visual.clip == boss.state)
	await ticks(game, frames(float(boss.moves.rise.duration) + 0.08))
	verify("Guardião caminha após se erguer", boss.state == "walk" and boss.visual.clip == boss.state)
	var turn_distance := float(boss.moves.sweep.reach) * 0.72
	for turn: String in ["turn_l", "turn_r"]:
		battle_setup(game, turn_distance)
		boss.enter("idle")
		hero.global_position = boss.global_position + Vector3.LEFT * (turn_distance if turn == "turn_l" else -turn_distance)
		await ticks(game, 2)
		var before: float = boss.rotation.y
		var correct: bool = boss.state == turn and boss.visual.clip == turn
		await ticks(game, frames(float(boss.moves[turn].duration) * 0.75))
		var expected := deg_to_rad(float(boss.moves[turn].turn_degrees)) * smoothstep(0.0, float(boss.moves[turn].duration), boss.elapsed)
		verify("giro pelo clipe " + turn, correct and absf(angle_difference(before, boss.rotation.y) - expected) < 0.03)
	battle_setup(game, float(boss.moves.slam.reach) * 0.24)
	boss.enter("idle")
	await ticks(game, 2)
	verify("patrulha aciona o clipe slam", boss.state == "slam" and boss.visual.clip == boss.state)
	battle_setup(game, float(boss.moves.sweep.reach) * 0.30)
	boss.enter("idle")
	boss.patrol_clock = 9.0
	game.locked = true
	await ticks(game, 30)
	verify("Guardião aguarda no clipe idle", boss.state == "idle" and boss.visual.clip == "idle")
	verify("mira enquadra o herói e a cabeça do Guardião", game.camera.is_position_in_frustum(boss.head_top())
		and game.camera.is_position_in_frustum(hero.global_position) and game.camera.global_position.y > 0.5)
	for point_hit in 3:
		boss.take_damage(1, boss.global_position)
	await ticks(game, 8)
	verify("impactos acumulados acionam stagger", boss.state == "stagger" and boss.visual.clip == boss.state)
	battle_setup(game, 6.0)
	var origin: Vector3 = hero.global_position
	var roll: Dictionary = hero.moves.roll
	key(KEY_SPACE, true)
	await ticks(game, 1)
	key(KEY_SPACE, false)
	var motion: Vector3 = hero.visual.motion_at("roll", float(roll.duration), roll)
	await ticks(game, frames(float(roll.duration)) + 1)
	var actual: Vector3 = hero.global_position - origin
	verify("rolagem percorre os metros da raiz", absf(Vector2(actual.x, actual.z).length() - Vector2(motion.x, motion.z).length()) < 0.08
		and motion.length() > 0.1)
	for distance: float in [7.0, 23.0]:
		battle_setup(game, distance)
		boss.phase = 2
		boss.enter("leap")
		await ticks(game, frames(boss.moves.leap.active[0] + 0.10))
		var error: float = boss.landed_error
		verify("salto a %.0f m cai no marcador (erro %.3f m)" % [distance, error],
			boss.marked and error < 1.0 and boss.visual.clip == "leap")
	for dodge: bool in [false, true]:
		battle_setup(game,float(boss.moves.sweep.reach))
		var crossing := place_in_sweep(game)
		boss.enter("sweep")
		var hp: int = hero.hp
		if not dodge:
			await ticks(game, frames(float(boss.moves.sweep.anticipation)) - 2)
			verify("varrida sinaliza antes de causar dano", hero.hp == hp and not boss.connected)
		if dodge:
			var window: Array = hero.moves.roll.iframes
			var evade_at := crossing - (float(window[0])+float(window[1]))*.5
			await ticks(game,frames(evade_at))
			key(KEY_W, true)
			key(KEY_SPACE, true)
			await ticks(game, 1)
			key(KEY_SPACE, false)
			key(KEY_W, false)
		await ticks(game, frames(float(boss.moves.sweep.active[1]) - boss.elapsed + 0.08))
		verify("lâmina respeita rolagem" if dodge else "lâmina acerta na frente", (hero.hp == hp if dodge else hero.hp < hp)
			and boss.visual.clip == "sweep")

func confrontation_mechanics(game: Node) -> void:
	battle_setup(game, 5.0)
	var hero: Node = game.hero
	var boss: Node = game.guardian
	if not hero.moves.has("parry") or not boss.has_method("receive_parry"):
		for label in ["F abre a janela de aparo", "lâmina aparada sem dano", "aparo fora da janela recebe dano",
			"pisão não pode ser aparado", "postura cheia derruba Guardião", "golpe exposto dá crítico",
			"postura se recupera com o tempo", "salto derruba com invulnerabilidade", "herói levanta e recupera comandos"]:
			verify(label, false)
		return
	var saved: int = hero.hp
	key(KEY_F, true)
	await ticks(game, 1)
	key(KEY_F, false)
	verify("F abre a janela de aparo", hero.state == "parry")
	var window: Array = hero.moves.parry.parry_window_s
	hero.elapsed = (float(window[0]) + float(window[1])) * 0.5
	boss.enter("sweep")
	game.guardian_strike(12, hero.global_position)
	verify("lâmina aparada sem dano", hero.hp == saved and boss.state == "parried"
		and boss.poise > 0.0 and game.hitstop > 0.0)

	battle_setup(game, 5.0)
	boss.enter("sweep")
	hero.enter("parry")
	hero.elapsed = float(window[1]) + 0.005
	game.guardian_strike(12, hero.global_position)
	verify("aparo fora da janela recebe dano", hero.hp == saved - 12 and hero.state == "hit")

	battle_setup(game, 5.0)
	boss.enter("slam")
	hero.enter("parry")
	hero.elapsed = (float(window[0]) + float(window[1])) * 0.5
	game.guardian_strike(12, hero.global_position)
	verify("pisão não pode ser aparado", hero.hp == saved - 12 and hero.state == "knockdown")

	battle_setup(game, 5.0)
	boss.enter("idle")
	boss.poise = boss.POISE_MAX - 1.0
	boss.take_damage(10, boss.global_position)
	verify("postura cheia derruba Guardião", boss.state == "posture_break")
	boss.elapsed = boss.exposure_start()
	var before: int = boss.hp
	boss.take_damage(10, boss.global_position)
	verify("golpe exposto dá crítico", boss.hp == before - roundi(10.0 * boss.CRITICAL_MULTIPLIER))

	battle_setup(game, 5.0)
	boss.enter("idle")
	boss.receive_parry(hero.global_position)
	boss.directed = true
	var poise: float = boss.poise
	boss.tick(boss.POISE_DELAY + 0.5, hero.global_position)
	verify("postura se recupera com o tempo", boss.poise < poise and boss.poise > 0.0)
	boss.directed = false

	battle_setup(game, 7.0)
	boss.enter("leap")
	game.guardian_strike(12, hero.global_position)
	verify("salto derruba com invulnerabilidade", hero.state == "knockdown" and hero.has_iframes()
		and not hero.damage(12) and hero.hp == saved - 12)
	boss.enter("kneel_idle")
	await ticks(game, frames(float(hero.moves.knockdown.duration) + 0.12))
	var getting_up: bool = hero.state == "getup"
	await ticks(game, frames(float(hero.moves.getup.duration) + 0.06))
	verify("herói levanta e recupera comandos", getting_up and not hero.has_iframes() and hero.state in Hero.LOCOMOTION)

func guardian_low_clips(game: Node) -> void:
	var boss: CharacterBody3D = game.guardian
	if not boss.visual.clip_names.has_all(["posture_rise", "death_prostrado"]):
		return
	battle_setup(game, 5.0)
	game.hero.reset(boss.center + Vector3.RIGHT * 8.0)
	boss.global_position = boss.center + Vector3.UP * 0.03
	var origin := boss.global_position
	boss.receive_parry(game.hero.global_position)
	await ticks(game, frames(float(boss.moves.parried.root_window_s[1])))
	verify("aparo recua pela raiz do clipe", absf(boss.global_position.distance_to(origin) - 8.8228) < 0.10)

	boss.global_position = boss.center + Vector3.BACK * 15.0 + Vector3.UP * 0.03
	boss.receive_parry(game.hero.global_position)
	await ticks(game, frames(float(boss.moves.parried.root_window_s[1])))
	verify("recuo para no limite da arena", absf(Route.flat(boss.global_position - boss.center).length() - 16.9) < 0.06)

	boss.global_position = origin
	boss.break_posture()
	await ticks(game, frames(float(boss.moves.posture_break.root_window_s[1])))
	verify("quebra avança pela raiz do clipe", absf(boss.global_position.distance_to(origin) - 3.809) < 0.10)
	await ticks(game, frames(float(boss.moves.posture_break.duration) - boss.elapsed) + 1)
	verify("quebra levanta dos dois joelhos", boss.visual.clip == "posture_rise")
	origin = boss.global_position
	await ticks(game, frames(4.7))
	verify("levantar desloca pela raiz do clipe", boss.visual.clip == "posture_rise" \
		and absf(boss.global_position.distance_to(origin) - 0.601) < 0.10)

	boss.enter("prostrado")
	verify("prostrado protege até as mãos baixarem", not boss.is_exposed())
	await ticks(game, frames(float(boss.moves.prostrado.duration)) + 3)
	verify("prostrado mantém a pose final exposta", boss.visual.clip == "prostrado" and boss.is_exposed())
	boss.take_damage(Boss.MAX_HP, boss.chest())
	verify("morte a partir de quatro apoios", boss.state == "death" and boss.visual.clip == "death_prostrado")

# Observe the imported blade crossing the forward axis. A changed wrist or sword grip
# changes the point at waist height, even when the attack lists the same maximum reach.
func place_in_sweep(game: Node) -> float:
	var boss: Node = game.guardian
	var move: Dictionary = boss.moves.sweep
	var heading: Vector3 = -boss.global_basis.z
	var best := -INF
	var crossing := float(move.active[0])
	var spot: Vector3 = game.hero.global_position
	var samples := maxi(2,frames(float(move.active[1])-float(move.active[0])))
	for i in range(samples+1):
		var t := lerpf(float(move.active[0]),float(move.active[1]),float(i)/samples)
		boss.visual.seek("sweep",t,move)
		var blade: PackedVector3Array = boss.visual.blade()
		if blade.size()!=2: continue
		var edge := blade[0].lerp(blade[1],.90)
		var heading_score := heading.dot((edge-boss.global_position).slide(Vector3.UP).normalized())
		if heading_score>best:
			best = heading_score
			crossing = t
			spot = Vector3(edge.x,spot.y,edge.z)
	boss.visual.snap(boss.state,boss.moves[boss.state])
	game.hero.reset(spot)
	game.last_hero_position = spot
	return crossing

func battle_setup(game: Node, distance: float) -> void:
	game.reset(false)
	var at: Vector3 = game.stage.arena + Vector3.UP * 0.03 + Vector3.BACK * distance * 0.5
	game.guardian.reset(at, 0.0)
	game.hero.reset(at + Vector3.FORWARD * distance)
	game.hero.invulnerable = false
	game.last_hero_position = game.hero.global_position

func frames(seconds: float) -> int:
	return ceili(seconds * Engine.physics_ticks_per_second)

func verify(title: String, condition: bool) -> void:
	checks[title] = condition
	print("%s · %s" % ["OK" if condition else "FALHA", title])

func ticks(game: Node, count: int) -> void:
	for index in count:
		await game.stepped
	# GUI events arrive outside the physics callback that consumed the last action.
	await game.get_tree().process_frame

func restore_held_movement() -> void:
	# macOS clears pressed input when another render window takes focus.
	# The synthetic keyboard is still holding these physical keys.
	for code in held_movement_keys:
		send_key(code, true)
	Input.flush_buffered_events()

func key(code: Key, down: bool) -> void:
	if code in [KEY_W, KEY_A, KEY_S, KEY_D, KEY_SHIFT]:
		if down and not held_movement_keys.has(code):
			held_movement_keys.append(code)
		elif not down:
			held_movement_keys.erase(code)
	send_key(code, down)

func send_key(code: Key, down: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.pressed = down
	Input.parse_input_event(event)

func click(down: bool) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = MOUSE_BUTTON_LEFT
	event.pressed = down
	Input.parse_input_event(event)

func pad(button: JoyButton, down: bool) -> void:
	var event := InputEventJoypadButton.new()
	event.button_index = button
	event.pressed = down
	Input.parse_input_event(event)

func axis(stick_axis: JoyAxis, value: float) -> void:
	var event := InputEventJoypadMotion.new()
	event.axis = stick_axis
	event.axis_value = value
	Input.parse_input_event(event)
