extends RefCounted

static func option(prefix: String, fallback: String) -> String:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with(prefix):
			return arg.trim_prefix(prefix)
	return fallback

static func configure(view: Viewport) -> void:
	var upscale := option("--qualidade=", "nativo") == "metalfx"
	view.scaling_3d_mode = Viewport.SCALING_3D_MODE_METALFX_TEMPORAL if upscale else Viewport.SCALING_3D_MODE_BILINEAR
	view.scaling_3d_scale = .5 if upscale else 1.0
	view.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED if upscale or OS.has_feature("web") else Viewport.SCREEN_SPACE_AA_FXAA
	view.mesh_lod_threshold = 12.0
	view.use_debanding = false
	view.use_occlusion_culling = not OS.has_feature("web")
	view.positional_shadow_atlas_size = 1024
	RenderingServer.environment_glow_set_use_bicubic_upscale(false)
	RenderingServer.directional_shadow_atlas_set_size(2048,true)
	RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_HARD)
