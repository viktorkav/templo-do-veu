"""Mede se aplicar a ação do clipe (FBX sem pele) no esqueleto do FBX com pele reproduz as mesmas posições de mundo."""
import bpy, sys
tpose, clip = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=tpose, use_anim=False)
A = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
before = set(bpy.context.scene.objects)
bpy.ops.import_scene.fbx(filepath=clip, use_anim=True)
B = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE' and o not in before)
act = B.animation_data.action
A.animation_data_create(); A.animation_data.action = act
if hasattr(A.animation_data, 'action_slot') and act.slots: A.animation_data.action_slot = act.slots[0]
print('escalas', tuple(A.scale), tuple(B.scale))
# repouso
worst = sorted(((( B.matrix_world @ b.head_local) - (A.matrix_world @ A.data.bones[b.name].head_local)).length, b.name) for b in B.data.bones)[-4:]
print('repouso: maiores diferenças', [(round(d,4), n) for d, n in worst])
import math
rot = max(((B.matrix_world.to_3x3() @ b.matrix_local.to_3x3()).to_quaternion().rotation_difference((A.matrix_world.to_3x3() @ A.data.bones[b.name].matrix_local.to_3x3()).to_quaternion()).angle, b.name) for b in B.data.bones)
print('repouso: maior diferença de orientação (graus)', round(math.degrees(rot[0]), 3), rot[1])
f0, f1 = map(int, act.frame_range)
for f in (f0, (f0+f1)//2, f1):
    bpy.context.scene.frame_set(f)
    w = sorted((((B.matrix_world @ B.pose.bones[b.name].head) - (A.matrix_world @ A.pose.bones[b.name].head)).length, b.name) for b in B.data.bones)[-3:]
    print('quadro', f, 'maiores diferenças de posição', [(round(d,4), n) for d, n in w])
