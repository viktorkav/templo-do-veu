"""Closes da pele e da armadura em poses extremas dos clipes finais (frente 3/4 e costas 3/4).
Uso: blender -b rig-mixamo/chefe/guardiao-mixamo.blend -P 31_detalhes.py -- saida.jpg clipe:quadro[:alvo[:dist]] ..."""
import bpy, sys, os, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from no_blender import *
args = sys.argv[sys.argv.index('--') + 1:]
sc = bpy.context.scene; arm = sc.objects['Guardiao']
cena_de_prova()
W = H = 800; sc.render.resolution_x = W; sc.render.resolution_y = H
cam = camera(); cam.data.lens = 40
tmp = tempfile.mkdtemp(); frente = []; costas = []
for item in args[1:]:
    p = item.split(':'); nome, f = p[0], int(p[1]); alvo = p[2] if len(p) > 2 else 'torax'; dist = float(p[3]) if len(p) > 3 else 15.0
    for _b in arm.pose.bones: _b.location = (0, 0, 0); _b.rotation_quaternion = (1, 0, 0, 0)      # trilha que o clipe não tem não herda a do anterior
    act = bpy.data.actions[nome]; arm.animation_data.action = act
    if hasattr(arm.animation_data, 'action_slot') and act.slots: arm.animation_data.action_slot = act.slots[0]
    sc.frame_set(f); bpy.context.view_layer.update()
    c = arm.matrix_world @ arm.pose.bones[alvo].head
    vistas = ((frente, Vector((-0.55, -1, 0.25))), (costas, Vector((0.6, 1, 0.3))))
    if alvo == 'mao_d_arma':      # pegada: câmera do lado de fora da mão, e outra a 70 graus
        fora = c - (arm.matrix_world @ arm.pose.bones['torax'].head); fora.z *= 0.3; fora.normalize()
        lado = Vector((-fora.y, fora.x, 0.25)).normalized()
        c = c + (arm.matrix_world @ arm.pose.bones['mao_d_arma'].matrix).to_3x3().col[1].normalized() * -0.45
        vistas = ((frente, fora + Vector((0, 0, 0.25))), (costas, fora * 0.35 + lado))
    for lista, d in vistas:
        mirar(cam, c + d.normalized() * dist, c)
        q = os.path.join(tmp, f'{len(frente)}{len(costas)}{d.y}.png'); sc.render.filepath = q; bpy.ops.render.render(write_still=True); lista.append(q)
mosaico(frente + costas, len(frente), args[0], W, H)
print('DETALHE', args[0])
