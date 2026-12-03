shader_type canvas_item;
render_mode unshaded;
void fragment(){
	vec2 p=UV-.5;
	float vignette=smoothstep(.12,.53,dot(p,p));
	float grain=fract(52.9829189*fract(dot(FRAGCOORD.xy+floor(TIME*23.), vec2(.06711056,.00583715))));
	COLOR=vec4(.014,.022,.042,vignette*.18+grain*.012);
}
