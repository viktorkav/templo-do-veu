extends Node3D

const Assets := preload("res://world/assets.gd")
const Masonry := preload("res://world/masonry.gd")

var markers := {}
var spawn := Masonry.STAIR_START + Vector3(0.0, 0.12, -1.1)
var threshold := Vector3(0.0, 0.03, 20.5)
var arena := Vector3.ZERO
var guardian_spawn := Vector3(0.0, 0.05, -7.8)
var guardian_yaw := -1.65
var fires: Array = []
var scenery_is_fallback := true
var scenery: Node3D
var placed_sockets := {}
var prop_supports := {}

func build(force_fallback := false) -> void:
	if not OS.has_feature("web") and RenderingServer.get_current_rendering_method() != "gl_compatibility" and not force_fallback and DisplayServer.get_name() != "headless" and "--texturas-originais" not in OS.get_cmdline_user_args():
		preload("res://render/texture_cache.gd").prepare()
	markers = {} if force_fallback else Assets.marker_data()
	spawn = position_of(["spawn", "spawn_heroi", "hero_spawn"], spawn)
	threshold = position_of(["soleira", "threshold", "arena_threshold"], threshold)
	arena = position_of(["centro_arena", "arena_center", "arena", "centro"], arena)
	var boss_marker: Variant = value_of(["pose_inicial_chefe", "boss_spawn", "chefe", "guardian_spawn", "boss_start"])
	guardian_spawn = Assets.vector(boss_marker, guardian_spawn)
	guardian_yaw = Assets.yaw(boss_marker, guardian_yaw)
	if absf(guardian_spawn.y-arena.y)<.10: guardian_spawn.y = arena.y
	scenery = null if force_fallback else Assets.instantiate(Assets.SCENERY)
	scenery_is_fallback = scenery == null
	if scenery_is_fallback:
		Masonry.ground_geometry(self, true)
	else:
		add_child(scenery)
		if DisplayServer.get_name() != "headless" and not OS.has_feature("web"):
			install_occluders()
		if not Assets.ground_collisions(scenery):
			Masonry.ground_geometry(self, false)
	var fire_markers: Variant = value_of(["fogos", "fires", "braseiros"])
	fires = fire_markers if fire_markers is Array else fallback_fires()
	if not force_fallback:
		place_props()
		install_leg_barriers.call_deferred()

func install_occluders() -> void:
	# Use only the solid central shaft, leaving the aisle between the buttresses open.
	for pillar: MeshInstance3D in scenery.find_children("Pilar_*","MeshInstance3D",true,false):
		var bounds:=pillar.get_aabb()
		if bounds.size.y<12.: continue
		var shape:=BoxOccluder3D.new()
		var span:=minf(bounds.size.x,bounds.size.z)*.25
		shape.size=Vector3(span,bounds.size.y*.62,span)
		var occ:=OccluderInstance3D.new()
		occ.occluder=shape
		pillar.add_child(occ)
		occ.position=Vector3(bounds.get_center().x,bounds.position.y+bounds.size.y*.48,bounds.get_center().z)

func install_leg_barriers() -> void:
	var actor := get_parent().get_node_or_null("Guardiao") as CharacterBody3D
	if actor == null or actor.visual == null or actor.visual.skeleton == null: return
	var barriers := preload("res://world/leg_barriers.gd").new()
	barriers.name = "ColisaoDasPernas"
	actor.add_child(barriers)
	barriers.bind(actor)

func value_of(names: Array) -> Variant:
	for key: String in names:
		if markers.has(key):
			return markers[key]
	return null

func position_of(names: Array, default: Vector3) -> Vector3:
	return Assets.vector(value_of(names), default)

func crossed(previous: Vector3, current: Vector3) -> bool:
	var inward := arena - threshold
	inward.y = 0.0
	inward = inward.normalized()
	return (previous - threshold).dot(inward) <= 0.0 and (current - threshold).dot(inward) > 0.0

func retry_position() -> Vector3:
	var outward := threshold - arena
	outward.y = 0.0
	return threshold + outward.normalized() * 1.7 + Vector3.UP * 0.10

func fallback_fires() -> Array:
	var result: Array = []
	for side: int in [-1, 1]:
		for z: float in [89.0, 75.0, 59.0, 43.0, 27.0]:
			result.append({"position": [3.40 * side, 0.86, z], "radius": 7.0})
		for i in 5:
			var angle := 0.31 + i * 0.60
			result.append({"position": [sin(angle) * 21.0 * side, 1.24, cos(angle) * 21.0], "radius": 8.0})
		for z: float in [100.0, 113.0, 121.5]:
			var height := lerpf(Masonry.STAIR_END.y, Masonry.STAIR_START.y, (z - Masonry.STAIR_END.z) / (Masonry.STAIR_START.z - Masonry.STAIR_END.z))
			result.append({"position": [1.92 * side, height + 1.19, z], "radius": 4.0, "small": true})
	return result

func place_props() -> void:
	var placements: Variant = value_of(["props", "prop_placements", "pecas"])
	if not placements is Array:
		placements = discover_props()
	var templates: Dictionary = {}
	var studies := Assets.instantiate("res://render/estudos.glb")
	for marker: Variant in placements:
		if not marker is Dictionary:
			continue
		var file := String(marker.get("asset", marker.get("name", marker.get("type", "")))).get_file()
		if file.is_empty():
			continue
		if not file.ends_with(".glb"):
			file += ".glb"
		if not templates.has(file):
			templates[file] = Assets.instantiate(Assets.PROPS + file)
			if templates[file] != null:
				if file == "velas.glb":
					preload("res://render/votives.gd").prepare(templates[file])
				if file == "estalagmites.glb":
					var limestone_meshes: Array = templates[file].find_children("*","MeshInstance3D",true,false)
					if templates[file] is MeshInstance3D: limestone_meshes.append(templates[file])
					for piece: MeshInstance3D in limestone_meshes:
						for slot in piece.mesh.get_surface_count():
							var material := piece.get_active_material(slot) as BaseMaterial3D
							if material:
								var limestone := material.duplicate() as BaseMaterial3D
								limestone.metallic = 0.
								limestone.metallic_specular = .18
								limestone.roughness = 1.
								piece.set_surface_override_material(slot,limestone)
				if file == "estandarte.glb":
					preload("res://render/surfaces.gd").tone_banner(templates[file])
				preload("res://render/prop_lods.gd").prepare(file,templates[file])
				if file == "braseiro.glb":
					# The iron bowl takes the light of the nave, never that of the flame sitting
					# inside it: the fire lights leave this layer out (render/stage_render.gd).
					var bowls: Array = templates[file].find_children("*","MeshInstance3D",true,false)
					if templates[file] is MeshInstance3D: bowls.append(templates[file])
					for bowl: MeshInstance3D in bowls:
						if bowl.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
							bowl.layers = 128
			if templates[file] == null and studies != null:
				var study := studies.find_child(file.get_basename(), true, false) as MeshInstance3D
				if study != null:
					templates[file] = study.duplicate()
					templates[file].set_meta("estudo", file.get_basename())
		var replace_name := String(marker.get("encaixe", ""))
		if not replace_name.is_empty():
			prop_supports[replace_name] = Assets.vector(marker).y
		var template: Node3D = templates[file]
		if template == null:
			continue
		if not replace_name.is_empty():
			placed_sockets[replace_name] = true
		if scenery != null and not replace_name.is_empty():
			var placeholder := scenery.find_child(replace_name, true, false) as Node3D
			if placeholder != null:
				placeholder.hide()
		var instance := template.duplicate() as Node3D
		# A freshly delivered GLB may be loaded before the editor converts its collision-only nodes.
		for mesh: MeshInstance3D in instance.find_children("*", "MeshInstance3D", true, false):
			if String(mesh.name).to_lower().ends_with("colonly"):
				mesh.hide()
		instance.position = Assets.vector(marker)
		instance.rotation.y = Assets.yaw(marker, 0.0)
		if file in ["estandarte.glb","urnas.glb"] or file.begins_with("adorador_"):
			var seed_angle := sin(instance.position.dot(Vector3(.86,0.,2.4)))
			instance.rotate_y(seed_angle * (.23 if file == "urnas.glb" else .13))
			instance.scale *= Vector3.ONE * (1. + seed_angle * .055)
		if replace_name == "PECA_estandarte_05":
			# One banner of the six came down long ago and lies face up along the kerb.
			instance.rotation = Vector3(deg_to_rad(-91.5), .25, 0.)
			instance.position += Vector3(-.3, .06, -.2)
		if file == "estatua_construtor.glb":
			instance.position.y -= 0.14
		var size: Variant = marker.get("scale", 1.0)
		instance.scale *= Vector3.ONE * float(size) if size is float or size is int else Assets.vector(size, Vector3.ONE)
		add_child(instance)
	if studies != null:
		studies.free()
	for template: Node3D in templates.values():
		if template != null:
			template.free()

func discover_props() -> Array[Dictionary]:
	var catalog: Array[Dictionary] = []
	var entry := threshold - arena
	entry.y = 0.0
	var outward := entry.normalized()
	var across := outward.cross(Vector3.UP)
	var causeway := spawn - threshold
	causeway.y = 0.0
	var directory := DirAccess.open(Assets.PROPS)
	if directory == null:
		return catalog
	for asset: String in directory.get_files():
		var label := asset.to_lower()
		if not label.ends_with(".glb") or "espada" in label or "sword" in label:
			continue
		var placements: Array[Vector2] = []
		var elevation := -0.13
		if "adorador" in label or "kneel" in label or "estatua" in label or "estátua" in label:
			placements = [Vector2(0.29, 2.71), Vector2(0.44, -2.74), Vector2(0.59, 2.71), Vector2(0.74, -2.74)]
		elif "incens" in label or "thurible" in label:
			placements = [Vector2(0.34, 3.60), Vector2(0.60, -3.58), Vector2(0.70, 3.64)]
			elevation = 4.60
		elif "estand" in label or "banner" in label:
			placements = [Vector2(0.19, -3.51), Vector2(0.36, 3.51), Vector2(0.50, -3.51)]
		elif "oferend" in label or "offering" in label or "vaso" in label:
			placements = [Vector2(0.14, 3.07), Vector2(0.37, -3.11), Vector2(0.55, 3.1)]
		elif "braseir" in label or "brazier" in label:
			for fire: Variant in fires:
				if fire is Dictionary and fire.get("small", false):
					continue
				var anchor := Assets.vector(fire) - Vector3.UP * 0.78
				catalog.append({"asset": asset, "position": [anchor.x, anchor.y, anchor.z]})
		for slot: Vector2 in placements:
			var point := threshold + causeway * slot.x + across * slot.y
			var facing := atan2(-across.x, -across.z) + (PI if slot.y < 0.0 else 0.0)
			catalog.append({"asset": asset, "position": [point.x, arena.y + elevation, point.z], "yaw": facing})
	return catalog

func fire_support(settings: Dictionary, point: Vector3) -> float:
	var socket := String(settings.get("nome", ""))
	if placed_sockets.has(socket):
		return INF
	if prop_supports.has(socket):
		return float(prop_supports[socket])
	return point.y - (0.57 if settings.get("small", false) else 0.85)
