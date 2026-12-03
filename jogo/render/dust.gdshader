shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, blend_add;
// Up to six beams (foot xyz + radius at the floor, direction toward the opening).
uniform vec4 beam_foot[6];
uniform vec3 beam_axis[6];
uniform vec3 beam_tint : source_color = vec3(1.,.9,.78);
varying float lit;
varying float near_fade;
void vertex() {
	float scale=length(MODEL_MATRIX[0].xyz);
	vec3 at=MODEL_MATRIX[3].xyz;
	float cam_dist=length(CAMERA_POSITION_WORLD-at);
	near_fade=smoothstep(2.4,6.5,cam_dist);
	lit=0.;
	for(int i=0;i<6;i++){
		vec3 rel=at-beam_foot[i].xyz;
		float along=dot(rel,beam_axis[i]);
		float off=length(rel-beam_axis[i]*along)/max(1.,beam_foot[i].w*mix(1.,.35,clamp(along/70.,0.,1.)));
		lit=max(lit,(1.-smoothstep(.35,1.,off))*step(0.,along));
	}
	// A mote inside a beam is larger on screen because it scatters toward the eye.
	scale*=1.+.55*lit;
	MODELVIEW_MATRIX=VIEW_MATRIX*mat4(INV_VIEW_MATRIX[0]*scale,INV_VIEW_MATRIX[1]*scale,INV_VIEW_MATRIX[2]*scale,MODEL_MATRIX[3]);
}
void fragment() {
	float r=length(UV-.5)*2.;
	ALBEDO=mix(vec3(.24,.28,.34),beam_tint*1.35,lit);
	ALPHA=(1.-smoothstep(.08,1.,r))*mix(.18,.48,lit)*near_fade;
}
