shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx;
global uniform float veil_clock;
#include "res://render/cosmos.gdshaderinc"
#include "res://render/water_box.gdshaderinc"
uniform sampler2D waves : filter_linear_mipmap_anisotropic, repeat_enable;
uniform int reflection_mode = 1;
uniform vec4 footsteps[4];
uniform vec3 hearth[6];
uniform sampler2D shore_map : filter_linear, repeat_disable;
uniform bool baked_banks = false;
uniform vec4 shock = vec4(0.,0.,0.,-100.);
uniform float glow_pulse = 0.0;
// The colossal pillars stand inside the baked box, where a box-projected capture cannot
// place them. Each is met directly: centre xz, shaft radius, height of the capital.
uniform vec4 pillars[14];
uniform vec3 key_from = vec3(0.,1.,0.);
uniform vec3 key_light = vec3(1.,.87,.76);
uniform vec3 fill_from = vec3(0.,1.,0.);
uniform vec3 fill_light = vec3(.54,.63,1.);
varying vec3 world;

vec4 pillar_mirror(vec3 origin, vec3 ray) {
	vec2 d=ray.xz;
	float a=dot(d,d);
	if(a<.00002) return vec4(0.);
	float nearest=1e6;
	vec2 normal=vec2(0.);
	float cover=0.;
	for(int i=0;i<14;i++){
		vec2 oc=origin.xz-pillars[i].xy;
		float b=dot(oc,d);
		if(b>=0.) continue;
		float reach=dot(oc,oc);
		// A stepped drum carries the shaft: wider below six metres.
		for(int part=0;part<2;part++){
			float r=pillars[i].z*(part==0 ? 1. : 1.56);
			float disc=b*b-a*(reach-r*r);
			if(disc<=0.) continue;
			float root=sqrt(disc);
			float t=(-b-root)/a;
			float y=origin.y+ray.y*t;
			if(t>0. && t<nearest && y<(part==0 ? pillars[i].w : 6.2)){
				nearest=t;
				normal=(oc+d*t)/r;
				// The silhouette softens over the last fraction of the chord.
				cover=smoothstep(0.,.30,root/(r*sqrt(a)));
			}
		}
	}
	if(nearest>1e5) return vec4(0.);
	vec3 n=vec3(normal.x,0.,normal.y);
	float height=origin.y+ray.y*nearest;
	// The far side of a shaft is lit by what the nave returns: neutral, a little colder high up.
	vec3 lit=key_light*max(0.,dot(n,key_from))*.28+fill_light*max(0.,dot(n,fill_from))*.025+vec3(.028,.030,.035);
	// Courses and stains break the shaft; soot and damp darken the foot.
	float mottle=texture(waves,vec2(atan(n.z,n.x)*.55,height*.085)).r;
	float course=.88+.12*smoothstep(.42,.58,fract(height*.52+mottle*.4));
	vec3 stone=vec3(.24,.23,.24)*mix(.26,1.,smoothstep(-.7,8.5,height))*(.72+.56*mottle)*course;
	// Distance takes the rest toward the cold air of the nave.
	vec3 seen=mix(vec3(.006,.008,.013),stone*lit,exp(-nearest*.016));
	return vec4(seen,cover*.82);
}

// Kerbs, banks and plinths stand too close to the water for the baked box to place
// them, and left a band without a reflection under each one. The mirror ray is marched
// over the baked height of the stone (blue of shore_map, up to 4 m above the water).
vec4 bank_mirror(vec3 origin, vec3 ray) {
	float run=length(ray.xz);
	if(run<.05) return vec4(0.);
	vec2 dir=ray.xz/run;
	float rise=ray.y/run;
	float t=.22;
	for(int i=0;i<7;i++){
		vec2 at=origin.xz+dir*t;
		float stone=textureLod(shore_map,(at+vec2(46.,78.))/vec2(92.,216.),0.).b*4.;
		float y=rise*t;
		if(stone>y+.03){
			// Pillars and cliffs start above the cast: they have their own reflection.
			if(stone>3.85) return vec4(0.);
			vec3 point=vec3(at.x,origin.y+y,at.y);
			vec3 lit=vec3(.040,.044,.054);
			for(int f=0;f<4;f++){
				vec3 to_fire=hearth[f]-point;
				float d2=dot(to_fire,to_fire);
				lit+=vec3(1.,.46,.20)*(.34/(1.+d2*.34))*(.35+.65*smoothstep(-.2,1.2,to_fire.y));
			}
			// Dark where the stone drinks from the pool, paler toward its dry top.
			vec3 body=vec3(.20,.18,.16)*mix(.36,1.,smoothstep(.05,.42,y));
			float edge=smoothstep(.03,.20,stone-y);
			return vec4(body*lit,edge);
		}
		t*=1.72;
	}
	return vec4(0.);
}

void vertex() {
	world=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
}
void fragment() {
	vec2 p=world.xz;
	float t=veil_clock;
	float distant=smoothstep(5.,60.,distance(CAMERA_POSITION_WORLD.xz,p));
	// Still cave water: a slow breath a few metres long under two fine, crossing ripples.
	vec2 breath=texture(waves,p*.061+vec2(.0031,-.0022)*t).rg-.5;
	vec2 fine=texture(waves,p*.57+vec2(.011,-.016)*t).rg-.5;
	fine+=(texture(waves,p.yx*.93+vec2(-.014,.009)*t).gr-.5)*.7;
	// A swell a couple of metres long bends the image; ripples a hand wide break it into
	// short strokes near the lens and average out with distance.
	float away=distance(CAMERA_POSITION_WORLD,world);
	vec2 swell=texture(waves,p*.173+vec2(-.0052,.0037)*t).rg-.5;
	vec2 chop=texture(waves,p*1.63+vec2(.019,-.025)*t).rg-.5;
	chop+=(texture(waves,p.yx*2.41+vec2(-.023,.016)*t).gr-.5)*.8;
	float close=1.-smoothstep(3.,30.,away);
	vec2 gradient=breath*.030+swell*.026+fine*mix(.034,.012,distant)+chop*.040*close;
	float front=t-shock.w;
	vec2 ripples=p-shock.xz;
	float distance_to_hit=length(ripples);
	float wave=distance_to_hit-9.*front;
	if(front>=0. && front<5.){
		gradient+=ripples/max(distance_to_hit,.03)*sin(wave*4.)*exp(-abs(wave)*.65)*shock.y*.18*(1.-smoothstep(1.,5.,front));
	}
	for(int i=0;i<4;i++){
		float age=t-footsteps[i].w;
		if(age<0. || age>2.4) continue;
		vec2 diff=p-footsteps[i].xz;
		float r=length(diff);
		float band=r-age*1.28;
		float envelope=exp(-10.*abs(band))*(1.-smoothstep(.2,2.4,age))*step(0.,age);
		gradient+=diff/max(r,.03)*cos(band*20.)*envelope*.089;
	}
	vec3 n=normalize(vec3(gradient.x,1.,gradient.y));
	NORMAL=normalize((VIEW_MATRIX*vec4(n,0.)).xyz);
	vec3 eye=normalize(CAMERA_POSITION_WORLD-world);
	vec3 reflected=reflect(-eye,n);
	reflected.y=abs(reflected.y);
	float facing=max(0.,dot(eye,n));
	float fresnel=.045+.955*pow(1.-facing,4.2);
	// Each fire leaves a long vertical trail: the mirror direction only has to be met
	// by the slow swell, so the trail bends and breaks but never turns into glitter.
	vec3 calm=normalize(vec3(breath.x*.055+fine.x*.006,1.,breath.y*.055+fine.y*.006));
	vec3 trails=vec3(0.);
	for(int i=0;i<4;i++){
		vec3 source=hearth[i]-world;
		float reach=length(source);
		vec3 ray=source/max(.03,reach);
		vec3 half_way=normalize(ray+eye);
		vec2 miss=half_way.xz/max(.02,half_way.y)-calm.xz/calm.y;
		float lobe=exp(-dot(miss,miss)/(.0011+.0016*distant));
		float flicker=.86+.14*sin(t*(8.3+float(i)*1.7)+float(i)*4.1);
		trails+=vec3(3.1,.86,.13)*lobe*flicker/(1.+reach*reach*.006);
	}
	vec2 banks=baked_banks ? texture(shore_map,(p+vec2(46.,78.))/vec2(92.,216.)).rg : vec2(0.,.8);
	float bank=baked_banks ? smoothstep(.62,.97,banks.r) : 1.-smoothstep(.05,1.25,abs(abs(p.x)-4.0));
	// Black where it is deep, a dull green-brown over the shallow shelf, a thin wet line at the stone.
	vec3 water_color=mix(vec3(.022,.030,.026),vec3(.004,.008,.011),smoothstep(.04,.75,banks.g));
	ALBEDO=mix(water_color,vec3(.050,.055,.048),.55*bank);
	// Dust and ash float in thin drift lines along the nave and gather against the
	// stone, where they dull the mirror. Each line is made of grains, so it is ragged.
	float stone_near=baked_banks ? banks.r : bank;
	vec2 drift=vec2(p.x*.94+p.y*.31,p.y*.33-p.x*.11);
	float lines=texture(waves,vec2(drift.x*.61,drift.y*.115)+vec2(.0004,-.0011)*t).b*.62+texture(waves,p*.071+vec2(.37,.11)).b*.38;
	float grains=texture(waves,p*1.07+vec2(.0030,.0014)*t).b*.6+texture(waves,p.yx*3.9-vec2(.004,.002)*t).b*.4;
	// Only where stone stands out of the water: a shelf a finger under the surface is not a shore.
	float lip=smoothstep(.92,.995,stone_near)*(baked_banks ? smoothstep(.020,.08,texture(shore_map,(p+vec2(46.,78.))/vec2(92.,216.)).b) : 1.);
	float film=smoothstep(.58,.64,lines+.04*stone_near)*smoothstep(.48,.62,grains)*.22;
	float scum=lip*smoothstep(.46,.62,grains+.10*lip)*.20;
	film=max(film,scum);
	film*=1.-.6*distant;
	// Wet scum at the stone stays dark wet mineral instead of a flat brown band.
	vec3 water_albedo=mix(ALBEDO,mix(vec3(.062,.060,.056),vec3(.020,.022,.021),smoothstep(0.,.2,scum)),film);
	METALLIC=0.;
	ROUGHNESS=mix(.040+.045*distant,.58,film);
	SPECULAR=.55;
	float mirror=1.-.65*film;
	vec3 water_emission=trails*(.35+.65*fresnel)*mirror;
	if(reflection_mode==1){
		SPECULAR=.32*mirror;
		float blur=.15+1.1*length(fine)*6.+.9*distant;
		vec4 pillar=pillar_mirror(world,reflected);
		vec3 image=mix(box_reflection(world,reflected,blur),pillar.rgb*1.65,pillar.a);
		if(baked_banks){
			vec4 shore=bank_mirror(world,reflected);
			image=mix(image,shore.rgb*2.4,shore.a);
		}
		water_emission+=image*fresnel*1.55*mirror;
	} else if(reflection_mode==0){
		SPECULAR=0.;
		water_emission+=cosmos_from_srgb(firmament(reflected,t))*fresnel*(1.+glow_pulse*.25);
	}
	#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	ALBEDO=pow(clamp(water_albedo*0.36,vec3(0.0),vec3(1.0)),vec3(1.0/2.2));
	vec3 wx=max(water_emission*1.08,vec3(0.0));
	vec3 wm=(wx*(2.51*wx+0.03))/(wx*(2.43*wx+0.59)+0.14);
	EMISSION=pow(clamp(wm,vec3(0.0),vec3(1.0)),vec3(1.0/2.2));
	#else
	ALBEDO=water_albedo;
	EMISSION=water_emission;
	#endif
}
