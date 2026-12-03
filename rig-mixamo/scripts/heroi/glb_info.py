"""Resumo do JSON de um GLB. Uso: python3 glb_info.py <glb>"""
import sys, json, struct
p = sys.argv[1]
b = open(p, 'rb').read()
n = struct.unpack('<I', b[12:16])[0]
j = json.loads(b[20:20 + n])
print('bytes', len(b), 'gerador', j['asset'].get('generator'))
print('nós', len(j['nodes']), 'malhas', [(m['name'], len(m['primitives'])) for m in j['meshes']])
print('skins', [(s.get('name'), len(s['joints'])) for s in j.get('skins', [])])
print('materiais', [m['name'] for m in j.get('materials', [])])
print('imagens', [(i.get('name'), i.get('mimeType'), j['bufferViews'][i['bufferView']]['byteLength'] if 'bufferView' in i else i.get('uri')) for i in j.get('images', [])])
print('animações', [(a['name'], len(a['channels'])) for a in j.get('animations', [])])
for i, nd in enumerate(j['nodes']):
    if 'mesh' in nd or 'skin' in nd or nd.get('name') in ('mao_d_arma', 'frasco', 'Cavaleiro', 'root'):
        print(' nó', i, nd.get('name'), {k: v for k, v in nd.items() if k not in ('name',)})
acc = j['accessors']
for m in j['meshes']:
    for pr in m['primitives']:
        print(' prim', m['name'], {k: acc[v]['count'] for k, v in pr['attributes'].items()}, 'idx', acc[pr['indices']]['count'], 'mat', pr.get('material'))
print('extensões', j.get('extensionsUsed'))
if '-v' in sys.argv:
    a = j['animations'][0]
    paths = {}
    for c in a['channels']: paths[c['target']['path']] = paths.get(c['target']['path'], 0) + 1
    print(a['name'], paths, 'amostras', acc[a['samplers'][0]['input']]['count'], acc[a['samplers'][0]['input']].get('max'))
