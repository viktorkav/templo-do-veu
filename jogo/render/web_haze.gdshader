shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;

global uniform float veil_clock;
uniform sampler2D drift : repeat_enable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(0.36, 0.43, 0.54);
uniform float opacity = 0.16;

varying vec3 world_pos;
varying vec3 world_n;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_n = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

void fragment() {
	vec3 p = world_pos;
	float wide = texture(drift, vec2(p.z * 0.010 + p.x * 0.008, p.y * 0.018) + vec2(0.0014, 0.0004) * veil_clock).a;
	float small = texture(drift, vec2(p.z * 0.028 - p.x * 0.019, p.y * 0.044) - vec2(0.0019, 0.0003) * veil_clock).b;
	float banks = smoothstep(0.20, 0.80, wide * 0.64 + small * 0.36);

	// Soft radial & vertical feather so haze curtains never show geometric edges.
	vec2 q = UV * 2.0 - 1.0;
	float edge = smoothstep(1.0, 0.18, length(q * vec2(0.95, 1.05)));
	float settle = mix(0.35, 1.0, pow(clamp(1.0 - UV.y, 0.0, 1.0), 1.3));
	float cam_dist = distance(CAMERA_POSITION_WORLD, world_pos);
	float near = smoothstep(8.0, 26.0, cam_dist);
	vec3 view_dir = normalize(CAMERA_POSITION_WORLD - world_pos);
	float facing = smoothstep(0.08, 0.45, abs(dot(normalize(world_n), view_dir)));

	float alpha = clamp(opacity * mix(0.45, 1.0, banks) * edge * settle * near * facing, 0.0, 0.36);
	vec3 col = tint * 0.28;
	#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	ALBEDO = pow(clamp(col, vec3(0.0), vec3(1.0)), vec3(1.0 / 2.2));
	#else
	ALBEDO = col;
	#endif
	ALPHA = alpha;
}
