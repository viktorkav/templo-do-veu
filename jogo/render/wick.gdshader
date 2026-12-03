shader_type spatial;
render_mode unshaded, shadows_disabled;
global uniform float veil_clock;
varying float tip;
void vertex(){
	tip=clamp(VERTEX.y/.095+.5,0.,1.);
	float phase=dot(MODEL_MATRIX[3].xz,vec2(54.7,77.1));
	// Which wicks burn depends on the pile and on the wick: no two piles match.
	float alight=step(.38,fract(sin(phase*.731+float(INSTANCE_ID)*12.9898)*43758.5453));
	VERTEX*=alight;
	VERTEX.xz*=1.-tip*.72;
	VERTEX.x+=tip*tip*(.009*sin(veil_clock*9.+phase)+.004*sin(veil_clock*17.+phase));
	VERTEX.y*=.95+.10*sin(veil_clock*11.+phase);
}
void fragment(){
	ALBEDO=mix(vec3(7.4,4.5,1.7),vec3(4.9,.83,.055),tip);
}
