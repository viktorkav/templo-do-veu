extends RefCounted

const HERO := {
	"idle": {"duration": 2.0, "loop": true},
	"walk": {"duration": 0.90, "loop": true, "speed": 4.2},
	"run": {"duration": 0.65, "loop": true, "speed": 7.4},
	"roll": {"duration": 0.62, "travel": 4.15, "iframes": [0.13, 0.45]},
	"attack_1": {"duration": 0.72, "anticipation": 0.24, "active": [0.24, 0.34], "recovery": 0.38, "reach": 2.40, "travel": 0.97, "damage": 50},
	"attack_2": {"duration": 0.85, "anticipation": 0.27, "active": [0.27, 0.40], "recovery": 0.45, "reach": 2.65, "travel": 1.15, "damage": 65},
	"hit": {"duration": 0.36},
	"death": {"duration": 1.42},
	"drink": {"duration": 1.13, "heal_at": 0.68},
}
const BOSS := {
	"kneel_idle": {"duration": 3.2, "loop": true},
	"rise": {"duration": 3.2},
	"idle": {"duration": 2.1, "loop": true},
	"walk": {"duration": 1.35, "loop": true, "speed": 3.25},
	"turn_l": {"duration": 0.52, "turn_degrees": 45.0},
	"turn_r": {"duration": 0.52, "turn_degrees": -45.0},
	"slam": {"duration": 2.75, "anticipation": 1.11, "active": [1.11, 1.58], "recovery": 1.17, "reach": 21.0, "width": 2.55, "damage": 58, "shape": "line"},
	"sweep": {"duration": 2.21, "anticipation": 0.97, "active": [0.97, 1.30], "recovery": 0.91, "reach": 9.2, "half_angle": 1.48, "damage": 42, "shape": "arc"},
	"leap": {"duration": 3.01, "anticipation": 0.77, "active": [1.50, 1.83], "recovery": 1.18, "reach": 8.5, "apex_height_m": 5.6, "damage": 64, "shape": "shockwave"},
	"stagger": {"duration": 0.65},
	"phase2": {"duration": 2.80},
	"death": {"duration": 3.65},
}

const HERO_CONFRONTATION := {
	"parry": {"duration": 0.52, "parry_window_s": [0.24, 0.40]},
	"block_hit": {"duration": 0.52},
	"knockdown": {"duration": 1.42},
	"getup": {"duration": 1.13},
	"kneel": {"duration": 1.45},
}
const BOSS_CONFRONTATION := {
	"parried": {"duration": 2.67},
	"posture_break": {"duration": 5.3},
	"threat": {"duration": 2.8},
	"prostrado": {"duration": 3.2},
}

const BOSS_OPTIONAL_CLIPS: Array[String] = ["posture_rise", "death_prostrado"]

static func load_move_set(path: String, defaults: Dictionary) -> Dictionary:
	return move_set(read_manifest(path), defaults)

static func read_manifest(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var json: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	return json if json is Dictionary else {}

static func move_set(json: Dictionary, defaults: Dictionary, optional: Array[String] = []) -> Dictionary:
	var result := defaults.duplicate(true)
	var animations: Variant = json.get("animations", json)
	if not animations is Dictionary:
		return result
	for state in optional:
		var clip: Variant = animations.get(state)
		if clip is Dictionary and float(clip.get("duration_s", clip.get("duration", 0.0))) > 0.0:
			result[state] = {}
	for state: String in result:
		var source: Variant = animations.get(state)
		if not source is Dictionary:
			continue
		var move: Dictionary = result[state]
		move.merge(source, true)
		if not source.has("travel"):
			move.erase("travel")
		if json.has("fps"):
			move["fps"] = json.fps
		for key: String in ["duration", "anticipation", "recovery", "speed", "reach"]:
			var alias: String = {"duration": "duration_s", "anticipation": "anticipation_s", "recovery": "recovery_s", "speed": "speed_m_s", "reach": "range_m"}[key]
			if source.has(alias):
				move[key] = source[alias]
		var reach: Variant = source.get("range", source.get("reach", source.get("alcance")))
		if reach is Dictionary:
			for field: String in ["width", "shape", "half_angle"]:
				if reach.has(field):
					move[field] = reach[field]
			move.reach = reach.get("distance", reach.get("length", reach.get("radius", reach.get("distance_m", reach.get("radius_m", move.get("reach", 0.0))))))
		elif reach is float or reach is int:
			move.reach = reach
		var window: Variant = source.get("active_window_s", source.get("active_window", source.get("active", null)))
		if window is Dictionary:
			window = [window.get("start", window.get("start_s", 0.0)), window.get("end", window.get("end_s", 0.0))]
		if source.has("active_start_s") and source.has("active_end_s"):
			window = [source.active_start_s, source.active_end_s]
		if window is Array and window.size() == 2:
			move.active = window
		if move.has("active"):
			if not source.has("anticipation") and not source.has("anticipation_s") and not move.has("anticipation"):
				move.anticipation = move.active[0]
			move.active[0] = maxf(0.0, float(move.active[0]))
			move.active[1] = maxf(float(move.active[0]), float(move.active[1]))
			if not source.has("duration") and not source.has("duration_s") and (source.has("recovery") or source.has("recovery_s")):
				move.duration = float(move.active[1]) + maxf(0.0, float(move.recovery))
			move.duration = maxf(float(move.duration), float(move.active[1]) + 0.01)
	return result

static func progress(at: float, start: float, finish: float) -> float:
	return clampf((at - start) / maxf(finish - start, 0.001), 0.0, 1.0)
