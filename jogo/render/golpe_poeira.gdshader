shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, vertex_lighting, shadows_disabled, specular_disabled, skip_vertex_transform;
// Poeira dos golpes: placa voltada à câmera, forma roída por ruído que
// escorre, luz da cena por vértice e apagamento junto ao piso.
uniform sampler2D fumo : filter_linear_mipmap, repeat_enable;
uniform float floor_y = 0.0;
uniform vec3 tint : source_color = vec3(0.60, 0.57, 0.52);
uniform vec3 ambient = vec3(0.05);
uniform vec3 glow = vec3(0.0);
varying float age;
varying float fade;
varying vec2 seed;
varying float density_scale;
varying vec2 light_uv;
varying float height;
varying float extent;

void vertex() {
	float scale = length(MODEL_MATRIX[0].xyz);
	float spin = INSTANCE_CUSTOM.x;
	age = clamp(INSTANCE_CUSTOM.w / max(0.01, INSTANCE_CUSTOM.y), 0.0, 1.0);
	seed = COLOR.rg;
	density_scale = COLOR.b * COLOR.a;
	float c = cos(spin), s = sin(spin);
	vec2 corner = vec2(c * VERTEX.x - s * VERTEX.y, s * VERTEX.x + c * VERTEX.y);
	// A luz de cima, no espaço da placa girada, guia o sombreado da nuvem.
	light_uv = vec2(-s, -c);
	vec3 centre = (VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0)).xyz;
	vec3 at = centre + vec3(corner * scale, 0.0);
	height = (INV_VIEW_MATRIX * vec4(at, 1.0)).y - floor_y;
	extent = scale;
	fade = smoothstep(0.5, 2.2, -centre.z);
	VERTEX = at;
	vec3 up = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	NORMAL = normalize(vec3(corner * 1.5, 0.55) + up * 0.8);
}

void fragment() {
	vec2 q = UV * 2.0 - 1.0;
	float r = length(q);
	vec2 drift = seed * vec2(7.31, 3.17);
	vec2 wide = UV * 0.40 + drift + vec2(0.0, age * 0.11);
	vec4 a = texture(fumo, wide);
	vec4 b = texture(fumo, UV * 0.93 + drift.yx * 1.7 - vec2(age * 0.06, age * 0.17));
	vec4 c = texture(fumo, UV * 2.3 + drift * 2.9 + vec2(age * 0.05, -age * 0.21));
	float body = a.r * 0.52 + b.g * 0.30 + c.b * 0.18;
	// Borda rasgada: o contorno recua onde o ruído é ralo, em duas escalas, e solta fiapos.
	float outline = 1.0 - smoothstep(0.16, 0.95, r + (0.5 - body) * 1.25 + (c.a - 0.5) * 0.24);
	float erode = mix(0.06, 0.80, pow(age, 1.35));
	float density = outline * smoothstep(erode, erode + 0.22, body + (b.b - 0.5) * 0.30);
	// Miolo denso e franjas ralas dentro da mesma nuvem.
	density *= mix(0.50, 1.0, a.g);
	// Sombra própria: escurece onde há mais nuvem no caminho da luz e junto ao piso.
	float above = texture(fumo, wide + light_uv * 0.06).r * 0.52 + b.g * 0.30 + c.b * 0.18;
	float lit = clamp(0.58 + (body - above) * 4.5 + (1.0 - r) * 0.06, 0.22, 1.25);
	float low = smoothstep(0.0, 1.1 * extent, height);
	ALBEDO = tint * lit * mix(0.60, 1.0, low) * mix(0.74, 1.08, seed.y);
	EMISSION = ALBEDO * ambient * 1.25 + glow * density * (1.0 - age);
	ALPHA = 0.86 * density * density_scale * smoothstep(0.0, 0.06, age) * smoothstep(0.0, 0.26 * extent, height) * fade;
}
