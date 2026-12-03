shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
uniform float life = 0.;
uniform sampler2D noise_map : repeat_enable,filter_linear_mipmap;
void fragment(){
	float billow=texture(noise_map,vec2(UV.x*9.,UV.y*.37-life*.65)).a;
	float edge=sin(UV.y*PI);
	ALBEDO=mix(vec3(.12,.115,.105),vec3(.39,.37,.34),billow);
	ALPHA=edge*edge*smoothstep(.19,.66,billow)*(1.-smoothstep(.20,1.,life))*.60;
}
