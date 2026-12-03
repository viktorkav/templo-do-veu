uniform sampler2D galaxy : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D stars : source_color, filter_linear_mipmap, repeat_enable;
// Orientation written by render/bake/luz_do_ceu.gd (texturas/ceu.json): the core
// hangs over the idol and the band follows the nave.
uniform vec3 sky_centre = vec3(-.0998,.6985,-.7085);
uniform vec3 sky_along = vec3(-.2858,.6620,.6929);
uniform vec3 sky_pole = vec3(.9531,.2717,.1336);
// The vault has its own exposure: lanes deepen, the bulge rolls off before the scene tonemap.
uniform float sky_gain = 1.42;
uniform float sky_contrast = 1.16;
uniform float sky_shoulder = .95;
// Cold interstellar scatter that the JPEG panorama clips to black at high latitude.
uniform vec3 night_floor : source_color = vec3(.013,.016,.031);

vec3 cosmos_from_srgb(vec3 c) {
	#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	return pow(max(c, vec3(0.0)), vec3(2.2));
	#else
	return c;
	#endif
}

vec3 cosmos_to_display(vec3 c) {
	#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	vec3 x = max(c * 1.28, vec3(0.0));
	// ACES highlight compression to match Forward+ Environment(ACES, exposure=1.28).
	vec3 m = (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14);
	return pow(clamp(m, vec3(0.0), vec3(1.0)), vec3(1.0 / 2.2));
	#else
	return c;
	#endif
}

vec2 galactic_uv(vec3 ray) {
	return vec2(.5+atan(dot(ray,sky_along),dot(ray,sky_centre))/TAU,.5-asin(clamp(dot(ray,sky_pole),-1.,1.))/PI);
}

vec3 cloud_light(vec3 emission, float far_arm) {
	float l=dot(emission,vec3(.2126,.7152,.0722));
	// The arm opposite the core is several stops dimmer. Lift it so the band still
	// crosses the vault when the camera faces the entrance.
	vec3 cloud=emission*pow(max(l,.0004),sky_contrast-1.)*sky_gain*(1.+3.0*far_arm);
	float peak=max(cloud.r,max(cloud.g,cloud.b));
	// Compress only the top of the range. Hue and the dust lanes survive.
	return cloud*(sky_shoulder/(sky_shoulder+max(0.,peak-.34)));
}

// The picture of the vault is exposed apart from the light it sheds. cloud_light above is
// the exposure of the scene light (ambient cubemap, mirrored by render/bake/irradiancia.py);
// this is what the eye sees between the ribs, graded region by region on the same pixels
// of the survey: the bulge held about a stop lower so it stays gold instead of clipping
// to cream, the arms cooled toward blue, the faint gas at the edge of the band toward violet.
uniform float show_gain = .66;
uniform float show_knee = .15;
uniform float show_shoulder = .46;
uniform float show_floor = 2.6;
vec3 cloud_shown(vec3 emission, float far_arm, vec3 direction) {
	float l=dot(emission,vec3(.2126,.7152,.0722));
	float lon=atan(dot(direction,sky_along),dot(direction,sky_centre));
	float lat=asin(clamp(dot(direction,sky_pole),-1.,1.));
	float core=exp(-.5*(lon*lon/.085+lat*lat/.030));
	float rim=smoothstep(.05,.24,abs(lat));
	vec3 cloud=emission*pow(max(l,.0004),sky_contrast-1.)*show_gain*(1.+3.0*far_arm);
	// The survey's own hue, stretched: more where the light is faint and the eye reads colour.
	float grey=dot(cloud,vec3(.2126,.7152,.0722));
	cloud=max(vec3(0.),mix(vec3(grey),cloud,mix(1.55,1.12,core)));
	cloud*=mix(mix(vec3(.62,.80,1.26),vec3(.90,.66,1.24),rim),vec3(1.05,.90,.72),core);
	float peak=max(cloud.r,max(cloud.g,cloud.b));
	return cloud/(1.+max(0.,peak-show_knee)/show_shoulder);
}

vec3 layered_sky(vec3 ray, float seconds, vec2 parallax) {
	vec3 direction=normalize(ray);
	vec2 uv=galactic_uv(direction);
	vec2 drift=vec2(seconds*.0000014,0.);
	float far_arm=smoothstep(.55,-.85,dot(direction,sky_centre));
	vec3 emission=cosmos_from_srgb(texture(galaxy,uv+drift+parallax).rgb);
	// A wide halo from a low mip keeps the gas luminous around the lanes.
	vec3 halo=cosmos_from_srgb(textureLod(galaxy,uv+drift,5.5).rgb);
	vec3 star=cosmos_from_srgb(texture(stars,uv+drift).rgb);
	float peak=max(star.r,max(star.g,star.b));
	float glare=dot(emission,vec3(.2126,.7152,.0722));
	// Faint catalogue sources over the bright bulge read as sand. Keep the crisp ones.
	star*=smoothstep(.010,.085,peak)*(1.-.80*smoothstep(.10,.50,glare));
	// Away from the band the vault keeps a faint cold gradient instead of a flat black.
	float latitude=abs(dot(direction,sky_pole));
	// The picture keeps more of that floor than the light does: the darkest of the frame
	// is a deep blue night with stars on it, not a hole.
	vec3 nf=cosmos_from_srgb(night_floor);
	vec3 depth=nf*show_floor*(1.+2.4*exp(-latitude*2.6));
	vec3 linear_sky=cloud_shown(emission,far_arm,direction)+cloud_shown(halo,0.,direction)*.30+depth+star*(1.75+3.1*peak*peak);
	return cosmos_to_display(linear_sky);
}

// Mip-blurred cloud for ambient light and broad reflections: no stars, no aliasing.
vec3 sky_glow(vec3 ray, float lod) {
	vec3 direction=normalize(ray);
	float far_arm=smoothstep(.55,-.85,dot(direction,sky_centre));
	vec3 linear_glow=cloud_light(cosmos_from_srgb(textureLod(galaxy,galactic_uv(direction),lod).rgb),far_arm)+cosmos_from_srgb(night_floor);
	return cosmos_to_display(linear_glow);
}

vec3 firmament(vec3 direction,float seconds) {
	return layered_sky(direction,seconds,vec2(0.));
}
