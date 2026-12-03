extends RefCounted

# Each batch covers a short stretch of the procession. Ember coordinates, fire phase
# and the smoke billboards all stay in world space when individual guides are removed.
static func install(parent: Node3D, fire: Mesh, smoke: Mesh, coals: MultiMesh) -> void:
	var cells: Dictionary = {}
	for child in parent.get_children():
		if not child is GeometryInstance3D: continue
		var column:=Vector2i(floori(child.position.x/20.),floori(child.position.z/20.))
		if not cells.has(column): cells[column]={"fire":[],"smoke":[],"coals":[],"heat":[]}
		var bucket: Dictionary=cells[column]
		if child.is_in_group("linguas_do_fogo"):
			var guide:=child as MeshInstance3D
			var size:Vector2=guide.mesh.size
			bucket.fire.append(guide.transform.scaled_local(Vector3(size.x,size.y,1.)))
		elif child.is_in_group("fumaca"):
			bucket.smoke.append(child.transform)
		elif child is MultiMeshInstance3D and child.multimesh==coals:
			for i in coals.instance_count:
				bucket.coals.append(child.transform*coals.get_instance_transform(i))
				bucket.heat.append(float(child.get_meta("calor",1.)))
		else:
			continue
		child.free()
	for column: Vector2i in cells:
		var bucket:Dictionary=cells[column]
		var origin:=Vector3(20.*column.x+10.,0.,20.*column.y+10.)
		make(parent,fire,bucket.fire,origin,"linguas_do_fogo",0.)
		make(parent,smoke,bucket.smoke,origin,"fumaca",48.)
		make(parent,coals.mesh,bucket.coals,origin,"carvao",0.,bucket.heat)

static func make(parent: Node3D, mesh: Mesh, transforms: Array, origin: Vector3, group: String, reach: float, heat: Array = []) -> void:
	if transforms.is_empty(): return
	var data:=MultiMesh.new()
	data.transform_format=MultiMesh.TRANSFORM_3D
	data.use_custom_data=not heat.is_empty()
	data.mesh=mesh
	data.instance_count=transforms.size()
	for i in transforms.size():
		var local:Transform3D=transforms[i]
		local.origin-=origin
		data.set_instance_transform(i,local)
		if not heat.is_empty(): data.set_instance_custom_data(i,Color(heat[i],0.,0.,1.))
	var batch:=MultiMeshInstance3D.new()
	batch.multimesh=data
	batch.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	batch.visibility_range_end=reach
	batch.position=origin
	parent.add_child(batch)
	batch.add_to_group(group)
