shader_type fog;
global uniform float veil_clock;
uniform sampler2D drift : repeat_enable, filter_linear_mipmap;
// Thin air that hangs between the colossal pillars and the rock of the nave. It catches
// a little of the cold light of the vault, so the walls behind it stand as a plane of
// depth with a shape instead of falling to black.
uniform float thickness = .075;
uniform vec3 tint : source_color = vec3(.42,.50,.62);
void fog() {
	vec3 p=WORLD_POSITION;
	// Tall slow banks: wide ones give the planes, narrow ones break their edge.
	float wide=texture(drift,p.zy*vec2(.0105,.019)+vec2(.0016,.0005)*veil_clock).a;
	float small=texture(drift,p.zy*vec2(.031,.047)-vec2(.0021,.0003)*veil_clock+p.x*.013).b;
	float banks=smoothstep(.22,.78,wide*.64+small*.36);
	vec3 edge=smoothstep(vec3(0.),vec3(.22,.10,.05),UVW)*smoothstep(vec3(0.),vec3(.10,.30,.05),1.-UVW);
	// Heavier near the water, thinning toward the galleries.
	float settle=mix(.30,1.,pow(max(0.,1.-UVW.y),1.5));
	DENSITY=thickness*mix(.35,1.,banks)*edge.x*edge.y*edge.z*settle;
	// No emission of its own: at this level the engine's fog buffer quantises it to a green
	// cast. The light comes from the fog-only lamps placed by stage_render.gd.
	ALBEDO=tint;
}
