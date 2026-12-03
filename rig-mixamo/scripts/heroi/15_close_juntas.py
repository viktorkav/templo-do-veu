"""Closes de ombro, cotovelo, quadril e joelho em poses extremas, para procurar pele rasgando ou afundando.
Uso: blender -b <pacote>/heroi-mixamo.blend -P 15_close_juntas.py -- <saida.jpg> ação:quadro ..."""
import bpy, sys, tempfile, os
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).parent))
import cena
args = sys.argv[sys.argv.index('--') + 1:]
sc, cam = cena.preparar(); sc.view_settings.exposure = 1.6
A = bpy.data.objects['Cavaleiro']
tmp = tempfile.mkdtemp(); shots = []; W = H = 480
for par in args[1:]:
    clip, f = par.split(':'); cena.acao(A, clip); sc.frame_set(int(f)); bpy.context.view_layer.update()
    pb = A.pose.bones
    fwd = Vector((0, -1, 0))
    alvos = [(pb['braco_r'].head, Vector((-0.5, -0.9, 0.3))), (pb['braco_l'].head, Vector((0.5, -0.9, 0.3))), (pb['antebraco_r'].head, Vector((-0.8, -0.5, 0.1))),
             ((pb['coxa_l'].head + pb['coxa_r'].head) / 2, Vector((0.3, -1.3, 0.1))), ((pb['coxa_l'].head + pb['coxa_r'].head) / 2, Vector((-0.4, 1.3, 0.3))),
             ((pb['canela_l'].head + pb['canela_r'].head) / 2, Vector((-1.0, -0.9, 0.2)))]
    for i, (c, off) in enumerate(alvos):
        cena.mirar(cam, A.matrix_world @ c, (off, 45, None)); p = os.path.join(tmp, f'{clip}_{f}_{i}.png'); cena.render(sc, p, W, H); shots.append(p)
cena.mosaico(shots, 6, args[0], W, H)
