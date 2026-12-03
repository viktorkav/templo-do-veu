"""Biblioteca: penetração da espada do herói contra a malha do próprio corpo, a capa e o piso.

Corpo = malha deformada do herói sem a capa e sem a mão direita (que segura o cabo). A espada é amostrada nos seus
próprios vértices: lâmina, guarda e pomo (o cabo, que fica dentro da mão, sai). Um ponto da espada está dentro do corpo
quando o triângulo mais próximo o vê pelo lado de dentro (normal apontando para longe do ponto) e a mais de 3 mm."""
import bpy, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

LIMIAR = 0.003          # profundidade mínima para contar como penetração (m)
PISO = 0.003

class Modelo:
    def __init__(self):
        sc = bpy.context.scene
        self.A = bpy.data.objects['Cavaleiro']
        self.GM = next(o for o in sc.objects if o.type == 'MESH' and o.name.startswith('Armadura'))
        self.S = next(o for o in sc.objects if o.name.startswith('Espada'))
        me = self.GM.data
        nomes = [g.name for g in self.GM.vertex_groups]
        nv = len(me.vertices)
        dom = np.zeros(nv, dtype=int); capa = np.zeros(nv); mao = np.zeros(nv)
        for v in me.vertices:
            best = (0, 0)
            for g in v.groups:
                nm = nomes[g.group]
                if g.weight > best[1]: best = (g.group, g.weight)
                if nm.startswith('capa_'): capa[v.index] += g.weight
                if nm == 'mao_r' or (nm.endswith('_r') and nm.split('_')[0] in ('polegar', 'indicador', 'medio', 'anelar', 'minimo')): mao[v.index] += g.weight
            dom[v.index] = best[0]
        self.nomes = nomes; self.dom = dom
        me.calc_loop_triangles()
        tris = np.zeros(len(me.loop_triangles) * 3, dtype=np.int32); me.loop_triangles.foreach_get('vertices', tris); tris = tris.reshape(-1, 3)
        t_capa = (capa[tris] >= 0.5).sum(1) >= 2
        t_mao = (mao[tris] >= 0.5).sum(1) >= 2
        self.tris_corpo = tris[~t_capa & ~t_mao]; self.tris_capa = tris[t_capa]
        self.tri_dom = dom[self.tris_corpo[:, 0]]
        # espada: vértices no espaço de repouso do osso mao_d_arma, classificados pela distância da ponta ao longo do eixo
        A = self.A
        act = A.animation_data.action if A.animation_data else None
        if A.animation_data: A.animation_data.action = None
        for pb in A.pose.bones: pb.matrix_basis = Matrix.Identity(4)
        bpy.context.view_layer.update()
        self.arma_rest = A.data.bones['mao_d_arma'].matrix_local.copy()
        Sw = self.S.matrix_world.copy()
        co = np.array([(Sw @ v.co)[:] for v in self.S.data.vertices])
        inv = np.array(self.arma_rest.inverted())
        loc = (np.c_[co, np.ones(len(co))] @ inv.T)[:, :3]
        c = co.mean(0); ax = np.linalg.svd(co - c, full_matrices=False)[2][0]
        t = (co - c) @ ax
        # a ponta é a extremidade mais longa a partir da mão (cabeça do osso)
        p_mao = np.array(self.arma_rest.translation)
        if abs(t.max() - (p_mao - c) @ ax) < abs(t.min() - (p_mao - c) @ ax): ax = -ax; t = -t
        d = t.max() - t                                            # distância da ponta
        self.parte = np.where(d < 0.70, 0, np.where(d < 0.82, 1, np.where(d < 1.00, 2, 3)))   # 0 lâmina, 1 guarda, 2 cabo, 3 pomo
        self.espada_local = loc; self.dist_ponta = d
        # linhas ao longo da lâmina (eixo e os dois fios), no espaço do osso, para o cruzamento com a capa
        bl = loc[self.parte == 0]; dl = d[self.parte == 0]
        cb = bl.mean(0); u, s, vt = np.linalg.svd(bl - cb, full_matrices=False)
        eixo = vt[0]; larg = vt[1]
        tt = (bl - cb) @ eixo; ww = (bl - cb) @ larg
        base = cb + eixo * tt.min(); ponta = cb + eixo * tt.max()
        if np.linalg.norm(base - np.array(inv @ np.r_[p_mao, 1])[:3]) > np.linalg.norm(ponta - np.array(inv @ np.r_[p_mao, 1])[:3]): base, ponta = ponta, base
        hw = np.percentile(np.abs(ww), 80)
        self.linhas_local = [(base + larg * o, ponta + larg * o * 0.4) for o in (0.0, hw, -hw)]
        # triângulos da espada, sem o cabo; parte = a do vértice mais perto da mão
        me_s = self.S.data; me_s.calc_loop_triangles()
        st = np.zeros(len(me_s.loop_triangles) * 3, dtype=np.int32); me_s.loop_triangles.foreach_get('vertices', st); st = st.reshape(-1, 3)
        pt = self.parte[st]
        fora_do_cabo = (pt != 2).all(1)
        self.esp_tris = st[fora_do_cabo]
        self.esp_tri_parte = np.where((pt[fora_do_cabo] == 3).any(1), 3, np.where((pt[fora_do_cabo] == 1).any(1), 1, 0))
        if act is not None: A.animation_data.action = act
        self.idx_amostra = np.r_[np.where(self.parte == 0)[0][::3], np.where(self.parte == 1)[0][::6], np.where(self.parte == 3)[0][::5]]

    def corpo(self):
        """Vértices deformados (mundo), BVH do corpo e BVH da capa no quadro atual."""
        dg = bpy.context.evaluated_depsgraph_get()
        ev = self.GM.evaluated_get(dg); me = ev.data
        co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        mw = np.array(self.GM.matrix_world)
        co = co @ mw[:3, :3].T + mw[:3, 3]
        return co

    def arvores(self, co):
        corpo = BVHTree.FromPolygons(co.tolist(), self.tris_corpo.tolist())
        capa = BVHTree.FromPolygons(co.tolist(), self.tris_capa.tolist()) if len(self.tris_capa) else None
        return corpo, capa

    def arma_pose(self):
        """Matriz do osso mao_d_arma no quadro atual, SEM a rotação própria dele (só a da mão): mundo."""
        A = self.A
        mao = A.pose.bones['mao_r'].matrix
        rel = A.data.bones['mao_r'].matrix_local.inverted() @ self.arma_rest
        return np.array(A.matrix_world @ mao @ rel)

    def espada_mundo(self, M, idx=None, rot=None):
        P = self.espada_local if idx is None else self.espada_local[idx]
        if rot is not None: P = P @ rot.T
        return P @ M[:3, :3].T + M[:3, 3]

def rot_de_vetor(r):
    """Matriz 3×3 da rotação de vetor r (radianos), nos eixos locais do osso."""
    th = float(np.linalg.norm(r))
    if th < 1e-9: return np.eye(3)
    k = np.asarray(r) / th; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * (K @ K)

def voltas(pts, co, tris):
    """Número de voltas generalizado de cada ponto em relação à malha (≈1 dentro, ≈0 fora); vale para malha aberta."""
    A = co[tris[:, 0]]; B = co[tris[:, 1]]; C = co[tris[:, 2]]
    out = np.zeros(len(pts))
    for i, p in enumerate(pts):
        a = A - p; b = B - p; c = C - p
        la = np.linalg.norm(a, axis=1); lb = np.linalg.norm(b, axis=1); lc = np.linalg.norm(c, axis=1)
        num = np.einsum('ij,ij->i', a, np.cross(b, c))
        den = la * lb * lc + np.einsum('ij,ij->i', a, b) * lc + np.einsum('ij,ij->i', b, c) * la + np.einsum('ij,ij->i', c, a) * lb
        out[i] = np.arctan2(num, den).sum() / (2 * np.pi)
    return out

def distancias(bvh, pts, alcance=0.30):
    """Distância (sem sinal) de cada ponto à superfície e o triângulo mais próximo."""
    d = np.full(len(pts), 9.0); tri = np.full(len(pts), -1)
    for i, p in enumerate(pts):
        r = bvh.find_nearest(Vector(p), alcance)
        if r[0] is not None: d[i] = r[3]; tri[i] = r[2]
    return d, tri

def arvore_espada(Mo, M, rot=None):
    """BVH da espada (sem o cabo) no mundo e, por triângulo, a parte (0 lâmina, 1 guarda, 3 pomo)."""
    return BVHTree.FromPolygons(Mo.espada_mundo(M, None, rot).tolist(), Mo.esp_tris.tolist())

def cruza_capa(capa, M, linhas, rot=None):
    """Número de linhas da lâmina (eixo e fios) que atravessam a capa."""
    if capa is None: return 0
    n = 0
    for a, b in linhas:
        if rot is not None: a = a @ rot.T; b = b @ rot.T
        a = a @ M[:3, :3].T + M[:3, 3]; b = b @ M[:3, :3].T + M[:3, 3]
        d = b - a; L = float(np.linalg.norm(d))
        if capa.ray_cast(Vector(a), Vector(d / L), L)[0] is not None: n += 1
    return n

PARTES = {0: 'lamina', 1: 'guarda', 3: 'pomo'}

def medir_quadro(Mo, k, piso=0.0, M=None):
    """Mede o quadro atual (pose já aplicada): cruzamentos da espada com corpo e capa, profundidade e piso, por parte."""
    from collections import Counter
    co = Mo.corpo(); corpo, capa = Mo.arvores(co)
    if M is None: M = np.array(Mo.A.matrix_world @ Mo.A.pose.bones['mao_d_arma'].matrix)
    pts = Mo.espada_mundo(M); esp = arvore_espada(Mo, M)
    pares = corpo.overlap(esp); pc = capa.overlap(esp) if capa else []
    r = {'k': k}
    for p, nm in PARTES.items():
        meus = [(a, b) for a, b in pares if Mo.esp_tri_parte[b] == p]
        ossos = Counter(Mo.nomes[Mo.tri_dom[a]] for a, b in meus)
        prof = 0.0
        if meus:
            vi = np.where(Mo.parte == p)[0]
            if p == 0: vi = vi[::2]
            d, tri = distancias(corpo, pts[vi], 0.25)
            perto = d < 0.25
            if perto.any():
                w = voltas(pts[vi][perto], co, Mo.tris_corpo)
                dentro = np.abs(w) > 0.5
                if dentro.any(): prof = float(d[perto][dentro].max())
        vz = pts[Mo.parte == p][:, 2]
        r[nm] = {'cruza': len(meus), 'ossos': dict(ossos.most_common(4)), 'prof': prof, 'piso': float(max(0.0, piso - vz.min())),
                 'capa': sum(1 for a, b in pc if Mo.esp_tri_parte[b] == p)}
    return r

def resumo(fr):
    from collections import Counter
    res = {'quadros': len(fr)}
    for nm in PARTES.values():
        ruins = [q['k'] for q in fr if q[nm]['cruza']]
        piso = [q['k'] for q in fr if q[nm]['piso'] > PISO]
        capa_q = [q['k'] for q in fr if q[nm]['capa']]
        pior = max(fr, key=lambda q: (q[nm]['prof'], q[nm]['cruza']))
        oss = Counter()
        for q in fr: oss.update(q[nm]['ossos'])
        res[nm] = {'quadros_no_corpo': len(ruins), 'prof_max_m': pior[nm]['prof'], 'quadro_pior': pior['k'], 'onde': dict(oss.most_common(4)), 'lista': ruins,
                   'quadros_no_piso': len(piso), 'piso_max_m': max(q[nm]['piso'] for q in fr), 'quadro_pior_piso': max(fr, key=lambda q: q[nm]['piso'])['k'], 'lista_piso': piso,
                   'quadros_na_capa': len(capa_q), 'lista_capa': capa_q}
    return res

def texto(v):
    return f"corpo {v['quadros_no_corpo']:3d} q máx {v['prof_max_m'] * 100:4.1f} cm q{v['quadro_pior']} {list(v['onde'])[:3]} · piso {v['quadros_no_piso']:2d} q {v['piso_max_m'] * 100:4.1f} cm · capa {v['quadros_na_capa']:2d} q"
