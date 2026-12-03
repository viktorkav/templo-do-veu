"""Bake the crater, dragged sword and swept groove in linear relief."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter

out = Path(__file__).resolve().parents[1] / "texturas"
rng = np.random.default_rng(617)
size = 768
y,x = np.mgrid[-1:1:complex(size),-1:1:complex(size)]
radius = np.hypot(x,y)
for kind in ["cratera","sulco","lamina"]:
    ink = Image.new("L",(size,size))
    brush = ImageDraw.Draw(ink)
    def line(xx,yy,width):
        brush.line(list(zip((xx*.5+.5)*size,(yy*.5+.5)*size)),255,width=width)
    if kind == "cratera":
        for i in range(19):
            a = i*(np.pi*2/19)+rng.uniform(-.12,.12)
            r = np.linspace(.1,rng.uniform(.59,.96),15)
            da = rng.normal(0,.037,len(r)).cumsum()
            xx, yy = r*np.cos(a+da),r*np.sin(a+da)
            line(xx,yy,int(rng.integers(3,8)))
            j = 7
            t=np.linspace(0,.27,8)
            branch=a+da[j]+rng.choice([-1,1])*.68+rng.normal(0,.06,8)
            line(xx[j]+t*np.cos(branch),yy[j]+t*np.sin(branch),2)
        bowl = np.clip(1-radius/.38,0,1)
    else:
        t=np.linspace(-.9,.90,90)
        yy = (.95*t*t-.39 if kind=="sulco" else t*.08)+gaussian_filter(rng.normal(0,.026,len(t)),1)
        line(t,yy,9 if kind=="sulco" else 15)
        for j in range(7,81,6):
            tip=yy[j]+rng.uniform(.035,.14)
            line(np.array([t[j],t[j]+.05,t[j]+.09]),np.array([yy[j],tip*.5+yy[j]*.5,tip]),2)
        bowl=np.zeros_like(x)
    ink=np.asarray(ink)>0
    gap=distance_transform_edt(~ink)
    depth=distance_transform_edt(ink)
    sand=gaussian_filter(rng.normal(0,1,x.shape),.8)
    lip=np.exp(-gap/4.)*(gap>0)
    height=-np.minimum(depth/4.,1.4)-2.*bowl+lip*.85+sand*.24
    gy,gx=np.gradient(gaussian_filter(height,.7))
    n=np.stack([-gx*3.8,gy*3.8,np.ones_like(x)],-1)
    n/=np.linalg.norm(n,axis=-1,keepdims=True)
    alpha=np.clip(np.exp(-gap/7.)+bowl*1.8,0,1)
    v=np.clip(.36+lip*.24-np.minimum(depth*.095,.31)-bowl*.22+sand*.13,0,1)
    rock=np.stack([v*1.02,v*.94,v*.82,alpha],-1)
    Image.fromarray(np.uint8(np.clip(rock,0,1)*255)).save(out/(kind+"_cor.png"))
    Image.fromarray(np.uint8((n*.5+.5)*255)).save(out/(kind+"_normal.png"))
