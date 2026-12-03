extends RefCounted

const Assets := preload("res://world/assets.gd")
const FALLBACK := [
	{"camera": [0.91, 15.27, 125.68], "target": [-0.43, 9.28, 114.1], "hero": [-0.42, 12.23, 121.8], "hero_anim": "walk", "hero_time": 0.09, "fov": 70.0},
	{"camera": [0.78, 1.95, 91.1], "target": [-0.9, 10.5, 15.0], "hero": [0.33, -0.12, 88.25], "hero_anim": "idle", "fov": 70.0},
	{"camera": [-5.35, 3.14, 66.5], "target": [0.1, 8.2, 8.0], "hero": [-1.4, -0.12, 57.4], "hero_anim": "walk", "hero_time": 0.14, "fov": 63.0},
	{"camera": [-7.7, 3.15, 23.4], "target": [0.25, 7.2, -13.1], "hero": [-2.9, 0.0, 15.5], "boss_anim": "kneel_idle", "boss_yaw": -1.6, "fov": 67.0},
	{"camera": [7.9, 3.8, 5.6], "target": [-0.3, 5.6, -8.3], "hero": [2.6, 0.0, -2.8], "hero_anim": "attack_1", "hero_time": 0.28, "hero_yaw": 0.63, "boss_anim": "slam", "boss_time": 0.99, "boss_yaw": 2.82, "fov": 73.0},
	{"camera": [-11.2, 4.1, 4.0], "target": [1.9, 6.95, -9.6], "hero": [-3.32, 0.0, -6.5], "hero_anim": "roll", "hero_time": 0.31, "hero_yaw": 1.4, "boss": [3.7, 3.2, -9.2], "boss_anim": "leap", "boss_time": 1.13, "boss_yaw": 2.09, "fov": 73.0},
]

# --poses-de=arquivo.json replaces the six witnesses with a study list (same keys).
static func study() -> Array:
	var path := preload("res://render/quality.gd").option("--poses-de=", "")
	if path.is_empty(): return []
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	return data if data is Array else []

static func count(_game: Node) -> int:
	var extra := study()
	return FALLBACK.size() if extra.is_empty() else extra.size()

static func apply(game: Node, index: int) -> void:
	var stage: Node3D = game.stage
	var extra := study()
	var config: Dictionary = FALLBACK[mini(index, FALLBACK.size()-1)].duplicate(true)
	if not extra.is_empty():
		config = {"hero_anim": "idle", "boss_anim": "idle", "fov": 60.0}
	var markers: Variant = extra if not extra.is_empty() else stage.value_of(["poses_critico", "poses", "critic_poses", "cameras"])
	if markers is Dictionary:
		markers = markers.values()
	if markers is Array and index < markers.size() and markers[index] is Dictionary:
		var override: Dictionary = markers[index]
		config.merge(override, true)
		for canonical: String in ["camera", "target", "hero", "boss"]:
			var aliases: Dictionary = {"camera": ["position", "pos"], "target": ["look_at", "alvo"], "hero": ["heroi", "hero_position"], "boss": ["chefe", "boss_position"]}
			for key: String in aliases[canonical]:
				if override.has(key):
					config[canonical] = override[key]
					break
	var hero: CharacterBody3D = game.hero
	var boss: CharacterBody3D = game.guardian
	hero.global_position = Assets.vector(config.hero, hero.global_position)
	hero.rotation.y = float(config.get("hero_yaw", 0.0))
	var hero_state: String = config.get("hero_anim", "idle")
	if hero.moves.has(hero_state):
		hero.visual.seek(hero_state, float(config.get("hero_time", 0.0)), hero.moves[hero_state])
	boss.global_position = Assets.vector(config.get("boss"), stage.guardian_spawn)
	boss.rotation.y = float(config.get("boss_yaw", stage.guardian_yaw))
	var boss_state: String = config.get("boss_anim", "kneel_idle")
	if boss.moves.has(boss_state):
		boss.visual.seek(boss_state, float(config.get("boss_time", 0.0)), boss.moves[boss_state])
	var camera: Camera3D = game.camera
	camera.global_position = Assets.vector(config.camera)
	var angle := float(config.get("fov", 64.0))
	if config.has("lens_shift"):
		var height := 2.0 * camera.near * tan(deg_to_rad(angle * 0.5))
		camera.set_frustum(height, Vector2(0, camera.near * float(config.lens_shift)), camera.near, camera.far)
	else:
		camera.set_perspective(angle, camera.near, camera.far)
	var target := Assets.vector(config.target, camera.global_position + Vector3.FORWARD)
	if not target.is_equal_approx(camera.global_position):
		camera.look_at(target, Vector3.UP if absf((target - camera.global_position).normalized().y) < 0.98 else Vector3.FORWARD)
	game.effects.reset_effects()
	game.effects.sample_reflections(camera.global_position)
	if boss_state == "leap" and float(config.get("boss_time", 0.0)) >= float(boss.moves.leap.anticipation):
		var landing := Assets.vector(config.get("landing"), Vector3(boss.global_position.x, stage.arena.y, boss.global_position.z))
		game.effects.event(&"landing_mark", landing, Vector3.FORWARD, float(boss.moves.leap.reach))
