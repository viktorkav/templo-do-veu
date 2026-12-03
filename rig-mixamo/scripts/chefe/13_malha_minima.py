"""Ponto mais baixo das malhas das mãos, da espada e do corpo em quadros de clipes de origem (o contato real, não o osso).
Uso: blender -b rig-mixamo/chefe/base.blend -P 13_malha_minima.py -- NN:q0-q1 [NN:q0-q1 ...]"""
import bpy, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from no_blender import *
sc = bpy.context.scene; arm = sc.objects['Guardiao']; rig = Rig(arm)
for item in sys.argv[sys.argv.index('--') + 1:]:
    nn, faixa = item.split(':'); q0, q1 = map(int, faixa.split('-'))
    mov = decompor(clipe(nn), rig.pais); bas = rig.bases(mov)
    for f in range(q0, q1 + 1):
        rig.posar(bas, f); bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get(); out = []
        for nome in ('Mão articulada l', 'Mão articulada r', 'VEDA', 'Basalto e arcadas'):
            o = sc.objects[nome].evaluated_get(dg); me = o.to_mesh()
            co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
            w = np.array(o.matrix_world); p = co @ w[:3, :3].T + w[:3, 3]
            i = p[:, 2].argmin(); out.append('%s %.2f em (%.1f, %.1f)' % (nome.split()[0] + nome[-2:], p[i, 2], p[i, 0], p[i, 1]))
            o.to_mesh_clear()
        print('MIN', nn, 'q%d' % f, ' | '.join(out), flush=True)
