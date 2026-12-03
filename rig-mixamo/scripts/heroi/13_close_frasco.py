"""Close do frasco na mão esquerda no clipe de beber. Uso: blender -b <pacote>/heroi-mixamo.blend -P 13_close_frasco.py -- <saida.jpg> quadro ..."""
import bpy, sys, tempfile, os
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).parent))
import cena
args = sys.argv[sys.argv.index('--') + 1:]
sc, cam = cena.preparar(); sc.view_settings.exposure = 1.6
A = bpy.data.objects['Cavaleiro']; cena.acao(A, 'drink')
tmp = tempfile.mkdtemp(); shots = []; W = H = 520
for f in args[1:]:
    sc.frame_set(int(f)); bpy.context.view_layer.update()
    alvo = A.matrix_world @ A.pose.bones['mao_l'].tail
    for i, off in enumerate((Vector((0.1, -0.8, 0.1)), Vector((0.8, -0.2, 0.1)), Vector((-0.5, -0.6, 0.3)))):
        cena.mirar(cam, alvo, (off, 50, None)); p = os.path.join(tmp, f'{f}_{i}.png'); cena.render(sc, p, W, H); shots.append(p)
    cena.mirar(cam, Vector((0, 0, 1.15)), (Vector((1.2, -2.6, 0.3)), 35, None)); p = os.path.join(tmp, f'{f}_c.png'); cena.render(sc, p, W, H); shots.append(p)
cena.mosaico(shots, 4, args[0], W, H)
