"""Closes do frasco no cinto: perfil direito, perfil esquerdo, frente, três quartos e costas, em quadros de clipes.
Uso: blender -b <pacote>/heroi-mixamo.blend -P 25_frasco_provas.py -- <saida.jpg> clipe:quadro ..."""
import bpy, sys, tempfile, os
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).parent))
import cena
args = sys.argv[sys.argv.index('--') + 1:]
sc, cam = cena.preparar(); sc.view_settings.exposure = 1.6
A = bpy.data.objects['Cavaleiro']
tmp = tempfile.mkdtemp(); shots = []; W = H = 440
for par in args[1:]:
    clip, f = par.split(':'); cena.acao(A, clip); sc.frame_set(int(f)); bpy.context.view_layer.update()
    c = A.matrix_world @ A.pose.bones['pelve'].head; c = Vector((c.x, c.y, c.z + 0.05))
    for i, off in enumerate((Vector((-7, 0, 0.1)), Vector((7, 0, 0.1)), Vector((0, -7, 0.1)), Vector((4.5, -5.5, 0.6)), Vector((1.5, 6.8, 0.6)))):
        cena.mirar(cam, c, (off, None, 1.25)); p = os.path.join(tmp, f'{clip}_{f}_{i}.png'); cena.render(sc, p, W, H); shots.append(p)
cena.mosaico(shots, 5, args[0], W, H)
