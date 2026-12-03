import bpy, numpy as np
from pathlib import Path
R = Path(__file__).resolve().parents[3]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(R / 'jogo/assets/personagens/chefe.glb'))
o = bpy.context.scene.objects['VEDA']
co = np.array([list(v.co) for v in o.data.vertices])
print('VEDA perfil por fatia de y (local): y, largura x, espessura z, n')
for y0 in np.arange(1.3, -5.2, -0.1):
    m = (co[:, 1] <= y0) & (co[:, 1] > y0 - 0.1)
    if m.sum(): print('  y %5.2f..%5.2f  x %5.2f..%5.2f  z %5.2f..%5.2f  n %d' % (y0 - 0.1, y0, co[m, 0].min(), co[m, 0].max(), co[m, 2].min(), co[m, 2].max(), m.sum()))
