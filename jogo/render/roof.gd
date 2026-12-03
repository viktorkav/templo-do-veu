extends RefCounted

static func open(architecture: Node3D, signature: String) -> void:
	if not FileAccess.file_exists("res://render/texturas/aberturas.json"):
		return
	# An aperture changes a whole span. Retain the newer architect's supports when
	# any adjacent geometry has been re-exported. The bake uses this same contract.
	var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://render/texturas/aberturas.json"))
	if manifest.get("source_md5","") != signature: return
	var library := preload("res://world/assets.gd").instantiate("res://render/texturas/aberturas.glb")
	if library == null: return
	for key: String in manifest.nodes:
		var original := architecture.find_child(key,true,false) as MeshInstance3D
		var aperture := library.find_child("Abertura__"+key,true,false) as MeshInstance3D
		if original==null or aperture==null: continue
		var slots := {}
		for i in original.mesh.get_surface_count():
			var source := original.get_active_material(i)
			if source!=null: slots[source.resource_name]=source
		for i in aperture.mesh.get_surface_count():
			var slot := aperture.mesh.surface_get_material(i)
			if slot!=null and slots.has(slot.resource_name):
				aperture.mesh.surface_set_material(i,slots[slot.resource_name])
		original.mesh=aperture.mesh
	library.free()

static func frame(markers: Dictionary) -> void:
	var poses: Variant=markers.get("poses_critico")
	if not poses is Array or poses.size()<5: return
	# A shift lens lets the top of the vault enter the image while the camera
	# stays nearly level. Both witnesses remain on their authored stretch of nave.
	for index in 2:
		var pose: Dictionary = poses[index]
		if not pose.has_all(["position","target","hero"]): continue
		var eye := preload("res://world/assets.gd").vector(pose.position)
		var floor_height := preload("res://world/assets.gd").vector(pose.hero).y
		eye += Vector3(.44,0.,-3.7) if index==0 else Vector3(.04,0.,6.2)
		eye.y = floor_height + 1.31
		var axis := Vector3(-.119,0.,-1.).normalized()
		var hero := eye + axis*5.85 - axis.cross(Vector3.UP)*1.0
		var aim := eye + (axis*cos(.30)+Vector3.UP*sin(.30))*25.
		pose.position = [eye.x,eye.y,eye.z]
		pose.target = [aim.x,aim.y,aim.z]
		pose.hero = [hero.x,floor_height,hero.z]
		# The witnesses use the lens of the game camera: no shift, no stretched edges.
		pose.fov = 64.
	# Two arena witnesses share the Guardian's ground plane and the player camera height.
	for entry: Dictionary in poses:
		var anchor := preload("res://world/assets.gd").vector(entry.get("boss"))
		var label := String(entry.get("nome",""))
		if label not in ["04-arena","05-abobada"]: continue
		anchor.y = preload("res://world/assets.gd").vector(markers.get("centro_arena"),anchor).y
		entry["boss"] = [anchor.x,anchor.y,anchor.z]
		var standing := label == "05-abobada"
		var actor := anchor + (Vector3(2.4,0,7.0) if standing else Vector3(-3.7,0,5.7))
		var eye := anchor + (Vector3(5.2,1.75,15.4) if standing else Vector3(-6.4,1.70,13.6))
		var aim := anchor + Vector3(0,6.8 if standing else 5.6,0)
		entry["hero"] = [actor.x,anchor.y,actor.z]
		entry["position"] = [eye.x,eye.y,eye.z]
		entry["target"] = [aim.x,aim.y,aim.z]
		entry["hero_yaw"] = atan2(actor.x-anchor.x,actor.z-anchor.z)
		entry["boss_anim"] = "idle" if standing else "kneel_idle"
		entry["fov"] = 65. if standing else 63.
