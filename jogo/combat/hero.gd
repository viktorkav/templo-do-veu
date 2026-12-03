extends CharacterBody3D

signal strike(attack: String, move: Dictionary)
signal cue(event: StringName, where: Vector3)

const Data := preload("res://combat/animation_data.gd")
const LegBarriers := preload("res://world/leg_barriers.gd")
const MAX_HP := 150
const MAX_STAMINA := 100.0
const ATTACK_COST := 24.0
const ROLL_COST := 28.0
const PARRY_COST := 15.0
const GUARD_DAMAGE_SCALE := 0.35
const STAMINA_WAIT := 0.6
const STAMINA_RATE := 30.0
const POTION_HEAL := 78
const STEERING_RATE := 12.0
const AIM_RATE := 18.0
const RECOVERY_TURN_RATE := deg_to_rad(480.0)
const RECOVERY_TURN_S := 0.28
const ROLL_BLEND_MIN := 0.25
const ROLL_BLEND_MAX := 0.30
const RUN_BANK := deg_to_rad(7.0)
const BANK_RESPONSE := 11.0
const IDLE_CLIPS := ["idle", "idle_guarda"]
const DIRECTIONAL_GUARD_GAITS := ["guarda_esq", "guarda_dir", "guarda_re"]
const GUARD_GAITS := ["walk_guarda"] + DIRECTIONAL_GUARD_GAITS
const LOCOMOTION := IDLE_CLIPS + ["walk", "run", "run_start", "run_stop"] + GUARD_GAITS
const CYCLE_GAITS := ["walk", "run"]
const GUARD_RECOVERIES := ["hit", "block_hit", "parry", "getup"]
const ATTACK_FALLBACKS := {"attack_alto": "attack_1", "attack_salto": "attack_2", "attack_forte": "attack_2", "estocada": "attack_1"}
const SUBSTITUTE_CLIPS := {"parry": "hit", "block_hit": "hit", "knockdown": "hit", "getup": "idle", "kneel": "idle"}
const RELAX_GUARD_BLEND := 0.40

var moves := Data.HERO.duplicate(true)
var blends := {}
var sync := {}
var travel_heading := Vector3.FORWARD
var bank := 0.0
var brake_scale := 1.0
var visual: Node3D
var body_shape: CollisionShape3D
var hp := MAX_HP
var max_hp := MAX_HP
var hp_floor := 0
var guarding := false
var parry_from := 0.0
var stamina := MAX_STAMINA
var potions := 3
var state := "idle"
var elapsed := 0.0
var guard_recovery_s := 0.0
var recovery_turn_left := 0.0
var facing := Vector3.FORWARD
var invulnerable := false
var since_action := STAMINA_WAIT
var action_heading := Vector3.FORWARD
var strike_confirmed := false
var combo_buffer := ""
var healed := false
var recoil := Vector3.ZERO
var blade_before := PackedVector3Array()
var strike_from := 0.0
var strike_transform := Transform3D.IDENTITY

func prepare(force_fallback: bool) -> void:
	collision_layer = 2
	collision_mask = 1 | 4 | LegBarriers.LAYER
	floor_snap_length = 0.48
	floor_max_angle = deg_to_rad(53.0)
	body_shape = CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.32
	capsule.height = 1.80
	body_shape.shape = capsule
	body_shape.position.y = 0.9
	add_child(body_shape)
	moves.merge(Data.HERO_CONFRONTATION.duplicate(true))
	if not force_fallback:
		var manifest := Data.read_manifest("res://assets/personagens/heroi_anims.json")
		var optional: Array[String] = ["run_start", "run_stop", "idle_guarda"]
		optional.append_array(GUARD_GAITS)
		var animations: Dictionary = manifest.get("animations", manifest)
		for name: String in animations:
			var clip: Variant = animations[name]
			if clip is Dictionary and (clip.has("active") or clip.has("active_window") or clip.has("active_window_s")
					or clip.has_all(["active_start_s", "active_end_s"])):
				if not moves.has(name):
					optional.append(name)
		moves = Data.move_set(manifest, moves, optional)
		for name: String in moves.keys():
			var move: Dictionary = moves[name]
			if move.has("active") and not move.has("damage"):
				move.damage = maxi(1, roundi(50.0 * float(move.get("reach", 2.4)) / 2.4))
		var parry_data: Dictionary = manifest.get("animations", manifest).get("parry", {})
		if parry_data.has("contact_s") and not parry_data.has("parry_window_s"):
			var contact: float = parry_data.contact_s
			moves.parry.parry_window_s = [maxf(0.0, contact - 0.08), minf(float(moves.parry.duration), contact + 0.08)]
		blends = manifest.get("recommended_blend_s", {})
		sync = manifest.get("locomotion_sync", {})

func reset(at: Vector3) -> void:
	collision_mask |= LegBarriers.LAYER
	global_position = at
	velocity = Vector3.ZERO
	facing = Vector3.FORWARD
	rotation.y = 0.0
	max_hp = MAX_HP
	hp = max_hp
	hp_floor = 0
	guarding = false
	parry_from = 0.0
	stamina = MAX_STAMINA
	potions = 3
	since_action = STAMINA_WAIT
	recoil = Vector3.ZERO
	action_heading = facing
	travel_heading = facing
	bank = 0.0
	brake_scale = 1.0
	if visual != null:
		visual.configure_hero(moves)
		visual.rotation.y = 0.0
	enter("idle")
	recovery_turn_left = 0.0
	if visual != null:
		visual.snap(state, moves[state])

func enter(next: String) -> void:
	var previous := state
	state = next
	elapsed = 0.0
	guard_recovery_s = 0.0
	strike_confirmed = false
	combo_buffer = ""
	healed = false
	if visual == null:
		return
	var at := 0.0
	var synchronize := previous != next and (
		(previous in GUARD_GAITS and next in GUARD_GAITS)
		or (previous in CYCLE_GAITS and next in CYCLE_GAITS and sync.has("walk_run")))
	if synchronize:
		at = phase_for_gait(previous, next, visual.hero_time()) * period(next)
	elif previous == "run_start" and next == "run":
		var start: Dictionary = moves[previous]
		var phase: float = sync.get("run_start_exit_phase", start.get("exit_phase", 0.0))
		at = phase * period(next)
	var blend := blend_time(previous, next)
	if next == "idle_guarda" and (previous in GUARD_RECOVERIES or is_attack(previous)):
		guard_recovery_s = blend
	var roll_blend := 0.0
	if next in LOCOMOTION:
		if previous not in LOCOMOTION or previous == "run_stop":
			recovery_turn_left = RECOVERY_TURN_S
		roll_blend = roll_blend_time(next)
	var previous_time: float = visual.hero_time()
	var clip := state
	var clip_move: Dictionary = moves[state]
	if not visual.clip_names.has(state) and SUBSTITUTE_CLIPS.has(state):
		clip = SUBSTITUTE_CLIPS[state]
		clip_move = moves[clip]
	visual.play_hero(clip, clip_move, at, blend, synchronize, roll_blend)
	if not is_on_floor():
		return
	if next == "idle" and previous in CYCLE_GAITS:
		plant_stop(previous, previous_time, blend)
	elif next == "run_stop" and previous == "run" and sync.has("run_stop_entry_phase"):
		var phase := fposmod(previous_time / period(previous) - float(sync.run_stop_entry_phase), 1.0)
		visual.match_hero_brake(phase >= 0.5)

func plant_stop(gait: String, at: float, blend: float) -> void:
	var schedules: Dictionary = sync.get("stop_foot_ik", {})
	var schedule: Dictionary = schedules.get(gait + "->idle", {})
	var phase_key := "walk_idle_entry_phase" if gait == "walk" else "run_idle_direct_entry_phase"
	var contact: float = sync.get(phase_key, 0.0)
	var opposite_foot := fposmod(at / period(gait) - contact, 1.0) >= 0.5
	var speed := velocity.slide(Vector3.UP).length()
	visual.plant_hero_stop(schedule, moves[gait].get("fps", 0.0), opposite_foot,
		travel_heading * speed * blend * 0.5)

func period(gait: String) -> float:
	return moves[gait].get("cycle_duration_s", moves[gait].duration)

func phase_for_gait(from: String, to: String, time: float) -> float:
	var phase := fposmod(time / period(from), 1.0)
	var source: Dictionary = moves[from]
	var destination: Dictionary = moves[to]
	var zero_contact: Variant = source.get("phase_zero_contact")
	if zero_contact != destination.get("phase_zero_contact"):
		return fposmod(phase + 0.5, 1.0)
	if from in GUARD_GAITS and zero_contact == "left":
		var source_right: float = source.get("right_contact_phase", 0.5)
		var destination_right: float = destination.get("right_contact_phase", 0.5)
		if source_right > 0.0 and source_right < 1.0 and destination_right > 0.0 and destination_right < 1.0:
			# Keep the same progress between successive contacts, even when
			# the two clips land their right foot at different phases.
			if phase < source_right:
				return remap(phase, 0.0, source_right, 0.0, destination_right)
			return remap(phase, source_right, 1.0, destination_right, 1.0)
	return phase

func blend_time(from: String, to: String) -> float:
	if from == "idle_guarda" and to == "idle":
		return RELAX_GUARD_BLEND
	# Guard variants use the base gait's timing unless relaxing to standing idle.
	var source := from.trim_suffix("_guarda")
	var destination := to.trim_suffix("_guarda")
	return blends.get(source + "->" + destination,
		blends.get("action_default", minf(0.16, float(moves[to].duration) * 0.22)))

func roll_blend_time(to: String) -> float:
	var blend: float = blends.get("roll->" + to, blends.get("roll->" + to.trim_suffix("_guarda"),
		blends.get("roll->idle", ROLL_BLEND_MIN)))
	return clampf(blend, ROLL_BLEND_MIN, ROLL_BLEND_MAX)

func offers(state_name: String) -> bool:
	return moves.has(state_name) and visual != null and visual.clip_names.has(state_name)

func is_attack(action: String) -> bool:
	return moves.get(action, {}).has("active")

func attack_clip(requested: String) -> String:
	if is_attack(requested) and (requested in ["attack_1", "attack_2"] or offers(requested)):
		return requested
	return ATTACK_FALLBACKS.get(requested, "attack_1" if is_attack(requested) else "")

func idle_clip(guarded: bool) -> String:
	return "idle_guarda" if guarded and offers("idle_guarda") else "idle"

func spend(cost: float) -> bool:
	if stamina < cost:
		return false
	stamina -= cost
	since_action = 0.0
	return true

func damage(amount: int, source := Vector3.INF, heavy := false) -> bool:
	if invulnerable or state == "death" or has_iframes():
		return false
	var blocked := guarding and (state in LOCOMOTION or state == "block_hit")
	if blocked:
		amount = maxi(1, roundi(amount * GUARD_DAMAGE_SCALE))
	hp = maxi(mini(hp, hp_floor), hp - amount)
	var reaction := "hit"
	if hp == 0:
		reaction = "death"
	elif blocked:
		reaction = "block_hit" if offers("block_hit") else "hit"
	elif heavy:
		reaction = "knockdown"
	action_heading = toward(source) if source.is_finite() else facing
	recoil = Vector3.ZERO
	if reaction in ["hit", "death"] and source.is_finite() and not moves[reaction].has("root_motion") \
			and not moves[reaction].has("root_motion_track"):
		recoil = -action_heading * 3.0
	enter(reaction)
	cue.emit(&"hero_death" if hp == 0 else &"hero_hurt", global_position)
	if reaction == "knockdown" or reaction == "block_hit":
		cue.emit(StringName("hero_" + reaction), global_position)
	return true

func can_parry(contact_fraction: float) -> bool:
	if state != "parry":
		return false
	var window: Array = moves.parry.parry_window_s
	var at := lerpf(parry_from, elapsed, contact_fraction)
	return at >= float(window[0]) and at < float(window[1])

func has_iframes() -> bool:
	if state in ["knockdown", "getup"]:
		return true
	var window: Array = moves.roll.iframes
	return state == "roll" and elapsed >= window[0] and elapsed < window[1]

func tick(delta: float, commands: Dictionary, camera_heading: float, target: Vector3, locked: bool,
		combat_over := false, defense_target := Vector3.INF) -> void:
	var input: Vector2 = commands.get("move", Vector2.ZERO)
	guarding = commands.get("guard", false)
	parry_from = elapsed if state == "parry" else 0.0
	var wish := Vector3(input.x, 0.0, input.y).rotated(Vector3.UP, camera_heading)
	wish = wish.normalized() if wish.length_squared() > 0.01 else Vector3.ZERO
	var march: Vector3 = commands.get("march", Vector3.INF)
	if march.is_finite():
		wish = march
	var old_state := state
	var old_elapsed := elapsed
	strike_from = elapsed
	if is_attack(state) and visual != null:
		strike_transform = global_transform
		blade_before = visual.blade()
	else:
		blade_before.clear()
	if state in LOCOMOTION:
		if commands.get("roll", false) and spend(ROLL_COST):
			start_action("roll", wish if not wish.is_zero_approx() else facing)
		elif commands.get("parry", false) and spend(PARRY_COST):
			var defense_heading := toward(defense_target) if defense_target.is_finite() else (toward(target) if locked else facing)
			start_action("parry", defense_heading)
		elif commands.get("attack", false) and spend(ATTACK_COST):
			var aimed: Vector3 = commands.get("attack_target", Vector3.INF)
			start_action(commands.get("attack_clip", "attack_1"),
				toward(aimed) if aimed.is_finite() else (toward(target) if locked else facing))
		elif commands.get("kneel", false):
			enter("kneel")
		elif commands.get("potion", false) and potions > 0 and hp < max_hp:
			potions -= 1
			since_action = 0.0
			enter("drink")
		else:
			select_gait(wish, commands.get("sprint", false) and stamina > 0.0, locked or guarding, combat_over)

	var began_action := old_state in LOCOMOTION and state not in LOCOMOTION
	var step := 0.0 if began_action else delta
	if old_state != state:
		old_elapsed = 0.0
	var move: Dictionary = moves[state]
	if is_attack(state) and step > 0.0:
		var follow_up: String = commands.get("chain_clip", "")
		if commands.get("attack", false) and state == "attack_1":
			follow_up = "attack_2"
		step = combo_step(move, step, follow_up)
	elapsed += step
	var speed: float = move.get("speed", 0.0)
	if visual != null:
		speed = visual.advance_hero(step, speed)
	var turn := steer(wish, target, locked or commands.get("face_guard", false), delta, defense_target)
	if state in ["run", "run_start"]:
		travel_heading = facing
	var displacement := Vector3.ZERO
	if state in ["run_start", "run_stop"]:
		displacement = root_delta(old_elapsed, move, travel_heading) * brake_scale
	elif state in LOCOMOTION:
		if not wish.is_zero_approx() and state != "run":
			if state == "walk_guarda" and old_state == state:
				var heading := rotate_toward(yaw_for(travel_heading), yaw_for(wish), STEERING_RATE * delta)
				travel_heading = Vector3.FORWARD.rotated(Vector3.UP, heading)
			elif state in DIRECTIONAL_GUARD_GAITS and not commands.get("world_move", false) and (is_zero_approx(input.x) or is_zero_approx(input.y)):
				# The lock-on camera frames the Guardian off the hero's forward axis.
				# Give a cardinal input the clip's stride direction in the hero's frame.
				var stick: Array = move.get("stick", [])
				travel_heading = Vector3(float(stick[0]), 0.0, float(stick[1])).rotated(Vector3.UP, rotation.y) \
					if stick.size() == 2 else wish
			else:
				travel_heading = wish
		displacement = travel_heading * speed * step
		if commands.has("remaining_m"):
			displacement = displacement.limit_length(float(commands.remaining_m))
	else:
		if state != "parry":
			displacement = root_delta(old_elapsed, move, action_heading) + recoil * step
		update_action(move, step)
	if state in ["run_start", "run"]:
		stamina = maxf(0.0, stamina - 11.0 * delta)
		since_action = 0.0
	elif not began_action:
		var before := since_action
		since_action += delta
		stamina = minf(MAX_STAMINA, stamina + maxf(0.0, since_action - maxf(before, STAMINA_WAIT)) * STAMINA_RATE)
	# A hit-stop can leave only part of a physics tick active.
	var physics_step := get_physics_process_delta_time()
	velocity.x = displacement.x / physics_step
	velocity.z = displacement.z / physics_step
	velocity.y = maxf(velocity.y - 21.0 * delta, -28.0) if not is_on_floor() else -0.75
	update_leg_collision()
	move_and_slide()
	if visual != null:
		var desired_bank := turn / (STEERING_RATE * delta) * RUN_BANK if state == "run" else 0.0
		bank = lerpf(bank, desired_bank, 1.0 - exp(-BANK_RESPONSE * delta))
		visual.bank_hero(bank)
		visual.animate(state, elapsed, move, step)
		if state not in DIRECTIONAL_GUARD_GAITS:
			visual.orient_guard_stride(travel_heading, facing.rotated(Vector3.UP, visual.rotation.y))

func update_leg_collision() -> void:
	if state == "parry":
		collision_mask &= ~LegBarriers.LAYER
	elif (collision_mask & LegBarriers.LAYER) == 0:
		# If a shank is still crossing the capsule, let it clear before restoring
		# the barrier. Otherwise depenetration would just move the slide to recovery.
		var query := PhysicsShapeQueryParameters3D.new()
		query.shape = body_shape.shape
		query.transform = body_shape.global_transform
		query.collision_mask = LegBarriers.LAYER
		if get_world_3d().direct_space_state.intersect_shape(query, 1).is_empty():
			collision_mask |= LegBarriers.LAYER

func select_gait(wish: Vector3, run: bool, locked: bool, combat_over: bool) -> void:
	if wish.is_zero_approx():
		if state == "run_stop":
			return
		if state in ["run", "run_start"] and offers("run_stop"):
			brake_scale = clampf(velocity.slide(Vector3.UP).length() / float(moves.run.speed), 0.0, 1.0) \
				if state == "run_start" else 1.0
			enter("run_stop")
		else:
			var idle := idle_clip(locked and not combat_over)
			if state == "idle_guarda" and idle == "idle":
				# Finish the recovery mix and stop any remaining gait displacement first.
				if elapsed < guard_recovery_s or not velocity.slide(Vector3.UP).is_zero_approx():
					return
			if state != idle:
				enter(idle)
		return
	if run and state in ["run", "run_start"]:
		return
	if run and state in IDLE_CLIPS and offers("run_start") and velocity.slide(Vector3.UP).is_zero_approx():
		brake_scale = 1.0
		enter("run_start")
		return
	var desired := "walk"
	if run:
		desired = "run"
	elif locked:
		desired = guard_gait(wish)
	if state != desired:
		enter(desired)

func guard_gait(wish: Vector3) -> String:
	var forward := wish.dot(facing)
	var right := wish.dot(facing.cross(Vector3.UP))
	var gait := "walk_guarda"
	if absf(right) > absf(forward):
		gait = "guarda_dir" if right > 0.0 else "guarda_esq"
	elif forward < 0.0:
		gait = "guarda_re"
	if offers(gait):
		return gait
	return "walk_guarda" if offers("walk_guarda") else "walk"

func steer(wish: Vector3, target: Vector3, locked: bool, delta: float, defense_target: Vector3) -> float:
	var before := rotation.y
	if state in ["parry", "block_hit"] and defense_target.is_finite():
		face(toward(defense_target), delta, AIM_RATE)
	elif is_attack(state) or state in ["roll", "hit", "parry", "knockdown", "getup", "block_hit"]:
		face(action_heading, delta, AIM_RATE)
	elif locked and state not in ["run", "run_start", "run_stop"]:
		face(toward(defense_target if defense_target.is_finite() else target), delta, AIM_RATE)
	elif state == "run_stop":
		face(travel_heading, delta, STEERING_RATE)
	elif not wish.is_zero_approx() and state in LOCOMOTION:
		face(wish, delta, STEERING_RATE)
	if visual != null and (recovery_turn_left > 0.0 or not is_zero_approx(visual.rotation.y)):
		# Keep locomotion and attack headings on the gameplay turn.
		var body_yaw := rotate_toward(before + visual.rotation.y, rotation.y, RECOVERY_TURN_RATE * delta)
		visual.rotation.y = angle_difference(rotation.y, body_yaw)
		recovery_turn_left = maxf(0.0, recovery_turn_left - delta)
	return angle_difference(before, rotation.y)

func root_delta(previous: float, move: Dictionary, heading: Vector3) -> Vector3:
	if visual != null and (visual.has_root_motion() or move.get("root_motion") is Dictionary):
		var offset: Vector3 = visual.motion_at(state, elapsed, move) - visual.motion_at(state, previous, move)
		return offset.rotated(Vector3.UP, yaw_for(heading))
	if move.has("travel"):
		var curve_end: float = move.active[1] if move.has("active") else move.duration
		var from := motion_curve(previous, curve_end)
		var to := motion_curve(elapsed, curve_end)
		return heading * float(move.travel) * (to - from)
	return Vector3.ZERO

func combo_step(move: Dictionary, step: float, follow_up: String) -> float:
	if not follow_up.is_empty():
		var window: Array = move.get("chain_window", [])
		if window.size() != 2:
			window = [0.19, move.duration] if state == "attack_1" else [move.active[1], move.duration]
		if elapsed + step >= float(window[0]) and elapsed <= float(window[1]):
			combo_buffer = follow_up
	if move.has("chain_cut_s") and stamina >= ATTACK_COST and not combo_buffer.is_empty():
		var cut := chain_time(move)
		if elapsed < cut:
			# Sample the outgoing pose and root motion at the same point.
			return minf(step, cut - elapsed)
	return step

func chain_time(move: Dictionary) -> float:
	var duration: float = move.duration
	return clampf(float(move.get("chain_cut_s", duration)), float(move.active[1]), duration)

func update_action(move: Dictionary, delta: float) -> void:
	if state == "drink" and not healed and elapsed >= move.heal_at:
		healed = true
		hp = mini(max_hp, hp + POTION_HEAL)
		cue.emit(&"drink", global_position)
	recoil = recoil.move_toward(Vector3.ZERO, 16.0 * delta)

func resolve_strike(target: Vector3, locked: bool, combat_over := false, aimed := Vector3.INF) -> void:
	var move: Dictionary = moves[state]
	if is_attack(state) and not strike_confirmed:
		if elapsed + 0.000001 >= float(move.active[0]) and strike_from <= float(move.active[1]):
			strike.emit(state, move)
	var next := combo_buffer
	if not next.is_empty() and elapsed >= chain_time(move) and spend(ATTACK_COST):
		start_action(next, toward(aimed) if aimed.is_finite() else (toward(target) if locked else facing))
		return
	if elapsed < float(move.duration):
		return
	if state == "run_start":
		enter("run")
	elif state == "run_stop":
		enter(idle_clip(locked and not combat_over))
	elif state == "knockdown":
		start_action("getup", action_heading)
	elif state not in LOCOMOTION and state not in ["death", "kneel"]:
		enter(idle_clip(is_attack(state) or state in GUARD_RECOVERIES or (locked and not combat_over)))

func motion_curve(time: float, duration: float) -> float:
	var t := Data.progress(time, 0.0, duration)
	if state == "roll":
		return t * t * (3.0 - 2.0 * t)
	return t * t * (2.0 - t)

func start_action(action: String, heading: Vector3) -> void:
	action_heading = heading if heading.length_squared() > 0.1 else facing
	enter(action)
	cue.emit(StringName("hero_" + action), global_position)

func toward(target: Vector3) -> Vector3:
	var direction := target - global_position
	direction.y = 0.0
	return direction.normalized() if direction.length_squared() > 0.01 else facing

func face(direction: Vector3, delta: float, speed: float) -> void:
	rotation.y = rotate_toward(rotation.y, yaw_for(direction), delta * speed)
	facing = -basis.z

func yaw_for(direction: Vector3) -> float:
	return atan2(-direction.x, -direction.z)
