shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;

uniform int form = 1;
uniform float time_fraction = 0.0;
uniform float opacity = 1.0;
uniform vec3 ember : source_color = vec3(1.0, 0.33, 0.13);

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float glow = 0.0;
	float shadow = 0.0;
	float radius = length(p);
	float ring = form == 1 ? mix(0.99, 0.18, time_fraction) : max(0.04, time_fraction);
	glow = (1.0 - smoothstep(0.005, 0.06, abs(radius - ring))) * (form == 1 ? 0.64 : 1.55 * (1.0 - time_fraction));
	shadow = (1.0 - smoothstep(0.1, 0.99, radius)) * (form == 1 ? 0.83 : 0.14);
	ALBEDO = mix(vec3(0.008, 0.005, 0.012), ember * 2.5, clamp(glow, 0.0, 1.0));
	ALPHA = clamp(max(glow, shadow) * opacity, 0.0, 0.91);
}
