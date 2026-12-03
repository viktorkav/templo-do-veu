"""Bakes the signed relief and material channels of one original impact fissure."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt,gaussian_filter

out=Path(__file__).resolve().parents[1]/'texturas'
W,H=512,2048
rng=np.random.default_rng(12871)
ink=Image.new('L',(W,H));pen=ImageDraw.Draw(ink)
t=np.linspace(0,1,57)
knots=np.linspace(0,1,14)
x=np.interp(t,knots,rng.uniform(-.19,.19,len(knots)))+rng.normal(0,.026,len(t))
x[0]=0
xs=W*(.5+x);ys=(1.-t)*(H-30)+15
width=(20.*(1.-t)**.57+2.3)*rng.uniform(.68,1.35,len(t))
for j in range(len(t)-1):
    pen.line([(xs[j],ys[j]),(xs[j+1],ys[j+1])],fill=255,width=round(width[j]*2))
    if j%3==1:
        dx=(-1 if j%2 else 1)*rng.uniform(31,133)*(1.-.62*t[j])
        pts=[(xs[j],ys[j])]
        for k in range(1,5):pts.append((xs[j]+dx*k/4+rng.uniform(-7,7),ys[j]-k*rng.uniform(9,29)))
        for k in range(4):pen.line([pts[k],pts[k+1]],fill=255,width=max(1,int(width[j]*(.67-k*.135))))
raw=np.asarray(ink)>128
inside=distance_transform_edt(raw);outside=distance_transform_edt(~raw)
grain=gaussian_filter(rng.normal(size=(H,W)),.72)
lumps=gaussian_filter(rng.normal(size=(H,W)),3.5)*13
rim=np.exp(-outside/5.)*(outside>0)
depth=-np.minimum(inside/10,1.65)+rim*(.47+.18*lumps)+np.clip(grain,-1,1)*.1
gy,gx=np.gradient(gaussian_filter(depth,.75))
n=np.stack([-gx*4.2,gy*4.2,np.ones_like(gx)],axis=-1);n/=np.linalg.norm(n,axis=-1,keepdims=True)
Image.fromarray(np.uint8(np.clip(n*.5+.5,0,1)*255)).save(out/'fratura_normal.png')
alpha=np.clip(1-outside/(17+6*np.clip(lumps,-1,1)),0,1)
v=np.clip(.25+.31*np.exp(-inside/3.)+.12*lumps+.07*grain,0,1)
rock=np.stack([v*.32+.035,v*.29+.036,v*.27+.037],axis=-1)
rock=np.where((inside>0)[:,:,None],rock*(.12+.38*np.exp(-inside[:,:,None]/2.)),rock)
Image.fromarray(np.uint8(np.clip(np.dstack([rock,alpha]),0,1)*255)).save(out/'fratura_cor.png')
heat=np.clip((inside-2)/13,0,1)*np.clip(.35+lumps*.74+grain*.19,0,1)**2
amber=np.clip(gaussian_filter(rng.random((H,W)),12)*100-49.8,0,1)
hot=np.stack([.19+.81*amber,.41-.019*amber,.52-.42*amber],axis=-1)*heat[:,:,None]
Image.fromarray(np.uint8(np.clip(hot,0,1)*255)).save(out/'fratura_emissao.png')
(out/'fratura.json').write_text(json.dumps([[round(float(t[i]),5),round(float(x[i]),5),round(float(width[i]/W),6)] for i in range(len(t))]))
