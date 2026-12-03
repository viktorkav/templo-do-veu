shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;

global uniform float veil_clock;
uniform sampler2D drift : repeat_enable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(0.55, 0.62, 0.72);
uniform float opacity = 0.24;
uniform float height_factor = 1.0;
uniform vec3 lens = vec3(0.0, -900.0, 0.0);
uniform vec3 hearth[6];

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = world_pos.xz;
	// Match mist.gdshader dual-scrolling drift sheets over water, causeway, and arena.
	float wide = texture(drift, p * 0.017 + vec2(0.0026, 0.0014) * veil_clock + vec2(height_factor * 0.19, 0.0)).a;
	float small = texture(drift, p * 0.049 - vec2(0.0038, 0.0021) * veil_clock + vec2(0.0, height_factor * 0.31)).b;
	float patches = smoothstep(0.26, 0.76, wide * 0.62 + small * 0.38);

	vec2 edge = smoothstep(vec2(0.0), vec2(0.10), UV) * smoothstep(vec2(0.0), vec2(0.10), 1.0 - UV);
	float dist = distance(world_pos, lens);
	float near = smoothstep(3.0, 14.0, dist);
	float far_fade = 1.0 - smoothstep(105.0, 165.0, dist);
	// Thin out over the central combat dais so combat telegraphs read cleanly.
	float dais = mix(0.32, 1.0, smoothstep(15.0, 26.0, length(p)));

	// Softly scatter nearby brazier warmth into the low mist just like Forward+ volumetric fog.
	vec3 col = tint * 0.34;
	float fire_lift = 0.0;
	for (int i = 0; i < 6; i++) {
		vec3 d = hearth[i] - world_pos;
		float att = 1.0 / (1.0 + dot(d, d) * 0.055);
		col += vec3(0.95, 0.52, 0.24) * att * 0.42;
		fire_lift += att * 0.30;
	}

	// Fade out cleanly at extreme vertical angles or when camera slices near this mist plane.
	vec3 view_dir = normalize(CAMERA_POSITION_WORLD - world_pos);
	float graze = smoothstep(0.02, 0.24, abs(view_dir.y));
	float eye_clear = smoothstep(0.10, 0.65, abs(CAMERA_POSITION_WORLD.y - world_pos.y));
	float alpha = clamp(opacity * patches * edge.x * edge.y * near * far_fade * dais * height_factor * mix(0.45, 1.0, graze) * eye_clear * (1.0 + min(fire_lift, 0.75)), 0.0, 0.52);

	#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	ALBEDO = pow(clamp(col, vec3(0.0), vec3(1.0)), vec3(1.0 / 2.2));
	#else
	ALBEDO = col;
	#endif
	ALPHA = alpha;
}
