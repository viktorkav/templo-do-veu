extends RefCounted

const STAIR_START := Vector3(0.0, 13.5, 125.0)
const STAIR_END := Vector3(0.0, -0.16, 93.0)
const FLOOR_MASK := 1
const CENTER := Vector3.ZERO

static func material(color: Color, roughness := 0.95, metal := 0.0) -> StandardMaterial3D:
	var surface := StandardMaterial3D.new()
	surface.albedo_color = color
	surface.roughness = roughness
	surface.metallic = metal
	return surface

static func mesh(parent: Node, geometry: Mesh, surface: Material, at: Vector3) -> MeshInstance3D:
	var item := MeshInstance3D.new()
	item.mesh = geometry
	item.material_override = surface
	item.position = at
	parent.add_child(item)
	return item

static func box(parent: Node3D, size: Vector3, at: Vector3, surface: Material, solid := false) -> MeshInstance3D:
	var geometry := BoxMesh.new()
	geometry.size = size
	var item := mesh(parent, geometry, surface, at)
	if solid:
		var shape := BoxShape3D.new()
		shape.size = size
		collider(item, shape, Vector3.ZERO)
	return item

static func column(parent: Node3D, radius: float, height: float, at: Vector3, surface: Material, sides := 16, top := -1.0) -> MeshInstance3D:
	var geometry := CylinderMesh.new()
	geometry.top_radius = radius if top < 0.0 else top
	geometry.bottom_radius = radius
	geometry.height = height
	geometry.radial_segments = sides
	geometry.rings = 1
	return mesh(parent, geometry, surface, at)

static func collider(parent: Node3D, shape: Shape3D, local_origin: Vector3) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.collision_layer = FLOOR_MASK
	body.collision_mask = 0
	var child := CollisionShape3D.new()
	child.shape = shape
	body.position = local_origin
	body.add_child(child)
	parent.add_child(body)
	return body

static func ground_geometry(root: Node3D, visible_geometry: bool) -> void:
	var stone := material(Color("#34343d"))
	var alcove := material(Color("#181921"))
	var rim := material(Color("#494650"))
	var slope := Node3D.new()
	slope.position = (STAIR_START + STAIR_END) * 0.5
	var incline := STAIR_START - STAIR_END
	slope.rotation.x = -atan2(incline.y, incline.z)
	root.add_child(slope)
	var stair_width := 4.5
	var stair_span := incline.length()
	var stair_shape := BoxShape3D.new()
	stair_shape.size = Vector3(stair_width, 0.30, stair_span + 1.0)
	collider(slope, stair_shape, Vector3.DOWN * 0.15)
	var road := shape_box(Vector3(8.0, 0.9, 72.0))
	collider(root, road, Vector3(0.0, -0.61, 57.5))
	var platform := CylinderShape3D.new()
	platform.radius = 23.0
	platform.height = 1.10
	collider(root, platform, Vector3(0.0, -0.55, 0.0))
	# The half-height flange is the physical transition from the causeway.
	var entry := Node3D.new()
	entry.position = Vector3(0.0, -0.08, 23.1)
	entry.rotation.x = atan2(0.16, 2.5)
	root.add_child(entry)
	collider(entry, shape_box(Vector3(7.95, 0.26, 2.52)), Vector3.DOWN * 0.13)
	collider(root, shape_box(Vector3(80.0, 1.0, 170.0)), Vector3(0.0, -1.51, 9.0))
	for side: int in [-1, 1]:
		collider(slope, shape_box(Vector3(0.75, 4.8, stair_span)), Vector3(2.62 * side, 1.7, 0.0))
		collider(root, shape_box(Vector3(3.0, 70.0, 170.0)), Vector3(41.0 * side, 34.0, 9.0))
	collider(slope, shape_box(Vector3(5.0, 0.8, stair_span)), Vector3.UP * 3.20)
	collider(root, shape_box(Vector3(80.0, 70.0, 3.0)), Vector3(0.0, 34.0, -76.0))
	collider(root, shape_box(Vector3(7.0, 4.0, 1.3)), STAIR_START + Vector3(0.0, 2.0, 1.9))
	if not visible_geometry:
		return
	var steps := 57
	for index in steps:
		var step_at := STAIR_END.lerp(STAIR_START, (float(index) + 0.5) / steps)
		box(root, Vector3(stair_width, 0.32, 32.0 / steps + 0.02), step_at + Vector3.DOWN * 0.19, rim)
	for side: int in [-1, 1]:
		box(slope, Vector3(1.45, 4.8, stair_span), Vector3(2.93 * side, 1.7, 0.0), alcove)
		for index in 9:
			box(slope, Vector3(0.35, 3.6, 0.45), Vector3(2.30 * side, 1.40, (index - 4) * 3.8), stone)
		box(root, Vector3(5.4, 70.0, 170.0), Vector3(42.0 * side, 34.0, 9.0), alcove)
	box(slope, Vector3(6.0, 0.9, stair_span), Vector3.UP * 3.25, alcove)
	box(root, Vector3(7.0, 4.0, 1.28), STAIR_START + Vector3(0.0, 2.0, 1.9), alcove)
	box(root, Vector3(7.99, 0.70, 72.0), Vector3(0.0, -0.53, 57.5), stone)
	column(root, 22.99, 1.1, Vector3(0.0, -0.55, 0.0), stone, 128)
	box(root, Vector3(82.0, 69.0, 4.3), Vector3(0.0, 34.0, -76.0), alcove)
	box(root, Vector3(79.0, 1.40, 3.1), Vector3(0.0, 69.0, 65.0), stone)
	paving(root, stone, rim)
	pillars(root, stone, rim)
	idol(root, stone, rim)

static func shape_box(size: Vector3) -> BoxShape3D:
	var shape := BoxShape3D.new()
	shape.size = size
	return shape

static func paving(root: Node3D, stone: Material, rim: Material) -> void:
	var tiles: Array[Transform3D] = []
	for x in range(-10, 11):
		for z in range(-10, 11):
			var point := Vector3(x * 2.3 + (0.24 if posmod(z, 2) else -0.24), 0.015, z * 2.3)
			if point.length() <= 21.05:
				tiles.append(Transform3D(Basis.IDENTITY, point))
	var slab := BoxMesh.new()
	slab.size = Vector3(2.26, 0.07, 2.26)
	batch(root, slab, stone, tiles, true)
	var edges: Array[Transform3D] = []
	for index in 72:
		var angle := TAU * index / 72.0
		edges.append(Transform3D(Basis(Vector3.UP, angle), Vector3(sin(angle) * 22.28, 0.03, cos(angle) * 22.28)))
	var coping := BoxMesh.new()
	coping.size = Vector3(1.90, 0.09, 1.18)
	batch(root, coping, rim, edges, true)
	var road_tiles: Array[Transform3D] = []
	for z in 39:
		for x in 4:
			road_tiles.append(Transform3D(Basis.IDENTITY, Vector3((x - 1.5) * 1.95, -0.155, 22.9 + z * 1.82)))
	var road_slab := BoxMesh.new()
	road_slab.size = Vector3(1.89, 0.07, 1.78)
	batch(root, road_slab, stone, road_tiles, true)
	for side: int in [-1, 1]:
		box(root, Vector3(0.18, 0.23, 70.7), Vector3(3.88 * side, -0.06, 57.5), rim)

static func batch(root: Node3D, geometry: Mesh, surface: Material, transforms: Array[Transform3D], tint := false) -> void:
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_colors = tint
	multi.mesh = geometry
	multi.instance_count = transforms.size()
	var random := RandomNumberGenerator.new()
	random.seed = 895
	for index in transforms.size():
		multi.set_instance_transform(index, transforms[index])
		if tint:
			var shade := random.randf_range(0.72, 1.1)
			multi.set_instance_color(index, Color(shade, shade, shade))
	var instance := MultiMeshInstance3D.new()
	instance.multimesh = multi
	instance.material_override = surface
	root.add_child(instance)

static func pillars(root: Node3D, stone: Material, rim: Material) -> void:
	var shafts: Array[Transform3D] = []
	var collars: Array[Transform3D] = []
	var ribs: Array[Transform3D] = []
	var shaft := CylinderMesh.new()
	shaft.top_radius = 2.25
	shaft.bottom_radius = 2.50
	shaft.height = 45.0
	shaft.radial_segments = 16
	shaft.rings = 1
	var collar := CylinderMesh.new()
	collar.top_radius = 2.65
	collar.bottom_radius = 2.8
	collar.height = 1.2
	collar.radial_segments = 12
	collar.rings = 1
	var rib := BoxMesh.new()
	rib.size = Vector3(1.0, 2.7, 1.9)
	for side: int in [-1, 1]:
		for index in 10:
			var z := 85.0 - index * 16.0
			var x := 14.3 * side if z > 25.0 else 28.0 * side
			shafts.append(Transform3D(Basis.IDENTITY, Vector3(x, 21.9, z)))
			for y: float in [0.0, 1.08, 40.8, 43.8, 44.8]:
				collars.append(Transform3D(Basis.IDENTITY, Vector3(x, y, z)))
			var shape := CylinderShape3D.new()
			shape.radius = 2.62
			shape.height = 46.0
			collider(root, shape, Vector3(x, 22.0, z))
			for rung in 8:
				var from_angle := float(rung) * PI / 16.0
				var to_angle := float(rung + 1) * PI / 16.0
				var from := Vector3(cos(from_angle) * x, 44.0 + sin(from_angle) * 22.0, z)
				var to := Vector3(cos(to_angle) * x, 44.0 + sin(to_angle) * 22.0, z)
				var tangent := to - from
				var roll := atan2(tangent.y, tangent.x)
				var orientation := Basis(Vector3.BACK, roll).scaled_local(Vector3(tangent.length() * 1.1, 1.0, 1.0))
				ribs.append(Transform3D(orientation, (from + to) * 0.5))
	batch(root, shaft, stone, shafts)
	batch(root, collar, rim, collars)
	batch(root, rib, stone, ribs)

static func idol(root: Node3D, stone: Material, rim: Material) -> void:
	var deep := material(Color("#24242c"))
	box(root, Vector3(37.0, 4.5, 22.0), Vector3(0.0, 1.55, -56.0), deep, true)
	box(root, Vector3(30.0, 5.5, 18.0), Vector3(0.0, 5.1, -56.0), rim)
	box(root, Vector3(23.0, 21.4, 14.4), Vector3(0.0, 17.1, -58.0), stone)
	box(root, Vector3(15.0, 9.2, 10.0), Vector3(0.0, 30.5, -54.0), stone)
	var head := column(root, 4.9, 7.2, Vector3(0.0, 37.0, -53.0), rim, 8, 3.6)
	head.rotation.z = 0.12
	var halo := TorusMesh.new()
	halo.inner_radius = 6.0
	halo.outer_radius = 6.6
	halo.rings = 40
	halo.ring_segments = 10
	var crown := mesh(root, halo, rim, Vector3(0.0, 38.0, -59.0))
	crown.rotation.x = PI * 0.5
	for side: int in [-1, 1]:
		var arm := box(root, Vector3(6.0, 23.0, 8.0), Vector3(14.0 * side, 19.0, -54.0), stone)
		arm.rotation.z = -side * 0.36
		var palm := box(root, Vector3(6.4, 5.0, 7.2), Vector3(18.0 * side, 29.4, -50.4), rim)
		palm.rotation.z = side * 0.37
		for band in 4:
			var wing := box(root, Vector3(4.0, 29.0, 5.1), Vector3((15.2 + band * 4.1) * side, 24.5 - band * 2.3, -64.0), deep)
			wing.rotation.z = -side * (0.49 + band * 0.13)
