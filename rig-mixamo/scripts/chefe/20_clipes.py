"""Constrói os clipes do jogo (12 do contrato + 4 do confronto) a partir dos clipes do Mixamo transferidos, sem editar pose:
trecho, velocidade uniforme, laço, raiz, alinhamento à guarda nas pontas; molas de cendal e correntes por simulação.
Exporta chefe.glb e chefe_anims.json com as janelas medidas nos clipes já desacelerados.
Uso: blender -b rig-mixamo/chefe/base.blend -P 20_clipes.py [-- --sem-exportar]"""
import bpy, sys, json, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from no_blender import *

SAIDA = R / 'rig-mixamo/entrega/chefe'; SAIDA.mkdir(parents=True, exist_ok=True)
ARQ = {k: v['arquivo'][11:-4].replace('_', ' ') for k, v in json.loads((D / 'transferencia.json').read_text()).items()}
ERRO = {k: v['erro_max_m_escala_envio'] for k, v in json.loads((D / 'transferencia.json').read_text()).items()}
# A mão direita segura o cabo com a pose de dedos do pacote Great Sword (constante nos 13 clipes dele), em todos os clipes.
PEGADA_CONSTANTE = True
GUARDA = ('42', 0)      # pose de espera: Mutant Breathing Idle, quadro 0
# origem, trecho [a, b] em quadros do Mixamo (30 fps), fator de velocidade, e o que mais se aplica
SPEC = {
    'kneel_idle': dict(src='49', a=0, b=140, k=0.55, laco=True),
    'rise':       dict(src='50', a=0, b=62, k=0.38, fim=34),
    'idle':       dict(src='42', a=0, b=121, k=0.60, laco=True),
    'walk':       dict(src='41', a=0, b=43, k=0.42, laco=True, no_lugar=True),
    'turn_l':     dict(src='80', a=2, b=57, k=0.55, giro=45.0, ini=4, fim=8),
    'turn_r':     dict(src='79', a=2, b=57, k=0.55, giro=-45.0, ini=4, fim=8),
    # pisão: entra com o pé direito já saindo do chão (q10) e sai com ele no ar, voltando (q34): a mistura pousa o pé na base da espera
    'slam':       dict(src='78', a=6, b=34, k=0.38, ini=20, fim=26),
    'sweep':      dict(src='72', a=0, b=41, k=0.30, ini=24, fim=20),
    # salto: Running Jump With Attack With Axe, do último passo da corrida (q14) à base de luta. A raiz só anda no voo (q27-q48: sem pé
    # no chão, nada desliza quando o jogo ajusta a distância); a altura do voo cai a 62% (ápice ~6 m: colosso, não ginasta)
    'leap':       dict(src='112', a=14, b=99, k=0.55, voo=(27, 48), percurso=20.0, recentrar=True, altura=(26, 50, 0.62), ini=10, fim=22),
    # duas mãos: a espada desliza 30 cm na mão direita (volta à pegada junto da guarda) para a esquerda achar o pomo
    'stagger':    dict(src='35', a=0, b=36, k=0.40, ini=16, fim=28, duas_maos=0.30),
    # urro: Yelling In Anger, de pé, tronco para trás e braços abertos (q92-q160), braços e espada ao alto (q171), volta (q206)
    'phase2':     dict(src='110', a=92, b=206, k=0.60, ini=22, fim=20),
    # morte: começa 12 quadros antes de a pelve ceder (q68)
    'death':      dict(src='55', a=56, b=150, k=0.47, ini=20, solta=125),
    # ---- clipes do confronto (o código atual ignora; um agente de código liga depois) ----
    # golpe aparado: entra a partir da volta rasante do sweep (sem mistura de entrada assada: o jogo mistura do sweep para cá)
    # golpe aparado: Large Hit Reaction From The Front. Entra a partir da pose em que a volta rasante do sweep termina (mistura assada de
    # 8 quadros), a espada é jogada para o alto e o corpo recua dois passos (8,8 m, na raiz); termina na espera.
    'parried':       dict(src='103', a=0, b=41, k=0.5125, ini=8, ini_em='sweep_volta', fim=24, raiz=(0, 36)),
    # quebra de postura: Falling To Knees In Prayer. Cede, os dois joelhos batem no piso (q45) e ele fica de joelhos, vivo, até o fim
    # (6,27 s: cobre os 6,25 s de exposição do jogo sem congelar no último quadro). O avanço da queda (4 m) vai na raiz.
    'posture_break': dict(src='107', a=12, b=125, k=0.60, ini=18, raiz=(18, 48), recentrar=True),
    # levantar dos dois joelhos: Kneeling In Prayer To Standing Up (o mesmo personagem do 107), da pose final do posture_break à espera
    'posture_rise':  dict(src='51', a=108, b=206, k=0.60, ini=16, ini_em='postura', fim=16, raiz=(126, 192), recentrar=True, sem_altura_ini=True),
    # prostrado: da pose final do posture_break (de joelhos) ele desaba sobre as mãos (mistura assada de 26 quadros, 0,87 s) e fica de quatro
    # apoios, máscara baixa, arrastando-se devagar: trecho q36-q41 do Crawling Forward On Hands And Knees a 5% da velocidade.
    # A pelve sobe 0,30 m (constante): no corpo do chefe as mãos e os joelhos do clipe afundavam no piso.
    'prostrado':       dict(src='115', a=36, b=41, k=5 / 105, ini=26, ini_em='postura', recentrar='joelhos', sem_altura_ini=True, girar=-12.0, subir=0.30),
    # morte a partir do prostrado: a queda final de bruços do mesmo clipe da morte (Dying Rear Impact Falling On Two Knees, q116-q150)
    'death_prostrado': dict(src='55', a=116, b=150, k=0.47, ini=14, ini_em='prostrado_fim', recentrar='joelhos', sem_altura_ini=True),
    # gesto de ameaça para a cutscene: Taunting Throwing Arms Back. O Being Threatening While Standing (97) ficou fora:
    # a lâmina fica dentro dos chifres e da ombreira direita em 101 de 223 quadros e não sai com até 50 graus de pegada.
    'threat':        dict(src='98', a=0, b=97, k=0.55, ini=22, fim=24),
}
EXTRAS = ['parried', 'posture_break', 'posture_rise', 'prostrado', 'death_prostrado', 'threat']
ORDEM = ['kneel_idle', 'rise', 'idle', 'walk', 'turn_l', 'turn_r', 'slam', 'sweep', 'leap', 'stagger', 'phase2', 'death'] + ['parried', 'posture_break', 'posture_rise', 'prostrado', 'death_prostrado', 'threat']

sc = bpy.context.scene
arm = sc.objects['Guardiao']
rig = Rig(arm)
nomes, pais, rest = rig.nomes, rig.pais, rig.restB
ix = {n: i for i, n in enumerate(nomes)}
HIP = rig.hip
DEDOS_R = [i for i, n in enumerate(nomes) if n.endswith('_r') and n[:-3] in ('polegar', 'indicador', 'medio', 'anelar', 'minimo')]
B = arm.data.bones
def m4(b): return np.array([list(r) for r in b.matrix_local])
SERVICO = {n: (ix[B[n].parent.name], np.linalg.inv(m4(B[n].parent)) @ m4(B[n])) for n in ('mao_d_arma', 'punho_l', 'impacto_punho_l')}
PONTA_OFF = np.linalg.inv(m4(B['mao_d_arma'])) @ m4(B['ponta_veda'])

fontes = {}
def fonte(nn):
    if nn not in fontes: fontes[nn] = decompor(clipe(nn), pais)
    return fontes[nn]
pegada_q = fonte('27').loc[0, DEDOS_R].copy()
g = fonte(GUARDA[0]); guarda = (g.pos[GUARDA[1]].copy(), g.rot[GUARDA[1]].copy(), g.loc[GUARDA[1]].copy())
if PEGADA_CONSTANTE: guarda[2][DEDOS_R] = pegada_q
k_ = fonte(SPEC['kneel_idle']['src']); POSES = {'kneel_idle': (k_.pos[0].copy(), k_.rot[0].copy(), k_.loc[0].copy())}
if PEGADA_CONSTANTE: POSES['kneel_idle'][2][DEDOS_R] = pegada_q

def suave(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def rotz(q, ang):
    """Aplica rotação em torno de Z (mundo) a quaternions [N,4] por ângulos [N] (rad)."""
    h = np.stack([np.cos(ang / 2), np.zeros_like(ang), np.zeros_like(ang), np.sin(ang / 2)], -1)
    return qmul(h, q)

def construir(nome):
    s = SPEC[nome]; src = fonte(s['src'])
    a, b, k = s['a'], s['b'], s['k']
    N = max(2, round((b - a) / k))
    info = {'origem': ARQ[s['src']], 'arquivo': s['src'], 'trecho_quadros_mixamo': [a, b], 'fator_de_velocidade': round((b - a) / N, 4),
            'quadros': N, 'erro_transferencia_mm_envio': round(ERRO[s['src']] * 1000, 4)}
    if s.get('laco'):
        base = Movimento(src.pos[a:b + 1].copy(), src.rot[a:b + 1].copy(), src.loc[a:b + 1].copy())
        desloc = base.pos[-1] - base.pos[0]
        if s.get('no_lugar'):
            base.pos[:, :2] -= np.outer(np.arange(b - a + 1) / (b - a), desloc[:2])
            base.pos[:, :2] -= base.pos[:-1, :2].mean(0)          # centra o ciclo no eixo do ator
            info['deslocamento_do_ciclo_m'] = [round(float(x), 4) for x in desloc]
            info['velocidade_m_s'] = float(np.linalg.norm(desloc[:2]) / (N / FPS))
        info['fecho_do_laco_m'] = float(np.linalg.norm(base.pos[-1] - base.pos[0]))
        t = np.arange(N + 1) * (b - a) / N
        mov = reamostrar(base, t, ciclico=True)
        mov.pos[-1], mov.rot[-1], mov.loc[-1] = mov.pos[0], mov.rot[0], mov.loc[0]
    else:
        t = a + np.arange(N + 1) * (b - a) / N
        mov = reamostrar(src, t)
    info['t_fonte'] = t
    if PEGADA_CONSTANTE: mov.loc[:, DEDOS_R] = pegada_q
    # giro: o jogo gira o ator por turn_degrees * smoothstep(t / duração); o clipe guarda só o resto
    if 'giro' in s:
        ang = -math.radians(s['giro']) * suave(np.arange(N + 1) / N)
        c, sn = np.cos(ang), np.sin(ang)
        x, y = mov.pos[:, 0].copy(), mov.pos[:, 1].copy()
        mov.pos[:, 0] = c * x - sn * y; mov.pos[:, 1] = sn * x + c * y
        mov.rot = continuo(rotz(mov.rot, ang))
    # altura do voo: a parte da pelve acima da reta entre a decolagem e o pouso é multiplicada (trajetória da raiz, não pose)
    if 'altura' in s:
        h0 = int(round((s['altura'][0] - a) * N / (b - a))); h1 = int(round((s['altura'][1] - a) * N / (b - a)))
        ref = np.interp(np.arange(h0, h1 + 1), [h0, h1], [mov.pos[h0, 2], mov.pos[h1, 2]])
        antes_ = float((mov.pos[h0:h1 + 1, 2] - ref).max())
        mov.pos[h0:h1 + 1, 2] = ref + (mov.pos[h0:h1 + 1, 2] - ref) * s['altura'][2]
        info.update(altura_do_voo_fator=s['altura'][2], altura_do_voo_m=[round(antes_, 2), round(antes_ * s['altura'][2], 2)])
    alvo_ini = POSES[s['ini_em']] if s.get('ini_em') else guarda
    if 'girar' in s:                # guinada constante do clipe inteiro (o engatinhar balança de um lado para o outro)
        g_ = np.full(N + 1, math.radians(s['girar'])); c_, s_ = math.cos(g_[0]), math.sin(g_[0])
        x_, y_ = mov.pos[:, 0].copy(), mov.pos[:, 1].copy()
        mov.pos[:, 0] = c_ * x_ - s_ * y_; mov.pos[:, 1] = s_ * x_ + c_ * y_
        mov.rot = continuo(rotz(mov.rot, g_))
    if 'subir' in s: mov.pos[:, 2] += s['subir']
    if s.get('recentrar') == 'joelhos':      # começa com os joelhos onde estão os da pose de partida (deslocamento constante)
        def joelhos(pos, rot, loc):
            Pj = compor(Movimento(pos[None], rot[None], loc[None]), pais, rest)[0]
            return (Pj[ix['canela_l'], :2, 3] + Pj[ix['canela_r'], :2, 3]) / 2
        mov.pos[:, :2] -= joelhos(mov.pos[0], mov.rot[0], mov.loc[0]) - joelhos(*alvo_ini)
    elif s.get('recentrar'):          # o clipe começa onde o ator está (deslocamento constante)
        mov.pos[:, :2] -= mov.pos[0, :2] - alvo_ini[0][:2]
    # salto e recuos: o deslocamento horizontal entre a decolagem e o pouso (ou entre os dois quadros pedidos) vai para a raiz
    if 'voo' in s or 'raiz' in s:
        seg = s.get('voo') or s['raiz']
        j0 = (seg[0] - a) * N / (b - a); j1 = (seg[1] - a) * N / (b - a)
        j = np.arange(N + 1)
        total = mov.pos[-1, :2] - mov.pos[0, :2]
        eixo = total / np.linalg.norm(total)
        av = mov.pos[:, :2] @ eixo
        a0 = np.interp(j0, j, av); a1 = np.interp(j1, j, av)
        prog = np.where(j <= j0, 0.0, np.where(j >= j1, 1.0, np.clip((av - a0) / (a1 - a0), 0, 1)))
        if 'raiz' in s and np.linalg.norm(total) < 1.5: prog = suave((j - j0) / (j1 - j0))       # deslocamento pequeno: rampa no tempo, sem seguir o balanço
        raiz = np.outer(prog, total)
        mov.pos[:, :2] -= raiz
        escala = s['percurso'] / np.linalg.norm(total) if 'percurso' in s else 1.0
        mov.raiz[:, :2] = raiz * escala
        info.update(decolagem_q=j0, pouso_q=j1, deslocamento_medido_m=[round(float(x), 3) for x in total], escala_da_raiz=round(float(escala), 4))
    # alinhamento à guarda nas pontas (mistura curta)
    for chave, lado in (('ini', 0), ('fim', 1)):
        n = s.get(chave)
        if not n: continue
        alvo_ = POSES[s['fim_em']] if (lado == 1 and s.get('fim_em')) else (alvo_ini if lado == 0 else guarda)
        for i in range(n + 1):
            w = suave(i / n)             # 0 = pose alvo (espera, ou a pose de fim pedida), 1 = clipe
            f = i if lado == 0 else N - i
            mov.pos[f] = alvo_[0] * (1 - w) + mov.pos[f] * w
            mov.rot[f] = nlerp(alvo_[1][None], mov.rot[f][None], w)[0]
            mov.loc[f] = nlerp(alvo_[2], mov.loc[f], w)
        info[f'mistura_{chave}_quadros'] = n
    mov.rot = continuo(mov.rot); mov.loc = continuo(mov.loc)
    # a mistura de rotações afunda os pés entre duas posturas de alturas diferentes: a pelve sobe o que faltar, só nesses quadros
    janelas = [range(0, s['ini'] + 1)] if s.get('ini') and not s.get('sem_altura_ini') else []
    if s.get('fim'): janelas.append(range(N - s['fim'], N + 1))
    if janelas:
        Pm = compor(mov, pais, rest); maior = 0.0
        for jan in janelas:
            for f in jan:
                falta = max(rest[ix[n], 2, 3] - Pm[f, ix[n], 2, 3] for n in ('ponta_pe_l', 'ponta_pe_r'))
                mov.pos[f, 2] += falta; maior = max(maior, abs(falta))
        info['compensacao_de_altura_na_mistura_max_m'] = round(float(maior), 4)
    return mov, info


# ---------- molas: cendal e correntes ----------
CADEIAS = [['mola_velo_0', 'mola_velo_1', 'mola_velo_2', 'mola_velo_3'], ['mola_correnteD_0', 'mola_correnteD_1', 'mola_correnteD_2'],
           ['mola_correnteE_0', 'mola_correnteE_1', 'mola_correnteE_2']]
DIAG = {}
def simular_molas(P, mov, laco):
    """P: matrizes do corpo no mundo [N+1, osso, 4, 4] (com a raiz já somada). Devolve {osso: quat de matrix_basis [N+1, 4]}."""
    out = {}
    N1 = len(P)
    for cadeia in CADEIAS:
        pai = ix[B[cadeia[0]].parent.name]
        rest_pai = rest[pai]
        pts_rest = [np.array(B[n].head_local) for n in cadeia] + [np.array(B[cadeia[-1]].tail_local)]
        local = [np.linalg.inv(rest_pai) @ np.append(p, 1) for p in pts_rest]             # pontos no referencial do pai
        seg = [np.linalg.norm(pts_rest[i + 1] - pts_rest[i]) for i in range(len(cadeia))]
        rl = [np.linalg.inv(m4(B[n].parent)) @ m4(B[n]) for n in cadeia]                    # repouso local de cada mola
        pano = cadeia[0].startswith('mola_velo')
        mola = 2.5 if pano else 0.8             # constante (1/s²) com que a forma de repouso, levada pelo pai, puxa: a gravidade manda
        # o que o pano e as correntes não atravessam: tronco e braço esquerdo (pano), coxas (correntes)
        # obstáculos: tronco, ombreira esquerda (esfera no ombro) e braço esquerdo para o pano; coxas e canelas para as correntes
        capsulas = ([('lombar', 'peito', 1.25), ('braco_l', 'antebraco_l', 0.55)] if pano      # a calota do tronco não passa da altura dos ombros
                    else [('femur_l', 'canela_l', 0.78), ('femur_r', 'canela_r', 0.78), ('canela_l', 'pe_l', 0.64), ('canela_r', 'pe_r', 0.64)])
        def alvo(f): return [(P[f, pai] @ l)[:3] for l in local]
        def passo(x, v, f, dt, fa=None, u=1.0):
            tg = alvo(f)
            if fa is not None and fa != f:               # o pai anda de fa para f ao longo dos subpassos
                ta = alvo(fa); tg = [a_ * (1 - u) + b_ * u for a_, b_ in zip(ta, tg)]
            v = v * (1 - 6.0 * dt) + np.array([0, 0, -9.81]) * dt        # amortecimento alto: peças de metros, pesadas
            # nenhuma partícula corre mais que 12 m/s em relação ao ponto onde está presa
            vr = (tg[0] - x[0]) / dt                  # velocidade do ponto de fixação neste subpasso
            for i in range(1, len(v)):
                rel = v[i] - vr; n = np.linalg.norm(rel)
                if n > 12.0: v[i] = vr + rel * (12.0 / n)
            x = x + v * dt
            x[0] = tg[0]
            caps = [(P[f, ix[a], :3, 3], P[f, ix[b], :3, 3], r) for a, b, r in capsulas]
            for i in range(1, len(x)): x[i] += (tg[i] - x[i]) * mola * dt * dt
            for _ in range(6):
                for i in range(1, len(x)):
                    for ca, cb, r in caps:
                        ab = cb - ca; u = np.clip(np.dot(x[i] - ca, ab) / max(np.dot(ab, ab), 1e-9), 0, 1); q = ca + ab * u
                        d = x[i] - q; n = np.linalg.norm(d)
                        if 1e-9 < n < r: x[i] = q + d * (r / n)
                    d = x[i] - x[i - 1]; x[i] = x[i - 1] + d * (seg[i - 1] / max(np.linalg.norm(d), 1e-9))
                    if x[i][2] < 0.12: x[i][2] = 0.12
            return x
        def rodar(quadros, x):
            v = np.zeros_like(x); hist = []
            fa = None
            for f in quadros:
                for sub in range(8):
                    novo = passo(x.copy(), v, f, 1 / (FPS * 8), fa, (sub + 1) / 8)
                    v = (novo - x) * FPS * 8; v[0] = 0; x = novo
                fa = f
                hist.append(x.copy())
            return hist, x
        x = np.array(alvo(0))
        _, x = rodar([0] * 45, x)                                    # assenta na primeira pose
        seq = list(range(N1))
        if laco:
            _, x = rodar(seq[:-1] * 2, x)                            # dois ciclos de aquecimento
        hist, _ = rodar(seq, x)
        hist = np.array(hist)
        if not laco:                                                 # termina assentado na última pose (a seguinte parte dela)
            _, fim = rodar([N1 - 1] * 75, hist[-1].copy())
            n = min(18, N1 // 3)
            for i in range(n + 1):
                w = suave(i / n); hist[N1 - 1 - n + i] = hist[N1 - 1 - n + i] * (1 - w) + fim * w
        if laco:                                                     # fecha o laço: reparte o resíduo nos últimos quadros
            n = min(12, N1 // 4); resto = hist[0] - hist[-1]
            for i in range(n + 1):
                hist[N1 - 1 - n + i] += resto * suave(i / n)
        sobe = (hist[:, -1, 2] - hist[:, 0, 2]); vel = np.linalg.norm(np.diff(hist[:, -1], axis=0), axis=1) * FPS
        DIAG.setdefault('molas', {})[cadeia[0][:-2]] = {'ponta_menos_raiz_max_m': round(float(sobe.max()), 2), 'quadro': int(sobe.argmax()), 'vel_ponta_max_m_s': round(float(vel.max()), 1), 'quadro_vel': int(vel.argmax())}
        # pontos -> rotações locais
        qs = [np.zeros((N1, 4)) for _ in cadeia]
        for f in range(N1):
            Wp = P[f, pai][:3, :3]
            for i, n in enumerate(cadeia):
                base = Wp @ rl[i][:3, :3]                        # orientação que o osso teria sem dobrar
                y = base[:, 1]
                d = hist[f][i + 1] - hist[f][i]; d /= np.linalg.norm(d)
                eixo = np.cross(y, d); sn = np.linalg.norm(eixo); cs = float(np.dot(y, d))
                if sn < 1e-9: Rsw = np.eye(3)
                else:
                    e = eixo / sn; K = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]])
                    Rsw = np.eye(3) + K * sn + K @ K * (1 - cs)
                W = Rsw @ base
                qs[i][f] = mat2quat((rl[i][:3, :3].T @ Wp.T @ W)[None])[0]
                Wp = W
        for i, n in enumerate(cadeia): out[n] = continuo(qs[i])
    return out


SEM_CORRECAO = '--sem-correcao' in sys.argv
def rotvec_mat(r):
    """[N,3] vetores-rotação -> [N,4,4]."""
    out = np.tile(np.eye(4), (len(r), 1, 1))
    th = np.linalg.norm(r, axis=1)
    for i in np.where(th > 1e-9)[0]:
        k = r[i] / th[i]; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        out[i, :3, :3] = np.eye(3) + math.sin(th[i]) * K + (1 - math.cos(th[i])) * K @ K
    return out

def mundo(mov, nome=None, info=None):
    """Matrizes dos 65 ossos no mundo, com a raiz somada, mais os ossos de serviço.
    A correção da pegada (41_resolver.py: rotação de mao_d_arma em torno do punho, quadro a quadro) entra aqui, se existir.
    Se o clipe solta a espada (SPEC 'solta', em quadro do Mixamo), ela fica parada no mundo a partir dali, onde estava."""
    P = compor(mov, pais, rest)
    P[:, :, :3, 3] += mov.raiz[:, None, :]
    serv = {n: P[:, p] @ off for n, (p, off) in SERVICO.items()}
    extras = {}; N = mov.n
    base = np.tile(np.eye(4), (N + 1, 1, 1))
    arq = D / 'correcao' / f'{nome}.npz'
    if nome and not SEM_CORRECAO and arq.exists():
        r = np.load(arq)['r']
        if len(r) == N + 1:
            base = rotvec_mat(r)
            info['correcao_da_pegada_max_graus'] = round(float(np.degrees(np.linalg.norm(r, axis=1)).max()), 1)
        else: print('AVISO: correção de', nome, 'tem', len(r), 'quadros; o clipe tem', N + 1, '- ignorada', flush=True)
    if nome and SPEC[nome].get('duas_maos'):
        sp = SPEC[nome]; w = np.ones(N + 1)
        for i in range(sp.get('ini', 0) + 1): w[i] = suave(i / sp['ini']) if sp.get('ini') else 1.0
        for i in range(sp['fim'] + 1): w[N - i] = suave(i / sp['fim'])
        desl = np.tile(np.eye(4), (N + 1, 1, 1)); desl[:, 1, 3] = -sp['duas_maos'] * w
        base = desl @ base
    sem = serv['mao_d_arma'].copy()
    serv['mao_d_arma'] = sem @ base
    if nome and 'solta' in SPEC[nome]:
        sp = SPEC[nome]
        F = int(round((sp['solta'] - sp['a']) * N / (sp['b'] - sp['a'])))
        W = serv['mao_d_arma'][F].copy()
        for f in range(F, N + 1):
            base[f] = np.linalg.inv(sem[f]) @ W
            serv['mao_d_arma'][f] = W
        info['espada_solta_no_quadro'] = F
    if np.abs(base - np.eye(4)).max() > 1e-9:
        extras['mao_d_arma'] = continuo(mat2quat(base))
        if np.abs(base[:, :3, 3]).max() > 1e-9: extras['mao_d_arma:loc'] = base[:, :3, 3].copy()
    serv['ponta_veda'] = serv['mao_d_arma'] @ PONTA_OFF
    return P, serv, extras


# ---------- manifesto ----------
def godot(p): return [round(float(p[0]), 4), 0.0, round(float(-p[1]), 4)]
def passos(P, nome_clipe):
    ev = []
    for lado in ('l', 'r'):
        z = np.minimum(P[:, ix[f'pe_{lado}'], 2, 3] - rest[ix[f'pe_{lado}'], 2, 3], (P[:, ix[f'ponta_pe_{lado}'], 2, 3] - rest[ix[f'ponta_pe_{lado}'], 2, 3]))
        alto = False
        for f in range(1, len(z)):
            if z[f] > 0.30: alto = True
            if alto and z[f] <= 0.06:
                alto = False
                p = P[f, ix[f'pe_{lado}'], :3, 3]
                ev.append({'frame': f, 'time_s': round(f / FPS, 6), 'event': 'passo', 'bone': f'pe_{lado}', 'point_local_m': godot(p), 'surface_height_m': round(float(p[2] - rest[ix[f'pe_{lado}'], 2, 3]), 4)})
    return ev

def manifesto(nome, mov, info, P, serv):
    N = mov.n; T = N / FPS
    m = {'duration': T, 'loop': bool(SPEC[nome].get('laco', False)), 'frames': N, 'root_motion': False, 'root_displacement_m': [0.0, 0.0, 0.0]}
    ev = passos(P, nome)
    tip = serv['ponta_veda'][:, :3, 3]; cabo = serv['mao_d_arma'][:, :3, 3]
    punho = serv['punho_l'][:, :3, 3]; no = serv['impacto_punho_l'][:, :3, 3]
    med = {'ponta_veda_altura_min_m': round(float(tip[:, 2].min()), 3), 'mao_d_arma_altura_min_m': round(float(cabo[:, 2].min()), 3)}
    def t(f): return f / FPS
    if nome == 'walk':
        m.update(speed=round(info['velocidade_m_s'], 4), stride_m=round(float(np.linalg.norm(info['deslocamento_do_ciclo_m'][:2])), 4))
    if nome in ('turn_l', 'turn_r'):
        m['turn_degrees'] = SPEC[nome]['giro']
    if nome == 'slam':
        # pisão do pé direito: `no` é a sola sob a junta dos dedos (osso impacto_punho_l, filho de pe_r)
        fa = int(no[:, 2].argmax())
        fi = next(f for f in range(fa, N) if no[f, 2] <= 0.08)
        fr = next((f for f in range(fi + 1, N) if no[f, 2] > 0.30), N)
        med.update(sola_altura_max_m=round(float(no[fa, 2]), 3), sola_altura_no_impacto_m=round(float(no[fi, 2]), 3),
                   ponto_do_pisao_m=[round(float(x), 2) for x in no[fi]], velocidade_de_descida_max_m_s=round(float(-np.diff(no[fa:fi + 1, 2]).min() * FPS), 2))
        m.update(shape='line', reach=21.0, length_m=21.0, width=2.55, effect_bones=['impacto_punho_l', 'pe_r', 'pe_l', 'pe_r'],
                 anticipation=t(fi), active=[t(fi), t(fi + 10)], recovery=T - t(fi + 10), exposed=[t(fi + 10), t(min(N, fi + 58))],
                 recovery_window_s=[t(fi + 10), T], impact_frame=fi, strike='pisão do pé direito', height_m=round(float(no[fi, 2]), 3))
        ev += [{'frame': fa, 'time_s': round(t(fa), 6), 'event': 'pe_alto', 'bone': 'pe_r'},
               {'frame': fi, 'time_s': round(t(fi), 6), 'event': 'slam', 'bone': 'impacto_punho_l', 'point_local_m': godot(no[fi]), 'surface_height_m': round(float(no[fi, 2]), 4)},
               {'frame': fr, 'time_s': round(t(fr), 6), 'event': 'pe_recolhe', 'bone': 'pe_r'}]
    if nome == 'sweep':
        # o jogo testa o segmento [cabo + 14%, ponta] com raio 0,28 contra o herói (0,32 a 1,48 m, raio 0,32):
        # a janela ativa é o trecho contínuo em que o ponto a 90% da lâmina está a até 1,95 m e cruza a frente
        p90 = cabo + (tip - cabo) * 0.914
        az = np.degrees(np.arctan2(p90[:, 0], -p90[:, 1]))          # 0 = à frente; + = esquerda do chefe
        baixo = p90[:, 2] <= 1.95
        fc = next(f for f in range(1, N) if baixo[f] and baixo[f - 1] and az[f - 1] * az[f] <= 0 and abs(az[f]) < 60)
        f0 = fc
        while f0 > 0 and baixo[f0 - 1]: f0 -= 1
        f1 = fc
        while f1 < N and baixo[f1 + 1]: f1 += 1
        arco = float(abs(az[f0] - az[f1])); dist = np.linalg.norm(tip[:, :2], axis=1)
        med.update(lamina_p90_altura_na_janela_m=[round(float(p90[f0:f1 + 1, 2].min()), 3), round(float(p90[f0:f1 + 1, 2].max()), 3)],
                   ponta_altura_na_janela_m=[round(float(tip[f0:f1 + 1, 2].min()), 3), round(float(tip[f0:f1 + 1, 2].max()), 3)],
                   azimute_na_janela_graus=[round(float(az[f0]), 1), round(float(az[f1]), 1)],
                   primeiro_corte_p90_altura_min_m=round(float(p90[:f0, 2].min()), 3),
                   velocidade_ponta_max_m_s=round(float((np.linalg.norm(np.diff(tip, axis=0), axis=1) * FPS).max()), 2))
        m.update(shape='arc', reach=round(float(dist[f0:f1 + 1].max()), 4), arc_radius_m=round(float(dist[f0:f1 + 1].max()), 4), half_angle=math.radians(arco / 2), angle_degrees=round(arco, 3),
                 height_m=round(float(p90[fc, 2]), 3), effect_bones=['ponta_veda', 'pe_l'], anticipation=t(f0), active=[t(f0), t(f1)], recovery=T - t(f1),
                 exposed=[t(f1), t(min(N, f1 + 40))], recovery_window_s=[t(f1), T], impact_frame=fc)
        ev.append({'frame': fc, 'time_s': round(t(fc), 6), 'event': 'sweep_pass', 'bone': 'ponta_veda', 'point_local_m': godot(tip[fc]), 'surface_height_m': round(float(tip[fc, 2]), 4)})
    if nome == 'leap':
        f0 = int(math.ceil(info['decolagem_q'])); f1 = int(round(info['pouso_q']))
        hz = mov.pos[:, 2]
        total = mov.raiz[-1]
        # o golpe do salto é a espada descendo no pouso: o impacto é a ponta da lâmina no ponto mais baixo (os pés tocam antes, em f1)
        fi = f1 + int(tip[f1:f1 + 40, 2].argmin())
        fl = next((f for f in range(f1, N) if hz[f] > hz[f1:].min() + 1.6 and f > int(hz[f1:].argmin()) + f1), N)
        med.update(ponta_veda_altura_no_impacto_m=round(float(tip[fi, 2]), 3), pes_tocam_s=round(t(f1), 3),
                   ponta_adiante_dos_pes_m=round(float(np.linalg.norm(tip[fi, :2] - P[fi, ix['pe_r'], :2, 3])), 2),
                   corpo_adiante_da_origem_na_decolagem_m=round(float(np.linalg.norm(mov.pos[f0, :2] - mov.pos[0, :2])), 2))
        m.update(root_motion='root', shape='shockwave', reach=8.5, travel=SPEC[nome]['percurso'], wave_radius_m=8.5, root_motion_track='root', takeoff_s=t(f0),
                 apex_height_m=round(float(hz.max() - hz[0]), 4), effect_bones=['ponta_veda', 'pe_r', 'pe_l', 'punho_l'], anticipation=t(f0), active=[t(fi), t(fi + 14)],
                 recovery=T - t(fi + 14), exposed=[t(fi + 14), t(min(N, fl))], recovery_window_s=[t(fi + 14), T], impact_frame=fi, feet_contact_s=t(f1),
                 root_displacement_m=godot(total), flight_s=t(f1) - t(f0))
        m['root_displacement_m'][1] = 0.0
        ev += [{'frame': f0, 'time_s': round(t(f0), 6), 'event': 'landing_mark', 'bone': 'root'},
               {'frame': f1, 'time_s': round(t(f1), 6), 'event': 'pouso', 'bone': 'pe_r', 'point_local_m': godot(P[f1, ix['pe_r'], :3, 3]), 'surface_height_m': round(float(P[f1, ix['pe_r'], 2, 3] - rest[ix['pe_r'], 2, 3]), 4)},
               {'frame': fi, 'time_s': round(t(fi), 6), 'event': 'leap', 'bone': 'ponta_veda', 'point_local_m': godot(tip[fi]), 'surface_height_m': round(float(tip[fi, 2]), 4)}]
    if nome == 'stagger':
        hz = mov.pos[:, 2]; fb = int(hz.argmin())
        m['exposed'] = [t(max(0, fb - 12)), t(min(N, fb + 36))]
    if nome == 'phase2':
        # urro: do peito aberto (mãos mais afastadas) até as mãos voltarem
        d = np.linalg.norm(P[:, ix['mao_l'], :3, 3] - P[:, ix['mao_r'], :3, 3], axis=1)
        lim = d[0] + 0.6 * (d.max() - d[0]); dentro = np.where(d > lim)[0]
        m['roar_window_s'] = [t(int(dentro[0])), t(int(dentro[-1]))]
        ev += [{'frame': int(dentro[0]), 'time_s': round(t(int(dentro[0])), 6), 'event': 'urro', 'bone': 'mascara'}, {'frame': int(dentro[-1]), 'time_s': round(t(int(dentro[-1])), 6), 'event': 'fim_urro', 'bone': 'mascara'}]
    if nome == 'prostrado':
        mk = P[:, ix['mascara'], :3, 3]; tp = P[:, ix['topo_mascara'], :3, 3]; fh = SPEC[nome]['ini']
        ml, mr = P[:, ix['mao_l'], :3, 3], P[:, ix['mao_r'], :3, 3]
        med.update(mascara_altura_m={'no_inicio': round(float(mk[0, 2]), 2), 'maos_no_piso': round(float(mk[fh, 2]), 2), 'min': round(float(mk[fh:, 2].min()), 2), 'max_depois_das_maos': round(float(mk[fh:, 2].max()), 2)},
                   topo_da_mascara_altura_m=[round(float(tp[fh:, 2].min()), 2), round(float(tp[fh:, 2].max()), 2)],
                   mascara_adiante_da_origem_m=[round(float(np.linalg.norm(mk[fh, :2])), 2), round(float(np.linalg.norm(mk[-1, :2])), 2)],
                   pulsos_altura_m=[round(float(min(ml[fh:, 2].min(), mr[fh:, 2].min())), 2), round(float(max(ml[fh:, 2].max(), mr[fh:, 2].max())), 2)],
                   deriva_da_pelve_depois_das_maos_m=round(float(np.linalg.norm(mov.pos[-1, :2] - mov.pos[fh, :2])), 2))
        m.update(follows='posture_break', hands_down_s=t(fh), exposed=[t(fh), T], hold_last_frame=True, ends_in='prostrado', then=['death_prostrado', 'posture_rise'],
                 recommended_blend_s={'in': 0.0, 'out': 0.5},
                 mask_bone='mascara', mask_height_m={'min': round(float(mk[fh:, 2].min()), 3), 'max': round(float(mk[fh:, 2].max()), 3), 'at_end': round(float(mk[-1, 2]), 3)},
                 mask_point_local_m={'hands_down': godot(mk[fh]), 'end': godot(mk[-1])}, mask_top_point_local_m={'hands_down': godot(tp[fh]), 'end': godot(tp[-1])},
                 mask_height_curve_s_m=[[round(t(f), 3), round(float(mk[f, 2]), 3)] for f in list(range(0, N, 6)) + [N]])
        for chave in ('mask_point_local_m', 'mask_top_point_local_m'):
            for kk, v in m[chave].items(): v[1] = round(float((mk if chave == 'mask_point_local_m' else tp)[fh if kk == 'hands_down' else -1][2]), 4)       # aqui o Y é a altura real
        ev += [{'frame': fh, 'time_s': round(t(fh), 6), 'event': 'maos_no_piso', 'bone': 'mao_l', 'point_local_m': godot(ml[fh]), 'surface_height_m': round(float(ml[fh, 2]), 4)}]
    if nome in ('death', 'death_prostrado'):
        if nome == 'death_prostrado': m.update(follows='prostrado', recommended_blend_s={'in': 0.0, 'out': 0.0})
        hz = mov.pos[:, 2]; fq = next(f for f in range(N) if hz[f] < hz.min() + 0.35)
        med['pelve_altura_final_m'] = round(float(hz[-1]), 3)
        med['espada_final_m'] = {'cabo': round(float(cabo[-1, 2]), 3), 'ponta': round(float(tip[-1, 2]), 3)}
        if 'espada_solta_no_quadro' in info: ev.append({'frame': info['espada_solta_no_quadro'], 'time_s': round(t(info['espada_solta_no_quadro']), 6), 'event': 'solta_veda', 'bone': 'mao_d_arma'})
        ev.append({'frame': fq, 'time_s': round(t(fq), 6), 'event': 'death_impact', 'bone': 'bacia', 'point_local_m': godot(mov.pos[fq]), 'surface_height_m': round(float(hz[fq]), 4)})
    if 'raiz' in SPEC[nome]:
        # recuo ou avanço na raiz, como no leap: o jogo separa a trilha `root`; quem move o ator é o código (ver ESTADO-chefe.md)
        fr0 = int(math.floor(info['decolagem_q'])); fr1 = int(math.ceil(info['pouso_q']))
        m.update(root_motion='root', root_motion_track='root', root_displacement_m=godot(mov.raiz[-1]), root_window_s=[t(fr0), t(fr1)])
        m['root_displacement_m'][1] = 0.0
        med['deslocamento_na_raiz_m'] = round(float(np.linalg.norm(mov.raiz[-1])), 2)
    if nome == 'parried':
        vcabo = np.linalg.norm(np.diff(cabo, axis=0), axis=1)
        mov_s = float(vcabo[:20].argmax())      # pico do tranco na mão
        fpe = max((e['frame'] for e in ev if e['event'] == 'passo'), default=N)
        med.update(mao_sobe_m=round(float(cabo[:20, 2].max() - cabo[0, 2]), 2), ultimo_passo_s=round(t(fpe), 3))
        m.update(follows='sweep', recoil_start_s=0.0, shudder_peak_s=t(int(mov_s)), exposed=[0.0, t(N - SPEC[nome]['fim'])], can_act_s=T,
                 recommended_blend_s={'in': 0.12, 'out': 0.25}, ends_in='idle')
        ev += [{'frame': 0, 'time_s': 0.0, 'event': 'parry_recoil', 'bone': 'mao_d_arma'}, {'frame': N, 'time_s': round(T, 6), 'event': 'can_act', 'bone': 'bacia'}]
    if nome == 'posture_break':
        jl, jr = P[:, ix['canela_l'], 2, 3], P[:, ix['canela_r'], 2, 3]; jz = np.minimum(jl, jr)
        fj = next(f for f in range(N) if jl[f] <= jl[-1] + 0.25 and jr[f] <= jr[-1] + 0.25)
        hz = mov.pos[:, 2]; fc = next(f for f in range(N) if hz[f] < hz[0] - 0.6)
        med.update(joelhos_altura_final_m=[round(float(jl[-1]), 3), round(float(jr[-1]), 3)], pelve_desce_m=round(float(hz[0] - hz[-1]), 2),
                   velocidade_de_queda_max_m_s=round(float(-np.diff(hz).min() * FPS), 2))
        m.update(yield_start_s=t(fc), knee_contact_s=t(fj), exposed=[t(fj), T], ends_in='posture_rise', then=['posture_rise'],
                 recommended_blend_s={'in': 0.25, 'out': 0.0})
        ev += [{'frame': fc, 'time_s': round(t(fc), 6), 'event': 'cede', 'bone': 'bacia'},
               {'frame': fj, 'time_s': round(t(fj), 6), 'event': 'joelho_no_piso', 'bone': 'canela_r', 'point_local_m': godot(P[fj, ix['canela_r'], :3, 3]), 'surface_height_m': round(float(jz[fj]), 4)}]
    if nome == 'posture_rise':
        hz = mov.pos[:, 2]; fs = next(f for f in range(N) if hz[f] > hz[0] + 0.5); fp = next(f for f in range(N) if hz[f] > hz[-1] - 0.4)
        m.update(follows='posture_break', stand_start_s=t(fs), standing_s=t(fp), can_act_s=T, recommended_blend_s={'in': 0.0, 'out': 0.25}, ends_in='idle')
        ev += [{'frame': fs, 'time_s': round(t(fs), 6), 'event': 'levanta', 'bone': 'bacia'}, {'frame': N, 'time_s': round(T, 6), 'event': 'can_act', 'bone': 'bacia'}]
    if nome == 'threat':
        fp = int(tip[:, 2].argmax())
        med.update(ponta_veda_altura_max_m=round(float(tip[fp, 2]), 2))
        m.update(peak_s=t(fp), recommended_blend_s={'in': 0.25, 'out': 0.25}, ends_in='idle')
        ev.append({'frame': fp, 'time_s': round(t(fp), 6), 'event': 'espada_no_alto', 'bone': 'ponta_veda'})
    m['events'] = sorted(ev, key=lambda e: e['frame'])
    m['source'] = {'mixamo': info['origem'], 'trecho_quadros': info['trecho_quadros_mixamo'], 'fator_de_velocidade': info['fator_de_velocidade']}
    return m, med


for a in list(bpy.data.actions): bpy.data.actions.remove(a)
anims = {}; relatorio = {}
for nome in ORDEM:
    mov, info = construir(nome)
    P, serv, extras = mundo(mov, nome, info)
    Pm = P
    if 'giro' in SPEC[nome]:        # pano e correntes são simulados no mundo: soma a rotação que o jogo aplica ao ator durante o giro
        Nq = mov.n; th = math.radians(SPEC[nome]['giro']) * suave(np.arange(Nq + 1) / Nq)
        Rz = np.tile(np.eye(4), (Nq + 1, 1, 1)); Rz[:, 0, 0] = np.cos(th); Rz[:, 0, 1] = -np.sin(th); Rz[:, 1, 0] = np.sin(th); Rz[:, 1, 1] = np.cos(th)
        Pm = np.einsum('fij,fbjk->fbik', Rz, P)
    if nome == 'sweep':            # pose de onde o golpe aparado parte: a volta rasante no fim do cruzamento (quadro 34 do clipe 72)
        fv = int(round((34 - SPEC[nome]['a']) * mov.n / (SPEC[nome]['b'] - SPEC[nome]['a'])))
        POSES['sweep_volta'] = (mov.pos[fv].copy(), mov.rot[fv].copy(), mov.loc[fv].copy()); info['quadro_de_onde_parte_o_parried'] = fv
    if nome == 'posture_break': POSES['postura'] = (mov.pos[-1].copy(), mov.rot[-1].copy(), mov.loc[-1].copy())
    if nome == 'prostrado': POSES['prostrado_fim'] = (mov.pos[-1].copy(), mov.rot[-1].copy(), mov.loc[-1].copy())
    molas = simular_molas(Pm, mov, bool(SPEC[nome].get('laco')))
    rig.acao(nome, rig.bases(mov), {**molas, **extras})
    m, med = manifesto(nome, mov, info, P, serv)
    anims[nome] = m
    # conferência: os pés contra o piso e a pose final
    pes = min(float((P[:, ix[n], 2, 3] - rest[ix[n], 2, 3]).min()) for n in ('pe_l', 'pe_r', 'ponta_pe_l', 'ponta_pe_r'))
    info.pop('t_fonte')
    relatorio[nome] = {**info, **med, 'molas': dict(DIAG.get('molas', {})), 'duracao_s': round(mov.n / FPS, 3), 'pe_mais_baixo_contra_repouso_m': round(pes, 4)}
    np.savez_compressed(D / f'final-{nome}.npz', P=P, raiz=mov.raiz, ponta=serv['ponta_veda'][:, :3, 3], cabo=serv['mao_d_arma'][:, :3, 3], punho=serv['impacto_punho_l'][:, :3, 3])
    print('CLIPE %-10s %-44s q%3d-%3d x%.3f -> %3d quadros (%.2f s)  %s' % (nome, info['origem'], SPEC[nome]['a'], SPEC[nome]['b'], info['fator_de_velocidade'], mov.n, mov.n / FPS, {k: v for k, v in med.items()}), flush=True)
arm.animation_data.action = None
for b in arm.pose.bones:
    b.location = (0, 0, 0); b.rotation_quaternion = (1, 0, 0, 0)
sc.frame_start = 0; sc.frame_end = max(a['frames'] for a in anims.values()); sc.frame_set(0)
man = {'fps': FPS, 'units': 'm, s', 'forward_blender': '-Y', 'forward_godot': '+Z',
       'event_space': 'point_local_m: Godot, metros relativos à origem do ator no início do clipe, incluindo a raiz animada. Peças no piso são projetadas em Y=0.',
       'rig': 'Esqueleto do rig automático do Mixamo (65 ossos) na escala do jogo; clipes do Mixamo retargetados pelo Mixamo, só com trecho, velocidade uniforme, laço, raiz e mistura nas pontas.',
       'animations': anims}
(D / ('clipes-sem-correcao.json' if SEM_CORRECAO else 'clipes.json')).write_text(json.dumps(relatorio, indent=1, ensure_ascii=False))
bpy.ops.wm.save_as_mainfile(filepath=str(D / ('guardiao-sem-correcao.blend' if SEM_CORRECAO else 'guardiao-mixamo.blend')), compress=True)
if '--sem-exportar' not in sys.argv and not SEM_CORRECAO:
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(SAIDA / 'chefe.glb'), export_format='GLB', export_yup=True, export_animations=True, export_animation_mode='ACTIONS',
                              export_frame_range=False, export_def_bones=False, export_all_influences=False, export_tangents=True, export_optimize_animation_size=True,
                              export_optimize_animation_keep_anim_armature=True, export_force_sampling=True, export_rest_position_armature=True, export_materials='EXPORT', export_image_format='AUTO')
    (SAIDA / 'chefe_anims.json').write_text(json.dumps(man, indent=2, ensure_ascii=False) + '\n')
    print('EXPORTADO', SAIDA / 'chefe.glb', flush=True)
