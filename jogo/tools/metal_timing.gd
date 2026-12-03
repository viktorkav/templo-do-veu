extends RefCounted

const BUILD := "res://.godot/veil-metal"
const SOURCE := "res://tools/metal/probe.m"
const MANIFEST := BUILD + "/probe.gdextension"
const LIBRARY := BUILD + "/probe.dylib"
const LIMIT := 262_144

var samples_path := ""
var failure := ""

func install() -> bool:
	if OS.get_name() != "macOS" or RenderingServer.get_current_rendering_driver_name() != "metal":
		return false
	var device := RenderingServer.get_rendering_device()
	var queue := device.get_driver_resource(RenderingDevice.DRIVER_RESOURCE_COMMAND_QUEUE, RID(), 0)
	if queue == 0:
		failure = "O driver não expôs a fila gráfica Metal."
		return false
	var folder := ProjectSettings.globalize_path(BUILD)
	DirAccess.make_dir_recursive_absolute(folder)
	var compile_log := []
	var binary := ProjectSettings.globalize_path(LIBRARY)
	if not FileAccess.file_exists(LIBRARY) or FileAccess.get_modified_time(SOURCE) > FileAccess.get_modified_time(LIBRARY):
		if OS.execute(OS.get_executable_path(), ["--headless", "--path", folder, "--dump-gdextension-interface"], compile_log, true) != 0:
			failure = "Cabeçalho GDExtension indisponível. " + str(compile_log)
			return false
		var source := ProjectSettings.globalize_path(SOURCE)
		compile_log.clear()
		var args := ["clang", "-arch", "arm64", "-O2", "-dynamiclib", "-fobjc-arc", "-fblocks",
			"-I", folder, "-framework", "Foundation", "-framework", "Metal", source, "-o", binary]
		if OS.execute("/usr/bin/xcrun", args, compile_log, true) != 0:
			failure = "Sonda Metal indisponível. " + str(compile_log)
			return false
	var file := FileAccess.open(MANIFEST, FileAccess.WRITE)
	if file == null:
		failure = "O manifesto da sonda Metal não pôde ser gravado."
		return false
	file.store_string("[configuration]\nentry_symbol = \"veil_metal_timing\"\ncompatibility_minimum = \"4.7\"\n\n[libraries]\nmacos.arm64 = \"" + LIBRARY + "\"\n")
	file.close()
	samples_path = folder.path_join("frames-%d.bin" % OS.get_process_id())
	OS.set_environment("VEIL_METAL_SAMPLES", samples_path)
	OS.set_environment("VEIL_METAL_QUEUE", str(queue))
	var result := GDExtensionManager.load_extension(MANIFEST)
	if result != GDExtensionManager.LOAD_STATUS_OK or not FileAccess.file_exists(samples_path):
		failure = "Sonda Metal sem acesso aos command buffers."
		return false
	return true

func merge_samples(rows: Array[Array], wall_us: PackedInt64Array, start_wall_us: int) -> int:
	if samples_path.is_empty():
		return 0
	var data := FileAccess.open(samples_path, FileAccess.READ)
	if data == null:
		return 0
	var length := mini(data.get_64(), LIMIT)
	var stamps := PackedInt64Array()
	var begins := PackedFloat64Array()
	var ends := PackedFloat64Array()
	for index in length:
		var stamp := data.get_64()
		var start := data.get_double()
		var end := data.get_double()
		if stamp > 0 and start > 0.0 and end > start:
			stamps.append(stamp)
			begins.append(start)
			ends.append(end)
	var sample_index := 0
	while sample_index < stamps.size() and stamps[sample_index] <= start_wall_us:
		sample_index += 1
	var matched := 0
	for row_index in rows.size():
		var time := wall_us[row_index]
		var gpu := 0.0
		var covered_end := 0.0
		while sample_index < stamps.size() and stamps[sample_index] <= time:
			# Buffers on the same Metal queue can overlap in GPU time.
			var end := ends[sample_index]
			gpu += maxf(0.0, end - maxf(begins[sample_index], covered_end))
			covered_end = maxf(covered_end, end)
			sample_index += 1
		if gpu > 0.0:
			rows[row_index][2] = gpu * 1000.0
			matched += 1
	return matched
