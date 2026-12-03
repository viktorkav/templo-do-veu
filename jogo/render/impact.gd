extends Node3D

const Motion := preload("res://render/ejecta.gdshader")
const Relief := preload("res://render/texturas/estrato.png")
var particles: Array[GPUParticles3D] = []
var spark_material := StandardMaterial3D.new()
var flash := OmniLight3D.new()
var cloud := FogVolume.new()
var fog := FogMaterial.new()
var wave:=MeshInstance3D.new()
var wave_mat:=ShaderMaterial.new()
var clock := 0.0
var strength := 0.0
var signature := "slam"
var drawing := false

func prepare() -> void:
	var ring:=SurfaceTool.new()
	ring.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 64:
		for corner in [[0,0],[0,1],[1,1],[1,1],[1,0],[0,0]]:
			var u:float=(float(i)+corner[0])/64.
			var v:float=corner[1]
			var a:=u*TAU
			var r:=lerpf(.70,1.,v)*(1.+.046*sin(7.*a)+.035*sin(13.*a))
			ring.set_uv(Vector2(u,v))
			ring.add_vertex(Vector3(cos(a)*r,.035+.26*(1.-v),sin(a)*r))
	wave.mesh=ring.commit()
	wave_mat.shader=preload("res://render/dust_wave.gdshader")
	wave_mat.set_shader_parameter("noise_map",Relief)
	wave.material_override=wave_mat
	wave.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(wave)
	var dust := QuadMesh.new()
	var surface := ShaderMaterial.new()
	surface.shader = preload("res://render/impact_dust.gdshader")
	surface.set_shader_parameter("noise_map", Relief)
	dust.material = surface
	var rock_model:=SphereMesh.new()
	rock_model.radial_segments=7
	rock_model.rings=3
	var cut:=SurfaceTool.new()
	cut.create_from(rock_model,0)
	var stone:=cut.commit()
	var data:=MeshDataTool.new()
	data.create_from_surface(stone,0)
	for j in data.get_vertex_count():
		var v:=data.get_vertex(j)
		var relief:=.92+.16*sin(v.x*17.+v.y*6.)*cos(v.z*19.-v.y*8.)
		data.set_vertex(j,(v*Vector3(1.35,.80,1.03)+Vector3(v.y*.24,0.,0.))*relief)
	stone.clear_surfaces()
	data.commit_to_surface(stone)
	var rock := StandardMaterial3D.new()
	rock.albedo_color = Color("#c8b9a8")
	rock.roughness = .91
	rock.uv1_triplanar = true
	rock.uv1_scale = Vector3.ONE*1.8
	if ResourceLoader.exists("res://assets/cenario/texturas/piso_arena_albedo.png"):
		rock.albedo_texture = load("res://assets/cenario/texturas/piso_arena_albedo.png")
	rock.cull_mode = BaseMaterial3D.CULL_DISABLED
	rock.emission_enabled=true
	rock.emission=Color("#312b26")
	stone.surface_set_material(0,rock)
	var fleck := SphereMesh.new()
	fleck.radial_segments = 5
	fleck.rings = 1
	fleck.radius = .19
	fleck.height = 2.2
	var hot := spark_material
	hot.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	hot.albedo_color = Color(5.,1.72,.30)
	fleck.material = hot
	for kind in 5:
		var p := GPUParticles3D.new()
		var motion := ShaderMaterial.new()
		motion.shader = Motion
		motion.set_shader_parameter("kind",kind)
		p.process_material = motion
		p.amount = [21,17,32,9,12][kind]
		p.lifetime = [1.55,1.85,.57,1.38,1.04][kind]
		p.one_shot = true
		p.explosiveness = 1.
		p.emitting = false
		p.fixed_fps = 60
		p.local_coords = false
		p.draw_pass_1 = [dust,stone,fleck,stone,dust][kind]
		p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		p.visibility_aabb = AABB(Vector3(-17,-2,-17),Vector3(34,70 if kind == 3 else 22,34))
		add_child(p)
		p.finished.connect(p.hide)
		p.hide()
		particles.append(p)
	cloud.shape = RenderingServer.FOG_VOLUME_SHAPE_ELLIPSOID
	fog.albedo = Color("#af9c83")
	fog.edge_fade = 2.8
	cloud.material = fog
	add_child(cloud)
	flash.light_color = Color("#ffbd7d")
	flash.light_volumetric_fog_energy = .82
	flash.omni_attenuation = 1.15
	add_child(flash)
	clear()

func emit_cloud(kind: int, power: float) -> void:
	var p := particles[kind]
	p.process_material.set_shader_parameter("power",power)
	p.show()
	p.restart()
	p.emitting = true

func strike(at: Vector3, power: float, ceiling: bool, kind := "slam") -> void:
	global_position=at
	clock=0.
	strength=power
	signature=kind
	spark_material.albedo_color=Color(.68,2.1,5.) if kind=="phase2" else Color(5.,1.72,.30)
	drawing=true
	var emitters: Array = {"slam":[0,1],"sweep":[2],"leap":[0,1],"phase2":[4,2],"death":[0,1]}[kind]
	for index: int in emitters:
		particles[index].process_material.set_shader_parameter("loft",1.8 if kind=="leap" else .48 if kind=="death" else .22)
		emit_cloud(index,power)
	if ceiling: emit_cloud(3,power)
	wave.visible=kind in ["leap","slam"]
	cloud.visible=kind in ["leap","death"]
	flash.light_color=Color("#99bafa") if kind=="phase2" else Color("#ffe4bc")
	flash.light_specular=.04
	flash.light_volumetric_fog_energy=.06
	flash.position=Vector3.UP*1.25
	flash.omni_range=5.2*power
	flash.visible=kind!="death"
	advance(0.)

func draw_in(at: Vector3, duration: float) -> void:
	global_position = at
	particles[4].lifetime = clampf(duration,.25,3.5)
	emit_cloud(4,1.)

func advance(delta: float) -> void:
	if not drawing: return
	clock += delta
	if wave.visible:
		var life:=clock/(.58 if signature=="leap" else .42)
		var radius:=strength*(.55+4.5*(1.-exp(-life*2.)))
		wave.scale=Vector3(radius,strength,radius)
		wave_mat.set_shader_parameter("life",life)
		if life>=1.: wave.hide()
	var spread := 1.-exp(-clock*3.)
	cloud.size = Vector3(2.+8.*spread,.85+2.7*spread,2.+8.*spread)*strength
	cloud.position.y = cloud.size.y*.40
	fog.density = .34*exp(-clock*2.9)
	flash.light_energy = 6.0*strength*pow(maxf(0.,1.-clock/.091),2.)
	if clock >= .091: flash.hide()
	if clock >= 1.50:
		cloud.hide()
		drawing = false

func clear() -> void:
	for p in particles:
		p.emitting = false
		p.hide()
	wave.hide()
	flash.hide()
	cloud.hide()
	drawing = false
