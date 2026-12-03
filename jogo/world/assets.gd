extends RefCounted

const SCENERY := "res://assets/cenario/templo.glb"
const HERO := "res://assets/personagens/heroi.glb"
const BOSS := "res://assets/personagens/chefe.glb"
const MARKERS := "res://assets/cenario/marcadores.json"
const PROPS := "res://assets/props/"

static var fingerprints := {}

static func source_md5(path: String) -> String:
	if FileAccess.file_exists(path):
		return FileAccess.get_md5(path)
	if fingerprints.is_empty() and FileAccess.file_exists("res://render/fontes-web.json"):
		fingerprints = JSON.parse_string(FileAccess.get_file_as_string("res://render/fontes-web.json"))
	return fingerprints.get(path, "")

static func instantiate(path: String) -> Node3D:
	if ResourceLoader.exists(path, "PackedScene"):
		var packed := ResourceLoader.load(path, "PackedScene") as PackedScene
		if packed != null:
			var node := packed.instantiate()
			if node is Node3D:
				return node
			node.free()
	if not FileAccess.file_exists(path):
		return null
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(ProjectSettings.globalize_path(path), state) != OK:
		return null
	var scene := doc.generate_scene(state)
	return scene as Node3D

static func marker_data() -> Dictionary:
	if not FileAccess.file_exists(MARKERS):
		return {}
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(MARKERS))
	if data is Dictionary:
		return data.get("markers", data)
	return {}

static func vector(value: Variant, default := Vector3.ZERO) -> Vector3:
	if value is Dictionary:
		if value.has_all(["x", "y", "z"]):
			return Vector3(value.x, value.y, value.z)
		return vector(value.get("position", value.get("pos", value.get("origin", value.get("translation")))), default)
	if value is Array and value.size() == 3:
		return Vector3(float(value[0]), float(value[1]), float(value[2]))
	return default

static func yaw(value: Variant, default: float) -> float:
	if value is Dictionary:
		if value.has("yaw_deg"):
			return deg_to_rad(float(value.yaw_deg))
		if value.has("yaw"):
			return float(value.yaw)
		if value.has("rotation_y"):
			return float(value.rotation_y)
	return default

static func ground_collisions(node: Node3D) -> bool:
	var found := not node.find_children("*", "StaticBody3D", true, false).is_empty()
	for mesh: Node in node.find_children("*", "MeshInstance3D", true, false):
		var lower := String(mesh.name).to_lower()
		if lower.ends_with("colonly") or lower.ends_with("_colonly"):
			if mesh.find_children("*", "StaticBody3D", false, false).is_empty():
				mesh.create_trimesh_collision()
			mesh.hide()
			found = true
	return found
