extends RefCounted

const Route := preload("res://tools/route.gd")
const MetalTiming := preload("res://tools/metal_timing.gd")
const Poses := preload("res://tools/poses.gd")
# Parallel look-dev passes write to their own folder with --saida=.
var OUT: String = preload("res://render/quality.gd").option("--saida=", "critico/rodada-atual")
const SNAPSHOT_INTERVAL := 30
const BURST_LENGTH := 8

var game: Node
var mode := ""
var demo := false
var route: RefCounted
var pending: Array[Dictionary] = []
var failures: Array[String] = []
var pose_index := 0
var flashed_frames := 0
var captures := 0
var began := false
var ready_to_step := true
var last_drawn_step := -1
var burst_event := ""
var burst_offset := 0
var captured_bursts := {}
var record_start := 0
var start_wall_us := 0
var last_frame := 0
var render_id: RID
var rows: Array[Array] = []
var wall_stamps := PackedInt64Array()
var native_timing: RefCounted
var tail_frames := 0
var drawing_capture := false
var requested_files: Array[String] = []
var route_done := false
var last_warmup := 0

func prepare(runtime: Node, task: String) -> void:
	game = runtime
	mode = task
	demo = mode == "percurso" and "--demo" in game.args
	game.hide_interface = mode != "percurso" or demo
	game.reset(false)
	game.hero.invulnerable = mode == "poses"
	if mode != "poses":
		route = Route.new()
		route.prepare(game)
	if mode == "dry" or demo:
		began = true
		if demo:
			DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED)
		return
	render_id = game.view.get_viewport_rid()
	# The 4K target is the same as gameplay and renders independently of window visibility.
	# Avoid macOS compositor backpressure during a scene-rendering measurement.
	RenderingServer.set_render_loop_enabled(false)
	if mode == "percurso":
		OS.low_processor_usage_mode_sleep_usec = 0
		RenderingServer.viewport_set_measure_render_time(render_id, true)
		native_timing = MetalTiming.new()
		native_timing.install()
		Engine.max_physics_steps_per_frame = 64
	else:
		if mode == "poses":
			Poses.apply(game, 0)
		game.view.scaling_3d_scale = 1.0
	game.status = "playing"
	last_warmup = Time.get_ticks_usec()
	RenderingServer.frame_post_draw.connect(after_draw)

func physics_step(delta: float) -> void:
	if mode == "poses" or not began or route_done:
		game.effects.update(delta, game.hero.global_position, 0.0, game.camera.global_position)
		if mode == "percurso" and not began:
			game.update_camera(delta, Vector2.ZERO)
		return
	if mode == "quadros" and not ready_to_step:
		return
	var fixed_delta := 1.0 / Route.RATE
	var commands: Dictionary = route.sample(game)
	var was_rolling: bool = game.hero.state == "roll"
	game.tick(fixed_delta, commands)
	if not was_rolling and game.hero.state == "roll":
		route.rolls += 1
	if game.effects != null:
		var speed := Vector2(game.hero.velocity.x, game.hero.velocity.z).length()
		game.effects.update(fixed_delta, game.hero.global_position, speed, game.camera.global_position)
	if mode == "quadros":
		ready_to_step = false
	var benchmarking := mode == "percurso" and not demo
	var finished: bool = route.step >= Route.STEPS if benchmarking else route.finished(game)
	if finished:
		route_done = true
		if mode == "dry":
			game.write_json(".sol-codigo/percurso-seco.json", route.report(game))
			game.get_tree().quit()

func process_step(delta: float) -> void:
	if demo:
		if route_done:
			tail_frames += 1
			if tail_frames == 2:
				game.get_tree().quit(0 if route.complete(game) else 1)
		return
	if mode == "dry":
		return
	if mode == "quadros" and began and (route.step == last_drawn_step or route.step == 0):
		return
	drawing_capture = true
	RenderingServer.force_draw(false, delta if mode == "percurso" else 1.0 / Route.RATE)
	drawing_capture = false

func after_draw() -> void:
	if not drawing_capture:
		return
	if mode == "percurso":
		sample_frame()
		return
	if mode == "poses":
		flashed_frames += 1
		if flashed_frames < 10:
			return
		save_frame("%s/pose-%d.png" % [OUT, pose_index + 1])
		pose_index += 1
		flashed_frames = 0
		if pose_index >= Poses.count(game):
			finish_capture.call_deferred()
		else:
			apply_pose.call_deferred()
		return
	if not began:
		flashed_frames += 1
		if flashed_frames >= 12:
			began = true
			ready_to_step = true
		return
	if route.step == last_drawn_step or route.step == 0:
		return
	last_drawn_step = route.step
	var paths: Array[String] = []
	if route.step % SNAPSHOT_INTERVAL == 0:
		paths.append("%s/percurso/%03d.png" % [OUT, int(float(route.step) / SNAPSHOT_INTERVAL)])
	if not burst_event.is_empty():
		paths.append("%s/percurso/rajada-%s-%02d.png" % [OUT, burst_event, burst_offset + 1])
		burst_offset += 1
		if burst_offset >= BURST_LENGTH:
			burst_event = ""
	if not paths.is_empty():
		save_frames_as(paths)
	ready_to_step = true
	if route_done:
		finish_capture.call_deferred()

func apply_pose() -> void:
	Poses.apply(game, pose_index)

func event(which: StringName, point: Vector3) -> void:
	if route == null:
		return
	route.track(which, point)
	var label := &"sweep" if which == &"sweep_pass" else which
	if mode == "quadros" and burst_event.is_empty() and which != &"sweep" and label in Route.BURSTS and not captured_bursts.has(label):
		burst_event = String(label)
		captured_bursts[label] = route.step
		burst_offset = 0

func save_frame(path: String) -> void:
	save_frames_as([path])

func save_frames_as(paths: Array[String]) -> void:
	var picture := game.view.get_texture().get_image() as Image
	if picture == null or picture.is_empty() or picture.get_size() != game.resolution:
		failures.append("A viewport não forneceu a resolução pedida em " + paths[0])
		return
	picture.convert(Image.FORMAT_RGB8)
	reap_workers()
	if pending.size() >= 8:
		wait_worker(pending.pop_front())
	var absolute: Array[String] = []
	for path: String in paths:
		requested_files.append(path)
		var target: String = game.output_path(path)
		DirAccess.make_dir_recursive_absolute(target.get_base_dir())
		absolute.append(target)
	var task := {
		"error": OK,
		"paths": absolute,
	}
	task.id = WorkerThreadPool.add_task(encode.bind(picture, task))
	pending.append(task)
	captures += paths.size()

func encode(picture: Image, task: Dictionary) -> void:
	var paths: Array = task.paths
	var error := picture.save_png(paths[0])
	if error == OK:
		for index in range(1, paths.size()):
			error = DirAccess.copy_absolute(paths[0], paths[index])
			if error != OK:
				break
	task.error = error

func reap_workers() -> void:
	for index in range(pending.size() - 1, -1, -1):
		if WorkerThreadPool.is_task_completed(pending[index].id):
			wait_worker(pending.pop_at(index))

func wait_worker(task: Dictionary) -> void:
	WorkerThreadPool.wait_for_task_completion(task.id)
	if task.error != OK:
		failures.append("Falhou ao gravar %s: %s" % [task.paths, error_string(task.error)])

func finish_capture() -> void:
	RenderingServer.frame_post_draw.disconnect(after_draw)
	while not pending.is_empty():
		wait_worker(pending.pop_front())
	if mode == "quadros":
		var expected := floori(float(route.step) / SNAPSHOT_INTERVAL) + Route.BURSTS.size() * BURST_LENGTH
		if captures != expected:
			failures.append("Esperava %d PNGs, recebi %d" % [expected, captures])
		if not route.complete(game):
			failures.append("O percurso não cobriu os impactos e a vitória.")
		var report: Dictionary = route.report(game)
		report.bursts = captured_bursts
		report.images = requested_files
		report.resolution = [game.resolution.x, game.resolution.y]
		game.write_json(OUT + "/percurso/indice.json", report)
	for failure in failures:
		printerr(failure)
	print("%d PNGs em %s" % [captures, game.output_path(OUT)])
	game.get_tree().quit(0 if failures.is_empty() else 1)

func sample_frame() -> void:
	if tail_frames > 0:
		tail_frames += 1
		if tail_frames == 9:
			finish_benchmark.call_deferred()
		return
	var now := Time.get_ticks_usec()
	if not began:
		if now - last_warmup < 4_200_000:
			return
		began = true
		record_start = now
		start_wall_us = int(Time.get_unix_time_from_system() * 1_000_000.0)
		last_frame = now
		return
	var gap := float(now - last_frame) / 1000.0
	last_frame = now
	wall_stamps.append(int(Time.get_unix_time_from_system() * 1_000_000.0))
	rows.append([
		float(now - record_start) / 1000.0,
		gap,
		RenderingServer.viewport_get_measured_render_time_gpu(render_id),
		RenderingServer.viewport_get_measured_render_time_cpu(render_id),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED),
	])
	if now - record_start >= 60_000_000 and route_done:
		tail_frames = 1

func finish_benchmark() -> void:
	RenderingServer.frame_post_draw.disconnect(after_draw)
	var wall_seconds := float(last_frame - record_start) / 1_000_000.0
	var frame := stats(1)
	var gpu := stats(2)
	var gpu_source := "RenderingServer.viewport_get_measured_render_time_gpu"
	var gpu_samples := rows.size()
	if gpu.max <= 0.0:
		gpu_source = "Metal MTLCommandBuffer.GPUStartTime/GPUEndTime"
		gpu_samples = native_timing.merge_samples(rows, wall_stamps, start_wall_us)
		gpu = stats(2, true)
		if gpu_samples == 0:
			gpu_source = "unavailable"
	var cpu := stats(3)
	var report := {
		"resolution": [game.view.size.x, game.view.size.y],
		"scale_3d": game.view.scaling_3d_scale,
		"vsync": DisplayServer.window_get_vsync_mode(),
		"renderer": RenderingServer.get_current_rendering_method(),
		"driver": RenderingServer.get_current_rendering_driver_name(),
		"device": RenderingServer.get_video_adapter_name(),
		"fallback": {
			"temple": game.stage.scenery_is_fallback,
			"hero": game.hero.visual.model == null,
			"boss": game.guardian.visual.model == null,
		},
		"wall_seconds": wall_seconds,
		"presentation": "offscreen",
		"frames": rows.size(),
		"fps_mean": rows.size() / wall_seconds,
		"frame_ms": frame,
		"gpu_ms": gpu,
		"gpu_timing_source": gpu_source,
		"gpu_samples": gpu_samples,
		"gpu_probe_note": native_timing.failure,
		"cpu_render_ms": cpu,
		"draw_calls": stats(4),
		"primitives": stats(5),
		"video_memory_bytes": stats(6),
		"texture_memory_bytes": stats(7),
		"columns": ["elapsed_ms", "frame_ms", "gpu_ms", "cpu_render_ms", "draw_calls", "primitives", "video_memory_bytes", "texture_memory_bytes"],
		"per_frame": rows,
		"route": route.report(game),
	}
	var date := Time.get_datetime_string_from_system().replace(":", "-")
	var path := "medicao/percurso-%s.json" % date
	var written: bool = game.write_json(path, report)
	print("%.2f fps | quadro média %.2f p99 %.2f máx %.2f ms | GPU média %.2f ms (%d/%d) | %s" % [
		report.fps_mean, frame.mean, frame.p99, frame.max, gpu.mean, gpu_samples, rows.size(), game.output_path(path)])
	var complete: bool = route.complete(game)
	game.get_tree().quit(0 if written and gpu_samples > 0 and complete else 1)

func stats(index: int, exclude_zero := false) -> Dictionary:
	var values := PackedFloat64Array()
	var total := 0.0
	for row: Array in rows:
		var value: float = row[index]
		if exclude_zero and value <= 0.0:
			continue
		values.append(value)
		total += value
	if values.is_empty():
		return {"mean": 0.0, "p99": 0.0, "max": 0.0}
	values.sort()
	var at := clampi(ceili(values.size() * 0.99) - 1, 0, values.size() - 1)
	return {"mean": total / values.size(), "p99": values[at], "max": values[values.size() - 1]}
