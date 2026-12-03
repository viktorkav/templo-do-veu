shader_type fog;
global uniform float veil_pulse;
global uniform float veil_clock;
uniform sampler2D dust : repeat_enable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(.48,.64,.78);
uniform float energy = .075;
uniform float gain = 3.0;
void fog() {
	vec2 section=(UVW.xz-.5)*2.;
	float height=1.-UVW.y;
	// The beam opens as it falls and loses its edge long before the floor.
	float radius=mix(.30,.99,height);
	float across=length(section)/radius;
	// Ribs split the light into uneven sheets that drift with the dust.
	float sheets=texture(dust,vec2(section.x*.9+section.y*.35,.31+veil_clock*.0015)).a;
	float grain=texture(dust,WORLD_POSITION.xz*.045+vec2(0.,WORLD_POSITION.y*.03-veil_clock*.004)).b;
	float rays=mix(.45,1.,smoothstep(.30,.68,sheets))*mix(.70,1.,grain);
	float soft=pow(max(0.,1.-across*across),1.6)*rays;
	float shape=soft*smoothstep(0.,.10,height)*(1.-smoothstep(.62,1.,height))*mix(1.,.55,height);
	DENSITY=.030*shape;
	ALBEDO=tint;
	EMISSION=tint*energy*gain*shape*(1.+2.4*veil_pulse);
}
