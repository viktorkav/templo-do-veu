"""Stable geometry/UV2/placement keys shared with static_lighting.gd."""
import hashlib
import json
import struct

def signatures(path):
    with path.open('rb') as f:
        f.seek(12)
        size,_=struct.unpack('<II',f.read(8))
        gltf=json.loads(f.read(size));f.read(8);data=memoryview(f.read())
    return mesh_keys(gltf,data)

def mesh_keys(gltf,data):
    meshes=[]
    for mesh in gltf['meshes']:
        h=hashlib.md5()
        for part in mesh['primitives']:
            for idx in [part['attributes'].get(k) for k in ('POSITION','NORMAL','TEXCOORD_1')]+[part.get('indices')]:
                if idx is None:continue
                view=gltf['bufferViews'][gltf['accessors'][idx]['bufferView']]
                start=view.get('byteOffset',0)
                h.update(data[start:start+view['byteLength']])
        meshes.append(h.digest())
    result={}
    def visit(index,parent):
        n=gltf['nodes'][index]
        coeff=n.get('matrix',n.get('translation',[0,0,0])+n.get('rotation',[0,0,0,1])+n.get('scale',[1,1,1]))
        pose=parent+struct.pack('<'+'f'*len(coeff),*coeff)
        if 'mesh' in n:result[n['name']]=hashlib.md5(meshes[n['mesh']]+pose).hexdigest()
        for i in n.get('children',[]):visit(i,pose)
    for i in gltf['scenes'][gltf.get('scene',0)]['nodes']:visit(i,b'')
    return result
