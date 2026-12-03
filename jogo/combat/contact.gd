extends RefCounted

# Intersect a moving blade/bone segment with a capsule. Sample just the part of
# the physics step that falls inside the active window.
static func swept(before: PackedVector3Array, after: PackedVector3Array, radius: float,
		body: PackedVector3Array, body_radius: float, interval: Vector2) -> Vector3:
	var hit := swept_contact(before, after, radius, body, body_radius, interval)
	return Vector3(hit.x, hit.y, hit.z)

# w is the fraction of the current physics step at which the contact occurred.
static func swept_contact(before: PackedVector3Array, after: PackedVector3Array, radius: float,
		body: PackedVector3Array, body_radius: float, interval: Vector2) -> Vector4:
	if before.size() != 2 or after.size() != 2 or body.size() != 2:
		return Vector4(INF, INF, INF, -1.0)
	var reach := radius + body_radius
	var distance := maxf(before[0].distance_to(after[0]), before[1].distance_to(after[1]))
	var samples := maxi(1, ceili(distance * (interval.y - interval.x) / (reach * 0.35)))
	for index in range(samples + 1):
		var t := lerpf(interval.x, interval.y, float(index) / float(samples))
		var pair := Geometry3D.get_closest_points_between_segments(
			before[0].lerp(after[0], t), before[1].lerp(after[1], t), body[0], body[1])
		if pair[0].distance_squared_to(pair[1]) <= reach * reach:
			return Vector4(pair[0].x, pair[0].y, pair[0].z, t)
	return Vector4(INF, INF, INF, -1.0)

static func active_interval(before: float, after: float, move: Dictionary) -> Vector2:
	var start := maxf(float(move.active[0]), float(move.get("anticipation", 0.0)))
	var end := float(move.active[1])
	if before > end or after + 0.000001 < start or after <= before:
		return Vector2(-1.0, -1.0)
	return Vector2(clampf(inverse_lerp(before, after, start), 0.0, 1.0),
		clampf(inverse_lerp(before, after, end), 0.0, 1.0))

# Manifest samples are [seconds, forward, right, height].
static func tip_at(path: Array, seconds: float) -> Vector3:
	var first: Array = path.front()
	var previous := Vector3(first[2], first[3], -first[1])
	var before := float(first[0])
	for index in range(1, path.size()):
		var sample: Array = path[index]
		var next := Vector3(sample[2], sample[3], -sample[1])
		var after := float(sample[0])
		if seconds <= after:
			return previous.lerp(next, clampf(inverse_lerp(before, after, seconds), 0.0, 1.0))
		previous = next
		before = after
	return previous
