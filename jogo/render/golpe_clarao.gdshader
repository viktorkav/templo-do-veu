shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, skip_vertex_transform, fog_disabled;
// Clarão de contato: núcleo macio e halo, por poucos quadros. Sem cruz nem raios.
uniform vec3 colour : source_color = vec3(1.0, 0.78, 0.50);
uniform float intensity = 0.0;
void vertex() {
	float scale = length(MODEL_MATRIX[0].xyz);
	vec3 centre = (VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0)).xyz;
	VERTEX = centre + vec3(VERTEX.xy * scale, 0.0);
}
void fragment() {
	vec2 q = UV * 2.0 - 1.0;
	// Achatado: o clarão nasce rente ao piso e abre para os lados.
	float r = length(q * vec2(0.82, 1.25));
	float core = exp(-r * r * 30.0) * 1.25;
	float halo = exp(-r * 5.2) * 0.34;
	float edge = 1.0 - smoothstep(0.70, 1.0, length(q));
	vec3 tint = mix(colour * colour, colour, clamp(core, 0.0, 1.0));
	ALBEDO = tint * (core + halo) * intensity * edge;
	ALPHA = 1.0;
}
