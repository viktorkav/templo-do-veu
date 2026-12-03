extends RefCounted

const Route := preload("res://tools/route.gd")
const SWINGS := [0.0, 18.0, -18.0, 36.0, -36.0, 61.0, -61.0, 90.0, -90.0, 135.0, -135.0, 180.0]
const REACTIONS := ["hit", "block_hit", "knockdown", "getup", "death"]

var game: Node
var eye := Vector3.INF
var clear_view := true
var leap_origin := Vector3.INF
var leap_swing := 0.0
var leap_reach := 1.0

func reset() -> void:
	eye = Vector3.INF
	leap_origin = Vector3.INF
	leap_swing = 0.0
	leap_reach = 1.0

func solve(shot: Dictionary, kind: String, wanted: Vector3, height: float, delta: float, bars: float) -> Dictionary:
	var hero: Node3D = game.hero
	var boss: Node3D = game.guardian
	var root := hero.global_position
	var head := hero_bone("cabeca", root + Vector3.UP * 1.65) + Vector3.UP * 0.16
	var low := root
	var body: Array[Vector3] = []
	if kind == "impacto_heroi":
		if shot.get("enquadrar", "inteiro") == "meio" and hero.state not in ["knockdown", "getup"]:
			low = hero_bone("pelve", root + Vector3.UP * 0.8)
		else:
			var left := hero_bone("biqueira_fim_l", root)
			var right := hero_bone("biqueira_fim_r", root)
			low = left.lerp(right, 0.5) - Vector3.UP * 0.08
			body = [left, right, hero_bone("canela_l", left), hero_bone("canela_r", right)]
	var center := low.lerp(head, 0.5)
	var front := Route.flat(boss.global_position - root).normalized()
	if kind == "aparo":
		front = hero.facing
		low = hero_bone("pelve", root + Vector3.UP * 0.8)
		center = low.lerp(head, 0.5)
	if front.is_zero_approx():
		front = hero.facing
	var side := -1.0 if shot.get("lado", "direita") == "esquerda" else 1.0
	var upright := smoothstep(0.64, 1.43, head.y - root.y)
	var default_angle := 25.0
	if kind == "impacto_heroi":
		default_angle = lerpf(66.0, 110.0, upright)
	elif kind == "aparo":
		default_angle = 128.0
	if kind == "impacto_heroi" and hero.state in ["knockdown", "getup"] and not shot.has("altura"):
		height *= lerpf(0.66, 1.0, upright)
	var azimuth := side * deg_to_rad(shot.get("angulo", default_angle))
	var back := -front.rotated(Vector3.UP, azimuth)
	var distance: float = shot.get("distancia", 3.0 if kind in ["impacto_heroi", "aparo"] else 4.4)
	var volumes := boss_volumes(kind != "aparo")
	var face_side := front if kind == "aparo" else Vector3.ZERO
	var selected := safe_eye(root, center, head, back, side, distance, height, volumes, face_side)
	if eye.is_finite() and float(shot.get("suavizacao_s", 0.12)) > 0.0:
		var weight := 1.0 - exp(-delta / float(shot.get("suavizacao_s", 0.12)))
		var smooth := eye.lerp(selected, weight)
		if visible_from(smooth, center, head, volumes):
			selected = smooth
	eye = selected
	clear_view = visible_from(eye, center, head, volumes)
	var size: Vector2i = game.resolution
	var aspect := float(size.x) / size.y
	var fraction: float = shot.get("fracao_heroi", 0.60 if kind == "impacto_heroi" else (0.47 if kind == "aparo" else 0.37))
	return compose(low, head, center, wanted, kind, fraction, aspect, bars, body)

func solve_leap(shot: Dictionary, landing: Vector3, height: float, bars: float) -> Dictionary:
	var boss: Node3D = game.guardian
	var hero: Node3D = game.hero
	var floor_y: float = boss.center.y
	if boss.state == "leap":
		leap_origin = boss.departure
	elif not leap_origin.is_finite():
		leap_origin = boss.global_position
	var launch := Vector3(leap_origin.x, floor_y, leap_origin.z)
	var axis := Route.flat(landing - launch).normalized()
	if axis.is_zero_approx():
		axis = -boss.global_basis.z
	var side := -1.0 if shot.get("lado", "direita") == "esquerda" else 1.0
	var angle := deg_to_rad(float(shot.get("angulo", 90.0)) * side)
	var outward := -axis.rotated(Vector3.UP, angle)
	var middle := launch.lerp(landing, 0.5)
	var root := hero.global_position
	var head := hero_bone("cabeca", root + Vector3.UP * 1.65) + Vector3.UP * 0.2
	var distance: float = maxf(float(shot.get("distancia", 23.0)), launch.distance_to(landing) * 0.92)
	var focus := root.lerp(head, 0.65)
	eye = leap_eye(middle, outward * distance, height, focus, head)
	var top: Vector3 = boss.head_top()
	var apex: float = boss.moves.leap.get("apex_height_m", 0.0)
	var anticipation: float = shot.get("antecipacao", 0.85)
	var forecast := middle + Vector3.UP * (maxf(top.y - boss.global_position.y, 11.0) + apex * anticipation)
	var subject: Array[Vector3] = [launch, landing, forecast, root, head, boss.global_position, top]
	if boss.state == "leap" and boss.has_rig():
		subject.append(boss.visual.bone(boss.landing_bone))
		if boss.landing_bone == "ponta_veda":
			subject.append(boss.visual.bone("mao_d_arma"))
	var horizontal := Route.flat(middle - eye).normalized()
	var yaw_min := INF
	var yaw_max := -INF
	for point: Vector3 in subject:
		var offset := Route.flat(point - eye)
		var yaw := horizontal.signed_angle_to(offset, Vector3.UP)
		yaw_min = minf(yaw_min, yaw)
		yaw_max = maxf(yaw_max, yaw)
	horizontal = horizontal.rotated(Vector3.UP, (yaw_min + yaw_max) * 0.5)
	var low := INF
	var high := -INF
	for point: Vector3 in subject:
		var pitch := angle_to(point, horizontal)
		low = minf(low, pitch)
		high = maxf(high, pitch)
	var middle_pitch := (high + low) * 0.5
	var towards := horizontal * cos(middle_pitch) + Vector3.UP * sin(middle_pitch)
	var orientation := Basis.looking_at(towards, Vector3.UP)
	var size: Vector2i = game.resolution
	var aspect := float(size.x) / size.y
	var margin := maxf(0.45, 1.0 - 2.0 * (bars + 0.08))
	var tangent := tan(deg_to_rad(16.0))
	for point: Vector3 in subject:
		var local := orientation.inverse() * (point - eye)
		var depth := maxf(0.2, -local.z)
		tangent = maxf(tangent, (absf(local.y) + 0.7) / (depth * margin))
		tangent = maxf(tangent, (absf(local.x) + 2.0) / (depth * aspect * 0.88))
	tangent *= float(shot.get("abertura", 1.0))
	return {"pose": Transform3D(orientation, eye), "fov": clampf(rad_to_deg(2.0 * atan(tangent)), 28.0, 116.0)}

func leap_eye(middle: Vector3, arm: Vector3, height: float, focus: Vector3, head: Vector3) -> Vector3:
	var camera: Camera3D = game.camera
	var current: Vector3 = camera.settle_on_floor(middle + arm.rotated(Vector3.UP, leap_swing) * leap_reach + Vector3.UP * height)
	clear_view = leap_view_clear(current, focus, head)
	if clear_view:
		return current
	for reach: float in [1.0, 0.85, 0.70]:
		for angle: float in [0.0, 12.0, -12.0, 24.0, -24.0, 38.0, -38.0, 52.0, -52.0]:
			var swing := deg_to_rad(angle)
			var candidate: Vector3 = camera.settle_on_floor(middle + arm.rotated(Vector3.UP, swing) * reach + Vector3.UP * height)
			if leap_view_clear(candidate, focus, head):
				clear_view = true
				leap_swing = swing
				leap_reach = reach
				return candidate
	return current

func leap_view_clear(at: Vector3, focus: Vector3, head: Vector3) -> bool:
	var camera: Camera3D = game.camera
	return camera.free_run(focus, at - focus) >= 1.0 and camera.free_run(head, at - head) >= 1.0

func compose(low: Vector3, head: Vector3, center: Vector3, wanted: Vector3, kind: String,
		fraction: float, aspect: float, bars: float, body: Array[Vector3]) -> Dictionary:
	var across := Route.flat(center - eye).normalized()
	if across.is_zero_approx():
		across = Vector3.FORWARD
	var to_hint := wanted - eye
	var hint := wanted.is_finite() and not Route.flat(to_hint).is_zero_approx()
	var has_headroom := kind != "impacto_heroi"
	# In a reaction insert the knight stays on axis. In other shots give the
	# second subject room horizontally, without centering the lens on it.
	if hint and has_headroom:
		var yaw := across.signed_angle_to(Route.flat(to_hint).normalized(), Vector3.UP)
		across = across.rotated(Vector3.UP, clampf(yaw * 0.48, -0.55, 0.55))
	var low_angle := angle_to(low, across)
	var high_angle := angle_to(head, across)
	var middle := (high_angle + low_angle) * 0.5
	var half := maxf(0.016, absf(high_angle - low_angle) * 0.5)
	var tangent := clampf(tan(half) / fraction, tan(deg_to_rad(8.0)), tan(deg_to_rad(53.0)))
	var margin := maxf(0.55, 1.0 - 2.0 * (bars + 0.055))
	var pitch := middle
	var minimum_lens := tan(deg_to_rad(20.0 if kind == "impacto_heroi" else 8.0))
	for point: Vector3 in body:
		var offset := point - eye
		var side := absf(offset.dot(across.cross(Vector3.UP)))
		minimum_lens = maxf(minimum_lens, (side + 0.21) / (maxf(0.1, offset.dot(across)) * aspect * 0.84))
	if has_headroom:
		pitch += atan(tangent * 0.34)
	if hint and has_headroom and to_hint.dot(across) > 0.1:
		var height_angle := angle_to(wanted, across)
		var spread := maxf(maxf(high_angle, low_angle), height_angle) - minf(minf(high_angle, low_angle), height_angle)
		var horizontal := absf(to_hint.dot(across.cross(Vector3.UP))) / to_hint.dot(across)
		minimum_lens = maxf(minimum_lens, maxf(tan(spread * 0.5) / margin, horizontal / (aspect * 0.90)))
		if kind == "duelo":
			minimum_lens = minf(minimum_lens, tangent * 1.10)
		tangent = clampf(maxf(tangent, minimum_lens), 0.0, tan(deg_to_rad(53.0)))
		var safe := atan(tangent * margin)
		var bottom := minf(low_angle, high_angle)
		pitch = minf(maxf(pitch, height_angle - safe), bottom + safe)
	var hero_lens := absf(tan(high_angle - pitch) - tan(low_angle - pitch)) * 0.5 / fraction
	tangent = minf(maxf(hero_lens, minimum_lens), tan(deg_to_rad(53.0)))
	var toward := across * cos(pitch) + Vector3.UP * sin(pitch)
	return {"pose": Transform3D(Basis.looking_at(toward, Vector3.UP), eye), "fov": rad_to_deg(2.0 * atan(tangent))}

func angle_to(at: Vector3, axis: Vector3) -> float:
	var offset := at - eye
	return atan2(offset.y, maxf(offset.dot(axis), 0.05))

func hero_bone(name: String, fallback: Vector3) -> Vector3:
	var visual: Node3D = game.hero.visual
	if visual.skeleton != null and visual.skeleton.find_bone(name) >= 0:
		return visual.bone(name)
	return fallback

func boss_volumes(include_blade: bool) -> Array[Dictionary]:
	var boss: Node3D = game.guardian
	if boss.state == "death" and boss.visual.model != null and not boss.visual.model.visible:
		return []
	if not boss.has_rig():
		return [boss.volume(boss.global_position, boss.head_top(), 1.15)]
	var spans: Array[Dictionary] = boss.legs()
	for row: Array in [
		["femur_l", "canela_l", 0.76], ["femur_r", "canela_r", 0.76],
		["bacia", "peito", 1.28], ["peito", "mascara", 0.85],
		["braco_l", "antebraco_l", 0.64], ["braco_r", "antebraco_r", 0.64],
		["antebraco_l", "punho_l", 0.55], ["antebraco_r", "mao_d_arma", 0.55],
	]:
		if boss.visual.skeleton.find_bone(row[0]) >= 0 and boss.visual.skeleton.find_bone(row[1]) >= 0:
			spans.append(boss.volume(boss.visual.bone(row[0]), boss.visual.bone(row[1]), row[2]))
	if include_blade:
		var row := ["mao_d_arma", "ponta_veda", 0.42]
		if boss.visual.skeleton.find_bone(row[0]) >= 0 and boss.visual.skeleton.find_bone(row[1]) >= 0:
			spans.append(boss.volume(boss.visual.bone(row[0]), boss.visual.bone(row[1]), row[2]))
	return spans

func safe_eye(root: Vector3, center: Vector3, head: Vector3, back: Vector3, side: float,
		distance: float, height: float, volumes: Array[Dictionary], front: Vector3) -> Vector3:
	var camera: Camera3D = game.camera
	var wished := root + back * distance + Vector3.UP * height
	for reach: float in [1.0, 0.70, 0.45]:
		for turn: float in SWINGS:
			var candidate := root + back.rotated(Vector3.UP, deg_to_rad(turn * side)) * distance * reach
			if (candidate - root).dot(front) < 0.0:
				continue
			candidate = camera.settle_on_floor(candidate + Vector3.UP * height)
			if visible_from(candidate, center, head, volumes):
				return candidate
	if eye.is_finite() and visible_from(eye, center, head, volumes):
		return eye
	return camera.settle_on_floor(camera.boom(center, wished))

func visible_from(at: Vector3, center: Vector3, head: Vector3, volumes: Array[Dictionary]) -> bool:
	for part: Dictionary in volumes:
		var segment: PackedVector3Array = part.segment
		if segment.size() != 2:
			continue
		var limit := (float(part.radius) + 0.22) ** 2
		for target: Vector3 in [center, head]:
			# The two actors can touch. Leave the last few centimetres of the
			# sightline to the knight's own silhouette.
			var end := target.move_toward(at, 0.18)
			var pair := Geometry3D.get_closest_points_between_segments(at, end, segment[0], segment[1])
			if pair[0].distance_squared_to(pair[1]) <= limit:
				return false
	var camera: Camera3D = game.camera
	return camera.free_run(center, at - center) >= 1.0 and camera.free_run(head, at - head) >= 1.0
