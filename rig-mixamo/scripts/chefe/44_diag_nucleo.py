"""Diagnóstico: para clipe:quadro, onde estão os pontos da espada em relação às cápsulas de núcleo e quantos raios (6 eixos) batem no corpo a até 1,2 m."""
import bpy, sys, numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, str(Path(__file__).parent))
from capsulas import CAPS, raios, pontas, profundidade
args = sys.argv[sys.argv.index('--') + 1:]
sc = bpy.context.scene; arm = sc.objects['Guardiao']; corpo = sc.objects['Basalto e arcadas']; veda = sc.objects['VEDA']
RAIO = raios(arm, corpo)
vl = np.array([list(v.co) for v in veda.data.vertices])[::5]
for item in args:
    for _b in arm.pose.bones: _b.location = (0, 0, 0); _b.rotation_quaternion = (1, 0, 0, 0)      # trilha que o clipe não tem não herda a do anterior
    nome, f = item.split(':'); act = bpy.data.actions[nome]; arm.animation_data.action = act
    if hasattr(arm.animation_data, 'action_slot') and act.slots: arm.animation_data.action_slot = act.slots[0]
    sc.frame_set(int(f)); dg = bpy.context.evaluated_depsgraph_get()
    w = np.array(veda.evaluated_get(dg).matrix_world); pts = vl @ w[:3, :3].T + w[:3, 3]
    ca, cb = pontas(arm); dc = profundidade(pts, ca, cb, RAIO); d = -dc
    k = dc.max(1).argmax(); c = dc[k].argmax()
    ev = corpo.evaluated_get(dg); bvh = BVHTree.FromObject(ev, dg)
    print(item, 'ponto mais fundo: y local %.2f, mundo %s, cápsula %s (a %s b %s r %s) profundidade %.2f' % (vl[k, 1], np.round(pts[k], 2), CAPS[c][0], np.round(ca[c], 2), np.round(cb[c], 2), np.round(RAIO[c], 2), dc[k, c]))
    hits = []
    for dir in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        h = bvh.ray_cast(Vector(pts[k]), Vector(dir), 1.5); hits.append(round(h[3], 2) if h[0] is not None else None)
    print('   raios ±x ±y ±z:', hits, '| mão direita', np.round(np.array(arm.matrix_world @ arm.pose.bones['mao_r'].head), 2), '| espada: cabo', np.round(w[:3, 3], 2))
    # quantos pontos da espada, por faixa ao longo do eixo, estão cercados (>=5 raios batem)
    cerc = 0
    for i in np.where(dc.max(1) > 0.03)[0]:
        n = sum(bvh.ray_cast(Vector(pts[i]), Vector(dir), 1.5)[0] is not None for dir in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)))
        cerc += n >= 5
    print('   pontos no núcleo:', int((dc.max(1) > 0.03).sum()), 'dos quais cercados pela malha (>=5 de 6 raios):', cerc, 'de', len(pts))
