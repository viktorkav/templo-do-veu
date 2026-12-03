import bpy, sys, os, tempfile, subprocess
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).parent)); from transferir import transferir
tpose, clip, out = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=tpose, use_anim=False)
A = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
m = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
act, erro, n = transferir(A, clip, 'teste')
print('TRANSFERIDO quadros', n, 'erro máximo (m)', round(erro, 6))
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'SINGLE'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; h = 1.8; cam.data.ortho_scale = h * 1.6
sc.render.resolution_x = 420; sc.render.resolution_y = 520
tmp = tempfile.mkdtemp(); shots = []; K = 8
hips = next(b.name for b in A.data.bones if b.name.endswith('Hips'))
for i in range(K):
    sc.frame_set(round(n * i / (K - 1)))
    c = A.matrix_world @ A.pose.bones[hips].head
    for nome, off, rot in (('f', Vector((0, -8, 0)), (1.5708, 0, 0)), ('l', Vector((8, 0, 0)), (1.5708, 0, 1.5708))):
        cam.location = Vector((c.x, c.y, h * 0.55)) + off; cam.rotation_euler = rot
        p = os.path.join(tmp, f'{nome}{i}.png'); sc.render.filepath = p; bpy.ops.render.render(write_still=True); shots.append(p)
ins = sum((['-i', p] for p in shots), [])
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *ins, '-filter_complex', f'xstack=inputs={2*K}:layout=' + '|'.join(f'{(k//2)*420}_{(k%2)*520}' for k in range(2*K)), out])
