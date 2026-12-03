"""Junta as partes de 22_espada_no_jogo.py e resume por trecho da captura. Uso: python3 resumo_jogo.py <pasta das partes> <saida.json>"""
import json, sys, glob
fr = []
for f in sorted(glob.glob(sys.argv[1] + '/[0-9].json')): fr += json.load(open(f))
fr.sort(key=lambda r: r['k'])
segs = []; ini = 0
for i in range(1, len(fr) + 1):
    if i == len(fr) or (fr[i]['label'], fr[i]['state']) != (fr[ini]['label'], fr[ini]['state']): segs.append((ini, i - 1)); ini = i
out = {'quadros': len(fr), 'trechos': [], 'por_quadro': fr}
tot = {p: {'corpo': 0, 'piso': 0, 'capa': 0} for p in ('lamina', 'guarda', 'pomo')}
for a, b in segs:
    rows = fr[a:b + 1]; t = {'de': a, 'ate': b, 'label': rows[0]['label'], 'state': rows[0]['state']}
    for p in ('lamina', 'guarda', 'pomo'):
        t[p] = {'corpo': sum(1 for r in rows if r[p]['cruza']), 'prof': max(r[p]['prof'] for r in rows), 'piso': sum(1 for r in rows if r[p]['piso'] > 0.003 and r['no_chao']),
                'piso_max': max((r[p]['piso'] for r in rows if r['no_chao']), default=0.0), 'capa': sum(1 for r in rows if r[p]['capa']),
                'ossos': sorted({o for r in rows for o in r[p]['ossos']})}
        for k in ('corpo', 'piso', 'capa'): tot[p][k] += t[p][k]
    out['trechos'].append(t)
    L, G, Pm = t['lamina'], t['guarda'], t['pomo']
    if any(t[p][k] for p in ('lamina', 'guarda', 'pomo') for k in ('corpo', 'piso', 'capa')):
        print(f"{a:4d}-{b:4d} {t['label'][:36]:36s} {t['state']:11s} | lâmina corpo {L['corpo']:2d} q {L['prof'] * 100:4.1f} cm {L['ossos'][:2]} piso {L['piso']:2d} q {L['piso_max'] * 100:4.1f} capa {L['capa']:2d} | guarda corpo {G['corpo']:2d} {G['prof'] * 100:4.1f} piso {G['piso']:2d} {G['piso_max'] * 100:4.1f} capa {G['capa']:2d} | pomo corpo {Pm['corpo']:2d} piso {Pm['piso']:2d} {Pm['piso_max'] * 100:4.1f} capa {Pm['capa']:2d}")
out['total'] = tot
print('TOTAL', len(fr), 'quadros |', tot)
json.dump(out, open(sys.argv[2], 'w'))
