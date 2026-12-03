extends Node

signal stepped
signal audio_cue(event: StringName, where: Vector3)

const Commands := preload("res://combat/commands.gd")
const Hero := preload("res://combat/hero.gd")
const Guardian := preload("res://combat/guardian.gd")
const Orbit := preload("res://combat/orbit.gd")
const Stage := preload("res://world/stage.gd")
const ActorVisual := preload("res://combat/actor_pose.gd")
const Route := preload("res://tools/route.gd")
const Contact := preload("res://combat/contact.gd")

const Hud := preload("res://render/hud.gd")
const Capture := preload("res://tools/capture.gd")
const ControlTest := preload("res://tools/control_test.gd")
const DEFAULT_RES := Vector2i(3840, 2160)
const HITSTOP := 0.055
const HERO_BLADE_RADIUS := 0.055
const DIRECTED_IMPACTS := {&"slam": 0.55, &"sweep_pass": 0.16, &"leap": 0.70,
	&"phase2_impact": 0.47, &"death_impact": 0.50, &"parry": 0.30}

var view: SubViewport
var arena_world: Node3D
var stage: Node3D
var hero: CharacterBody3D
var guardian: CharacterBody3D
var camera: Camera3D
var status := "ready"
var locked := false
var hide_interface := false
var hitstop := 0.0
var headless := false
var graybox := false
var automation: RefCounted
var test: RefCounted
var args: PackedStringArray
var resolution := DEFAULT_RES
var sim_time := 0.0
var strike_count := 0
var hit_stop_count := 0
var last_hero_position := Vector3.ZERO
var display: TextureRect
var effects: Node3D
var directed := false
var directed_hero_contact := ""
var directed_hero_damage := -1.0
var directed_hero_bone := ""
var hud: Control

func _ready() -> void:
	Commands.install()
	args = OS.get_cmdline_user_args()
	graybox = "--caixa-cinza" in args
	directed = "--confronto" in args or "--quadros-confronto" in args
	headless = DisplayServer.get_name() == "headless"
	resolution = requested_resolution()
	if not headless and "--percurso" in args and "--demo" not in args:
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	view = SubViewport.new()
	view.name = "Render3D"
	view.size = resolution
	view.own_world_3d = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	view.render_target_clear_mode = SubViewport.CLEAR_MODE_ALWAYS
	if not OS.has_feature("web") and RenderingServer.get_current_rendering_method() != "gl_compatibility":
		view.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA
	if OS.has_feature("web") and not has_explicit_res_arg():
		get_tree().root.size_changed.connect(sync_web_resolution)
	add_child(view)
	display = TextureRect.new()
	display.texture = view.get_texture() if not headless else null
	display.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	display.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	display.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(display)
	display.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	arena_world = Node3D.new()
	view.add_child(arena_world)
	stage = Stage.new()
	stage.name = "Cenario"
	arena_world.add_child(stage)
	stage.build(graybox)
	hero = Hero.new()
	hero.name = "Heroi"
	arena_world.add_child(hero)
	hero.prepare(graybox)
	guardian = Guardian.new()
	guardian.name = "Guardiao"
	arena_world.add_child(guardian)
	guardian.prepare(graybox)
	guardian.center = stage.arena
	hero.visual = build_visual(hero, false)
	guardian.visual = build_visual(guardian, true)
	guardian.bind_landing()
	if directed:
		guardian.bind_low_death()
	if not headless:
		effects = load("res://render/stage_render.gd").new()
		effects.name = "LuzEAmbiente"
		arena_world.add_child(effects)
		effects.build(stage)
		hud = Hud.new()
		var hud_parent: Node = view if directed else self
		hud_parent.add_child(hud)
		hud.prepare(self)
	camera = Orbit.new()
	camera.name = "CameraTerceiraPessoa"
	camera.near = 0.08
	camera.far = 240.0
	arena_world.add_child(camera)
	camera.current = true
	camera.directed_impacts = directed
	hero.strike.connect(hero_strike)
	hero.cue.connect(hero_cue)
	guardian.cue.connect(boss_cue)
	guardian.damage_hero.connect(guardian_strike)
	reset(false)
	status = "ready"
	if not headless:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	if "--teste-controles" in args:
		test = ControlTest.new()
		test.run.call_deferred(self)
	elif directed:
		automation = load("res://tools/confronto/sequencia.gd").new()
		automation.prepare(self)
	else:
		var mode := ""
		if "--percurso" in args:
			mode = "percurso"
		elif "--poses" in args:
			mode = "poses"
		elif "--quadros-percurso" in args:
			mode = "quadros"
		if not mode.is_empty():
			if headless:
				printerr("Este modo precisa do renderizador Metal.")
				get_tree().quit(2)
				return
			if mode == "quadros":
				Engine.max_physics_steps_per_frame = 1
			automation = Capture.new()
			automation.prepare(self, mode)

func build_visual(actor: Node3D, is_boss: bool) -> Node3D:
	var visual := ActorVisual.new()
	actor.add_child(visual)
	visual.build(is_boss, graybox)
	return visual

func has_explicit_res_arg() -> bool:
	for argument: String in args:
		if argument.begins_with("--res="):
			return true
	return false

func sync_web_resolution() -> void:
	if view == null:
		return
	var next := requested_resolution()
	if next != view.size:
		resolution = next
		view.size = next

func requested_resolution() -> Vector2i:
	for argument: String in args:
		if not argument.begins_with("--res="):
			continue
		var parts := argument.trim_prefix("--res=").to_lower().split("x", false)
		if parts.size() == 2 and parts[0].is_valid_int() and parts[1].is_valid_int():
			return Vector2i(clampi(int(parts[0]), 64, 8192), clampi(int(parts[1]), 64, 8192))
	if OS.has_feature("web"):
		var win := DisplayServer.window_get_size()
		var w := clampi(win.x if win.x > 0 else 1600, 1280, 1920)
		var h := clampi(roundi(float(w) * 9.0 / 16.0), 720, 1080)
		return Vector2i(w, h)
	return DEFAULT_RES

func reset(at_threshold: bool) -> void:
	if effects != null:
		effects.reset_effects()
	hero.reset(stage.retry_position() if at_threshold else stage.spawn)
	last_hero_position = hero.global_position
	strike_count = 0
	hit_stop_count = 0
	guardian.reset(stage.guardian_spawn, stage.guardian_yaw)
	camera.reset()
	locked = false
	hitstop = 0.0
	sim_time = 0.0
	status = "playing"
	if not headless and automation == null and test == null:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func _input(event: InputEvent) -> void:
	if OS.has_feature("web") and event is InputEventMouseButton and event.pressed and status == "playing" and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	if not directed and event is InputEventMouseMotion and status == "playing":
		var can_look := event.device == ControlTest.MOUSE_DEVICE if test != null else Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
		if can_look:
			camera.mouse(event.relative if test != null else event.screen_relative)

func _process(delta: float) -> void:
	if automation != null:
		automation.process_step(delta)

func _physics_process(delta: float) -> void:
	if automation != null:
		automation.physics_step(delta)
	else:
		tick(delta, Commands.read())
		if effects != null:
			var horizontal := Vector2(hero.velocity.x, hero.velocity.z).length()
			effects.update(delta, hero.global_position, horizontal, camera.global_position)
	stepped.emit()

func tick(delta: float, commands: Dictionary) -> void:
	if commands.get("hud", false):
		hide_interface = not hide_interface
	if commands.get("pause", false):
		if status == "playing":
			status = "paused"
			if not headless:
				Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
			return
		if status == "paused":
			status = "playing"
			if not headless and test == null:
				Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
			return
	if status in ["ready", "dead", "won"]:
		if commands.get("continue", false):
			reset(status == "dead")
		if status == "ready":
			update_camera(delta, Vector2.ZERO)
		return
	if status == "paused":
		return
	if commands.get("lock", false) and guardian.state != "death" and hero.hp > 0:
		locked = not locked
	var active_delta := maxf(0.0, delta - hitstop)
	hitstop = maxf(0.0, hitstop - delta)
	if active_delta > 0.0001:
		sim_time += active_delta
		var defense_target := Vector3.INF
		if guardian.state == "sweep" or hero.state in ["parry", "block_hit"] or commands.get("parry", false) or commands.get("face_guard", false):
			defense_target = guardian.chest()
		hero.tick(active_delta, commands, camera.yaw, hero_target(), locked, guardian.state == "death", defense_target)
		if not directed and guardian.state == "kneel_idle" and stage.crossed(last_hero_position, hero.global_position):
			guardian.spawn_intro(hero.global_position)
		last_hero_position = hero.global_position
		if hero.hp > 0 or guardian.state == "death":
			guardian.tick(active_delta, hero.global_position)
		hero.resolve_strike(hero_target(), locked, guardian.state == "death", attack_target())
		if not directed and (guardian.hp <= 0 or hero.hp <= 0):
			locked = false
		if not directed and hero.state == "death" and hero.elapsed >= float(hero.moves.death.duration):
			status = "dead"
			if not headless:
				Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		if not directed and guardian.state == "death" and guardian.elapsed >= guardian.death_duration():
			status = "won"
			locked = false
			if automation != null:
				automation.event(&"victory", guardian.global_position)
			if not headless:
				Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	if not directed:
		update_camera(delta, commands.get("look", Vector2.ZERO))

func hero_target() -> Vector3:
	if not locked or not guardian.has_rig():
		return guardian.global_position
	var left: Vector3 = guardian.foot(-1)
	var right: Vector3 = guardian.foot(1)
	return left if hero.global_position.distance_squared_to(left) < hero.global_position.distance_squared_to(right) else right

func attack_target() -> Vector3:
	if directed and not directed_hero_bone.is_empty() and guardian.has_rig() \
			and guardian.visual.skeleton.find_bone(directed_hero_bone) >= 0:
		return guardian.visual.bone(directed_hero_bone)
	return Vector3.INF

func update_camera(delta: float, stick: Vector2) -> void:
	var introduction := 0.0
	if guardian.state == "rise":
		var phase := clampf(guardian.elapsed / float(guardian.moves.rise.duration), 0.0, 1.0)
		introduction = sin(phase * PI)
	camera.update_view(delta, hero.global_position, guardian.global_position, guardian.head_top(), locked, introduction, stick)

func hero_strike(attack: String, move: Dictionary) -> void:
	if guardian.state in ["kneel_idle", "rise", "posture_rise", "death"]:
		return
	if directed and directed_hero_contact == "esquiva":
		hero.strike_confirmed = true
		automation.event(&"hero_miss", hero_target(), {"golpe": attack})
		return
	if guardian.has_rig() and hero.visual.weapon != null:
		blade_strike(attack, move)
		return
	if directed and directed_hero_contact == "acerta":
		var forced: Vector3 = hero_target() if locked else guardian.foot(-1)
		confirm_strike(move, forced, "ponta_pe_l", {"forcado": true})
		return
	var impact := Vector3.ZERO
	var nearest := INF
	var part := ""
	for side: int in [-1, 1]:
		var foot: Vector3 = guardian.foot(side)
		var flat := Vector2(foot.x - hero.global_position.x, foot.z - hero.global_position.z)
		var distance := flat.length()
		var approach := Vector3(flat.x, 0.0, flat.y).normalized()
		if foot.y - hero.global_position.y < float(move.get("tip_height_max_m", 2.15)) \
				and foot.y - hero.global_position.y > -0.8 and distance <= float(move.reach) + Guardian.LEG_RADIUS \
				and hero.facing.dot(approach) >= 0.29 and distance < nearest:
			nearest = distance
			impact = foot
			part = "ponta_pe_l" if side < 0 else "ponta_pe_r"
	if is_finite(nearest):
		confirm_strike(move, impact, part)

func blade_strike(attack: String, move: Dictionary) -> void:
	var interval := Contact.active_interval(hero.strike_from, hero.elapsed, move)
	var blade: PackedVector3Array = hero.visual.blade()
	if interval.x < 0.0 or blade.size() != 2:
		return
	var before: Transform3D = hero.strike_transform
	var after: Transform3D = hero.global_transform
	var tip_path: Array = move.get("tip_path_m", [])
	var tip_before := PackedVector3Array()
	var tip_after := PackedVector3Array()
	if not tip_path.is_empty():
		var start := lerpf(hero.strike_from, hero.elapsed, interval.x)
		var end := lerpf(hero.strike_from, hero.elapsed, interval.y)
		var from := before.interpolate_with(after, interval.x) * Contact.tip_at(tip_path, start)
		var to := before.interpolate_with(after, interval.y) * Contact.tip_at(tip_path, end)
		# A zero-length segment lets the same capsule sweep test only the tip.
		tip_before = PackedVector3Array([from, from])
		tip_after = PackedVector3Array([to, to])
	var has_radial_reach := move.has("reach_radial_m")
	var legacy_reach: float = INF if attack in ["attack_1", "attack_2"] else move.get("reach", INF)
	var reach := float(move.get("reach_radial_m", legacy_reach)) + HERO_BLADE_RADIUS
	var body: Array[Dictionary] = guardian.hurt_volumes()
	var earliest := INF
	var bone := ""
	var at := Vector3.ZERO
	for part: Dictionary in body:
		var segment: PackedVector3Array = part.segment
		var hit: Vector4
		if not tip_before.is_empty() and part.bone in ["mascara", "mao_l", "mao_r"]:
			hit = Contact.swept_contact(tip_before, tip_after, HERO_BLADE_RADIUS, segment, part.radius, Vector2(0.0, 1.0))
			if hit.w >= 0.0:
				hit.w = lerpf(interval.x, interval.y, hit.w)
		else:
			hit = Contact.swept_contact(hero.blade_before, blade, HERO_BLADE_RADIUS, segment, part.radius, interval)
		if hit.w < 0.0 or hit.w >= earliest:
			continue
		var point := Vector3(hit.x, hit.y, hit.z)
		var origin := before.origin.lerp(after.origin, hit.w) if has_radial_reach else after.origin
		if Route.flat(point - origin).length() > reach:
			continue
		earliest = hit.w
		at = point
		bone = part.bone
	if is_finite(earliest):
		confirm_strike(move, at, bone, {"distancia_m": 0.0, "lamina": Route.as_array(at), "superficie_chefe": Route.as_array(at)})
		return
	# Give the sword the full active window before resolving a directed hit.
	if not directed or directed_hero_contact != "acerta" or hero.elapsed < float(move.active[1]):
		return
	var missing := INF
	var surface := Vector3.ZERO
	for part: Dictionary in body:
		var segment: PackedVector3Array = part.segment
		var pair := Geometry3D.get_closest_points_between_segments(blade[0], blade[1], segment[0], segment[1])
		var gap := pair[0].distance_to(pair[1]) - float(part.radius)
		if gap < missing:
			missing = gap
			at = pair[0]
			surface = pair[1].move_toward(at, float(part.radius))
			bone = part.bone
	confirm_strike(move, at, bone, {"forcado": true, "distancia_m": maxf(0.0, missing),
		"lamina": Route.as_array(at), "superficie_chefe": Route.as_array(surface)})

func confirm_strike(move: Dictionary, point: Vector3, part: String, contact_detail := {}) -> void:
	hero.strike_confirmed = true
	strike_count += 1
	var mask_hit: bool = part == "mascara" and not contact_detail.get("forcado", false)
	var amount: float = move.damage
	if not directed:
		guardian.take_damage(roundi(amount), point, mask_hit)
		return
	if directed_hero_damage >= 0.0:
		amount = directed_hero_damage
	var before: int = guardian.hp
	var critical: bool = mask_hit or guardian.is_exposed()
	guardian.take_damage(roundi(amount * float(automation.hero_damage_scale)), point, mask_hit)
	contact_detail.parte = part
	automation.damage(&"chefe", hero.state, before, guardian.hp, point, critical, contact_detail)

func guardian_strike(amount: int, point: Vector3, contact_fraction := 1.0) -> void:
	if guardian.state == "sweep" and hero.can_parry(contact_fraction):
		if directed and automation.parry_is_accented():
			var blade: PackedVector3Array = hero.visual.blade()
			var opposing: PackedVector3Array = guardian.visual.blade() if guardian.has_rig() else PackedVector3Array()
			if blade.size() == 2 and opposing.size() == 2:
				var pair := Geometry3D.get_closest_points_between_segments(blade[0], blade[1], opposing[0], opposing[1])
				point = pair[0].lerp(pair[1], 0.5) if pair[0].distance_to(pair[1]) < 0.8 else pair[0]
		guardian.receive_parry(point)
		return
	var attack: String = guardian.state
	var heavy := attack in ["leap", "slam"]
	var before: int = hero.hp
	var scale: float = automation.guardian_damage_scale if directed else 1.0
	var adjusted := roundi(amount * scale)
	if directed and (adjusted <= 0 or before <= hero.hp_floor) and not hero.has_iframes() \
			and not hero.invulnerable and hero.state != "death":
		guardian.connected = true
		automation.event(&"contato_sem_dano", point, {"golpe": attack, "vida": before, "piso": hero.hp_floor})
		return
	if hero.damage(adjusted, guardian.global_position, heavy) and hero.hp < before:
		guardian.connected = true
		if directed:
			automation.damage(&"heroi", attack, before, hero.hp, point, false)
		audio_cue.emit(&"hero_hit", point)
		if effects != null:
			effects.event(&"hero_hit", point, Vector3.ZERO, 0.0)
		freeze_impact(0.15)
	elif automation != null and hero.has_iframes():
		automation.event(&"dodge", point)

func freeze_impact(strength: float, duration := HITSTOP) -> void:
	hitstop = maxf(hitstop, duration)
	hit_stop_count += 1
	camera.kick(strength)

func hero_cue(event: StringName, where: Vector3) -> void:
	audio_cue.emit(event, where)
	if directed:
		if event == &"drink":
			automation.event(event, where, {"vida_heroi": hero.hp, "tempo_clipe_s": hero.elapsed})
		else:
			automation.event(event, where)
	if effects != null:
		var point := where + Vector3.UP * 1.05
		if directed and event == &"drink":
			effects.strikes.potion_feedback(point)
		else:
			effects.event(event, point, Vector3.ZERO, 0.0)

func boss_cue(event: StringName, where: Vector3, direction: Vector3, measure: float) -> void:
	audio_cue.emit(event, where)
	if effects != null:
		match event:
			&"sweep":
				if not directed:
					effects.burst(where, effects.spark_mesh, 25, 0.48, 8.8, true)
			&"landing_mark":
				var radius: float = guardian.moves.leap.reach
				effects.overlay(1, where + Vector3.UP * 0.083, Vector2.ONE * radius * 1.63, measure, Color("#bf6a62"))
			&"parry":
				if directed and automation.parry_is_accented():
					effects.strikes.parry_feedback(where)
				else:
					effects.strikes.spray(where, 52, 1.15, Vector3.UP, 1.5)
					effects.strikes.light_up(where, Color("#ffdbab"), 10.0, 8.0, 0.10)
			&"phase2":
				pass
			&"phase2_impact":
				effects.event(&"phase2", where, direction, measure)
			_:
				effects.event(event, where, direction, measure)
	if automation != null:
		automation.event(event, where)
	if directed and DIRECTED_IMPACTS.has(event):
		camera.contact_point = where
		camera.contact_left = 0.26
		camera.kick(float(DIRECTED_IMPACTS[event]) / (1.0 + camera.global_position.distance_to(where) * 0.045))
	match event:
		&"boss_hit":
			if measure >= 3.0:
				freeze_impact(0.34, 0.0833333333)
			else:
				freeze_impact(0.23 if measure >= 2.0 else 0.14)
		&"boss_mask_hit":
			freeze_impact(0.32, 5.0 / 60.0)
		&"parry":
			if directed and automation.parry_is_accented():
				camera.kick(0.27)
			else:
				freeze_impact(0.23)
		&"slam":
			camera.kick(minf(0.20, measure * 0.008) * impact_nearby(where))
		&"leap":
			camera.kick(minf(0.36, measure * 0.037) * impact_nearby(where))

func impact_nearby(point: Vector3) -> float:
	return 1.0 / (1.0 + hero.global_position.distance_to(point) * 0.055)

func write_json(relative: String, data: Variant) -> bool:
	var absolute := output_path(relative)
	DirAccess.make_dir_recursive_absolute(absolute.get_base_dir())
	var file := FileAccess.open(absolute, FileAccess.WRITE)
	if file == null:
		return false
	file.store_string(JSON.stringify(data, "\t") + "\n")
	file.close()
	return true

func output_path(relative: String) -> String:
	if relative.is_absolute_path():
		return ProjectSettings.globalize_path(relative).simplify_path()
	return ProjectSettings.globalize_path("res://").path_join("..").path_join(relative).simplify_path()
