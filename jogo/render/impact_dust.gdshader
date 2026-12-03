shader_type spatial;
render_mode cull_disabled, depth_draw_never, diffuse_burley;
uniform sampler2D noise_map : filter_linear_mipmap, repeat_enable;
varying float variation;
varying float opacity;
void vertex(){
	float scale = length(MODEL_MATRIX[0].xyz);
	variation=COLOR.r;
	opacity=COLOR.a;
	MODELVIEW_MATRIX=VIEW_MATRIX*mat4(INV_VIEW_MATRIX[0]*scale,INV_VIEW_MATRIX[1]*scale,INV_VIEW_MATRIX[2]*scale,MODEL_MATRIX[3]);
}
void fragment(){
	vec2 q=UV*2.-1.;
	float r2=dot(q,q);
	float n=texture(noise_map,UV*.73+vec2(variation,.31)).a;
	float edge=1.-smoothstep(.32+n*.28,.68+n*.31,r2);
	if(edge<.01) discard;
	float z=sqrt(max(.02,1.-r2));
	NORMAL=normalize(vec3(q.x,-q.y,z));
	ALBEDO=mix(vec3(.13,.135,.14),vec3(.35,.34,.32),n);
	ROUGHNESS=1.;
	BACKLIGHT=vec3(.07);
	EMISSION=ALBEDO*.09;
	ALPHA=edge*(.31+.32*n)*opacity;
}
