extends Node3D
## Sombra de contato do Guardião e do herói: manchas que multiplicam a cor do
## piso sob o que toca ou quase toca. O piso guarda a luz num lightmap que
## decalque nenhum escurece, por isso a mancha é uma placa em blend_mul.
## Uma só chamada de desenho para os dois atores.

const Look := preload("res://render/sombra_contato.gdshader")
# Por ator: [osso, segundo osso ou "", raio em metros, folga em que ainda conta
# como apoiado, altura em que a sombra some, força].
const BOSS := [
	["pe_l", "ponta_pe_l", 1.25, .95, 2.6, .92], ["pe_r", "ponta_pe_r", 1.25, .95, 2.6, .92],
	["canela_l", "", 1.35, .80, 2.0, .80], ["canela_r", "", 1.35, .80, 2.0, .80],
	["mao_l", "", 1.15, .55, 1.8, .74], ["mao_r", "", 1.15, .55, 1.8, .74],
	["peito", "bacia", 2.5, 1.65, 3.2, .86], ["mascara", "", 1.2, 1.1, 1.6, .70],
	# A massa do corpo fecha a luz do chão mesmo de pé.
	["bacia", "", 4.2, 0., 13., .50],
]
const HERO := [
	["pe_l", "ponta_pe_l", .22, .14, .50, .90], ["pe_r", "ponta_pe_r", .22, .14, .50, .90],
	["canela_l", "", .22, .10, .34, .70], ["canela_r", "", .22, .10, .34, .70],
	["mao_l", "", .17, .07, .26, .60], ["mao_r", "", .17, .07, .26, .60],
	["coluna_2", "pelve", .40, .22, .50, .80],
	["pelve", "", .62, 0., 1.9, .48],
]
const REACH := 70.

var field := MultiMesh.new()
var actors: Array[Dictionary] = []
var total := 0

func _ready() -> void:
	var card := PlaneMesh.new()
	card.size = Vector2.ONE * 2.
	var look := ShaderMaterial.new()
	look.shader = Look
	# Antes da poeira e das faíscas: a mancha escurece o piso, não o que passa por cima.
	look.render_priority = -8
	card.material = look
	field.transform_format = MultiMesh.TRANSFORM_3D
	field.use_colors = true
	field.mesh = card
	var instance := MultiMeshInstance3D.new()
	instance.multimesh = field
	instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	instance.custom_aabb = AABB(Vector3(-200., -60., -200.), Vector3(400., 160., 400.))
	instance.top_level = true
	add_child(instance)

func prepare(actor: Node3D, boss: bool) -> void:
	var rig: Skeleton3D = actor.visual.skeleton
	if rig == null:
		return
	var marks: Array[Dictionary] = []
	for entry: Array in BOSS if boss else HERO:
		var first := rig.find_bone(entry[0])
		if first < 0:
			continue
		var second := rig.find_bone(entry[1]) if entry[1] != "" else -1
		marks.append({"a": first, "b": second, "radius": entry[2], "slack": entry[3], "fade": entry[4], "strength": entry[5], "slot": total})
		total += 1
	actors.append({"actor": actor, "rig": rig, "marks": marks, "gain": 1.})
	# A última instância é o presságio: a sombra que cresce onde o Guardião vai cair.
	field.instance_count = total + 1
	for index in total + 1:
		field.set_instance_transform(index, Transform3D(Basis.from_scale(Vector3.ZERO), Vector3.ZERO))
		field.set_instance_color(index, Color(1., 1., 1., 0.))

func follow(eye: Vector3) -> void:
	var space := get_world_3d().direct_space_state
	for entry: Dictionary in actors:
		var actor: Node3D = entry.actor
		var rig: Skeleton3D = entry.rig
		var marks: Array = entry.marks
		var origin := actor.global_position
		var hit := {}
		if actor.visible and origin.distance_squared_to(eye) < REACH * REACH:
			# Um raio por ator: o plano do piso sob ele vale para todas as manchas.
			hit = space.intersect_ray(PhysicsRayQueryParameters3D.create(origin + Vector3.UP * 1.2, origin + Vector3.DOWN * 4., 1))
		if hit.is_empty():
			for mark: Dictionary in marks:
				field.set_instance_color(mark.slot, Color(1., 1., 1., 0.))
			continue
		var up: Vector3 = hit.normal
		if up.y < .5:
			up = Vector3.UP
		var ground := Plane(up, hit.position)
		var pose := rig.global_transform
		for mark: Dictionary in marks:
			var at: Vector3 = pose * rig.get_bone_global_pose(mark.a).origin
			var along := Vector3.ZERO
			var height := ground.distance_to(at)
			if int(mark.b) >= 0:
				var other: Vector3 = pose * rig.get_bone_global_pose(mark.b).origin
				height = minf(height, ground.distance_to(other))
				along = ground.project(other) - ground.project(at)
				at = (at + other) * .5
			var lift := maxf(0., height - float(mark.slack))
			var close := 1. - smoothstep(0., float(mark.fade), lift)
			var shade := float(mark.strength) * close * close * float(entry.gain)
			if shade < .02:
				field.set_instance_color(mark.slot, Color(1., 1., 1., 0.))
				continue
			# Mais alto, a mancha abre e amolece.
			var radius := float(mark.radius) * (1. + .55 * (1. - close))
			var forward := along.normalized() if along.length() > .01 else up.cross(Vector3.RIGHT).normalized()
			var side := up.cross(forward).normalized()
			var basis := Basis(side * radius, up, forward * (radius + along.length() * .5))
			field.set_instance_transform(mark.slot, Transform3D(basis, ground.project(at) + up * .018))
			field.set_instance_color(mark.slot, Color(1., 1., 1., shade))

## Força das manchas de um ator (o Guardião perde a sombra ao virar cinza).
func set_gain(actor: Node3D, gain: float) -> void:
	for entry: Dictionary in actors:
		if entry.actor == actor:
			entry.gain = gain

func omen(at: Vector3, radius: float, strength: float) -> void:
	if field.instance_count <= total:
		return
	if strength < .02:
		field.set_instance_color(total, Color(1., 1., 1., 0.))
		return
	field.set_instance_transform(total, Transform3D(Basis.from_scale(Vector3(radius, 1., radius)), at + Vector3.UP * .02))
	field.set_instance_color(total, Color(1., 1., 1., strength))
