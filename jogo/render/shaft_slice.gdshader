shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
uniform vec3 tint : source_color = vec3(.49,.64,.8);
uniform sampler2D dust : repeat_enable, filter_linear_mipmap;
uniform float gain = 1.0;
global uniform float veil_clock;
varying float alignment;
void vertex(){
	vec3 center=MODEL_MATRIX[3].xyz;
	vec3 axis=MODEL_MATRIX[1].xyz;
	vec3 eye=normalize(CAMERA_POSITION_WORLD-center);
	vec3 cross_axis=cross(normalize(axis),eye);
	alignment=length(cross_axis);
	vec3 side=cross_axis/max(.001,alignment);
	vec3 world=center+axis*VERTEX.y+side*VERTEX.x*length(MODEL_MATRIX[0].xyz)*mix(.42,1.,UV.y);
	POSITION=PROJECTION_MATRIX*VIEW_MATRIX*vec4(world,1.);
}
void fragment(){
	float s=abs(UV.x*2.-1.);
	float feather=pow(max(0.,1.-s*s),2.2);
	float height=smoothstep(.01,.30,UV.y)*(1.-smoothstep(.55,1.,UV.y));
	// Broad uneven bands, never a single bright thread.
	float wide=texture(dust,vec2(UV.x*.23+veil_clock*.0005,UV.y*.05)).a;
	float narrow=texture(dust,vec2(UV.x*.71-veil_clock*.0008,UV.y*.09)).b;
	float breakup=.42+.58*smoothstep(.30,.70,wide*.7+narrow*.3);
	ALBEDO=tint;
	ALPHA=.150*gain*height*feather*breakup*smoothstep(.16,.72,alignment);
}
