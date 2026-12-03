extends Node3D

const COLOR := preload("res://render/texturas/fratura_cor.png")
const NORMAL := preload("res://render/texturas/fratura_normal.png")
const GLOW := preload("res://render/texturas/fratura_emissao.png")
var print_on_stone := Decal.new()
var web_scar: MeshInstance3D
var web_scar_mat: StandardMaterial3D
var rim := MeshInstance3D.new()
var debris := GPUParticles3D.new()
var animation: Tween
var length_m := 1.0
var floor_surfaces: Array[ShaderMaterial] = []
var forward := Vector3.FORWARD
const WIDTH := 1.42

func prepare() -> void:
	print_on_stone.texture_albedo=COLOR
	print_on_stone.texture_normal=NORMAL
	print_on_stone.texture_emission=GLOW
	print_on_stone.cull_mask=8
	print_on_stone.normal_fade=.94
	print_on_stone.albedo_mix=.91
	print_on_stone.upper_fade=.12
	print_on_stone.lower_fade=.16
	add_child(print_on_stone)
	if RenderingServer.get_current_rendering_method() == "gl_compatibility":
		web_scar = MeshInstance3D.new()
		var qm := PlaneMesh.new()
		qm.size = Vector2.ONE
		web_scar.mesh = qm
		web_scar.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		web_scar_mat = StandardMaterial3D.new()
		web_scar_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		web_scar_mat.albedo_texture = COLOR
		web_scar_mat.normal_enabled = true
		web_scar_mat.normal_texture = NORMAL
		web_scar_mat.emission_enabled = true
		web_scar_mat.emission_texture = GLOW
		web_scar_mat.emission = Color.WHITE
		web_scar_mat.roughness = 0.85
		web_scar_mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
		web_scar_mat.render_priority = 2
		web_scar.material_override = web_scar_mat
		add_child(web_scar)
	var profile: Array=JSON.parse_string(FileAccess.get_file_as_string("res://render/texturas/fratura.json"))
	var strip:=SurfaceTool.new()
	strip.begin(Mesh.PRIMITIVE_TRIANGLES)
	strip.set_smooth_group(-1)
	# Two fractured lips rise above the slab and break toward the dark recessed decal.
	for side in [-1.,1.]:
		for i in range(profile.size()-1):
			if (i+(3 if side<0. else 0))%5 in [1,2]: continue
			var a:=lip(profile[i],side,i)
			var b:=lip(profile[i+1],side,i+1)
			for layer in 2:
				for point in [a[layer],a[layer+1],b[layer+1],b[layer+1],b[layer],a[layer]]:
					strip.add_vertex(point)
	strip.generate_normals()
	rim.mesh=strip.commit()
	var stone:=StandardMaterial3D.new()
	stone.cull_mode=BaseMaterial3D.CULL_DISABLED
	stone.albedo_color=Color("#696059")
	stone.uv1_triplanar=true
	stone.uv1_world_triplanar=true
	stone.uv1_scale=Vector3.ONE*2.2
	stone.albedo_texture=load("res://assets/cenario/texturas/piso_arena_albedo.png") if ResourceLoader.exists("res://assets/cenario/texturas/piso_arena_albedo.png") else null
	if ResourceLoader.exists("res://assets/cenario/texturas/piso_arena_normal.png"):
		stone.normal_enabled=true
		stone.normal_texture=load("res://assets/cenario/texturas/piso_arena_normal.png")
		stone.normal_scale=.75
	stone.roughness=.85
	rim.material_override=stone
	rim.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(rim)
	debris.emitting=false
	debris.one_shot=true
	debris.amount=19
	debris.lifetime=.72
	debris.explosiveness=.93
	debris.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	debris.visibility_aabb=AABB(Vector3(-4,-2,-22),Vector3(8,9,25))
	var pm:=ParticleProcessMaterial.new()
	pm.emission_shape=ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.direction=Vector3.UP
	pm.spread=49.
	pm.initial_velocity_min=2.6
	pm.initial_velocity_max=7.5
	pm.gravity=Vector3.DOWN*18.
	pm.angular_velocity_min=-260.
	pm.angular_velocity_max=240.
	pm.particle_flag_rotate_y=true
	pm.scale_min=.25
	pm.scale_max=.89
	debris.process_material=pm
	var chip:=SurfaceTool.new()
	chip.begin(Mesh.PRIMITIVE_TRIANGLES)
	chip.set_smooth_group(-1)
	var vertices:=PackedVector3Array([Vector3(-.15,0,-.07),Vector3(.08,-.04,-.12),Vector3(.14,.01,.04),Vector3(-.05,0,.10),Vector3(.054,.035,-.046)])
	for idx in [0,4,1,1,4,2,2,4,3,3,4,0,0,1,2,0,2,3]:chip.add_vertex(vertices[idx])
	chip.generate_normals()
	var chip_mesh:=chip.commit()
	chip_mesh.surface_set_material(0,stone)
	debris.draw_pass_1=chip_mesh
	add_child(debris)
	hide()

func lip(p: Array,side: float,i: int) -> PackedVector3Array:
	var edge: float=p[1]*WIDTH+side*p[2]*WIDTH
	var relief:=.011+.029*absf(sin(i*18.67+side))
	return PackedVector3Array([Vector3(edge-side*.012,.008,-p[0]),Vector3(edge+side*.015,relief,-p[0]),Vector3(edge+side*(.045+relief),.004,-p[0])])

func strike(origin: Vector3, direction: Vector3, reach: float) -> void:
	clear()
	global_position=origin+Vector3.UP*.012
	forward=direction.slide(Vector3.UP).normalized()
	rotation.y=atan2(-forward.x,-forward.z)
	for m in floor_surfaces:
		m.set_shader_parameter("fault_axes",Vector4(origin.x,origin.z,forward.x,forward.z))
	length_m=maxf(1.,reach)
	var material:=debris.process_material as ParticleProcessMaterial
	material.emission_box_extents=Vector3(.18,.055,length_m*.33)
	debris.position=Vector3(0,.07,-length_m*.35)
	show()
	debris.restart()
	advance(0.)
	animation=create_tween()
	animation.tween_method(advance,0.,1.,7.)
	animation.tween_callback(clear)

func advance(t: float) -> void:
	var progress:=maxf(.015,smoothstep(0.,.047,t))
	var size_z:=length_m*progress
	for m in floor_surfaces:
		m.set_shader_parameter("fault_extent",Vector4(WIDTH,length_m,progress,1.-smoothstep(.78,1.,t)))
	print_on_stone.size=Vector3(WIDTH,.21,size_z)
	print_on_stone.position=Vector3(0,-.025,-size_z*.5)
	var fade := 1.-smoothstep(.78,1.,t)
	print_on_stone.modulate=Color(1.,1.,1.,fade)
	var em := 4.5*exp(-t*4.)+.62
	print_on_stone.emission_energy=em
	if web_scar != null and web_scar_mat != null:
		web_scar.position = Vector3(0., .016, -size_z * .5)
		web_scar.scale = Vector3(WIDTH, 1., size_z)
		web_scar_mat.albedo_color = Color(1., 1., 1., fade * .92)
		web_scar_mat.emission_energy_multiplier = em * fade
	rim.scale=Vector3(1.,1.-smoothstep(.78,1.,t)*.97,size_z)

func clear() -> void:
	if animation!=null:animation.kill()
	animation=null
	debris.emitting=false
	for m in floor_surfaces: m.set_shader_parameter("fault_extent",Vector4.ZERO)
	hide()
