"""Análise dos candidatos a golpe do confronto (ainda mxNN): por quadro, velocidade e posição da ponta da lâmina,
altura do quadril e dos pés, deslocamento do quadril, rumo do quadril. Uso: blender -b rig-mixamo/heroi/rig.blend -P 31_golpes_analise.py -- mx08 mx87 ..."""
import bpy, sys, json, math, numpy as np
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).parent))
import cena
R = Path(__file__).resolve().parents[3]
sc = bpy.context.scene; A = bpy.data.objects['Cavaleiro']; S = next(o for o in sc.objects if o.name.startswith('Espada'))
BASE = Vector((-0.725, -0.089, 0.971)); TIP = Vector((-1.4388, -0.1301, 1.3628))
info = json.loads((R / 'rig-mixamo/heroi/transferencia.json').read_text())
def rumo(v): return math.degrees(math.atan2(v[0], -v[1]))
for clip in [x for x in sys.argv[sys.argv.index('--') + 1:] if not x.startswith('--')]:
    cena.acao(A, clip); n = info[clip]['quadros']; prev = None; L = []; T = []
    for k in range(n + 1):
        sc.frame_set(k); bpy.context.view_layer.update()
        t = S.matrix_world @ TIP; b = S.matrix_world @ BASE; pel = A.pose.bones['pelve']; h = pel.head
        fr = pel.matrix.to_3x3() @ Vector((0, 0, 1))
        v = (t - prev).length * 30 if prev is not None else 0.0; prev = t.copy()
        pz = min(A.pose.bones[x].head.z for x in ('ponta_pe_l', 'ponta_pe_r')); pe = [A.pose.bones[x].head for x in ('pe_l', 'pe_r')]
        T.append((v, t.x - h.x, -(t.y - h.y), t.z, h.x, -h.y, h.z))
        L.append(f"q{k:3d} v {v:5.1f} ponta abs ({t.x:+.2f},{-t.y:+.2f},{t.z:.2f}) rel quadril (lado {t.x - h.x:+.2f}, frente {-(t.y - h.y):+.2f}) | quadril ({h.x:+.2f},{-h.y:+.2f},{h.z:.2f}) rumo {rumo(fr):+4.0f} | pés z {pe[0].z:.2f}/{pe[1].z:.2f} y {-pe[0].y:+.2f}/{-pe[1].y:+.2f} | base z {b.z:.2f}")
    T = np.array(T)
    print('GOLPE', clip, info[clip]['arquivo'], 'quadros', n, '| pico v', round(float(T[:, 0].max()), 1), 'em q', int(T[:, 0].argmax()), '| ponta z máx', round(float(T[:, 3].max()), 2), 'em q', int(T[:, 3].argmax()),
          '| quadril: frente final', round(float(T[-1, 5] - T[0, 5]), 2), 'lado final', round(float(T[-1, 4] - T[0, 4]), 2), 'z máx', round(float(T[:, 6].max()), 2))
    if '--resumo' in sys.argv:
        # janela rápida (>= 35% do pico) e trajetória da ponta nela
        pk = int(T[:, 0].argmax()); lim = 0.35 * T[pk, 0]; k0 = pk; k1 = pk
        while k0 - 1 > 0 and T[k0 - 1, 0] >= lim: k0 -= 1
        while k1 + 1 <= n and T[k1 + 1, 0] >= lim: k1 += 1
        print('   janela', k0 - 1, k1, '| ponta z na janela', [round(float(z), 2) for z in T[k0 - 1:k1 + 1, 3]], '| frente rel quadril', [round(float(z), 2) for z in T[k0 - 1:k1 + 1, 2]], '| lado', [round(float(z), 2) for z in T[k0 - 1:k1 + 1, 1]])
        print('   ponta z a cada 3 q', [round(float(z), 2) for z in T[::3, 3]]); print('   v a cada 3 q', [round(float(z), 1) for z in T[::3, 0]])
        print('   quadril frente a cada 3 q', [round(float(z), 2) for z in T[::3, 5]], '| lado', [round(float(z), 2) for z in T[::3, 4]], '| z', [round(float(z), 2) for z in T[::3, 6]])
    else: print('\n'.join('   ' + l for l in L))
