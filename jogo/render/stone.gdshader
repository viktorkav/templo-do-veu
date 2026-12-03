shader_type spatial;
render_mode specular_schlick_ggx;
#include "res://render/water_box.gdshaderinc"
uniform bool local_reflections = false;
uniform sampler2D bedding : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D stains : filter_linear_mipmap, repeat_disable;
uniform sampler3D bounce : filter_linear, repeat_disable;
uniform vec3 probe_lo;
uniform vec3 probe_span;
uniform vec3 probe_dim;
uniform float gi_gain = 1.0;
uniform sampler2D base_color : hint_default_white, source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 mineral : source_color = vec3(0.32,0.30,0.28);
uniform bool has_cut = false;
uniform bool has_orm = false;
uniform sampler2D cut_normal : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D packed_orm : filter_linear_mipmap, repeat_enable;
uniform float base_mix = 0.6;
uniform vec4 authored_color : source_color = vec4(1.);
uniform float authored_roughness = 1.0;
uniform float authored_metallic = 1.0;
uniform float min_roughness = .05;
uniform float normal_strength = 1.;
uniform float shore = 0.0;
uniform float albedo_scale = 1.0;
uniform float micro_detail = 0.0;
// Paving: how much the surface answers to the roughness its map carries (damp, standing water) and to tread and dust.
uniform float floor_wear = 0.0;
uniform float waterline = -0.7;

uniform float metal = 0.0;
uniform vec3 alloy_bare = vec3(.105,.059,.024);
uniform vec3 alloy_aged = vec3(.024,.091,.078);
uniform float polish = 0.0;
uniform float metres = 3.2;
#ifdef ARENA_DAMAGE
uniform sampler2D fault_map : filter_linear_mipmap, repeat_disable;
uniform vec4 crater; // center xz, radius, depression in metres
uniform vec4 fault_axes; // world origin xz, forward xz
uniform vec4 fault_extent; // width, length, fraction revealed, residual depth
uniform vec4 landing_glow; // xz, radius, amplitude
#endif
varying vec3 world;
varying vec3 wall_normal;
varying vec4 indirect;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX,1.0)).xyz;
	wall_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	#ifdef ARENA_DAMAGE
	if(crater.z>.01){
		float bowl=(1.-smoothstep(.0,crater.z,distance(world.xz,crater.xy)))*crater.w;
		VERTEX-=(inverse(MODEL_MATRIX)*vec4(0.,bowl,0.,0.)).xyz;
		world.y-=bowl;
	}
	if(fault_extent.w>.001){
		vec2 rel=world.xz-fault_axes.xy;
		vec2 uv=vec2(.5+dot(rel,vec2(-fault_axes.w,fault_axes.z))/fault_extent.x,1.-dot(rel,fault_axes.zw)/fault_extent.y);
		if(uv.x>0. && uv.x<1. && uv.y>1.-fault_extent.z && uv.y<1.){
			float cavity=textureLod(fault_map,uv,2.).a;
			float lip=textureLod(fault_map,uv,5.).a;
			vec3 offset=vec3(0.,(.070*lip-.145*cavity)*fault_extent.w,0.);
			VERTEX+=(inverse(MODEL_MATRIX)*vec4(offset,0.)).xyz;
			world+=offset;
		}
	}
	#endif
	#ifdef UV_LIGHTMAP
	indirect=vec4(0.,0.,0.,1.);
	#else
	vec3 uvw = ((world-probe_lo)/probe_span*(probe_dim-1.0)+0.5)/probe_dim;
	indirect = textureLod(bounce, uvw, 0.0);
	#endif
}
void fragment() {
	vec3 n = normalize(wall_normal);
	#ifdef AUTHORED
	vec4 pigment = texture(base_color,UV) * authored_color;
	vec3 orm = has_orm ? texture(packed_orm,UV).rgb : vec3(1.);
	float rough = orm.g*authored_roughness;
	// Wet-stone material (M_pedra_molhada) should only stay glossy near the water;
	// higher rock ledges and plinths dry into matte cave limestone.
	if(shore>0.01){
		float dry_height=smoothstep(waterline+.28,waterline+1.45,world.y);
		rough=mix(rough,max(rough,.74),dry_height);
	}
	float wet = shore*(1.-smoothstep(waterline+.12,waterline+1.05,world.y));
	float shore_band=0.;
	// Stone standing in the pool drinks from it: a dark band with a ragged upper edge.
	if(world.y<waterline+.75){
		float wick=texture(bedding,vec2(world.x+world.z*.73,world.y*.55)*.19).a;
		float seep=texture(bedding,vec2(world.x*.61-world.z,world.y*1.7)*.83).b;
		wet=max(wet,1.-smoothstep(waterline+.05,waterline+.22+.50*wick+.14*seep,world.y));
		shore_band=1.;
	}
	ALBEDO = pigment.rgb * COLOR.rgb * albedo_scale;
	vec2 micro_slope = vec2(0.0);
	if(micro_detail>0.001){
		vec3 an=abs(n);
		vec2 wuv=an.y>max(an.x,an.z) ? world.xz : (an.x>an.z ? world.zy : world.xy);
		vec4 fine_rock=texture(bedding,wuv*.58);
		float macro_rock=texture(bedding,wuv*.082+vec2(.37,.19)).a;
		ALBEDO*=mix(1.-.22*micro_detail,1.+.16*micro_detail,fine_rock.b*.55+macro_rock*.45);
		rough=clamp(rough+(fine_rock.a-.5)*.16*micro_detail,min_roughness,.98);
		micro_slope=(fine_rock.rg-.5)*micro_detail*.42;
	}
	float pool=0.;
	float damp=0.;
	if(floor_wear>0.){
		// The map decides where water stands: a slab painted smooth is a puddle, a
		// half-smooth one is damp. Nothing here invents a puddle the map does not have.
		pool=(1.-smoothstep(.14,.40,rough))*floor_wear;
		damp=(1.-smoothstep(.52,.93,rough))*floor_wear;
		// Dust gathers in the joints and where nobody walks; the middle of the way is trodden.
		float drift=texture(bedding,world.xz*.031+vec2(.21,.67)).a;
		float patch=texture(bedding,world.zx*.097+vec2(.53,.18)).a;
		float grit=texture(bedding,world.xz*.31).b;
		float joint=1.-smoothstep(.72,.97,orm.r);
		float tone=drift*.6+patch*.4;
		float dust=smoothstep(.40,.74,tone*.62+grit*.26+joint*.50)*(1.-damp)*floor_wear;
		ALBEDO*=mix(.60,1.16,smoothstep(.22,.80,tone));
		ALBEDO=mix(ALBEDO,vec3(.172,.150,.122),dust*.50);
		ALBEDO*=1.-.46*joint*(1.-dust);
		rough=mix(rough,.97,dust*.7);
		// Damp stone darkens and takes a dull sheen; green-black growth keeps to its joints.
		ALBEDO*=mix(1.,.50,damp);
		ALBEDO=mix(ALBEDO,vec3(.020,.027,.018),joint*damp*.75);
		rough=mix(rough,rough*.50,damp);
		ALBEDO=mix(ALBEDO,vec3(.010,.012,.013),pool*.82);
		rough=mix(rough,.035,pool);
	}
	ALBEDO *= 1.-wet*.70;
	// The last hand above the pool carries a green-black growth.
	float slime=wet*(1.-smoothstep(waterline+.03,waterline+.13,world.y))*shore_band;
	ALBEDO=mix(ALBEDO,vec3(.012,.019,.013),slime*.7);
	// Soot settles around every fire and wax around the candles, on dressed stone too.
	vec2 residue=texture(stains,(world.xz+vec2(46.,78.))/vec2(92.,216.)).rg;
	float low=1.-smoothstep(.9,3.2,world.y);
	ALBEDO*=1.-residue.r*low*(.42+.30*orm.g)*(1.-pool);
	ALBEDO=mix(ALBEDO,vec3(.21,.16,.10),residue.g*low*.35*smoothstep(.5,.9,abs(n.y))*(1.-pool));
	ROUGHNESS = mix(max(min(min_roughness,1.-pool),rough),.24,wet);
	METALLIC = orm.b*authored_metallic;
	SPECULAR = mix(.5,.22,pool);
	AO = orm.r;
	if(has_cut){
		vec3 cut_n=texture(cut_normal,UV).rgb;
		cut_n.xy=clamp(cut_n.xy+micro_slope,0.,1.);
		NORMAL_MAP=cut_n;
		NORMAL_MAP_DEPTH=normal_strength*(1.-pool);
	}
	#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	vec3 lin_a = pow(max(ALBEDO, vec3(0.0)), vec3(2.2));
	EMISSION = lin_a * indirect.rgb * indirect.rgb * gi_gain;
	#else
	EMISSION = ALBEDO * indirect.rgb * indirect.rgb * gi_gain;
	#endif
	#ifdef ARENA_DAMAGE
	float edge=1.-smoothstep(.25,.93,abs(n.y));
	float landing=1.-smoothstep(.12,1.,distance(world.xz,landing_glow.xy)/max(.01,landing_glow.z));
	EMISSION+=vec3(.16,.45,.66)*edge*landing*landing_glow.w;
	#endif
	if(local_reflections && shore_band*wet>.04 && n.y<.6){
		// Wet stone at the waterline takes a sheen from the nave and the fires behind the lens.
		vec3 eye=normalize(CAMERA_POSITION_WORLD-world);
		float fresnel=.05+.95*pow(1.-max(0.,dot(n,eye)),4.);
		vec3 mirror=reflect(-eye,n);
		mirror.y=abs(mirror.y);
		EMISSION+=box_reflection(world,mirror,3.2)*fresnel*wet*.55;
	}
	if(local_reflections && damp>.03 && n.y>.7){
		// Standing water mirrors the nave from the baked surroundings; damp stone only
		// takes a blurred sheen of it.
		vec3 eye=normalize(CAMERA_POSITION_WORLD-world);
		float fresnel=.03+.97*pow(1.-max(0.,dot(n,eye)),5.);
		vec3 mirror=reflect(-eye,n);
		mirror.y=abs(mirror.y);
		EMISSION+=box_reflection(world,mirror,mix(4.5,.4,pool))*fresnel*mix(.16*damp,1.25,pool);
	}
	#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	vec3 sx = max(EMISSION * 1.25, vec3(0.0));
	vec3 sm = (sx * (2.51 * sx + 0.03)) / (sx * (2.43 * sx + 0.59) + 0.14);
	EMISSION = pow(clamp(sm, vec3(0.0), vec3(1.0)), vec3(1.0 / 2.2));
	#endif
	#else
	vec3 a = abs(n);
	// World planar mapping on floors and walls. Blend the two dominant projections on curved cuts.
	vec3 weights = pow(a,vec3(8.0));
	weights /= max(dot(weights, vec3(1.0)), 0.001);
	vec2 side = a.x > a.z ? world.zy : world.xy;
	float floor_weight = weights.y;
	vec4 side_data = texture(bedding, side/metres);
	vec4 top_data = texture(bedding, world.xz/metres);
	vec4 bed = mix(side_data,top_data,floor_weight);
	vec2 uv = mix(side,world.xz,step(0.5,floor_weight))/metres;
	vec3 base = mix(mineral,texture(base_color,uv*0.69).rgb,base_mix);
	float macro = texture(bedding,uv*.117 + vec2(.31,.13)).a;
	float crust = smoothstep(.38,.71,bed.b+.14*(macro-.5));
	base *= mix(0.54,1.15,crust) * mix(.72,1.24,macro);
	base = mix(base, mix(alloy_bare,alloy_aged,crust),metal*.80);
	vec2 slope = (bed.rg-.5) * mix(.37,.22,polish);
	if(has_cut) slope += (texture(cut_normal,uv*.69).rg-.5)*.56;
	vec3 orm=has_orm ? texture(packed_orm,uv*.69).rgb : vec3(1.,.75,1.);
	vec3 edge = a.x>a.z ? vec3(0.0,slope.y,slope.x) : vec3(slope.x,slope.y,0.0);
	vec3 perturb = mix(edge,vec3(slope.x,0.0,slope.y),floor_weight);
	float wet = max(max(shore,(1.0-smoothstep(-.78,-.16+macro*.26,world.y))*.85),
		polish * smoothstep(.51,.75,macro*.76+bed.a*.24)*floor_weight);
	NORMAL = normalize((VIEW_MATRIX*vec4(normalize(n+perturb*(1.0-wet*.62)),0.0)).xyz);
	vec2 residue =texture(stains,(world.xz+vec2(46.,78.))/vec2(92.,216.)).rg;
	float low=1.-smoothstep(1.0,3.6,world.y);
	base *= 1.-residue.r*low*(.24+.44*bed.b);
	float wax=residue.g*low*floor_weight*smoothstep(.32,.61,bed.a);
	ALBEDO = mix(base * mix(1.0,.48,wet), vec3(.26,.20,.12), wax*.65);
	ALBEDO *= mix(.74,1.0,COLOR.r);
	// Saturated stone retains grit: avoid a mirror-normal highlight across an entire chip face.
	ROUGHNESS = mix(mix(.87,.52,polish)-metal*.34+(orm.g-.75)*.28,.34+bed.b*.13,wet);
	METALLIC = metal * mix(.94,.30,crust)*mix(.75,1.,orm.b);
	SPECULAR = mix(.40,.48,wet);
	AO = mix(.69,1.0,bed.b) * mix(.78,1.,indirect.a)*mix(.80,1.,orm.r);
	#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	vec3 lin_a = pow(max(ALBEDO, vec3(0.0)), vec3(2.2));
	EMISSION = lin_a * indirect.rgb * indirect.rgb * gi_gain;
	#else
	EMISSION = ALBEDO * indirect.rgb * indirect.rgb * gi_gain;
	#endif
	#ifdef ARENA_DAMAGE
	float seam=1.-smoothstep(.25,.93,abs(n.y));
	float lit=1.-smoothstep(.12,1.,distance(world.xz,landing_glow.xy)/max(.01,landing_glow.z));
	EMISSION+=vec3(.16,.45,.66)*seam*lit*landing_glow.w;
	#endif
	if(local_reflections && wet>.32 && floor_weight>.7){
		vec3 eye=normalize(CAMERA_POSITION_WORLD-world);
		vec3 ray=reflect(-eye,normalize(n+perturb*.35));
		float fresnel=.04+.56*pow(1.-max(0.,dot(n,eye)),4.);
		EMISSION+=box_reflection(world,ray,1.7+3.*(1.-wet))*smoothstep(.32,.83,wet)*fresnel;
	}
	#endif
}
