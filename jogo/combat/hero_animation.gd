extends RefCounted
## Samples each live clip at its own clock. The outgoing clips keep their
## weights when a new transition interrupts a blend.

var tree: AnimationTree
var branches := {}
var clips := {}
var current := ""
var blend_elapsed := 0.0
var blend_duration := 0.0
var sync_gaits := false
var roll_exit: Dictionary = {}
var roll_exit_elapsed := 0.0
var roll_exit_duration := 0.0

func build(player: AnimationPlayer, names: Dictionary, moves: Dictionary) -> void:
	var graph := AnimationNodeBlendTree.new()
	var previous := &""
	for state: String in names:
		if not moves.has(state):
			continue
		var animation := AnimationNodeAnimation.new()
		animation.animation = names[state]
		var seek_id := StringName(state + "_time")
		graph.add_node(state, animation)
		graph.add_node(seek_id, AnimationNodeTimeSeek.new())
		graph.connect_node(seek_id, 0, state)
		var branch := {"seek": "parameters/%s/seek_request" % seek_id,
			"length": player.get_animation(names[state]).length}
		if previous != &"":
			var blend_id := StringName(state + "_blend")
			graph.add_node(blend_id, AnimationNodeBlend2.new())
			graph.connect_node(blend_id, 0, previous)
			graph.connect_node(blend_id, 1, seek_id)
			branch["blend"] = "parameters/%s/blend_amount" % blend_id
			previous = blend_id
		else:
			previous = seek_id
		branches[state] = branch
	graph.connect_node(&"output", 0, previous)
	tree = AnimationTree.new()
	tree.tree_root = graph
	tree.anim_player = NodePath("../" + String(player.name))
	tree.root_node = player.root_node
	tree.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	player.get_parent().add_child(tree)
	player.stop(true)
	player.active = false
	tree.active = true

func play(state: String, data: Dictionary, at: float, blend: float, synchronize: bool,
		roll_blend := 0.0) -> void:
	if roll_blend > 0.0:
		if current == "roll":
			roll_exit = clips.get(current, {}).duplicate()
			roll_exit_elapsed = 0.0
		if not roll_exit.is_empty() and roll_exit_elapsed == 0.0:
			# Input can select a gait immediately after the provisional idle.
			roll_exit_duration = roll_blend
	elif blend <= 0.0 or state == "roll":
		roll_exit.clear()
	if blend <= 0.0:
		clips.clear()
	if data.has("active") and clips.has(current) and clips[current].data.has("chain_cut_s"):
		# The second cut starts in the outgoing pose, before the solo recovery.
		clips[current].held = true
	for sample: Dictionary in clips.values():
		sample.initial = sample.weight
	var weight: float = clips.get(state, {}).get("weight", 0.0)
	clips[state] = {"data": data, "at": at, "weight": weight, "initial": weight}
	current = state
	blend_elapsed = 0.0
	blend_duration = blend
	sync_gaits = synchronize
	update_weights()

func update_weights() -> void:
	var mix := 1.0 if blend_duration <= 0.0 else minf(blend_elapsed / blend_duration, 1.0)
	for state: String in clips.keys():
		var sample: Dictionary = clips[state]
		sample.weight = lerpf(sample.initial, 1.0 if state == current else 0.0, mix)
		if state != current and is_zero_approx(sample.weight):
			clips.erase(state)

func position() -> float:
	return clips.get(current, {}).get("at", 0.0)

func advance(delta: float) -> float:
	# Use the midpoint of the physics step for travel, and the end for pose.
	blend_elapsed += delta * 0.5
	update_weights()
	var cycle_weight := 0.0
	var weighted_period := 0.0
	if sync_gaits:
		for sample: Dictionary in clips.values():
			if sample.data.has("cycle_duration_s") and sample.data.get("speed", 0.0) > 0.0:
				cycle_weight += sample.weight
				weighted_period += sample.weight * float(sample.data.cycle_duration_s)
	var gait_speed := 0.0
	for sample: Dictionary in clips.values():
		var data: Dictionary = sample.data
		var speed: float = data.get("speed", 0.0)
		var period: float = data.get("cycle_duration_s", data.duration)
		var rate := 1.0
		if cycle_weight > 0.0 and data.has("cycle_duration_s") and speed > 0.0:
			rate = period * cycle_weight / weighted_period
		if not sample.get("held", false):
			sample.at += delta * rate
			sample.at = fposmod(sample.at, period) if data.get("loop", false) else minf(sample.at, period)
		gait_speed += speed * rate * float(sample.weight)
	blend_elapsed += delta * 0.5
	update_weights()
	if not roll_exit.is_empty():
		roll_exit_elapsed += delta
		if roll_exit_elapsed >= roll_exit_duration and not clips.has("roll"):
			roll_exit.clear()
	return gait_speed

func draw() -> void:
	# Extend the roll pose independently of the weights used for travel.
	var roll_weight := 0.0
	var other_scale := 1.0
	if not roll_exit.is_empty():
		roll_weight = float(roll_exit.weight) * (1.0 - minf(roll_exit_elapsed / roll_exit_duration, 1.0))
		var other_weight := 1.0 - float(clips.get("roll", {}).get("weight", 0.0))
		if other_weight > 0.0:
			other_scale = (1.0 - roll_weight) / other_weight
	var accumulated := 0.0
	for state: String in branches:
		var branch: Dictionary = branches[state]
		var sample: Dictionary = clips.get(state, {})
		var weight: float = float(sample.get("weight", 0.0)) * other_scale
		if state == "roll" and not roll_exit.is_empty():
			sample = roll_exit
			weight = roll_weight
		accumulated += weight
		if branch.has("blend"):
			var factor := weight / accumulated if accumulated > 0.0 else 0.0
			if branch.get("factor", -1.0) != factor:
				tree.set(branch.blend, factor)
				branch.factor = factor
		if weight > 0.0:
			var data: Dictionary = sample.data
			var period: float = data.get("cycle_duration_s", data.duration)
			tree.set(branch.seek, float(sample.at) * float(branch.length) / period)
	tree.advance(0.0)
