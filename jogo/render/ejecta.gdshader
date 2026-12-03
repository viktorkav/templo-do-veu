shader_type particles;
render_mode disable_force, disable_velocity;
uniform int kind = 0; // ground dust, bouncing rock, hot bronze, ceiling grit, inward drift
uniform float ceiling_m = 43.;
uniform float loft=1.;
uniform float power = 1.0;
uint hash(uint x) {
	x = (x ^ (x >> 16u)) * 2246822519u;
	x = (x ^ (x >> 13u)) * 3266489917u;
	return x ^ (x >> 16u);
}
float sample01(uint seed) { return float(hash(seed) & 65535u) / 65535.; }
void start() {
	uint s = NUMBER + RANDOM_SEED;
	float a = sample01(s) * TAU;
	float v = sample01(s + 11u);
	float h = sample01(s + 29u);
	CUSTOM = vec4(a, v, h, 0.);
	COLOR = vec4(vec3(sample01(s + 53u)),1.);
}
void process() {
	CUSTOM.w += DELTA;
	float t = CUSTOM.w + .024;
	float a = CUSTOM.x, v = CUSTOM.y, h = CUSTOM.z;
	vec2 dir = vec2(cos(a),sin(a));
	float radius, y, size;
	if (kind == 0) {
		radius = (.45 + v*.35 +(1.-exp(-t*5.0))*(2.75+1.5*v))*power;
		y = .18 + (1.-exp(-t*2.))*(.3+2.5*h)*power*loft;
		size = (.34 + h*.49 + t*.56)*power;
	} else if (kind == 4) {
		radius = (1.15+4.*v)*(1.-clamp(t/LIFETIME,0.,1.));
		y = .10 + sin(clamp(t/LIFETIME,0.,1.)*PI)*(.16+h*.5);
		size = .24 + h*.48;
	} else if (kind == 3) {
		radius = (.4+v*5.8)*power;
		y = max(.06, ceiling_m*(.88+h*.12)-t*(3.+v*3.)-4.9*t*t);
		size = .037+h*.10;
	} else {
		float up = (3.2 + h*6.5)*power;
		float flight = 2.*up/19.;
		float rebound = min(max(0.,t-flight),flight*.36);
		y = max(.0, up*t-9.5*t*t) + max(.0,up*.36*rebound-9.5*rebound*rebound);
		radius = (.14 + (2.+6.5*v)*min(t,flight) + (1.+v)*rebound)*power;
		size = (kind == 1 ? .105 + .22*h*h : .014 + h*.025)*power;
		if(kind == 1) size *= 1.-smoothstep(.80,1.,t/LIFETIME);
		y += size*.33;
	}
	vec3 origin = EMISSION_TRANSFORM[3].xyz + vec3(dir.x*radius,y,dir.y*radius);
	float spin = a + (kind == 1 ? min(t,1.)*(3.+v*5.) : 0.);
	TRANSFORM = mat4(vec4(cos(spin)*size,0.,sin(spin)*size,0.),vec4(0.,size,0.,0.),
		vec4(-sin(spin)*size,0.,cos(spin)*size,0.),vec4(origin,1.));
	if (kind == 2){
		vec3 velocity=normalize(vec3(dir.x*(2.+6.5*v)*power,(3.2+h*6.5)*power-19.*t,dir.y*(2.+6.5*v)*power));
		vec3 side=normalize(cross(velocity,vec3(0.,1.,0.)));
		TRANSFORM[0]=vec4(side*size,0.);
		TRANSFORM[1]=vec4(velocity*size*1.7,0.);
		TRANSFORM[2]=vec4(cross(side,velocity)*size,0.);
	}
	COLOR.a = 1.-smoothstep(.45,1.,t/LIFETIME);
}
