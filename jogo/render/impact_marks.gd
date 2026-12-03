extends Node3D

# A bounded ring of lasting cuts projects onto the arena slabs only.
const TYPES := ["cratera","sulco","lamina"]
var pool: Array[Decal] = []
var web_quads: Array[MeshInstance3D] = []
var slabs: Array[MeshInstance3D] = []
var palettes := {}
var next := 0
var gl_compat := false

func prepare() -> void:
	gl_compat = RenderingServer.get_current_rendering_method() == "gl_compatibility"
	for kind in TYPES:
		var prefix: String = "res://render/texturas/"+kind
		palettes[kind]=[load(prefix+"_cor.png"),load(prefix+"_normal.png")]
	var broken:=broken_slab()
	var material:=StandardMaterial3D.new()
	material.albedo_color=Color("#6b635c")
	material.roughness=.92
	material.cull_mode=BaseMaterial3D.CULL_DISABLED
	material.uv1_triplanar=true
	material.uv1_world_triplanar=true
	var path:="res://assets/cenario/texturas/pedra_talhada_albedo.png"
	if ResourceLoader.exists(path): material.albedo_texture=load(path)
	var npath:="res://assets/cenario/texturas/pedra_talhada_normal.png"
	if ResourceLoader.exists(npath):
		material.normal_enabled=true
		material.normal_texture=load(npath)
		material.normal_scale=.75
	broken.surface_set_material(0,material)
	var quad_mesh:=PlaneMesh.new()
	quad_mesh.size=Vector2.ONE
	for i in 8:
		var slab:=MeshInstance3D.new()
		slab.mesh=broken
		slab.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(slab)
		slabs.append(slab)
		slab.hide()
		var d:=Decal.new()
		d.cull_mask=8
		d.normal_fade=.8
		d.upper_fade=.1
		d.lower_fade=.1
		d.albedo_mix=.97
		add_child(d)
		d.hide()
		pool.append(d)
		if gl_compat:
			var q:=MeshInstance3D.new()
			q.mesh=quad_mesh
			q.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var qm:=StandardMaterial3D.new()
			qm.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
			qm.roughness=.88
			qm.albedo_color=Color(1.,1.,1.,.92)
			qm.depth_draw_mode=BaseMaterial3D.DEPTH_DRAW_DISABLED
			qm.render_priority=1
			q.material_override=qm
			add_child(q)
			q.hide()
			web_quads.append(q)

func stamp(kind: String, at: Vector3, direction: Vector3, span: Vector2) -> void:
	var idx := next
	var d:=pool[idx]
	var slab:=slabs[idx]
	slab.visible=kind=="cratera"
	slab.global_position=at+Vector3.UP*.021
	slab.scale=Vector3(span.x,1.,span.y)
	slab.rotation.y=atan2(-direction.z,direction.x)
	next=(next+1)%pool.size()
	d.texture_albedo=palettes[kind][0]
	d.texture_normal=palettes[kind][1]
	d.global_position=at+Vector3.UP*.04
	d.rotation.y=atan2(-direction.z,direction.x)
	d.size=Vector3(span.x,.68,span.y)
	d.show()
	if gl_compat and idx < web_quads.size():
		var q:=web_quads[idx]
		var qm:=q.material_override as StandardMaterial3D
		qm.albedo_texture=palettes[kind][0]
		qm.normal_enabled=true
		qm.normal_texture=palettes[kind][1]
		qm.normal_scale=.85
		q.global_position=at+Vector3.UP*(.018 + idx * .0008)
		q.rotation.y=atan2(-direction.z,direction.x)
		q.scale=Vector3(span.x,1.,span.y)
		q.show()

func clear() -> void:
	for d in pool: d.hide()
	for slab in slabs: slab.hide()
	for q in web_quads: q.hide()
	next=0


func broken_slab() -> ArrayMesh:
	var cut:=SurfaceTool.new()
	cut.begin(Mesh.PRIMITIVE_TRIANGLES)
	cut.set_smooth_group(-1)
	var rng:=RandomNumberGenerator.new()
	rng.seed=18765
	for i in 13:
		var angle:=TAU*i/13.+rng.randf_range(-.11,.11)
		var width:=rng.randf_range(.12,.28)
		var r:=rng.randf_range(.13,.24)
		var h:=rng.randf_range(.07,.23)
		var a:=Vector3(cos(angle-width)*r,h*.8,sin(angle-width)*r)
		var b:=Vector3(cos(angle+width)*r,h,sin(angle+width)*r)
		var c:=Vector3(cos(angle+.10)*(r+.09),.01,sin(angle+.10)*(r+.09))
		var low_a:=Vector3(a.x,0.,a.z)
		var low_b:=Vector3(b.x,0.,b.z)
		for v in [a,b,c,low_a,b,a,low_a,low_b,b,c,b,low_b,a,c,low_a]:
			cut.add_vertex(v)
	cut.generate_normals()
	return cut.commit()
