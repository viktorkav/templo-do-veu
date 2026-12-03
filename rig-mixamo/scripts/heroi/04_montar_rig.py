"""Passo 4 do herói: monta o rig do jogo sobre o esqueleto do Mixamo.
- esqueleto: os 65 ossos do Mixamo como vieram (base.blend), renomeados para os nomes do jogo (nomes.py);
- ossos de serviço: 12 juntas da capa (filhas de coluna_3), mao_d_arma (filho de mao_r), frasco (filho de pelve);
- malha texturizada do jogo (64.002 vértices) com os pesos do Mixamo copiados por posição de repouso;
- espada e frasco como malhas rígidas nos seus ossos.
Grava rig-mixamo/heroi/rig.blend e rig-mixamo/heroi/rig.json (desvios e contagens).
Uso: blender -b rig-mixamo/heroi/base.blend -P 04_montar_rig.py"""
import bpy, sys, json, numpy as np
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
R = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).parent))
from nomes import NOMES, PREFIXO
OUT = R / 'rig-mixamo/heroi'
GLB = R / 'jogo/assets/personagens/heroi.glb'
sc = bpy.context.scene
A = bpy.data.objects['MixamoHeroi']
MM = bpy.data.objects['MalhaMixamo']
rel = {}

# ---------- malha do jogo ----------
# materiais e imagens que vieram no FBX do Mixamo saem antes, para os do GLB manterem os nomes (o Godot extrai as
# texturas com o nome da imagem: heroi_albedo.jpg etc.)
MM.data.materials.clear()
for m in list(bpy.data.materials): bpy.data.materials.remove(m)
for im in list(bpy.data.images): bpy.data.images.remove(im)
before = set(sc.objects)
bpy.ops.import_scene.gltf(filepath=str(GLB))
novos = [o for o in sc.objects if o not in before]
G = next(o for o in novos if o.type == 'ARMATURE')
GM = next(o for o in novos if o.type == 'MESH' and o.name.startswith('Armadura'))
S = next(o for o in novos if o.type == 'MESH' and o.name.startswith('Espada'))
F = next(o for o in novos if o.type == 'MESH' and o.name.startswith('Frasco'))
if G.animation_data: G.animation_data.action = None
for a in list(bpy.data.actions):
    if not a.name.startswith('mx'): bpy.data.actions.remove(a)
G.data.pose_position = 'REST'
bpy.context.view_layer.update()
assert all(abs(G.matrix_world[i][j] - (i == j)) < 1e-6 for i in range(4) for j in range(4))
assert all(abs(GM.matrix_world[i][j] - (i == j)) < 1e-6 for i in range(4) for j in range(4))
S_world = S.matrix_world.copy(); F_world = F.matrix_world.copy()
rel['malha'] = {'vertices': len(GM.data.vertices), 'materiais': [m.name for m in GM.data.materials]}

# pesos antigos por vértice
old_names = [g.name for g in GM.vertex_groups]
capa_idx = {g.index for g in GM.vertex_groups if g.name.startswith('capa_')}
old_w = []
for v in GM.data.vertices:
    old_w.append({old_names[g.group]: g.weight for g in v.groups if g.weight > 0})
soma_capa = np.array([sum(w for n, w in d.items() if n.startswith('capa_')) for d in old_w])
is_capa = soma_capa >= 0.5
rel['malha']['vertices_capa'] = int(is_capa.sum()); rel['malha']['vertices_corpo'] = int((~is_capa).sum())

# correspondência por posição com a malha devolvida pelo Mixamo
mm_names = [g.name for g in MM.vertex_groups]
kd = KDTree(len(MM.data.vertices))
for v in MM.data.vertices: kd.insert(MM.matrix_world @ v.co, v.index)
kd.balance()
desvios = np.zeros(len(GM.data.vertices)); par = np.full(len(GM.data.vertices), -1)
for v in GM.data.vertices:
    co, idx, d = kd.find(v.co)
    desvios[v.index] = d; par[v.index] = idx
corpo = ~is_capa
rel['correspondencia'] = {
    'vertices_mixamo': len(MM.data.vertices),
    'desvio_max_corpo_m': float(desvios[corpo].max()), 'desvio_medio_corpo_m': float(desvios[corpo].mean()),
    'mesma_ordem': bool((par[corpo] == np.arange(corpo.sum())).all()),
    'vertices_mixamo_usados': int(len(set(par[corpo].tolist()))),
    'desvio_min_capa_m': float(desvios[is_capa].min()),
}
# vértices do Mixamo na mesma posição têm os mesmos pesos? (a malha tem vértices duplicados nas costuras)
pior = 0.0
for vv in MM.data.vertices:
    co, idx, d = kd.find(MM.matrix_world @ vv.co)
    if idx != vv.index:
        a = {gp.group: gp.weight for gp in vv.groups}; b = {gp.group: gp.weight for gp in MM.data.vertices[idx].groups}
        pior = max(pior, max(abs(a.get(k, 0) - b.get(k, 0)) for k in set(a) | set(b)))
rel['correspondencia']['diferenca_max_de_peso_entre_duplicados'] = pior
print('CORRESPONDENCIA', json.dumps(rel['correspondencia']), flush=True)
assert rel['correspondencia']['desvio_max_corpo_m'] < 1e-4, 'malha do Mixamo não bate com a do jogo'

# ---------- ossos de serviço ----------
gb = {b.name: (b.head_local.copy(), b.tail_local.copy(), b.matrix_local.copy(), b.parent.name if b.parent else None) for b in G.data.bones}
bpy.context.view_layer.objects.active = A
bpy.ops.object.mode_set(mode='EDIT')
eb = A.data.edit_bones
rest_antes = {b.name: (b.head.copy(), b.tail.copy(), b.roll) for b in eb}
def novo(nome, pai, matriz, comprimento):
    b = eb.new(nome); b.head = (0, 0, 0); b.tail = (0, comprimento, 0); b.matrix = matriz; b.length = comprimento
    b.parent = eb[pai]; b.use_connect = False; b.use_deform = True
    return b
for lado in ('centro', 'd', 'e'):
    for k in (1, 2, 3, 4):
        n = f'capa_{lado}_{k}'; h, t, m, p = gb[n]
        novo(n, PREFIXO + 'Spine2' if k == 1 else f'capa_{lado}_{k - 1}', m, (t - h).length)
# frasco: assento no cinto escolhido por 26_frasco_assento.py (zona que acompanha a pelve; encostado na armadura).
# O osso vai junto com a malha, então a relação frasco–osso é a mesma de antes.
_fa = OUT / 'frasco_assento.json'
F_novo = Matrix(json.loads(_fa.read_text())['matriz_mundo_em_repouso']) if _fa.exists() else F_world.copy()
mover_frasco = F_novo @ F_world.inverted()
h, t, m, p = gb['frasco']
novo('frasco', PREFIXO + 'Hips', mover_frasco @ m, (t - h).length)
rel['frasco'] = {'assento': json.loads(_fa.read_text()) if _fa.exists() else 'original', 'deslocamento_do_centro_m': list((mover_frasco @ F_world.translation) - F_world.translation)}

# mao_d_arma: eixo do punho fechado dos clipes Sword And Shield, no espaço do osso da mão direita
punho = {k: Vector(v) for k, v in json.loads((OUT / 'punho_mx01.json').read_text()).items()}
def centro_circulo(pts):
    """Centro do círculo (mínimos quadrados) pelos pontos (y, z)."""
    P = np.array(pts); a = np.c_[2 * P, np.ones(len(P))]; b = (P ** 2).sum(1)
    c = np.linalg.lstsq(a, b, rcond=None)[0]
    return c[0], c[1], float(np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2))
centros = []
for d in ('Index', 'Middle', 'Ring', 'Pinky'):
    pts = [punho[f'{d}{k}'] for k in (1, 2, 3, 4)]
    cy, cz, r = centro_circulo([(p.y, p.z) for p in pts])
    centros.append((float(np.mean([p.x for p in pts])), cy, cz)); print('  círculo', d, round(cy, 4), round(cz, 4), 'raio', round(r, 4))
C = np.array(centros); cm = C.mean(0)
u = np.linalg.svd(C - cm)[2][0]
if u[0] < 0: u = -u                      # lâmina sai pelo lado do indicador e do polegar (+X da mão)
u = Vector(u).normalized(); p_h = Vector(cm)
v = (Vector((0, 1, 0)) - u * u.y).normalized()   # fio na direção dos nós dos dedos
n = u.cross(v).normalized()
pca = np.load(str(OUT / 'espada_pca.npy')); c_s = Vector(pca[0]); eixo = Vector(pca[1]); larg = Vector(pca[2]); norm = Vector(pca[3])
co = np.array([vv.co[:] for vv in S.data.vertices]); t = (co - pca[0]) @ pca[1]
b_dir = -eixo                              # do pomo para a ponta
w_dir = larg; m_dir = b_dir.cross(w_dir).normalized()
PEGA = 0.86                                # distância da ponta ao centro da mão ao longo do eixo (cabo de 0,82 a 1,00 m)
g = c_s + eixo * (float(t.min()) + PEGA)
RotH = Matrix((u, v, n)).transposed()      # colunas u, v, n: do quadro da espada alinhado para o espaço da mão
RotS = Matrix((b_dir, w_dir, m_dir)).transposed()
Rot = RotH @ RotS.inverted()
# Ajuste único da pega (11_otimizar_pega.py): giro em torno do centro do punho, no espaço da mão, escolhido para a
# lâmina não cruzar pernas, braço esquerdo, tronco nem cabeça em nenhum dos clipes do conjunto (o eixo exato do punho
# fechado atravessava a canela direita em 7 cm no andar). a = em torno de Y da mão (lâmina para fora do corpo),
# b = em torno de Z da mão (lâmina mais perpendicular ao antebraço).
import math
AJUSTE_A, AJUSTE_B = 20.0, -10.0
Aj = Matrix.Rotation(math.radians(AJUSTE_A), 4, 'Y') @ Matrix.Rotation(math.radians(AJUSTE_B), 4, 'Z')
T_hs = Matrix.Translation(p_h) @ Aj @ Rot.to_4x4() @ Matrix.Translation(-g)
rel['espada'] = {'eixo_punho_mao': list(u), 'centro_punho_mao': list(p_h), 'pega_da_ponta_m': PEGA, 'ajuste_graus': [AJUSTE_A, AJUSTE_B], 'comprimento_m': float(t.max() - t.min()),
                 'inclinacao_eixo_graus': float(np.degrees(np.arccos(max(-1, min(1, u.x)))))}
H0 = eb[PREFIXO + 'RightHand'].matrix.copy()
# osso: cabeça no centro do punho, Y ao longo da lâmina
Bm = Aj @ Matrix((v, u, v.cross(u))).transposed().to_4x4(); Bm.translation = p_h
novo('mao_d_arma', PREFIXO + 'RightHand', H0 @ Bm, 0.08)
S_rest = H0 @ T_hs
bpy.ops.object.mode_set(mode='OBJECT')
# repouso do Mixamo intacto?
bpy.ops.object.mode_set(mode='EDIT'); eb = A.data.edit_bones
dif = max(max((eb[nm].head - h).length, (eb[nm].tail - t).length, abs(eb[nm].roll - r)) for nm, (h, t, r) in rest_antes.items())
bpy.ops.object.mode_set(mode='OBJECT')
rel['repouso_mixamo_alterado_max'] = float(dif); assert dif < 1e-6

# ---------- nomes ----------
for b in list(A.data.bones):
    if b.name.startswith(PREFIXO): b.name = NOMES[b.name[len(PREFIXO):]]
# as ações mxNN não estão atribuídas ao esqueleto, então o Blender não corrige os caminhos sozinho
import re
n_fc = 0
for act in bpy.data.actions:
    for layer in act.layers:
        for strip in layer.strips:
            for slot in act.slots:
                bag = strip.channelbag(slot)
                if bag is None: continue
                for fc in bag.fcurves:
                    m = re.match(r'pose\.bones\["mixamorig:([^"]+)"\]\.(.+)', fc.data_path)
                    if m: fc.data_path = f'pose.bones["{NOMES[m.group(1)]}"].{m.group(2)}'; n_fc += 1
                for gr in bag.groups:
                    if gr.name.startswith(PREFIXO): gr.name = NOMES[gr.name[len(PREFIXO):]]
rel['curvas_renomeadas'] = n_fc
rel['ossos'] = {'total': len(A.data.bones), 'mixamo': 65, 'servico': len(A.data.bones) - 65}
assert len(A.data.bones) == 79
mm_novo = [NOMES[n[len(PREFIXO):]] for n in mm_names]

# ---------- pesos novos ----------
bone_names = {b.name for b in A.data.bones}
mm_w = [{mm_novo[gp.group]: gp.weight for gp in vv.groups if gp.weight > 0} for vv in MM.data.vertices]
GM.vertex_groups.clear()
grupos = {}
def grupo(nm):
    if nm not in grupos: grupos[nm] = GM.vertex_groups.new(name=nm)
    return grupos[nm]
for b in A.data.bones: grupo(b.name)
estat = {'corpo_com_capa_parcial': 0, 'max_influencias_antes': 0, 'podados': 0}
orfaos = set()
for i, d in enumerate(old_w):
    capa = {nm: w for nm, w in d.items() if nm.startswith('capa_')}
    sc_ = sum(capa.values())
    if is_capa[i]:
        resto = {nm: w for nm, w in d.items() if not nm.startswith('capa_')}
        for nm in resto:
            if nm not in bone_names: orfaos.add(nm)
        resto = {nm: w for nm, w in resto.items() if nm in bone_names}
    else:
        resto = mm_w[par[i]]
        if sc_ > 0: estat['corpo_com_capa_parcial'] += 1
    tot_capa = sum(d.values()); sc_n = sc_ / tot_capa if tot_capa > 0 else 0.0
    sr = sum(resto.values())
    w = {nm: ww / tot_capa for nm, ww in capa.items()}
    if sr > 0:
        for nm, ww in resto.items(): w[nm] = w.get(nm, 0) + ww / sr * (1 - sc_n)
    estat['max_influencias_antes'] = max(estat['max_influencias_antes'], len(w))
    if len(w) > 4:
        estat['podados'] += 1
        w = dict(sorted(w.items(), key=lambda kv: -kv[1])[:4])
    tot = sum(w.values())
    for nm, ww in w.items(): grupo(nm).add([i], ww / tot, 'REPLACE')
rel['pesos'] = estat; rel['pesos']['ossos_antigos_sem_correspondente'] = sorted(orfaos)
rel['pesos']['vertices_sem_peso'] = sum(1 for vv in GM.data.vertices if not vv.groups)
print('PESOS', json.dumps(rel['pesos'], ensure_ascii=False), flush=True)

# ---------- montagem ----------
for m in list(GM.modifiers): GM.modifiers.remove(m)
GM.parent = A; GM.matrix_parent_inverse = Matrix.Identity(4)
mod = GM.modifiers.new('Armature', 'ARMATURE'); mod.object = A
bpy.context.view_layer.update()
def prender(obj, osso, mundo):
    obj.parent = A; obj.parent_type = 'BONE'; obj.parent_bone = osso
    bpy.context.view_layer.update()
    b = A.data.bones[osso]
    pm = A.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_basis = pm.inverted() @ mundo
    bpy.context.view_layer.update()
    return max(abs(obj.matrix_world[i][j] - mundo[i][j]) for i in range(4) for j in range(4))
e1 = prender(S, 'mao_d_arma', S_rest)
e2 = prender(F, 'frasco', F_novo)
rel['prender_erro'] = [e1, e2]; assert e1 < 1e-5 and e2 < 1e-5
for o in list(sc.objects):
    if o not in (A, GM, S, F): bpy.data.objects.remove(o, do_unlink=True)
for ar in list(bpy.data.armatures):
    if ar.users == 0: bpy.data.armatures.remove(ar)
A.name = 'Cavaleiro'; A.data.name = 'Cavaleiro'
assert A.name == 'Cavaleiro'
for b in A.data.bones: b.use_deform = True
A.data.pose_position = 'POSE'
(OUT / 'rig.json').write_text(json.dumps(rel, indent=1, ensure_ascii=False))
for im in list(bpy.data.images):
    if im.packed_file is None and im.users == 0: bpy.data.images.remove(im)
for im in list(bpy.data.images):
    if im.packed_file is None and im.source == 'FILE' and not Path(bpy.path.abspath(im.filepath)).exists(): bpy.data.images.remove(im)
for me in list(bpy.data.meshes):
    if me.users == 0: bpy.data.meshes.remove(me)
rel['imagens'] = [(im.name, im.size[0], im.size[1], bool(im.packed_file)) for im in bpy.data.images]
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'rig.blend'))
print('RIG', json.dumps({k: v for k, v in rel.items() if k != 'pesos'}, ensure_ascii=False))
