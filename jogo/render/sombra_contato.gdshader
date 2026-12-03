shader_type spatial;
render_mode unshaded, blend_mul, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Sombra de proximidade: escurece o piso sob o que toca ou quase toca.
// A força de cada mancha vem no alfa da instância (render/contact_shade.gd).
varying float strength;
void vertex() {
	strength = COLOR.a;
}
void fragment() {
	vec2 q = UV * 2.0 - 1.0;
	float r = dot(q, q);
	// O miolo fica sob o próprio corpo; o que se vê é a borda, por isso a mancha
	// segura o escuro até 40% do raio e só então abre em penumbra.
	float d = sqrt(r);
	float soft = 1.0 - smoothstep(0.38, 1.0, d);
	float shade = clamp(soft * sqrt(soft) * strength, 0.0, 0.94);
	ALBEDO = mix(vec3(1.0), vec3(0.045, 0.045, 0.060), shade);
}
