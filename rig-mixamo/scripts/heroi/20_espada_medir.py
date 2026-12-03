"""Mede, clipe a clipe e quadro a quadro, a penetração da espada no corpo, na capa (rígida, como no arquivo) e no piso.
Penetração = triângulos da espada (lâmina, guarda ou pomo; o cabo fica na mão) cruzando triângulos do corpo (malha
deformada, sem a capa e sem a mão direita). Profundidade = maior distância à superfície entre os vértices da espada que
estão dentro do corpo (número de voltas > 0,5).
Uso: blender -b <pacote>/heroi-mixamo.blend -P 20_espada_medir.py -- <saida.json> [clipes...]"""
import bpy, sys, json, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import cena, espada
args = sys.argv[sys.argv.index('--') + 1:]
saida = Path(args[0]); nomes = args[1:] or [a.name for a in bpy.data.actions if not a.name.startswith('mx')]
sc = bpy.context.scene
Mo = espada.Modelo()
out = {}
for nome in nomes:
    act = cena.acao(Mo.A, nome); n = int(round(act.frame_range[1])); fr = []
    for k in range(n + 1):
        sc.frame_set(k); bpy.context.view_layer.update()
        fr.append(espada.medir_quadro(Mo, k))
    res = espada.resumo(fr); res['por_quadro'] = fr; out[nome] = res
    print(f"MEDIDO {nome:12s} q {n + 1:3d} | LÂMINA {espada.texto(res['lamina'])} | GUARDA {espada.texto(res['guarda'])} | POMO {espada.texto(res['pomo'])}", flush=True)
saida.write_text(json.dumps(out))
