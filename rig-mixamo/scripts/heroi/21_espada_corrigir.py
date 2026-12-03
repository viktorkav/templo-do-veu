"""Correção da pegada: para cada clipe com a espada dentro do corpo, da capa ou do piso, acha quadro a quadro a menor
rotação do osso `mao_d_arma` (em torno do centro do punho) que tira a espada de lá, com caminho suave no tempo.

O movimento do corpo não muda. A rotação tem duas partes, nos eixos do osso: inclinação da lâmina (até LIMITE graus,
em qualquer direção) e giro da espada em torno do próprio eixo (até GIRO graus). O caminho é escolhido por programação
dinâmica: custo de penetração (lâmina > guarda e pomo), custo do ângulo e custo da variação entre quadros; depois é
suavizado. No primeiro e no último quadro a pegada é a de base, salvo quando o próprio quadro já penetra.

Entrada: pacote SEM correção (heroi-mixamo.blend) e a medida exata dele (20_espada_medir.py).
Saída: JSON com, por clipe, o quaternion (w, x, y, z) de `mao_d_arma` por quadro e os ângulos.
Uso: blender -b <pacote sem correção>/heroi-mixamo.blend -P 21_espada_corrigir.py -- <medida.json> <saida.json> [clipes...]"""
import bpy, sys, json, math, numpy as np
from pathlib import Path
from mathutils import Vector, Quaternion
sys.path.insert(0, str(Path(__file__).parent))
import cena, espada
args = sys.argv[sys.argv.index('--') + 1:]
medida = json.loads(Path(args[0]).read_text()); saida = Path(args[1]); pedidos = args[2:]
man = json.loads((Path(bpy.data.filepath).parent / 'heroi_anims.json').read_text())['animations']
def opc(nome, padrao): return float(next((a.split('=')[1] for a in pedidos if a.startswith(f'--{nome}=')), padrao))
LIMITE = opc('limite', 40); GIRO = opc('giro', 45); PESO_GP = opc('peso-guarda-pomo', 1.0)
# quadros a deixar como estão (ex.: um toque de 1 quadro que só sairia com um estalo da pegada)
IGNORAR = {int(x) for x in next((a.split('=')[1] for a in pedidos if a.startswith('--ignorar=')), '').split(',') if x}
pedidos = [a for a in pedidos if not a.startswith('--')]
PASSO, PASSO_GIRO, TAXA_GIRO = 5.0, 11.25, 22.5
TAXA = 12.5                      # variação máxima da inclinação entre quadros (graus)
MARGEM_LAMINA, MARGEM_PISO = 0.010, 0.006
JANELA = 10                      # quadros de cada lado de um quadro com problema em que a pegada pode sair da base
sc = bpy.context.scene
Mo = espada.Modelo()

# ---------- modelo de esferas da espada, no espaço do osso ----------
P = Mo.espada_local; parte = Mo.parte; d = Mo.dist_ponta
eixo = P[parte == 0].mean(0) - P[parte == 2].mean(0); eixo /= np.linalg.norm(eixo)       # do cabo para a ponta
g = P[parte == 1]; gc = g.mean(0); gp = (g - gc) - np.outer((g - gc) @ eixo, eixo)
larg = np.linalg.svd(gp, full_matrices=False)[2][0]
esf = []                          # (centro, raio, classe) classe 0 lâmina, 1 guarda/pomo
for a in np.arange(0.0, 0.70, 0.02):
    m = (parte == 0) & (d >= a) & (d < a + 0.02)
    if m.sum() < 3: continue
    c = P[m].mean(0); esf.append((c, float(np.linalg.norm(P[m] - c, axis=1).max()), 0))
tw = (g - gc) @ larg
for a in np.arange(tw.min(), tw.max(), 0.04):
    m = (tw >= a) & (tw < a + 0.04)
    if m.sum() < 3: continue
    c = g[m].mean(0); esf.append((c, float(np.percentile(np.linalg.norm(g[m] - c, axis=1), 95)), 1))
pm = P[parte == 3]; c = pm.mean(0); esf.append((c, float(np.percentile(np.linalg.norm(pm - c, axis=1), 95)), 1))
EC = np.array([e[0] for e in esf]); ER = np.array([e[1] for e in esf]); EK = np.array([e[2] for e in esf])
print('ESFERAS', len(esf), 'lâmina', int((EK == 0).sum()), 'raio médio da lâmina', round(float(ER[EK == 0].mean()), 3), 'guarda+pomo', int((EK == 1).sum()), flush=True)
amostra = np.where(parte != 2)[0][::2]; AP = P[amostra]; APK = np.where(parte[amostra] == 0, 0, np.where(parte[amostra] == 1, 1, 2))

# ---------- candidatos ----------
E1 = np.cross(eixo, [1.0, 0, 0]); E1 /= np.linalg.norm(E1); E2 = np.cross(eixo, E1)
cand = [(0.0, 0.0, 0.0)]
r = np.arange(-LIMITE, LIMITE + 0.1, PASSO)
for x in r:
    for y in r:
        if math.hypot(x, y) > LIMITE + 1e-6: continue
        for psi in np.arange(-GIRO, GIRO + 0.1, PASSO_GIRO):
            if (x, y, psi) != (0.0, 0.0, 0.0): cand.append((float(x), float(y), float(psi)))
cand = np.array(cand)
def rotacao(x, y, psi):
    """Matriz no espaço do osso: gira `psi` em torno do eixo da lâmina e depois inclina (x, y) graus."""
    sw = espada.rot_de_vetor(np.radians(x) * E1 + np.radians(y) * E2)
    return sw @ espada.rot_de_vetor(np.radians(psi) * eixo)
ROT = np.array([rotacao(*c_) for c_ in cand])
dsw = np.hypot(cand[:, None, 0] - cand[None, :, 0], cand[:, None, 1] - cand[None, :, 1]); dps = np.abs(cand[:, None, 2] - cand[None, :, 2])
TRANS = 0.25 * dsw ** 2 + 0.03 * dps ** 2
TRANS[(dsw > TAXA + 1e-6) | (dps > TAXA_GIRO + 1e-6)] = np.inf
ANG = 0.02 * (cand[:, 0] ** 2 + cand[:, 1] ** 2) + 0.005 * cand[:, 2] ** 2
print('CANDIDATOS', len(cand), flush=True)

def custo_quadro(M, corpo, capa, Rs, base=None, extra=(0.0, 0.0, 0.0)):
    """Custo de penetração de cada rotação em Rs (n, 3, 3) neste quadro; devolve (custo, violações da identidade)."""
    n = len(Rs)
    # piso: vértices reais
    W = np.einsum('nij,pj->npi', Rs, AP) @ M[:3, :3].T + M[:3, 3]
    z = W[:, :, 2]
    zl = z[:, APK == 0].min(1); zg = z[:, APK == 1].min(1); zp = z[:, APK == 2].min(1)
    pl = np.maximum(0, MARGEM_PISO - zl); pg = np.maximum(0, MARGEM_PISO - zg); pp = np.maximum(0, MARGEM_PISO - zp)
    # corpo e capa: esferas
    Cw = np.einsum('nij,pj->npi', Rs, EC) @ M[:3, :3].T + M[:3, 3]
    vl = np.zeros(n); vg = np.zeros(n); vc = np.zeros(n)
    for i in range(n):
        for j in range(len(EC)):
            alc = ER[j] + (MARGEM_LAMINA + extra[0] if EK[j] == 0 else extra[1])
            p = Vector(Cw[i, j])
            rr = corpo.find_nearest(p, alc)
            if rr[0] is not None:
                v = alc - rr[3]
                if EK[j] == 0: vl[i] = max(vl[i], v)
                else: vg[i] = max(vg[i], v)
            if capa is not None:
                rr = capa.find_nearest(p, ER[j] + extra[2])
                if rr[0] is not None: vc[i] = max(vc[i], ER[j] + extra[2] - rr[3])
    comp = np.c_[vl, vg, vc, pl, pg, pp]
    if base is not None: comp = np.maximum(0, comp - base)
    vl, vg, vc, pl, pg, pp = comp.T
    custo = (vl > 0) * 600 + 2e4 * vl + (vg > 0) * 120 + 3e3 * vg + (vc > 0) * 150 + 3e3 * vc + (pl > 0) * 400 + 1.5e4 * pl + PESO_GP * ((pg > 0) * 30 + 400 * pg + (pp > 0) * 60 + 100 * pp)
    return custo, comp

res = {}
for nome in (pedidos or list(medida)):
    med = medida[nome]; fr = med['por_quadro']; n = len(fr) - 1
    # a capa (rígida, como no arquivo) é obstáculo nos clipes de pé; no rolamento e na morte quem a move são as molas do jogo
    usa_capa = nome not in ('roll', 'death')
    def ruim(q): return any(q[p]['cruza'] or q[p]['piso'] > 0.003 or (usa_capa and q[p]['capa']) for p in ('lamina', 'guarda', 'pomo'))
    ruins = [q['k'] for q in fr if ruim(q) and q['k'] not in IGNORAR]
    if not ruins:
        print('SEM PROBLEMA', nome, flush=True); continue
    livre = np.zeros(n + 1, bool)
    for k in ruins: livre[max(0, k - JANELA):min(n, k + JANELA) + 1] = True
    # nos golpes, a pegada fica na base durante a janela ativa (alcance e acerto do manifesto intocados)
    if 'active' in man[nome] and '--sem-pino' not in args:
        # (da entrada da janela até o quadro seguinte ao de maior alcance; o resto da janela pode começar a rampa)
        a0 = int(round(man[nome]['active'][0] * 30)); a1 = min(int(round(man[nome]['active'][1] * 30)), int(man[nome]['impact_frame']) + 1)
        livre[max(0, a0):a1 + 1] = False
    solto_ini = 0 in ruins; solto_fim = n in ruins
    if not solto_ini: livre[0] = False
    if not solto_fim: livre[n] = False
    act = cena.acao(Mo.A, nome)
    C = np.full((n + 1, len(cand)), np.inf); dados = {}; extra = {}
    def custos_do_quadro(k):
        M, corpo, capa, base = dados[k]
        return custo_quadro(M, corpo, capa, ROT, base, extra[k])[0] + ANG
    for k in range(n + 1):
        if not livre[k]: C[k, 0] = 0.0; continue
        sc.frame_set(k); bpy.context.view_layer.update()
        co = Mo.corpo(); corpo, capa = Mo.arvores(co)
        M = Mo.arma_pose()
        q = fr[k]
        # falso positivo do modelo de esferas: onde a medida exata diz que a base está livre, a violação da base é descontada
        _, comp0 = custo_quadro(M, corpo, capa if usa_capa else None, ROT[:1])
        base = comp0[0].copy()
        if k in IGNORAR: q = {p: {'cruza': 0, 'capa': 0} for p in ('lamina', 'guarda', 'pomo')}
        if q['lamina']['cruza']: base[0] = 0
        if q['guarda']['cruza'] or q['pomo']['cruza']: base[1] = 0
        if any(q[p]['capa'] for p in ('lamina', 'guarda', 'pomo')): base[2] = 0
        base[3] = 0; base[4] = 0; base[5] = 0
        dados[k] = (M, corpo, capa if usa_capa else None, base); extra[k] = [0.0, 0.0, 0.0]
        C[k] = custos_do_quadro(k)
    def custo_de(k, p3):
        if k not in dados: return 0.0
        M, corpo, capa, base = dados[k]
        return float(custo_quadro(M, corpo, capa, np.array([rotacao(*p3)]), base, extra[k])[0][0])
    def exato(k, p3):
        """Cruzamentos exatos (triângulo × triângulo) da espada com o corpo e a capa nesta rotação: (lâmina, guarda+pomo, capa)."""
        M, corpo, capa, base = dados[k]
        esp = espada.arvore_espada(Mo, M, rotacao(*p3))
        pares = corpo.overlap(esp)
        nl = sum(1 for a_, b_ in pares if Mo.esp_tri_parte[b_] == 0)
        return nl, len(pares) - nl, (len(capa.overlap(esp)) if capa is not None else 0)
    for volta_exata in range(8):
        # programação dinâmica
        D = C[0].copy(); volta = np.zeros((n + 1, len(cand)), dtype=int)
        for k in range(1, n + 1):
            tot = D[:, None] + TRANS
            volta[k] = tot.argmin(0); D = tot.min(0) + C[k]
        s_ = int(D.argmin()); caminho = [s_]
        for k in range(n, 0, -1): s_ = int(volta[k, s_]); caminho.append(s_)
        caminho = caminho[::-1]
        par = cand[caminho].copy()                                   # (n+1, 3): x, y, giro em graus
        # suavização: duas passadas [1 2 1]/4; onde ela piora a penetração, volta-se ao valor do caminho
        suave = par.copy()
        for _ in range(2):
            e = np.vstack([suave[:1], suave, suave[-1:]])
            suave = 0.25 * e[:-2] + 0.5 * e[1:-1] + 0.25 * e[2:]
            suave[~livre] = 0.0
        # o critério é exato: cruzamento de triângulos com corpo ou capa, ou lâmina/guarda mais fundas no piso
        def piso_de(k, p3):
            M = dados[k][0]; W = (AP @ rotacao(*p3).T) @ M[:3, :3].T + M[:3, 3]
            return max(0.0, -W[APK == 0][:, 2].min()), max(0.0, -W[APK == 1][:, 2].min())
        presos = 0
        for k in range(n + 1):
            if not livre[k] or np.allclose(suave[k], par[k]): continue
            es, ep = exato(k, suave[k]), exato(k, par[k]); fs, fp = piso_de(k, suave[k]), piso_de(k, par[k])
            if any(a_ > 0 and b_ == 0 for a_, b_ in zip(es, ep)) or fs[0] > fp[0] + 0.002 or (PESO_GP > 0 and fs[1] > fp[1] + 0.005): suave[k] = par[k]; presos += 1
        par = suave
        # conferência exata; onde ainda cruza, o modelo daquele quadro é engordado e o caminho é refeito
        mexeu = 0; sobra = []
        for k in sorted(dados):
            nl, ng, nc = exato(k, par[k])
            if nl or ng or nc: sobra.append((k, nl, ng, nc))
            if nl and extra[k][0] < 0.05: extra[k][0] += 0.01; mexeu += 1
            if ng and extra[k][1] < 0.05: extra[k][1] += 0.008; mexeu += 1
            if nc and extra[k][2] < 0.05: extra[k][2] += 0.008; mexeu += 1
            if nl or ng or nc: C[k] = custos_do_quadro(k)
        if not mexeu: break
    print('  conferência exata do caminho:', len(sobra), 'quadros ainda cruzam', sobra[:12], 'voltas', volta_exata + 1, flush=True)
    quats = []
    for k in range(n + 1):
        Rm = rotacao(*par[k])
        qq = Quaternion((1, 0, 0, 0)) if np.allclose(par[k], 0) else __import__('mathutils').Matrix(Rm.tolist()).to_quaternion()
        if quats and Quaternion(quats[-1]).dot(qq) < 0: qq.negate()
        quats.append([qq.w, qq.x, qq.y, qq.z])
    incl = np.hypot(par[:, 0], par[:, 1]); tot_ang = [math.degrees(2 * math.acos(min(1.0, abs(q[0])))) for q in quats]
    var = np.hypot(np.diff(par[:, 0]), np.diff(par[:, 1]))
    residual = sum(1 for k in dados if custo_de(k, par[k]) - (0.02 * incl[k] ** 2 + 0.005 * par[k, 2] ** 2) > 1.0)
    res[nome] = {'quadros': n + 1, 'quat_wxyz': quats, 'parametros_graus': par.round(3).tolist(), 'inclinacao_max_graus': float(incl.max()), 'giro_max_graus': float(np.abs(par[:, 2]).max()),
                 'rotacao_total_max_graus': float(max(tot_ang)), 'variacao_max_graus_por_quadro': float(var.max()) if len(var) else 0.0,
                 'quadros_corrigidos': int((incl > 0.25).sum() + ((incl <= 0.25) & (np.abs(par[:, 2]) > 0.25)).sum()), 'quadros_com_problema_antes': len(ruins),
                 'inicio_fora_da_base': bool(solto_ini and not np.allclose(par[0], 0)), 'fim_fora_da_base': bool(solto_fim and not np.allclose(par[-1], 0)),
                 'quadros_presos_na_suavizacao': presos, 'quadros_que_ainda_cruzam_na_conferencia_exata': [list(x) for x in sobra], 'quadros_com_residuo_no_modelo': residual, 'limite_graus': LIMITE, 'limite_giro_graus': GIRO, 'quadros_deixados_como_estao': sorted(IGNORAR)}
    print(f"CORRIGIDO {nome:10s} quadros {n + 1:3d} com problema {len(ruins):3d} | inclinação máx {incl.max():5.1f}° giro máx {np.abs(par[:, 2]).max():5.1f}° total {max(tot_ang):5.1f}° | variação máx {res[nome]['variacao_max_graus_por_quadro']:4.1f}°/quadro | corrigidos {res[nome]['quadros_corrigidos']} | resíduo no modelo {residual} q | início solto {res[nome]['inicio_fora_da_base']} fim solto {res[nome]['fim_fora_da_base']}", flush=True)
ant = json.loads(saida.read_text()) if saida.exists() else {}
ant.update(res); saida.write_text(json.dumps(ant))
