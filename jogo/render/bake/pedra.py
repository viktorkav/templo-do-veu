"""Periodic relief of fractured slate. RG tangent slopes, B weathering, A turbulent flow."""
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from PIL import Image

rng=np.random.default_rng(684)
size=1024
y,x=np.mgrid[0:size,0:size].astype('f')/size
def noise(n):
    g=rng.random((n,n),dtype=np.float32)
    return map_coordinates(g,[y*n,x*n],order=3,mode='grid-wrap').clip(0,1)
warp_x=(noise(4)-.5)*.15+(noise(19)-.5)*.013
warp_y=(noise(5)-.5)*.15+(noise(21)-.5)*.012
turb=noise(3)*.35+noise(8)*.29+noise(16)*.16+noise(32)*.11+noise(64)*.065+noise(120)*.025
turb=(turb-turb.min())/(turb.max()-turb.min())
pos=np.stack([(x+warp_x)%1,(y+warp_y)%1],axis=-1)
nearest=cKDTree(rng.random((33,2)),boxsize=1.).query(pos,k=2)[0]
joint=(nearest[:,:,1]-nearest[:,:,0]).astype('f')
crack=np.exp(-joint*370)
lamina=.5+.5*np.cos((y*8+x*2+warp_y*10+turb*1.4)*2*np.pi)
weather=np.clip(turb*.76+(1-lamina)**7*.20-crack*.18,0,1)
relief=turb*.75 + .08*noise(72)+.038*noise(175)+.009*noise(360)-crack*.168 + .12*lamina
dx=(np.roll(relief,1,1)-np.roll(relief,-1,1))*4.5
dy=(np.roll(relief,1,0)-np.roll(relief,-1,0))*4.5
Image.fromarray(np.uint8(np.clip(np.stack([.5+dx,.5+dy,weather,turb],axis=-1),0,1)*255)).save(Path(__file__).resolve().parents[1]/'texturas/estrato.png')
