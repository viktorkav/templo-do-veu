shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, blend_add;
void vertex() {
	float scale=length(MODEL_MATRIX[0].xyz);
	MODELVIEW_MATRIX=VIEW_MATRIX*mat4(INV_VIEW_MATRIX[0]*scale,INV_VIEW_MATRIX[1]*scale,INV_VIEW_MATRIX[2]*scale,MODEL_MATRIX[3]);
}
void fragment() {
	vec2 p=(UV-.5)*2.;
	float glow=max(0.,1.-dot(p,p));
	ALBEDO=mix(vec3(1.16,.23,.025),vec3(3.5,1.62,.39),glow*glow);
	ALPHA=glow*glow*COLOR.a;
}
