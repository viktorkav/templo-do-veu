extends "res://templo.gd"

# The same shoulder shot follows the fight through the final sword contact.
func update_camera(delta: float, stick: Vector2) -> void:
	if (locked or guardian.state in ["rise", "death"]) and guardian.has_rig():
		camera.duel(delta, hero, guardian)
	else:
		super.update_camera(delta, stick)


func _ready() -> void:
	super._ready()
	if guardian.visual.skeleton!=null:
		camera.silhouette.prepare(guardian.visual)
