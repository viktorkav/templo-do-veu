extends "res://render/actor_visual.gd"

const Data := preload("res://combat/animation_data.gd")
const HeroAnimation := preload("res://combat/hero_animation.gd")
const HeroFeet := preload("res://combat/hero_feet.gd")
# The hero's rigid blade is stored in its bind-pose mesh coordinates.
const HERO_BLADE_BASE := Vector3(-0.725, 0.971, 0.089)
const HERO_BLADE_TIP := Vector3(-1.4388, 1.3628, 0.1301)

var motion_sources: Dictionary = {}
var weapon: MeshInstance3D
var fabric_motion: SpringBoneSimulator3D
var reaction := 0.0
var hero_animation: RefCounted
var hero_feet: RefCounted
var roll_floor_lift := 0.0

func build(is_boss: bool, force_fallback: bool) -> void:
	super.build(is_boss, force_fallback)
	if player != null:
		for name_key in player.get_animation_library_list():
			var library := player.get_animation_library(name_key).duplicate() as AnimationLibrary
			player.remove_animation_library(name_key)
			player.add_animation_library(name_key, library)
	if skeleton != null:
		fabric_motion = skeleton.get_node_or_null("InerciaDosPanos") as SpringBoneSimulator3D
		var socket := skeleton.get_node_or_null("mao_d_arma")
		if socket != null:
			for child in socket.get_children():
				if child is MeshInstance3D:
					weapon = child
					break

func configure_hero(moves: Dictionary) -> void:
	if player == null or not clip_names.has("idle") or hero_animation != null:
		return
	for state: String in moves:
		if clip_names.has(state):
			prepare_clip(state, moves[state])
	hero_animation = HeroAnimation.new()
	hero_animation.build(player, clip_names, moves)
	if skeleton != null:
		hero_animation.play("idle", moves.idle, 0.0, 0.0, false)
		hero_animation.draw()
		hero_feet = HeroFeet.new()
		hero_feet.bind(skeleton, foot_ids)

func begin(state: String, data: Dictionary) -> void:
	if hero_animation != null:
		play_hero(state, data, 0.0, 0.0, false)
		hero_animation.draw()
		return
	var blend := 0.0
	if played_clip:
		var recommended: Dictionary = data.get("recommended_blend_s", {})
		blend = recommended.get("in", minf(0.16, float(data.duration) * 0.22))
	clip = state
	advanced = false
	played_clip = clip_names.has(state)
	movement_clip = false
	if not played_clip:
		if proxy != null:
			proxy.pose(state, 0.0, data)
			update_proxy_flask(state, 0.0, data)
		return
	var animation := prepare_clip(state, data)
	player.root_motion_track = NodePath()
	movement_clip = motion_sources.has(state)
	root_scale = animation.length / maxf(0.01, float(data.duration))
	player.play(clip_names[state], blend)
	if data.has("clip_start_s"):
		player.seek(float(data.clip_start_s) * root_scale)
	player.advance(0.0)

func prepare_clip(state: String, data: Dictionary) -> Animation:
	var name_key: StringName = clip_names[state]
	var animation := player.get_animation(name_key)
	var track := root_track(animation, data.get("root_motion_track", data.get("root_motion", false)))
	if not motion_sources.has(state) and not track.is_empty():
		var index := animation.find_track(track, Animation.TYPE_POSITION_3D)
		motion_sources[state] = [animation, index]
		animation = animation.duplicate() as Animation
		var full_name := String(name_key)
		var library := player.get_animation_library(full_name.get_base_dir() if "/" in full_name else "")
		library.remove_animation(full_name.get_file())
		library.add_animation(full_name.get_file(), animation)
		# The Guardião integrates its leap height as well as its horizontal root.
		var origin := animation.position_track_interpolate(index, 0.0)
		for key in animation.track_get_key_count(index):
			var position: Vector3 = animation.track_get_key_value(index, key)
			animation.track_set_key_value(index, key, origin if boss else Vector3(origin.x, position.y, origin.z))
	animation.loop_mode = Animation.LOOP_LINEAR if data.get("loop", false) else Animation.LOOP_NONE
	return animation

func play_hero(state: String, data: Dictionary, at: float, blend: float, sync_gaits: bool,
		roll_blend := 0.0) -> void:
	if hero_animation == null:
		begin(state, data)
		return
	clip = state
	movement_clip = motion_sources.has(state)
	played_clip = clip_names.has(state)
	if hero_feet != null:
		hero_feet.clear()
	if played_clip:
		hero_animation.play(state, data, at, blend, sync_gaits, roll_blend)

func plant_hero_stop(schedule: Dictionary, fps: float, swap: bool, advance: Vector3) -> void:
	if hero_feet != null:
		hero_feet.begin(schedule, fps, swap, advance)

func match_hero_brake(swapped_support: bool) -> void:
	if hero_feet != null:
		hero_feet.match_brake(swapped_support)

func hero_time() -> float:
	return hero_animation.position() if hero_animation != null else 0.0

func advance_hero(delta: float, fallback_speed: float) -> float:
	if hero_animation != null and played_clip:
		return hero_animation.advance(delta)
	return fallback_speed

func orient_guard_stride(heading: Vector3, facing: Vector3) -> void:
	if hero_feet != null and hero_animation.clips.has("walk_guarda"):
		hero_feet.redirect_stride(heading, facing, hero_animation.clips.walk_guarda.weight)

func bank_hero(radians: float) -> void:
	var rig := model if model != null else proxy
	if rig != null:
		rig.rotation.z = -radians if model != null else radians

func snap(state: String, data: Dictionary) -> void:
	position.y -= roll_floor_lift
	roll_floor_lift = 0.0
	reaction = 0.0
	var rig := model if model != null else proxy
	if rig != null:
		rig.rotation.z = 0.0
	if player != null:
		player.stop()
	played_clip = false
	if fabric_motion != null:
		fabric_motion.reset()
	begin(state, data)

func seek(state: String, elapsed: float, data: Dictionary) -> void:
	if hero_animation != null:
		play_hero(state, data, elapsed, 0.0, false)
		hero_animation.draw()
		if fabric_motion != null:
			fabric_motion.reset()
		return
	if player != null:
		player.stop()
	played_clip = false
	super.seek(state, elapsed, data)
	update_proxy_flask(state, elapsed, data)

func motion_at(state: String, seconds: float, data: Dictionary) -> Vector3:
	var declaration: Variant = data.get("root_motion")
	if declaration is Dictionary and (not boss or not motion_sources.has(state)):
		var curve: Array = declaration.get("curve_time_s_distance_m", [])
		if not curve.is_empty():
			var axis: Array = declaration.get("axis_gltf", [0.0, 0.0, 1.0])
			var direction := Vector3(float(axis[0]), float(axis[1]), float(axis[2])).rotated(Vector3.UP, PI)
			for index in range(1, curve.size()):
				if seconds <= float(curve[index][0]):
					var weight := Data.progress(seconds, float(curve[index - 1][0]), float(curve[index][0]))
					var distance := lerpf(float(curve[index - 1][1]), float(curve[index][1]), weight)
					return direction * distance
			return direction * float(curve.back()[1])
	if motion_sources.has(state):
		var source: Array = motion_sources[state]
		var animation: Animation = source[0]
		var index: int = source[1]
		var at := animation.length * clampf(seconds / float(data.duration), 0.0, 1.0)
		var offset := animation.position_track_interpolate(index, at) - animation.position_track_interpolate(index, 0.0)
		return global_basis.inverse() * skeleton.global_basis * offset
	return Vector3.ZERO

func animate(state: String, elapsed: float, data: Dictionary, delta: float) -> void:
	if hero_animation != null and played_clip:
		hero_animation.draw()
		if hero_feet != null:
			hero_feet.apply(elapsed, hero_animation.blend_duration)
		settle_roll(delta)
	else:
		super.animate(state, elapsed, data, delta)
		update_proxy_flask(state, elapsed, data)
	if reaction > 0.0:
		reaction = maxf(0.0, reaction - delta)
		var rig := model if model != null else proxy
		rig.rotation.z = sin(reaction * 102.0) * reaction * 0.018

# The capsule stays on the floor, but the roll's animated root can carry the
# overturned helmet below a slab. Lift only the rig, including the exit blend.
func settle_roll(delta: float) -> void:
	position.y -= roll_floor_lift
	var clearance := 0.
	var rolling: bool = hero_animation.clips.has("roll") or not hero_animation.roll_exit.is_empty()
	if skeleton != null and (clip == "roll" or rolling):
		var space := get_world_3d().direct_space_state
		# Include the shell of the helmet and the slab relief above the collision plane.
		for sample: Array in [["cabeca", .19], ["cabeca_fim", .105]]:
			var index := skeleton.find_bone(sample[0])
			if index < 0:
				continue
			var at := skeleton.to_global(skeleton.get_bone_global_pose(index).origin)
			var ray := PhysicsRayQueryParameters3D.create(at + Vector3.UP * .55, at - Vector3.UP * .75, 1)
			var floor_hit := space.intersect_ray(ray)
			if not floor_hit.is_empty() and floor_hit.normal.y > .6:
				clearance = maxf(clearance, floor_hit.position.y + float(sample[1]) - at.y)
	roll_floor_lift = maxf(clearance, move_toward(roll_floor_lift, clearance, delta * 1.25))
	position.y += roll_floor_lift

func update_proxy_flask(state: String, elapsed: float, data: Dictionary) -> void:
	# The imported flask stays visible on its animated bone. The proxy only has a hand prop.
	if state != "drink" or proxy == null or proxy.flask == null:
		return
	var flask: Variant = data.get("flask")
	if flask is Dictionary:
		var pickup: float = flask.get("leaves_belt_s", 0.0)
		var stow: float = flask.get("back_on_belt_s", data.duration)
		proxy.flask.visible = elapsed >= pickup and elapsed < stow

func joint(label: String) -> Transform3D:
	var index := skeleton.find_bone(label)
	return skeleton.global_transform * skeleton.get_bone_global_pose(index)

func bone(label: String) -> Vector3:
	return joint(label).origin

func blade() -> PackedVector3Array:
	if weapon == null:
		return PackedVector3Array()
	var handle := joint("mao_d_arma")
	if boss:
		var tip := bone("ponta_veda")
		return PackedVector3Array([handle.origin.lerp(tip, 0.14), tip])
	# Sample the current physics pose before BoneAttachment3D updates.
	var blade_transform := handle * weapon.transform
	if not is_zero_approx(rotation.y):
		# The recovery turn belongs to the model. Hits still use the gameplay heading.
		blade_transform = get_parent_node_3d().global_transform * (global_transform.affine_inverse() * blade_transform)
	return PackedVector3Array([blade_transform * HERO_BLADE_BASE, blade_transform * HERO_BLADE_TIP])
