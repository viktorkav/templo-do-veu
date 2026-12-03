extends Node3D

const LAYER := 64

var guardian: CharacterBody3D
var bodies: Array[StaticBody3D] = []
var joints: Array[Vector2i] = []
var rig: Skeleton3D

func bind(actor: CharacterBody3D) -> void:
	guardian = actor
	rig = actor.visual.skeleton
	if rig == null: return
	for side in ["l","r"]:
		for pair in [["pe_","canela_",.55],["pe_","ponta_pe_",.32]]:
			var lower := rig.find_bone(pair[0]+side)
			var upper := rig.find_bone(pair[1]+side)
			if lower < 0 or upper < 0: continue
			var body := StaticBody3D.new()
			body.collision_layer = LAYER
			body.collision_mask = 0
			var shape := CollisionShape3D.new()
			var capsule := CapsuleShape3D.new()
			capsule.radius = pair[2]
			var length_m := rig.get_bone_global_rest(lower).origin.distance_to(rig.get_bone_global_rest(upper).origin)
			capsule.height = 2.*capsule.radius + length_m*rig.global_basis.get_scale().y
			shape.shape = capsule
			body.add_child(shape)
			add_child(body)
			bodies.append(body)
			joints.append(Vector2i(lower,upper))
	process_physics_priority = -1
	sync()

func _physics_process(_delta: float) -> void:
	sync()

func sync() -> void:
	for i in bodies.size():
		var a := rig.to_global(rig.get_bone_global_pose(joints[i].x).origin)
		var b := rig.to_global(rig.get_bone_global_pose(joints[i].y).origin)
		if a.distance_squared_to(b)<.0001: continue
		bodies[i].global_transform = Transform3D(Basis(Quaternion(Vector3.UP,(b-a).normalized())),(a+b)*.5)
