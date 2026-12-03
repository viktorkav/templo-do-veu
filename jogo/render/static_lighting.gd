extends RefCounted

static func matching_manifest(path: String, signature: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var manifest: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if manifest is Dictionary:
		if manifest.get("source_md5","") == signature:
			return manifest
		if manifest.has("keys"):
			var current := source_keys(preload("res://world/assets.gd").SCENERY)
			var compatible := {}
			for key: String in manifest["keys"]:
				if current.get(key,"") == manifest["keys"][key]:
					compatible[key] = true
			manifest["compatible"] = compatible
			return manifest
	return {}

static func shadow_casters(parent: Node3D, architecture: Node3D, signature: String) -> void:
	var manifest := matching_manifest("res://render/texturas/cascas.json",signature)
	if manifest.is_empty():
		return
	var proxies := preload("res://world/assets.gd").instantiate("res://render/texturas/cascas.glb")
	if proxies == null:
		return
	var reuse := {}
	if manifest.has("compatible"):
		# Matching floors omitted from all baked sectors must keep their original no-shadow choice.
		reuse = manifest.compatible.duplicate()
		for sector: String in manifest.sectors:
			var names: Array = manifest.sectors[sector]
			var valid := names.all(func(key: String) -> bool: return manifest.compatible.has(key))
			if not valid:
				for key: String in names: reuse.erase(key)
				var old := proxies.find_child(sector,true,false)
				if old != null: old.free()
	for mesh: MeshInstance3D in architecture.find_children("*","MeshInstance3D",true,false):
		if not manifest.has("compatible") or reuse.has(String(mesh.name)):
			mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(proxies)
	proxies.global_transform = architecture.global_transform
	for mesh: MeshInstance3D in proxies.find_children("*","MeshInstance3D",true,false):
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		mesh.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		mesh.lod_bias = .25

static func lightmaps(parent: Node3D, architecture: Node3D, signature: String) -> Dictionary:
	var manifest := matching_manifest("res://render/texturas/lightmaps.json",signature)
	if manifest.is_empty():
		return {}
	var size := int(manifest.atlas)
	var stride := size*size*4
	var packed := FileAccess.get_file_as_bytes("res://render/texturas/lightmaps.bin")
	var pixels := packed.decompress(stride*int(manifest.pages),FileAccess.COMPRESSION_DEFLATE)
	var slices: Array[Image] = []
	for layer in int(manifest.pages):
		slices.append(Image.create_from_data(size,size,false,Image.FORMAT_RGBA8,pixels.slice(layer*stride,(layer+1)*stride)))
	var maps := Texture2DArray.new()
	if maps.create_from_images(slices) != OK:
		return {}
	var lightmap := LightmapGI.new()
	lightmap.name = "ReboteUV2"
	parent.add_child(lightmap)
	var data := LightmapGIData.new()
	var layers: Array[TextureLayered] = [maps]
	data.set_lightmap_textures(layers)
	var mapped := {}
	for mesh: MeshInstance3D in architecture.find_children("*","MeshInstance3D",true,false):
		var key := String(mesh.name)
		if not manifest.users.has(key) or (manifest.has("compatible") and not manifest.compatible.has(key)):
			continue
		var uv: Array = manifest.users[key]
		data.add_user(lightmap.get_path_to(mesh),Rect2(uv[1],uv[2],uv[3],uv[3]),int(uv[0]),-1)
		mapped[mesh] = true
	lightmap.light_data = data
	return mapped

# A re-export may change one arch in a hundred. Keep UV2 lighting and simplified casters
# only where both the mesh buffers and its complete chain of placements still match.
static func source_keys(path: String) -> Dictionary:
	var file := FileAccess.open(path,FileAccess.READ)
	if file == null: return {}
	file.seek(12)
	var length := file.get_32()
	file.get_32()
	var gltf: Dictionary = JSON.parse_string(file.get_buffer(length).get_string_from_utf8())
	file.get_32()
	file.get_32()
	var start := file.get_position()
	var meshes: Array[PackedByteArray] = []
	for mesh: Dictionary in gltf.meshes:
		var hash := HashingContext.new()
		hash.start(HashingContext.HASH_MD5)
		for surface: Dictionary in mesh.primitives:
			var attrs: Dictionary = surface.attributes
			for index: Variant in [attrs.get("POSITION"),attrs.get("NORMAL"),attrs.get("TEXCOORD_1"),surface.get("indices")]:
				if index == null:
					continue
				var accessor: Dictionary = gltf.accessors[int(index)]
				var buffer: Dictionary = gltf.bufferViews[int(accessor.bufferView)]
				file.seek(start + int(buffer.get("byteOffset",0)))
				hash.update(file.get_buffer(int(buffer.byteLength)))
		meshes.append(hash.finish())
	var keys := {}
	for index: int in gltf.scenes[int(gltf.get("scene",0))].nodes:
		place_key(gltf.nodes,index,PackedByteArray(),meshes,keys)
	return keys

static func place_key(nodes: Array, index: int, prefix: PackedByteArray, meshes: Array[PackedByteArray], keys: Dictionary) -> void:
	var entry: Dictionary = nodes[index]
	var coefficients: Array = entry.get("matrix",entry.get("translation",[0,0,0])+entry.get("rotation",[0,0,0,1])+entry.get("scale",[1,1,1]))
	var pose := prefix + PackedFloat32Array(coefficients).to_byte_array()
	if entry.has("mesh"):
		var hash := HashingContext.new()
		hash.start(HashingContext.HASH_MD5)
		hash.update(meshes[int(entry.mesh)])
		hash.update(pose)
		keys[entry.name] = hash.finish().hex_encode()
	for child: int in entry.get("children",[]):
		place_key(nodes,child,pose,meshes,keys)
