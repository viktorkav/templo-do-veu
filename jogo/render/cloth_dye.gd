extends RefCounted

const SIZE := 512

static func apply(model: Node3D, skeleton: Skeleton3D) -> void:
	var dye := Image.create_empty(2,2,false,Image.FORMAT_RGB8)
	dye.fill(Color("#81706d"))
	var color := ImageTexture.create_from_image(dye)
	for part: MeshInstance3D in model.find_children("*","MeshInstance3D",true,false):
		if part.skin==null or part.mesh==null: continue
		var binding := {}
		for i in part.skin.get_bind_count():
			var bone := part.skin.get_bind_name(i)
			if bone==&"" and part.skin.get_bind_bone(i)>=0:
				bone=skeleton.get_bone_name(part.skin.get_bind_bone(i))
			if String(bone).to_lower().begins_with("capa_"): binding[i]=true
		if binding.is_empty(): continue
		for i in part.mesh.get_surface_count():
			var original:=part.get_active_material(i) as BaseMaterial3D
			if original==null:continue
			var cloth:=original.duplicate() as BaseMaterial3D
			if "forro" in String(original.resource_name).to_lower():
				cloth.albedo_color*=Color("#88726d")
			else:
				var mask:=uv_mask(part.mesh.surface_get_arrays(i),binding)
				if mask==null:continue
				cloth.detail_enabled=true
				cloth.detail_blend_mode=BaseMaterial3D.BLEND_MODE_MUL
				cloth.detail_mask=mask
				cloth.detail_albedo=color
			part.set_surface_override_material(i,cloth)

static func uv_mask(arrays: Array, binding: Dictionary) -> Texture2D:
	var uv: PackedVector2Array=arrays[Mesh.ARRAY_TEX_UV]
	var bones: PackedInt32Array=arrays[Mesh.ARRAY_BONES]
	if uv.is_empty() or bones.is_empty(): return null
	var weights: PackedFloat32Array=arrays[Mesh.ARRAY_WEIGHTS]
	var indices: PackedInt32Array=arrays[Mesh.ARRAY_INDEX]
	var count:=bones.size()/uv.size()
	var influence:=PackedFloat32Array()
	influence.resize(uv.size())
	for v in uv.size():
		for j in count:
			if binding.has(bones[v*count+j]): influence[v]+=weights[v*count+j]
	var result:=Image.create_empty(SIZE,SIZE,false,Image.FORMAT_R8)
	for t in range(0,indices.size(),3):
		var a:=indices[t];var b:=indices[t+1];var c:=indices[t+2]
		if maxf(influence[a],maxf(influence[b],influence[c]))<.03:continue
		var p:=uv[a]*SIZE;var q:=uv[b]*SIZE;var r:=uv[c]*SIZE
		var e1:=q-p;var e2:=r-p
		var area:=e1.cross(e2)
		if absf(area)<.001:continue
		var lo:=p.min(q).min(r).floor().max(Vector2.ZERO)
		var hi:=p.max(q).max(r).ceil().min(Vector2(SIZE-1,SIZE-1))
		for y in range(int(lo.y),int(hi.y)+1):
			for x in range(int(lo.x),int(hi.x)+1):
				var delta:=Vector2(x+.5,y+.5)-p
				var w1:=delta.cross(e2)/area;var w2:=e1.cross(delta)/area
				if minf(1.-w1-w2,minf(w1,w2))<-.015:continue
				var v:=smoothstep(.025,.60,influence[a]*(1.-w1-w2)+influence[b]*w1+influence[c]*w2)
				result.set_pixel(x,y,Color(v,v,v))
	result.generate_mipmaps()
	return ImageTexture.create_from_image(result)
