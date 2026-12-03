"""Close da pegada: mão direita com a espada (e a esquerda, se estiver no cabo) em quadros de clipes de origem.
Uso: blender -b rig-mixamo/chefe/base.blend -P 12_close_mao.py -- saida.jpg NN:quadro [NN:quadro ...]"""
import bpy, sys, os, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from no_blender import *
args = sys.argv[sys.argv.index('--') + 1:]
saida = args[0]
sc = bpy.context.scene; arm = sc.objects['Guardiao']; rig = Rig(arm)
cena_de_prova()
for n in ('piso','lajes'): sc.objects[n].hide_render = True
cam = camera(); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 4.2
W = H = 560; sc.render.resolution_x = W; sc.render.resolution_y = H
tmp = tempfile.mkdtemp(); shots = []
for item in args[1:]:
    nn, f = item.split(':'); f = int(f)
    mov = decompor(clipe(nn), rig.pais); bas = rig.bases(mov); rig.posar(bas, f)
    bpy.context.view_layer.update()
    m = arm.matrix_world @ arm.pose.bones['mao_d_arma'].matrix
    c = m.translation + m.to_3x3().col[1] * 0.3
    for k, d in enumerate((Vector((-5, -6, 2.0)), Vector((-7, 2, 1.0)), Vector((1.5, -8, 3.0)), Vector((-3, 5, 4.0)))):
        mirar(cam, c + d.normalized() * 30, c)
        p = os.path.join(tmp, f'{nn}_{f}_{k}.png'); sc.render.filepath = p; bpy.ops.render.render(write_still=True); shots.append(p)
mosaico(shots, 4, saida, W, H)
print('CLOSE', saida)
