shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
// Onda rasteira: anel de poeira luminosa que corre pelo piso e se rasga.
uniform sampler2D fumo : filter_linear_mipmap, repeat_enable;
uniform vec3 colour : source_color = vec3(0.45, 0.68, 1.0);
uniform float progress = 0.0;
uniform float energy = 1.0;
void fragment() {
	vec2 q = UV * 2.0 - 1.0;
	float r = length(q);
	float angle = atan(q.y, q.x) / TAU;
	vec4 n = texture(fumo, vec2(angle * 3.0, r * 0.9 - progress * 0.55));
	vec4 fine = texture(fumo, vec2(angle * 9.0 + 0.37, r * 2.3 - progress * 1.3));
	float front = progress * 0.96;
	float band = smoothstep(front - 0.30 - 0.10 * n.r, front - 0.02, r) * (1.0 - smoothstep(front, front + 0.035, r));
	float torn = smoothstep(0.22 + 0.45 * progress, 0.78, n.r * 0.65 + fine.g * 0.35);
	float wake = (1.0 - smoothstep(0.0, front, r)) * 0.10 * n.a;
	float fade = (1.0 - smoothstep(0.55, 1.0, progress)) * (1.0 - smoothstep(0.90, 1.0, r));
	ALBEDO = colour * energy * (band * torn * 1.6 + wake) * fade;
	ALPHA = 1.0;
}
