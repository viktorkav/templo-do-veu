shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Sombra de proximidade: escurece o piso sob o que toca ou quase toca.
// Usa blend_mix em vez de blend_mul para funcionar de forma idêntica no Metal e no WebGL 2.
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
	float shade = clamp(soft * sqrt(soft) * strength, 0.0, 0.92);
	ALBEDO = vec3(0.012, 0.012, 0.018);
	ALPHA = shade;
}
