"""Passo 7 do herói: assa as animações do jogo a partir dos clipes transferidos (conjunto.py), mede o manifesto e
exporta o pacote (heroi.glb + heroi_anims.json).
Uso: blender -b rig-mixamo/heroi/rig.blend -P 07_assar.py -- <pasta de saída> [--mao-aberta]
A mão direita fechada no cabo (pose de punho do Sword And Shield nos clipes de mãos livres) é a regra desde 30/11 15h53;
`--mao-aberta` reproduz a entrega anterior."""
import bpy, sys, json, math, re, numpy as np
from pathlib import Path
from mathutils import Vector, Matrix, Quaternion
R = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).parent))
import cena
from conjunto import CONJUNTO, ORDEM, PUNHO, MISTURAS
args = sys.argv[sys.argv.index('--') + 1:]
SAIDA = Path(args[0]); SAIDA.mkdir(parents=True, exist_ok=True)
COM_PUNHO = '--mao-aberta' not in args
# correção da pegada (21_espada_corrigir.py): rotação de mao_d_arma por quadro, nos clipes em que a espada entrava no
# corpo ou no piso. `--sem-pega` gera o pacote sem ela (é a entrada do corretor).
_cp = R / 'rig-mixamo/heroi/pega/correcao.json'
PEGA = json.loads(_cp.read_text()) if _cp.exists() and '--sem-pega' not in args else {}
# rotação pequena do pulso direito (28_pulso.py), nos clipes em que a pegada sozinha passaria de 40°
_pp = R / 'rig-mixamo/heroi/pega/pulso.json'
PULSO = json.loads(_pp.read_text()) if _pp.exists() and '--sem-pulso' not in args else {}
TRAB = R / 'rig-mixamo/heroi'
FPS = 30
sc = bpy.context.scene; assert sc.render.fps == FPS
A = bpy.data.objects['Cavaleiro']
S = next(o for o in sc.objects if o.name.startswith('Espada'))
F = next(o for o in sc.objects if o.name.startswith('Frasco'))
BASE = Vector((-0.725, -0.089, 0.971)); TIP = Vector((-1.4388, -0.1301, 1.3628))   # HERO_BLADE_* (actor_pose.gd) em Z para cima
transf = json.loads((TRAB / 'transferencia.json').read_text())
MIX = [b.name for b in A.data.bones if not (b.name.startswith('capa_') or b.name in ('mao_d_arma', 'frasco'))]
assert len(MIX) == 65
Rh = np.array(A.data.bones['pelve'].matrix_local.to_3x3())       # espaço do osso -> espaço do esqueleto
h0 = np.array(A.data.bones['pelve'].head_local)
DEDOS_R = [f'{d}_{k}_r' for d in ('polegar', 'indicador', 'medio', 'anelar', 'minimo') for k in (1, 2, 3)]

def curvas(act):
    out = {}
    bag = act.layers[0].strips[0].channelbag(act.slots[0])
    for fc in bag.fcurves:
        m = re.match(r'pose\.bones\["([^"]+)"\]\.(\w+)', fc.data_path)
        out[(m.group(1), m.group(2), fc.array_index)] = fc
    return out

def amostrar(src, tempos):
    """Quaternions locais (n, 65, 4) e posição do quadril no espaço do esqueleto (n, 3) nos tempos dados (quadros do clipe).
    Entre dois quadros do clipe a pose é interpolada linearmente (quaternions pelo caminho mais curto), que é o que um
    motor de jogo faz ao tocar o clipe original mais rápido; as chaves do clipe em si não mudam."""
    cv = curvas(bpy.data.actions[src])
    tempos = np.asarray(tempos, dtype=float)
    f0 = np.floor(tempos + 1e-9); w = (tempos - f0)[:, None]; w[np.abs(w) < 1e-9] = 0.0
    Q = np.zeros((len(tempos), len(MIX), 4)); L = np.zeros((len(tempos), 3))
    for j, b in enumerate(MIX):
        qa = np.array([[cv[(b, 'rotation_quaternion', i)].evaluate(t) for i in range(4)] for t in f0])
        qb = np.array([[cv[(b, 'rotation_quaternion', i)].evaluate(t + 1) for i in range(4)] for t in f0])
        qb *= np.where((qa * qb).sum(1) < 0, -1.0, 1.0)[:, None]
        Q[:, j] = qa * (1 - w) + qb * w
    Q /= np.linalg.norm(Q, axis=2, keepdims=True)
    la = np.array([[cv[('pelve', 'location', i)].evaluate(t) for i in range(3)] for t in f0])
    lb = np.array([[cv[('pelve', 'location', i)].evaluate(t + 1) for i in range(3)] for t in f0])
    L = la * (1 - w) + lb * w
    return Q, h0 + L @ Rh.T

def nova_acao(nome):
    if nome in bpy.data.actions: bpy.data.actions.remove(bpy.data.actions[nome])
    act = bpy.data.actions.new(nome); act.use_fake_user = True
    slot = act.slots.new(id_type='OBJECT', name=A.name)
    strip = act.layers.new('Camada').strips.new(type='KEYFRAME')
    return act, slot, strip.channelbag(slot, ensure=True)

def gravar(bag, osso, prop, valores):
    """valores: (n, k)."""
    n, k = valores.shape
    for i in range(k):
        fc = bag.fcurves.new(f'pose.bones["{osso}"].{prop}', index=i, group_name=osso)
        fc.keyframe_points.add(n)
        fc.keyframe_points.foreach_set('co', np.c_[np.arange(n), valores[:, i]].ravel())
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        fc.update()

def mundo(nomes):
    return {n: np.array(A.matrix_world @ A.pose.bones[n].head) for n in nomes}

def avaliar_fonte(src, t):
    cena.acao(A, src); sc.frame_set(int(math.floor(t)), subframe=t - math.floor(t)); bpy.context.view_layer.update()

def contato_esquerdo(src, N, dir2, pe='pe_l', ponta='ponta_pe_l'):
    """Primeiro quadro do apoio do pé esquerdo (laço): o pé chega ao chão o mais adiante do quadril no sentido do
    deslocamento (frente, lado ou trás), que é o fim do balanço e o início do apoio."""
    z = []; y = []
    for f in range(N):
        avaliar_fonte(src, f)
        z.append((A.pose.bones[ponta].head.z + A.pose.bones[pe].head.z) / 2)
        d = A.pose.bones[pe].head - A.pose.bones['pelve'].head
        y.append(d.x * dir2[0] + d.y * dir2[1])
    z = np.array(z); y = np.array(y)
    return int(np.argmax(y)), z, y

# pose de punho fechado (variante)
punho_q = None
if COM_PUNHO:
    cv = curvas(bpy.data.actions['mx01'])
    punho_q = {b: np.array([cv[(b, 'rotation_quaternion', i)].evaluate(0) for i in range(4)]) for b in DEDOS_R}

# frasco na mão esquerda: constante no espaço do osso mao_l (círculo dos dedos no "Male Drinking")
mao_e = {k: Vector(v) for k, v in json.loads((TRAB / 'mao_e_mx26.json').read_text()).items()}
def centro_circulo(pts):
    P = np.array(pts); a = np.c_[2 * P, np.ones(len(P))]; b = (P ** 2).sum(1)
    c = np.linalg.lstsq(a, b, rcond=None)[0]; return c[0], c[1]
cs = []
for d in ('indicador', 'medio', 'anelar', 'minimo'):
    pts = [mao_e[f'{d}{k}'] for k in (1, 2, 3, 4)]; cy, cz = centro_circulo([(p.y, p.z) for p in pts]); cs.append((np.mean([p.x for p in pts]), cy, cz))
p_f = Vector(np.mean(cs, axis=0))
fco = np.array([v.co[:] for v in F.data.vertices]); c_f = Vector((fco.min(0) + fco.max(0)) / 2)
RotF = Matrix(((0, 0, -1), (-1, 0, 0), (0, 1, 0)))      # malha X -> -Y da mão, malha Y -> +Z da mão, malha Z (gargalo) -> -X da mão
T_lf = Matrix.Translation(p_f) @ RotF.to_4x4() @ Matrix.Translation(-c_f)
F_rest = F.matrix_world.copy()
frasco_rest = A.data.bones['frasco'].matrix_local.copy()

man = {'fps': FPS, 'animations': {}}
rel = {}
A.animation_data_create()
for nome in ORDEM:
    c = CONJUNTO[nome]; src = c['src']; Nsrc = transf[src]['quadros']
    a = c.get('a', 0); b = c.get('b', Nsrc); vel = c.get('vel', 1.0)
    n = int(math.ceil((b - a) / vel - 1e-9)); vel_ef = (b - a) / n      # nunca acima da velocidade pedida (limite de +15%)
    assert 0.85 <= vel_ef <= 1.15 + 1e-9, (nome, vel_ef)
    desloc = 0
    # giro constante do clipe inteiro em torno da vertical (alinhamento de raiz, para casar a pose deitada de dois clipes)
    gz = math.radians(c.get('giro_z', 0.0)); Rz = np.array([[math.cos(gz), -math.sin(gz), 0], [math.sin(gz), math.cos(gz), 0], [0, 0, 1.0]])
    def amostrar_g(src_, tempos_):
        Q_, H_ = amostrar(src_, tempos_)
        if gz:
            H_ = H_ @ Rz.T; j0 = MIX.index('pelve'); qz = Matrix((Rh.T @ Rz @ Rh).tolist()).to_quaternion()
            for k_ in range(len(Q_)): Q_[k_, j0] = (qz @ Quaternion(Q_[k_, j0]))[:]
        return Q_, H_
    Q0, H0 = amostrar_g(src, [a, b])
    T2 = H0[1][:2] - H0[0][:2]                            # deslocamento do quadril no trecho, no plano (frente = -Y, esquerda = +X)
    if c['raiz'] == 'linear':
        total = float(np.linalg.norm(T2)); dir2 = T2 / total
    else:
        total = -float(T2[1]); dir2 = np.array([0.0, -1.0])
    if c.get('fase') == 'contato_esquerdo':
        desloc, zf, yf = contato_esquerdo(src, b - a, dir2)
        k_dir = contato_esquerdo(src, b - a, dir2, 'pe_r', 'ponta_pe_r')[0]
        fase_direito = ((k_dir - desloc) % (b - a)) / (b - a)
    if c.get('loop'):
        ks = np.arange(n + 1); base_t = (ks * vel_ef + desloc) % (b - a); voltas = ((ks * vel_ef + desloc) // (b - a))
        tempos = a + base_t
    else:
        tempos = a + np.arange(n + 1) * vel_ef; voltas = np.zeros(n + 1)
    Q, H = amostrar_g(src, tempos)
    Hsrc = H.copy()
    frente = -(H[:, 1])                                   # posição do quadril para a frente, por quadro
    curva = np.zeros(n + 1); lateral = np.zeros(n + 1)
    if c['raiz'] == 'linear':
        v_q = T2 / (b - a)                                # metros por quadro do clipe, no plano
        H[:, :2] -= np.outer(tempos - a, v_q)             # fica a oscilação em torno do deslocamento médio (periódica)
    elif c['raiz'] == 'quadril':
        _, Hn = amostrar(src, [0]); y_nat = Hn[0][1]      # posição natural do quadril sobre a origem (quadro 0 do clipe)
        curva = frente - frente[0]
        H[:, 1] = y_nat
    elif c['raiz'] == 'quadril2d':
        # queda e levantar: a raiz acompanha o quadril nas duas direções do plano e o quadril fica sobre a raiz,
        # para o corpo deitado de um clipe cair no mesmo lugar do seguinte
        curva = frente - frente[0]; lateral = -(H[:, 0] - H[0, 0])       # lateral: + = direita do herói
        H[:, :2] = 0.0
    desloc_xy = Hsrc[:, :2] - H[:, :2]
    # continuidade dos quaternions
    for j in range(len(MIX)):
        for k in range(1, n + 1):
            if np.dot(Q[k, j], Q[k - 1, j]) < 0: Q[k, j] *= -1
    if c.get('loop'):
        # o último quadro assado é o primeiro (laço exato); o fecho mede a emenda do clipe original (quadro b contra quadro a)
        fecho_q = float(np.degrees(2 * np.arccos(np.clip(np.abs((Q0[0] * Q0[1]).sum(1)), 0, 1))).max())
        dh = H0[1] - H0[0]
        if c['raiz'] == 'linear': dh[:2] = 0.0
        fecho_h = float(np.linalg.norm(dh))
        r_fecho = None
        if fecho_q > 0.2 or fecho_h > 0.002:
            # mistura curta nas pontas: a diferença entre o quadro b e o quadro a do clipe é distribuída nos últimos
            # M quadros antes da emenda, de modo que o quadro b passe a ser igual ao quadro a
            M = c.get('mistura_do_laco', 10); Nc = b - a
            for k in range(n + 1):
                tt = tempos[k] - a                          # posição dentro do clipe
                w = (tt - (Nc - M)) / M
                if w <= 0: continue
                w = w * w * (3 - 2 * w)
                for j in range(len(MIX)):
                    qa = Quaternion(Q0[0][j]); qb = Quaternion(Q0[1][j])
                    if qa.dot(qb) < 0: qa.negate()
                    delta = qa @ qb.inverted()              # leva a pose do quadro b à do quadro a
                    qk = Quaternion(Q[k, j]); alvo = delta @ qk
                    if alvo.dot(qk) < 0: alvo.negate()
                    Q[k, j] = qk.slerp(alvo, w)[:]
                dhh = H0[0] - H0[1]
                if c['raiz'] == 'linear': dhh[:2] = 0.0
                H[k] += w * dhh
            for j in range(len(MIX)):
                for k in range(1, n + 1):
                    if np.dot(Q[k, j], Q[k - 1, j]) < 0: Q[k, j] *= -1
            r_fecho = {'quadros_misturados': M}
    if COM_PUNHO and nome in PUNHO:
        for bn in DEDOS_R: Q[:, MIX.index(bn)] = punho_q[bn]
    if nome in PULSO:
        wq = PULSO[nome]['quat_wxyz']; assert len(wq) == n + 1, (nome, len(wq), n + 1)
        jm = MIX.index('mao_r')
        for k in range(n + 1):
            qn = Quaternion(Q[k, jm]) @ Quaternion(wq[k])
            if k and np.dot(np.array(qn[:]), Q[k - 1, jm]) < 0: qn.negate()
            Q[k, jm] = qn[:]
    act, slot, bag = nova_acao(nome)
    for j, bn in enumerate(MIX): gravar(bag, bn, 'rotation_quaternion', Q[:, j])
    gravar(bag, 'pelve', 'location', (H - h0) @ Rh)       # Rh ortonormal: inversa = transposta
    # ossos de serviço com chave em TODOS os clipes (repouso onde não há correção nem frasco na mão): sem isso o osso
    # herda no Blender a pose do último clipe avaliado, e as provas mostram o frasco ou a espada fora do lugar
    A.pose.bones['mao_d_arma'].rotation_mode = 'QUATERNION'; A.pose.bones['frasco'].rotation_mode = 'QUATERNION'
    ident = np.tile([1.0, 0, 0, 0], (n + 1, 1))
    if nome in PEGA:
        qs = np.array(PEGA[nome]['quat_wxyz']); assert len(qs) == n + 1, (nome, len(qs), n + 1)
        gravar(bag, 'mao_d_arma', 'rotation_quaternion', qs)
    else:
        gravar(bag, 'mao_d_arma', 'rotation_quaternion', ident)
    if not c.get('frasco'):
        gravar(bag, 'frasco', 'location', np.zeros((n + 1, 3))); gravar(bag, 'frasco', 'rotation_quaternion', ident)
    A.animation_data.action = act; A.animation_data.action_slot = slot
    # frasco: preso à mão esquerda durante todo o clipe de beber
    if c.get('frasco'):
        pb = A.pose.bones['frasco']; pb.rotation_mode = 'QUATERNION'
        Lf = np.zeros((n + 1, 3)); Qf = np.zeros((n + 1, 4))
        for k in range(n + 1):
            sc.frame_set(k); bpy.context.view_layer.update()
            pb.matrix = A.pose.bones['mao_l'].matrix @ T_lf @ F_rest.inverted() @ frasco_rest
            bpy.context.view_layer.update()
            Lf[k] = pb.location[:]; q = np.array(pb.rotation_quaternion[:])
            if k and np.dot(q, Qf[k - 1]) < 0: q = -q
            Qf[k] = q
        pb.matrix_basis = Matrix.Identity(4)
        gravar(bag, 'frasco', 'location', Lf); gravar(bag, 'frasco', 'rotation_quaternion', Qf)
    # ---- conferência contra o clipe transferido e medidas ----
    nomes_m = ['pelve', 'cabeca', 'mao_l', 'mao_r', 'pe_l', 'pe_r', 'ponta_pe_l', 'ponta_pe_r', 'indicador_4_r' if not (COM_PUNHO and nome in PUNHO) else 'mao_r']
    erro = 0.0; erro_mist = 0.0; quad = []
    if not c.get('loop'): r_fecho = None
    for k in range(n + 1):
        avaliar_fonte(src, float(tempos[k])); ref = mundo(nomes_m)
        cena.acao(A, nome); sc.frame_set(k); bpy.context.view_layer.update(); got = mundo(nomes_m)
        corr = np.array([desloc_xy[k][0], desloc_xy[k][1], 0])
        e_k = max(float(np.linalg.norm(got[m] + corr - Rz @ ref[m])) for m in nomes_m)
        if abs(tempos[k] - round(tempos[k])) > 1e-6: pass          # tempo fracionário: não há pose de referência no clipe
        elif c.get('loop') and r_fecho and (tempos[k] - a) > (b - a) - r_fecho['quadros_misturados']: erro_mist = max(erro_mist, e_k)
        else: erro = max(erro, e_k)
        tip = np.array(S.matrix_world @ TIP); bs = np.array(S.matrix_world @ BASE)
        quad.append({'k': k, 'tip': tip, 'base': bs, **got})
    assert erro < 1e-4, (nome, erro)
    dur = n / FPS
    m = {'duration': round(dur, 6), 'loop': bool(c.get('loop', False)), 'speed': 0.0,
         'fonte': transf[src]['arquivo'], 'clipe_original': transf[src]['arquivo'].split('__')[2][:-4].replace('_', ' '),
         'arquivo_original': 'rig-mixamo/fbx/heroi/' + transf[src]['arquivo'],
         'source_frames': [a, b], 'playback_rate': round(vel_ef, 6), 'transfer_error_mm': round(transf[src]['erro_max_m'] * 1000, 4)}
    r = {'fonte': transf[src]['arquivo'], 'trecho': [a, b], 'quadros_fonte': Nsrc, 'velocidade': vel_ef, 'quadros': n, 'duracao_s': dur,
         'erro_transferencia_mm': transf[src]['erro_max_m'] * 1000, 'erro_assar_mm': erro * 1000, 'desvio_max_nos_quadros_misturados_mm': erro_mist * 1000, 'raiz': c['raiz']}
    tipz = [q['tip'][2] for q in quad]; basez = [q['base'][2] for q in quad]
    sob = [q['k'] for q in quad if min(q['tip'][2], q['base'][2]) < -0.02]
    if nome in PEGA:
        pg = PEGA[nome]
        m['grip_correction'] = {'bone': 'mao_d_arma', 'max_tilt_deg': round(pg['inclinacao_max_graus'], 1), 'max_twist_deg': round(pg['giro_max_graus'], 1),
                                'max_total_deg': round(pg['rotacao_total_max_graus'], 1), 'frames': pg['quadros_corrigidos']}
        if nome in PULSO: m['grip_correction']['wrist_bone'] = 'mao_r'; m['grip_correction']['wrist_max_deg'] = round(PULSO[nome]['max_graus'], 1)
        r['pega'] = m['grip_correction']
    r['lamina_sob_o_piso'] = {'quadros': len(sob), 'pior_m': round(float(min(min(tipz), min(basez))), 3), 'intervalo': [sob[0], sob[-1]] if sob else None}
    if c.get('loop'):
        r['fecho_do_laco'] = {'angulo_max_graus_no_clipe': fecho_q, 'quadril_m_no_clipe': fecho_h, 'mistura': r_fecho}; r['giro_do_laco_quadros'] = int(desloc)
        if c['raiz'] == 'linear':
            m['speed'] = round(total / ((b - a) / FPS), 6); m['phase_zero_contact'] = 'left'
            m['stride_m'] = round(total, 6); m['cycle_duration_s'] = round(dur, 6)
            m['right_contact_phase'] = round(float(fase_direito), 4)
            # sentido do deslocamento no espaço do herói. `stick` usa a convenção de commands.move: x = direita, y = +1 para trás
            eixos = {'forward': ((0, -1), [0, -1]), 'back': ((0, 1), [0, 1]), 'left': ((1, 0), [-1, 0]), 'right': ((-1, 0), [1, 0])}
            nome_dir = max(eixos, key=lambda e: float(np.dot(dir2, eixos[e][0])))
            m['direction'] = nome_dir; m['stick'] = eixos[nome_dir][1]
            r['desvio_do_eixo_graus'] = float(np.degrees(np.arccos(np.clip(np.dot(dir2, eixos[nome_dir][0]), -1, 1))))
            # deslize: deslocamento do pé no mundo enquanto apoiado, com a cápsula em velocidade constante
            v2 = T2 / (b - a) * vel_ef
            des = {}
            for pe, pt in (('pe_l', 'ponta_pe_l'), ('pe_r', 'ponta_pe_r')):
                zt = np.array([q[pt][2] for q in quad]); zmin = zt.min()
                ps = np.array([q[pt][:2] + v2 * q['k'] for q in quad])       # posição da ponta do pé no mundo
                ap = [k for k in range(n) if zt[k] < zmin + 0.01 and zt[k + 1] < zmin + 0.01]
                des[pe] = {'quadros_apoiado': len(ap), 'deslize_total_m': round(float(sum(np.linalg.norm(ps[k + 1] - ps[k]) for k in ap)), 4)}
            r['deslize'] = des
    if c['raiz'] == 'quadril2d':
        m['root_motion_lateral'] = {'axis': 'right', 'curve_time_s_distance_m': [[round(k / FPS, 6), round(float(lateral[k]), 6)] for k in range(n + 1)], 'total_m': round(float(lateral[-1]), 5)}
        m['root_yaw_offset_deg'] = c.get('giro_z', 0.0)
        r['lateral_m'] = float(lateral[-1]); r['pico_recuo_m'] = float(curva.min()); r['pico_avanco_m'] = float(curva.max())
    if c['raiz'] in ('quadril', 'quadril2d'):
        if c.get('ida_e_volta'):
            kpk = int(np.argmax(curva)); m['lunge_m'] = round(float(curva[kpk]), 4); m['lunge_peak_s'] = round(kpk / FPS, 6)
        m['travel'] = round(float(curva[-1]), 5); m['distance_m'] = round(abs(float(curva[-1])), 5); m['root_motion_track'] = 'root'
        m['root_motion'] = {'bone': 'root', 'axis_gltf': [0, 0, 1], 'curve_time_s_distance_m': [[round(k / FPS, 6), round(float(curva[k]), 6)] for k in range(n + 1)]}
        r['avanco_m'] = float(curva[-1]); r['monotona'] = bool((np.diff(curva) >= -1e-4).all())
    for chave, q_ in c.get('marcas', {}).items():
        m[chave] = round((q_ - a) / vel_ef / FPS, 6)
    m.update(c.get('extra', {}))
    if 'marcas' in c:
        vt_ = [0.0] + [float(np.linalg.norm(quad[k]['tip'] - quad[k - 1]['tip'])) * FPS for k in range(1, n + 1)]
        r['velocidade_da_ponta_m_s'] = [round(x, 1) for x in vt_]; r['marcas_s'] = {k_: m[k_] for k_ in c['marcas']}
        r['quadril_z'] = [round(float(q['pelve'][2]), 2) for q in quad]
    if nome == 'run_stop':
        v0 = float(curva[1] - curva[0]) * FPS
        zl = np.array([q['ponta_pe_l'][2] for q in quad]); zr = np.array([q['ponta_pe_r'][2] for q in quad])
        pl = next(k for k in range(n + 1) if all(zl[j] < zl.min() + 0.012 for j in range(k, n + 1)))
        pr = next(k for k in range(n + 1) if all(zr[j] < zr.min() + 0.012 for j in range(k, n + 1)))
        pico = int(np.argmax(curva))
        m.update({'entry_phase': 0.0, 'entry_speed_m_s': round(v0, 4), 'plant_frame': int(min(pl, pr)), 'braking_frames': pico,
                  'note': 'Fast Stop From Full Run como veio. O pé esquerdo finca primeiro; o clipe termina ereto, de braços soltos, com o pé esquerdo cerca de 0,57 m à frente do direito.'})
        r['parada'] = {'velocidade_de_entrada_m_s': v0, 'pe_esquerdo_fincado_no_quadro': int(pl), 'pe_direito_fincado_no_quadro': int(pr), 'pico_da_curva_no_quadro': pico,
                       'pes_no_fim': {'esquerdo_frente_do_quadril_m': float(-(quad[-1]['pe_l'][1] - quad[-1]['pelve'][1])), 'direito_frente_do_quadril_m': float(-(quad[-1]['pe_r'][1] - quad[-1]['pelve'][1]))}}
    if 'iframes_q' in c:
        m['iframes'] = [round((q_ - a) / vel_ef / FPS, 6) for q_ in c['iframes_q']]
        k1 = min(n, int(math.ceil((m['iframes'][1] + 0.065) * FPS)))
        r['fracao_do_avanco_no_fim_dos_iframes'] = float(curva[k1] / curva[-1])
    if c.get('golpe'):
        vt = np.array([0.0] + [float(np.linalg.norm(quad[k]['tip'] - quad[k - 1]['tip'])) * FPS for k in range(1, n + 1)])
        def janela(qa=None, qb=None):
            # pico de velocidade da ponta (opcionalmente só dentro de um trecho do clipe original) e quadros vizinhos acima de 35% dele
            ka, kb = (1, n) if qa is None else (max(1, int(round((qa - a) / vel_ef))), min(n, int(round((qb - a) / vel_ef))))
            pico = ka + int(vt[ka:kb + 1].argmax()); lim = 0.35 * vt[pico]
            k0 = pico
            while k0 - 1 > 0 and k0 - 1 >= ka and vt[k0 - 1] >= lim: k0 -= 1
            k1 = pico
            while k1 + 1 <= n and k1 + 1 <= kb and vt[k1 + 1] >= lim: k1 += 1
            return pico, k0 - 1, k1
        def medidas(ini, fim):
            fr = [-quad[k]['tip'][1] for k in range(ini, fim + 1)]
            az = [math.atan2(quad[k]['tip'][0], -quad[k]['tip'][1]) for k in range(ini, fim + 1)]
            tz = [float(quad[k]['tip'][2]) for k in range(ini, fim + 1)]
            return {'active': [round(ini / FPS, 6), round(fim / FPS, 6)], 'impact_frame': ini + int(np.argmax(fr)), 'reach': round(float(max(fr)), 4),
                    'reach_radial_m': round(max(float(np.hypot(quad[k]['tip'][0], quad[k]['tip'][1])) for k in range(ini, fim + 1)), 4),
                    'reach_from_start_m': round(max(float(-quad[k]['tip'][1] + curva[k]) for k in range(ini, fim + 1)), 4),
                    'half_angle': round((max(az) - min(az)) / 2, 4), 'tip_height_max_m': round(max(tz), 3), 'tip_height_min_m': round(min(tz), 3),
                    'tip_height_at_reach_m': round(tz[int(np.argmax(fr))], 3), 'tip_speed_peak_m_s': round(float(vt[ini:fim + 1].max()), 2),
                    # trajetória da ponta na janela, no espaço do herói: [tempo, frente, direita, altura]
                    'tip_path_m': [[round(k / FPS, 6), round(float(-quad[k]['tip'][1]), 3), round(float(-quad[k]['tip'][0]), 3), round(float(quad[k]['tip'][2]), 3)] for k in range(ini, fim + 1)]}
        # a janela ativa vai do quadro anterior ao primeiro passo rápido até o último quadro rápido (a lâmina cruza a frente)
        pico, ini, fim = janela(*c.get('busca_q', (None, None)))
        md = medidas(ini, fim)
        fr = [-quad[k]['tip'][1] for k in range(ini, fim + 1)]
        az = [math.atan2(quad[k]['tip'][0], -quad[k]['tip'][1]) for k in range(ini, fim + 1)]
        kmax = ini + int(np.argmax(fr))
        m.update({'anticipation': round(ini / FPS, 6), 'active': [round(ini / FPS, 6), round(fim / FPS, 6)], 'recovery': round(dur - fim / FPS, 6),
                  'impact_frame': kmax, 'reach': round(float(max(fr)), 4), 'shape': 'arc', 'half_angle': round((max(az) - min(az)) / 2, 4),
                  'tip_speed_peak_m_s': round(float(vt[pico]), 2)})
        m.update({k_: md[k_] for k_ in ('tip_height_max_m', 'tip_height_min_m', 'tip_height_at_reach_m', 'reach_radial_m')})
        if c['raiz'] == 'quadril': m['reach_from_start_m'] = md['reach_from_start_m']
        if nome not in ('attack_1', 'attack_2'):
            m['tip_path_m'] = md['tip_path_m']; m['contact_s'] = round(pico / FPS, 6)
        if 'batidas' in c:
            m['hits'] = []
            for rot, (qa, qb) in c['batidas'].items():
                _, i_, f_ = janela(qa, qb); m['hits'].append({'name': rot, **medidas(i_, f_)})
        if c.get('salto'):
            # pés: altura da ponta e do tornozelo acima do valor de apoio (mínimo do clipe)
            pz = np.array([[q[x][2] for x in ('pe_l', 'pe_r', 'ponta_pe_l', 'ponta_pe_r')] for q in quad]); pz = pz - pz.min(0)
            hz = np.array([q['pelve'][2] for q in quad]); kap = int(hz.argmax())
            # trecho contínuo sem apoio em volta do ápice (as passadas da corrida de entrada ficam de fora)
            k_dec = kap
            while k_dec > 0 and pz[k_dec].min() > 0.03: k_dec -= 1
            k_pou = kap
            while k_pou < n and pz[k_pou].min() > 0.03: k_pou += 1
            k_bx = k_pou + int(hz[k_pou:].argmin())
            m.update({'takeoff_s': round(k_dec / FPS, 6), 'apex_s': round(kap / FPS, 6), 'land_s': round(k_pou / FPS, 6), 'hips_apex_height_m': round(float(hz[kap]), 3),
                      'jump_height_m': round(float(hz[kap] - hz[0]), 3), 'crouch_lowest_s': round(k_bx / FPS, 6), 'airborne_frames': [k_dec, k_pou]})
            if 'root_motion' in m:
                cv = m['root_motion']['curve_time_s_distance_m']
                m.update({'travel_at_takeoff_m': cv[k_dec][1], 'travel_at_contact_m': cv[pico][1], 'travel_at_land_m': cv[k_pou][1]})
            r['salto'] = {'pes_acima_do_apoio_m': [[round(float(x), 2) for x in pz[k]] for k in range(max(0, k_dec - 2), min(n, k_pou + 3))], 'quadril_z': [round(float(x), 2) for x in hz]}
        r['golpe'] = {'janela_quadros': [ini, fim], 'alcance_frente_m': float(max(fr)), 'pico_m_s': float(vt[pico]), 'altura_da_ponta_na_janela': [round(float(quad[k]['tip'][2]), 2) for k in range(ini, fim + 1)],
                      'lado_da_ponta_na_janela': [round(float(quad[k]['tip'][0]), 2) for k in range(ini, fim + 1)], 'frente_da_ponta_na_janela': [round(float(x), 2) for x in fr]}
        if 'corte_q' in c:
            kc = int(round((c['corte_q'] - a) / vel_ef))
            m.update({'chain_window': [m['active'][1], round((n - 1) / FPS, 6)], 'chains_to': c['encadeia'], 'chain_cut_frame': kc, 'chain_cut_s': round(kc / FPS, 6),
                      'chain_note': 'O botão vale dentro de chain_window. Apertado antes de chain_cut_s, o jogo corta para o attack_2 em chain_cut_s; depois, corta na hora. Em chain_cut_s o attack_1 já voltou à guarda (os pés estão a menos de 7 cm da pose inicial do attack_2), então a troca não desliza os pés.'})
        else:
            m.update({'chain_window': [], 'chains_to': None})
    if nome == 'hit':
        # o clipe não sai do lugar: a curva nula impede o recuo por código (que deslizaria os pés plantados)
        m['travel'] = 0.0; m['distance_m'] = 0.0; m['root_motion_track'] = 'root'
        m['root_motion'] = {'bone': 'root', 'axis_gltf': [0, 0, 1], 'curve_time_s_distance_m': [[0.0, 0.0], [round(dur, 6), 0.0]]}
    if 'impacto_q' in c:
        k = int(round((c['impacto_q'] - a) / vel_ef)); m['impact_frame'] = k; m['impact_s'] = round(k / FPS, 6)
    if c.get('frasco'):
        m['heal_at'] = round((c['cura_q'] - a) / vel_ef / FPS, 6)
        m['flask'] = {'mesh': F.name, 'bone': 'frasco',
                      'visibility': 'A malha está sempre no GLB. Fora deste clipe o osso fica em repouso (frasco no cinto). Neste clipe o osso acompanha a mão esquerda do primeiro ao último quadro; a ida do cinto à mão e a volta acontecem na mistura de entrada e de saída do jogo.',
                      'leaves_belt_s': 0.0, 'at_mouth_s': [round((q_ - a) / vel_ef / FPS, 6) for q_ in c['boca_q']], 'back_on_belt_s': round(dur, 6)}
    man['animations'][nome] = m; rel[nome] = r
    print('ASSADO', nome, json.dumps(r, ensure_ascii=False), flush=True)

man['recommended_blend_s'] = MISTURAS
man['locomotion_sync'] = {
    'phase_zero': 'left_foot_contact', 'walk_run': 'preserve normalized phase',
    'walk_idle_entry_phase': 0.95, 'run_idle_direct_entry_phase': 0.95,
    'stop_foot_ik': {'walk->idle': {'left': [5, 12, 0.1], 'right': [0, 6, 0.08]}, 'run->idle': {'left': [3, 7, 0.1], 'right': [0, 4, 0.09]},
                     'walk_guarda->idle': {'left': [5, 12, 0.1], 'right': [0, 6, 0.08]}},
    'blend_curve': 'linear',
}
if 'run_stop' in man['animations']:
    man['locomotion_sync']['run_stop_entry_phase'] = 0.0; man['locomotion_sync']['optional_brake'] = 'run_stop'
man['rig'] = {'esqueleto': 'Mixamo, 65 ossos, renomeados (rig-mixamo/scripts/heroi/nomes.py)', 'ossos_de_servico': ['capa_*_1..4 (12)', 'mao_d_arma', 'frasco'],
              'mao_direita_fechada_no_cabo': COM_PUNHO, 'clipes_com_punho_do_sword_and_shield': [k for k in PUNHO if k in ORDEM] if COM_PUNHO else [],
              'pega_corrigida_em': sorted(k for k in PEGA if k in ORDEM), 'pulso_direito_girado_em': sorted(k for k in PULSO if k in ORDEM),
              'run_start': 'ausente (clipe opcional no controlador)'}

# ---------- gravação ----------
A.animation_data.action = bpy.data.actions['idle']; A.animation_data.action_slot = bpy.data.actions['idle'].slots[0]
sc.frame_start = 0; sc.frame_end = 133; sc.frame_set(0)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(SAIDA / 'heroi-mixamo.blend'), copy=True)
for act in list(bpy.data.actions):
    if act.name.startswith('mx'): bpy.data.actions.remove(act)
A.animation_data.action = None
for pb in A.pose.bones: pb.matrix_basis = Matrix.Identity(4)
bpy.context.view_layer.update()
assert sorted(a.name for a in bpy.data.actions) == sorted(ORDEM), [a.name for a in bpy.data.actions]
bpy.ops.export_scene.gltf(filepath=str(SAIDA / 'heroi.glb'), export_format='GLB', export_animation_mode='ACTIONS', export_frame_range=False,
                          export_force_sampling=True, export_optimize_animation_size=True, export_anim_slide_to_zero=True, export_tangents=True,
                          export_image_format='AUTO', export_keep_originals=False)
(SAIDA / 'heroi_anims.json').write_text(json.dumps(man, indent=2, ensure_ascii=False) + '\n')
(SAIDA / 'assar.json').write_text(json.dumps(rel, indent=1, ensure_ascii=False))
print('PACOTE', SAIDA)
