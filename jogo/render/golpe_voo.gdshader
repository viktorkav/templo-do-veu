shader_type particles;
render_mode disable_force, disable_velocity;
// Movimento das partículas dos golpes. Cada emissor é uma rajada única.
// 0 anel rasteiro · 1 pluma · 2 lasca que quica · 3 faísca · 4 poeira pesada
// ao longo de um eixo · 5 grão que cai do teto · 6 baforada curta · 7 véu fino
// e alto · 8 cinza e brasa que sobem do corpo que se desfaz
uniform int kind = 0;
uniform float power = 1.0;
uniform float floor_y = 0.0;
uniform vec3 heading = vec3(0.0, 0.0, 1.0);
uniform float spread = 1.0;
uniform float span = 1.0;
uniform float stagger = 0.0;
uniform float opacity = 0.5;
uniform float dust_scale = 1.0;
uniform float dust_ceiling = -1.0;

uint hash(uint x) {
	x = (x ^ (x >> 16u)) * 2246822519u;
	x = (x ^ (x >> 13u)) * 3266489917u;
	return x ^ (x >> 16u);
}
float rnd(uint seed) { return float(hash(seed) & 65535u) / 65535.0; }

mat3 turn(vec3 axis, float angle) {
	float c = cos(angle), s = sin(angle), k = 1.0 - c;
	return mat3(
		vec3(c + axis.x * axis.x * k, axis.y * axis.x * k + axis.z * s, axis.z * axis.x * k - axis.y * s),
		vec3(axis.x * axis.y * k - axis.z * s, c + axis.y * axis.y * k, axis.z * axis.y * k + axis.x * s),
		vec3(axis.x * axis.z * k + axis.y * s, axis.y * axis.z * k - axis.x * s, c + axis.z * axis.z * k));
}

// A placa roda no plano da lente. A diagonal limita seu alcance vertical
// mesmo quando a câmera está inclinada.
void cap_dust(inout vec3 at, inout float size) {
	size = min(size, dust_ceiling * 0.69);
	float radius = size * 0.708;
	at.y = clamp(at.y, floor_y + radius, floor_y + dust_ceiling - radius);
}

void start() {
	uint s = NUMBER * 7919u + RANDOM_SEED * 13u;
	float a = rnd(s) * TAU;
	float u = rnd(s + 1u), v = rnd(s + 2u), w = rnd(s + 3u);
	vec3 origin = EMISSION_TRANSFORM[3].xyz;
	vec3 dir = vec3(cos(a), 0.0, sin(a));
	vec3 at = origin;
	vec3 velocity = vec3(0.0);
	float life = 1.0;
	float size = 1.0;
	float wait = 0.0;
	// O anel abre desigual: uns gomos correm, outros ficam.
	float phase = rnd(RANDOM_SEED + 91u) * TAU;
	float lobe = 0.62 + 0.38 * sin(a * 3.0 + phase) * sin(a * 5.0 - phase * 1.7) + 0.22 * (u - 0.5);
	if (kind == 0) {
		at += dir * (0.25 + 0.55 * u) * power;
		velocity = dir * (5.5 + 8.5 * v) * lobe * power + vec3(0.0, 0.25 + 0.9 * w, 0.0);
		life = 2.0 + 1.6 * w;
		size = (0.75 + 0.5 * u) * power;
	} else if (kind == 1) {
		at += dir * (0.55 * u) * power;
		velocity = vec3(0.0, (4.5 + 9.0 * v) * sqrt(power), 0.0) + dir * (0.5 + 1.7 * w);
		life = 2.4 + 1.8 * w;
		size = (0.95 + 0.65 * u) * power;
		wait = 0.035 * u * 3.0;
	} else if (kind == 2) {
		at += dir * (0.2 + 0.9 * u) * power + vec3(0.0, 0.12, 0.0);
		velocity = dir * (2.2 + 8.0 * v * v) * sqrt(power) + vec3(0.0, (3.4 + 7.5 * w) * sqrt(power), 0.0);
		velocity += heading * spread * (2.0 + 5.0 * u);
		life = 9.0 + 2.5 * u;
		float big = rnd(s + 5u);
		size = (0.07 + 0.42 * big * big * big) * (0.75 + 0.35 * power);
		wait = stagger * rnd(s + 9u);
	} else if (kind == 3) {
		vec3 loose = normalize(vec3(u - 0.5, v - 0.35, w - 0.5));
		vec3 axis = normalize(heading + loose * spread);
		float speed = (4.0 + 13.0 * rnd(s + 5u) * rnd(s + 6u)) * power;
		at += loose * (0.08 + 0.26 * rnd(s + 11u)) * min(power, 1.2);
		velocity = axis * speed;
		life = 0.28 + 0.75 * rnd(s + 7u) * rnd(s + 8u);
		size = 0.0065 + 0.0115 * rnd(s + 9u);
		wait = stagger * rnd(s + 10u);
	} else if (kind == 4) {
		vec3 along = normalize(heading);
		vec3 across = normalize(cross(along, vec3(0.0, 1.0, 0.0)));
		float side = v < 0.5 ? -1.0 : 1.0;
		at += along * (u - 0.5) * span + across * side * 0.3 * w;
		velocity = across * side * (1.4 + 3.6 * w) * power + along * (rnd(s + 5u) - 0.5) * 1.4 + vec3(0.0, 0.2 + 0.5 * rnd(s + 6u), 0.0);
		life = 2.4 + 1.8 * rnd(s + 7u);
		size = (1.0 + 0.6 * rnd(s + 8u)) * power;
		wait = stagger * abs(u - 0.5) * 2.0;
	} else if (kind == 5) {
		at += dir * (0.4 + 6.5 * u) * power + vec3(0.0, span * (0.86 + 0.14 * v), 0.0);
		velocity = vec3(0.0, -(1.5 + 3.0 * w), 0.0);
		life = 6.0;
		size = 0.035 + 0.11 * rnd(s + 5u) * rnd(s + 6u);
		wait = 0.55 * rnd(s + 7u);
	} else if (kind == 7) {
		at += dir * (0.9 * u) * power;
		velocity = vec3(0.0, (1.2 + 2.4 * v) * sqrt(power), 0.0) + dir * (0.6 + 1.3 * w);
		life = 3.2 + 1.0 * w;
		size = (1.5 + 1.0 * u) * power;
		wait = 0.10 * u;
	} else if (kind == 8) {
		vec3 along = normalize(heading);
		vec3 across = normalize(cross(along, vec3(0.0, 1.0, 0.0)));
		at += along * (u - 0.5) * span * 2.0 + across * (w - 0.5) * span * 0.8 + vec3(0.0, 0.15 + 1.7 * v, 0.0);
		velocity = vec3((rnd(s + 5u) - 0.5) * 0.7, 0.5 + 1.7 * rnd(s + 6u), (rnd(s + 7u) - 0.5) * 0.7);
		life = 1.3 + 1.2 * rnd(s + 8u);
		size = 0.010 + 0.016 * rnd(s + 9u);
	} else {
		at += dir * (0.15 + 0.35 * u) * power;
		velocity = dir * (1.6 + 2.8 * v) * power + heading * spread + vec3(0.0, 0.35 + 0.7 * w, 0.0);
		life = 0.85 + 0.75 * w;
		size = (0.42 + 0.3 * u) * power;
	}
	life *= dust_scale;
	size *= sqrt(dust_scale);
	velocity.y *= dust_scale;
	if (kind == 0 || kind == 4 || kind == 6) at.y = floor_y + size * 0.36;
	if (kind == 1 || kind == 7) at.y = floor_y + size * 0.4;
	if (dust_ceiling > 0.0) cap_dust(at, size);
	TRANSFORM = mat4(vec4(size, 0.0, 0.0, 0.0), vec4(0.0, size, 0.0, 0.0), vec4(0.0, 0.0, size, 0.0), vec4(at, 1.0));
	VELOCITY = velocity;
	CUSTOM = vec4(a, life, (rnd(s + 21u) - 0.5) * 9.0, -wait);
	COLOR = vec4(rnd(s + 31u), rnd(s + 32u), opacity, 1.0);
	if (kind == 2 || kind == 5) COLOR = vec4(vec3(0.78 + 0.22 * rnd(s + 31u)), 1.0);
}

void process() {
	CUSTOM.w += DELTA;
	float age = CUSTOM.w;
	float life = CUSTOM.y;
	if (age < 0.0) {
		COLOR.a = 0.0;
	} else if (age >= life) {
		ACTIVE = false;
	} else {
		if (kind != 2 && kind != 5) COLOR.a = 1.0;
		uint s = NUMBER * 7919u + RANDOM_SEED * 13u;
		vec3 at = TRANSFORM[3].xyz;
		if (kind == 2 || kind == 5) {
			float big = kind == 2 ? rnd(s + 5u) : rnd(s + 5u) * rnd(s + 6u);
			float size = kind == 2 ? (0.07 + 0.42 * big * big * big) * (0.75 + 0.35 * power) : 0.035 + 0.11 * big;
			vec3 shape = vec3(1.0, 0.42 + 0.5 * rnd(s + 41u), 0.65 + 0.5 * rnd(s + 42u));
			float rest = floor_y + size * shape.y * 0.42;
			VELOCITY.y -= 17.0 * DELTA;
			at += VELOCITY * DELTA;
			if (at.y < rest) {
				at.y = rest;
				if (VELOCITY.y < -1.1 && kind == 2) {
					VELOCITY = vec3(VELOCITY.x * 0.58, -VELOCITY.y * 0.33, VELOCITY.z * 0.58);
					CUSTOM.z *= 0.55;
				} else {
					VELOCITY = vec3(0.0);
					CUSTOM.z = 0.0;
					if (kind == 5) ACTIVE = false;
				}
			}
			CUSTOM.x += CUSTOM.z * DELTA;
			vec3 axis = normalize(vec3(rnd(s + 43u) - 0.5, rnd(s + 44u) - 0.5, rnd(s + 45u) - 0.5) + vec3(0.001));
			size *= 1.0 - smoothstep(life - 0.7, life, age);
			mat3 basis = turn(axis, CUSTOM.x);
			TRANSFORM = mat4(vec4(basis[0] * size * shape.x, 0.0), vec4(basis[1] * size * shape.y, 0.0), vec4(basis[2] * size * shape.z, 0.0), vec4(at, 1.0));
		} else if (kind == 3) {
			VELOCITY.y -= 12.0 * DELTA;
			VELOCITY *= exp(-1.1 * DELTA);
			at += VELOCITY * DELTA;
			if (at.y < floor_y + 0.02 && VELOCITY.y < 0.0) {
				at.y = floor_y + 0.02;
				VELOCITY = vec3(VELOCITY.x * 0.6, -VELOCITY.y * 0.38, VELOCITY.z * 0.6);
			}
			float speed = length(VELOCITY);
			vec3 forward = VELOCITY / max(speed, 0.001);
			vec3 side = normalize(cross(forward, vec3(0.31, 0.9, 0.17)));
			float width = length(TRANSFORM[0].xyz);
			float reach = clamp(speed * 0.026, 0.035, 0.44);
			TRANSFORM = mat4(vec4(side * width, 0.0), vec4(forward * reach, 0.0), vec4(cross(side, forward) * width, 0.0), vec4(at, 1.0));
		} else if (kind == 8) {
			// Cinza quente: sobe devagar, ondula e esfria.
			VELOCITY.y += 0.5 * DELTA;
			VELOCITY.xz += vec2(sin(age * 3.1 + CUSTOM.x), cos(age * 2.3 + CUSTOM.x * 1.7)) * 0.9 * DELTA;
			at += VELOCITY * DELTA;
			float speed = length(VELOCITY);
			vec3 forward = VELOCITY / max(speed, 0.001);
			vec3 side = normalize(cross(forward, vec3(0.31, 0.2, 0.17)));
			float width = length(TRANSFORM[0].xyz);
			float reach = clamp(speed * 0.05, 0.03, 0.12);
			TRANSFORM = mat4(vec4(side * width, 0.0), vec4(forward * reach, 0.0), vec4(cross(side, forward) * width, 0.0), vec4(at, 1.0));
		} else {
			float t = age / life;
			float drag = kind == 1 ? 1.5 : kind == 4 ? 1.9 : kind == 0 ? 1.55 : kind == 7 ? 0.9 : 3.0;
			VELOCITY *= exp(-drag * DELTA);
			VELOCITY.y += (kind == 1 ? 0.55 : kind == 7 ? 0.35 : 0.16) * DELTA;
			at += VELOCITY * DELTA;
			float base = length(TRANSFORM[0].xyz) / (1.0 + 0.0001);
			float grow = kind == 1 ? 0.8 : kind == 4 ? 0.6 : kind == 6 ? 1.5 : kind == 7 ? 0.45 : kind == 0 ? 0.7 : 1.0;
			float size = base * (1.0 + grow * DELTA * (1.0 - t));
			if (kind != 1 && kind != 7) at.y = max(at.y, floor_y + size * 0.36);
			if (dust_ceiling > 0.0) cap_dust(at, size);
			TRANSFORM = mat4(vec4(size, 0.0, 0.0, 0.0), vec4(0.0, size, 0.0, 0.0), vec4(0.0, 0.0, size, 0.0), vec4(at, 1.0));
			CUSTOM.x += CUSTOM.z * 0.03 * DELTA;
		}
	}
}
