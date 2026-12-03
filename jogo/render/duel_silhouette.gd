extends RefCounted

# Cache occupied skin bounds once. Animated sockets alone omit horns, gauntlets and pauldrons.
var rig: Skeleton3D
var clusters := {}
const EXTREMES := [Vector3.UP,Vector3.DOWN,Vector3.RIGHT,Vector3.LEFT,Vector3.FORWARD,Vector3.BACK,
	Vector3(1,1,0),Vector3(-1,1,0),Vector3(0,1,1),Vector3(0,1,-1),Vector3(1,0,1),Vector3(-1,0,1),Vector3(1,0,-1),Vector3(-1,0,-1)]

func prepare(visual: Node3D) -> void:
	clusters.clear()
	rig=visual.skeleton
	if rig==null: return
	for part: MeshInstance3D in visual.model.find_children("*","MeshInstance3D",true,false):
		if part.skin==null or part.mesh==null: continue
		for surface in part.mesh.get_surface_count():
			var arrays:=part.mesh.surface_get_arrays(surface)
			var vertices:PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
			var weights:PackedFloat32Array=arrays[Mesh.ARRAY_WEIGHTS]
			var bones:PackedInt32Array=arrays[Mesh.ARRAY_BONES]
			if vertices.is_empty() or weights.is_empty(): continue
			var stride:=int(float(weights.size())/vertices.size())
			for i in range(0,vertices.size(),3):
				var slot:=i*stride
				var strongest:=slot
				for j in range(1,stride):
					if weights[slot+j]>weights[strongest]: strongest=slot+j
				var bind:=bones[strongest]
				var idx:=rig.find_bone(part.skin.get_bind_name(bind))
				if idx<0: idx=part.skin.get_bind_bone(bind)
				if idx<0: continue
				var local:=part.skin.get_bind_pose(bind)*vertices[i]
				if clusters.has(idx):
					clusters[idx]=(clusters[idx] as AABB).expand(local)
				else:
					clusters[idx]=AABB(local,Vector3.ZERO)

func envelope() -> PackedVector3Array:
	var winners:=PackedVector3Array()
	var scores:=PackedFloat32Array()
	winners.resize(EXTREMES.size())
	scores.resize(EXTREMES.size())
	scores.fill(-INF)
	for idx: int in clusters:
		var bounds:AABB=clusters[idx]
		var pose:=rig.global_transform*rig.get_bone_global_pose(idx)
		var inv:=pose.basis.transposed()
		for i in EXTREMES.size():
			var direction:Vector3=EXTREMES[i]
			var v:=inv*direction
			var at:=pose*Vector3(bounds.end.x if v.x>0 else bounds.position.x,
				bounds.end.y if v.y>0 else bounds.position.y,bounds.end.z if v.z>0 else bounds.position.z)
			var projected:=at.dot(direction)
			if projected>scores[i]:
				scores[i]=projected
				winners[i]=at
	return winners
