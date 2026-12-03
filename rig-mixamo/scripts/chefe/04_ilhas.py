"""Ilhas da malha do corpo, grupo antigo dominante por ilha, dimensões da VEDA e da Icosphere."""
import bpy, bmesh
import numpy as np
from pathlib import Path
R = Path(__file__).resolve().parents[3]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(R / 'jogo/assets/personagens/chefe.glb'))
sc = bpy.context.scene
for nome in ('VEDA', 'Icosphere'):
    o = sc.objects[nome]
    co = np.array([list(v.co) for v in o.data.vertices])
    print(nome, 'bbox local min', co.min(0).round(3), 'max', co.max(0).round(3), 'visível', not o.hide_render, 'matriz', [tuple(round(x, 3) for x in r) for r in o.matrix_world])
o = sc.objects['Basalto e arcadas']
bm = bmesh.new(); bm.from_mesh(o.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bm.verts.ensure_lookup_table()
dl = bm.verts.layers.deform.verify()
seen = set(); ilhas = []
for v in bm.verts:
    if v.index in seen: continue
    stack = [v]; seen.add(v.index); comp = []
    while stack:
        a = stack.pop(); comp.append(a)
        for e in a.link_edges:
            b = e.other_vert(a)
            if b.index not in seen: seen.add(b.index); stack.append(b)
    ilhas.append(comp)
ilhas.sort(key=len, reverse=True)
print('ilhas (depois de soldar a 0,01 mm):', len(ilhas), 'vértices', len(bm.verts))
gn = [g.name for g in o.vertex_groups]
for comp in ilhas[:40]:
    co = np.array([list(v.co) for v in comp]); cont = {}; rig = 0
    for v in comp:
        d = v[dl]
        if not d: continue
        g = max(d.items(), key=lambda kv: kv[1])
        cont[gn[g[0]]] = cont.get(gn[g[0]], 0) + 1
        if g[1] > 0.99: rig += 1
    top = sorted(cont.items(), key=lambda kv: -kv[1])[:5]
    print('  %6d v  min %s max %s rígidos %5d  %s' % (len(comp), co.min(0).round(2), co.max(0).round(2), rig, top))
print('  ... menores:', [len(c) for c in ilhas[40:80]])
