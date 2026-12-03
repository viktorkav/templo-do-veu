extends CharacterBody3D

signal cue(event: StringName, where: Vector3, direction: Vector3, measure: float)
signal damage_hero(amount: int, where: Vector3, contact_fraction: float)

const Data := preload("res://combat/animation_data.gd")
const Contact := preload("res://combat/contact.gd")
const MAX_HP := 690
const LEG_RADIUS := 0.92
const ATTACKS := ["slam", "sweep", "leap"]
const POISE_MAX := 100.0
const PARRY_POISE := 46.0
const HIT_POISE := 13.5
const POISE_DELAY := 8.0
const POISE_DECAY := 7.0
const CRITICAL_MULTIPLIER := 2.0
const MASK_MULTIPLIER := 2.5
const MIN_EXPOSURE := 3.5
const MIN_POSTURE_BREAK := 6.25
const SUBSTITUTE_CLIPS := {"parried": "stagger", "posture_break": "kneel_idle", "threat": "phase2", "prostrado": "kneel_idle"}

var moves := Data.BOSS.duplicate(true)
var transitions := {}
var hp := MAX_HP
var max_hp := MAX_HP
var hp_floor := 0
var poise := 0.0
var since_poise := 0.0
var directed := false
var directed_target := Vector3.INF
var directed_contact := ""
var directed_contact_at := -1.0
var directed_dust := 1.0
var directed_dust_explicit := false
var directed_cinematic_jump := false
var directed_rate := 1.0
var directed_phase_light := 0.0
var directed_follow_up := Callable()
var pending_order := {}
var facing_duration := 0.0
var facing_standalone := false
var facing_elapsed := 0.0
var facing_start := 0.0
var facing_angle := 0.0
var pivot_rate := 1.0
var phase := 1
var state := "kneel_idle"
var elapsed := 0.0
var patrol_clock := 0.0
var attacks_started := 0
var aim := Vector3.BACK
var landing := Vector3.ZERO
var departure := Vector3.ZERO
var center := Vector3.ZERO
var visual: Node3D
var impact_emitted := false
var marked := false
var connected := false
var sweep_crossed := false
var phase_due := false
var stagger_due := false
var posture := 0
var turn_start := 0.0
var turn_angle := 0.0
var landed_error := INF
var landing_anchor := Vector3.ZERO
var landing_bone := "canela_r"
var death_samples := PackedVector2Array()
var death_sample_step := 0.0
var death_entry_s := 0.0
var death_clip := "death"

func prepare(force_fallback: bool) -> void:
	collision_layer = 4
	collision_mask = 1 | 2
	var collider := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 1.0
	capsule.height = 6.0
	collider.shape = capsule
	collider.position.y = 3.0
	add_child(collider)
	moves.merge(Data.BOSS_CONFRONTATION.duplicate(true))
	if not force_fallback:
		var manifest := Data.read_manifest("res://assets/personagens/chefe_anims.json")
		moves = Data.move_set(manifest, moves, Data.BOSS_OPTIONAL_CLIPS)
		moves.prostrado.loop = false
		transitions = manifest.get("recommended_blend_s", {})

func has_clip(clip: String) -> bool:
	return moves.has(clip) and visual != null and visual.clip_names.has(clip)

func death_duration() -> float:
	return float(moves[death_clip].duration) - death_entry_s

func bind_landing() -> void:
	if visual == null or visual.skeleton == null or not visual.clip_names.has("leap"):
		return
	var move: Dictionary = moves.leap
	var bones: Array = move.get("effect_bones", [landing_bone])
	if not bones.is_empty() and visual.skeleton.find_bone(bones.front()) >= 0:
		landing_bone = bones.front()
	visual.seek("leap", attack_impact_time(move), move)
	landing_anchor = flat(to_local(visual.bone(landing_bone)))

func bind_low_death() -> void:
	if visual == null or visual.skeleton == null or not visual.clip_names.has("death"):
		return
	var bones: Skeleton3D = visual.skeleton
	if bones.find_bone("bacia") < 0 or bones.find_bone("mascara") < 0:
		return
	const SAMPLES := 40
	var move: Dictionary = moves.death.duplicate()
	death_sample_step = float(move.duration) * 0.8 / SAMPLES
	move.recommended_blend_s = {"in": 0.0}
	visual.begin("death", move)
	for index in range(SAMPLES + 1):
		visual.player.seek(index * death_sample_step * visual.root_scale, true)
		death_samples.append(low_pose_height())

func low_pose_height() -> Vector2:
	return Vector2(visual.bone("bacia").y, visual.bone("mascara").y) - Vector2.ONE * global_position.y

func low_death_entry() -> float:
	var move: Dictionary = moves.death
	if move.has("start_from_" + state + "_s"):
		return clampf(float(move["start_from_" + state + "_s"]), 0.0, float(move.duration))
	if death_samples.is_empty() or not has_rig():
		return 0.0
	var height := low_pose_height()
	var nearest := INF
	var start := 0.0
	for index in death_samples.size():
		var sample := death_samples[index]
		# Prefer a falling pose to lifting the head away from a finishing strike.
		var rise := maxf(0.0, sample.y - height.y)
		var score := height.distance_squared_to(sample) + rise * rise * 2.0
		if score < nearest:
			nearest = score
			start = float(index) * death_sample_step
	return start

func reset(at: Vector3, yaw: float) -> void:
	global_position = at
	rotation.y = yaw
	velocity = Vector3.ZERO
	max_hp = MAX_HP
	hp = max_hp
	hp_floor = 0
	poise = 0.0
	since_poise = 0.0
	phase = 1
	directed_phase_light = 0.0
	phase_due = false
	stagger_due = false
	posture = 0
	attacks_started = 0
	landed_error = INF
	facing_standalone = false
	enter("kneel_idle")
	if visual != null:
		visual.snap(state, moves[state])

func enter(next: String, blend := -1.0, clip_start := 0.0) -> void:
	if not facing_standalone or next == "death":
		facing_duration = 0.0
		facing_standalone = false
	pending_order = {}
	directed_dust = 1.0
	directed_dust_explicit = false
	directed_rate = 1.0
	directed_target = Vector3.INF
	directed_contact = ""
	directed_contact_at = -1.0
	death_clip = "death_prostrado" if next == "death" and state == "prostrado" and has_clip("death_prostrado") else "death"
	state = next
	death_entry_s = clip_start if next == "death" else 0.0
	elapsed = 0.0
	impact_emitted = false
	marked = false
	connected = false
	sweep_crossed = false
	aim = -basis.z
	departure = global_position
	turn_start = rotation.y
	if visual != null:
		var clip := death_clip if state == "death" else state
		var move: Dictionary = moves[clip]
		if not visual.clip_names.has(state) and SUBSTITUTE_CLIPS.has(state):
			clip = SUBSTITUTE_CLIPS[state]
			move = move.duplicate()
			move.loop = moves[clip].get("loop", false)
		if blend >= 0.0 or clip_start > 0.0:
			move = move.duplicate()
			if blend >= 0.0:
				move.recommended_blend_s = {"in": blend}
			move.clip_start_s = clip_start
		visual.begin(clip, move)
	if state in ATTACKS:
		cue.emit(&"telegraph", global_position, aim, float(ATTACKS.find(state)))

func spawn_intro(_hero_position: Vector3) -> void:
	enter("rise")
	cue.emit(&"rise", global_position, aim, 0.0)

func take_damage(amount: int, at: Vector3, mask_hit := false) -> void:
	if state in ["kneel_idle", "rise", "posture_rise", "death"]:
		return
	var exposed := is_exposed()
	if mask_hit:
		amount = roundi(float(amount) * MASK_MULTIPLIER)
	elif exposed:
		amount = roundi(float(amount) * CRITICAL_MULTIPLIER)
	hp = maxi(mini(hp, hp_floor), hp - amount)
	if visual != null:
		visual.reaction = 0.24 if directed and hp == 0 else 0.16
	var accent := 3.0 if directed and hp == 0 else (2.0 if exposed else 1.0)
	cue.emit(&"boss_mask_hit" if mask_hit else &"boss_hit", at, Vector3.UP, accent)
	if hp == 0:
		defeat()
	elif not directed and phase == 1 and hp * 2 <= max_hp:
		phase_due = true
	elif not directed and state not in ["posture_break", "prostrado"]:
		posture += 1
		if posture >= 3:
			stagger_due = true
			posture = 0
	if hp > 0 and amount > 0 and state not in ["posture_break", "prostrado"]:
		add_poise(HIT_POISE)
		if poise >= POISE_MAX and state != "parried":
			break_posture()

func exposure_start() -> float:
	return float(moves.posture_break.get("knee_contact_s", 0.0))

func is_exposed() -> bool:
	if state == "prostrado":
		var move: Dictionary = moves.prostrado
		var window: Variant = move.get("exposed", move.get("exposed_window_s", []))
		var starts: float = window[0] if window is Array and not window.is_empty() else move.get("settled_s", 0.0)
		return elapsed >= starts
	return state == "posture_break" and elapsed >= exposure_start()

func defeat() -> void:
	hp = 0
	if state == "prostrado" and has_clip("death_prostrado"):
		enter("death", 0.25 if elapsed < float(moves.prostrado.duration) else -1.0)
	elif directed and state in ["prostrado", "posture_break", "kneel_idle"]:
		enter("death", low_pose_blend("death"), low_death_entry())
	else:
		enter("death")
	cue.emit(&"boss_death", global_position, aim, 0.0)

func direct(order: Dictionary, hero_position: Vector3) -> void:
	var move: String = order.movimento
	if move == "death_prostrado":
		move = "death"
	var goal: Vector3 = order.goal
	var face_hero: bool = order.get("virar", false) or move == "encarar"
	var turn_seconds: float = order.get("virar_s", 0.0)
	if state == "prostrado" and move not in ["rise", "posture_rise", "death", "encarar", "fase2_visual", "prostrado"]:
		return
	if move == "fase2_visual":
		phase = 2
		directed_phase_light = order.intensidade
		return
	var direction := flat(hero_position - global_position)
	if move != "encarar":
		facing_standalone = false
	if turn_seconds <= 0.0:
		if face_hero and not direction.is_zero_approx():
			rotation.y = yaw_for(direction)
		if move == "encarar":
			facing_duration = 0.0
			facing_standalone = false
		else:
			start_directed(move, goal, hero_position, order)
		return

	# Pick the landing before starting a timed leap, so takeoff keeps the yaw
	# reached in anticipation even when the hero has already moved away.
	if move == "leap":
		goal = arena_point(goal if goal.is_finite() else hero_position)
		direction = flat(goal - global_position)
	var angle := 0.0 if direction.is_zero_approx() else angle_difference(rotation.y, yaw_for(direction))
	var next := move
	if move in ["turn_l", "turn_r"]:
		angle = deg_to_rad(float(moves[move].turn_degrees))
		next = "idle"
	if is_zero_approx(angle):
		if move != "encarar":
			start_directed(next, goal, hero_position, order)
		else:
			facing_duration = 0.0
			facing_standalone = false
		return

	var anticipation := 0.0
	if move in ATTACKS:
		var motion: Dictionary = moves[move]
		anticipation = float(motion.get("anticipation", motion.active[0]))
		if move == "leap":
			anticipation = float(motion.get("takeoff_s", anticipation))
		anticipation /= float(order.velocidade)
		if order.get("emendando", false):
			turn_seconds = minf(turn_seconds, maxf(0.001, anticipation))
	var clip := pivot_clip(angle, turn_seconds)
	var preserve_move := (move == "encarar" and (state != "idle" or not pending_order.is_empty())) \
		or (state in ["prostrado", "posture_break"] and move in ["rise", "posture_rise", "death", "prostrado"])
	var wait_for_turn: bool = move != "encarar" and turn_seconds > anticipation and not order.get("emendando", false)
	if not preserve_move and (not clip.is_empty() or wait_for_turn):
		var waiting := "kneel_idle" if state == "kneel_idle" else "idle"
		enter(clip if not clip.is_empty() else waiting)
		pivot_rate = float(moves[clip].duration) / turn_seconds if not clip.is_empty() else 1.0
		pending_order = order.duplicate()
		pending_order.move = "idle" if move == "encarar" else next
		pending_order.goal = goal
	elif move != "encarar":
		start_directed(next, goal, hero_position, order)
	facing_duration = turn_seconds
	facing_standalone = move == "encarar" and pending_order.is_empty()
	facing_elapsed = 0.0
	facing_start = rotation.y
	facing_angle = angle

func pivot_clip(angle: float, seconds: float) -> String:
	if visual == null or state in ["kneel_idle", "rise", "posture_rise", "posture_break", "prostrado", "death"]:
		return ""
	var clip := "turn_l" if angle > 0.0 else "turn_r"
	var move: Dictionary = moves[clip]
	var difference := absf(rad_to_deg(angle) - float(move.turn_degrees))
	return clip if visual.clip_names.has(clip) and difference <= 8.0 and seconds >= float(move.duration) * 0.75 else ""

func start_directed(move: String, goal: Vector3, hero_position: Vector3, order: Dictionary) -> void:
	if move == "death":
		defeat()
	elif move == "posture_break":
		break_posture()
	elif move in ["rise", "posture_rise"]:
		if state in ["prostrado", "posture_break"] or move == "posture_rise":
			rise_after_break()
		else:
			spawn_intro(hero_position)
	elif move == "prostrado":
		var blend := chain_blend("prostrado") if order.get("emendando", false) else -1.0
		if state == "posture_break" and has_clip("prostrado"):
			blend = 0.25 if elapsed < float(moves.posture_break.duration) else 0.0
		poise = POISE_MAX
		enter("prostrado", blend)
		cue.emit(&"prostrado", global_position, aim, poise)
	else:
		if move in ["turn_l", "turn_r"]:
			turn_angle = deg_to_rad(float(moves[move].turn_degrees))
		enter(move, chain_blend(move) if order.get("emendando", false) else -1.0)
		if move == "phase2":
			phase = 2
			directed_phase_light = order.intensidade
	directed_target = goal
	directed_contact = order.contact
	directed_contact_at = order.get("contato_s", -1.0)
	directed_dust = order.poeira
	directed_dust_explicit = order.get("poeira_explicita", false)
	directed_rate = order.velocidade

func rise_after_break() -> void:
	var next := "posture_rise" if has_clip("posture_rise") else "rise"
	var blend := low_pose_blend(next) if directed else -1.0
	if next == "posture_rise":
		if state == "prostrado":
			blend = float(moves.prostrado.get("recommended_blend_s", {}).get("out", 0.5))
		elif state == "posture_break" and elapsed < float(moves.posture_break.duration):
			blend = 0.25
	poise = 0.0
	enter(next, blend)
	cue.emit(&"rise", global_position, aim, 0.0)

func chain_blend(next: String) -> float:
	var from: Dictionary = moves[state].get("recommended_blend_s", {})
	var to: Dictionary = moves[next].get("recommended_blend_s", {})
	var fallback := minf(0.16, float(moves[next].duration) * 0.22)
	return maxf(from.get("out", 0.0), to.get("in", fallback))

func low_pose_blend(next: String) -> float:
	var target: Dictionary = moves[next].get("recommended_blend_s", {})
	var default := maxf(0.4, chain_blend(next))
	return float(transitions.get(state + "->" + next, target.get("from_" + state, target.get("in", default))))

func awaits_follow_up() -> bool:
	if state == "walk" and directed_target.is_finite():
		return true
	return not pending_order.is_empty() or (state not in ["idle", "walk", "kneel_idle", "death"] and not moves[state].get("loop", false))

func finish_motion() -> void:
	if directed and directed_follow_up.is_valid() and directed_follow_up.call():
		return
	enter("idle")

func walk_directed(delta: float, orient: bool) -> void:
	if not directed_target.is_finite():
		return
	var remaining := flat(directed_target - global_position)
	if remaining.length() < 0.10:
		finish_motion()
		return
	if orient:
		rotation.y = rotate_toward(rotation.y, yaw_for(remaining), delta * 4.0)
	move_and_collide(remaining.limit_length(float(moves.walk.speed) * delta))

func add_poise(amount: float) -> void:
	poise = minf(POISE_MAX, poise + amount)
	since_poise = 0.0

func receive_parry(point: Vector3) -> void:
	add_poise(PARRY_POISE)
	enter("parried")
	connected = true
	cue.emit(&"parry", point, aim, poise)

func break_posture() -> void:
	stagger_due = false
	posture = 0
	poise = POISE_MAX
	enter("posture_break")
	cue.emit(&"posture_break", global_position, aim, poise)

func has_rig() -> bool:
	return visual != null and visual.skeleton != null and visual.played_clip

func foot(side: int) -> Vector3:
	if has_rig():
		return visual.bone("pe_l" if side < 0 else "pe_r")
	if visual != null:
		var joint: Variant = visual.foot_world(side)
		if joint is Vector3:
			return joint
	return global_position + basis * Vector3(1.12 * side, 0.80, -0.24 * side)

func legs(named := false) -> Array[Dictionary]:
	var volumes: Array[Dictionary] = []
	for side: String in ["l", "r"]:
		var ankle: Vector3 = visual.bone("pe_" + side)
		var knee: Vector3 = visual.bone("canela_" + side)
		var toe: Vector3 = visual.bone("ponta_pe_" + side)
		volumes.append({"segment": PackedVector3Array([ankle, knee]), "radius": 0.53})
		# ponta_pe is Mixamo's ToeBase. The metal boot extends to Toe_End.
		var tip_name := "biqueira_" + side
		var tip: Vector3 = visual.bone(tip_name) if visual.skeleton.find_bone(tip_name) >= 0 else toe
		volumes.append({"segment": PackedVector3Array([ankle.lerp(toe, 0.32), tip]), "radius": 0.29})
		if named:
			volumes[-2].bone = "canela_" + side
			volumes[-1].bone = "ponta_pe_" + side
	return volumes

func hurt_volumes() -> Array[Dictionary]:
	var body := legs(true)
	var bones := visual.skeleton as Skeleton3D
	for side: String in ["l", "r"]:
		var hand := "mao_" + side
		var knuckles := "punho_l" if side == "l" else "mao_d_arma"
		if bones.find_bone(hand) < 0:
			continue
		var wrist: Vector3 = visual.bone(hand)
		var palm: Vector3 = visual.bone(knuckles) if bones.find_bone(knuckles) >= 0 else wrist
		var part := volume(wrist, palm, 0.46)
		part.bone = hand
		body.append(part)
	var mask_bone: String = moves.prostrado.get("mask_bone", "mascara") if state == "prostrado" else "mascara"
	if bones.find_bone(mask_bone) >= 0:
		var mask: Transform3D = visual.joint(mask_bone)
		var face := volume(mask.origin, mask.origin + mask.basis.orthonormalized().y * 0.88, 0.62)
		face.bone = "mascara"
		body.append(face)
		if state == "prostrado" and moves.prostrado.has("mask_bone") and has_clip("prostrado"):
			# The chin projects along the face normal when the head tilts down.
			# Fit that edge in bone space, where the skinned mesh reaches z = 0.80 m.
			var chin := volume(mask * Vector3(-0.10, -0.06, 0.63), mask * Vector3(0.10, -0.06, 0.63), 0.17)
			chin.bone = "mascara"
			body.append(chin)
	if is_exposed():
		body.append_array(exposed_volumes())
	return body

func exposed_volumes() -> Array[Dictionary]:
	var body: Array[Dictionary] = []
	for row: Array in [
		["bacia", "peito", 0.96], ["peito", "mascara", 0.65],
		["antebraco_l", "mao_l", 0.42], ["antebraco_r", "mao_r", 0.42],
		["femur_l", "canela_l", 0.60], ["femur_r", "canela_r", 0.60],
	]:
		if visual.skeleton.find_bone(row[0]) >= 0 and visual.skeleton.find_bone(row[1]) >= 0:
			var from: Vector3 = visual.bone(row[0])
			var to: Vector3 = visual.bone(row[1])
			var part := volume(from, from.lerp(to, 0.76) if row[1] == "mascara" else to, row[2])
			part.bone = row[0] if row[1] != "mascara" else "pescoco"
			body.append(part)
	return body

func chest() -> Vector3:
	return visual.bone("peito") if has_rig() else global_position + Vector3.UP * 6.6

func head_top() -> Vector3:
	if has_rig():
		var mask: Transform3D = visual.joint("mascara")
		return mask.origin + mask.basis.orthonormalized().y * 1.55
	return global_position + Vector3.UP * (7.2 if state in ["kneel_idle", "rise", "posture_rise", "prostrado"] else 12.0)

func tick(delta: float, hero_position: Vector3) -> void:
	if poise > 0.0 and (poise < POISE_MAX or state not in ["parried", "posture_break", "prostrado"]):
		var before_decay := maxf(0.0, since_poise - POISE_DELAY)
		since_poise += delta
		poise = maxf(0.0, poise - POISE_DECAY * (maxf(0.0, since_poise - POISE_DELAY) - before_decay))
	var turning := facing_duration > 0.0
	var turn_step := clampf(facing_duration - facing_elapsed, 0.0, delta) if turning else 0.0
	if turning:
		facing_elapsed += turn_step
		rotation.y = facing_start + facing_angle * smoothstep(0.0, facing_duration, facing_elapsed)
		aim = -basis.z
		if facing_elapsed + 0.000001 >= facing_duration:
			facing_duration = 0.0
			facing_standalone = false
	if not pending_order.is_empty():
		elapsed += turn_step
		if visual != null:
			visual.animate(state, elapsed, moves[state], turn_step * pivot_rate)
		if facing_duration == 0.0:
			var order := pending_order
			if order.move == "idle":
				finish_motion()
			else:
				start_directed(order.move, order.goal, hero_position, order)
		return
	if directed:
		delta *= directed_rate
	var previous := elapsed
	elapsed += delta
	var move: Dictionary = moves[death_clip if state == "death" else state]
	var direction := flat(hero_position - global_position)
	if state in ATTACKS:
		tick_attack(delta, previous, hero_position, move)
		return
	if visual != null:
		visual.animate(state, elapsed, move, delta)
	if state in ["parried", "posture_break", "posture_rise"]:
		move_reaction_root(previous, move)
	match state:
		"rise", "posture_rise", "stagger", "phase2", "threat":
			if state == "phase2":
				tick_phase_change(move)
			if elapsed >= float(move.duration):
				patrol_clock = 0.0
				finish_motion()
		"parried":
			if elapsed >= float(move.duration):
				if poise >= POISE_MAX:
					break_posture()
				else:
					finish_motion()
		"posture_break":
			var recovery := maxf(maxf(float(move.duration), MIN_POSTURE_BREAK), exposure_start() + MIN_EXPOSURE)
			if elapsed >= recovery and not (directed and directed_follow_up.is_valid() and directed_follow_up.call()):
				rise_after_break()
		"prostrado":
			if elapsed >= float(move.duration) and directed_follow_up.is_valid():
				directed_follow_up.call()
		"death":
			global_position.y = move_toward(global_position.y, center.y, delta * 6.0)
			if not impact_emitted:
				tick_death_impact(move)
		"turn_l", "turn_r":
			if turning:
				turn_start = rotation.y
				turn_angle = 0.0
			else:
				rotation.y = turn_start + turn_angle * smoothstep(0.0, float(move.duration), elapsed)
			if elapsed >= float(move.duration):
				finish_motion()
		"idle", "walk":
			if not directed:
				patrol(delta, direction)
			elif state == "walk":
				walk_directed(delta, not turning)

func move_reaction_root(previous: float, move: Dictionary) -> void:
	if visual == null or not visual.has_root_motion():
		return
	var offset: Vector3 = visual.motion_at(state, elapsed, move) - visual.motion_at(state, previous, move)
	if flat(offset).is_zero_approx():
		return
	var goal := arena_point(global_position + basis * offset)
	move_and_collide(flat(goal - global_position))

func tick_phase_change(move: Dictionary) -> void:
	var roar: Array = move.get("roar_window_s", [0.0, move.duration])
	if not marked and elapsed + 0.000001 >= float(roar[0]):
		marked = true
		var point: Vector3 = visual.bone("mascara") if has_rig() else head_top()
		cue.emit(&"phase2", point, aim, float(roar[1]) - float(roar[0]))
	if not impact_emitted and elapsed + 0.000001 >= float(move.duration):
		impact_emitted = true
		cue.emit(&"phase2_impact", global_position, aim, 0.0)

func phase_roar_strength() -> float:
	if state != "phase2":
		return 0.0
	var roar: Array = moves.phase2.get("roar_window_s", [0.0, moves.phase2.duration])
	var opens := float(roar[0])
	var closes := float(roar[1])
	return smoothstep(opens, opens + 0.25, elapsed) * (1.0 - smoothstep(closes - 0.4, closes, elapsed))

func tick_death_impact(move: Dictionary) -> void:
	var bone := "ponta_veda"
	var due := elapsed + 0.000001 >= death_duration()
	if death_clip == "death_prostrado":
		for event: Dictionary in move.get("events", []):
			if event.event == "death_impact":
				due = elapsed + 0.000001 >= float(event.time_s)
				bone = event.bone
				break
	else:
		due = due or blade_down()
	if due:
		impact_emitted = true
		var point: Vector3 = visual.bone(bone) if has_rig() else global_position
		cue.emit(&"death_impact", ground_point(point), aim, 0.0)

func blade_at_floor() -> bool:
	return has_rig() and visual.bone("ponta_veda").y <= center.y + 0.24

func blade_down() -> bool:
	return blade_at_floor() and visual.bone("mao_d_arma").y <= center.y + 0.62

func patrol(delta: float, direction: Vector3) -> void:
	if phase_due:
		phase_due = false
		stagger_due = false
		posture = 0
		phase = 2
		attacks_started = 2
		enter("phase2")
		return
	if stagger_due:
		stagger_due = false
		enter("stagger")
		return
	patrol_clock -= delta
	if direction.is_zero_approx():
		return
	var difference := angle_difference(rotation.y, yaw_for(direction))
	var turn_clip := "turn_l" if difference > 0.0 else "turn_r"
	var turn: float = deg_to_rad(float(moves[turn_clip].turn_degrees))
	if absf(difference) > absf(turn) * 0.67:
		turn_angle = turn
		enter(turn_clip)
		return
	var attack: String = ATTACKS[attacks_started % (3 if phase == 2 else 2)]
	var reach: float = moves[attack].reach
	var limit := reach + (float(moves.leap.get("travel", reach)) * 0.40 if attack == "leap" else 0.0)
	# VEDA's tip can reach the full radius. At a slight angle the hero is
	# still in reach, but the Guardião closes to leave room for the whole sweep.
	if attack == "sweep":
		limit *= 0.88
	if direction.length() > limit or (state == "walk" and patrol_clock > 0.0):
		if state != "walk":
			enter("walk")
		var step := -basis.z * float(moves.walk.speed)
		velocity = Vector3(step.x, -1.0, step.z)
		move_and_slide()
	elif patrol_clock <= 0.0:
		attacks_started += 1
		enter(attack)
	elif state != "idle":
		enter("idle")

func tick_attack(delta: float, previous: float, hero_position: Vector3, move: Dictionary) -> void:
	var attack := state
	var start := attack_window_start(move)
	var impact_time := attack_impact_time(move)
	var before := attack_segments(move)
	if visual != null:
		visual.animate(state, elapsed, move, delta)
	if state == "leap":
		move_leap(previous, impact_time, directed_target if directed_target.is_finite() else hero_position, move)
	var after := attack_segments(move)
	if not impact_emitted and elapsed + 0.000001 >= impact_time:
		impact_emitted = true
		impact(after, move)
	var interval := Contact.active_interval(previous, elapsed, move)
	if state == "sweep" and not sweep_crossed and interval.x >= 0.0:
		if after.is_empty() or after[0].segment.size() != 2:
			show_sweep(ground_point(global_position))
		else:
			var tip: Vector3 = after[0].segment[1]
			if flat(tip - global_position).normalized().dot(aim) > 0.93:
				show_sweep(tip)
	if not connected and interval.x >= 0.0:
		if not directed_contact.is_empty():
			var contact_at := clampf(directed_contact_at if directed_contact_at >= 0.0 else impact_time, start, float(move.active[1]))
			if elapsed + 0.000001 >= contact_at:
				var point := hero_position + Vector3.UP
				if directed_contact == "acerta":
					damage_hero.emit(int(move.damage), point, clampf(inverse_lerp(previous, elapsed, contact_at), 0.0, 1.0))
				else:
					cue.emit(&"dodge", point, aim, 0.0)
				connected = true
		elif has_rig():
			var body := PackedVector3Array([hero_position + Vector3.UP * 0.32, hero_position + Vector3.UP * 1.48])
			for index in after.size():
				var part: Dictionary = after[index]
				var contact := Contact.swept_contact(before[index].segment, part.segment, part.radius, body, 0.32, interval)
				if contact.w >= 0.0:
					damage_hero.emit(int(move.damage), Vector3(contact.x, contact.y, contact.z), contact.w)
					break
		else:
			fallback_damage(hero_position, move, Data.progress(elapsed, start, move.active[1]))
	if state != attack:
		return
	if state == "sweep" and not sweep_crossed and elapsed >= float(move.active[1]):
		show_sweep(ground_point(global_position))
	if elapsed >= float(move.duration):
		patrol_clock = 0.34
		finish_motion()

func attack_window_start(move: Dictionary) -> float:
	return maxf(float(move.active[0]), float(move.get("anticipation", 0.0)))

func attack_impact_time(move: Dictionary) -> float:
	var start := attack_window_start(move)
	return maxf(start, float(move.impact_frame) / float(move.fps)) if move.has_all(["impact_frame", "fps"]) else start

func show_sweep(point: Vector3) -> void:
	sweep_crossed = true
	cue.emit(&"sweep_pass", point, aim, 0.0)

func move_leap(previous: float, impact_at: float, hero_position: Vector3, move: Dictionary) -> void:
	var takeoff: float = move.get("takeoff_s", move.anticipation)
	if not marked and elapsed + 0.000001 >= takeoff:
		marked = true
		landing = arena_point(hero_position)
		departure = global_position
		var course := flat(landing - departure)
		if not course.is_zero_approx():
			aim = course.normalized()
			rotation.y = yaw_for(aim)
		cue.emit(&"landing_mark", landing, aim, (impact_at - takeoff) / directed_rate if directed else impact_at - takeoff)
	if not marked or previous >= impact_at:
		return
	var flight := Data.progress(elapsed, takeoff, impact_at)
	var lift := sin(flight * PI) * float(move.get("apex_height_m", 0.0))
	var lateral := 0.0
	if visual != null and visual.has_root_motion():
		var from: Vector3 = visual.motion_at(state, takeoff, move)
		var to: Vector3 = visual.motion_at(state, impact_at, move)
		var motion: Vector3 = visual.motion_at(state, minf(elapsed, impact_at), move) - from
		var baked := flat(to - from)
		if baked.length_squared() > 0.0001:
			flight = clampf(flat(motion).dot(baked) / baked.length_squared(), 0.0, 1.0)
			lateral = flat(motion).dot(Vector3.UP.cross(baked)) / baked.length_squared()
		lift = motion.y
	var root_goal := landing - basis * landing_anchor
	var side := Vector3.UP.cross(flat(root_goal - departure)) * lateral
	global_position = departure.lerp(root_goal, flight) + side + Vector3.UP * lift
	if elapsed + 0.000001 >= impact_at:
		global_position = root_goal
		var contact: Vector3 = visual.bone(landing_bone) if has_rig() else global_position
		landed_error = flat(contact - landing).length()

func attack_segments(move: Dictionary) -> Array[Dictionary]:
	if not has_rig():
		return []
	var bones: Array = move.get("effect_bones", [])
	match state:
		"slam":
			var fist: Vector3 = visual.bone(bones[1] if bones.size() > 1 else "punho_l")
			var knuckle: Vector3 = visual.bone(bones[0] if not bones.is_empty() else "impacto_punho_l")
			return [volume(fist, knuckle, 0.40)]
		"sweep":
			return [{"segment": visual.blade(), "radius": 0.28}]
		"leap":
			var tip: Vector3 = visual.bone(landing_bone)
			var result: Array[Dictionary] = [volume(tip, tip - Vector3.UP * 0.12, 0.45)]
			if landing_bone == "ponta_veda":
				result.append({"segment": visual.blade(), "radius": 0.28})
			for side: String in ["l", "r"]:
				var ankle: Vector3 = visual.bone("pe_" + side)
				var toe: Vector3 = visual.bone("ponta_pe_" + side)
				result.append(volume(ankle.lerp(toe, 0.40), toe, 0.36))
			return result
	return []

func volume(from: Vector3, to: Vector3, radius: float) -> Dictionary:
	return {"segment": PackedVector3Array([from, to]), "radius": radius}

func impact(parts: Array[Dictionary], move: Dictionary) -> void:
	var point := ground_point(global_position)
	if state == "slam" and not parts.is_empty():
		point = ground_point(parts[0].segment[1])
	elif state == "sweep" and not parts.is_empty() and parts[0].segment.size() == 2:
		point = parts[0].segment[1]
	elif state == "leap":
		point = landing
	cue.emit(StringName(state), point, aim, float(move.reach))

func fallback_damage(hero_position: Vector3, move: Dictionary, progress: float) -> void:
	var relative := flat(hero_position - global_position)
	var reach: float = move.reach
	var hit := false
	match state:
		"slam":
			var along := relative.dot(aim)
			hit = absf(relative.dot(aim.cross(Vector3.UP))) < float(move.width) * 0.5 and along >= -0.6 and along <= progress * reach + 1.4
		"sweep":
			var angle := aim.signed_angle_to(relative.normalized(), Vector3.UP)
			hit = relative.length() <= reach and absf(angle - lerpf(-float(move.half_angle), float(move.half_angle), progress)) < 0.55
		"leap":
			hit = relative.length() <= progress * reach + 1.2
	if hit:
		damage_hero.emit(int(move.damage), hero_position + Vector3.UP, 1.0)

func arena_point(point: Vector3) -> Vector3:
	return center + flat(point - center).limit_length(16.9)

func ground_point(point: Vector3) -> Vector3:
	return Vector3(point.x, center.y, point.z)

func flat(vector: Vector3) -> Vector3:
	return Vector3(vector.x, 0.0, vector.z)

func yaw_for(vector: Vector3) -> float:
	return atan2(-vector.x, -vector.z)
