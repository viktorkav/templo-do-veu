extends BackBufferCopy

var image := ColorRect.new()
var lens := ShaderMaterial.new()

func prepare(flame: bool) -> void:
	copy_mode = BackBufferCopy.COPY_MODE_RECT
	lens.shader = preload("res://render/disturbance.gdshader")
	lens.set_shader_parameter("heat",flame)
	image.material = lens
	image.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(image)
	hide()

func place(camera: Camera3D, center: Vector3, extent: Vector2, power: float, seconds: float) -> void:
	if camera.is_position_behind(center) or power<.005:
		hide()
		return
	var pixel := camera.unproject_position(center)
	var basis := camera.global_basis
	var width := pixel.distance_to(camera.unproject_position(center+basis.x*extent.x))
	var height := pixel.distance_to(camera.unproject_position(center+basis.y*extent.y))
	var half_size := Vector2(width,height).ceil()
	var bounds := Rect2(pixel-half_size,half_size*2.).intersection(get_viewport_rect())
	if bounds.size.x<4. or bounds.size.y<4.:
		hide()
		return
	rect = Rect2(bounds.position.floor(),bounds.size.ceil())
	image.position = rect.position
	image.size = rect.size
	lens.set_shader_parameter("amplitude",power)
	lens.set_shader_parameter("clock",seconds)
	show()
