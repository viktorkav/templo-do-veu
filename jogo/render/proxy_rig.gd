extends Node3D

const Masonry := preload("res://world/masonry.gd")
const Data := preload("res://combat/animation_data.gd")

var size_m := 1.8
var guardian := false
var hips: Node3D
var torso: Node3D
var head: Node3D
var shoulders: Array[Node3D] = []
var elbows: Array[Node3D] = []
var thighs: Array[Node3D] = []
var knees: Array[Node3D] = []
var feet: Array[Node3D] = []
var sword: Node3D
var dark: StandardMaterial3D
var armor: StandardMaterial3D
var bronze: StandardMaterial3D
var fabric: StandardMaterial3D
var cape: Node3D
var flask: Node3D

func build(is_guardian: bool) -> void:
	guardian = is_guardian
	size_m = 12.0 if guardian else 1.80
	dark = Masonry.material(Color("#292b35") if guardian else Color("#20212a"), 0.85)
	armor = Masonry.material(Color("#545966") if guardian else Color("#6c7789"), 0.56, 0.40)
	bronze = Masonry.material(Color("#806b4c") if guardian else Color("#826a53"), 0.66, 0.46)
	fabric = Masonry.material(Color("#3c3740") if guardian else Color("#663544"), 0.91)
	hips = pivot(self, Vector3(0.0, 0.486, 0.0))
	torso = pivot(hips, Vector3.ZERO)
	capsule(torso, 0.12, 0.31, Vector3(0.0, 0.153, 0.0), dark, Vector3(1.12, 1.0, 0.67))
	capsule(torso, 0.133, 0.225, Vector3(0.0, 0.242, -0.012), armor, Vector3(1.24, 0.86, 0.69))
	prism(torso, Vector3(0.231, 0.036, 0.146), Vector3(0.0, 0.002, 0.0), bronze)
	cape = pivot(torso, Vector3(0.0, 0.319, 0.077))
	prism(cape, Vector3(0.223, 0.38 if guardian else 0.32, 0.023), Vector3(0.0, -0.147, 0.041), fabric).rotation.x = -0.20
	head = pivot(torso, Vector3(0.0, 0.413, -0.009))
	capsule(head, 0.045 if guardian else 0.073, 0.104 if guardian else 0.168, Vector3.ZERO, armor)
	prism(head, Vector3(0.069 if guardian else 0.103, 0.016, 0.026), Vector3(0.0, 0.014, -0.048 if guardian else -0.068), dark)
	if guardian:
		prism(head, Vector3(0.115, 0.019, 0.103), Vector3(0.0, 0.045, 0.0), bronze)
		for side: int in [-1, 1]:
			var horn := taper(head, 0.021, 0.065, Vector3(side * 0.051, 0.066, 0.007), bronze)
			horn.rotation.z = -side * 0.36
		for arch in 3:
			var trim := prism(torso, Vector3(0.205 - arch * 0.033, 0.014, 0.022), Vector3(0.0, 0.145 + arch * 0.052, -0.102), bronze)
			trim.rotation.x = 0.10
	for side: int in [-1, 1]:
		var thigh := pivot(hips, Vector3(side * 0.095, -0.009, 0.0))
		thighs.append(thigh)
		capsule(thigh, 0.047 if guardian else 0.052, 0.245, Vector3(0.0, -0.116, 0.0), dark)
		var knee := pivot(thigh, Vector3(0.0, -0.23, 0.0))
		knees.append(knee)
		capsule(knee, 0.042 if guardian else 0.045, 0.234, Vector3(0.0, -0.111, 0.0), armor)
		prism(knee, Vector3(0.087, 0.065, 0.041), Vector3(0.0, -0.017, -0.032), bronze if guardian else armor)
		var foot := pivot(knee, Vector3(0.0, -0.205, -0.018))
		feet.append(foot)
		prism(foot, Vector3(0.091, 0.050, 0.14), Vector3(0.0, 0.0, -0.023), armor)
		var shoulder := pivot(torso, Vector3(side * 0.166, 0.287, 0.0))
		shoulders.append(shoulder)
		capsule(shoulder, 0.046, 0.212, Vector3(0.0, -0.092, 0.0), dark)
		capsule(shoulder, 0.078 if guardian and side > 0 else 0.055, 0.112, Vector3(side * 0.012, -0.020, 0.0), armor, Vector3(1.12, 0.76, 1.08))
		var elbow := pivot(shoulder, Vector3(0.0, -0.183, 0.0))
		elbows.append(elbow)
		capsule(elbow, 0.036, 0.184, Vector3(0.0, -0.088, 0.0), armor)
		capsule(elbow, 0.038, 0.082, Vector3(0.0, -0.175, 0.0), bronze)
	sword = pivot(elbows[1], Vector3(0.0, -0.17, -0.014))
	var blade := 0.50 if guardian else 1.05 / size_m
	prism(sword, Vector3(0.029, 0.13, 0.029), Vector3(0.0, -0.018, 0.0), dark)
	prism(sword, Vector3(0.15 if guardian else 0.108, 0.030, 0.038), Vector3(0.0, -0.048, 0.0), bronze)
	var metal := Masonry.material(Color("#738594") if guardian else Color("#a9b5c0"), 0.39, 0.65)
	prism(sword, Vector3(0.058 if guardian else 0.043, blade - 0.059, 0.019), Vector3(0.0, -blade * 0.50 - 0.019, 0.0), metal)
	var tip := taper(sword, 0.030 if guardian else 0.022, 0.090, Vector3(0.0, -blade - 0.020, 0.0), metal, 4)
	tip.rotation.z = PI
	if guardian:
		var engraving := Label3D.new()
		engraving.text = "V E D A"
		engraving.modulate = Color("#ad9268")
		engraving.outline_size = 0
		engraving.pixel_size = 0.010
		engraving.font_size = 31
		engraving.position = Vector3(0.0, -blade * 0.51, 0.011) * size_m
		engraving.rotation.z = PI * 0.5
		sword.add_child(engraving)
	else:
		flask = pivot(elbows[0], Vector3(0.0, -0.17, -0.041))
		var oxidized := Masonry.material(Color("#9d7b4b"), 0.47, 0.36)
		capsule(flask, 0.029, 0.091, Vector3.ZERO, oxidized)
		flask.hide()

func pivot(parent: Node3D, offset: Vector3) -> Node3D:
	var node := Node3D.new()
	node.position = offset * size_m
	parent.add_child(node)
	return node

func capsule(parent: Node3D, radius: float, height: float, offset: Vector3, surface: Material, shape := Vector3.ONE) -> MeshInstance3D:
	var form := CapsuleMesh.new()
	form.radius = radius * size_m
	form.height = maxf(radius * 2.0, height) * size_m
	form.radial_segments = 10
	form.rings = 3
	var item := Masonry.mesh(parent, form, surface, offset * size_m)
	item.scale = shape
	return item

func prism(parent: Node3D, dimensions: Vector3, offset: Vector3, surface: Material) -> MeshInstance3D:
	return Masonry.box(parent, dimensions * size_m, offset * size_m, surface)

func taper(parent: Node3D, radius: float, height: float, offset: Vector3, surface: Material, sides := 6) -> MeshInstance3D:
	return Masonry.column(parent, radius * size_m, height * size_m, offset * size_m, surface, sides, 0.0)

func foot_world(side: int) -> Vector3:
	return feet[0 if side < 0 else 1].global_position + Vector3.UP * 0.35

func pose(state: String, time: float, details: Dictionary) -> void:
	var t := fposmod(time, float(details.duration)) / float(details.duration) if details.get("loop", false) else Data.progress(time, 0.0, details.duration)
	for index in 2:
		var side := -1.0 if index == 0 else 1.0
		thighs[index].rotation = Vector3(0.0, 0.0, side * 0.042)
		knees[index].rotation = Vector3.ZERO
		feet[index].rotation = Vector3.ZERO
		shoulders[index].rotation = Vector3(0.09, 0.0, side * 0.12)
		elbows[index].rotation = Vector3(-0.21, 0.0, 0.0)
	hips.position.y = size_m * (0.486 + sin(time * 3.0) * 0.0032)
	hips.rotation = Vector3.ZERO
	torso.rotation = Vector3.ZERO
	head.rotation = Vector3.ZERO
	cape.rotation.x = sin(time * 2.7) * 0.05
	sword.rotation = Vector3(-0.29, 0.0, 0.10)
	if flask != null:
		flask.visible = state == "drink"
	match state:
		"walk", "run", "turn_l", "turn_r":
			gait(t, state == "run")
		"kneel_idle":
			kneel(1.0)
		"rise":
			kneel(1.0 - smoothstep(0.0, 1.0, t))
		"roll":
			var curl := sin(t * PI)
			hips.position.y *= 1.0 - curl * 0.67
			hips.rotation.x = -TAU * t
			thighs[0].rotation.x = -1.65 * curl
			thighs[1].rotation.x = -1.65 * curl
			knees[0].rotation.x = 1.9 * curl
			knees[1].rotation.x = 1.9 * curl
		"attack_1", "attack_2":
			hero_swing(state, time, details)
		"drink":
			shoulders[0].rotation.x = lerpf(0.04, -1.33, sin(t * PI))
			elbows[0].rotation.x = lerpf(-0.21, -1.69, sin(t * PI))
			head.rotation.x = -sin(t * PI) * 0.18
		"hit", "stagger":
			torso.rotation.x = -sin(t * PI) * 0.33
		"slam", "sweep", "leap":
			boss_attack(state, time, details)
		"phase2":
			var emphasis := sin(t * PI)
			kneel(emphasis * 0.42)
			shoulders[1].rotation.x = -emphasis * 1.45
			sword.rotation.x = emphasis * 1.2
		"death":
			var fall := smoothstep(0.25, 0.90, t)
			kneel(smoothstep(0.0, 0.32, t) * (1.0 - fall * 0.72))
			hips.position.y *= lerpf(1.0, 0.18, fall)
			hips.rotation.z = fall * -1.42
			hips.rotation.x = fall * 0.39
			sword.rotation.z = -fall * 1.45
			if guardian:
				sword.rotation.x = 0.32 + fall * 1.20
	if not guardian and state != "roll":
		cape.rotation.x += 0.08

func gait(phase: float, running: bool) -> void:
	var wave := sin(phase * TAU)
	var gait_strength := 0.84 if running else 0.53
	thighs[0].rotation.x = wave * gait_strength
	thighs[1].rotation.x = -wave * gait_strength
	knees[0].rotation.x = maxf(0.0, cos(phase * TAU)) * (1.1 if running else 0.67)
	knees[1].rotation.x = maxf(0.0, -cos(phase * TAU)) * (1.1 if running else 0.67)
	shoulders[0].rotation.x = -wave * gait_strength * 0.55
	shoulders[1].rotation.x = wave * gait_strength * 0.55
	hips.position.y += absf(wave) * size_m * 0.024
	torso.rotation.y = wave * 0.09
	cape.rotation.x += 0.28 if running else 0.10

func kneel(amount: float) -> void:
	hips.position.y -= size_m * 0.192 * amount
	torso.rotation.x = 0.13 * amount
	head.rotation.x = 0.19 * amount
	thighs[0].rotation.x = -1.19 * amount
	knees[0].rotation.x = 1.61 * amount
	thighs[1].rotation.x = 0.54 * amount
	knees[1].rotation.x = 1.63 * amount
	shoulders[1].rotation.x = -0.67 * amount
	elbows[1].rotation.x = -0.61 * amount
	sword.rotation.x = 1.20 * amount

func hero_swing(state: String, time: float, details: Dictionary) -> void:
	var window: Array = details.active
	var load_up := smoothstep(0.0, float(window[0]), time)
	var cut := smoothstep(float(window[0]) - 0.045, float(window[1]), time)
	var reset_pose := 1.0 - smoothstep(float(window[1]), float(details.duration), time)
	var side := 1.0 if state == "attack_1" else -1.0
	torso.rotation.y = (load_up * 0.86 - cut * 1.87) * side * reset_pose
	torso.rotation.x = cut * reset_pose * 0.26
	shoulders[1].rotation.x = (-load_up * 2.28 + cut * 1.05) * reset_pose
	shoulders[1].rotation.z = (0.14 + load_up * 0.83 - cut * 0.37) * reset_pose
	elbows[1].rotation.x = (-0.19 - load_up * 0.83 + cut * 0.72) * reset_pose
	sword.rotation.x = -0.29 - cut * 0.40 * reset_pose
	thighs[0].rotation.x = -0.36 * cut * reset_pose

func boss_attack(state: String, time: float, details: Dictionary) -> void:
	var window: Array = details.active
	var end: float = details.duration
	var windup := smoothstep(0.0, float(details.anticipation), time)
	var strike := smoothstep(float(window[0]) - 0.12, float(window[0]) + 0.09, time)
	var recovery := 1.0 - smoothstep(float(window[1]), end, time)
	match state:
		"slam":
			shoulders[0].rotation.x = (-3.11 * windup + 1.85 * strike) * recovery
			elbows[0].rotation.x = (-0.92 * windup + 0.81 * strike) * recovery
			torso.rotation.x = (-0.21 * windup + 1.06 * strike) * recovery
			hips.position.y -= size_m * 0.12 * strike * recovery
			thighs[0].rotation.x = -0.46 * strike * recovery
		"sweep":
			var arc := smoothstep(float(window[0]) - 0.05, float(window[1]), time)
			torso.rotation.y = (1.36 * windup - 2.70 * arc) * recovery
			torso.rotation.x = 0.16 * windup * recovery
			shoulders[1].rotation.x = -0.87 * windup * recovery
			shoulders[1].rotation.z = 1.16 * windup * recovery
			elbows[1].rotation.x = -0.48 * windup * recovery
			sword.rotation = Vector3(0.21, 0.0, 0.96 * windup * recovery)
			feet[0].rotation.y = -0.82 * windup * recovery
		"leap":
			var flight := Data.progress(time, details.anticipation, window[0])
			var crouch := windup * (1.0 - sin(flight * PI)) * recovery
			kneel(crouch * 0.66)
			shoulders[1].rotation.x = -sin(flight * PI) * 2.48
			shoulders[0].rotation.x = -sin(flight * PI) * 1.6
