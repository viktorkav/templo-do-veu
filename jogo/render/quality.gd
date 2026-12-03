extends RefCounted

static func option(prefix: String, fallback: String) -> String:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with(prefix):
			return arg.trim_prefix(prefix)
	return fallback

static func configure(view: Viewport) -> void:
	var gl_compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	var upscale := not gl_compat and option("--qualidade=", "nativo") == "metalfx"
	view.scaling_3d_mode = Viewport.SCALING_3D_MODE_METALFX_TEMPORAL if upscale else Viewport.SCALING_3D_MODE_BILINEAR
	view.scaling_3d_scale = .5 if upscale else 1.0
	if gl_compat:
		view.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
		view.msaa_3d = Viewport.MSAA_2X if OS.has_feature("web") else Viewport.MSAA_4X
	else:
		view.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED if upscale else Viewport.SCREEN_SPACE_AA_FXAA
		view.msaa_3d = Viewport.MSAA_DISABLED
	view.mesh_lod_threshold = 2.0
	view.use_debanding = true
	view.use_occlusion_culling = not OS.has_feature("web") and not gl_compat
	view.positional_shadow_atlas_size = 1024
	RenderingServer.environment_glow_set_use_bicubic_upscale(true)
	RenderingServer.directional_shadow_atlas_set_size(2048 if OS.has_feature("web") else 4096, true)
	RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_LOW)
	RenderingServer.positional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_LOW)
