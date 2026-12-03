"""Quatro vistas próximas (frente, lado direito, 3/4 de cima, de trás) de um ponto do corpo num clipe:quadro. Com --corte, esconde o corpo e mostra só a espada por cima em vermelho translúcido.
Uso: blender -b <blend> -P 45_quatro_vistas.py -- saida.jpg clipe:quadro[:osso[:dist]] ..."""
import bpy, sys, os, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from no_blender import *
args = sys.argv[sys.argv.index('--') + 1:]
sc = bpy.context.scene; arm = sc.objects['Guardiao']
cena_de_prova()
W = H = 640; sc.render.resolution_x = W; sc.render.resolution_y = H
cam = camera(); cam.data.lens = 42
tmp = tempfile.mkdtemp(); tiles = []
sc.render.use_stamp = True; sc.render.use_stamp_note = True; sc.render.stamp_font_size = 18
for k in ('date', 'time', 'render_time', 'frame', 'camera', 'scene', 'filename', 'memory', 'hostname', 'lens', 'marker', 'sequencer_strip'):
    if hasattr(sc.render, 'use_stamp_' + k): setattr(sc.render, 'use_stamp_' + k, False)
VISTAS = (('frente', Vector((0, -1, 0.12))), ('lado direito', Vector((-1, 0, 0.12))), ('3/4 de cima', Vector((-0.7, -0.7, 0.75))), ('de trás', Vector((-0.35, 1, 0.2))))
itens = [a for a in args[1:] if not a.startswith('--')]
for item in itens:
    p = item.split(':'); nome, f = p[0], int(p[1]); alvo = p[2] if len(p) > 2 else 'mao_r'; dist = float(p[3]) if len(p) > 3 else 8.0
    for _b in arm.pose.bones: _b.location = (0, 0, 0); _b.rotation_quaternion = (1, 0, 0, 0)      # trilha que o clipe não tem não herda a do anterior
    act = bpy.data.actions[nome]; arm.animation_data.action = act
    if hasattr(arm.animation_data, 'action_slot') and act.slots: arm.animation_data.action_slot = act.slots[0]
    sc.frame_set(f); bpy.context.view_layer.update()
    c = arm.matrix_world @ arm.pose.bones[alvo].head
    for rot, d in VISTAS:
        mirar(cam, c + d.normalized() * dist, c)
        q = os.path.join(tmp, f'{len(tiles)}.png'); sc.render.stamp_note_text = f'{nome} q{f} {rot}'; sc.render.filepath = q; bpy.ops.render.render(write_still=True); tiles.append(q)
mosaico(tiles, 4, args[0], W, H)
print('VISTAS', args[0])
