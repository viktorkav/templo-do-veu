"""Deslize dos pés medido na captura do jogo (captura_transicoes.gd): deslocamento horizontal da ponta do pé, no
mundo, enquanto ela está apoiada. Uso: python3 deslize_captura.py <indice.json>"""
import json, sys, math
fr = json.load(open(sys.argv[1]))['frames']
segs = []; ini = 0
for i in range(1, len(fr) + 1):
    if i == len(fr) or (fr[i]['label'], fr[i]['state']) != (fr[ini]['label'], fr[ini]['state']):
        segs.append((ini, i - 1)); ini = i
out = []
for a, b in segs:
    r = fr[a]; rows = fr[a:b + 1]
    if len(rows) < 6: continue
    res = {}
    for s, nome in ((0, 'E'), (1, 'D')):
        ys = [q['toes'][s][1] for q in rows]; chao = min(ys)
        total = 0.0; pior = 0.0; n = 0; corr = 0.0
        for i in range(len(rows) - 1):
            p, q = rows[i]['toes'][s], rows[i + 1]['toes'][s]
            if p[1] < chao + 0.012 and q[1] < chao + 0.012:
                d = math.hypot(q[0] - p[0], q[2] - p[2]); total += d; n += 1; corr += d; pior = max(pior, corr)
            else: corr = 0.0
        res[nome] = (n, round(total, 3), round(pior, 3))
    dist = math.hypot(rows[-1]['position'][0] - rows[0]['position'][0], rows[-1]['position'][2] - rows[0]['position'][2])
    out.append((a, b, r['label'], r['state'], round(dist, 2), res))
    print(f"{a:4d}-{b:4d} {r['label'][:34]:34s} {r['state']:11s} percorreu {dist:5.2f} m | pé E: {res['E'][0]:3d} quadros apoiado, pior apoio {res['E'][2]:.3f} m | pé D: {res['D'][0]:3d}, pior {res['D'][2]:.3f} m")
