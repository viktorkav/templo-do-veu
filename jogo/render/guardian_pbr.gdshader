shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx, ambient_light_disabled;
// Guardião: basalto dielétrico escuro e neutro, bronze só onde a pintura é
// quente, azinhavre nas reentrâncias e couro no punho. O ambiente não vem do
// céu: a parte difusa sai do campo de sondas assado e a especular das caixas
// de reflexo, para a pedra ter a mesma cor de qualquer lado.
#include "res://render/water_box.gdshaderinc"
#include "res://render/guardian_cinza.gdshaderinc"
uniform sampler2D pigment : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D carving : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D orm : filter_linear_mipmap_anisotropic;
uniform sampler3D bounce : filter_linear, repeat_disable;
uniform vec3 probe_lo;
uniform vec3 probe_span = vec3(1.0);
uniform vec3 probe_dim = vec3(1.0);
uniform float gi_gain = 0.0;
uniform bool local_reflections = false;
// Face da lâmina que veio com a inscrição espelhada: recebe a da outra face, lida de pé.
uniform bool blade = false;
uniform sampler2D face_colour : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D face_relief : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 face_box = vec4(-0.77, 0.70, 1.54, 4.45); // x e z de origem, largura e comprimento (render/bake/veda_face.gd)
uniform vec2 face_shift = vec2(0.0);
uniform float face_side = 1.0; // sinal de y da normal da face corrigida
varying vec3 world;
varying vec3 local;
varying vec3 local_n;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	local = VERTEX;
	local_n = NORMAL;
}

void fragment() {
	float margin = 1.0;
	if (dissolve > 0.0) {
		margin = ash_margin(world, UV);
		if (margin < 0.0) discard;
	}
	vec3 base = texture(pigment, UV).rgb;
	vec3 packed = texture(orm, UV).rgb;
	vec3 carving_n = texture(carving, UV).rgb;
	float back = 0.0;
	vec3 relief = vec3(0.5, 0.5, 1.0);
	if (blade) {
		vec2 at = (local.xz - face_box.xy) / face_box.zw;
		float inside = step(0.0, at.x) * step(at.x, 1.0) * smoothstep(0.025, 0.045, at.y) * step(at.y, 1.0);
		// As letras também estão na malha: vale a face inteira, inclusive as paredes dos sulcos.
		back = smoothstep(0.10, 0.30, normalize(local_n).y * face_side) * inside;
		if (back > 0.0) {
			// Mesmo sentido do cabo à ponta, largura invertida: do outro lado lê-se de pé.
			vec2 planar = vec2(1.0 - at.x, at.y) + face_shift;
			vec4 other = texture(face_colour, planar);
			back *= smoothstep(0.55, 0.95, other.a);
			base = mix(base, other.rgb, back);
			relief = texture(face_relief, planar).rgb;
		}
	}
	#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	base = pow(max(base, vec3(0.0)), vec3(2.2));
	#endif
	vec4 grainmap = texture(grain, UV * 83.0);
	vec4 patch = texture(grain, UV * 6.5 + vec2(0.31, 0.17));
	float lum = dot(base, vec3(0.2126, 0.7152, 0.0722));
	float yellow = base.g / max(base.r, 0.004);
	float heat = smoothstep(0.012, 0.070, base.r - base.b);
	// A pintura traz realce quente nas quinas das rachaduras do basalto. Só conta como
	// metal o que continua quente numa leitura borrada: frisos e peças, não fios.
	vec3 broad = texture(pigment, UV, 3.5).rgb;
	#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	broad = pow(max(broad, vec3(0.0)), vec3(2.2));
	#endif
	heat *= smoothstep(0.016, 0.050, broad.r - broad.b);
	float bronze = heat * smoothstep(0.34, 0.50, yellow);
	float leather = heat * (1.0 - smoothstep(0.26, 0.42, yellow));
	float painted_oxide = smoothstep(0.004, 0.040, base.g - base.r) * smoothstep(0.010, 0.060, base.g);
	// Azinhavre: onde a pintura já é verde, nas reentrâncias escuras do bronze e em manchas.
	float recess = 1.0 - smoothstep(0.035, 0.16, lum);
	float bloom = smoothstep(0.50, 0.72, patch.a * 0.65 + grainmap.b * 0.35);
	float verdigris = clamp(painted_oxide + bronze * (recess * 0.70 + bloom * 0.42), 0.0, 1.0);
	bronze *= 1.0 - painted_oxide;
	float metal = bronze * (1.0 - verdigris * 0.88);
	// Brilho limpo só onde a pintura marca a aresta gasta; o resto guarda fuligem.
	float wear = smoothstep(0.26, 0.48, lum) * (0.45 + 0.55 * grainmap.a) * metal;
	float grime = clamp(recess * 0.8 + smoothstep(0.35, 0.75, patch.r) * 0.75, 0.0, 1.0) * (1.0 - wear);
	// Manchas largas quebram a repetição das rachaduras de um membro para outro.
	vec4 region = texture(grain, UV * 1.7 + vec2(0.13, 0.41));

	// Basalto: a pintura traz luz assada e um azul de reflexo; fica o valor, sem o matiz.
	float stone_value = mix(lum, 0.062, 0.30) * 1.45 * mix(0.70, 1.20, smoothstep(0.35, 0.75, region.a));
	stone_value = stone_value / (1.0 + stone_value * 1.6);
	vec3 basalt = vec3(stone_value) * vec3(1.0, 0.985, 0.965) * (0.88 + 0.22 * grainmap.b);
	// Pó claro que sobe do piso pelas pernas e assenta em manchas; lascas de pedra nova.
	float dustiness = (1.0 - smoothstep(0.0, 3.6, world.y - dissolve_floor)) * 0.60 * patch.g + smoothstep(0.55, 0.85, region.b) * 0.22;
	basalt = mix(basalt, vec3(0.120, 0.112, 0.100), clamp(dustiness, 0.0, 0.6));
	float chip = smoothstep(0.80, 0.90, texture(grain, UV * 21.0).r * (0.6 + 0.4 * region.g));
	basalt = mix(basalt, basalt * 1.9 + 0.02, chip * 0.7);
	float cavity = mix(0.50, 1.0, smoothstep(0.012, 0.055, lum));
	// Bronze: mesma liga em todo o corpo, a pintura só modula o valor.
	vec3 alloy = vec3(0.40, 0.262, 0.125) * mix(0.42, 1.0, smoothstep(0.03, 0.40, lum));
	alloy = mix(alloy, vec3(0.66, 0.46, 0.24), wear * 0.50);
	alloy *= mix(1.0, 0.34, grime * 0.8);
	vec3 patina = vec3(0.050, 0.135, 0.105) * (0.65 + 0.70 * patch.b) + vec3(0.02, 0.018, 0.012);
	vec3 hide = base * vec3(0.85, 0.80, 0.80);

	vec3 albedo = mix(basalt, alloy, bronze);
	albedo = mix(albedo, patina, verdigris * max(bronze, painted_oxide));
	albedo = mix(albedo, hide, leather);
	float rough = mix(0.84 + 0.10 * packed.g - 0.07 * grainmap.b, 0.50 + 0.14 * packed.g - wear * 0.20 + grime * 0.25, metal);
	rough = mix(rough, 0.88, verdigris * max(bronze, painted_oxide));
	rough = mix(rough, 0.74, leather);
	ALBEDO = albedo;
	ROUGHNESS = clamp(rough, 0.16, 0.96);
	METALLIC = metal * 0.94;
	SPECULAR = mix(0.30, 0.5, metal);
	AO = mix(cavity, 1.0, metal * 0.5);
	AO_LIGHT_AFFECT = 0.35;

	vec3 vn;
	if (back > 0.001) {
		// O relevo da outra face foi gravado nos eixos da lâmina (x largura, y espessura,
		// z comprimento); do outro lado, largura e espessura trocam de sinal.
		vec3 detail = relief * 2.0 - 1.0;
		vec3 from_front = normalize(vec3(-detail.x, -detail.y, detail.z) + vec3(0.0, face_side * 0.001, 0.0));
		vec3 own = normalize(local_n);
		// A normal trazida nunca aponta para dentro da lâmina.
		from_front.y = face_side * max(0.12, from_front.y * face_side);
		vn = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(normalize(mix(own, normalize(from_front), back)), 0.0)).xyz);
		if (!FRONT_FACING) vn = -vn;
		NORMAL = vn;
	} else {
		carving_n.xy = mix(vec2(0.5), carving_n.xy, mix(0.55, 1.15, region.r));
		carving_n.xy += (grainmap.rg - 0.5) * (0.11 - wear * 0.05);
		NORMAL_MAP = clamp(carving_n, 0.0, 1.0);
		vec3 tangent_n = vec3(carving_n.xy * 2.0 - 1.0, 1.0);
		vn = normalize(TANGENT * tangent_n.x + BINORMAL * tangent_n.y + NORMAL * tangent_n.z);
	}

	// Ambiente próprio.
	vec3 wn = normalize((INV_VIEW_MATRIX * vec4(vn, 0.0)).xyz);
	vec3 to_eye = normalize(CAMERA_POSITION_WORLD - world);
	float facing = clamp(dot(wn, to_eye), 0.0, 1.0);
	vec3 uvw = ((world - probe_lo) / probe_span * (probe_dim - 1.0) + 0.5) / probe_dim;
	vec3 field = textureLod(bounce, uvw, 0.0).rgb;
	field = field * field * gi_gain;
	// O campo não tem direção: o lado voltado para o piso recebe menos que o voltado para cima.
	float sky_side = mix(0.62, 1.12, wn.y * 0.5 + 0.5);
	vec3 ambient = albedo * (1.0 - metal) * field * sky_side * AO;
	float grazing = pow(1.0 - facing, 5.0);
	vec3 f0 = mix(vec3(0.04 * SPECULAR * 2.0), albedo, metal);
	vec3 fresnel = f0 + (max(vec3(1.0 - ROUGHNESS), f0) - f0) * grazing * mix(0.35, 1.0, metal);
	vec3 mirror = field * 0.9;
	if (local_reflections) {
		mirror = box_reflection(world, reflect(-to_eye, wn), 1.5 + ROUGHNESS * 5.0);
	}
	// Recorte: a borda vista de raspão pega o ambiente, sem depender de luz de contorno.
	float edge = pow(1.0 - facing, 3.2) * (1.0 - metal) * 0.22;
	vec3 env_emission = ambient + mirror * fresnel * mix(0.55, 1.0, metal) * AO + field * edge * cavity;
	vec3 out_albedo = albedo;
	if (dissolve > 0.0) {
		// Faixa carbonizada e um fio de brasa na frente da dissolução.
		float scorch = 1.0 - smoothstep(0.0, 0.26, margin);
		out_albedo *= mix(1.0, 0.10, scorch) * (FRONT_FACING ? 1.0 : 0.25);
		env_emission = env_emission * (1.0 - scorch) + vec3(1.0, 0.20, 0.03) * (1.0 - smoothstep(0.0, 0.012, margin)) * (FRONT_FACING ? 1.2 : 0.0) * dissolve_edge_gain;
	}
	#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	ALBEDO = pow(clamp(out_albedo, vec3(0.0), vec3(1.0)), vec3(1.0 / 2.2));
	vec3 gx = max(env_emission * 1.28, vec3(0.0));
	vec3 gm = (gx * (2.51 * gx + 0.03)) / (gx * (2.43 * gx + 0.59) + 0.14);
	EMISSION = pow(clamp(gm, vec3(0.0), vec3(1.0)), vec3(1.0 / 2.2));
	#else
	ALBEDO = out_albedo;
	EMISSION = env_emission;
	#endif
}
