extends RefCounted

var texture := ImageTexture3D.new()
var low := Vector3.ZERO
var span := Vector3.ONE
var dimensions := Vector3i.ONE
var samples: PackedByteArray

func _init() -> void:
	var file := FileAccess.open("res://render/texturas/irradiancia.bin", FileAccess.READ)
	dimensions = Vector3i(file.get_32(), file.get_32(), file.get_32())
	low = Vector3(file.get_float(), file.get_float(), file.get_float())
	var high := Vector3(file.get_float(), file.get_float(), file.get_float())
	span = high - low
	samples = file.get_buffer(dimensions.x * dimensions.y * dimensions.z * 4)
	var slices: Array[Image] = []
	var stride := dimensions.x * dimensions.y * 4
	for z in dimensions.z:
		slices.append(Image.create_from_data(dimensions.x, dimensions.y, false, Image.FORMAT_RGBA8, samples.slice(z * stride, (z + 1) * stride)))
	texture.create(Image.FORMAT_RGBA8, dimensions.x, dimensions.y, dimensions.z, false, slices)

func bind(material: ShaderMaterial, gain: float) -> void:
	material.set_shader_parameter("bounce", texture)
	material.set_shader_parameter("probe_lo", low)
	material.set_shader_parameter("probe_span", span)
	material.set_shader_parameter("probe_dim", Vector3(dimensions))
	material.set_shader_parameter("gi_gain", gain)

func at(point: Vector3) -> Color:
	var p := ((point - low) / span).clamp(Vector3.ZERO, Vector3.ONE) * Vector3(dimensions - Vector3i.ONE)
	var value := Vector3.ZERO
	var f := p - p.floor()
	for z in 2:
		for y in 2:
			for x in 2:
				var corner := (Vector3i(p.floor()) + Vector3i(x, y, z)).min(dimensions - Vector3i.ONE)
				var i := 4 * (corner.x + dimensions.x * (corner.y + dimensions.y * corner.z))
				var rgb := Vector3(samples[i], samples[i+1], samples[i+2]) / 255.0
				var weight := (f.x if x else 1.0-f.x) * (f.y if y else 1.0-f.y) * (f.z if z else 1.0-f.z)
				value += rgb * rgb * weight
	return Color(value.x, value.y, value.z)
