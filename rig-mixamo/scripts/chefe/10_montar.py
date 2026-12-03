"""Monta o chefe do jogo sobre o esqueleto do Mixamo: 65 ossos levados à escala do jogo e renomeados,
ossos de serviço, pele copiada do FBX do Mixamo por posição, peças rígidas presas a um osso, espada na mão.
Uso: blender -b -P 10_montar.py   ->  rig-mixamo/chefe/base.blend + montagem.json"""
import bpy, sys, json
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree
sys.path.insert(0, str(Path(__file__).parent))
from comum import R, D, S, ZOFF, NOMES, DEDOS, jogo

# malhas texturizadas e pesos do rig anterior (para as máscaras de peças rígidas): a última versão instalada antes do rig do Mixamo
GLB = R / 'blender/personagens/chefe/versoes/instalada-ate-20261130-160658/chefe.glb'
if '--' in sys.argv and len(sys.argv) > sys.argv.index('--') + 1: GLB = Path(sys.argv[sys.argv.index('--') + 1])
# Pegada da VEDA no referencial do osso mao_r (metros do jogo): centro do oco dos dedos fechados e eixo do cabo.
# A orientação da lâmina foi reescolhida em 30/11 (09_orientar_lamina.py) para a varrida agachada passar rente ao piso.
# Em 30/11, 3a passada: a mão segura 30 cm mais perto do pomo (altura 0,25), para a guarda não entrar no punho da armadura do antebraço.
PEGADA = {'centro': (0.0, 0.42, 0.30), 'lamina': (0.966, 0.195, -0.172), 'altura_no_cabo': 0.25}
MAX_INFLUENCIAS = 4
rel = {}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(GLB))
sc = bpy.context.scene
velho = next(o for o in sc.objects if o.type == 'ARMATURE')
velho.animation_data_clear()
velho.name = 'velho'; velho.data.name = 'velho'
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
for o in list(sc.objects):
    if o.type == 'MESH' and o.parent is None: bpy.data.objects.remove(o, do_unlink=True)   # forma de osso do importador
malhas = {o.name: o for o in sc.objects if o.type == 'MESH'}
antes = set(sc.objects)
bpy.ops.import_scene.fbx(filepath=str(R / 'rig-mixamo/fbx/chefe/chefe__00__T_Pose.fbx'), use_anim=False)
mx = next(o for o in sc.objects if o.type == 'ARMATURE' and o not in antes)
mxm = next(o for o in sc.objects if o.type == 'MESH' and o not in antes)
mw = mx.matrix_world.copy()

def G(v): return Vector(v) * S + Vector((0, 0, ZOFF))
def ordem(arm):
    out = []
    def walk(b):
        out.append(b)
        for c in b.children: walk(c)
    for b in arm.data.bones:
        if b.parent is None: walk(b)
    return out

# ---------- esqueleto ----------
arm_data = bpy.data.armatures.new('Guardiao')
arm = bpy.data.objects.new('Guardiao', arm_data); sc.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
def novo(nome, matriz, comprimento, pai):
    eb = arm_data.edit_bones.new(nome)
    eb.head = (0, 0, 0); eb.tail = (0, comprimento, 0)
    eb.matrix = matriz
    eb.parent = arm_data.edit_bones[pai] if pai else None
    eb.use_connect = False
    return eb
novo('root', Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), 1.0, None)
alvo = {}
for b in ordem(mx):
    m = mw @ b.matrix_local
    m = Matrix.Translation(G(m.translation)) @ m.to_3x3().normalized().to_4x4()
    alvo[jogo(b.name)] = m
    novo(jogo(b.name), m, b.length * S, jogo(b.parent.name) if b.parent else 'root')
# molas do cendal e das correntes: mesmas posições de repouso do rig anterior
pais_mola = {'mola_velo_0': 'clavicula_l', 'mola_correnteD_0': 'bacia', 'mola_correnteE_0': 'bacia'}
for b in ordem(velho):
    if b.name.startswith('mola_'):
        novo(b.name, b.matrix_local.copy(), b.length, pais_mola.get(b.name, b.parent.name))
# espada: empunhadura constante na mão direita
Rh = alvo['mao_r']
a = (Rh.to_3x3() @ Vector(PEGADA['lamina'])).normalized()
centro = Rh @ Vector(PEGADA['centro'])
zmao = Rh.to_3x3().col[2]
n = (zmao - a * zmao.dot(a)).normalized()          # normal da face da lâmina: a palma
x = (-a).cross(n).normalized()                      # eixo X da espada (fios), com Y = -lâmina
origem = centro + a * PEGADA['altura_no_cabo']
espada_mundo = Matrix(((x.x, -a.x, n.x, origem.x), (x.y, -a.y, n.y, origem.y), (x.z, -a.z, n.z, origem.z), (0, 0, 0, 1)))
veda = malhas['VEDA']
ponta_local = min((v.co for v in veda.data.vertices), key=lambda c: c.y)
comprimento_lamina = -min(v.co.y for v in veda.data.vertices)
osso_arma = Matrix(((n.x, a.x, x.x, origem.x), (n.y, a.y, x.y, origem.y), (n.z, a.z, x.z, origem.z), (0, 0, 0, 1)))
if osso_arma.to_3x3().determinant() < 0:
    osso_arma = Matrix(((-n.x, a.x, x.x, origem.x), (-n.y, a.y, x.y, origem.y), (-n.z, a.z, x.z, origem.z), (0, 0, 0, 1)))
novo('mao_d_arma', osso_arma, comprimento_lamina, 'mao_r')
novo('ponta_veda', Matrix.Translation(a * comprimento_lamina) @ osso_arma, 0.6, 'mao_d_arma')
# punho esquerdo: centro do punho e nó do dedo médio
Lh = alvo['mao_l']
novo('punho_l', Lh @ Matrix.Translation((0, 0.42, 0.15)), 0.5, 'mao_l')
# ponto de impacto da pancada: o golpe escolhido é o pisão do pé direito, então o osso fica na sola, sob a junta dos dedos
sola = alvo['ponta_pe_r'].translation.copy(); sola.z = 0.0
novo('impacto_punho_l', Matrix.Translation(sola) @ alvo['pe_r'].to_3x3().to_4x4(), 0.3, 'pe_r')
bpy.ops.object.mode_set(mode='OBJECT')
erro_rot = max((arm_data.bones[k].matrix_local.to_3x3() - m.to_3x3()).col[i].length for k, m in alvo.items() for i in range(3))
erro_pos = max((arm_data.bones[k].matrix_local.translation - m.translation).length for k, m in alvo.items())
rel['ossos'] = len(arm_data.bones); rel['erro_repouso'] = {'rotacao': erro_rot, 'posicao_m': erro_pos}
print('ESQUELETO', len(arm_data.bones), 'ossos; erro de repouso contra o Mixamo: rot', erro_rot, 'pos', erro_pos, flush=True)

# ---------- pele ----------
mm = mxm.matrix_world.copy()
kd = KDTree(len(mxm.data.vertices))
for v in mxm.data.vertices: kd.insert(G(mm @ v.co), v.index)
kd.balance()
gmx = [jogo(g.name) for g in mxm.vertex_groups]

def pesos_mixamo(i):
    return {gmx[g.group]: g.weight for g in mxm.data.vertices[i].groups if g.weight > 1e-5}
def pesos_velhos(o, v):
    return {o.vertex_groups[g.group].name: g.weight for g in v.groups if g.weight > 1e-5}
def gravar(o, tabela):
    """tabela: lista de dicts {osso: peso} por vértice; limita a 4 influências e normaliza."""
    o.vertex_groups.clear()
    grupos = {}
    for i, w in enumerate(tabela):
        w = dict(sorted(w.items(), key=lambda kv: -kv[1])[:MAX_INFLUENCIAS])
        s = sum(w.values())
        for k, x in w.items():
            if k not in grupos: grupos[k] = o.vertex_groups.new(name=k)
            grupos[k].add([i], x / s, 'REPLACE')
    for m in list(o.modifiers):
        if m.type == 'ARMATURE': o.modifiers.remove(m)
    mod = o.modifiers.new('Armature', 'ARMATURE'); mod.object = arm
    w = o.matrix_world.copy(); o.parent = arm; o.parent_type = 'OBJECT'; o.matrix_world = w

# juntas antigas dos dedos x juntas do Mixamo: cada falange rígida vai ao osso cuja junta coincide com a dobradiça da malha
PT = {v: k for k, v in DEDOS.items()}
mapa_dedos = {}; tabela_dedos = []
for s in ('l', 'r'):
    for pt in DEDOS.values():
        anterior = f'mao_{s}'
        for k in (1, 2, 3):
            h = velho.data.bones[f'{pt}{k}_{s}'].head_local
            cand = [(f'{pt}{j}_{s}', (arm_data.bones[f'{pt}{j}_{s}'].head_local - h).length) for j in (1, 2, 3, 4)]
            melhor = min(cand, key=lambda c: c[1])
            destino = melhor[0] if melhor[1] < 0.16 else anterior
            mapa_dedos[f'{pt}{k}_{s}'] = destino; anterior = destino
            tabela_dedos.append({'falange': f'{pt}{k}_{s}', 'junta_mixamo_mais_proxima': melhor[0], 'distancia_m': round(melhor[1], 3), 'presa_a': destino})
            print('DEDO %-14s junta do Mixamo mais próxima %-14s a %.3f m -> %s' % (f'{pt}{k}_{s}', melhor[0], melhor[1], destino))
rel['dedos'] = tabela_dedos

corpo = malhas['Basalto e arcadas']
tab = []; dist = []
m_omb = np.zeros(len(corpo.data.vertices)); m_masc = np.zeros(len(corpo.data.vertices))
for v in corpo.data.vertices:
    co, i, d = kd.find(corpo.matrix_world @ v.co); dist.append(d)
    w = pesos_mixamo(i)
    velhos = pesos_velhos(corpo, v)
    saida = {}
    rigido = {}
    for lado in ('l', 'r'):
        if velhos.get(f'ombreira_{lado}', 0) > 0: rigido[f'clavicula_{lado}'] = velhos[f'ombreira_{lado}']
    if velhos.get('mascara', 0) > 0: rigido['mascara'] = velhos['mascara']
    resto = max(0.0, 1 - sum(rigido.values()))
    sw = sum(w.values())
    for k, x in w.items(): saida[k] = saida.get(k, 0) + x / sw * resto
    for k, x in rigido.items(): saida[k] = saida.get(k, 0) + x
    tab.append(saida)
gravar(corpo, tab)
tab_corpo = tab
kdc = KDTree(len(corpo.data.vertices))
for v in corpo.data.vertices: kdc.insert(corpo.matrix_world @ v.co, v.index)
kdc.balance()
rel['desvio_pele'] = {'Basalto e arcadas': {'max_m': max(dist), 'media_m': float(np.mean(dist))}}
print('PELE corpo: desvio máximo', max(dist), 'médio', np.mean(dist), flush=True)
for s in ('l', 'r'):
    o = malhas[f'Mão articulada {s}']; tab = []; dist = []
    for v in o.data.vertices:
        co, i, d = kd.find(o.matrix_world @ v.co); dist.append(d)
        g = max(pesos_velhos(o, v).items(), key=lambda kv: kv[1])[0]
        destino = mapa_dedos.get(g) or {f'mao_{s}': f'mao_{s}', f'torcao_antebraco_{s}': f'antebraco_{s}'}[g]
        tab.append({destino: 1.0})
    gravar(o, tab)
    rel['desvio_pele'][o.name] = {'max_m': max(dist), 'media_m': float(np.mean(dist))}
    print('PELE', o.name, 'desvio máximo', max(dist), flush=True)
for nome in ('Cendal rasgado da vigília', 'Corrente votiva D', 'Corrente votiva E'):
    o = malhas[nome]
    gravar(o, [pesos_velhos(o, v) for v in o.data.vertices])
o = malhas['Brasa das aduelas']
gravar(o, [dict(tab_corpo[kdc.find(o.matrix_world @ v.co)[1]]) for v in o.data.vertices])
o = malhas['Vigília no interior da máscara']
gravar(o, [{'mascara': 1.0} for v in o.data.vertices])
# espada rígida no osso da mão
veda.parent = arm; veda.parent_type = 'BONE'; veda.parent_bone = 'mao_d_arma'
bpy.context.view_layer.update()
veda.matrix_world = espada_mundo
for m in list(veda.modifiers): veda.modifiers.remove(m)
veda.vertex_groups.clear()

for o in (velho, mx, mxm): bpy.data.objects.remove(o, do_unlink=True)
for b in arm.pose.bones: b.rotation_mode = 'QUATERNION'
arm.show_in_front = False
sc.render.fps = 30
rel['pegada'] = PEGADA; rel['comprimento_lamina_m'] = comprimento_lamina
rel['nomes'] = {k: v for k, v in NOMES.items()}
rel['origem_malhas'] = str(GLB)
(D / 'montagem.json').write_text(json.dumps(rel, indent=1, ensure_ascii=False))
bpy.ops.wm.save_as_mainfile(filepath=str(D / 'base.blend'), compress=True)
print('MONTADO', D / 'base.blend', flush=True)
