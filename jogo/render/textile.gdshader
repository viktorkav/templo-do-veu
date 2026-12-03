shader_type spatial;
render_mode cull_disabled;
global uniform float veil_clock;
uniform sampler2D relief : repeat_enable, filter_linear_mipmap;
varying vec3 world;
void vertex(){
	float loose=1.-smoothstep(1.35,4.7,VERTEX.y);
	VERTEX.z += loose*(sin(veil_clock*1.4+VERTEX.x*3.4)*.042+sin(veil_clock*.84+VERTEX.y*4.2)*.025);
	world=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
}
void fragment(){
	float grain=texture(relief,world.xy*vec2(3.,.35)).b;
	float hems=1.-smoothstep(.012,.035,abs(abs(dot(world.xz-MODEL_MATRIX[3].xz,normalize(MODEL_MATRIX[0].xz)))-.57));
	vec3 dye=mix(vec3(.057,.016,.011),vec3(.135,.047,.025),grain);
	ALBEDO=mix(dye,vec3(.18,.11,.046),hems*.72);
	ROUGHNESS=.92;
	BACKLIGHT=vec3(.10,.044,.021);
}
