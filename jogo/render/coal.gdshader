shader_type spatial;
uniform sampler2D relief : repeat_enable, filter_linear_mipmap;
global uniform float veil_clock;
varying vec3 local;
varying vec3 facing;
varying float heat;
void vertex(){
	local=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	facing=normalize(MODEL_NORMAL_MATRIX*NORMAL);
	// Instance alpha carries how alive this hearth is.
	heat=INSTANCE_CUSTOM.r;
}
void fragment(){
	vec4 field=texture(relief,local.xz*2.3+local.y*.91);
	float ash=smoothstep(.42,.70,field.b);
	// Charcoal burns where air reaches it from below and in the cracks between lumps.
	float underside=smoothstep(.55,-.45,facing.y);
	float vein=smoothstep(.50,.69,field.a+.12*field.b);
	float breath=.78+.22*sin(veil_clock*(2.1+field.b*2.6)+local.x*13.+local.z*9.);
	// Seen from above a lump is black with ash on it; the glow shows in the gaps and
	// on the faces turned to the bed, in a grain finer than the lump.
	float grain=texture(relief,local.xz*17.+local.y*11.).a;
	float raw=clamp(underside*.70+vein*.62+(grain-.5)*.5-ash*.40-.34*smoothstep(.25,.9,facing.y),0.,1.);
	float burn=smoothstep(mix(.70,.34,heat),1.,raw)*breath*heat;
	ALBEDO=mix(vec3(.010,.009,.008),vec3(.105,.098,.092),ash*(.35+.65*smoothstep(.2,.9,facing.y)));
	ROUGHNESS=.94;
	SPECULAR=.12;
	EMISSION=mix(vec3(.80,.10,.008),vec3(2.3,.52,.045),burn*burn)*burn;
}
