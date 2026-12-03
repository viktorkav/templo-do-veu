extends RefCounted

# Keep the original texel count and mip chain. Cache BC blocks separately from source GLBs.
const CACHE := "user://templo-pbr-bc-v1"
const DIRECTORIES := ["res://assets/cenario/texturas","res://assets/props","res://assets/personagens"]
static var installed := {}

static func prepare() -> void:
	if not installed.is_empty():
		return
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(CACHE))
	for folder: String in DIRECTORIES:
		for name: String in DirAccess.get_files_at(folder):
			if name.get_extension().to_lower() not in ["png","jpg","jpeg"]:
				continue
			var path := folder.path_join(name)
			if not FileAccess.file_exists(path):
				continue
			var tex := compressed(path)
			if tex != null:
				tex.take_over_path(path)
				installed[path]=tex

static func compressed(path: String) -> Texture2D:
	var stamp := source_md5(path)
	var store := CACHE.path_join(stamp + ("-n" if "normal" in path.to_lower() else "-c") + ".bc")
	var file := FileAccess.open(store,FileAccess.READ) if FileAccess.file_exists(store) else null
	var pixels: Image
	if file != null:
		var w := file.get_32()
		var h := file.get_32()
		var format := file.get_32()
		var length := file.get_32()
		if w>0 and h>0 and length>0 and file.get_length()==length+16:
			pixels=Image.create_from_data(w,h,true,format,file.get_buffer(length))
	if pixels == null:
		pixels=Image.load_from_file(ProjectSettings.globalize_path(path))
		if pixels==null or pixels.is_empty():
			return null
		var normal := "normal" in path.to_lower()
		if pixels.get_width()<4 or pixels.get_height()<4:
			return null
		pixels.generate_mipmaps(normal)
		var channels := Image.COMPRESS_SOURCE_NORMAL if normal else Image.COMPRESS_SOURCE_GENERIC
		if pixels.compress(Image.COMPRESS_S3TC,channels)!=OK:
			return null
		var data:=pixels.get_data()
		var temporary:=store+"."+str(OS.get_process_id())+".writing"
		var output:=FileAccess.open(temporary,FileAccess.WRITE)
		if output!=null:
			output.store_32(pixels.get_width())
			output.store_32(pixels.get_height())
			output.store_32(pixels.get_format())
			output.store_32(data.size())
			output.store_buffer(data)
			output.close()
			DirAccess.rename_absolute(ProjectSettings.globalize_path(temporary),ProjectSettings.globalize_path(store))
	return ImageTexture.create_from_image(pixels)

static func source_md5(path: String) -> String:
	var entry := "res://.godot/imported/"+path.get_file()+"-"+path.md5_text()+".md5"
	if FileAccess.file_exists(entry) and FileAccess.get_modified_time(entry)>=FileAccess.get_modified_time(path):
		var state:=FileAccess.open(entry,FileAccess.READ)
		var line:=state.get_line()
		if line.begins_with("source_md5="):
			return line.get_slice('"',1)
	return FileAccess.get_md5(path)

