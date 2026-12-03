"""Confere o FBX rigado pelo Mixamo: ossos, lados, proporções, pesos; e renderiza um clipe aplicado.
Uso: blender -b -P conferir_rig.py -- <personagem> <tpose.fbx> <clipe.fbx> <saida.png>"""
import bpy, sys
from mathutils import Vector
tag, tpose, clip, out = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=tpose, use_anim=False, automatic_bone_orientation=False)
arm = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
mw = arm.matrix_world
print('RIG', tag, 'ossos', len(arm.data.bones), 'escala', tuple(round(s,4) for s in arm.scale), 'malhas', [(m.name, len(m.data.vertices), len(m.vertex_groups)) for m in meshes])
for n in ('Hips','Spine2','Head','RightArm','RightForeArm','RightHand','LeftHand','RightUpLeg','RightLeg','RightFoot','LeftFoot','RightToeBase'):
    b = next((b for b in arm.data.bones if b.name.endswith(':'+n) or b.name == n), None)
    print('  ', n, tuple(round(x,3) for x in (mw @ b.head_local)) if b else 'AUSENTE')
print('  prefixo', arm.data.bones[0].name)
m = meshes[0]
sem = sum(1 for v in m.data.vertices if not v.groups)
print('  vértices sem peso', sem, 'de', len(m.data.vertices))
# aplica o clipe
before = set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=clip, use_anim=True, automatic_bone_orientation=False)
arm2 = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE' and o not in before)
act = arm2.animation_data.action
print('  clipe', act.name, 'quadros', tuple(act.frame_range), 'ossos do clipe', len(arm2.data.bones), 'iguais', sorted(b.name for b in arm2.data.bones) == sorted(b.name for b in arm.data.bones))
dif = max(((arm2.matrix_world @ b.head_local) - (mw @ arm.data.bones[b.name].head_local)).length for b in arm2.data.bones if b.name in arm.data.bones)
print('  maior diferença de repouso entre clipe e T-pose (m):', round(dif, 5))
arm.animation_data_create(); arm.animation_data.action = act
if hasattr(arm.animation_data, 'action_slot') and act.slots: arm.animation_data.action_slot = act.slots[0]
for o in list(bpy.context.scene.objects):
    if o not in before: bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'SINGLE'
sc.render.resolution_x = 2400; sc.render.resolution_y = 700
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'
f0, f1 = map(int, act.frame_range)
import tempfile, os, subprocess
tmp = tempfile.mkdtemp(); shots = []
zs = [ (m.matrix_world @ v.co).z for v in m.data.vertices ]; h = max(zs) - min(zs)
cam.data.ortho_scale = h * 1.5
sc.render.resolution_x = 500; sc.render.resolution_y = 600
for i in range(6):
    sc.frame_set(f0 + round((f1 - f0) * i / 5))
    hips = arm.pose.bones[[b.name for b in arm.data.bones if b.name.endswith('Hips')][0]]
    c = arm.matrix_world @ hips.head
    for nome, off, rot in (('f', Vector((0, -h*4, 0)), (1.5708, 0, 0)), ('l', Vector((h*4, 0, 0)), (1.5708, 0, 1.5708))):
        cam.location = Vector((c.x, c.y, h*0.5)) + off; cam.rotation_euler = rot
        p = os.path.join(tmp, f'{nome}{i}.png'); sc.render.filepath = p; bpy.ops.render.render(write_still=True); shots.append(p)
ins = sum((['-i', p] for p in shots), [])
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *ins, '-filter_complex', f'xstack=inputs=12:layout=' + '|'.join(f'{(k//2)*500}_{(k%2)*600}' for k in range(12)), out])
print('  prova', out)
