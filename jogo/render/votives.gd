extends RefCounted

static func prepare(cluster: Node3D) -> void:
	var wicks: Array = JSON.parse_string(FileAccess.get_file_as_string("res://render/texturas/pavios.json"))
	var batch:=MultiMesh.new()
	batch.transform_format=MultiMesh.TRANSFORM_3D
	var mesh:=SphereMesh.new()
	mesh.radial_segments=6
	mesh.rings=3
	mesh.radius=.021
	mesh.height=.095
	var fire:=ShaderMaterial.new()
	fire.shader=preload("res://render/wick.gdshader")
	mesh.material=fire
	batch.mesh=mesh
	batch.instance_count=wicks.size()
	for i in wicks.size():
		var point:=preload("res://world/assets.gd").vector(wicks[i])
		batch.set_instance_transform(i,Transform3D(Basis.IDENTITY,point+Vector3.UP*.042))
	var flames:=MultiMeshInstance3D.new()
	flames.multimesh=batch
	flames.visibility_range_end=48.
	flames.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	cluster.add_child(flames)
	var pieces:=cluster.find_children("*","MeshInstance3D",true,false)
	if cluster is MeshInstance3D: pieces.append(cluster)
	for part: MeshInstance3D in pieces:
		for i in part.mesh.get_surface_count():
			var src:=part.get_active_material(i) as BaseMaterial3D
			if src:
				var wax:=src.duplicate() as BaseMaterial3D
				wax.backlight_enabled=true
				wax.backlight=Color("#8a6436")
				wax.albedo_color=src.albedo_color*Color(.62,.56,.48)
				wax.metallic=0.
				wax.metallic_specular=.23
				wax.emission_enabled=true
				wax.emission=Color("#4a240f")
				wax.emission_energy_multiplier=.09
				part.set_surface_override_material(i,wax)
