extends Node3D

const Assets := preload("res://world/assets.gd")
const Rig := preload("res://render/proxy_rig.gd")

# Stiffness, drag, gravity and bias away from the back, in spring units.
const CLOAK_DEFAULT := Vector4(4.4, 0.42, 0.70, 0.0)
const CLOAK_RUN := Vector4(3.2, 0.28, 0.58, 0.0)
const CLOAK_ROLL := Vector4(3.2, 0.34, 0.95, 1.1)
const CLOAK_DEATH := Vector4(1.25, 0.58, 1.65, 1.5)
const CLOAK_RESPONSE := 20.0
# The stone slabs sit above the physics floor and the skin extends past the joints.
const CLOAK_ROLL_FLOOR_MARGIN := 0.04
const CLOAK_DEATH_FLOOR_MARGIN := 0.11
const CLOAK_JOINT_RADIUS := 0.085
const CLOAK_FLOOR_MASK := 1

var proxy: Node3D
var model: Node3D
var player: AnimationPlayer
var skeleton: Skeleton3D
var clip_names: Dictionary = {}
var foot_ids: Array[int] = [-1, -1]
var root_scale := 1.0
var movement_clip := false
var boss := false
var played_clip := false
var clip := ""
var cloth: SpringBoneSimulator3D
var advanced := false
var cloak_profile := CLOAK_DEFAULT
var cloak_floor: SpringBoneCollisionPlane3D
var cloak_collision_active := false
var cloak_stride := 0.0
var cloak_back := -1
var guardian_floor: SpringBoneCollisionPlane3D
var guardian_cloth_speed: LimitAngularVelocityModifier3D
var guardian_last_clip := ""
var guardian_veil_side: SpringBoneCollisionPlane3D
var guardian_veil_support := Vector3.ZERO

func build(is_boss: bool, force_fallback: bool) -> void:
	set_physics_process(false)
	boss = is_boss
	model = null if force_fallback else Assets.instantiate(Assets.BOSS if boss else Assets.HERO)
	if model != null:
		var facing := Node3D.new()
		facing.rotation.y = PI
		add_child(facing)
		facing.add_child(model)
		var players := model.find_children("*", "AnimationPlayer", true, false)
		if not players.is_empty():
			player = players[0]
			player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
			for name_key: StringName in player.get_animation_list():
				var leaf := String(name_key).get_file().get_slice("|", String(name_key).get_file().get_slice_count("|") - 1)
				clip_names[leaf.to_lower()] = name_key
		var skeletons := model.find_children("*", "Skeleton3D", true, false)
		if not skeletons.is_empty():
			skeleton = skeletons[0]
			bind_feet()
			bind_cloth()
			if boss and not OS.has_feature("web") and DisplayServer.get_name() != "headless":
				preload("res://render/guardian_finish.gd").apply(model)
			if not boss and not OS.has_feature("web") and DisplayServer.get_name() != "headless":
				preload("res://render/cloth_dye.gd").apply(model,skeleton)
	if model == null or clip_names.is_empty():
		proxy = Rig.new()
		add_child(proxy)
		proxy.build(is_boss)
	if not force_fallback:
		attach_sword()

func attach_sword() -> void:
	if model != null:
		for child: Node in model.find_children("*", "Node3D", true, false):
			var label := String(child.name).to_lower()
			if "espada" in label or "sword" in label or "veda" in label:
				return
	var file := "espada_chefe.glb" if boss else "espada_heroi.glb"
	var sword := Assets.instantiate(Assets.PROPS + file)
	if sword == null:
		return
	var holder: Node3D
	if model == null and proxy != null:
		holder = proxy.sword
		for child: Node3D in holder.get_children():
			child.hide()
	elif skeleton != null:
		for index in skeleton.get_bone_count():
			var bone := skeleton.get_bone_name(index)
			var label := bone.to_lower().replace("_", "").replace(".", "").replace("-", "")
			if label.ends_with("righthand") or label in ["handr", "rhand", "wristr", "rwrist"]:
				var attachment := BoneAttachment3D.new()
				attachment.bone_name = bone
				skeleton.add_child(attachment)
				holder = attachment
				break
	if holder == null:
		sword.free()
		return
	holder.add_child(sword)
	fit_weapon(sword, 6.0 if boss else 1.05)

func fit_weapon(sword: Node3D, length_m: float) -> void:
	var meshes := sword.find_children("*", "MeshInstance3D", true, false)
	if sword is MeshInstance3D:
		meshes.append(sword)
	var bounds := AABB()
	var world_to_weapon := sword.global_transform.affine_inverse()
	for item: MeshInstance3D in meshes:
		var local := world_to_weapon * item.global_transform * item.get_aabb()
		bounds = local if not bounds.has_surface() else bounds.merge(local)
	var axis_index := bounds.get_longest_axis_index()
	var length_on_axis := bounds.size[axis_index]
	if length_on_axis < 0.001:
		return
	var axis := Vector3.ZERO
	axis[axis_index] = 1.0
	var grip := bounds.get_center()
	grip[axis_index] = bounds.position[axis_index] + length_on_axis * 0.16
	var aligned := Basis(Quaternion(axis, Vector3.DOWN)).scaled(Vector3.ONE * (length_m / length_on_axis))
	sword.transform = Transform3D(aligned, -(aligned * grip))

func begin(state: String, data: Dictionary) -> void:
	clip = state
	movement_clip = false
	advanced = false
	played_clip = clip_names.has(state)
	if proxy != null:
		proxy.visible = model == null
	if player == null or not played_clip:
		return
	var name_key: StringName = clip_names[state]
	var animation := player.get_animation(name_key)
	animation.loop_mode = Animation.LOOP_LINEAR if data.get("loop", false) else Animation.LOOP_NONE
	var root: Variant = data.get("root_motion_track", data.get("root_motion", false))
	player.root_motion_track = root_track(animation, root)
	movement_clip = not player.root_motion_track.is_empty()
	root_scale = animation.length / maxf(0.01, float(data.duration))
	player.play(name_key, 0.0)
	player.advance(0.0)

func has_root_motion() -> bool:
	return movement_clip

func step_root(delta: float) -> Vector3:
	advanced = true
	player.advance(delta * root_scale)
	var pose_displacement := player.get_root_motion_position()
	if skeleton != null:
		var motion_basis := global_basis.inverse() * skeleton.global_basis
		return motion_basis * pose_displacement
	return pose_displacement.rotated(Vector3.UP, PI)

func animate(state: String, elapsed: float, data: Dictionary, delta: float) -> void:
	if played_clip:
		if not advanced:
			player.advance(delta * root_scale)
	elif proxy != null:
		proxy.pose(state, elapsed, data)
	advanced = false

func seek(state: String, elapsed: float, data: Dictionary) -> void:
	if cloth != null:
		cloth.reset()
	if guardian_cloth_speed != null:
		guardian_cloth_speed.reset()
	begin(state, data)
	if played_clip:
		player.seek(elapsed * root_scale, true)
	elif proxy != null:
		proxy.pose(state, elapsed, data)

func root_track(animation: Animation, declared: Variant) -> NodePath:
	if typeof(declared) == TYPE_NIL or (declared is bool and not declared):
		return NodePath()
	var hint := ""
	if declared is String:
		hint = declared
	if declared is Dictionary:
		hint = String(declared.get("track", declared.get("bone", "")))
	for index in animation.get_track_count():
		if animation.track_get_type(index) != Animation.TYPE_POSITION_3D:
			continue
		var track: NodePath = animation.track_get_path(index)
		var name_key := String(track).get_slice(":", 1)
		if (not hint.is_empty() and (hint == String(track) or hint == name_key)) or (hint.is_empty() and name_key.to_lower() in ["root", "root_motion", "motion"]):
			return track
	return NodePath()

func bind_feet() -> void:
	for index in skeleton.get_bone_count():
		var bone_name := skeleton.get_bone_name(index).to_lower().replace(".", "_").replace("-", "_")
		if not "foot" in bone_name and not "ankle" in bone_name and not "pe_" in bone_name:
			continue
		if "left" in bone_name or bone_name.ends_with("_l"):
			foot_ids[0] = index
		elif "right" in bone_name or bone_name.ends_with("_r"):
			foot_ids[1] = index

func foot_world(side: int) -> Variant:
	if proxy != null and proxy.visible:
		return proxy.foot_world(side)
	var index := foot_ids[0 if side < 0 else 1]
	if skeleton != null and index >= 0:
		return skeleton.to_global(skeleton.get_bone_global_pose(index).origin) + Vector3.UP * 0.25
	return null

func is_cloth_bone(index: int) -> bool:
	if index < 0:
		return false
	var label := skeleton.get_bone_name(index).to_lower()
	return label.begins_with("capa_") or label.begins_with("mola_")

func bind_cloth() -> void:
	var chains: Array[Vector2i] = []
	for tip in skeleton.get_bone_count():
		if not is_cloth_bone(tip):
			continue
		var has_chain_child := false
		for child in skeleton.get_bone_children(tip):
			if is_cloth_bone(child):
				has_chain_child = true
				break
		if has_chain_child:
			continue
		var root := tip
		while is_cloth_bone(skeleton.get_bone_parent(root)):
			root = skeleton.get_bone_parent(root)
		if root != tip:
			chains.append(Vector2i(root,tip))
	if chains.is_empty():
		return
	cloth = SpringBoneSimulator3D.new()
	cloth.name = "InerciaDosPanos"
	skeleton.add_child(cloth)
	cloth.set_setting_count(chains.size())
	for i in chains.size():
		cloth.set_root_bone(i, chains[i].x)
		cloth.set_end_bone(i, chains[i].y)
		cloth.set_gravity_direction(i, Vector3.DOWN)
		if boss:
			continue
		cloth.set_stiffness(i, CLOAK_DEFAULT.x)
		cloth.set_drag(i, CLOAK_DEFAULT.y)
		cloth.set_gravity(i, CLOAK_DEFAULT.z)
		var joint_length := skeleton.get_bone_rest(chains[i].y).origin.length()
		cloth.set_extend_end_bone(i, true)
		cloth.set_end_bone_length(i, joint_length * 0.65)
	if boss:
		bind_guardian_cloth(chains)
	elif player != null:
		free_cloak_rotations(chains)
		bind_cloak_collisions()

func bind_guardian_cloth(chains: Array[Vector2i]) -> void:
	# Metres in the imported rig. The shoulder plate follows the clavicle,
	# while the upper arm is free to swing below it.
	add_cloth_capsule("peito", Vector3(0.0, -0.12, -0.14), Vector3.UP, 1.35, 1.25)
	add_cloth_capsule("torax", Vector3(0.0, 0.28, -0.20), Vector3.RIGHT, 0.95, 0.99)
	add_cloth_capsule("bacia", Vector3(0.0, -0.08, -0.06), Vector3.RIGHT, 1.15, 0.85)
	add_cloth_capsule("clavicula_l", Vector3(0.04, 1.45, -0.28), Vector3.UP, 1.10, 0.86)
	add_cloth_capsule("braco_l", Vector3(0.0, 1.08, 0.0), Vector3.UP, 1.45, 0.55)
	add_cloth_capsule("antebraco_l", Vector3(0.0, 1.0, 0.0), Vector3.UP, 1.75, 0.54)
	for side in ["l", "r"]:
		add_cloth_capsule("femur_" + side, Vector3(0.0, 1.45, 0.02), Vector3.UP, 2.70, 0.85)
		add_cloth_capsule("canela_" + side, Vector3(0.0, 1.70, -0.04), Vector3.UP, 3.00, 0.64)
	bind_guardian_veil_side()
	# Stay behind the skirt when the thighs fold up or the pelvis falls prone.
	var belt_support := add_cloth_support("DorsoDaBacia", skeleton.find_bone("bacia"),
		Vector3(0.0, 0.0, -0.62), Vector3.FORWARD)
	guardian_floor = SpringBoneCollisionPlane3D.new()
	guardian_floor.name = "PisoDoGuardiao"
	guardian_floor.top_level = true
	guardian_floor.position.y = -30.0
	cloth.add_child(guardian_floor)
	# The clip and the spring both advance on 60 Hz ticks. Keep the history
	# across clip blends, and limit abrupt turns from capsule contacts.
	skeleton.modifier_callback_mode_process = Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_PHYSICS
	# Use the baked pose as the spring target, with a small direct blend.
	cloth.influence = 0.96
	guardian_cloth_speed = LimitAngularVelocityModifier3D.new()
	guardian_cloth_speed.name = "VelocidadeDosPanosDoGuardiao"
	guardian_cloth_speed.max_angular_velocity = deg_to_rad(210.0)
	skeleton.add_child(guardian_cloth_speed)
	guardian_cloth_speed.chain_count = chains.size()
	for i in chains.size():
		guardian_cloth_speed.set_root_bone(i, chains[i].x)
		guardian_cloth_speed.set_end_bone(i, chains[i].y)
		var cendal := skeleton.get_bone_name(chains[i].x).begins_with("mola_velo")
		var excluded: SpringBoneCollisionPlane3D = belt_support if cendal else guardian_veil_side
		if excluded != null:
			cloth.set_exclude_collision_count(i, 1)
			cloth.set_exclude_collision_path(i, 0, cloth.get_path_to(excluded))
		cloth.set_stiffness(i, 0.32 if cendal else 0.20)
		cloth.set_drag(i, 0.27 if cendal else 0.23)
		cloth.set_gravity(i, 0.38 if cendal else 0.26)
		cloth.set_radius(i, 0.28 if cendal else 0.15)
		cloth.set_extend_end_bone(i, true)
		cloth.set_end_bone_direction(i, SkeletonModifier3D.BONE_DIRECTION_PLUS_Y)
		cloth.set_end_bone_length(i, 1.12 if cendal else 1.06)
	set_physics_process(true)

func bind_guardian_veil_side() -> void:
	var shoulder := skeleton.find_bone("clavicula_l")
	var mount := skeleton.find_bone("mola_velo_0")
	if shoulder < 0 or mount < 0:
		return
	# Keep the loose end on the back of the shoulder even as the arm
	# moves through it, or the capsule can deflect it over the face.
	var rest := skeleton.get_bone_global_rest(shoulder)
	var outward := (rest.basis.inverse() * Vector3(0.52, 0.0, -1.0)).normalized()
	guardian_veil_support = skeleton.get_bone_rest(mount).origin - outward * 0.37
	guardian_veil_side = add_cloth_support("DorsoDaOmbreira", shoulder, guardian_veil_support, outward)

func add_cloth_support(label: String, bone: int, offset: Vector3, normal: Vector3) -> SpringBoneCollisionPlane3D:
	if bone < 0:
		return null
	var support := SpringBoneCollisionPlane3D.new()
	support.name = label
	cloth.add_child(support)
	support.bone = bone
	support.position_offset = offset
	support.rotation_offset = Quaternion(Vector3.UP, normal)
	return support

func update_guardian_cloth() -> void:
	if clip == "kneel_idle" and guardian_last_clip != clip:
		guardian_cloth_speed.reset()
	guardian_last_clip = clip
	update_guardian_floor()
	if guardian_veil_side == null:
		return
	var outward := guardian_veil_side.rotation_offset * Vector3.UP
	var release := 0.0
	if clip == "death":
		# Let the veil settle on the capsules once the plate turns upward.
		var shoulder := skeleton.get_bone_global_pose(guardian_veil_side.bone)
		var upward := (skeleton.global_basis * shoulder.basis * outward).y
		release = smoothstep(0.35, 0.85, upward) * 0.9
	guardian_veil_side.position_offset = guardian_veil_support - outward * release

func update_guardian_floor() -> void:
	var query := PhysicsRayQueryParameters3D.create(global_position + Vector3.UP * 2.0,
		global_position + Vector3.DOWN * 30.0, CLOAK_FLOOR_MASK)
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():
		guardian_floor.global_position = global_position + Vector3.DOWN * 30.0
		return
	var normal: Vector3 = hit.normal
	var contact: Vector3 = hit.position
	# The rendered stone sits above the physical floor.
	guardian_floor.global_transform = Transform3D(Basis(Quaternion(Vector3.UP, normal)),
		contact + normal * 0.10)

func bind_cloak_collisions() -> void:
	cloak_back = skeleton.find_bone("coluna_3")
	add_cloth_capsule("coluna_2", Vector3(0.0, 0.0, -0.025), Vector3.UP, 0.29, 0.155)
	add_cloth_capsule("pelve", Vector3(0.0, -0.015, -0.012), Vector3.RIGHT, 0.20, 0.145)
	for side in ["l", "r"]:
		add_cloth_capsule("coxa_" + side, Vector3(0.0, 0.20, 0.0), Vector3.UP, 0.36, 0.12)
		add_cloth_capsule("canela_" + side, Vector3(0.0, 0.16, 0.0), Vector3.UP, 0.29, 0.085)
		add_cloth_capsule("pe_" + side, Vector3(0.0, 0.10, 0.0), Vector3.UP, 0.19, 0.07)
		add_cloth_capsule("braco_" + side, Vector3(0.0, 0.15, 0.0), Vector3.UP, 0.28, 0.075)
		add_cloth_capsule("antebraco_" + side, Vector3(0.0, 0.12, 0.0), Vector3.UP, 0.22, 0.055)
	cloak_floor = SpringBoneCollisionPlane3D.new()
	cloak_floor.name = "PisoDaCapa"
	cloak_floor.top_level = true
	cloth.add_child(cloak_floor)
	for i in cloth.get_setting_count():
		cloth.set_enable_all_child_collisions(i, false)
		cloth.set_radius(i, CLOAK_JOINT_RADIUS)
	set_physics_process(true)

func add_cloth_capsule(bone_name: String, offset: Vector3, axis: Vector3, length: float, radius: float) -> void:
	var bone := skeleton.find_bone(bone_name)
	if bone < 0:
		return
	var capsule := SpringBoneCollisionCapsule3D.new()
	capsule.name = ("Guardiao_" if boss else "Capa_") + bone_name
	capsule.radius = radius
	capsule.mid_height = length
	cloth.add_child(capsule)
	capsule.bone = bone
	capsule.position_offset = offset
	capsule.rotation_offset = Quaternion(Vector3.UP, axis)

func _physics_process(delta: float) -> void:
	if boss:
		update_guardian_cloth()
		return
	var target := CLOAK_DEFAULT
	match clip:
		"run", "run_start": target = CLOAK_RUN
		"roll": target = CLOAK_ROLL
		"death": target = CLOAK_DEATH
	if not cloak_profile.is_equal_approx(target):
		cloak_profile = cloak_profile.lerp(target, 1.0 - exp(-CLOAK_RESPONSE * delta))
		if cloak_profile.distance_squared_to(target) < 0.000001:
			cloak_profile = target
		for i in cloth.get_setting_count():
			cloth.set_stiffness(i, cloak_profile.x)
			cloth.set_drag(i, cloak_profile.y)
			cloth.set_gravity(i, cloak_profile.z)
	var use_collisions := cloak_profile.w > .015
	if use_collisions != cloak_collision_active:
		cloak_collision_active = use_collisions
		# Rebuild the explicit list. Godot 4.7.2 doesn't invalidate its cache
		# when only enable_all_child_collisions changes at runtime.
		var count := cloth.get_child_count() if use_collisions else 0
		for i in cloth.get_setting_count():
			cloth.set_collision_count(i, count)
			for index in count:
				cloth.set_collision_path(i, index, cloth.get_path_to(cloth.get_child(index)))
	if not use_collisions:
		var body := get_parent() as CharacterBody3D
		var travel := body.velocity.slide(Vector3.UP) if body != null else Vector3.ZERO
		var gait := smoothstep(.25, 3.6, travel.length())
		cloak_stride = fposmod(cloak_stride + delta * 8.2, TAU)
		var side := body.global_basis.x if body != null else Vector3.RIGHT
		cloth.external_force = -travel * .62 + side * (sin(cloak_stride) * gait * 1.45)
		return
	update_cloak_floor()
	if cloak_back >= 0:
		var back := (skeleton.global_basis * -skeleton.get_bone_global_pose(cloak_back).basis.z).normalized()
		var bias := cloak_profile.w
		if clip == "death":
			# Support the cape over the back as the torso reaches the floor.
			bias *= lerpf(0.62, 1.0, smoothstep(0.72, 0.9, back.y))
		else:
			# Leave the floor contact free to flatten the cape during the tumble.
			back.y = maxf(back.y, 0.0)
		cloth.external_force = back * bias

func update_cloak_floor() -> void:
	var query := PhysicsRayQueryParameters3D.create(global_position + Vector3.UP,
		global_position + Vector3.DOWN * 2.0, CLOAK_FLOOR_MASK)
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():
		cloak_floor.global_position = global_position + Vector3.DOWN * 3.0
		return
	var normal: Vector3 = hit.normal
	var contact: Vector3 = hit.position
	var settling := smoothstep(CLOAK_ROLL.z, CLOAK_DEATH.z, cloak_profile.z)
	var margin := lerpf(CLOAK_ROLL_FLOOR_MARGIN, CLOAK_DEATH_FLOOR_MARGIN, settling)
	cloak_floor.global_transform = Transform3D(Basis(Quaternion(Vector3.UP, normal)),
		contact + normal * margin)

func free_cloak_rotations(chains: Array[Vector2i]) -> void:
	var simulated := {}
	for chain in chains:
		var bone := chain.y
		while true:
			simulated[skeleton.get_bone_name(bone)] = true
			skeleton.reset_bone_pose(bone)
			if bone == chain.x:
				break
			bone = skeleton.get_bone_parent(bone)
	# Keep each actor's library local. Torso, limbs, root motion, and the
	# attachment points still follow the imported performance.
	for key in player.get_animation_library_list():
		var source := player.get_animation_library(key)
		var local := AnimationLibrary.new()
		for name_key in source.get_animation_list():
			var animation := source.get_animation(name_key)
			var original := animation
			for track in range(animation.get_track_count() - 1, -1, -1):
				var path := animation.track_get_path(track)
				if animation.track_get_type(track) != Animation.TYPE_ROTATION_3D or path.get_subname_count() != 1:
					continue
				if not simulated.has(path.get_subname(0)):
					continue
				if animation == original:
					animation = original.duplicate() as Animation
				animation.remove_track(track)
			local.add_animation(name_key, animation)
		player.remove_animation_library(key)
		player.add_animation_library(key, local)
