extends RefCounted

const Assets := preload("res://world/assets.gd")
const RATE := 60
const STEPS := 3600
const SHOWCASE_HP := 100
# The first exchange is inside the dais. The leap brings the Guardian to the
# centre and lines up the long death pose with open floor.
const STAGE_FRONT := 8.0
const LEAP_MARK := 4.8
const BEATS := ["slam", "sweep", "phase2", "leap", "death"]
const BURSTS := [&"slam", &"sweep", &"leap", &"phase2_impact", &"death_impact"]

var waypoints: Array[Vector3] = []
var commands_track: Array = []
var recent_impact := ""
var impact_tick := -100
var duel_frames: Array[Dictionary] = []
var sightlines: Array[Dictionary] = []
var next_point := 0
var draw_compiles_at_start := -1
var step := 0
var last_attack := -180
var last_roll := -180
var running := true
var lock_requested := false
var waypoints_reached: Array[Dictionary] = []
var events: Array[Dictionary] = []
var attack_seen := {}
var rolls := 0
var start_at := Vector3.ZERO
var states: Array[Dictionary] = []
var crossed_threshold := false
var beat_times := {}
var next_beat := 0
var victory_tick := -1
var death_tail := 0.
var deadline := STEPS
var hp_changes: Array[Dictionary] = []
var out := Vector3.BACK
var witness_side := Vector3.RIGHT
var edge_gap := INF

func prepare(game: Node) -> void:
	var stage: Node3D = game.stage
	var route: Variant = stage.value_of(["percurso", "route", "percurso_60s"])
	var start: Vector3 = stage.spawn
	var entrance: Vector3 = stage.threshold
	var depth: Vector3 = entrance - start
	if route is Dictionary:
		commands_track = route.get("commands", route.get("comandos", []))
		route = route.get("waypoints", route.get("pontos", []))
	if route is Array:
		for marker: Variant in route:
			var point := Assets.vector(marker, Vector3.INF)
			if point.is_finite():
				waypoints.append(point)
	if waypoints.is_empty():
		for progress: float in [0.32, 0.56, 0.77]:
			waypoints.append(start + depth * progress)
		waypoints.append(entrance.lerp(stage.arena, 0.15))
	# Keep the stair reveal and procession in the 60 s cut. The authored
	# stair waypoint leaves enough time for the full boss death clip.
	if game.guardian.has_rig() and commands_track.is_empty() and waypoints.size() > 2:
		if flat(waypoints[0] - start).length() < 1.0 and waypoints[1].y > entrance.y + 1.0:
			start = waypoints[1].lerp(waypoints[2],.84) + Vector3.UP * .06
			next_point = 2
			game.hero.reset(start)
			game.last_hero_position = start
	out = flat(entrance - stage.arena).normalized()
	witness_side = Vector3.UP.cross(out)
	if game.guardian.has_rig() and commands_track.is_empty():
		game.guardian.global_position = stage.arena + out * STAGE_FRONT + Vector3.UP * (game.guardian.global_position.y - stage.arena.y)
		game.guardian.rotation.y = game.guardian.yaw_for(out)
	start_at = start
	game.guardian.max_hp = SHOWCASE_HP
	game.guardian.hp = SHOWCASE_HP
	var boss: Node = game.guardian
	if game.effects != null:
		death_tail = game.effects.strikes.game_death_tail()
	# The nominal minute is a minimum for the film. Allow longer clips to finish,
	# with a deadline proportional to this set of animations if the route stalls.
	var clips_time: float = boss.moves.rise.duration
	for beat: String in BEATS:
		clips_time += float(boss.moves[beat].duration)
	deadline += ceili((clips_time + death_tail) * RATE)
	# Only this demonstration instance directs health and attack selection.
	# Ordinary strikes still test contact, animate, flash and register their actual hits.
	for attack: String in ["attack_1","attack_2"]:
		game.hero.moves[attack] = game.hero.moves[attack].duplicate(true)
		game.hero.moves[attack]["damage"] = 0

	change_hp(boss,SHOWCASE_HP,"entrada")

func sample(game: Node) -> Dictionary:
	if step==0:
		draw_compiles_at_start=RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_DRAW)
	measure_burst(game)
	step += 1
	var hero: CharacterBody3D = game.hero
	var boss: CharacterBody3D = game.guardian
	var now := float(step) / RATE
	if not crossed_threshold:
		crossed_threshold = flat(game.hero.global_position-game.stage.threshold).dot(flat(game.stage.arena-game.stage.threshold)) >= 0.0
	direct_showcase(game)
	if states.is_empty() or states.back().state != boss.state:
		states.append({"state": boss.state, "seconds": now, "hero": as_array(hero.global_position),
			"guardian": as_array(boss.global_position)})
	if not commands_track.is_empty():
		return recorded(now)
	if boss.state == "kneel_idle":
		return navigate(game, now)
	var commands := {}
	if not game.locked and not lock_requested:
		lock_requested = true
		commands.lock = true
	if hero.state not in hero.LOCOMOTION:
		return commands
	var relative := flat(boss.global_position - hero.global_position)
	var toward := relative.normalized()
	var distance := relative.length()
	var strafe := toward.cross(Vector3.UP)
	var centre: Vector3 = game.stage.arena
	var goal := toward
	var sprint := false
	if boss.state == "death":
		# Watch the fall from the side of the blade's path, on the same slab as the Guardian.
		var witness := flat(centre + witness_side * 6.8 + out * 2.0 - hero.global_position)
		goal = witness.normalized() if witness.length() > .55 else Vector3.ZERO
		sprint = witness.length() > 4.
	elif boss.state == "phase2":
		var lane := centre + witness_side * 6.8 + out * .5
		var from_centre := flat(hero.global_position - centre)
		if from_centre.dot(witness_side) < 5.8 and from_centre.dot(out) > 7.:
			lane = centre + witness_side * 6.8 + out * from_centre.dot(out)
		var way := flat(lane - hero.global_position)
		goal = way.normalized() if way.length() > .45 else Vector3.ZERO
		sprint = way.length() > 2.
	elif boss.state == "leap" and not boss.impact_emitted:
		var from_mark := flat(hero.global_position - (boss.landing if boss.marked else centre - out * LEAP_MARK))
		goal = from_mark.normalized() if from_mark.length() < 7.3 else Vector3.ZERO
		sprint = not goal.is_zero_approx()
	elif boss.state in ["slam", "sweep"] and not boss.impact_emitted:
		var attack: Dictionary = boss.moves[boss.state]
		var opens := float(hero.moves.roll.iframes[0])
		var due: bool = boss.elapsed >= float(attack.active[0]) - opens - .08
		if boss.state == "sweep" and boss.has_rig():
			var blade: PackedVector3Array = boss.visual.blade()
			if blade.size() == 2:
				var tip := flat(blade[1] - boss.global_position)
				var gap := absf(tip.signed_angle_to(-relative, Vector3.UP)) if tip.length() > 1. else PI
				var closing := (edge_gap - gap) * RATE if is_finite(edge_gap) else 0.
				edge_gap = gap
				due = boss.elapsed >= float(attack.active[0]) - .5 and closing > .4 and gap / closing <= opens + .10
		if due and hero.stamina >= hero.ROLL_COST and step - last_roll > RATE:
			var dodge := (toward + strafe * .1).normalized() if boss.state == "slam" else (strafe * .80 - toward * .53).normalized()
			if boss.state == "sweep" and dodge.dot(witness_side) < 0.:
				dodge = (-strafe * .80 - toward * .53).normalized()
			commands.roll = true
			commands.move = move(dodge, game.camera.yaw)
			last_roll = step
			return commands
		var attack_range := 8.1 if boss.state == "slam" else 5.5
		goal = toward if distance > attack_range else Vector3.ZERO
	elif boss.state == "rise" or next_beat == 0:
		goal = toward if distance > 8.0 else Vector3.ZERO
		sprint = distance > 10.5
	elif next_beat == 1 or (boss.state == "leap" and boss.impact_emitted):
		var foot := flat(game.hero_target() - hero.global_position)
		if not boss.has_rig():
			var left := flat(boss.foot(-1) - hero.global_position)
			var right := flat(boss.foot(1) - hero.global_position)
			foot = left if left.length_squared() < right.length_squared() else right
		var reach: float = hero.moves.attack_1.reach
		if absf(foot.length() - reach) < .4 and hero.stamina >= hero.ATTACK_COST and step - last_attack >= 28:
			commands.attack = true
			last_attack = step
			return commands
		goal = foot.normalized() if foot.length() > reach else Vector3.ZERO
		sprint = foot.length() > 4.
	else:
		goal = Vector3.ZERO
	commands.move = move(goal, game.camera.yaw)
	commands.sprint = sprint and hero.stamina > 29.
	return commands

func change_hp(boss: Node, amount: int, reason: String) -> void:
	boss.hp = amount
	hp_changes.append({"tempo_s":float(step)/RATE,"pv":amount,"motivo":reason})

func direct_showcase(game: Node) -> void:
	var boss: Node = game.guardian
	var hero: Node = game.hero
	# Attack selection belongs to this demonstration. The controller still owns the
	# animation, impact, roll invulnerability and contact events.
	boss.patrol_clock = 2.
	boss.stagger_due = false
	boss.posture = 0
	if boss.hp > 25 and attack_seen.has(&"leap"):
		change_hp(boss, 25, "aterrissagem")
	if next_beat >= BEATS.size() or boss.state not in ["idle", "walk", "turn_l", "turn_r"]:
		return
	var toward := flat(hero.global_position - boss.global_position)
	var beat: String = BEATS[next_beat]
	match beat:
		"slam":
			if toward.length() > 10.:
				return
		"sweep":
			if not attack_seen.has(&"slam") or toward.length() > float(boss.moves.sweep.reach) or hero.state == "roll":
				return
			change_hp(boss, 75, "varrida")
		"phase2":
			if not attack_seen.has(&"sweep_pass"):
				return
			change_hp(boss, SHOWCASE_HP / 2, "segunda fase")
			boss.phase_due = true
			boss.patrol(0., toward)
		"leap":
			if not attack_seen.has(&"phase2_impact"):
				return
		"death":
			if not attack_seen.has(&"leap"):
				return
			boss.take_damage(boss.hp, game.hero_target())
			change_hp(boss, 0, "morte")
	next_beat += 1
	beat_times[beat] = float(step) / RATE
	if beat in ["slam", "sweep", "leap"]:
		if beat == "leap":
			# Let the real landing code solve the root from this mark. The follow-through
			# then points away from the entrance, across the centre of the arena.
			var mark: Vector3 = game.stage.arena - out * LEAP_MARK
			var course := flat(mark - boss.global_position)
			boss.rotation.y = boss.yaw_for(course)
			boss.enter(beat)
			boss.directed_target = mark
		else:
			boss.rotation.y = boss.yaw_for(toward)
			boss.enter(beat)

func navigate(game: Node, now: float) -> Dictionary:
	var hero: CharacterBody3D = game.hero
	var stage: Node3D = game.stage
	var goal: Vector3 = stage.threshold.lerp(stage.arena, 0.40)
	while next_point < waypoints.size():
		var current := waypoints[next_point]
		if flat(current - hero.global_position).length() > 0.76:
			goal = current
			break
		waypoints_reached.append({"tick": step, "position": as_array(hero.global_position)})
		next_point += 1
	var commands := {"move": move(flat(goal - hero.global_position).normalized(), game.camera.yaw)}
	if float(hero.moves.run.speed) < 5.0:
		if hero.stamina < 3.0:
			running = false
		elif hero.stamina >= 31.0:
			running = true
		commands.sprint = running
	else:
		commands.sprint = now < 3.85 or (now > 13.0 and now < 17.0) or (now > 20.0 and now < 23.0)
	if stage.scenery_is_fallback:
		if now >= 5.1 and now < 5.64:
			commands.look = Vector2(0.0, -0.32)
		if now >= 6.78 and now < 7.45:
			commands.look = Vector2(0.0, 0.27)
	return commands

func recorded(time: float) -> Dictionary:
	var command := {}
	for item: Variant in commands_track:
		if not item is Dictionary:
			continue
		var start := float(item.get("time", item.get("start", item.get("t", 0.0))))
		var finish := float(item.get("end", start + float(item.get("duration", 1.0 / RATE))))
		if time + 0.00001 < start or time >= finish + 0.00001:
			continue
		for name_key: String in ["move", "look"]:
			var values: Variant = item.get(name_key)
			if values is Array and values.size() == 2:
				command[name_key] = Vector2(values[0], values[1])
		command.sprint = item.get("sprint", false)
		if time - start < 1.0 / RATE:
			for name_key: String in ["roll", "attack", "lock", "potion"]:
				if item.get(name_key, false):
					command[name_key] = true
	return command

func measure_burst(game: Node) -> void:
	if game.effects!=null and game.guardian.has_rig() and game.guardian.state!="kneel_idle" and step % 30 == 0:
		duel_frames.append(framing(game))
	var offset := step-impact_tick
	if offset<0 or offset>=8 or game.effects==null or not game.guardian.has_rig(): return
	var camera: Camera3D = game.camera
	var hero: Vector3 = game.hero.global_position
	var clearance := INF
	for volume: Dictionary in game.guardian.legs():
		var seg: PackedVector3Array = volume.segment
		var closest := Geometry3D.get_closest_points_between_segments(hero+Vector3.UP*.32,hero+Vector3.UP*1.48,seg[0],seg[1])
		clearance = minf(clearance,closest[0].distance_to(closest[1])-float(volume.radius)-.32)
	var impact: Vector3 = game.effects.impact.global_position
	var pixel := camera.unproject_position(impact)/Vector2(game.view.size)
	sightlines.append({"impacto":recent_impact,"quadro":offset+1,"folga_pernas_m":clearance,
		"projecao":framing(game),"contato_uv":[pixel.x,pixel.y],"contato_visivel":camera.is_position_in_frustum(impact),
		"heroi_inteiro":camera.is_position_in_frustum(hero) and camera.is_position_in_frustum(hero+Vector3.UP*1.8)})

func framing(game: Node) -> Dictionary:
	var eye: Camera3D = game.camera
	var size := Vector2(game.view.size)
	var base: Vector3 = game.hero.global_position
	var body_top: Vector3 = base + Vector3.UP * 1.8
	var rig: Skeleton3D = game.hero.visual.skeleton
	if rig != null:
		var neck := rig.find_bone("cabeca")
		if neck>=0: body_top = rig.to_global(rig.get_bone_global_pose(neck).origin) + Vector3.UP*.19
	var boot := eye.unproject_position(base)/size
	var helm := eye.unproject_position(body_top)/size
	var crown := eye.unproject_position(game.guardian.head_top())/size
	# The share of the frame a standing knight takes at this distance. A roll or a fall
	# folds the body, so the pose itself is reported apart.
	var standing := eye.unproject_position(base + Vector3.UP * 1.8)/size
	var gaze := -eye.global_basis.z
	return {"tick":step,"altura_heroi":boot.y-standing.y,"altura_pose":boot.y-helm.y,"bota_uv":[boot.x,boot.y],"elmo_uv":[helm.x,helm.y],"coroa_uv":[crown.x,crown.y],
		"olho":as_array(eye.global_position),"mergulho_graus":rad_to_deg(asin(clampf(-gaze.y,-1.,1.))),"lente_graus":eye.fov,
		"heroi":as_array(base),"chefe":as_array(game.guardian.global_position),"estado_chefe":game.guardian.state,"estado_heroi":game.hero.state}

func track(event: StringName, where: Vector3) -> void:
	if event == &"victory":
		victory_tick = step
	if event in [&"slam",&"leap",&"sweep_pass",&"death_impact",&"phase2_impact"]:
		impact_tick = step
		recent_impact = String(event)
	if event in BURSTS or event in [&"landing_mark", &"phase2", &"rise", &"boss_hit", &"boss_death", &"hero_hit", &"dodge", &"sweep_pass", &"victory"]:
		events.append({"event": String(event), "tick": step, "seconds": float(step) / RATE, "position": as_array(where)})
		attack_seen[event] = int(attack_seen.get(event, 0)) + 1

func report(game: Node) -> Dictionary:
	return {
		"ticks": step,
		"pipelines_compilados_em_draw": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_DRAW)-draw_compiles_at_start,
		"seconds": float(step) / RATE,
		"start": as_array(start_at),
		"finish": as_array(game.hero.global_position),
		"threshold_reached": crossed_threshold,
		"waypoints": waypoints_reached,
		"demonstracao": {"vida_chefe":"limiares roteirizados; golpes do herói mantêm contato e reação","limiares":hp_changes,
			"inicio_dos_golpes_s":beat_times},
		"commands": "marker_track" if not commands_track.is_empty() else "default_route",
		"hero_attacks_landed": game.strike_count,
		"rolls": rolls,
		"guardian_hp": game.guardian.hp,
		"guardian_max_hp": game.guardian.max_hp,
		"hero_hp": game.hero.hp,
		"victory": game.status == "won",
		"states": states,
		"guardian_phase": game.guardian.phase,
		"events": events,
		"coverage": attack_seen,
		"enquadramento_rajadas": sightlines,
		"enquadramento_luta": duel_frames,
	}

func finished(game: Node) -> bool:
	return step >= deadline or (step >= STEPS and complete(game)
		and step - victory_tick >= ceili(death_tail * RATE))

func complete(game: Node) -> bool:
	if game.status != "won" or rolls == 0:
		return false
	for event: StringName in BURSTS:
		if not attack_seen.has(event):
			return false
	return true

static func flat(value: Vector3) -> Vector3:
	return Vector3(value.x, 0.0, value.z)

static func move(direction: Vector3, camera_yaw: float) -> Vector2:
	var camera_direction := direction.rotated(Vector3.UP, -camera_yaw)
	return Vector2(camera_direction.x, camera_direction.z).limit_length()

static func as_array(point: Vector3) -> Array[float]:
	return [point.x, point.y, point.z]
