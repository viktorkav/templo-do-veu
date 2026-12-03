shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
global uniform float veil_clock;
uniform sampler2D turbulence : filter_linear_mipmap, repeat_enable;
varying float seed;
varying float across_metres;
void vertex(){
	// Turn about the vertical axis only: the column keeps rising when seen from above.
	vec3 centre=MODEL_MATRIX[3].xyz;
	vec3 toward=CAMERA_POSITION_WORLD-centre;
	vec3 right=normalize(vec3(toward.z,0.,-toward.x)+vec3(.0001,0.,0.));
	seed=centre.x*.37+centre.z*.82;
	float tall=6.4*length(MODEL_MATRIX[1].xyz);
	float wide=length(MODEL_MATRIX[0].xyz);
	// The card is taller and twice as wide as the mesh, so the column has room to open.
	float h=(1.-UV.y)*tall*1.30;
	float t=veil_clock;
	// Hot air climbs in slow coils: the bends travel up with the smoke and widen with height.
	float coil=sin(h*.92-t*.62+seed)*.085*h+sin(h*.41-t*.33+seed*2.3)*.11*h;
	// The draught of the nave leans the whole column a little, never in a straight line.
	vec3 lean=vec3(.030,0.,-.019)*h*sqrt(h)+vec3(-.6,0.,.8)*.03*sin(h*.27+t*.21+seed)*h;
	across_metres=VERTEX.x*wide*2.1;
	vec3 base=centre-vec3(0.,.5*tall,0.);
	vec3 world=base+vec3(0.,h,0.)+right*(across_metres+coil)+lean;
	POSITION=PROJECTION_MATRIX*VIEW_MATRIX*vec4(world,1.);
}
void fragment(){
	float y=1.-UV.y;
	float t=veil_clock*.085+seed;
	float curl=texture(turbulence,vec2(UV.x*.33+t*.11,y*.52-t)).a;
	float billow=texture(turbulence,vec2(UV.x*.62-t*.17,y*.95-t*1.6)+curl*.21).b;
	float wisp=texture(turbulence,vec2(UV.x*1.9+curl*.35,y*2.3-t*2.9)).a;
	// A hand wide over the coals, more than two metres where it thins out.
	float spread=.060+.44*pow(y,.82);
	float across=abs(UV.x-.5-(curl-.5)*.30*y-(billow-.5)*.10)/spread;
	float column=exp(-across*across*2.6);
	// Rolls of denser smoke inside a soft body; the edge frays into wisps.
	float body=mix(.42,1.,smoothstep(.28,.72,billow*.66+wisp*.34));
	float fray=smoothstep(.10,.55,column+(wisp-.5)*.55*smoothstep(.2,.9,across));
	float fade=smoothstep(0.,.07,y)*pow(1.-y,1.25);
	float glow=exp(-y*9.5);
	// Grey with a little of the cold of the vault higher up; only the foot takes the fire.
	vec3 smoke=mix(vec3(.085,.080,.082),vec3(.115,.122,.140),smoothstep(.12,.75,y));
	ALBEDO=mix(smoke,vec3(.40,.13,.032),glow)+vec3(.9,.28,.05)*glow*glow*.45;
	ALPHA=column*fray*body*fade*.52;
}
