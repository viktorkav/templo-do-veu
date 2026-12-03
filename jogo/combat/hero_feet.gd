extends RefCounted
## During a direct stop, one boot stays on its world-space support while the
## other closes the stance. Each foot follows the manifest's step and lift.

var rig: Skeleton3D
var feet: Array[int]
var guard: Array[Vector3] = []
var anchors: Array[Vector3] = []
var landings: Array[Vector3] = []
var windows: Array = []
var fps := 0.0
var brake_foot := -1
var brake_anchor := Vector3.ZERO

func bind(skeleton: Skeleton3D, foot_bones: Array[int]) -> void:
	rig = skeleton
	feet = foot_bones.duplicate()
	for side in feet.size():
		var ankle := rig.find_bone("pe_l" if side == 0 else "pe_r")
		if ankle >= 0:
			feet[side] = ankle
	for foot: int in feet:
		if foot < 0 or rig.get_bone_parent(foot) < 0 or rig.get_bone_parent(rig.get_bone_parent(foot)) < 0:
			guard.clear()
			return
		guard.append(rig.get_bone_global_pose(foot).origin)

func begin(schedule: Dictionary, frames_per_second: float, swap: bool, advance: Vector3) -> void:
	windows.clear()
	if guard.size() != 2 or frames_per_second <= 0.0 or not schedule.has("left") or not schedule.has("right"):
		return
	fps = frames_per_second
	windows = [schedule.right, schedule.left] if swap else [schedule.left, schedule.right]
	anchors.clear()
	landings.clear()
	for side in feet.size():
		anchors.append(rig.to_global(rig.get_bone_global_pose(feet[side]).origin))
		landings.append(rig.to_global(guard[side]) + advance)

func match_brake(swapped_support: bool) -> void:
	if guard.size() != 2:
		return
	brake_foot = feet[1 if swapped_support else 0]
	brake_anchor = rig.to_global(rig.get_bone_global_pose(brake_foot).origin)

func clear() -> void:
	windows.clear()
	brake_foot = -1

func apply(seconds: float, blend_duration: float) -> void:
	if seconds >= blend_duration:
		clear()
		return
	if brake_foot >= 0:
		var raw := rig.get_bone_global_pose(brake_foot)
		var world := rig.to_global(raw.origin)
		var target := Vector3(brake_anchor.x, world.y, brake_anchor.z)
		var weight := smoothstep(0.0, blend_duration, seconds)
		place(brake_foot, rig.to_local(target.lerp(world, weight)), raw.basis.get_rotation_quaternion())
	for side in windows.size():
		var window: Array = windows[side]
		var at := seconds * fps
		var weight := smoothstep(float(window[0]), float(window[1]), at)
		var goal := anchors[side].lerp(landings[side], weight)
		goal.y += sin(PI * weight) * float(window[2])
		var foot := feet[side]
		var raw := rig.get_bone_global_pose(foot)
		# Merge into the live idle pose at the end, including stair height.
		var release := smoothstep(float(window[0]) / fps, blend_duration, seconds) * weight
		goal = goal.lerp(rig.to_global(raw.origin), release)
		place(foot, rig.to_local(goal), raw.basis.get_rotation_quaternion())

func redirect_stride(heading: Vector3, facing: Vector3, weight: float) -> void:
	var correction := (heading - facing) * weight
	if guard.size() != 2 or correction.is_zero_approx():
		return
	# The guard clip's feet travel along its forward axis. Carry that part
	# of the stride into the actual travel direction, keeping the torso aimed.
	for side in feet.size():
		var foot := feet[side]
		var raw := rig.get_bone_global_pose(foot)
		var world := rig.to_global(raw.origin)
		var stride := (world - rig.to_global(guard[side])).dot(facing)
		var target := rig.to_local(world + correction * stride)
		place(foot, target, raw.basis.get_rotation_quaternion())

func place(foot: int, target: Vector3, foot_orientation: Quaternion) -> void:
	var knee := rig.get_bone_parent(foot)
	var hip := rig.get_bone_parent(knee)
	var top := rig.get_bone_global_pose(hip).origin
	var mid := rig.get_bone_global_pose(knee).origin
	var end := rig.get_bone_global_pose(foot).origin
	var upper := top.distance_to(mid)
	var lower := mid.distance_to(end)
	var direction := (target - top).normalized()
	var extension := clampf(top.distance_to(target), absf(upper - lower) + 0.0001, upper + lower - 0.0001)
	var pole := (mid - top).slide(direction).normalized()
	if direction.is_zero_approx() or pole.is_zero_approx():
		return
	var along := (upper * upper + extension * extension - lower * lower) / (2.0 * extension)
	var bend := sqrt(maxf(0.0, upper * upper - along * along))
	var wanted_knee := top + direction * along + pole * bend
	var wanted_foot := top + direction * extension
	aim(hip, mid - top, wanted_knee - top)
	mid = rig.get_bone_global_pose(knee).origin
	end = rig.get_bone_global_pose(foot).origin
	aim(knee, end - mid, wanted_foot - mid)
	set_global_rotation(foot, foot_orientation)

func aim(bone: int, from: Vector3, to: Vector3) -> void:
	var basis := rig.get_bone_global_pose(bone).basis
	var swing := Quaternion(from.normalized(), to.normalized())
	set_global_rotation(bone, swing * basis.get_rotation_quaternion())

func set_global_rotation(bone: int, desired: Quaternion) -> void:
	var parent := rig.get_bone_parent(bone)
	var frame := rig.get_bone_global_pose(parent).basis.get_rotation_quaternion()
	rig.set_bone_pose_rotation(bone, frame.inverse() * desired)
