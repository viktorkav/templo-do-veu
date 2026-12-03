"""Análise: geometria da espada do GLB do jogo (eixo, punho, guarda) e geometria do punho fechado da mão direita
nos clipes Sword And Shield, no espaço do osso RightHand. Uso: blender -b rig-mixamo/heroi/base.blend -P 03_analisar_espada.py"""
import bpy, sys, json, numpy as np
from pathlib import Path
from mathutils import Vector, Matrix
R = Path(__file__).resolve().parents[3]
sc = bpy.context.scene
A = bpy.data.objects['MixamoHeroi']; P = 'mixamorig:'
before = set(sc.objects)
bpy.ops.import_scene.gltf(filepath=str(R / 'jogo/assets/personagens/heroi.glb'))
novos = [o for o in sc.objects if o not in before]
G = next(o for o in novos if o.type == 'ARMATURE')
G.data.pose_position = 'REST'; bpy.context.view_layer.update()
for nome in ('Espada de uma mão', 'Frasco de âmbar'):
    o = next(o for o in novos if o.name.startswith(nome))
    co = np.array([o.data.vertices[i].co[:] for i in range(len(o.data.vertices))])
    w = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices])
    print('MALHA', nome, 'dados min', co.min(0).round(4), 'max', co.max(0).round(4), '| mundo min', w.min(0).round(4), 'max', w.max(0).round(4))
    c = co.mean(0); u, s, vt = np.linalg.svd(co - c, full_matrices=False)
    print('  centro', c.round(4), 'eixos', vt.round(4).tolist(), 'desvios', (s / np.sqrt(len(co))).round(4))
    ax = vt[0]; t = (co - c) @ ax
    print('  extensão no eixo', t.min().round(4), t.max().round(4), 'comprimento', (t.max() - t.min()).round(4))
    if 'Espada' in nome:
        # perfil: largura (2º eixo) e espessura (3º) ao longo do eixo, em fatias de 2 cm
        for a in np.arange(t.min(), t.max(), 0.02):
            m = (t >= a) & (t < a + 0.02)
            if m.sum() == 0: continue
            q = (co[m] - c)
            print(f'   fatia {a - t.min():.2f} n {m.sum():4d} largura {np.ptp(q @ vt[1]):.3f} espessura {np.ptp(q @ vt[2]):.3f} centro2 {(q @ vt[1]).mean():+.3f}')
        np.save(str(R / 'rig-mixamo/heroi/espada_pca.npy'), np.vstack([c, vt]))
print('BLADE const (Blender): base', (-0.725, -0.089, 0.971), 'tip', (-1.4388, -0.1301, 1.3628))
# punho fechado: posições das juntas dos dedos da mão direita no espaço do osso RightHand
dedos = ['Thumb', 'Index', 'Middle', 'Ring', 'Pinky']
for clip, frames in (('mx01', (0, 40)), ('mx05', (0, 20, 30)), ('mx07', (15,)), ('mx63', (0, 12)), ('mx02', (0,)), ('mx60', (0, 17)), ('mx65', (0,)), ('mx12', (8,)), ('mx14', (0,)), ('mx21', (0,)), ('mx26', (100,))):
    act = bpy.data.actions[clip]; A.animation_data.action = act
    if act.slots: A.animation_data.action_slot = act.slots[0]
    for f in frames:
        sc.frame_set(f)
        hand = A.pose.bones[P + 'RightHand']; inv = hand.matrix.inverted()
        d = {}
        for dd in dedos:
            for k in (1, 2, 3, 4):
                d[f'{dd}{k}'] = inv @ A.pose.bones[P + f'RightHand{dd}{k}'].head
        # curvatura: ângulo entre o metacarpo->falange e a direção da mão
        curl = {dd: round((d[f'{dd}4'] - d[f'{dd}1']).length / ((d[f'{dd}2'] - d[f'{dd}1']).length + (d[f'{dd}3'] - d[f'{dd}2']).length + (d[f'{dd}4'] - d[f'{dd}3']).length), 2) for dd in dedos}
        print('MAO', clip, f, 'abertura (1=aberta)', curl, 'len mão', round(hand.length, 4))
        if clip == 'mx01' and f == 0:
            for k, v in d.items(): print('   ', k, tuple(round(x, 4) for x in v))
            print('   ForeArm head', tuple(round(x, 4) for x in inv @ A.pose.bones[P + 'RightForeArm'].head))
            json.dump({k: list(v) for k, v in d.items()}, open(R / 'rig-mixamo/heroi/punho_mx01.json', 'w'))
