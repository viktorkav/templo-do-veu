shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx;
global uniform float veil_clock;
uniform sampler2D dye : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D stitches : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D orm : filter_linear_mipmap_anisotropic;
uniform sampler2D fibres : filter_linear_mipmap_anisotropic, repeat_enable;
// The baked bounce of the nave (render/probes.gd), so a banner far from any fire still
// answers the room instead of standing as a black cut-out.
uniform sampler3D bounce : filter_linear, repeat_disable;
uniform vec3 probe_lo;
uniform vec3 probe_span = vec3(1.);
uniform vec3 probe_dim = vec3(1.);
uniform float gi_gain = 0.;
varying vec3 local;
varying float batch;
varying vec3 room;
varying float fabric;
// Handed from fragment() to light().
varying float weave_share;
varying float thinness;
varying float creases;

void vertex(){
	local=VERTEX;
	batch=fract(sin(dot(MODEL_MATRIX[3].xz,vec2(2.17,3.91)))*1827.34);
	// The cloth hangs in front of the pole from a crossbar four metres up. Only a
	// standing banner moves; the one that fell lies still on the kerb.
	float pole=(1.-smoothstep(.10,.17,abs(VERTEX.x)))*(1.-smoothstep(-.05,.02,VERTEX.z));
	float hang=smoothstep(4.02,3.25,VERTEX.y)*smoothstep(.95,1.25,VERTEX.y)*(1.-pole);
	fabric=smoothstep(4.04,3.88,VERTEX.y)*smoothstep(.95,1.15,VERTEX.y)*(1.-pole);
	float upright=step(.7,normalize(MODEL_MATRIX[1].xyz).y);
	float t=veil_clock;
	float turn=batch*TAU;
	float low=smoothstep(4.0,1.2,VERTEX.y);
	// The draught of the nave: the whole cloth leans and comes back, and a slow
	// ripple travels down it. The tatters at the bottom move most.
	float swing=sin(t*.47+turn)*.050+sin(t*.83+turn*1.7)*.022;
	float ripple=sin(t*1.35+VERTEX.y*2.1+VERTEX.x*1.3+turn)*.020+sin(t*2.05-VERTEX.y*3.4+VERTEX.x*2.9+turn)*.008;
	float sway=hang*upright*(swing*low*low*1.5+ripple*(.25+low));
	VERTEX.z+=sway;
	VERTEX.x+=sway*.22*sin(VERTEX.y*1.7+turn);
	vec3 world=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	vec3 uvw=((world-probe_lo)/probe_span*(probe_dim-1.)+.5)/probe_dim;
	vec3 stored=textureLod(bounce,uvw,0.).rgb;
	room=stored*stored*gi_gain;
}

void fragment(){
	vec3 base=texture(dye,UV).rgb;
	#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	base=pow(max(base,vec3(0.0)),vec3(2.2));
	#endif
	vec3 packed=texture(orm,UV).rgb;
	vec4 speck=texture(fibres,UV*21.);
	// Everything that hangs below the crossbar is cloth, whatever colour the scan gave it.
	// Pole, crossbar, finial and foot keep the wood and bronze of the scan.
	float cloth=smoothstep(.35,.65,fabric);
	vec2 thread=UV*vec2(1080.,760.);
	vec2 weave=sin(thread*TAU)*clamp(1.-fwidth(thread)*1.75,0.,1.);
	float lint=(weave.x*.6+weave.y*.4)*.095+speck.b*.13;
	// Old wine-coloured dye, dark and with little chroma. The scan keeps its painted
	// detail as value only; the colour is laid over the hanging cloth itself, so the
	// streaks where the dye ran and the bleached patches cross the whole banner.
	float grey=dot(base,vec3(.27,.59,.14));
	float shade=clamp(grey/.26,.45,1.30);
	float streak=texture(fibres,vec2(local.x*.23+batch*5.,local.y*.055)).a;
	float blotch=texture(fibres,local.xy*.31+vec2(batch*3.,batch)).b;
	float worn=smoothstep(.34,.78,streak*.58+blotch*.42);
	vec3 wine=mix(vec3(.060,.024,.033),vec3(.150,.074,.078),worn);
	// Where the dye is gone the bare thread shows, a dirty grey-brown.
	float bare=smoothstep(.62,.90,blotch*.6+speck.a*.4)*mix(.25,.60,batch);
	wine=mix(wine,vec3(.125,.108,.100),bare);
	float grime=(1.-smoothstep(.2,2.6,local.y))*(.35+.45*speck.a);
	vec3 faded=wine*shade*(.82+lint)*mix(.86,1.12,batch)*(1.-.55*grime);
	vec3 final_albedo=mix(base*vec3(.30,.27,.25),faded*.88,cloth);
	ROUGHNESS=mix(packed.g,.93+lint*.2,cloth);
	METALLIC=packed.b*(1.-cloth);
	SPECULAR=mix(.5,.10,cloth);
	// The folds of the scan are only painted. Let them shut out direct light too.
	float fold=packed.r*sqrt(packed.r);
	AO=mix(packed.r,fold,cloth);
	vec3 n=texture(stitches,UV).rgb;
	n.xy+=weave*.038*cloth;
	NORMAL_MAP=clamp(n,0.,1.);
	// Carved folds read as resin: cloth takes them at lower relief and lets light wrap.
	NORMAL_MAP_DEPTH=mix(1.35,.80,cloth);
	vec3 final_emission=final_albedo*room*AO;
	#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	ALBEDO=pow(clamp(final_albedo,vec3(0.0),vec3(1.0)),vec3(1.0/2.2));
	EMISSION=pow(clamp(final_emission*1.35,vec3(0.0),vec3(1.0)),vec3(1.0/2.2));
	#else
	ALBEDO=final_albedo;
	EMISSION=final_emission;
	#endif
	// Cut individual threads where the imported silhouette already frays.
	float fringe=(1.-smoothstep(.25,1.9,local.y))*cloth;
	ALPHA=texture(dye,UV).a*(1.-fringe*smoothstep(.71,.86,speck.a));
	ALPHA_SCISSOR_THRESHOLD=.65;
	weave_share=cloth;
	// Light passes where the weave is worn through and along the torn lower half.
	thinness=cloth*clamp(.10+.30*worn+.45*bare+.40*(1.-smoothstep(1.2,2.9,local.y)),0.,1.)*(.35+.9*speck.b);
	creases=mix(1.,mix(1.,fold,.85),cloth);
}

void light(){
	float facing=dot(NORMAL,LIGHT);
	// Cloth has no hard terminator: light wraps a little past the edge of each fold.
	float wrap=.38*weave_share;
	float lit=clamp((facing+wrap)/(1.+wrap),0.,1.);
	// Next to a flame the dye keeps its own hue instead of turning the colour of the fire.
	float grey=dot(LIGHT_COLOR,vec3(.2126,.7152,.0722));
	vec3 tinted=mix(LIGHT_COLOR,vec3(grey),.58*weave_share);
	DIFFUSE_LIGHT+=tinted*ATTENUATION*lit*creases/PI;
	// Seen against the light, thin and torn cloth lets a dull red through.
	float through=clamp(-facing*.85+.15,0.,1.)*thinness;
	DIFFUSE_LIGHT+=tinted*ATTENUATION*through*vec3(.62,.25,.26)*creases/PI;
	// Finial, crossbar and studs keep a plain highlight.
	vec3 halfway=normalize(LIGHT+VIEW);
	float gloss=mix(120.,6.,ROUGHNESS);
	float shine=pow(max(0.,dot(NORMAL,halfway)),gloss)*(gloss+2.)/8.*max(0.,facing);
	SPECULAR_LIGHT+=LIGHT_COLOR*ATTENUATION*shine*mix(.02+.20*METALLIC,.004,weave_share)/PI;
}
