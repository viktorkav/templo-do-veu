"""Pós-exportação: devolve às imagens do GLB os nomes do GLB de referência (o Godot extrai as texturas com esse nome)
e confere, por SHA-256, que os bytes das texturas são os mesmos. Uso: python3 08_ajustar_glb.py <novo.glb> <referência.glb>"""
import sys, json, struct, hashlib
novo, ref = sys.argv[1:3]
def ler(p):
    b = open(p, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + n]); bin0 = 20 + n + 8
    return b, j, n, bin0
def imagens(b, j, bin0):
    out = []
    for im in j.get('images', []):
        bv = j['bufferViews'][im['bufferView']]
        d = b[bin0 + bv.get('byteOffset', 0): bin0 + bv.get('byteOffset', 0) + bv['byteLength']]
        out.append((im.get('name'), hashlib.sha256(d).hexdigest()))
    return out
bn, jn, nn, b0n = ler(novo); br, jr, nr, b0r = ler(ref)
ref_por_hash = {h: nm for nm, h in imagens(br, jr, b0r)}
trocas = []
for im, (nm, h) in zip(jn['images'], imagens(bn, jn, b0n)):
    assert h in ref_por_hash, f'textura {nm} não tem os mesmos bytes da referência'
    if im.get('name') != ref_por_hash[h]: trocas.append((im.get('name'), ref_por_hash[h])); im['name'] = ref_por_hash[h]
assert len(jn['images']) == len(jr['images'])
js = json.dumps(jn, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
js += b' ' * ((4 - len(js) % 4) % 4)
resto = bn[20 + nn:]
saida = b'glTF' + struct.pack('<II', 2, 12 + 8 + len(js) + len(resto)) + struct.pack('<I', len(js)) + b'JSON' + js + resto
open(novo, 'wb').write(saida)
print('IMAGENS', len(jn['images']), 'iguais à referência por SHA-256; nomes acertados:', trocas)
print('SHA256', hashlib.sha256(saida).hexdigest(), len(saida), 'bytes')
