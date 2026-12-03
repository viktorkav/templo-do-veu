"""Passo 9 do herói: provas por clipe, a partir do pacote assado (heroi-mixamo.blend + heroi_anims.json).
Para cada clipe: <clipe>.mp4 (três vistas lado a lado: frente, perfil direito e a vista do jogo, por trás e acima do
ombro direito) e <clipe>-mosaico.jpg (8 instantes × 3 vistas). A cápsula anda como no jogo: velocidade constante nos
laços (`speed`) e curva `root_motion` nas ações; o piso é uma grade de 0,5 m, para ler o deslize dos pés.
A capa aparece rígida (no jogo ela é movida por molas; ver as capturas do jogo).
Uso: blender -b <pacote>/heroi-mixamo.blend -P 09_provas.py -- <pacote> <pasta de saída> [clipes...]"""
import bpy, sys, json, math, os, tempfile, shutil
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).parent))
import cena
args = sys.argv[sys.argv.index('--') + 1:]
PAC = Path(args[0]); OUT = Path(args[1]); OUT.mkdir(parents=True, exist_ok=True)
man = json.loads((PAC / 'heroi_anims.json').read_text())
clipes = args[2:] or list(man['animations'])
sc, cam = cena.preparar()
sc.view_settings.exposure = 1.6
A = bpy.data.objects['Cavaleiro']
W = H = 640; MW = MH = 320
VISTAS = ['frente', 'perfil', 'jogo']

def raiz(m, k, fps):
    t = k / fps
    if m.get('loop') and m.get('speed', 0) > 0: return m['speed'] * t
    cur = m.get('root_motion', {}).get('curve_time_s_distance_m')
    if cur:
        for i in range(1, len(cur)):
            if t <= cur[i][0] + 1e-9:
                w = (t - cur[i - 1][0]) / max(1e-9, cur[i][0] - cur[i - 1][0]); return cur[i - 1][1] + w * (cur[i][1] - cur[i - 1][1])
        return cur[-1][1]
    return 0.0

for nome in clipes:
    m = man['animations'][nome]; fps = man['fps']
    n = int(round(m['duration'] * fps))
    cena.acao(A, nome)
    voltas = 3 if m.get('loop') and n < 60 else (2 if m.get('loop') else 1)
    total = n * voltas + (0 if m.get('loop') else 1)
    tmp = Path(tempfile.mkdtemp())
    mos_k = [round(n * i / 7) for i in range(8)]
    mos = {v: [] for v in VISTAS}
    for q in range(total):
        k = q % n if m.get('loop') else q
        d = raiz(m, q, fps)
        st = m.get('stick', [0, -1])                         # x = direita, y = +1 para trás; no Blender direita = -X, frente = -Y
        lat = 0.0
        cl = m.get('root_motion_lateral', {}).get('curve_time_s_distance_m')
        if cl: lat = cl[min(q, len(cl) - 1)][1]
        A.location = (-st[0] * d - lat, st[1] * d, 0)
        sc.frame_set(k); bpy.context.view_layer.update()
        alvo = Vector((-st[0] * d - lat, st[1] * d, 1.0))
        paineis = []
        for v in VISTAS:
            cena.mirar(cam, alvo, v)
            p = str(tmp / f'{v}_{q:04d}.png'); cena.render(sc, p, W, H); paineis.append(p)
            if q < n + 1 and q in mos_k and len(mos[v]) < 8:
                mos[v].append(p)
        cena.mosaico(paineis, 3, str(tmp / f'q_{q:04d}.png'), W, H)
    cena.video(str(tmp / 'q_%04d.png'), fps, str(OUT / f'{nome}.mp4'))
    arqs = sum((mos[v] for v in VISTAS), [])
    import subprocess
    red = []
    for i, p in enumerate(arqs):
        r = str(tmp / f'm_{i:02d}.png'); subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', p, '-vf', f'scale={MW}:{MH}', r], check=True); red.append(r)
    cena.mosaico(red, 8, str(OUT / f'{nome}-mosaico.jpg'), MW, MH)
    A.location = (0, 0, 0)
    shutil.rmtree(tmp)
    print('PROVA', nome, 'quadros', total, flush=True)
