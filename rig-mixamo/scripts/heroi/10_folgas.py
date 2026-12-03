"""Folga da lâmina (base->ponta, constantes do jogo) e da guarda até os ossos das pernas, antebraço esquerdo e tronco,
por clipe; e distância do frasco ao corpo. Uso: blender -b <pacote>/heroi-mixamo.blend -P 10_folgas.py -- <pacote> [ações...]"""
import bpy, sys, json, math
from pathlib import Path
from mathutils import Vector, geometry
sys.path.insert(0, str(Path(__file__).parent))
import cena
args = sys.argv[sys.argv.index('--') + 1:]
PAC = Path(args[0]); nomes = args[1:]
sc = bpy.context.scene; A = bpy.data.objects['Cavaleiro']
S = next(o for o in sc.objects if o.name.startswith('Espada'))
BASE = Vector((-0.725, -0.089, 0.971)); TIP = Vector((-1.4388, -0.1301, 1.3628))
# cápsulas do corpo: (osso de cima, osso de baixo, raio aproximado da malha)
CAPS = [('coxa_l', 'canela_l', 0.09), ('canela_l', 'pe_l', 0.07), ('coxa_r', 'canela_r', 0.09), ('canela_r', 'pe_r', 0.07),
        ('pe_l', 'ponta_pe_l', 0.05), ('pe_r', 'ponta_pe_r', 0.05), ('braco_l', 'antebraco_l', 0.06), ('antebraco_l', 'mao_l', 0.05),
        ('pelve', 'coluna_3', 0.14), ('coluna_3', 'cabeca', 0.12), ('cabeca', 'cabeca_fim', 0.11)]
def dist(a0, a1, b0, b1):
    # menor distância entre dois segmentos (amostrada)
    best = 1e9
    for i in range(21):
        p = a0.lerp(a1, i / 20)
        q, _ = geometry.intersect_point_line(p, b0, b1)
        t = max(0.0, min(1.0, (q - b0).dot(b1 - b0) / max(1e-9, (b1 - b0).length_squared)))
        best = min(best, (p - b0.lerp(b1, t)).length)
    return best
out = {}
for nome in (nomes or [a.name for a in bpy.data.actions if not a.name.startswith('mx')]):
    act = cena.acao(A, nome); n = int(round(act.frame_range[1]))
    pior = {}; piso = (9.0, 0); sob = 0
    for k in range(n + 1):
        sc.frame_set(k); bpy.context.view_layer.update()
        b0 = S.matrix_world @ BASE; b1 = S.matrix_world @ TIP
        z = min(b0.z, b1.z)
        if z < piso[0]: piso = (round(z, 3), k)
        if z < -0.02: sob += 1
        for (o1, o2, r) in CAPS:
            d = dist(b0, b1, A.pose.bones[o1].head.copy(), A.pose.bones[o2].head.copy()) - r - 0.025
            key = f'{o1}'
            if key not in pior or d < pior[key][0]: pior[key] = (round(d, 3), k)
    ruins = {k: v for k, v in pior.items() if v[0] < 0.0}
    out[nome] = {'menor_folga_m': min(v[0] for v in pior.values()), 'onde': min(pior.items(), key=lambda kv: kv[1][0])[0], 'atravessa': {k: v for k, v in ruins.items()}, 'lamina_mais_baixa_m': piso[0], 'quadros_sob_o_piso': sob, 'quadros': n}
    print('FOLGA', nome, 'quadros', n, '| atravessa:', ruins if ruins else 'nada', '| menor folga:', min(pior.items(), key=lambda kv: kv[1][0]), '| lâmina mais baixa', piso, 'quadros sob o piso', sob)

if not nomes: (PAC / 'folgas.json').write_text(json.dumps(out, indent=1, ensure_ascii=False))
