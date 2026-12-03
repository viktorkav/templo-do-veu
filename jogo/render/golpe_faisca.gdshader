shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, skip_vertex_transform, fog_disabled;
// Faísca: risco fino no sentido do voo, ponta quente e cauda que esfria para brasa.
uniform vec3 ember : source_color = vec3(1.0, 0.42, 0.10);
uniform float gain = 7.5;
varying float life;
void vertex() {
	life = clamp(INSTANCE_CUSTOM.w / max(0.01, INSTANCE_CUSTOM.y), 0.0, 1.0) * COLOR.a + (1.0 - COLOR.a);
	vec3 axis = MODEL_MATRIX[1].xyz;
	float width = length(MODEL_MATRIX[0].xyz);
	vec3 centre = MODEL_MATRIX[3].xyz;
	vec3 side = normalize(cross(normalize(axis), normalize(CAMERA_POSITION_WORLD - centre)));
	// Nunca mais fino que dois pixels em 4K, para não cintilar.
	float distance_m = length(CAMERA_POSITION_WORLD - centre);
	width = max(width, distance_m * 0.00052);
	VERTEX = (VIEW_MATRIX * vec4(centre + axis * VERTEX.y + side * VERTEX.x * width * 2.0, 1.0)).xyz;
}
void fragment() {
	float across = 1.0 - abs(UV.x * 2.0 - 1.0);
	float core = across * across * across;
	// A ponta fica em UV.y = 0; o brilho cai ao longo da cauda.
	float along = smoothstep(0.0, 0.07, UV.y) * pow(1.0 - UV.y, 1.6);
	vec3 colour = mix(vec3(1.0, 0.70, 0.34), ember, smoothstep(0.0, 0.30, life));
	colour = mix(colour, vec3(0.50, 0.07, 0.015), smoothstep(0.50, 1.0, life));
	ALBEDO = colour * gain * (1.0 - life * 0.80) * (0.55 + 0.45 * core);
	ALPHA = core * along * (1.0 - smoothstep(0.78, 1.0, life));
}
