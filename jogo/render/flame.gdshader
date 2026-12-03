shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, blend_add;
global uniform float veil_clock;
uniform sampler2D turbulence : filter_linear_mipmap, repeat_enable;
varying float offset;
varying float vigour;
void vertex(){
	offset=MODEL_MATRIX[3].x*1.31+MODEL_MATRIX[3].z*.72;
	// Each hearth breathes at its own pace.
	vigour=.86+.14*sin(veil_clock*(1.7+fract(offset)*1.1)+offset*5.);
}
void fragment() {
	vec2 p=vec2((UV.x-.5)*2.,1.-UV.y);
	float t=veil_clock*.78+offset;
	float y=p.y/vigour;
	// Two octaves rise at different speeds; the slow one bends the fast one.
	float slow=texture(turbulence,vec2(p.x*.31+offset,y*.42-t*.46)).a;
	vec2 warp=vec2((slow-.5)*.34*(.25+y),0.);
	float fast=texture(turbulence,vec2(p.x*.74,y*.95-t*1.05)+warp+offset*.37).b;
	float fine=texture(turbulence,vec2(p.x*1.9,y*2.3-t*1.9)+warp*2.+offset).a;
	float sway=(slow-.5)*(.16+y*.62)+sin(y*6.3-t*3.1)*y*.07;
	float across=abs(p.x-sway);
	// The bed is wide, the body tapers, the tips break into separate tongues.
	float body=mix(.66,.05,pow(clamp(y,0.,1.),.55));
	float fuel=1.-across/body;
	fuel+=(fast-.5)*(.75+2.1*y)+(fine-.5)*(.25+.7*y);
	fuel-=y*.38+y*y*.50;
	float tongues=smoothstep(.02,.42,fuel)*smoothstep(0.,.07,p.y)*(1.-smoothstep(.82,1.,y));
	float core=smoothstep(.55,1.05,fuel)*(1.-smoothstep(.10,.62,y));
	float heat=clamp(fuel*(1.15-y*.75),0.,1.);
	// Soot-red edge, orange body, pale core over the coals.
	vec3 colour=mix(vec3(1.25,.085,.006),vec3(3.1,.70,.055),smoothstep(.10,.55,heat));
	colour=mix(colour,vec3(4.6,2.25,.62),core);
	ALBEDO=colour;
	ALPHA=tongues*(.30+.36*heat);
}
