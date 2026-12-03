"""Monta as folhas antes × depois da correção da pegada. Uso: python3 montar_provas_pega.py <pasta dos quadros> <pasta de saída>"""
import sys, subprocess, glob, os
T, O = sys.argv[1], sys.argv[2]
def xstack(arqs, col, w, h, saida):
    ins = sum((['-i', a] for a in arqs), [])
    lay = '|'.join(f'{(i % col) * w}_{(i // col) * h}' for i in range(len(arqs)))
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *ins, '-filter_complex', f'xstack=inputs={len(arqs)}:layout={lay}:fill=black', '-q:v', '3', saida], check=True)
casos = sorted({os.path.basename(f)[5:-12] for f in glob.glob(T + '/pior_*_0_antes.png')})
# piores quadros: por caso, linha = antes (2 vistas) | depois (2 vistas)
arqs = []
for c in casos: arqs += [f'{T}/pior_{c}_0_antes.png', f'{T}/pior_{c}_1_antes.png', f'{T}/pior_{c}_0_depois.png', f'{T}/pior_{c}_1_depois.png']
half = (len(casos) + 1) // 2
xstack(arqs[:half * 4], 4, 520, 520, O + '/pega-piores-quadros-1.jpg'); xstack(arqs[half * 4:], 4, 520, 520, O + '/pega-piores-quadros-2.jpg')
print('casos, na ordem das linhas (colunas: antes vista A, antes vista B, depois vista A, depois vista B):', casos[:half], '|', casos[half:])
n = len(glob.glob(T + '/rolo_perfil_*_antes.png'))
for v in ('perfil', 'tresq'):
    for parte, (a, b) in enumerate(((0, 16), (16, n))):
        arqs = []
        for i in range(a, b, 8):
            for tag in ('antes', 'depois'):
                arqs += [f'{T}/rolo_{v}_{k:03d}_{tag}.png' for k in range(i, min(b, i + 8))]
        xstack(arqs, 8, 400, 400, O + f'/pega-rolamento-tira-{v}-{parte + 1}.jpg')
print('tira do rolamento:', n, 'quadros; 8 por linha; linhas alternadas antes, depois; arquivo 1 = q0–15, arquivo 2 = q16–31')
