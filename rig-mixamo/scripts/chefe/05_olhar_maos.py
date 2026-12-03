"""Close das mãos no FBX rigado pelo Mixamo: repouso e um quadro de clipe (pose vinda de clipes/NN.npz).
Uso: blender -b -P 05_olhar_maos.py -- NN quadro saida.png"""
import bpy, sys, os, tempfile, subprocess
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
R = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(R / 'rig-mixamo/scripts')); from transferir import ordem
nn, quadro, out = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(R / 'rig-mixamo/fbx/chefe/chefe__00__T_Pose.fbx'), use_anim=False)
sc = bpy.context.scene
A = next(o for o in sc.objects if o.type == 'ARMATURE')
nomes = ordem(A)
M = np.load(R / f'rig-mixamo/chefe/clipes/{nn}.npz')['M'][int(quadro)]
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'SINGLE'
sc.display.shading.show_cavity = True
sc.render.resolution_x = 700; sc.render.resolution_y = 700
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 0.42
tmp = tempfile.mkdtemp(); shots = []
def olhar(tag):
    for lado in ('Right', 'Left'):
        pb = A.pose.bones['mixamorig:' + lado + 'Hand']
        m = A.matrix_world @ pb.matrix
        c = m.translation + m.to_3x3().col[1].normalized() * 0.10
        # três vistas no referencial da mão: de +X, de -X e de +Z
        for eixo, nome in ((0, '+X'), (0, '-X'), (2, '+Z'), (2, '-Z')):
            d = m.to_3x3().col[eixo].normalized() * (1 if nome[0] == '+' else -1)
            cam.location = c + d * 3
            up = m.to_3x3().col[1].normalized() * -1
            z = d; x = up.cross(z).normalized(); y = z.cross(x)
            cam.matrix_world = Matrix(((x.x, y.x, z.x, cam.location.x), (x.y, y.y, z.y, cam.location.y), (x.z, y.z, z.z, cam.location.z), (0, 0, 0, 1)))
            p = os.path.join(tmp, f'{tag}{lado}{nome}.png'); sc.render.filepath = p; bpy.ops.render.render(write_still=True); shots.append(p)
olhar('rep')
inv = A.matrix_world.inverted()
for i, n in enumerate(nomes):
    A.pose.bones[n].matrix = inv @ Matrix(M[i].tolist()); bpy.context.view_layer.update()
olhar('pose')
ins = sum((['-i', p] for p in shots), [])
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *ins, '-filter_complex', f'xstack=inputs=16:layout=' + '|'.join(f'{(k%8)*700}_{(k//8)*700}' for k in range(16)), out])
