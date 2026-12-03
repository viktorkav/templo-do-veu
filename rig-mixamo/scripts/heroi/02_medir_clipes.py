"""Passo 2: mede cada clipe transferido (deslocamento do quadril, altura mínima, deriva lateral, giro, pés, mão direita)
e gera uma folha de contato por clipe (frente e perfil) em rig-mixamo/heroi/folhas/.
Uso: blender -b rig-mixamo/heroi/base.blend -P 02_medir_clipes.py [-- mx05 mx06 ...]"""
import bpy, sys, json, math, os, tempfile, subprocess
from pathlib import Path
from mathutils import Vector
R = Path(__file__).resolve().parents[3]
OUT = R / 'rig-mixamo/heroi'; (OUT / 'folhas').mkdir(exist_ok=True)
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
sc = bpy.context.scene
A = bpy.data.objects['MixamoHeroi']
P = 'mixamorig:'
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'SINGLE'
sc.display.shading.show_cavity = True
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.6
W, H, K = 300, 340, 10
sc.render.resolution_x = W; sc.render.resolution_y = H
sc.render.film_transparent = False
info = json.loads((OUT / 'transferencia.json').read_text())
med = {}
for nome in sorted(info):
    if args and nome not in args: continue
    act = bpy.data.actions[nome]
    A.animation_data.action = act
    if act.slots: A.animation_data.action_slot = act.slots[0]
    n = info[nome]['quadros']
    hips = []; yaw = []; lf = []; rf = []; rh = []
    for f in range(n + 1):
        sc.frame_set(f)
        pb = A.pose.bones[P + 'Hips']
        hips.append(pb.head.copy())
        fw = pb.matrix.to_3x3() @ Vector((0, 0, 1))  # eixo Z do osso do quadril = frente no Mixamo
        yaw.append(math.degrees(math.atan2(fw.x, -fw.y)))
        lf.append(A.pose.bones[P + 'LeftFoot'].head.copy()); rf.append(A.pose.bones[P + 'RightFoot'].head.copy())
        rh.append(A.pose.bones[P + 'RightHand'].head.copy())
    d = hips[-1] - hips[0]
    m = {'arquivo': info[nome]['arquivo'], 'quadros': n, 'dur_s': round(n / 30, 4),
         'avanco_m': round(-d.y, 3), 'lateral_m': round(d.x, 3), 'dz_m': round(d.z, 3),
         'quadril_z_min': round(min(h.z for h in hips), 3), 'quadril_z_max': round(max(h.z for h in hips), 3), 'quadril_z_0': round(hips[0].z, 3),
         'avanco_max': round(max(-(h.y - hips[0].y) for h in hips), 3), 'avanco_min': round(min(-(h.y - hips[0].y) for h in hips), 3),
         'lateral_max_abs': round(max(abs(h.x - hips[0].x) for h in hips), 3),
         'yaw0': round(yaw[0], 1), 'yawN': round(yaw[-1], 1),
         'pe_z_max': round(max(max(p.z for p in lf), max(p.z for p in rf)), 3),
         'pe_z_min': round(min(min(p.z for p in lf), min(p.z for p in rf)), 3),
         'mao_d_z_max': round(max(p.z for p in rh), 3),
         'laco_pos_m': round(max((A.pose.bones[b.name].head - Vector((d.x, d.y, 0))).length for b in A.data.bones) and 0, 3)}
    med[nome] = m
    print('MED', nome, json.dumps(m, ensure_ascii=False), flush=True)
    tmp = tempfile.mkdtemp(); shots = []
    for i in range(K):
        f = round(n * i / (K - 1)); sc.frame_set(f)
        c = A.pose.bones[P + 'Hips'].head
        for v, off, rot in (('f', Vector((0, -8, 0)), (math.pi / 2, 0, 0)), ('l', Vector((8, 0, 0)), (math.pi / 2, 0, math.pi / 2))):
            cam.location = Vector((c.x, c.y, 1.0)) + off; cam.rotation_euler = rot
            p = os.path.join(tmp, f'{v}{i}.png'); sc.render.filepath = p; bpy.ops.render.render(write_still=True); shots.append(p)
    ins = sum((['-i', p] for p in shots), [])
    lay = '|'.join(f'{(k // 2) * W}_{(k % 2) * H}' for k in range(2 * K))
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *ins, '-filter_complex', f'xstack=inputs={2 * K}:layout={lay}', str(OUT / 'folhas' / f'{nome}.png')])
if not args: (OUT / 'medidas.json').write_text(json.dumps(med, indent=1, ensure_ascii=False))
