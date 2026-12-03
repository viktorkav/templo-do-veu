extends RefCounted

# All three meshes retain the source material slots. Distance meshes carry only geometry.
static func prepare(asset_name: String, source_root: Node3D) -> void:
	var prefix := "res://render/distancia/" + asset_name.get_basename()
	if not FileAccess.file_exists(prefix + ".json"):
		return
	var expected: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(prefix+".json"))
	var path := preload("res://world/assets.gd").PROPS + asset_name
	if preload("res://world/assets.gd").source_md5(path) != expected.get("md5",""):
		return
	var library := preload("res://world/assets.gd").instantiate(prefix+".glb")
	if library == null:
		return
	var visuals := source_root.find_children("*","MeshInstance3D",true,false)
	if source_root is MeshInstance3D:
		visuals.append(source_root)
	for original: MeshInstance3D in visuals:
		if original.mesh == null or "colonly" in String(original.name).to_lower():
			continue
		var mid := library.find_child("medio__"+String(original.name),true,false) as MeshInstance3D
		var far_lod := library.find_child("longe__"+String(original.name),true,false) as MeshInstance3D
		if mid == null or far_lod == null:
			continue
		bind_materials(original,mid)
		bind_materials(original,far_lod)
		var exact_aabb := original.get_aabb()
		var span := exact_aabb.get_longest_axis_size()
		var near_end := clampf(span*6.5, 15., 46.)
		var mid_end := clampf(span*15., 38., 105.)
		if asset_name == "idolo.glb":
			near_end = 90.
			mid_end = 150.
		var minor := asset_name in ["velas.glb","escombro.glb","ossario.glb","urnas.glb"]
		if minor:
			near_end *= .80
			mid_end *= .85
		var heavy_hero := asset_name == "idolo.glb"
		original.visibility_range_end = near_end
		original.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if heavy_hero else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		mid.owner = null
		mid.reparent(original,false)
		mid.transform = Transform3D.IDENTITY
		# Share identical bounds so adjacent LODs never overlap and Z-fight at the switch distance.
		mid.custom_aabb = exact_aabb
		mid.visibility_range_begin = near_end
		mid.visibility_range_end = mid_end
		mid.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if heavy_hero else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		far_lod.owner = null
		far_lod.reparent(original,false)
		far_lod.transform = Transform3D.IDENTITY
		far_lod.custom_aabb = exact_aabb
		far_lod.visibility_range_begin = mid_end
		if minor: far_lod.visibility_range_end=maxf(88.,mid_end+16.)
		far_lod.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if (minor or heavy_hero) else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	library.free()

static func bind_materials(original: MeshInstance3D, substitute: MeshInstance3D) -> void:
	var palette := {}
	for i in original.mesh.get_surface_count():
		var material := original.get_active_material(i)
		if material != null:
			palette[material.resource_name] = material
	for i in substitute.mesh.get_surface_count():
		var placeholder := substitute.mesh.surface_get_material(i)
		if placeholder != null and palette.has(placeholder.resource_name):
			substitute.set_surface_override_material(i,palette[placeholder.resource_name])
		elif palette.size() == 1:
			substitute.set_surface_override_material(i,palette.values()[0])
