"""Resolve, quadro a quadro, a menor rotação da espada na mão (osso mao_d_arma, em torno da pegada) que a tira do corpo do chefe,
e suaviza no tempo. O corpo é a malha deformada de cada quadro; o movimento do corpo não muda.
Uso: blender -b <guardiao-sem-correcao.blend> -P 41_resolver.py -- clipe [--const] [--ini r.json] [--fim r.json] [--ate Q]
  --const: uma rotação só para o clipe inteiro (parado, ajoelhado). --ini/--fim: rotação nas pontas (a da espera).
Saída: chefe/correcao/<clipe>.npz (r[N+1,3] vetor-rotação em radianos, no referencial do osso) e <clipe>.json."""
import bpy, sys, json, math, time
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.kdtree import KDTree
sys.path.insert(0, str(Path(__file__).parent))
from comum import D
from capsulas import CAPS, raios, pontas, profundidade
args = sys.argv[sys.argv.index('--') + 1:]
nome = args[0]
CONST = '--const' in args
def opt(k, d=None): return args[args.index(k) + 1] if k in args else d
OUT = D / 'correcao'; OUT.mkdir(exist_ok=True)
MARGEM = float(args[args.index("--margem") + 1]) if "--margem" in args else 0.10          # folga pedida ao resolver (m)
FOLGA_MIN = 0.03       # folga abaixo da qual o quadro volta a ser projetado
LIMITE = math.radians(float(opt('--limite', 40)))
PISO = float(opt('--piso', -0.05))      # altura abaixo da qual a espada conta como dentro do piso
sc = bpy.context.scene; arm = sc.objects['Guardiao']
corpo = sc.objects['Basalto e arcadas']; mao_l = sc.objects['Mão articulada l']; veda = sc.objects['VEDA']
mao_r = sc.objects['Mão articulada r']
act = bpy.data.actions[nome]; arm.animation_data.action = act
if hasattr(arm.animation_data, 'action_slot') and act.slots: arm.animation_data.action_slot = act.slots[0]
f0, f1 = map(int, act.frame_range)
ATE = int(opt('--ate', f1))            # depois deste quadro a espada está solta: não se corrige
N1 = ATE - f0 + 1

def dominante(o):
    gn = [g.name for g in o.vertex_groups]
    return [gn[max(v.groups, key=lambda g: g.weight).group] for v in o.data.vertices]
dom = dominante(corpo)
RAIO = raios(arm, corpo); ISENTO = np.array([c[3] for c in CAPS])
DEDOS = ('polegar', 'indicador', 'medio', 'anelar', 'minimo')
dom_r = dominante(mao_r)          # da mão direita só entra o punho da armadura (preso a antebraco_r)
usa = np.array([not (d == 'mao_r' or d.startswith(DEDOS)) for d in dom] + [True] * len(mao_l.data.vertices) + [d == 'antebraco_r' for d in dom_r])
classe = np.array([2 if d in ('antebraco_r', 'braco_r') else 0 for d in dom] + [1] * len(mao_l.data.vertices) + [2] * len(dom_r))   # 1 = mão esquerda, 2 = braço direito
idx = np.where(usa)[0]; classe = classe[idx]

# amostras da espada: subamostragem por pontos mais distantes, no referencial do osso
vl = np.array([list(v.co) for v in veda.data.vertices])
def fps(p, k):
    sel = [int(p[:, 1].argmin())]; d = np.linalg.norm(p - p[sel[0]], axis=1)
    for _ in range(k - 1):
        i = int(d.argmax()); sel.append(i); d = np.minimum(d, np.linalg.norm(p - p[i], axis=1))
    return np.array(sel)
# 150 pontos na espada inteira, mais 70 só na guarda e 25 no pomo (são as partes que roçam o punho e as pernas)
ig = np.where((vl[:, 1] >= -0.82) & (vl[:, 1] < -0.38))[0]; ip = np.where(vl[:, 1] > 0.86)[0]
vl = np.concatenate([vl[fps(vl, 150)], vl[ig][fps(vl[ig], 70)], vl[ip][fps(vl[ip], 25)]])
zona = np.where(vl[:, 1] < -0.82, 0, np.where(vl[:, 1] < -0.38, 1, np.where(vl[:, 1] > 0.86, 3, 2)))     # 0 lâmina, 1 guarda, 2 cabo, 3 pomo

def malha(o, dg):
    ev = o.evaluated_get(dg); me = ev.to_mesh(); n = len(me.vertices)
    co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); no = np.empty(n * 3, np.float32); me.vertices.foreach_get('normal', no)
    w = np.array(ev.matrix_world); co = co.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]; no = no.reshape(-1, 3) @ w[:3, :3].T
    ev.to_mesh_clear(); return co, no

class Quadro:
    pass
quadros = []
t0 = time.time()
def carregar(f):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    c1, n1 = malha(corpo, dg); c2, n2 = malha(mao_l, dg); c3, n3 = malha(mao_r, dg)
    co = np.concatenate([c1, c2, c3])[idx]; no = np.concatenate([n1, n2, n3])[idx]
    B = np.array(arm.matrix_world @ arm.pose.bones['mao_d_arma'].matrix)
    V = np.array(veda.evaluated_get(dg).matrix_world)
    K = np.linalg.inv(B) @ V
    ca_, cb_ = pontas(arm)
    perto = np.linalg.norm(co - B[:3, 3], axis=1) < 7.2
    q = Quadro(); q.co = co[perto].astype(np.float64); q.no = no[perto].astype(np.float64); q.cl = classe[perto]; q.B = B; q.ca = ca_; q.cb = cb_; q.pl = vl @ K[:3, :3].T + K[:3, 3]
    q.pl = q.pl + np.array([0.0, float(opt('--deslize', 0)), 0.0])      # ensaio: espada deslocada ao longo do eixo (mão mais perto do pomo)
    q.kd = KDTree(len(q.co))
    for i, p in enumerate(q.co): q.kd.insert(p, i)
    q.kd.balance(); return q
for f in range(f0, ATE + 1): quadros.append(carregar(f))
# --com <clipe>: 8 quadros de outro clipe entram na escolha da pegada constante (a mesma pegada serve aos dois)
OUTROS_Q = []
if opt('--com'):
    act2 = bpy.data.actions[opt('--com')]
    for _b in arm.pose.bones: _b.location = (0, 0, 0); _b.rotation_quaternion = (1, 0, 0, 0)
    arm.animation_data.action = act2
    if hasattr(arm.animation_data, 'action_slot') and act2.slots: arm.animation_data.action_slot = act2.slots[0]
    g0, g1 = map(int, act2.frame_range)
    OUTROS_Q = [carregar(f) for f in range(g0, g1 + 1, max(1, (g1 - g0) // 8))]

def rot(r):
    th = float(np.linalg.norm(r))
    if th < 1e-9: return np.eye(3)
    k = r / th; Kx = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(th) * Kx + (1 - math.cos(th)) * Kx @ Kx

PESO_CABO = 0.35       # cabo e pomo vão com a mão: quando a mão encosta na perna eles encostam junto; a lâmina e a guarda mandam
def viola(q, r, margem, partes=False):
    """Maior violação (m): profundidade dentro do corpo + margem, ou o que falta para a margem. 0 = livre.
    A violação do cabo e do pomo pesa PESO_CABO; com partes=True devolve (lâmina e guarda, cabo e pomo) sem peso."""
    pw = (q.pl @ rot(r).T) @ q.B[:3, :3].T + q.B[:3, 3]
    pior = 0.0; resto = 0.0
    find = q.kd.find
    zmin = float(pw[:, 2].min())
    if zmin < PISO: pior = PISO - zmin                 # o piso também é obstáculo
    # miolo de cada osso (capsulas.py): pega a lâmina dentro de joelheira e greva, onde a casca engana a medida por malha
    dc = profundidade(pw, q.ca, q.cb, RAIO, np.where(zona < 2, margem, 0.0))      # lâmina e guarda pedem folga; cabo e pomo vão com a mão
    dc[np.ix_(zona >= 2, ISENTO)] = -1
    dm = dc.max(1)
    pior = max(pior, float(dm[zona < 2].max())); resto = max(resto, float(dm[zona >= 2].max()))
    for i in range(len(pw)):
        c, j, d = find(pw[i])
        if d > 1.6: continue
        cl = q.cl[j]; z = zona[i]
        if (cl == 2 and z == 2) or (cl == 1 and z >= 2): continue          # pegada: cabo no punho direito; mão esquerda no cabo/pomo
        v = pw[i] - q.co[j]; s = float(v @ q.no[j]); x = 0.0
        if s < 0:
            if math.sqrt(max(d * d - s * s, 0)) < 0.30: x = margem - s
        elif d < margem and z < 2: x = margem - d          # folga só para a lâmina e a guarda
        if z < 2: pior = max(pior, x)
        else: resto = max(resto, x)
    if partes: return pior, resto
    return max(pior, PESO_CABO * resto)

# direções de busca no espaço do vetor-rotação (26 direções)
DIRS = np.array([[x, y, z] for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)], float)
DIRS /= np.linalg.norm(DIRS, axis=1)[:, None]
def projetar(q, r_de, r_ref=None):
    """Rotação viável mais próxima de r_de (e, no empate, de r_ref), dentro do limite. Devolve (r, viável)."""
    if viola(q, r_de, MARGEM) == 0: return r_de, True
    melhor = None; passo = math.radians(3)
    for k in range(1, 16):
        achou = []
        for u in DIRS:
            r = r_de + u * passo * k
            if np.linalg.norm(r) > LIMITE: continue
            if viola(q, r, MARGEM) == 0: achou.append(r)
        if achou:
            ref = r_de if r_ref is None else r_ref
            melhor = min(achou, key=lambda r: np.linalg.norm(r - ref)); break
    if melhor is None:
        # nada livre dentro do limite: fica com a de menor violação
        cands = [r_de] + [u * a for u in DIRS for a in (LIMITE * .5, LIMITE)]
        return min(cands, key=lambda r: viola(q, r, 0.0)), False
    # refino: volta em direção a r_de por bisseção
    a, b = r_de, melhor
    for _ in range(4):
        m = (a + b) / 2
        if viola(q, m, MARGEM) == 0: b = m
        else: a = m
    return b, True

def gauss(r, sigma, ciclico, pontas=None):
    n = len(r); k = int(3 * sigma) + 1; w = np.exp(-0.5 * (np.arange(-k, k + 1) / sigma) ** 2); w /= w.sum()
    if ciclico: ext = np.concatenate([r[-k - 1:-1], r, r[1:k + 1]])
    else:
        a = r[0] if pontas is None or pontas[0] is None else pontas[0]; b = r[-1] if pontas is None or pontas[1] is None else pontas[1]
        ext = np.concatenate([np.tile(a, (k, 1)), r, np.tile(b, (k, 1))])
    return np.stack([np.convolve(ext[:, i], w, mode='valid') for i in range(3)], 1)

antes = np.array([viola(q, np.zeros(3), 0.0) for q in quadros])
r_ini = np.array(json.loads(Path(opt('--ini')).read_text())['r']) if opt('--ini') else None
r_fim = np.array(json.loads(Path(opt('--fim')).read_text())['r']) if opt('--fim') else None
laco = '--laco' in args
inviaveis = set()
base = np.zeros(3) if r_ini is None else r_ini
# candidatos: grade de vetores-rotação dentro do limite (26 direções x raios), mais a pegada da espera
PASSO = int(opt('--passo', 5))
raios = [math.radians(a) for a in range(PASSO, int(math.degrees(LIMITE)) + 1, PASSO)]
CAND = np.array([base] + [u * a for a in raios for u in DIRS] + [base + u * math.radians(a) for a in (5, 10) for u in DIRS])
CAND = CAND[np.linalg.norm(CAND, axis=1) <= LIMITE + 1e-9]
if '--linha' in args and r_ini is not None and r_fim is not None:
    # de uma pegada a outra muito diferente (ajoelhado -> de pé): candidatos ao longo da reta entre as duas, com desvios de 10 e 20 graus
    CAND = np.array([r_ini] + [r_ini + (r_fim - r_ini) * w + u * math.radians(a) for w in np.linspace(0, 1, 11) for a in (0, 12, 25, 40) for u in (DIRS if a else DIRS[:1])] + [r_fim])
MISTURA = opt('--mistura')
if MISTURA:
    # passagem simples de uma pegada a outra (ajoelhado -> de pé), sem busca: suave por construção
    def sv(x): x = min(max(x, 0.0), 1.0); return x * x * x * (x * (6 * x - 15) + 10)
    def passagem(a_, b_): return np.array([r_ini + (r_fim - r_ini) * sv((i - a_) / (b_ - a_)) for i in range(N1)])
    if MISTURA == 'auto':
        # a janela [a, b] é escolhida por medida: menos quadros com a lâmina ou a guarda dentro do corpo, depois a menor profundidade
        melhor = None
        for dur in (24, 36, 48, 64, 80):
            for a_ in range(0, N1 - dur, 6):
                Rt = passagem(a_, a_ + dur)
                v = np.array([viola(q, Rt[i], 0.0, partes=True)[0] for i, q in enumerate(quadros)])
                nota = (int((v > 0.02).sum()), round(float(v.max()), 3), -dur)
                if melhor is None or nota < melhor[0]: melhor = (nota, a_, a_ + dur)
        print('MISTURA auto: janela', melhor[1], melhor[2], '-> quadros com lâmina/guarda dentro', melhor[0][0], 'máx', melhor[0][1], flush=True)
        a_, b_ = melhor[1], melhor[2]; MISTURA = f'{a_},{b_}'
    else: a_, b_ = [int(x) for x in MISTURA.split(',')]
    R = passagem(a_, b_)
elif CONST and opt('--alvo'):
    # pegada de repouso própria do clipe: a lâmina aponta para a direção pedida (no mundo, quadro 0); procura a mais próxima que fica livre
    alvo = np.array([float(x) for x in opt('--alvo').split(',')]); alvo /= np.linalg.norm(alvo)
    qa0, qb0 = [int(x) for x in opt('--quadros', '0,0').split(',')]          # com --quadros, a direção vale na pose do meio da faixa
    B0 = quadros[(qa0 + qb0) // 2].B[:3, :3]; aw = B0[:, 1] / np.linalg.norm(B0[:, 1])
    eixo = np.cross(aw, alvo); sn = np.linalg.norm(eixo); ang = math.atan2(sn, float(aw @ alvo))
    base = B0.T @ (eixo / max(sn, 1e-9)) * ang
    CAND = np.array([base] + [base + u * math.radians(a) for a in (4, 8, 12, 16, 20, 25, 30, 36, 42, 50, 60, 70) for u in DIRS])
    if '--amplo' in args: CAND = np.concatenate([CAND, [u * math.radians(a) for a in range(10, 171, 10) for u in DIRS]])
if '--mapa' in args:
    # diagnóstico: em cada quadro (de 6 em 6), a menor violação possível da lâmina e da guarda entre todos os candidatos
    for i in range(0, len(quadros), 6):
        v = np.array([viola(quadros[i], r, 0.0, partes=True) for r in CAND]); k = int(v[:, 0].argmin())
        mao = quadros[i].B[:3, 3]
        print('MAPA q%3d  mínimo lâmina+guarda %.2f (cabo+pomo %.2f) com r=%s | candidatos livres %3d | mão %s' % (i, v[k, 0], v[k, 1], np.degrees(CAND[k]).round(0), int((v[:, 0] == 0).sum()), mao.round(2)), flush=True)
    sys.exit(0)
if MISTURA: pass
elif CONST:
    qa, qb = [int(x) for x in opt('--quadros', f'0,{len(quadros) - 1}').split(',')]
    amostra = quadros[qa:qb + 1][::max(1, (qb - qa + 1) // 8)] + OUTROS_Q
    partes_ = np.array([[viola(q, r, MARGEM, partes=True) for q in amostra] for r in CAND])       # [candidato, quadro, (lâmina e guarda, cabo e pomo)]
    custo = partes_[:, :, 0].max(1) + PESO_CABO * partes_[:, :, 1].max(1)
    livres = np.where(custo == 0)[0]
    k = livres[np.linalg.norm(CAND[livres] - base, axis=1).argmin()] if len(livres) else int(custo.argmin())
    print('CONST: melhor candidato lâmina+guarda %.3f, cabo+pomo %.3f; %d candidatos sem violação da lâmina' % (partes_[k, :, 0].max(), partes_[k, :, 1].max(), int((partes_[:, :, 0].max(1) == 0).sum())), flush=True)
    R = np.tile(CAND[k], (N1, 1))
else:
    # 1) custo de cada candidato em cada quadro e o caminho ótimo no tempo (Viterbi):
    #    penetração (com margem) + afastamento da pegada da espera + salto de um quadro para o outro
    WP, W0, W1 = 400.0, 1.0, 90.0
    V = np.array([[viola(q, r, MARGEM) for r in CAND] for q in quadros])            # [quadro, candidato]
    unario = WP * V ** 2 + W0 * np.linalg.norm(CAND - base, axis=1)[None, :]
    trans = W1 * np.sum((CAND[:, None, :] - CAND[None, :, :]) ** 2, axis=2)
    n = len(quadros); acum = unario[0].copy()
    if not laco and '--inicio-livre' not in args: acum = unario[0] + 1e6 * (np.arange(len(CAND)) != 0)                 # começa na pegada da espera
    de = np.zeros((n, len(CAND)), int)
    for i in range(1, n):
        m = acum[:, None] + trans; de[i] = m.argmin(0); acum = m.min(0) + unario[i]
    if not laco and r_fim is not None and ATE == f1:
        kf = int(np.linalg.norm(CAND - r_fim, axis=1).argmin())
        acum = acum + 1e6 * (np.arange(len(CAND)) != kf)
    k = int(acum.argmin()); caminho = [k]
    for i in range(n - 1, 0, -1):
        k = int(de[i][k]); caminho.append(k)
    caminho = caminho[::-1]
    T = CAND[caminho].copy()
    for i in range(n):
        if V[i, caminho[i]] > 0: inviaveis.add(i)
    # 2) curva suave perto do caminho: mínimos quadrados com penalidade de velocidade e de aceleração angular
    def curva(T, c):
        n = len(T); A = np.diag(c).astype(float)
        LV, LA = 4.0, 90.0
        for i in range(n if laco else n - 1):
            j = (i + 1) % n; A[i, i] += LV; A[j, j] += LV; A[i, j] -= LV; A[j, i] -= LV
        for i in range(n if laco else n - 2):
            tr = ((i, 1), ((i + 1) % n, -2), ((i + 2) % n, 1))
            for (x, wx) in tr:
                for (y, wy) in tr: A[x, y] += LA * wx * wy
        return np.linalg.solve(A, c[:, None] * T)
    precisa = np.array([viola(q, base, MARGEM) > 0 for q in quadros])
    c = np.where(precisa, 1.0, 0.05)
    if not laco:
        if '--inicio-livre' not in args: c[0] = 1e4; T[0] = base
        if r_fim is not None and ATE == f1: c[-1] = 1e4; T[-1] = r_fim
    for volta in range(5):
        R = curva(T, c)
        ruins = [i for i, q in enumerate(quadros) if c[i] < 1e3 and i not in inviaveis and viola(q, R[i], FOLGA_MIN) > 0]
        if not ruins: break
        for i in ruins: c[i] = min(c[i] * 2.5, float(opt('--cola', 12.0)))
depois = np.array([viola(q, R[i], 0.0) for i, q in enumerate(quadros)])
dp = np.array([viola(q, R[i], 0.0, partes=True) for i, q in enumerate(quadros)])
ang = np.degrees(np.linalg.norm(R, axis=1))
vel = np.degrees(np.linalg.norm(np.diff(R, axis=0), axis=1)) * 30 if N1 > 1 else np.zeros(1)
acc = np.degrees(np.linalg.norm(np.diff(R, 2, axis=0), axis=1)) * 900 if N1 > 2 else np.zeros(1)
full = np.zeros((f1 - f0 + 1, 3)); full[:N1] = R; full[N1:] = R[-1]
if not opt('--deslize'): np.savez(OUT / (f'{nome}.npz' if not MISTURA else f'{nome}-mistura-{MISTURA}.npz'), r=full, ate=ATE - f0)
rel = {'clipe': nome, 'quadros': N1, 'antes_quadros_com_toque': int((antes > 0).sum()), 'antes_max_m': round(float(antes.max()), 3),
       'depois_quadros_com_toque': int((depois > 0).sum()), 'depois_max_m': round(float(depois.max()), 3),
       'depois_lamina_guarda_quadros': int((dp[:, 0] > 0).sum()), 'depois_lamina_guarda_max_m': round(float(dp[:, 0].max()), 3), 'depois_cabo_pomo_max_m': round(float(dp[:, 1].max()), 3), 'quadros_sem_saida_no_limite': sorted(int(i) for i in inviaveis)[:40],
       'angulo_max_graus': round(float(ang.max()), 1), 'quadro_do_angulo_max': int(ang.argmax()), 'angulo_medio_graus': round(float(ang.mean()), 1),
       'velocidade_max_graus_s': round(float(vel.max()), 1), 'aceleracao_max_graus_s2': round(float(acc.max()), 0), 'r': [float(x) for x in R[0]], 'r_fim': [float(x) for x in R[-1]],
       'tempo_s': round(time.time() - t0, 1)}
(OUT / (f'{nome}.json' if not (opt('--deslize') or MISTURA) else f'ensaio-{nome}.json')).write_text(json.dumps(rel, ensure_ascii=False))
print('RES %-10s antes %3d q (máx %.2f) -> depois %3d q (máx %.2f; lâmina+guarda %d q, %.2f) | ângulo máx %.1f° (q%d) médio %.1f° | vel %.0f°/s acel %.0f°/s² | sem saída %d | %.0f s' % (
    nome, rel['antes_quadros_com_toque'], rel['antes_max_m'], rel['depois_quadros_com_toque'], rel['depois_max_m'], rel['depois_lamina_guarda_quadros'], rel['depois_lamina_guarda_max_m'], rel['angulo_max_graus'], rel['quadro_do_angulo_max'], rel['angulo_medio_graus'],
    rel['velocidade_max_graus_s'], rel['aceleracao_max_graus_s2'], len(inviaveis), rel['tempo_s']), flush=True)
