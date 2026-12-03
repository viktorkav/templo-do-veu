"""Closes: mão direita com a espada (3 ângulos) e cinto com o frasco, em quadros escolhidos.
Uso: blender -b <pacote>/heroi-mixamo.blend -P 12_closes.py -- <saida.jpg> ação:quadro ..."""
import bpy, sys, tempfile, os
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).parent))
import cena
args = sys.argv[sys.argv.index('--') + 1:]
saida, pares = args[0], [a.split(':') for a in args[1:]]
sc, cam = cena.preparar(); sc.view_settings.exposure = 1.6
A = bpy.data.objects['Cavaleiro']
tmp = tempfile.mkdtemp(); shots = []; W = H = 520
for clip, f in pares:
    cena.acao(A, clip); sc.frame_set(int(f)); bpy.context.view_layer.update()
    alvo = A.matrix_world @ A.pose.bones['mao_d_arma'].head
    fr = A.matrix_world @ A.pose.bones['frasco'].head
    for i, (c, off) in enumerate(((alvo, Vector((0, -0.9, 0.2))), (alvo, Vector((-0.9, 0.05, 0.2))), (alvo, Vector((0.35, 0.8, 0.35))), (fr, Vector((0.5, -0.9, 0.15))), (Vector((0, A.pose.bones['pelve'].head.y, 1.0)), Vector((-2.2, -3.0, 0.5))))):
        cena.mirar(cam, c, (off, 50 if i < 4 else 35, None))
        p = os.path.join(tmp, f'{clip}_{f}_{i}.png'); cena.render(sc, p, W, H); shots.append(p)
cena.mosaico(shots, 5, saida, W, H)
