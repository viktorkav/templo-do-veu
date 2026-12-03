"""Called by irradiancia.py with its BVH and diffuse-hit cache. UV tiles do not share texels."""
import ctypes
import json
import math
import subprocess
import zlib
from pathlib import Path
import numpy as np
from mathutils import Vector

FIRE_RGB=np.array([1.,.40,.13])

def bake(root, charts, tree, reflected, skylight, signature, keys, sun, core_light, fires=(), fire_far=0., ambient=None):
    scratch=root.parent/'.imagem'
    scratch.mkdir(exist_ok=True)
    source=Path(__file__).with_name('raster_uv.cpp')
    library=scratch/'raster_uv.dylib'
    subprocess.run(['c++','-O3','-std=c++17','-shared','-o',str(library),str(source)],check=True)
    raster=ctypes.CDLL(str(library)).raster_uv
    raster.argtypes=[ctypes.c_int,ctypes.c_int]+[ctypes.c_void_p]*5
    side=64; columns=16; atlas=side*columns
    pages=[]; catalog={}
    hemisphere=[]
    for i in range(28):
        cos_theta=math.sqrt((i+.5)/28)
        ang=i*2.399963
        rho=math.sqrt(1-cos_theta*cos_theta)
        hemisphere.append((math.cos(ang)*rho, math.sin(ang)*rho, cos_theta))
    # The bulge is a wide source: sixteen directions inside a 13-degree cone give the
    # ribs a broad penumbra on the floor instead of the hard edge of a spotlight.
    side_a=sun.cross(Vector((0,1,0))).normalized(); side_b=sun.cross(side_a)
    lobe=[]
    for i in range(16):
        r=math.tan(math.radians(13.))*math.sqrt((i+.5)/16); ang=i*2.399963
        lobe.append((sun+side_a*(math.cos(ang)*r)+side_b*(math.sin(ang)*r)).normalized())
    cosine_sum=sum(h[2] for h in hemisphere)
    marker_data=json.loads((root/'assets/cenario/marcadores.json').read_text())
    fixtures=[dict(lamp,angle=lamp['angle']*.64,energy=lamp['energy']*1.48,color='#bfd7e9')
              for lamp in marker_data.get('luzes',[])]
    fixtures+=json.loads((root/'render/claraboias.json').read_text())
    spots=[]
    for lamp in fixtures:
        pos=Vector(lamp['position']); axis=(Vector(lamp['target'])-pos).normalized()
        cos_cut=math.cos(math.radians(lamp['angle']))
        srgb=bytes.fromhex(lamp['color'].lstrip('#'))
        tint=np.array([((v/255+.055)/1.055)**2.4 for v in srgb])
        # 'bake' is the share of a fixture that reaches the floor map; the rest only lights the actors.
        spots.append((pos,axis,cos_cut,lamp['range'],tint*lamp['energy']*lamp.get('bake',1.)))
    for name,primitive_list in charts.items():
        tile=np.zeros((side,side,6),dtype='f')
        for index,uv,xyz,norm in primitive_list:
            arrays=[np.ascontiguousarray(index,dtype='i')]+[np.ascontiguousarray(ar,dtype='f') for ar in (uv,xyz,norm)]
            raster(side,index.size,*[a.ctypes.data for a in arrays], tile.ctypes.data)
        valid=np.linalg.norm(tile[:,:,3:],axis=2)>.2
        if not valid.any():continue
        yx=np.argwhere(valid)
        rgb=np.zeros((side,side,3),dtype='f')
        for y,x in yx:
            n=Vector(tile[y,x,3:].tolist()).normalized()
            # The aperture sampled by each surface follows its normal, preserving occlusion under arches.
            t=n.cross(Vector((0,1,0)) if abs(n.y)<.85 else Vector((1,0,0))).normalized()
            b=n.cross(t)
            p=Vector(tile[y,x,:3].tolist())+n*.09
            light=np.zeros(3)
            room=0.
            for lx,ly,lz in hemisphere:
                d=t*lx+b*ly+n*lz
                hit,nh,_,dist=tree.ray_cast(p,d,156)
                if hit is None:
                    light+=skylight(d)
                    room+=lz
                else:
                    if nh.dot(d)>0:nh=-nh
                    light+=reflected(hit,nh)
                    room+=lz*min(1.,dist/9.)
            indirect=light*(1.75/len(hemisphere))
            # Later bounces: a pale stone nave returns a little of everything it receives to
            # every surface that looks into the open room. Crevices and undersides stay dark.
            if ambient is not None:
                # Walls and pillar faces look into the lit room; floors mostly at the dark vault.
                indirect+=ambient*(room/cosine_sum)*(1.+1.7*(1.-abs(n.y)))
            direct=np.zeros(3)
            # A brazier lights its own bay in the game. What it sends farther, to the pillars
            # across the water and to the walls of the nave, is too faint for a realtime
            # lamp to carry and lives here.
            for source,power,reach in fires:
                delta=source-p
                d2=delta.length_squared
                if d2>3600. or d2<.25:continue
                distance=math.sqrt(d2)
                ray=delta/distance
                incidence=n.dot(ray)
                if incidence<=0:continue
                share=min(1.,max(0.,(distance-.40*reach)/(.55*reach)))
                share=share*share*(3.-2.*share)
                if share<=0 or tree.ray_cast(p,ray,max(.01,distance-.6))[0] is not None:continue
                direct+=FIRE_RGB*(fire_far*power*share*incidence/(1.+d2))
            open_sky=0.
            for d in lobe:
                facing=n.dot(d)
                if facing>0 and tree.ray_cast(p,d,160)[0] is None: open_sky+=facing
            direct+=core_light*(open_sky/len(lobe))
            for source,axis,cut,reach,power in spots:
                delta=source-p
                distance=delta.length
                if distance<.01 or distance>=reach:continue
                ray=delta/distance
                incidence=n.dot(ray);cone=-ray.dot(axis)
                if incidence<=0 or cone<=cut:continue
                falloff=max(0.,1-(distance/reach)**4)**2 / max(1.,distance**.45)
                focus=(1.-((1.-cone)/(1.-cut))**(1/2.3))
                if tree.ray_cast(p,ray,max(.01,distance-.12))[0] is None:
                    direct+=power*(incidence*falloff*focus)
            rgb[y,x]=indirect+direct
        # A few rays per texel leave grain on large walls. Average inside the chart only.
        for _ in range(2):
            sums=rgb*valid[:,:,None];weight=valid.astype('f')
            for dy,dx in [(0,1),(0,-1),(1,0),(-1,0)]:
                mask=np.roll(valid,(dy,dx),axis=(0,1))&valid
                sums+=np.roll(rgb,(dy,dx),axis=(0,1))*mask[:,:,None];weight+=mask
            rgb=np.where(valid[:,:,None],sums/np.maximum(weight,1.)[:,:,None],rgb)
        # Dilate into chart gutters to prevent black seams under bilinear filtering.
        for _ in range(6):
            sums=np.zeros_like(rgb);weight=np.zeros_like(valid,dtype='f')
            for dy,dx in [(0,1),(0,-1),(1,0),(-1,0)]:
                mask=np.roll(valid,(dy,dx),axis=(0,1))
                sums+=np.roll(rgb,(dy,dx),axis=(0,1))*mask[:,:,None];weight+=mask
            fill=(~valid)&(weight>0)
            rgb[fill]=sums[fill]/weight[fill,None];valid|=fill
        idx=len(catalog); page=idx//(columns*columns)
        tx=(idx%columns)*side;ty=((idx//columns)%columns)*side
        if len(pages)<=page:pages.append(np.zeros((atlas,atlas,4),dtype='B'))
        pages[page][ty:ty+side,tx:tx+side,:3]=np.uint8(np.clip(rgb*255,0,255))
        pages[page][ty:ty+side,tx:tx+side,3]=255
        catalog[name]=[page,(tx+2)/atlas,(ty+2)/atlas,(side-4)/atlas]
    target=root/'render/texturas'
    (target/'lightmaps.bin').write_bytes(zlib.compress(b''.join(p.tobytes() for p in pages),8))
    (target/'lightmaps.json').write_text(json.dumps({'source_md5':signature,'atlas':atlas,'pages':len(pages),'users':catalog,'keys':keys},separators=(',',':')))
    print('LIGHTMAP',len(catalog),'surfaces;',len(pages),'atlas pages',flush=True)
