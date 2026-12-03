extends RefCounted

# Statues, banners, braziers and altars get a box on a layer only the camera boom
# reads. The knight still walks as before; the lens can no longer pass through them.
const LAYER := 32
const SOLID := ["estandarte","adorador_a","adorador_b","braseiro","estatua_construtor","altar","estalagmites","urnas","ossario","incensario"]

static func install(stage: Node3D) -> int:
	var placements: Variant = stage.value_of(["props","prop_placements","pecas"])
	if not placements is Array: return 0
	var named := {}
	for entry: Variant in placements:
		if entry is Dictionary:
			named[preload("res://world/assets.gd").vector(entry).snappedf(.01)] = String(entry.get("asset",""))
	var count := 0
	for child in stage.get_children():
		if not child is Node3D or child == stage.scenery: continue
		var asset: String = named.get((child as Node3D).position.snappedf(.01),"")
		if asset not in SOLID: continue
		var bounds := AABB()
		var any := false
		var parts := child.find_children("*","MeshInstance3D",true,false)
		if child is MeshInstance3D: parts.append(child)
		for part: MeshInstance3D in parts:
			if part.mesh == null or not part.visible or part.name == &"SombraDaPeca": continue
			if part.visibility_range_begin > 0.: continue
			var box := part.global_transform * part.get_aabb()
			bounds = bounds.merge(box) if any else box
			any = true
		if not any or bounds.get_longest_axis_size() < .7: continue
		# A flame stands above the bowl; cloth and outstretched arms are thinner than their box.
		if asset == "braseiro": bounds = bounds.grow(-.05).expand(bounds.get_center()+Vector3.UP*(bounds.size.y*.5+1.4))
		elif asset == "incensario": bounds = AABB(bounds.position+Vector3(0,bounds.size.y-1.2,0),Vector3(bounds.size.x,1.2,bounds.size.z))
		else: bounds = bounds.grow(-minf(.12,bounds.get_shortest_axis_size()*.2))
		var body := StaticBody3D.new()
		body.collision_layer = LAYER
		body.collision_mask = 0
		var shape := CollisionShape3D.new()
		var solid := BoxShape3D.new()
		solid.size = bounds.size
		shape.shape = solid
		body.add_child(shape)
		stage.add_child(body)
		body.global_position = bounds.get_center()
		body.add_to_group("anteparo_da_camera")
		body.set_meta("camera_meshes", parts.filter(func(part: MeshInstance3D) -> bool: return part.name != &"SombraDaPeca"))
		count += 1
	return count
