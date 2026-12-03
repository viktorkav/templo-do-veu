extends Camera3D

# Third-person camera. Move the boom first and keep the vertical lens within 56–65°.
const SCENERY := 1
const PROPS := 32
const LENS := 60.0
const BOOM_RADIUS := 0.24
# Vertical screen coordinate from the top, leaving space under the knight for the HUD.
const DUEL_BOOTS_Y := 0.865
const ORBIT_RATE := PI * 0.5
const LOOK_RATE := deg_to_rad(105.0)
const LOOK_ACCEL := deg_to_rad(390.0)
const EYE_RATE := 16.0
const EYE_ACCEL := 70.0
const SWINGS := [.24, -.24, .46, -.46, .70, -.70, .96, -.96]

var yaw := 0.0
var pitch := 0.05
var look_input := Vector2.ZERO
# The jolt of a blow: strength as the strike effects report it (render/golpes.gd calls
# kick with the blow's own weight, already thinned by distance), and its age in seconds.
var directed_impacts := false
var punch := 0.0
var punch_age := 9.0
var punch_side := 1.0
# A quick drop and rebound. Gameplay eases the impulse; directed cuts keep their authored hit.
const PUNCH_DECAY := .085
const PUNCH_RATE := 62.
const PUNCH_PITCH := 4.4
const PUNCH_ROLL := 1.1
const PUNCH_DROP := .24
const GAME_PUNCH_RATE := 8.0
const GAME_PUNCH_ACCEL := 300.0
var punch_motion := Vector3.ZERO
var punch_velocity := Vector3.ZERO
var first_update := true
var silhouette := preload("res://render/duel_silhouette.gd").new()
var contact_point := Vector3.ZERO
var contact_left := 0.
var impact_hold := 0.
var impact_focus := Vector3.ZERO
var duel_azimuth := 0.
var duel_home := 0.
var duel_turn := 0.
var duel_boom := 9.6
var duel_height := 2.5
var duel_aim := Vector3.ZERO
var in_duel := false
var duel_swing := 0.
var duel_reach := 1.
var look_angles := Vector2.ZERO
var look_velocity := Vector2.ZERO
var camera_eye := Vector3.ZERO
var eye_velocity := Vector3.ZERO
var probe_shape := SphereShape3D.new()
var clear_for := 0.
var leap_hold := 0.
var sight_points := PackedVector3Array()
var faded_props := {}

func _init() -> void:
	fov = LENS
	probe_shape.radius = BOOM_RADIUS

func reset() -> void:
	yaw = 0.0
	pitch = 0.05
	look_input = Vector2.ZERO
	first_update = true
	contact_left = 0.
	impact_hold = 0.
	in_duel = false
	duel_swing = 0.
	duel_reach = 1.
	look_velocity = Vector2.ZERO
	eye_velocity = Vector3.ZERO
	sight_points.clear()
	for prop: StaticBody3D in faded_props:
		if is_instance_valid(prop): set_prop_fade(prop, faded_props[prop], 0.)
	faded_props.clear()
	punch = 0.
	punch_age = 9.
	punch_motion = Vector3.ZERO
	punch_velocity = Vector3.ZERO
	clear_for = 0.
	leap_hold = 0.
	fov = LENS

func mouse(relative: Vector2) -> void:
	look_input += relative * 0.0017

func kick(strength: float) -> void:
	# A new blow restarts the jolt, unless a heavier one is still ringing.
	if strength < punch * exp(-punch_age / PUNCH_DECAY):
		return
	punch = minf(strength, 1.)
	punch_age = 0.
	punch_side = -punch_side

# Slide a small sphere from the pivot to the wished eye. Walls, statues, banners and
# braziers all stop it, so nothing ever stands between the lens and the knight.
func boom_query(pivot: Vector3, travel: Vector3) -> PhysicsShapeQueryParameters3D:
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = probe_shape
	query.transform = Transform3D(Basis.IDENTITY, pivot)
	query.motion = travel
	query.collision_mask = SCENERY | PROPS
	return query

func free_run(pivot: Vector3, travel: Vector3) -> float:
	return get_world_3d().direct_space_state.cast_motion(boom_query(pivot, travel))[0]

func boom(pivot: Vector3, wished: Vector3) -> Vector3:
	var travel := wished - pivot
	if travel.length_squared() < .0001:
		return wished
	var free := free_run(pivot, travel)
	if free >= 1.:
		return wished
	if free < .55:
		# Pinned against a kerb or a wall: a slightly steeper boom usually clears it. The
		# lift is bounded, so the shot never turns into a view from above.
		var steep := Vector3(travel.x*.8, travel.y+minf(1.1,travel.length()*.2), travel.z*.8)
		var over := free_run(pivot, steep)
		if over*steep.length() > free*travel.length()+.4:
			return pivot + steep * maxf(over - .02, .08)
	return pivot + travel * maxf(free - .02, .08)

# Keep the last clear side until the centre line has been clear for a while.
func side_step(delta: float, pivot: Vector3, feet: Vector3, reach: float, height: float) -> float:
	if candidate_free(pivot, feet, duel_home, reach, height):
		clear_for += delta
		if is_zero_approx(duel_swing) or clear_for >= .45:
			return 0.
	else:
		clear_for = 0.
	if not is_zero_approx(duel_swing) and candidate_free(pivot, feet, duel_home + duel_swing, reach, height):
		return duel_swing
	var best := duel_swing
	var cost := INF
	for swing: float in SWINGS:
		var line := duel_home + swing
		var turn := absf(angle_difference(duel_azimuth, line)) + absf(swing) * .45
		if turn < cost and candidate_free(pivot, feet, line, reach, height):
			cost = turn
			best = swing
	return best

func candidate_free(pivot: Vector3, feet: Vector3, azimuth: float, reach: float, height: float) -> bool:
	var eye := duel_arm(feet, azimuth, reach, height)
	if free_run(pivot, eye - pivot) < 1.:
		return false
	var space := get_world_3d().direct_space_state
	for point: Vector3 in sight_points:
		if not space.intersect_ray(sight_ray(eye, point, SCENERY | PROPS)).is_empty():
			return false
	return true

func sight_ray(eye: Vector3, target: Vector3, mask: int) -> PhysicsRayQueryParameters3D:
	var ray := PhysicsRayQueryParameters3D.create(eye, target, mask)
	ray.hit_from_inside = true
	return ray

func follow_eye(delta: float, desired: Vector3) -> Vector3:
	if first_update:
		camera_eye = desired
		eye_velocity = Vector3.ZERO
	else:
		var speed := ((desired - camera_eye) * 10.).limit_length(EYE_RATE)
		eye_velocity = eye_velocity.move_toward(speed, EYE_ACCEL * delta)
		var travel := eye_velocity * delta
		if not travel.is_zero_approx():
			slide_eye(travel)
	return camera_eye

func slide_eye(travel: Vector3) -> void:
	var space := get_world_3d().direct_space_state
	var query := boom_query(camera_eye, travel)
	var advance := space.cast_motion(query)
	camera_eye += travel * advance[0]
	if advance[0] >= 1.:
		return
	# Keep the tangent of the move when the boom grazes a pillar or a prop.
	query.transform.origin += travel * advance[1] + travel.normalized() * .025
	var touch := space.get_rest_info(query)
	if touch.is_empty():
		eye_velocity *= advance[0]
		return
	var normal: Vector3 = touch.normal
	eye_velocity = eye_velocity.slide(normal)
	var tangent := (travel * (1. - advance[0])).slide(normal)
	camera_eye += tangent * free_run(camera_eye, tangent)

func aim_at(delta: float, heading: float, tilt: float) -> void:
	if first_update:
		look_angles = Vector2(heading, tilt)
		look_velocity = Vector2.ZERO
	else:
		var error := Vector2(angle_difference(look_angles.x, heading), tilt - look_angles.y)
		var speed := (error * 11.).limit_length(LOOK_RATE)
		look_velocity = look_velocity.move_toward(speed, LOOK_ACCEL * delta)
		look_angles += look_velocity * delta
		look_angles.x = wrapf(look_angles.x, -PI, PI)
	yaw = look_angles.x
	global_rotation = Vector3(look_angles.y, yaw, 0.)

func duel_arm(feet: Vector3, azimuth: float, reach: float, height: float) -> Vector3:
	return feet + Vector3(sin(azimuth) * reach, height, cos(azimuth) * reach)

func settle_on_floor(eye: Vector3) -> Vector3:
	var probe := PhysicsRayQueryParameters3D.create(eye + Vector3.UP * 0.6, eye - Vector3.UP * 0.5, SCENERY)
	var floor_hit := get_world_3d().direct_space_state.intersect_ray(probe)
	if not floor_hit.is_empty():
		eye.y = maxf(eye.y, floor_hit.position.y + 0.42)
	return eye

# Roll and pitch in radians and drop in metres.
func jolt(delta: float) -> Vector3:
	var ring := 0.
	if punch > 0. and punch_age <= .5:
		ring = exp(-punch_age / PUNCH_DECAY) * cos(punch_age * PUNCH_RATE) * punch
	punch_age += delta
	var motion := Vector3(ring * punch_side, ring, ring)
	if not directed_impacts:
		var speed := ((motion - punch_motion) * 35.).limit_length(GAME_PUNCH_RATE)
		punch_velocity = punch_velocity.move_toward(speed, GAME_PUNCH_ACCEL * delta)
		punch_motion += punch_velocity * delta
		motion = punch_motion
	return Vector3(deg_to_rad(PUNCH_ROLL), deg_to_rad(PUNCH_PITCH), PUNCH_DROP) * motion

func apply_jolt(delta: float) -> void:
	var blow := jolt(delta)
	if blow != Vector3.ZERO:
		global_position.y -= blow.z
		rotate_object_local(Vector3.RIGHT, -blow.y)
		rotate_object_local(Vector3.FORWARD, blow.x)
	update_prop_fades(delta)
	sight_points.clear()

func update_prop_fades(delta: float) -> void:
	var obstructing := {}
	var space := get_world_3d().direct_space_state
	for point: Vector3 in sight_points:
		var ray := sight_ray(global_position, point, PROPS)
		var excluded: Array[RID] = []
		while true:
			var hit := space.intersect_ray(ray)
			if hit.is_empty():
				break
			var prop := hit.collider as StaticBody3D
			if prop == null:
				break
			if prop.has_meta("camera_meshes"):
				obstructing[prop] = true
			excluded.append(hit.rid)
			ray.exclude = excluded
	for prop: StaticBody3D in obstructing:
		if not faded_props.has(prop):
			var opacity := {}
			for mesh: MeshInstance3D in prop.get_meta("camera_meshes"):
				if is_instance_valid(mesh):
					opacity[mesh] = mesh.transparency
			faded_props[prop] = {"fade": 0., "hold": 0., "meshes": opacity}
		faded_props[prop].hold = .18
	for prop: StaticBody3D in faded_props.keys():
		if not is_instance_valid(prop):
			faded_props.erase(prop)
			continue
		var fade: Dictionary = faded_props[prop]
		fade.hold = maxf(0., fade.hold - delta)
		var hide := float(fade.hold) > 0.
		var amount := move_toward(float(fade.fade), .96 if hide else 0., delta * (11. if hide else 3.5))
		fade.fade = amount
		set_prop_fade(prop, fade, amount)
		if amount == 0.:
			faded_props.erase(prop)

func set_prop_fade(prop: StaticBody3D, fade: Dictionary, amount: float) -> void:
	prop.set_meta("camera_fade", amount)
	for mesh: MeshInstance3D in fade.meshes:
		if is_instance_valid(mesh):
			mesh.transparency = lerpf(fade.meshes[mesh], 1., amount)

func update_view(delta: float, hero: Vector3, boss: Vector3, boss_top: Vector3, locked: bool, intro: float, stick: Vector2) -> void:
	if in_duel:
		pitch = clampf(look_angles.y - .15, -.55, .77)
		in_duel = false
	var shoulder := hero + Vector3.UP * 1.52
	var framing := locked or intro > 0.0
	if not framing:
		yaw = wrapf(yaw - look_input.x - stick.x * delta * 2.1, -PI, PI)
		pitch = clampf(pitch - look_input.y - stick.y * delta * 1.45, -.72, .65)
	look_input = Vector2.ZERO
	var distance := 4.25
	var lift := .58 - sin(pitch) * distance
	if framing:
		var relation := boss - hero
		var across := Vector2(relation.x, relation.z).length()
		if across > 0.85:
			yaw = lerp_angle(yaw, atan2(-relation.x, -relation.z), minf(delta * 10.0, 1.0))
		var close := 1.0 - smoothstep(2.0, 13.0, across)
		distance = lerpf(6.2, 9.4, close) + intro * 0.8
		lift = lerpf(0.9, 2.6, close)
	var offset := Vector3(0.68, lift, distance if framing else cos(pitch) * distance).rotated(Vector3.UP, yaw)
	var desired := settle_on_floor(boom(shoulder, shoulder + offset))
	if framing:
		global_position = follow_eye(delta, desired)
	else:
		# Orbit and gaze share the same player pivot, including on the frame of a fast turn.
		camera_eye = desired
		eye_velocity = Vector3.ZERO
		global_position = desired
	var forward := Vector3(0.0, 0.0, -1.0).rotated(Vector3.UP, yaw)
	var target := shoulder + Vector3.RIGHT.rotated(Vector3.UP, yaw) * .36 + forward * .55
	var want_fov := LENS
	if framing:
		var heading := Vector3(boss.x - global_position.x, 0.0, boss.z - global_position.z).normalized()
		if heading.is_zero_approx():
			heading = forward
		var floor_angle := elevation(hero, global_position, heading)
		var top_angle := elevation(boss_top, global_position, heading)
		want_fov = clampf(rad_to_deg(top_angle - floor_angle) + 9.0, 56.0, 65.0)
		var centre := floor_angle - deg_to_rad(4.) + deg_to_rad(want_fov) * .5
		if locked:
			var half_fov := deg_to_rad(want_fov) * 0.5
			centre = maxf(floor_angle + boots_offset(half_fov), top_angle + deg_to_rad(1.5) - half_fov)
		target = global_position + (heading + Vector3.UP * tan(centre)) * 8.0
	fov = lerpf(fov, want_fov, minf(delta * 5.0, 1.0))
	if framing:
		var gaze := (target - global_position).normalized()
		aim_at(delta, atan2(-gaze.x, -gaze.z), asin(gaze.y))
	else:
		look_at(target, Vector3.UP)
		look_angles = Vector2(global_rotation.y, global_rotation.x)
		look_velocity = Vector2.ZERO
	if not directed_impacts:
		apply_jolt(delta)
	first_update = false

func boots_offset(half_fov: float) -> float:
	return atan((2.0 * DUEL_BOOTS_Y - 1.0) * tan(half_fov))

func elevation(point: Vector3, eye: Vector3, heading: Vector3) -> float:
	var relative := point - eye
	return atan2(relative.y, maxf(relative.dot(heading), 0.2))

# Lock-on shot. The lens rides behind the knight's right shoulder and looks past him
# at the Guardian, so a blow lands in the middle third with both bodies in frame.
func duel(delta: float, knight: Node3D, giant: Node3D) -> void:
	var feet := knight.global_position
	var head := feet + Vector3.UP * 1.8
	if knight.visual.skeleton != null and knight.visual.skeleton.find_bone("cabeca") >= 0:
		head = knight.visual.bone("cabeca") + Vector3.UP * .19
	var foe := giant.global_position
	var crown: Vector3 = giant.head_top()
	var rig: Skeleton3D = giant.visual.skeleton
	if silhouette.rig != rig:
		silhouette.prepare(giant.visual)
	var chest: Vector3 = giant.chest()
	var dying: bool = giant.state == "death"
	var separation := (foe - feet).slide(Vector3.UP)
	var distance := separation.length()
	var entering := first_update or not in_duel
	if entering:
		var old_forward := -global_basis.z
		look_angles = Vector2(atan2(-old_forward.x, -old_forward.z), asin(old_forward.y))
		look_velocity = Vector2.ZERO
		duel_home = atan2(-separation.x, -separation.z) + deg_to_rad(15.)
		duel_azimuth = atan2(camera_eye.x - feet.x, camera_eye.z - feet.z) if not first_update else duel_home
		duel_turn = 0.
		duel_boom = camera_eye.distance_to(feet) if not first_update else 9.6
		duel_height = camera_eye.y - feet.y if not first_update else 2.6
		duel_aim = foe
		duel_swing = 0.
		clear_for = 0.
	in_duel = true
	# Keep the previous bearing when a roll or an attack passes between the legs.
	# The animated chest and the impact point can never change the side of the orbit.
	if distance > 2.2:
		var behind := atan2(-separation.x, -separation.z) + deg_to_rad(15.)
		var rate := ORBIT_RATE * smoothstep(2.2, 5.5, distance)
		duel_home = rotate_toward(duel_home, behind, rate * delta)
	var near := 1. - smoothstep(3., 15., distance)
	var wished_boom := lerpf(8.5, 11.1, near)
	var wished_height := lerpf(2.45, 3.2, near)
	leap_hold = .65 if giant.state == "leap" and not giant.impact_emitted else maxf(0., leap_hold - delta)
	if leap_hold > 0.:
		wished_boom = 14.5
		wished_height = 3.2
	if dying:
		wished_boom = 10.8
		wished_height = 3.3
	duel_boom = lerpf(duel_boom, wished_boom, 1. - exp(-delta * 4.))
	duel_height = lerpf(duel_height, wished_height, 1. - exp(-delta * 4.))
	var pivot := feet + Vector3.UP * 1.45
	sight_points = PackedVector3Array([feet + Vector3.UP * .3, head, chest, crown,
		giant.visual.bone("bacia")])
	duel_swing = side_step(delta, pivot, feet, duel_boom, duel_height)
	var wanted := duel_home + duel_swing
	if first_update:
		duel_azimuth = wanted
	var gap := angle_difference(duel_azimuth, wanted)
	duel_turn = move_toward(duel_turn, clampf(gap * 4., -ORBIT_RATE, ORBIT_RATE), LOOK_ACCEL * delta)
	duel_azimuth += duel_turn * delta
	var arm := duel_arm(feet, duel_azimuth, duel_boom, duel_height) - pivot
	duel_reach = free_run(pivot, arm)
	var goal := pivot + arm * maxf(duel_reach - .08 / duel_boom, .08)
	var eye := follow_eye(delta, settle_on_floor(goal))
	global_position = eye
	# Frame from the body and root, with only a short, damped pull towards a hit.
	contact_left -= delta
	if contact_left > 0.:
		impact_focus = contact_point
		impact_hold = 1.25
	impact_hold = maxf(0., impact_hold - delta)
	var focus := chest if dying else foe.lerp(chest, .26)
	focus = focus.lerp(impact_focus, smoothstep(0., .9, impact_hold) * .22)
	duel_aim = duel_aim.lerp(focus, 1. - exp(-delta * 6.))
	var hero_heading := (feet - eye).slide(Vector3.UP)
	var foe_heading := (duel_aim - eye).slide(Vector3.UP)
	var hero_bearing := atan2(-hero_heading.x, -hero_heading.z)
	var foe_bearing := atan2(-foe_heading.x, -foe_heading.z)
	var heading_yaw := hero_bearing + clampf(angle_difference(hero_bearing, foe_bearing) * .60, -.54, .54)
	var heading := Vector3.FORWARD.rotated(Vector3.UP, heading_yaw)
	var floor_angle := elevation(feet, eye, heading)
	var top_angle := maxf(elevation(crown + Vector3.UP * .5, eye, heading), elevation(head, eye, heading))
	var want_fov := clampf(rad_to_deg(top_angle - floor_angle) + 12., 56., 65.)
	if not first_update:
		# The gaze and boom can lag one another during a dodge around a blocker.
		# Leave horizontal room for the knight while the gaze catches up.
		var side_angle := absf(angle_difference(look_angles.x, hero_bearing))
		want_fov = maxf(want_fov, lerpf(56., 65., smoothstep(.43, .66, side_angle)))
		fov = lerpf(fov, want_fov, 1. - exp(-delta * (10. if want_fov > fov else 4.)))
	else:
		fov = want_fov
	var half_fov := deg_to_rad(fov) * .5
	var boots_tilt := floor_angle + boots_offset(half_fov)
	var crown_tilt := top_angle + deg_to_rad(1.5) - half_fov
	var tilt := clampf(crown_tilt, boots_tilt, floor_angle + half_fov * .93)
	aim_at(delta, heading_yaw, tilt)
	if not directed_impacts:
		apply_jolt(delta)
	look_input = Vector2.ZERO
	first_update = false
