"""Provas dos clipes finais: vídeo (perfil | frente | vista do jogador) e mosaico, com malhas texturizadas, espada, correntes e cendal.
O giro e a caminhada recebem aqui o que o jogo aplica ao ator (rotação por smoothstep; avanço à velocidade do manifesto).
Uso: blender -b rig-mixamo/chefe/guardiao-mixamo.blend -P 30_provas.py -- clipe [clipe ...] [--so-mosaico]"""
import bpy, sys, os, tempfile, subprocess, shutil, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from no_blender import *
args = sys.argv[sys.argv.index('--') + 1:]
so_mosaico = '--so-mosaico' in args
clipes = [a for a in args if not a.startswith('--')]
man = json.loads((R / 'rig-mixamo/entrega/chefe/chefe_anims.json').read_text())['animations']
out = R / 'rig-mixamo/prova/chefe'; out.mkdir(parents=True, exist_ok=True)
sc = bpy.context.scene; arm = sc.objects['Guardiao']
cena_de_prova(); bon = boneco((5.5, -3.0, 0))
W = H = 480; sc.render.resolution_x = W; sc.render.resolution_y = H
for k in ('date', 'time', 'render_time', 'frame', 'camera', 'scene', 'filename', 'memory', 'hostname', 'lens', 'marker', 'sequencer_strip'):
    if hasattr(sc.render, 'use_stamp_' + k): setattr(sc.render, 'use_stamp_' + k, False)
sc.render.use_stamp = True; sc.render.use_stamp_note = True; sc.render.stamp_font_size = 18
orto = camera('orto'); orto.data.type = 'ORTHO'; orto.data.ortho_scale = 19
jog = camera('jogador'); jog.data.lens = 24; jog.data.sensor_width = 36
def suave(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
for nome in clipes:
    m = man[nome]; N = m['frames']
    for _b in arm.pose.bones: _b.location = (0, 0, 0); _b.rotation_quaternion = (1, 0, 0, 0)      # trilha que o clipe não tem não herda a do anterior
    act = bpy.data.actions[nome]; arm.animation_data.action = act
    if hasattr(arm.animation_data, 'action_slot') and act.slots: arm.animation_data.action_slot = act.slots[0]
    tmp = tempfile.mkdtemp()
    quadros = list(range(N + 1)) if not so_mosaico else sorted(set(round(N * i / 7) for i in range(8)))
    chave = set(round(N * i / 7) for i in range(8))
    if 'impact_frame' in m: chave = set(sorted(chave | {m['impact_frame']}, key=lambda f: (f != m['impact_frame'], abs(f - m['impact_frame'])))[:8]) if False else chave
    for f in quadros:
        sc.frame_set(f)
        arm.location = (0, 0, 0); arm.rotation_euler = (0, 0, 0)
        if 'turn_degrees' in m: arm.rotation_euler = (0, 0, math.radians(m['turn_degrees']) * suave(f / N))
        if nome == 'walk': arm.location = (0, -m['speed'] * f / FPS, 0)
        bpy.context.view_layer.update()
        hp = arm.matrix_world @ arm.pose.bones['bacia'].head
        for o, dz in zip(bon, (0.45, 1.2, 1.66)):
            o.location = (5.5, -3.0 + (arm.location.y if nome == 'walk' else 0), dz)
        c = Vector((hp.x, hp.y, 7.6))
        if nome in ('leap',): c.z = 10.5; orto.data.ortho_scale = 27
        else: orto.data.ortho_scale = 19
        sc.render.stamp_note_text = f'{nome} q{f} ({f / FPS:.2f} s)'
        for vista in ('perfil', 'frente', 'jogador'):
            if vista == 'perfil': sc.camera = orto; mirar(orto, c + Vector((-60, 0, 0)), c)
            elif vista == 'frente': sc.camera = orto; mirar(orto, c + Vector((0, -60, 0)), c)
            else:
                sc.camera = jog
                if nome == 'leap': mirar(jog, (16, -34, 1.6), (0, -12, 8.0))
                elif nome == 'walk': mirar(jog, (hp.x + 3, hp.y - 14, 1.6), (hp.x, hp.y, 5.6))
                else: mirar(jog, (3.0, -14, 1.6), (0, -1, 5.6))
            for o in bon:
                o.hide_render = vista != 'jogador' and False
            sc.render.filepath = os.path.join(tmp, f'{vista}{f:04d}.png'); bpy.ops.render.render(write_still=True)
    ks = sorted(chave)
    mosaico([os.path.join(tmp, f'{v}{f:04d}.png') for v in ('perfil', 'frente', 'jogador') for f in ks], len(ks), out / f'{nome}-mosaico.jpg', W, H)
    if not so_mosaico:
        partes = []
        for v in ('perfil', 'frente', 'jogador'): partes += ['-framerate', '30', '-i', os.path.join(tmp, f'{v}%04d.png')]
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *partes, '-filter_complex', 'hstack=inputs=3', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', str(out / f'{nome}.mp4')], check=True)
    shutil.rmtree(tmp)
    print('PROVA', nome, N + 1, 'quadros', flush=True)
