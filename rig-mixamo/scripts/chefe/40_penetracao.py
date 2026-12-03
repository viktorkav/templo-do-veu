"""Mede, quadro a quadro, quanto a espada VEDA (e o pano, as correntes e as luzes) entra no corpo do próprio chefe, com a malha deformada.
Para cada ponto de amostra do adereço: vértice do corpo mais próximo; conta como dentro se está atrás da superfície (normal) a até 1,5 m
e a menos de 0,30 m de lado. Corpo = 'Basalto e arcadas' sem a mão direita + 'Mão articulada l'.
Desde a passada 5 soma-se o miolo de cada osso (capsulas.py): ponto dentro do miolo conta, mesmo quando a casca engana a medida por malha.
Uso: blender -b <guardiao-mixamo.blend> -P 40_penetracao.py -- <rotulo> clipe [clipe ...]   -> chefe/penetracao/<rotulo>-<clipe>.json"""
import bpy, sys, json
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.kdtree import KDTree
sys.path.insert(0, str(Path(__file__).parent))
from comum import D
from capsulas import CAPS, raios, pontas, profundidade
args = sys.argv[sys.argv.index('--') + 1:]
rotulo, clipes = args[0], args[1:]
OUT = D / 'penetracao'; OUT.mkdir(exist_ok=True)
sc = bpy.context.scene; arm = sc.objects['Guardiao']
corpo = sc.objects['Basalto e arcadas']; mao_l = sc.objects['Mão articulada l']; mao_r = sc.objects['Mão articulada r']
PARTE = {'bacia': 'bacia e saiote', 'lombar': 'tronco', 'peito': 'tronco', 'torax': 'tronco', 'pescoco': 'cabeça', 'mascara': 'cabeça e chifres', 'topo_mascara': 'cabeça e chifres',
         'clavicula_l': 'ombreira esquerda', 'clavicula_r': 'ombreira direita', 'braco_l': 'braço esquerdo', 'antebraco_l': 'antebraço esquerdo', 'braco_r': 'braço direito',
         'antebraco_r': 'antebraço direito', 'femur_l': 'coxa esquerda', 'femur_r': 'coxa direita', 'canela_l': 'canela esquerda', 'canela_r': 'canela direita',
         'pe_l': 'pé esquerdo', 'ponta_pe_l': 'pé esquerdo', 'pe_r': 'pé direito', 'ponta_pe_r': 'pé direito'}
def dominante(o):
    gn = [g.name for g in o.vertex_groups]; out = []
    for v in o.data.vertices:
        g = max(v.groups, key=lambda g: g.weight); out.append(gn[g.group])
    return out
dom = dominante(corpo)
RAIO = raios(arm, corpo, verbose=True); ISENTO = np.array([c[3] for c in CAPS])
usa = np.array([d != 'mao_r' and not d.endswith('_r') or d in PARTE for d in dom])
usa &= np.array([not (d.startswith(('polegar', 'indicador', 'medio', 'anelar', 'minimo')) or d == 'mao_r') for d in dom])
dom_r = dominante(mao_r)
partes = [PARTE.get(d, d) for d in dom] + ['mão esquerda'] * len(mao_l.data.vertices) + ['antebraço direito'] * len(dom_r)
usa = np.concatenate([usa, np.ones(len(mao_l.data.vertices), bool), np.array([d == 'antebraco_r' for d in dom_r])])
idx_usa = np.where(usa)[0]
# amostras dos adereços
def amostras(o, passo):
    co = np.array([list(v.co) for v in o.data.vertices])[::passo]
    return co
veda = sc.objects['VEDA']; vl = amostras(veda, 5)
zona = np.where(vl[:, 1] < -0.82, 'lâmina', np.where(vl[:, 1] < -0.38, 'guarda', np.where(vl[:, 1] > 0.86, 'pomo', 'cabo')))
OUTROS = {'cendal': 'Cendal rasgado da vigília', 'corrente D': 'Corrente votiva D', 'corrente E': 'Corrente votiva E', 'brasa': 'Brasa das aduelas', 'luz da máscara': 'Vigília no interior da máscara'}
def mundo_malha(o, dg):
    ev = o.evaluated_get(dg); me = ev.to_mesh()
    n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get('co', co); no = np.empty(n * 3); me.vertices.foreach_get('normal', no)
    w = np.array(ev.matrix_world); co = co.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]; no = no.reshape(-1, 3) @ w[:3, :3].T
    ev.to_mesh_clear(); return co, no
def fundo(pts, kd, co, no):
    """profundidade (m) de cada ponto dentro do corpo; 0 se fora. Devolve também o índice do vértice mais próximo."""
    prof = np.zeros(len(pts)); qual = np.zeros(len(pts), int)
    for i, p in enumerate(pts):
        c, j, d = kd.find(Vector(p))
        v = p - co[j]; s = float(v @ no[j])
        if s < 0 and -s < 1.5:
            lado = np.linalg.norm(v - s * no[j])
            if lado < 0.30: prof[i] = -s; qual[i] = j
    return prof, qual
for nome in clipes:
    for _b in arm.pose.bones: _b.location = (0, 0, 0); _b.rotation_quaternion = (1, 0, 0, 0)      # trilha que o clipe não tem não herda a do anterior
    act = bpy.data.actions[nome]; arm.animation_data.action = act
    if hasattr(arm.animation_data, 'action_slot') and act.slots: arm.animation_data.action_slot = act.slots[0]
    f0, f1 = map(int, act.frame_range)
    linhas = []; res = {'clipe': nome, 'quadros': f1 - f0 + 1, 'espada': {}, 'outros': {}}
    porq = []; pior = (0.0, -1, '', '')
    cont = {k: {'quadros': 0, 'max': 0.0, 'quadro_max': -1} for k in OUTROS}
    for f in range(f0, f1 + 1):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        c1, n1 = mundo_malha(corpo, dg); c2, n2 = mundo_malha(mao_l, dg); c3, n3 = mundo_malha(mao_r, dg)
        co = np.concatenate([c1, c2, c3])[idx_usa]; no = np.concatenate([n1, n2, n3])[idx_usa]
        kd = KDTree(len(co))
        for i, p in enumerate(co): kd.insert(p, i)
        kd.balance()
        w = np.array(veda.evaluated_get(dg).matrix_world); pts = vl @ w[:3, :3].T + w[:3, 3]
        prof, qual = fundo(pts, kd, co, no)
        # contatos que são a própria pegada não contam: cabo junto do punho direito; mão esquerda fechada no cabo ou no pomo
        parte_pt = [''] * len(pts)
        for i in np.where(prof > 0)[0]:
            pt = partes[idx_usa[qual[i]]]; parte_pt[i] = pt
            if (zona[i] == 'cabo' and pt in ('antebraço direito', 'braço direito')) or (zona[i] in ('cabo', 'pomo') and pt == 'mão esquerda'): prof[i] = 0
        # miolo: profundidade dentro da cápsula de núcleo de cada osso
        ca, cb = pontas(arm); dc = profundidade(pts, ca, cb, RAIO)
        dc[np.ix_(np.isin(zona, ('cabo', 'pomo')), ISENTO)] = 0
        kc = dc.argmax(1); pcap = dc.max(1); nucleo = np.zeros(len(pts), bool)
        for i in np.where(pcap > prof)[0]: prof[i] = pcap[i]; parte_pt[i] = CAPS[kc[i]][0]; nucleo[i] = True
        m = float(prof.max()); i = int(prof.argmax())
        parte = parte_pt[i] if m > 0 else ''
        lg = np.isin(zona, ('lâmina', 'guarda')); mlg = float(prof[lg].max()); ilg = int(np.where(lg)[0][prof[lg].argmax()])
        porq.append({'q': f, 'prof_lamina_guarda': round(mlg, 3), 'parte_lamina_guarda': parte_pt[ilg] if mlg > 0 else '', 'prof': round(m, 3), 'parte': parte, 'zona': str(zona[i]) if m > 0 else '', 'pontos': int((prof > 0.03).sum()), 'nucleo': bool(nucleo[i]) if m > 0 else False})
        for k, on in OUTROS.items():
            o = sc.objects[on]; ev = o.evaluated_get(dg); me = ev.to_mesh(); n = len(me.vertices); cc = np.empty(n * 3); me.vertices.foreach_get('co', cc)
            wm = np.array(ev.matrix_world); cc = cc.reshape(-1, 3) @ wm[:3, :3].T + wm[:3, 3]; ev.to_mesh_clear()
            passo = max(1, n // 120); pr, _ = fundo(cc[::passo], kd, co, no); mm = float(pr.max())
            if mm > 0.10: cont[k]['quadros'] += 1
            if mm > cont[k]['max']: cont[k]['max'] = round(mm, 3); cont[k]['quadro_max'] = f
    LIM = 0.03
    ruins = [x for x in porq if x['prof'] > LIM]
    por_parte = {}
    for x in ruins:
        e = por_parte.setdefault(x['parte'], {'quadros': 0, 'max': 0.0, 'quadro_max': -1, 'zona': ''}); e['quadros'] += 1
        if x['prof'] > e['max']: e.update(max=x['prof'], quadro_max=x['q'], zona=x['zona'])
    top = max(porq, key=lambda x: x['prof'])
    rlg = [x for x in porq if x['prof_lamina_guarda'] > LIM]; tlg = max(porq, key=lambda x: x['prof_lamina_guarda'])
    res['lamina_e_guarda'] = {'quadros_com_penetracao': len(rlg), 'profundidade_max_m': tlg['prof_lamina_guarda'], 'quadro_max': tlg['q'], 'parte_max': tlg['parte_lamina_guarda'],
                              'quadros': [x['q'] for x in rlg][:60]}
    res['espada'] = {'quadros_com_penetracao': len(ruins), 'profundidade_max_m': top['prof'], 'quadro_max': top['q'], 'parte_max': top['parte'], 'zona_max': top['zona'], 'por_parte': por_parte}
    res['outros'] = cont; res['por_quadro'] = porq
    (OUT / f'{rotulo}-{nome}.json').write_text(json.dumps(res, ensure_ascii=False))
    print('PEN %-13s lâmina+guarda %3d q (máx %.2f m, q%d, %s) | espada inteira %3d/%3d quadros, máx %.2f m no q%d (%s contra %s) | %s | outros %s' % (nome, len(rlg), tlg['prof_lamina_guarda'], tlg['q'], tlg['parte_lamina_guarda'], len(ruins), f1 - f0 + 1, top['prof'], top['q'], top['zona'], top['parte'],
          {k: (v['quadros'], v['max']) for k, v in por_parte.items()}, {k: (v['quadros'], v['max']) for k, v in cont.items()}), flush=True)
