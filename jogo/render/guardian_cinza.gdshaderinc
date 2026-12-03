// Morte do Guardião: a pedra se desfaz em cinza, de cima para baixo, por uma
// máscara de ruído presa ao mundo (o corpo já está parado quando começa).
uniform sampler2D grain : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float dissolve = 0.0;
uniform float dissolve_floor = 0.0;
uniform float dissolve_edge_gain = 1.0;

// Quanto falta para a frente chegar ao ponto; negativo é o que já virou cinza.
float ash_margin(vec3 at, vec2 uv) {
	float n = texture(grain, at.xz * 0.055 + at.y * vec2(0.04, 0.03)).a * 0.60 + texture(grain, uv * 11.0).b * 0.40;
	float h = clamp((at.y - dissolve_floor) / 4.5, 0.0, 1.0);
	return n * 0.72 + (1.0 - h) * 0.28 - (dissolve * 1.12 - 0.06);
}
