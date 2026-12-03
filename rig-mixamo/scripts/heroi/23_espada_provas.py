"""Provas da correção da pegada, para um pacote (rodar uma vez no pacote de antes e outra no de depois, mesma vista):
- piores quadros: closes em duas vistas de cada (clipe, quadro, alvo);
- tira densa do rolamento: todos os quadros, de perfil e de três quartos.
Uso: blender -b <pacote>/heroi-mixamo.blend -P 23_espada_provas.py -- <pacote> <pasta de saída> <rótulo>"""
import bpy, sys, json, math
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).parent))
import cena, espada
_a = [x for x in sys.argv if not x.startswith('--so')]
PAC, OUT, TAG = Path(_a[-3]), Path(_a[-2]), _a[-1]
OUT.mkdir(parents=True, exist_ok=True)
man = json.loads((PAC / 'heroi_anims.json').read_text())
sc, cam = cena.preparar(); sc.view_settings.exposure = 1.6
A = bpy.data.objects['Cavaleiro']; S = next(o for o in sc.objects if o.name.startswith('Espada'))
BASE = Vector((-0.725, -0.089, 0.971)); TIP = Vector((-1.4388, -0.1301, 1.3628))
def alvo_de(tipo):
    if tipo == 'ponta': return S.matrix_world @ TIP.lerp(BASE, 0.25)
    if tipo == 'guarda': return S.matrix_world @ BASE
    if tipo == 'lamina': return S.matrix_world @ TIP.lerp(BASE, 0.5)
    return A.matrix_world @ A.pose.bones[tipo].head
# (clipe, quadro, alvo, [deslocamentos da câmera])
CASOS = [('roll', 0, 'canela_r', [(-1.2, -0.9, 0.5), (0.2, -1.5, 0.3)]),
         ('roll', 4, 'cabeca', [(-1.0, -1.0, 0.5), (0.9, -1.0, 0.6)]),
         ('roll', 13, 'cabeca', [(-1.1, -0.9, 0.7), (1.0, -0.8, 0.7)]),
         ('roll', 17, 'ponta', [(-1.3, -0.6, 0.35), (0.6, -1.3, 0.35)]),
         ('roll', 23, 'guarda', [(-1.0, -0.8, 0.4), (0.8, -0.9, 0.5)]),
         ('roll', 27, 'ponta', [(-1.3, -0.6, 0.35), (0.6, -1.3, 0.35)]),
         ('death', 72, 'ponta', [(-1.3, -0.7, 0.3), (0.5, -1.4, 0.3)]),
         ('death', 78, 'lamina', [(-1.4, -0.6, 0.35), (0.5, -1.4, 0.35)]),
         ('attack_1', 20, 'guarda', [(-0.2, -1.2, 0.3), (1.0, -0.6, 0.3)]),
         ('drink', 39, 'guarda', [(-0.9, -0.7, 0.2), (0.1, -1.1, 0.4)])]
W = H = 520
for nome, k, alvo, offs in ([] if '--so-rolo' in sys.argv else CASOS):
    cena.acao(A, nome); sc.frame_set(k); bpy.context.view_layer.update()
    c = alvo_de(alvo)
    for i, off in enumerate(offs):
        cena.mirar(cam, c, (Vector(off), 50, None)); cena.render(sc, str(OUT / f'pior_{nome}_{k:03d}_{i}_{TAG}.png'), W, H)
# tira densa do rolamento
m = man['animations']['roll']; cur = m['root_motion']['curve_time_s_distance_m']; n = int(round(m['duration'] * 30))
cena.acao(A, 'roll')
for k in range(n + 1):
    d = cur[min(k, len(cur) - 1)][1]
    A.location = (0, -d, 0); sc.frame_set(k); bpy.context.view_layer.update()
    h = A.matrix_world @ A.pose.bones['pelve'].head
    for v, off, orto in (('perfil', Vector((-7.0, 0, 0.1)), 2.1), ('tresq', Vector((-5.0, -5.0, 1.2)), 2.1)):
        cena.mirar(cam, Vector((h.x, h.y, 0.75)), (off, None, orto)); cena.render(sc, str(OUT / f'rolo_{v}_{k:03d}_{TAG}.png'), 400, 400)
A.location = (0, 0, 0)
print('PROVAS', TAG)
