"""Locate wax columns by their local height maxima on the source votive cluster."""
from pathlib import Path
import json, struct, numpy as np
from scipy.ndimage import maximum_filter, gaussian_filter, label, find_objects
root=Path(__file__).resolve().parents[2]
with (root/'assets/props/velas.glb').open('rb') as f:
    f.seek(12)
    size,_=struct.unpack('<II',f.read(8))
    doc=json.loads(f.read(size))
    f.read(8)
    data=f.read()
mesh=doc['meshes'][0]['primitives'][0]
acc=doc['accessors'][mesh['attributes']['POSITION']]
view=doc['bufferViews'][acc['bufferView']]
xyz=np.frombuffer(data,'<f4',acc['count']*3,view.get('byteOffset',0)+acc.get('byteOffset',0)).reshape(-1,3)
p=xyz[:,[0,2]]
lo=p.min(0)
step=.005
cells=np.rint((p-lo)/step).astype(int)
grid=np.zeros(cells.max(0)+1)
np.maximum.at(grid,tuple(cells.T),xyz[:,1])
height=maximum_filter(grid,5)
smoothed=gaussian_filter(height,1.2)
peaks=(smoothed==maximum_filter(smoothed,13)) & (smoothed>.12)
labels,n=label(peaks)
tips=[]
for region in find_objects(labels):
    if region is None: continue
    mid=np.array([(a.start+a.stop-1)/2 for a in region])*step+lo
    nearby=np.linalg.norm(p-mid,axis=1)<.026
    where=xyz[nearby][xyz[nearby,1].argmax()]
    tips.append([round(float(v),4) for v in where])
tips.sort(key=lambda v:-v[1])
valid=[]
for v in tips:
    if all(np.linalg.norm(np.array(v)[[0,2]]-np.array(t)[[0,2]])>.041 for t in valid):
        valid.append(v)
(root/'render/texturas/pavios.json').write_text(json.dumps(valid)+'\n')
print(len(valid),'pavios')
