extends SceneTree

# godot --headless --path . -s res://render/bake/luz_do_ceu.gd
# Places the galactic panorama over the nave and derives the scene lights from
# the same pixels the vault shows. Game, water probes and the Blender bake all
# read render/texturas/ceu.json, so the sky and its light cannot drift apart.

# The core sits above the idol.
const CORE := Vector3(-.12,.66,-.74)
# The band leaves the core toward the east wall and crosses the vault on a diagonal,
# so both ends of the nave keep a stretch of it between the ribs.
const POLE_HINT := Vector3(.853,.449,.262)
const WIDTH := 256
const HEIGHT := 128

func _initialize() -> void:
	var centre := CORE.normalized()
	var pole := (POLE_HINT - centre*centre.dot(POLE_HINT)).normalized()
	var along := pole.cross(centre).normalized()
	var image := Image.load_from_file(ProjectSettings.globalize_path("res://render/texturas/galaxia.jpg"))
	image.resize(WIDTH,HEIGHT,Image.INTERPOLATE_LANCZOS)
	image.convert(Image.FORMAT_RGBF)
	image.srgb_to_linear()
	var key_axis := Vector3.ZERO
	var key_color := Vector3.ZERO
	var key_weight := 0.0
	var rays: Array[Vector3] = []
	var radiance: Array[Vector3] = []
	var solid: Array[float] = []
	for y in HEIGHT:
		var lat := (.5-(y+.5)/HEIGHT)*PI
		for x in WIDTH:
			var lon := ((x+.5)/WIDTH-.5)*TAU
			var ray := (centre*cos(lon)+along*sin(lon))*cos(lat)+pole*sin(lat)
			var pixel := image.get_pixel(x,y)
			var value := Vector3(pixel.r,pixel.g,pixel.b)
			rays.append(ray)
			radiance.append(value)
			solid.append(cos(lat)*(PI/HEIGHT)*(TAU/WIDTH))
			if ray.y < .08: continue
			var luminance := value.dot(Vector3(.2126,.7152,.0722))
			# The squared weight keeps the lobe on the bulge instead of the mean of the whole band.
			var weight := luminance*luminance*solid[-1]
			key_axis += ray*weight
			key_color += value*weight
			key_weight += weight
	var key := key_axis.normalized()
	key_color /= key_weight
	# Everything the key lobe does not cover is the cool side of the vault.
	var fill_axis := Vector3.ZERO
	var fill_color := Vector3.ZERO
	var fill_weight := 0.0
	var cube := {}
	var faces := {"+x":Vector3.RIGHT,"-x":Vector3.LEFT,"+y":Vector3.UP,"-y":Vector3.DOWN,"+z":Vector3.BACK,"-z":Vector3.FORWARD}
	for label: String in faces: cube[label] = Vector3.ZERO
	for i in rays.size():
		var ray := rays[i]
		if ray.y <= 0.: continue
		for label: String in faces:
			cube[label] += radiance[i]*maxf(0.,ray.dot(faces[label]))*solid[i]/PI
		var away := smoothstep(.55,.0,ray.dot(key))
		var weight := away*solid[i]*ray.y
		fill_axis += ray*weight*radiance[i].dot(Vector3(.2126,.7152,.0722))
		fill_color += radiance[i]*weight
		fill_weight += weight
	fill_color /= fill_weight
	var report := {
		"source_md5": FileAccess.get_md5("res://render/texturas/galaxia.jpg"),
		"centre": as_list(centre), "along": as_list(along), "pole": as_list(pole),
		"key_direction": as_list(key), "key_color_linear": as_list(key_color/maxf(key_color.x,maxf(key_color.y,key_color.z))),
		"key_radiance": as_list(key_color),
		"fill_direction": as_list(fill_axis.normalized()), "fill_color_linear": as_list(fill_color/maxf(fill_color.x,maxf(fill_color.y,fill_color.z))),
		"fill_radiance": as_list(fill_color),
		"irradiance_cube": {},
	}
	for label: String in cube: report.irradiance_cube[label] = as_list(cube[label])
	var file := FileAccess.open("res://render/texturas/ceu.json",FileAccess.WRITE)
	file.store_string(JSON.stringify(report,"\t")+"\n")
	file.close()
	print(JSON.stringify(report,"\t"))
	quit()

func as_list(value: Vector3) -> Array:
	return [snappedf(value.x,.0001),snappedf(value.y,.0001),snappedf(value.z,.0001)]
