"""Close da mão direita com a espada em clipes de origem (ainda com os nomes mxNN).
Uso: blender -b rig-mixamo/heroi/rig.blend -P 05_prova_espada.py -- <saida.jpg> clipe:quadro ..."""
import bpy, sys, tempfile, os
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).parent))
import cena
args = sys.argv[sys.argv.index('--') + 1:]
saida, pares = args[0], [a.split(':') for a in args[1:]]
sc, cam = cena.preparar()
A = bpy.data.objects['Cavaleiro']
tmp = tempfile.mkdtemp(); shots = []
W, H = 560, 560
for clip, f in pares:
    cena.acao(A, clip); sc.frame_set(int(f))
    mao = A.pose.bones['mao_r']; arma = A.pose.bones['mao_d_arma']
    alvo = A.matrix_world @ arma.head
    y = (A.matrix_world.to_3x3() @ arma.y_axis)
    print('ESPADA', clip, f, 'direção da lâmina (x, y, z)', tuple(round(c, 2) for c in y), 'punho em', tuple(round(c, 2) for c in alvo))
    for i, off in enumerate((Vector((0, -1.1, 0.25)), Vector((-1.1, 0, 0.25)), Vector((0.5, 1.0, 0.45)), Vector((-0.2, -0.3, 1.1)))):
        cena.mirar(cam, alvo, (off, 50, None))
        p = os.path.join(tmp, f'{clip}_{f}_{i}.png'); cena.render(sc, p, W, H); shots.append(p)
    c = A.matrix_world @ A.pose.bones['pelve'].head
    for v in ('frente', 'jogo'):
        cena.mirar(cam, Vector((c.x, c.y, 1.0)), v)
        p = os.path.join(tmp, f'{clip}_{f}_{v}.png'); cena.render(sc, p, W, H); shots.append(p)
cena.mosaico(shots, 6, saida, W, H)
