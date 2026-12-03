"""Mede quadro a quadro, nos clipes de origem: quadril, pés e lâmina (base e ponta, pelas constantes do jogo).
Uso: blender -b rig-mixamo/heroi/rig.blend -P 06_medir_golpes.py -- mx05 mx07 ..."""
import bpy, sys, json, math
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).parent))
import cena
R = Path(__file__).resolve().parents[3]
BASE = Vector((-0.725, -0.089, 0.971)); TIP = Vector((-1.4388, -0.1301, 1.3628))   # HERO_BLADE_* em coordenadas do Blender
sc = bpy.context.scene
A = bpy.data.objects['Cavaleiro']; S = next(o for o in sc.objects if o.name.startswith('Espada'))
info = json.loads((R / 'rig-mixamo/heroi/transferencia.json').read_text())
out = {}
for nome in sys.argv[sys.argv.index('--') + 1:]:
    cena.acao(A, nome); n = info[nome]['quadros']
    rows = []; prev = None
    for f in range(n + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        h = A.pose.bones['pelve'].head.copy(); tip = S.matrix_world @ TIP; base = S.matrix_world @ BASE
        lf = A.pose.bones['pe_l'].head.copy(); rf = A.pose.bones['pe_r'].head.copy()
        lt = A.pose.bones['ponta_pe_l'].head.copy(); rt = A.pose.bones['ponta_pe_r'].head.copy()
        hd = A.pose.bones['cabeca'].head.copy(); lh = A.pose.bones['mao_l'].head.copy(); rh = A.pose.bones['mao_r'].head.copy()
        v = (tip - prev).length * 30 if prev is not None else 0.0; prev = tip.copy()
        rows.append({'f': f, 'hips': list(h), 'tip': list(tip), 'base': list(base), 'lf': list(lf), 'rf': list(rf), 'lt': list(lt), 'rt': list(rt), 'tipv': v, 'head': list(hd), 'lh': list(lh), 'rh': list(rh)})
    out[nome] = rows
    print('CLIPE', nome, info[nome]['arquivo'], 'quadros', n)
    for r in rows:
        print(f"  q{r['f']:3d} quadril y {-r['hips'][1]:+.3f} x {r['hips'][0]:+.3f} z {r['hips'][2]:.3f} | ponta frente {-r['tip'][1]:+.2f} lado {r['tip'][0]:+.2f} alt {r['tip'][2]:.2f} v {r['tipv']:5.1f} | base frente {-r['base'][1]:+.2f} alt {r['base'][2]:.2f} | pé E z {r['lf'][2]:.3f} y {-r['lf'][1]:+.2f}  pé D z {r['rf'][2]:.3f} y {-r['rf'][1]:+.2f} | mão E z {r['lh'][2]:.2f} cabeça z {r['head'][2]:.2f}")
(R / 'rig-mixamo/heroi/quadros.json').write_text(json.dumps(out))
