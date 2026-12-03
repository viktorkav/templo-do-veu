extends RefCounted

const Data := preload("res://tools/confronto/dados.gd")
const HeroCamera := preload("res://tools/confronto/camera_heroi.gd")
const Route := preload("res://tools/route.gd")

var close_camera := HeroCamera.new()
var camera_kind := ""
var leap_landing := Vector3.INF
var parry_shot := -1
var parry_point := Vector3.INF
var game: Node
var data: RefCounted
var list: Array
var index := -1
var base := Transform3D.IDENTITY
var lens := 60.0
var previous := Transform3D.IDENTITY
var previous_lens := 60.0

func prepare(runtime: Node, source: RefCounted) -> void:
	game = runtime
	close_camera.game = game
	data = source
	list = data.timeline.planos

func index_at(step: int) -> int:
	var next := maxi(0, index)
	while next + 1 < list.size() and step >= Data.tick(list[next].fim):
		next += 1
	return next

func shot_at(step: int) -> Dictionary:
	return list[index_at(step)]

func aparo(step: int, point: Vector3) -> bool:
	var next := index_at(step)
	if list[next].tipo != "aparo":
		return false
	parry_shot = next
	parry_point = point
	return list[next].get("no_contato", false)

func update(step: int, delta: float, bars: float) -> bool:
	var camera: Camera3D = game.camera
	var next := index_at(step)
	var changed := next != index
	if changed:
		previous = last_pose
		previous_lens = last_lens
		camera.first_update = true
		leap_landing = Vector3.INF
		close_camera.reset()
		index = next
	var shot: Dictionary = list[index]
	var start := Data.tick(shot.inicio)
	var blend_ticks := Data.tick(blend_duration(shot))
	var weight := Data.curve(clampf(float(step - start) / float(Data.tick(shot.fim) - start), 0.0, 1.0), shot.get("curva", "suave"))
	var last_kind := camera_kind
	camera_kind = shot.tipo
	if camera_kind == "impacto_heroi" and shot.get("reacao_apenas", false) and game.hero.state not in HeroCamera.REACTIONS:
		camera_kind = "duelo"
	if camera_kind == "aparo" and shot.get("no_contato", false) and parry_shot != index:
		camera_kind = "duelo"
	if camera_kind != last_kind:
		close_camera.reset()
	var default_height := 0.0
	match camera_kind:
		"impacto_heroi": default_height = 1.15
		"duelo", "aparo": default_height = 1.45
		"salto": default_height = 2.6
	var height := interpolate(shot, "altura", default_height, weight)
	if shot.tipo == "jogo":
		camera.global_transform = base
		camera.fov = lens
		game.update_camera(delta, Vector2.ZERO)
		camera.global_position.y += height
	elif camera_kind in ["duelo", "salto", "impacto_heroi", "aparo"]:
		var guide := close_target(shot, camera_kind)
		var frame: Dictionary
		if camera_kind == "salto":
			frame = close_camera.solve_leap(shot, guide, height, bars)
		else:
			frame = close_camera.solve(shot, camera_kind, guide, height, delta, bars)
		camera.global_transform = frame.pose
		camera.fov = frame.fov
	else:
		var target := point_at(shot.alvo) if shot.has("alvo") else point_at(shot.referencia)
		if shot.has("alvo_final"):
			target = target.lerp(point_at(shot.alvo_final), weight)
		var eye := Vector3.ZERO
		match String(shot.tipo):
			"fixa":
				eye = point_at(shot.posicao)
			"travelling":
				eye = point_at(shot.posicao).lerp(point_at(shot.fim_posicao), weight)
			"orbita":
				var angle := deg_to_rad(interpolate(shot, "angulo", 0.0, weight))
				var radius := interpolate(shot, "raio", 10.0, weight)
				eye = target + Vector3(sin(angle) * radius, 0.0, cos(angle) * radius)
			"seguir":
				eye = point_at(shot.referencia) + Data.vector(shot.get("deslocamento", [0, 2, 5]))
		eye.y += height
		var toward := (target - eye).normalized()
		if toward.is_zero_approx():
			toward = Vector3.FORWARD
		var up := Vector3.FORWARD if absf(toward.dot(Vector3.UP)) > 0.995 else Vector3.UP
		camera.global_transform = Transform3D(Basis.looking_at(toward, up), eye)
		camera.fov = 60.0
	var default_lens := camera.fov
	var solved_lens := clampf(interpolate(shot, "fov", default_lens, weight), 1.0, 179.0)
	base = camera.global_transform
	# Remove the authored height/FOV from the gameplay solver's next input.
	if shot.tipo == "jogo":
		base.origin.y -= height
	lens = default_lens
	camera.fov = solved_lens
	var directed_pose := camera.global_transform
	if index > 0 and blend_ticks > 0 and step - start < blend_ticks:
		var mix := smoothstep(0.0, float(blend_ticks), float(step - start))
		camera.global_transform = previous.interpolate_with(directed_pose, mix)
		camera.fov = lerpf(previous_lens, solved_lens, mix)
	last_pose = camera.global_transform
	last_lens = camera.fov
	camera.apply_jolt(delta)
	return changed

var last_pose := Transform3D.IDENTITY
var last_lens := 60.0

func blend_duration(shot: Dictionary) -> float:
	if shot.has("mescla_s"):
		return shot.mescla_s
	if index > 0 and (list[index - 1].tipo == "jogo") != (shot.tipo == "jogo"):
		return data.timeline.get("mescla_camera_s", 0.0)
	return 0.0

func close_target(shot: Dictionary, kind: String) -> Vector3:
	var boss: Node3D = game.guardian
	if kind == "aparo":
		if parry_shot == index:
			return parry_point
		var blade: PackedVector3Array = game.hero.visual.blade()
		return blade[0].lerp(blade[1], 0.65) if blade.size() == 2 else Vector3.INF
	if kind == "salto":
		if shot.has("pouso"):
			return point_at(shot.pouso)
		if boss.state == "leap":
			if boss.marked:
				leap_landing = boss.landing
				return leap_landing
			if boss.directed_target.is_finite():
				return boss.arena_point(boss.directed_target)
		var goal: Vector3 = boss.pending_order.get("goal", Vector3.INF)
		if boss.pending_order.get("move") == "leap" and goal.is_finite():
			return boss.arena_point(goal)
		return leap_landing if leap_landing.is_finite() else boss.arena_point(game.hero.global_position)
	var bone: String = shot.get("manter_osso", "")
	if not bone.is_empty():
		return point_at({"ator": "chefe", "osso": bone})
	return Vector3.INF

func point_at(value: Variant) -> Vector3:
	if not value is Dictionary:
		return data.marker(value)
	var actor: Node3D = game.hero if value.ator == "heroi" else game.guardian
	var origin := actor.global_position
	var bone: String = value.get("osso", "")
	if not bone.is_empty():
		var skeleton: Skeleton3D = actor.visual.skeleton
		if skeleton != null and skeleton.find_bone(bone) >= 0:
			origin = actor.visual.bone(bone)
		else:
			origin += Vector3.UP * (1.5 if value.ator == "heroi" else 6.5)
	return origin + Data.vector(value.get("deslocamento", [0, 0, 0]))

func framing(bars: float) -> Dictionary:
	var hero: Node3D = game.hero
	var root := hero.global_position
	var head: Vector3 = point_at({"ator": "heroi", "osso": "cabeca", "deslocamento": [0, 0.19, 0]})
	var boss: Node3D = game.guardian
	var result := {
		"heroi": image_span(root, head, bars),
		"chefe": image_span(boss.global_position, boss.head_top(), bars),
		"olho": Route.as_array(game.camera.global_position),
		"fov": game.camera.fov,
	}

	if camera_kind in ["duelo", "salto", "impacto_heroi", "aparo"]:
		result.camera_ativa = camera_kind
		result.visada_heroi = close_camera.clear_view
	return result

func image_span(feet: Vector3, head: Vector3, bars: float) -> Dictionary:
	var camera: Camera3D = game.camera
	var depths := Vector2(-camera.to_local(feet).z, -camera.to_local(head).z)
	var near := camera.near + 0.001
	if maxf(depths.x, depths.y) < near:
		return {"no_quadro": false, "inteiro": false, "altura_fracao": 0.0}
	if depths.x < near:
		feet = feet.lerp(head, inverse_lerp(depths.x, depths.y, near))
	elif depths.y < near:
		head = head.lerp(feet, inverse_lerp(depths.y, depths.x, near))
	var size := Vector2(game.resolution)
	var a := camera.unproject_position(feet) / size
	var b := camera.unproject_position(head) / size
	var area := Rect2(0.0, bars, 1.0, 1.0 - bars * 2.0)
	var visible: Array[Vector2] = []
	if area.has_point(a):
		visible.append(a)
	if area.has_point(b):
		visible.append(b)
	var entire := visible.size() == 2 and minf(depths.x, depths.y) >= near
	var bounds := [area.position, Vector2(1.0, bars), area.end, Vector2(0.0, area.end.y)]
	for i: int in bounds.size():
		var crossing: Variant = Geometry2D.segment_intersects_segment(a, b, bounds[i], bounds[(i + 1) % 4])
		if crossing != null:
			visible.append(crossing)
	var low := INF
	var high := -INF
	for point: Vector2 in visible:
		low = minf(low, point.y)
		high = maxf(high, point.y)
	return {"no_quadro": not visible.is_empty(), "inteiro": entire, "altura_fracao": maxf(0.0, high - low)}

static func interpolate(shot: Dictionary, key: String, fallback: float, weight: float) -> float:
	var start: float = shot.get(key, fallback)
	return lerpf(start, float(shot.get(key + "_final", start)), weight)
