shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled;
global uniform float veil_clock;
#include "res://render/cosmos.gdshaderinc"
uniform float pulse = 0.;
varying vec3 world_point;

void vertex() {
	world_point=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
}

void fragment() {
	vec3 ray=world_point-CAMERA_POSITION_WORLD;
	vec2 parallax=vec2(CAMERA_POSITION_WORLD.x,-CAMERA_POSITION_WORLD.z)*.000012;
	ALBEDO=layered_sky(ray,veil_clock,parallax)*(1.+pulse*.62);
}
