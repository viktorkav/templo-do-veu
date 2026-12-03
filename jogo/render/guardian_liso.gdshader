shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx;
// Peças do Guardião sem mapas próprios (rebaixos, elos, arestas): mesma cor do
// material de origem, mais a dissolução da morte.
#include "res://render/guardian_cinza.gdshaderinc"
uniform vec4 colour : source_color = vec4(1.0);
uniform sampler2D pigment : source_color, hint_default_white, filter_linear_mipmap_anisotropic;
uniform float roughness = 0.8;
uniform float metallic = 0.0;
uniform float specular = 0.5;
varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float margin = 1.0;
	if (dissolve > 0.0) {
		margin = ash_margin(world, UV);
		if (margin < 0.0) discard;
	}
	ALBEDO = texture(pigment, UV).rgb * colour.rgb;
	ROUGHNESS = roughness;
	METALLIC = metallic;
	SPECULAR = specular;
	if (dissolve > 0.0) {
		float scorch = 1.0 - smoothstep(0.0, 0.26, margin);
		ALBEDO *= mix(1.0, 0.10, scorch) * (FRONT_FACING ? 1.0 : 0.25);
		EMISSION = vec3(1.0, 0.20, 0.03) * (1.0 - smoothstep(0.0, 0.012, margin)) * (FRONT_FACING ? 1.2 : 0.0) * dissolve_edge_gain;
	}
}
