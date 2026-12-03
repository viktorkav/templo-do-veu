shader_type spatial;
render_mode unshaded, cull_disabled, depth_test_disabled, skip_vertex_transform;
// Grava uma face larga da lâmina no plano dela: x é a largura, z o comprimento.
uniform sampler2D pigment : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D carving : hint_normal, filter_linear_mipmap_anisotropic;
uniform vec4 face_box = vec4(-0.77, 0.70, 1.54, 4.45);
uniform float side = 1.0;
uniform bool relief = false;
varying vec3 local_n;
varying vec3 tangent_l;
varying vec3 binormal_l;

vec3 from_srgb(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
}

void vertex() {
	vec2 at = (VERTEX.xz - face_box.xy) / face_box.zw;
	local_n = NORMAL;
	tangent_l = TANGENT;
	binormal_l = BINORMAL;
	// A linha de cima da imagem gravada é y = −1 do recorte: o cabo fica em v = 0.
	POSITION = vec4(at.x * 2.0 - 1.0, at.y * 2.0 - 1.0, 0.5, 1.0);
}

void fragment() {
	vec3 n = normalize(local_n);
	if (n.y * side < 0.35) discard;
	if (relief) {
		vec3 detail = texture(carving, UV).rgb * 2.0 - 1.0;
		detail.z = sqrt(max(0.0, 1.0 - dot(detail.xy, detail.xy)));
		vec3 shaped = normalize(normalize(tangent_l) * detail.x + normalize(binormal_l) * detail.y + n * detail.z);
		// A saída do viewport passa pela curva sRGB: grava-se a inversa.
		ALBEDO = from_srgb(shaped * 0.5 + 0.5);
	} else {
		ALBEDO = texture(pigment, UV).rgb;
	}
}
