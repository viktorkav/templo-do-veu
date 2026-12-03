shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx, ambient_light_disabled;

#include "res://render/water_box.gdshaderinc"

uniform sampler2D albedo_map : source_color, hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_map : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D orm_map : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grain : filter_linear_mipmap_anisotropic, repeat_enable;

uniform sampler3D bounce : filter_linear, repeat_disable;
uniform vec3 probe_lo;
uniform vec3 probe_span = vec3(1.0);
uniform vec3 probe_dim = vec3(1.0);
uniform float gi_gain = 1.35;
uniform bool local_reflections = false;

uniform vec3 albedo_tint : source_color = vec3(1.0);
uniform float albedo_lift = 0.0;
uniform vec2 uv_scale = vec2(1.0);
uniform vec2 uv_offset = vec2(0.0);
uniform float metallic_scale = 1.0;
uniform float roughness_scale = 1.0;
uniform float roughness_min = 0.18;
uniform float roughness_max = 0.96;
uniform float specular_level = 0.45;
uniform float normal_strength = 1.0;
uniform float micro_strength = 0.14;
uniform float micro_scale = 2.4;
uniform float reflection_gain = 0.55;
uniform float sky_ambient = 0.85;
uniform vec3 wax_emission : source_color = vec3(0.0);
uniform float wax_energy = 0.0;

varying vec3 world;
varying vec3 world_n;
varying vec3 indirect_rgb;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_n = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	vec3 uvw = ((world - probe_lo) / probe_span * (probe_dim - 1.0) + 0.5) / probe_dim;
	vec3 stored = textureLod(bounce, clamp(uvw, vec3(0.0), vec3(1.0)), 0.0).rgb;
	indirect_rgb = stored * stored * gi_gain;
}

void fragment() {
	vec2 uv = UV * uv_scale + uv_offset;
	vec3 raw_albedo = texture(albedo_map, uv).rgb;
	vec3 tint_lin = albedo_tint;
	vec3 wax_lin = wax_emission;
	#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	raw_albedo = pow(max(raw_albedo, vec3(0.0)), vec3(2.2));
	tint_lin = pow(max(tint_lin, vec3(0.0)), vec3(2.2));
	wax_lin = pow(max(wax_lin, vec3(0.0)), vec3(2.2));
	#endif
	vec3 base = raw_albedo * tint_lin;
	vec3 packed = texture(orm_map, uv).rgb;
	vec3 wn0 = normalize(world_n) * (FRONT_FACING ? 1.0 : -1.0);

	// World-space micro-grain breaks up Tripo scan smoothness without UV seams.
	vec3 wa = abs(wn0);
	vec2 muv = wa.y > max(wa.x, wa.z) ? world.xz : (wa.x > wa.z ? world.zy : world.xy);
	vec4 micro = texture(grain, muv * micro_scale);
	float grit = (micro.b - 0.5) * 2.0;

	// Lift deeply recessed dark scans (e.g. pillar reliefs, entrance portal) subtly while keeping shadows rich.
	base = base * (1.0 + grit * micro_strength * 0.45) + vec3(albedo_lift) * (0.45 + 0.55 * packed.r);
	vec3 lin_albedo = max(base, vec3(0.0));

	float rough = clamp(packed.g * roughness_scale + grit * 0.045, roughness_min, roughness_max);
	float metal = clamp(packed.b * metallic_scale, 0.0, 0.95);
	float ao = mix(0.35, 1.0, packed.r);

	ROUGHNESS = rough;
	METALLIC = metal;
	SPECULAR = specular_level;
	AO = ao;
	AO_LIGHT_AFFECT = 0.35;

	vec3 nm = texture(normal_map, uv).rgb;
	nm.xy = clamp(nm.xy + (micro.rg - 0.5) * micro_strength * 0.35, 0.0, 1.0);
	NORMAL_MAP = nm;
	NORMAL_MAP_DEPTH = normal_strength;

	// Unified temple bounce GI + cosmic hemisphere sky fill + box-projected reflections.
	vec3 to_eye = normalize(CAMERA_POSITION_WORLD - world);
	float facing = clamp(dot(wn0, to_eye), 0.0, 1.0);
	float up_factor = wn0.y * 0.5 + 0.5;
	float sky_side = mix(0.60, 1.15, up_factor);
	// Subtle cold cosmic skylight prevents outer-cavern props (stalagmites, idol, rubble) from collapsing into black silhouettes.
	vec3 sky_fill = mix(vec3(0.022, 0.024, 0.032), vec3(0.088, 0.104, 0.145), up_factor) * sky_ambient;
	vec3 room_light = indirect_rgb * sky_side + sky_fill;
	vec3 diffuse_env = lin_albedo * (1.0 - metal * 0.85) * room_light * ao;

	float grazing = pow(1.0 - facing, 4.5);
	vec3 f0 = mix(vec3(0.04 * specular_level * 2.0), lin_albedo, metal);
	vec3 fresnel = f0 + (max(vec3(1.0 - rough), f0) - f0) * grazing * mix(0.4, 1.0, metal);
	vec3 spec_env = room_light * 0.65;
	if (local_reflections) {
		vec3 refl = reflect(-to_eye, wn0);
		spec_env = box_reflection(world, refl, 1.8 + rough * 4.5);
	}
	vec3 rim = room_light * pow(1.0 - facing, 3.4) * (1.0 - metal) * 0.14 * ao;
	vec3 wax = wax_lin * wax_energy * (0.45 + 0.55 * up_factor);
	vec3 lin_emission = diffuse_env + spec_env * fresnel * mix(reflection_gain * 0.45, reflection_gain, metal) * ao + rim + wax;

	#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	ALBEDO = pow(clamp(lin_albedo, vec3(0.0), vec3(1.0)), vec3(1.0 / 2.2));
	vec3 ex = max(lin_emission * 1.28, vec3(0.0));
	vec3 em = (ex * (2.51 * ex + 0.03)) / (ex * (2.43 * ex + 0.59) + 0.14);
	EMISSION = pow(clamp(em, vec3(0.0), vec3(1.0)), vec3(1.0 / 2.2));
	#else
	ALBEDO = lin_albedo;
	EMISSION = lin_emission;
	#endif
}
