uniform sampler2DArray surroundings : source_color, filter_linear_mipmap, repeat_disable;

// Matches the four camera positions, face order and up axes in water_probes.gd.
vec3 local_reflection(vec3 origin, vec3 ray, float probe_id, float lod) {
	vec3 capture_at = vec3(mod(probe_id,2.)<.5 ? -9.2 : 9.2, 2.1, probe_id<1.5 ? 55. : -12.);
	vec3 bounds = mix(vec3(-35.,-2.,-63.),vec3(35.,58.,98.),step(vec3(0.),ray));
	vec3 times=(bounds-origin)/(sign(ray)*max(abs(ray),vec3(.0001))+vec3(.000001));
	vec3 d=origin+ray*max(.02,min(min(times.x,times.y),times.z))-capture_at;
	vec3 a=abs(d);
	float face; vec2 uv;
	if(a.x>=a.y && a.x>=a.z){
		face=d.x>0. ? 0. : 1.;
		uv=vec2(d.x>0. ? d.z : -d.z,-d.y)/a.x;
	} else if(a.y>=a.z){
		face=d.y>0. ? 2. : 3.;
		uv=vec2(-d.x,d.y>0. ? d.z : -d.z)/a.y;
	} else{
		face=d.z>0. ? 4. : 5.;
		uv=vec2(d.z>0. ? -d.x : d.x,-d.y)/a.z;
	}
	vec3 sample_rgb=textureLod(surroundings,vec3(clamp(uv*.5+.5,0.,1.),probe_id*6.+face),lod).rgb;
	#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	sample_rgb=pow(max(sample_rgb,vec3(0.0)),vec3(2.2));
	#endif
	return sample_rgb*3.;
}
vec3 box_reflection(vec3 p, vec3 ray, float lod){
	float bank=step(0.,p.x);
	float crossfade=smoothstep(18.,43.,p.z);
	if(crossfade<=0.) return local_reflection(p,ray,bank+2.,lod);
	if(crossfade>=1.) return local_reflection(p,ray,bank,lod);
	vec3 far_bank=local_reflection(p,ray,bank+2.,lod);
	vec3 near_bank=local_reflection(p,ray,bank,lod);
	return mix(far_bank,near_bank,crossfade);
}
