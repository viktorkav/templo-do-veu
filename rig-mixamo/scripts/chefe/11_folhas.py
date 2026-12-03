"""Folha de contato de clipes de origem (sem cortar nem desacelerar) no esqueleto do jogo, com malha texturizada e espada.
Uso: blender -b rig-mixamo/chefe/base.blend -P 11_folhas.py -- NN [NN ...] [--k 12] [--de a --ate b]"""
import bpy, sys, os, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from no_blender import *
args = sys.argv[sys.argv.index('--') + 1:]
K = int(args[args.index('--k') + 1]) if '--k' in args else 12
de = int(args[args.index('--de') + 1]) if '--de' in args else None
ate = int(args[args.index('--ate') + 1]) if '--ate' in args else None
nns = [a for i, a in enumerate(args) if a.isdigit() and (i == 0 or args[i - 1] not in ('--k', '--de', '--ate'))]
sc = bpy.context.scene
arm = sc.objects['Guardiao']
rig = Rig(arm)
cena_de_prova(); boneco((0, -9, 0))
cam = camera(); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 19
W = H = 400
sc.render.resolution_x = W; sc.render.resolution_y = H
for k in ('date','time','render_time','frame','camera','scene','filename','memory','hostname','lens','marker','sequencer_strip'):
    if hasattr(sc.render, 'use_stamp_' + k): setattr(sc.render, 'use_stamp_' + k, False)
sc.render.stamp_font_size = 22
log = json.loads((D / 'transferencia.json').read_text())
out = D / 'folhas'; out.mkdir(exist_ok=True)
for nn in nns:
    M = clipe(nn); mov = decompor(M, rig.pais); bas = rig.bases(mov)
    a = de if de is not None else 0; b = ate if ate is not None else mov.n
    tmp = tempfile.mkdtemp(); shots = []
    quadros = [round(a + (b - a) * i / (K - 1)) for i in range(K)]
    for bloco in range(0, K, 6):
      for vista in ('lado', 'frente'):
        for f in quadros[bloco:bloco + 6]:
            rig.posar(bas, f)
            c = Vector((mov.pos[f][0], mov.pos[f][1], 7.6))
            if vista == 'lado': mirar(cam, c + Vector((-60, 0, 0)), c)
            else: mirar(cam, c + Vector((0, -60, 0)), c)
            p = os.path.join(tmp, f'{vista}{f:04d}.png'); sc.render.use_stamp = True; sc.render.stamp_note_text = f'q{f}'; sc.render.use_stamp_note = True; sc.render.filepath = p; bpy.ops.render.render(write_still=True); shots.append(p)
    nome = log[nn]['arquivo'][11:-4]
    saida = out / f'{nn}-{nome}{"" if de is None else f"-q{a}-{b}"}.jpg'
    mosaico(shots, 6, saida, W, H)
    print('FOLHA', saida, 'quadros', quadros, flush=True)
