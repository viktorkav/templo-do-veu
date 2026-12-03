"""Bake the Veil sky from NASA SVS Deep Star Maps 2020, by Ernie Wright.

Inputs are the galactic-coordinate milkyway_2020_8k_gal.exr and
hiptyc_2020_16k_gal.exr from https://svs.gsfc.nasa.gov/4851/ .
Run with the directory holding these two files. Requires OpenEXR, NumPy,
SciPy and Pillow. The emission clouds and colour treatment are original.
"""
import argparse
from pathlib import Path

import numpy as np
import OpenEXR
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("catalogues", type=Path)
parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "texturas")
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)


def srgb(linear):
    value = np.clip(linear, 0, 1)
    return np.rint(255*np.where(value <= .0031308, value*12.92, 1.055*value**(1/2.4)-.055)).astype(np.uint8)


def emission(lon, lat, center, width, height, tilt, phase, filament):
    """Light three diffuse gas complexes using density variations from the survey."""
    dx=(lon-center[0])*np.cos(center[1])
    dy=lat-center[1]
    x=(dx*np.cos(tilt)+dy*np.sin(tilt))/width
    y=(-dx*np.sin(tilt)+dy*np.cos(tilt))/height
    # Overlapping, feathered lobes give the complex depth without a hard silhouette.
    envelope=np.exp(-3.1*(x*x+(y+.17*x*x)**2))
    envelope+=.42*np.exp(-6*((x+.42)**2+(y-.30)**2))
    sample_y,sample_x=np.broadcast_arrays(530.+phase*93.+y*112.+x*39.,490.+phase*161.+x*192.-y*48.)
    density=map_coordinates(filament,[sample_y,sample_x],order=1,mode="reflect")
    return envelope*np.clip((density-.020)*11.,0.,1.7)**1.35


with OpenEXR.File(str(args.catalogues/"milkyway_2020_8k_gal.exr")) as exposure:
    diffuse = exposure.channels()["RGB"].pixels
    h,w = diffuse.shape[:2]
    # Different patches of the measured stellar density provide irregular dust and
    # emissive contours. The wide kernels keep the coloured gas at a much larger
    # angular scale than the stars and the extinction lanes in the core.
    observed=diffuse[h//2-512:h//2+512,w//2-640:w//2+640].astype(np.float32).mean(axis=2)
    filament=gaussian_filter(observed,4.5)*.58+gaussian_filter(observed,20.)*.42
    output = np.empty((h,w,3), np.uint8)
    lon = ((np.arange(w,dtype=np.float32)+.5)/w-.5)*2*np.pi
    for top in range(0,h,128):
        bottom=min(h,top+128)
        lat=((.5-(np.arange(top,bottom,dtype=np.float32)[:,None]+.5)/h)*np.pi)
        lo=max(0,top-9)
        hi=min(h,bottom+9)
        density_tile=diffuse[lo:hi].astype(np.float32)
        image=gaussian_filter(density_tile,(2.25,2.25,0),mode=("nearest","wrap","nearest"))[top-lo:bottom-lo]
        image=image*.94+diffuse[top:bottom]*.06
        density=image@np.array([.24,.64,.12],np.float32)
        # The measured dust lanes interrupt the bulge and arms. Keep the halo
        # and the off-plane void far apart in luminance after the game's ACES.
        bulge=np.exp(-.5*((lon/.44)**2+(lat/.25)**2))
        light=np.maximum(0,density-.0011)**1.22*(4.8+8.2*bulge)
        hue=np.clip(image/np.maximum(.002,density[:,:,None]),.63,1.45)
        gold=np.array([1.12,.78,.42],np.float32)
        cool=np.array([.60,.67,.90],np.float32)
        radiance=light[:,:,None]*hue**.52*(cool+bulge[:,:,None]*(gold-cool))
        radiance+=np.array([.0006,.0010,.0028],np.float32)
        for position,width,height,angle,phase,tint in [
            ((-.64,.20),.56,.25,-.36,.62,(.19,.030,.22)),
            ((.89,-.13),.42,.22,.46,1.34,(.015,.11,.13)),
            ((-.17,-.42),.29,.16,-.34,2.0,(.16,.023,.085))]:
            mass=emission(lon,lat,position,width,height,angle,phase,filament)
            # Restrict the colour to illuminated survey structure. At high
            # galactic latitude the real background keeps its neutral black.
            mixing=.025 + .44*np.minimum(.7,light)
            radiance+=(mass*mixing)[:,:,None]*np.array(tint,np.float32)
        output[top:bottom]=srgb(1.-np.exp(-radiance))
    Image.fromarray(output).save(args.output/"galaxia.jpg",quality=97,subsampling=0)
del diffuse, output

with OpenEXR.File(str(args.catalogues/"hiptyc_2020_16k_gal.exr")) as exposure:
    stars=exposure.channels()["RGB"].pixels
    h,w=stars.shape[:2]
    # Thin each catalog source to its local maximum. Sampling the broad source
    # PSF directly makes a bright star cover several screen pixels at 4K.
    layer=np.zeros((h,w,3),np.uint8)
    count=0
    halo_count=0
    for top in range(0,h,192):
        bottom=min(h,top+192)
        lo=max(0,top-3)
        hi=min(h,bottom+3)
        lum=stars[lo:hi].max(axis=2).astype(np.float32)
        peak=(lum>=maximum_filter(lum,size=5,mode="wrap")) & (lum>.019)
        y,x=np.nonzero(peak[top-lo:bottom-lo])
        y+=top
        measured=stars[y,x].astype(np.float32)
        flux=measured.max(axis=1)
        color=np.clip(measured/flux[:,None],.19,1.)**.76
        signal=(.075+.88*flux**.65)[:,None]*color
        layer[y,x]=srgb(signal)
        for dy,dx in [(0,1),(0,-1),(1,0),(-1,0)]:
            row=(y+dy)%h
            col=(x+dx)%w
            layer[row,col]=np.maximum(layer[row,col],srgb(signal*(.025+.14*flux[:,None])))
        bright=np.where((flux>.90) & (x%13==0) & (y%5==0))[0]
        for dy in range(-4,5):
            for dx in range(-4,5):
                distance=dx*dx+dy*dy
                if distance<2: continue
                row=(y[bright]+dy)%h
                col=(x[bright]+dx)%w
                layer[row,col]=np.maximum(layer[row,col],srgb(signal[bright]*(.075*np.exp(-distance/5.))))
        count+=len(x)
        halo_count+=len(bright)
    Image.fromarray(layer).save(args.output/"estrelas.png",compress_level=4)
    print(f"{w}×{h}, {count} stars, {halo_count} extended halos")
