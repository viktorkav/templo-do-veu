extends SceneTree

func _initialize() -> void:
	bake.call_deferred()

func bake() -> void:
	var game := load("res://Templo.tscn").instantiate() as Node
	root.add_child(game)
	await process_frame
	game.set_physics_process(false)
	var volume := preload("res://render/water_probes.gd")
	var texture := volume.capture(game.view,game.effects.grading)
	var result := ResourceSaver.save(texture,"res://render/texturas/reflexos.res",ResourceSaver.FLAG_COMPRESS)
	print("Reflexos: ",texture.get_layers()," faces de ",texture.get_width()," pixels. ",error_string(result))
	quit(0 if result == OK else 1)
