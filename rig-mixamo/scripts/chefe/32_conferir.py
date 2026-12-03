"""Confere o GLB final no Blender: (1) fidelidade ao clipe do Mixamo nos quadros que coincidem (slam, fator 0,5);
(2) deslize dos pés apoiados na caminhada (com o avanço do manifesto) e nos giros (com a rotação do jogo); (3) escalas e contagens.
Uso: blender -b -P 32_conferir.py -- <chefe.glb> <chefe_anims.json>"""
import bpy, sys, json, math
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from comum import *
glb, js = sys.argv[sys.argv.index('--') + 1:][:2]
man = json.loads(Path(js).read_text())['animations']
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene; sc.render.fps = 30
arm = next(o for o in sc.objects if o.type == 'ARMATURE')
rel = {'ossos': len(arm.data.bones), 'escalas': {o.name: [round(x, 6) for x in o.scale] for o in sc.objects if o.type in ('ARMATURE', 'MESH') and o.parent is not None or o.type == 'ARMATURE'},
       'triangulos': sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in sc.objects if o.type == 'MESH' and o.parent is not None), 'acoes': sorted(a.name for a in bpy.data.actions)}
nomes, pais, rest, comp = repouso()
def usar(nome):
    for _b in arm.pose.bones: _b.location = (0, 0, 0); _b.rotation_quaternion = (1, 0, 0, 0)      # trilha que o clipe não tem não herda a do anterior
    act = bpy.data.actions[nome]; arm.animation_data_create(); arm.animation_data.action = act
    if hasattr(arm.animation_data, 'action_slot') and act.slots: arm.animation_data.action_slot = act.slots[0]
    return act
def suave(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
# (1) fidelidade: phase2 é o Mutant Roaring inteiro a 0,6x, sem mistura; a cada 5 quadros de saída cai num quadro do Mixamo (3)
act = usar('phase2'); M = clipe('40'); f0, f1 = act.frame_range; esc = (f1 - f0) / man['phase2']['frames']
erro = 0.0; dedos = ('polegar', 'indicador', 'medio', 'anelar', 'minimo')
from mathutils import Vector
for j in range(0, man['phase2']['frames'] + 1, 5):
    x = f0 + j * esc
    sc.frame_set(int(math.floor(x)), subframe=x % 1.0)
    bpy.context.view_layer.update()
    for i, n in enumerate(nomes):
        if n.endswith('_r') and n[:-3] in dedos: continue
        erro = max(erro, (arm.matrix_world @ arm.pose.bones[n].head - Vector(M[j * 3 // 5, i, :3, 3])).length)
rel['fidelidade_phase2_m_jogo'] = erro; rel['fidelidade_phase2_mm_envio'] = erro / S * 1000
# (2) deslize dos pés
def deslize(nome):
    act = usar(nome); m = man[nome]; N = m['frames']; f0, f1 = act.frame_range; esc = (f1 - f0) / N
    pos = {k: [] for k in ('pe_l', 'ponta_pe_l', 'pe_r', 'ponta_pe_r')}
    for j in range(N + 1):
        sc.frame_set(int(math.floor(f0 + j * esc)), subframe=(f0 + j * esc) % 1.0)
        arm.location = (0, 0, 0); arm.rotation_euler = (0, 0, 0)
        if 'turn_degrees' in m: arm.rotation_euler = (0, 0, math.radians(m['turn_degrees']) * suave(j / N))
        if nome == 'walk': arm.location = (0, -m['speed'] * j / 30, 0)
        bpy.context.view_layer.update()
        for k in pos: pos[k].append(np.array(arm.matrix_world @ arm.pose.bones[k].head))
    out = {}
    for lado in ('l', 'r'):
        tz = np.array(pos[f'ponta_pe_{lado}']); z = tz[:, 2] - tz[:, 2].min()
        apoio = z < 0.05
        passo = np.linalg.norm(np.diff(tz[:, :2], axis=0), axis=1)
        d = float(passo[apoio[1:] & apoio[:-1]].sum()); n = int((apoio[1:] & apoio[:-1]).sum())
        out[lado] = {'quadros_apoiados': n, 'deslize_total_m': round(d, 3), 'deslize_max_por_quadro_m': round(float(passo[apoio[1:] & apoio[:-1]].max()) if n else 0.0, 4)}
    arm.location = (0, 0, 0); arm.rotation_euler = (0, 0, 0)
    return out
for nome in ('walk', 'idle'): rel['deslize_' + nome] = deslize(nome)
print(json.dumps(rel, indent=1, ensure_ascii=False))
(D / 'conferencia-glb.json').write_text(json.dumps(rel, indent=1, ensure_ascii=False))
