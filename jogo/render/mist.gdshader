shader_type fog;
global uniform float veil_clock;
uniform sampler2D drift : repeat_enable, filter_linear_mipmap;
// Density in the engine's fog units: about one is a bank that hides the far shore.
uniform float thickness = .95;
uniform vec3 tint : source_color = vec3(.50,.58,.68);
// What the mist returns of the vault overhead once it is thick enough to hide the water.
uniform float glow = .11;
uniform vec3 lens = vec3(0.,-900.,0.);
void fog() {
	vec2 p=WORLD_POSITION.xz;
	// Two slow sheets of different scale slide over each other and leave clear lanes.
	float wide=texture(drift,p*.017+vec2(.0026,.0014)*veil_clock).a;
	float small=texture(drift,p*.049-vec2(.0038,.0021)*veil_clock).b;
	float patches=smoothstep(.30,.74,wide*.62+small*.38);
	// Densest a hand above the water, gone at head height; the banks stand a little taller.
	float rise=smoothstep(0.,.14,UVW.y)*pow(max(0.,1.-UVW.y),mix(3.2,1.5,patches));
	vec2 edge=smoothstep(vec2(0.),vec2(.06),UVW.xz)*smoothstep(vec2(0.),vec2(.06),1.-UVW.xz);
	float near=smoothstep(2.5,12.,distance(WORLD_POSITION,lens));
	// On the dais it stays a thin skin: the fight and the marks it leaves must read.
	float dais=mix(.30,1.,smoothstep(16.,25.,length(p)));
	float amount=patches*rise*edge.x*edge.y*near*dais;
	DENSITY=thickness*amount;
	ALBEDO=tint;
	EMISSION=tint*glow;
}
