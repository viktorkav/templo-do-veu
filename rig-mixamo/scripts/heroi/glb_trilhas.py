"""Lê do GLB, por animação, as trilhas dos ossos de serviço (frasco, mao_d_arma, capa_*) e diz quanto se afastam do
repouso do nó. Uso: python3 glb_trilhas.py <glb> [osso ...]"""
import sys, json, struct, math
p = sys.argv[1]; ossos = sys.argv[2:] or ['frasco', 'mao_d_arma']
b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); bin0 = 20 + n + 8
def acc(i):
    a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]
    k = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]
    off = bin0 + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    v = struct.unpack_from('<' + 'f' * (a['count'] * k), b, off)
    return [v[i * k:(i + 1) * k] for i in range(a['count'])]
idx = {nd.get('name'): i for i, nd in enumerate(j['nodes'])}
pior = {}
for an in j['animations']:
    for o in ossos:
        nd = j['nodes'][idx[o]]; rt = nd.get('translation', [0, 0, 0]); rr = nd.get('rotation', [0, 0, 0, 1])
        dt = da = None
        for ch in an['channels']:
            if ch['target']['node'] != idx[o]: continue
            vals = acc(an['samplers'][ch['sampler']]['output'])
            if ch['target']['path'] == 'translation': dt = max(math.dist(v, rt) for v in vals)
            if ch['target']['path'] == 'rotation': da = max(math.degrees(2 * math.acos(min(1, abs(sum(x * y for x, y in zip(v, rr)))))) for v in vals)
        print(f"{an['name']:12s} {o:11s} afastamento do repouso: posição {('%.3f m' % dt) if dt is not None else 'sem trilha'} · rotação {('%.1f°' % da) if da is not None else 'sem trilha'}")
