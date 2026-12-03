shader_type canvas_item;
render_mode unshaded;
uniform sampler2D scene : hint_screen_texture, repeat_disable, filter_linear;
uniform bool heat = false;
uniform float amplitude = 0.;
uniform float clock = 0.;
void fragment(){
	vec2 q=UV*2.-1.;
	float edge=1.-smoothstep(.30,1.,dot(q,q));
	vec2 uv=SCREEN_UV;
	if(heat){
		float swirl=sin(q.y*11.-clock*6.1+sin(q.x*5.+clock*2.))*sin(q.y*6.+clock*1.7);
		uv+=SCREEN_PIXEL_SIZE*vec2(swirl*2.3,sin(q.x*6.+clock*3.1)*.68)*edge*amplitude;
		COLOR=textureLod(scene,uv,0.);
	} else {
		vec2 offset=q*(.0016*amplitude*edge);
		vec3 c=textureLod(scene,uv,0.).rgb*.40;
		c+=textureLod(scene,uv-offset,0.).rgb*.30;
		c+=textureLod(scene,uv-offset*2.,0.).rgb*.20;
		c+=textureLod(scene,uv-offset*3.,0.).rgb*.10;
		COLOR=vec4(c,1.);
	}
}
