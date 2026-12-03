"""blender -b -P render/bake/irradiancia.py (reads the GLB, writes a world-space probe lattice)."""
import json
import hashlib
import math
import sys
sys.dont_write_bytecode = True
import struct
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

root = Path(__file__).resolve().parents[2]
with (root/'assets/cenario/templo.glb').open('rb') as stream:
    signature=hashlib.file_digest(stream, 'md5').hexdigest()
    stream.seek(12)
    size, _ = struct.unpack('<II', stream.read(8))
    scene = json.loads(stream.read(size))
    stream.read(8)
    binary = stream.read()
def accessor(index):
    a = scene['accessors'][index]
    view = scene['bufferViews'][a['bufferView']]
    typ = {5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
    cols = {'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]
    stride = view.get('byteStride', np.dtype(typ).itemsize * cols)
    return np.ndarray((a['count'], cols),dtype=typ,buffer=binary,
                      offset=view.get('byteOffset',0)+a.get('byteOffset',0),
                      strides=(stride,np.dtype(typ).itemsize))
source_scene,source_binary=scene,binary
roof_meta=root/'render/texturas/aberturas.json'
apertures=json.loads(roof_meta.read_text()) if roof_meta.exists() else {}
roof_nodes=set(apertures.get('nodes',[])) if apertures.get('source_md5')==signature else set()
vertices, faces = [], []
charts = {}
def collect(i, parent):
    node = scene['nodes'][i]
    if 'matrix' in node:
        transform = Matrix(np.array(node['matrix']).reshape((4,4)).T.tolist())
    else:
        x,y,z,w = node.get('rotation',[0,0,0,1])
        transform = Matrix.LocRotScale(Vector(node.get('translation',[0,0,0])), Quaternion([w,x,y,z]), Vector(node.get('scale',[1,1,1])))
    matrix = parent @ transform
    name = node.get('name','').lower()
    if 'mesh' in node and node.get('name','') not in roof_nodes and not any(s in name for s in ['agua','colonly','teto_nebulosa']):
        m = np.array(matrix)
        for part in scene['meshes'][node['mesh']]['primitives']:
            points = accessor(part['attributes']['POSITION']) @ m[:3,:3].T + m[:3,3]
            triangles = accessor(part['indices']).reshape(-1,3).astype('i')
            attrib=part['attributes']
            if 'TEXCOORD_1' in attrib:
                normals=accessor(attrib['NORMAL']) @ np.linalg.inv(m[:3,:3])
                charts.setdefault(node['name'].removeprefix('Abertura__'),[]).append((triangles,accessor(attrib['TEXCOORD_1']),points,normals))
            faces.extend((triangles+len(vertices)).tolist())
            vertices.extend(points.tolist())
    for child in node.get('children',[]): collect(child,matrix)
for i in scene['scenes'][scene.get('scene',0)]['nodes']: collect(i,Matrix.Identity(4))
if roof_nodes:
    with (root/'render/texturas/aberturas.glb').open('rb') as roof_stream:
        roof_stream.seek(12);size,_=struct.unpack('<II',roof_stream.read(8))
        scene=json.loads(roof_stream.read(size));roof_stream.read(8);binary=roof_stream.read()
    for i in scene['scenes'][scene.get('scene',0)]['nodes']: collect(i,Matrix.Identity(4))
    scene,binary=source_scene,source_binary
tree = BVHTree.FromPolygons(vertices,faces,all_triangles=True)
del vertices,faces
markers=json.loads((root/'assets/cenario/marcadores.json').read_text())
COLD={'PECA_braseiro_03':0.,'PECA_braseiro_16':0.,'PECA_braseiro_14':.42,'PECA_braseiro_05':.42,'PECA_braseiro_09':.42,'PECA_braseiro_20':.42}
fires=[(Vector(f['position']),f.get('intensity',5)*COLD.get(f.get('nome',''),1.)) for f in markers['fogos']]
# The same fires with the reach of their realtime lamp (render/stage_render.gd, add_hearth).
far_fires=[(Vector(f['position']),f.get('intensity',5)*COLD.get(f.get('nome',''),1.),f.get('radius',7.)*1.75)
           for f in markers['fogos'] if COLD.get(f.get('nome',''),1.)>0]
fires=[f for f in fires if f[1]>0]
# Read the panorama with the orientation, exposure curve and key light the game uses
# (render/texturas/ceu.json, written by luz_do_ceu.gd; curve mirrors cosmos.gdshaderinc).
heaven=json.loads((root/'render/texturas/ceu.json').read_text())
centre,along,pole=[Vector(heaven[k]) for k in ('centre','along','pole')]
sun=Vector(heaven['key_direction']).normalized()
key_rgb=np.array(heaven['key_color_linear'])
SKY_GAIN=4.6      # ambient exposure of the vault inside the nave
KEY_BOUNCE=.33    # first bounce of the realtime key
KEY_SOFT=.95      # the core light that reaches UV2 as a soft, occluded area source (the game casts .5 hard on top)
FIRE_FAR=2.4      # firelight beyond the reach of the realtime lamps, baked on pillars and walls
ROOM=np.array([.105,.115,.150])  # later bounces of the nave on surfaces that face the open room
def sky_pixels(name):
    image=bpy.data.images.load(str(root/'render/texturas'/name),check_existing=False)
    image.scale(128,64)
    values=np.empty(128*64*4,dtype='f')
    image.pixels.foreach_get(values)
    bpy.data.images.remove(image)
    encoded=values.reshape(64,128,4)[::-1,:,:3]
    return np.where(encoded<=.04045,encoded/12.92,((encoded+.055)/1.055)**2.4)
cloud=sky_pixels('galaxia.jpg')
luminance=np.sum(cloud*np.array([.2126,.7152,.0722]),axis=2,keepdims=True)
def cloud_light(far_arm):
    lit=cloud*np.maximum(luminance,.0004)**.16*1.42*(1.+3.0*far_arm)
    peak=lit.max(axis=2,keepdims=True)
    return lit*(.95/(.95+np.maximum(0.,peak-.34)))
lon=((np.arange(128)+.5)/128-.5)*2*math.pi
lat=(.5-(np.arange(64)+.5)/64)*math.pi
toward_core=np.cos(lat)[:,None]*np.cos(lon)[None,:]
far=np.clip((.55-toward_core)/1.40,0.,1.)
far=(far*far*(3.-2.*far))[:,:,None]
panorama=cloud_light(far)+np.array([.013,.016,.031])
def skylight(d):
    u=int((math.atan2(d.dot(along),d.dot(centre))/(2*math.pi)+.5)*128)%128
    v=min(63,int((.5-math.asin(max(-1.,min(1.,d.dot(pole))))/math.pi)*64))
    return panorama[v,u]*(SKY_GAIN*max(0.,d.y)**.5)

# Indirect-hit samples are shared between adjacent probes in metre-sized surface cells.
cache={}
def reflected(hit, normal):
    key=tuple(round(v*.75) for v in hit)+tuple(round(v) for v in normal)
    if key in cache:return cache[key]
    start=hit+normal*.11
    k=max(0,normal.dot(sun))
    cold=k*KEY_BOUNCE if k and tree.ray_cast(start,sun,110)[0] is None else .0
    fire=0.
    for point,energy in fires:
        delta=point-start
        d2=delta.length_squared
        if d2>180 or d2<.02:continue
        d=math.sqrt(d2); ray=delta/d
        lambert=max(0,normal.dot(ray))
        if lambert and tree.ray_cast(start,ray,max(.01,d-.25))[0] is None:
            fire+=lambert*energy*2.2/(1+d2)
    value=key_rgb*cold+np.array([fire*.85,fire*.28,fire*.079])
    cache[key]=value
    return value
nx,ny,nz=23,15,54
# Shared grid metadata lives with the payload, so sampling never depends on mesh indices.
lo=np.array([-44.,-2.,-77.]);hi=np.array([44.,70.,133.])
buf=bytearray()
dirs=[]
for i in range(42):
    y=1-2*(i+.5)/42; a=i*2.39996323; s=math.sqrt(1-y*y)
    dirs.append(Vector((math.cos(a)*s,y,math.sin(a)*s)))
for z in range(nz):
    for y in range(ny):
        for x in range(nx):
            origin=Vector(lo+(hi-lo)*[x/(nx-1),y/(ny-1),z/(nz-1)])
            color=np.zeros(3); free=0.
            for d in dirs:
                hit,normal,_,dist=tree.ray_cast(origin,d,158)
                if hit is None:
                    color+=skylight(d)
                    free+=1
                else:
                    if normal.dot(d)>0:normal=-normal
                    color+=reflected(hit,normal)
                    free+=min(1,dist/6.)
            buf.extend(np.uint8(np.clip(np.sqrt(color/len(dirs))*255,0,255)).tobytes())
            buf.append(round(255*free/len(dirs)))
target=root/'render/texturas/irradiancia.bin'
target.write_bytes(struct.pack('<3I6f',nx,ny,nz,*lo,*hi)+buf)
print('Baked',nx*ny*nz,'probes;',len(dirs),'rays per probe;',len(cache),'diffuse surface samples.')

if '--lightmaps' in sys.argv:
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from uv2 import bake
    from assinaturas import mesh_keys
    bake(root,charts,tree,reflected,skylight,signature,mesh_keys(scene,memoryview(binary)),sun,key_rgb*KEY_SOFT,far_fires,FIRE_FAR,ROOM)
