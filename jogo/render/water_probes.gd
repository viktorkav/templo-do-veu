extends RefCounted

const CENTERS := [Vector3(-9.2,2.1,55),Vector3(9.2,2.1,55),Vector3(-9.2,2.1,-12),Vector3(9.2,2.1,-12)]
const DIRECTIONS := [Vector3.RIGHT,Vector3.LEFT,Vector3.UP,Vector3.DOWN,Vector3.BACK,Vector3.FORWARD]
const FACE_SIZE := 256

# One local capture per bank and per end of the nave. No environment atlas is updated while playing.
static func capture(main: SubViewport, environment: Environment) -> Texture2DArray:
	var target := SubViewport.new()
	target.size = Vector2i(FACE_SIZE,FACE_SIZE)
	target.world_3d = main.find_world_3d()
	target.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	main.get_tree().root.add_child(target)
	var camera := Camera3D.new()
	camera.fov = 90.
	camera.near = .08
	camera.far = 225.
	camera.cull_mask = 1 | 128
	var linear := environment.duplicate() as Environment
	linear.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	linear.tonemap_exposure = .33
	linear.adjustment_enabled = false
	linear.glow_enabled = false
	linear.ssr_enabled = false
	linear.volumetric_fog_enabled = false
	camera.environment = linear
	target.add_child(camera)
	camera.current = true
	var original_mode := main.render_target_update_mode
	main.render_target_update_mode = SubViewport.UPDATE_DISABLED
	var faces: Array[Image] = []
	for center: Vector3 in CENTERS:
		camera.position = center
		for direction: Vector3 in DIRECTIONS:
			var up := Vector3.FORWARD if direction == Vector3.UP else Vector3.BACK if direction == Vector3.DOWN else Vector3.UP
			camera.look_at(center + direction, up)
			RenderingServer.force_draw(false,0.)
			var face := target.get_texture().get_image()
			face.convert(Image.FORMAT_RGBA8)
			face.generate_mipmaps()
			faces.append(face)
	main.render_target_update_mode = original_mode
	target.free()
	var texture := Texture2DArray.new()
	texture.create_from_images(faces)
	return texture
