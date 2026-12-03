extends RefCounted
## Malhas dos golpes: lascas facetadas e campos de laje deslocada.
## Tudo sai de sementes fixas, uma vez, no carregamento.

const PHI := 1.618034
const ICO := [Vector3(-1, PHI, 0), Vector3(1, PHI, 0), Vector3(-1, -PHI, 0), Vector3(1, -PHI, 0), Vector3(0, -1, PHI), Vector3(0, 1, PHI),
	Vector3(0, -1, -PHI), Vector3(0, 1, -PHI), Vector3(PHI, 0, -1), Vector3(PHI, 0, 1), Vector3(-PHI, 0, -1), Vector3(-PHI, 0, 1)]
const FACES := [0, 11, 5, 0, 5, 1, 0, 1, 7, 0, 7, 10, 0, 10, 11, 1, 5, 9, 5, 11, 4, 11, 10, 2, 10, 7, 6, 7, 1, 8,
	3, 9, 4, 3, 4, 2, 3, 2, 6, 3, 6, 8, 3, 8, 9, 4, 9, 5, 2, 4, 11, 6, 2, 10, 8, 6, 7, 9, 8, 1]

static func face(tool: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, inside: Vector3, tone: float) -> void:
	var normal := (b - a).cross(c - a).normalized()
	if normal.dot((a + b + c) / 3. - inside) < 0.:
		var swap := b
		b = c
		c = swap
		normal = -normal
	tool.set_color(Color(tone, tone, tone))
	tool.set_normal(normal)
	# Frente no sentido horário, como o Godot espera.
	for point: Vector3 in [a, c, b]:
		tool.add_vertex(point)

static func boulder(tool: SurfaceTool, rng: RandomNumberGenerator, placement: Transform3D, tone := 1.) -> void:
	var points: Array[Vector3] = []
	var squash := Vector3(rng.randf_range(.8, 1.25), rng.randf_range(.45, .85), rng.randf_range(.7, 1.1))
	for corner: Vector3 in ICO:
		points.append(placement * (corner.normalized() * rng.randf_range(.56, 1.12) * squash))
	var centre := placement.origin
	for index in range(0, FACES.size(), 3):
		face(tool, points[FACES[index]], points[FACES[index + 1]], points[FACES[index + 2]], centre, tone * rng.randf_range(.80, 1.08))

static func shard(seed_value: int) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	boulder(tool, rng, Transform3D(Basis().scaled(Vector3.ONE * .5), Vector3.ZERO))
	return tool.commit()

## Laje partida: contorno no plano, altura por vértice, corpo até abaixo do piso.
static func slab(tool: SurfaceTool, rng: RandomNumberGenerator, outline: PackedVector3Array, thickness: float) -> void:
	var centre := Vector3.ZERO
	for point in outline:
		centre += point
	centre /= outline.size()
	var inside := centre - Vector3.UP * thickness
	var top_tone := rng.randf_range(.92, 1.06)
	# A quebra não corre reta: cada aresta ganha dentes para dentro e para fora.
	var ragged := PackedVector3Array()
	for index in outline.size():
		var from := outline[index]
		var to := outline[(index + 1) % outline.size()]
		var run := to - from
		var across := Vector3(-run.z, 0., run.x)
		ragged.append(from)
		var cuts := 2 if run.length() > .22 else 1
		for cut in cuts:
			var t := (cut + rng.randf_range(.7, 1.3)) / (cuts + 1.)
			ragged.append(from.lerp(to, clampf(t, .1, .9)) + across * rng.randf_range(-.11, .11))
	for index in ragged.size():
		var a := ragged[index]
		var b := ragged[(index + 1) % ragged.size()]
		face(tool, centre, a, b, inside, top_tone * rng.randf_range(.96, 1.04))
		var low_a := Vector3(a.x, minf(a.y - thickness, -.04), a.z)
		var low_b := Vector3(b.x, minf(b.y - thickness, -.04), b.z)
		# Face de quebra: o miolo da pedra é mais claro que a face pisada.
		var tone := rng.randf_range(1.25, 1.70)
		face(tool, a, b, low_b, inside, tone)
		face(tool, a, low_b, low_a, inside, tone * .82)

static func crater(radius: float, seed_value: int) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var count := 11
	for index in count:
		if rng.randf() < .16:
			continue
		var from := TAU * index / count + rng.randf_range(-.10, .10)
		var arc := TAU / count * rng.randf_range(.52, .92)
		var inner := radius * rng.randf_range(.30, .46)
		var outer := radius * rng.randf_range(.62, .86)
		var lift := radius * rng.randf_range(.020, .058)
		var rise_out := rng.randf() < .28
		var outline := PackedVector3Array()
		for corner: Array in [[inner, 0.], [outer * rng.randf_range(.9, 1.05), -.08], [outer * rng.randf_range(1., 1.14), .5], [outer * rng.randf_range(.9, 1.05), 1.08], [inner * rng.randf_range(.9, 1.1), 1.]]:
			var angle: float = from + arc * float(corner[1])
			var reach: float = corner[0]
			var weight := 1. - smoothstep(inner, outer, reach)
			if rise_out:
				weight = 1. - weight
			outline.append(Vector3(cos(angle) * reach, .012 + lift * weight * rng.randf_range(.75, 1.2), sin(angle) * reach))
		slab(tool, rng, outline, radius * rng.randf_range(.035, .06))
	for index in 30:
		var angle := rng.randf() * TAU
		var reach := radius * sqrt(rng.randf()) * .74
		var size := radius * rng.randf_range(.022, .075)
		var placement := Transform3D(Basis(Vector3(rng.randf() - .5, 1., rng.randf() - .5).normalized(), rng.randf() * TAU).scaled(Vector3.ONE * size), Vector3(cos(angle) * reach, size * .22, sin(angle) * reach))
		boulder(tool, rng, placement, rng.randf_range(.85, 1.45))
	return tool.commit()

## Trecho da fissura: lajes dos dois lados da linha, a borda de dentro levantada.
static func seam(length: float, width: float, seed_value: int) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var count := maxi(4, int(length / .62))
	for index in count:
		if rng.randf() < .22:
			continue
		var side := -1. if index % 2 == 0 else 1.
		var along := -length * .5 + length * (index + rng.randf_range(.1, .9)) / count
		var span := length / count * rng.randf_range(.75, 1.35)
		var near := width * rng.randf_range(.03, .09)
		var far := width * rng.randf_range(.22, .40)
		var lift := width * rng.randf_range(.03, .08)
		var outline := PackedVector3Array([
			Vector3(side * near, .012 + lift, along - span * .5),
			Vector3(side * far, .012, along - span * rng.randf_range(.3, .6)),
			Vector3(side * far * rng.randf_range(.9, 1.15), .012, along + span * rng.randf_range(.3, .6)),
			Vector3(side * near * rng.randf_range(.8, 1.4), .012 + lift * rng.randf_range(.6, 1.1), along + span * .5)])
		slab(tool, rng, outline, width * rng.randf_range(.03, .05))
	for index in int(length * 4.):
		var size := width * rng.randf_range(.018, .055)
		var placement := Transform3D(Basis(Vector3(rng.randf() - .5, 1., rng.randf() - .5).normalized(), rng.randf() * TAU).scaled(Vector3.ONE * size), Vector3(rng.randfn(0., width * .10), size * .2, rng.randf_range(-.5, .5) * length))
		boulder(tool, rng, placement, rng.randf_range(.85, 1.45))
	return tool.commit()
