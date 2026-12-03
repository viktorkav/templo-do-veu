"""Conferência de ponta a ponta: importa o heroi.glb final e, para cada animação, o FBX ORIGINAL do Mixamo de onde ela
saiu; compara, quadro a quadro, a posição de mundo das 65 juntas em relação à pelve (mais a altura e o desvio lateral
da pelve). Os quadros do fecho do laço (mistura) são relatados à parte.
Uso: blender -b -P 14_conferir_glb.py -- <pacote>"""
import bpy, sys, json, math
from pathlib import Path
R = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).parent))
from nomes import NOMES, PREFIXO
from conjunto import CONJUNTO, ORDEM
PAC = Path(sys.argv[sys.argv.index('--') + 1])
assar = json.loads((PAC / 'assar.json').read_text())
# nos clipes de mãos livres os dedos da mão direita ficam na pose de punho do Sword And Shield (regra da coordenação):
# essas 20 juntas saem da comparação e o desvio delas é relatado à parte
COM_PUNHO = set(json.loads((PAC / 'heroi_anims.json').read_text()).get('rig', {}).get('clipes_com_punho_do_sword_and_shield', []))
DEDOS_R = [m for m in NOMES if m.startswith('RightHand') and m != 'RightHand']
assert len(DEDOS_R) == 20
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = 30
bpy.ops.import_scene.gltf(filepath=str(PAC / 'heroi.glb'))
G = next(o for o in sc.objects if o.type == 'ARMATURE')
acoes = {a.name: a for a in bpy.data.actions}
res = {}
for nome in ORDEM:
    c = CONJUNTO[nome]; r = assar[nome]; a, b = r['trecho']; vel = r['velocidade']; n = r['quadros']; desloc = r.get('giro_do_laco_quadros', 0)
    before = set(sc.objects)
    bpy.ops.import_scene.fbx(filepath=str(R / 'rig-mixamo/fbx/heroi' / r['fonte']), use_anim=True)
    novos = [o for o in sc.objects if o not in before]; B = next(o for o in novos if o.type == 'ARMATURE'); src = B.animation_data.action
    f0 = round(src.frame_range[0])       # o importador de FBX põe o primeiro quadro em 1
    G.animation_data.action = acoes[nome]
    if acoes[nome].slots: G.animation_data.action_slot = acoes[nome].slots[0]
    mist = (r.get('fecho_do_laco') or {}).get('mistura') or {}
    M = mist.get('quadros_misturados', 0)
    erro = 0.0; erro_m = 0.0; pelve = 0.0; erro_frac = 0.0; n_frac = 0; n_int = 0; dedos = 0.0
    for k in range(n + 1):
        t = a + ((k * vel + desloc) % (b - a) if c.get('loop') else k * vel)
        # o GLB e o FBX são avaliados em quadros diferentes: primeiro um, depois o outro
        sc.frame_set(k); bpy.context.view_layer.update()
        g = {m: (G.matrix_world @ G.pose.bones[NOMES[m]].head).copy() for m in NOMES}
        tf = t + f0
        sc.frame_set(int(math.floor(tf)), subframe=tf - math.floor(tf)); bpy.context.view_layer.update()
        f = {m: (B.matrix_world @ B.pose.bones[PREFIXO + m].head).copy() for m in NOMES}
        if c.get('giro_z'):                                  # clipe girado inteiro em torno da vertical (alinhamento de raiz)
            from mathutils import Matrix as _M
            Rz_ = _M.Rotation(math.radians(c['giro_z']), 3, 'Z'); f = {m: Rz_ @ v for m, v in f.items()}
        juntas = [m for m in NOMES if not (nome in COM_PUNHO and m in DEDOS_R)]
        e = max(((g[m] - g['Hips']) - (f[m] - f['Hips'])).length for m in juntas)
        if nome in COM_PUNHO: dedos = max(dedos, max(((g[m] - g['Hips']) - (f[m] - f['Hips'])).length for m in DEDOS_R))
        pz = abs(g['Hips'].z - f['Hips'].z) if c['raiz'] == 'quadril2d' else max(abs(g['Hips'].z - f['Hips'].z), abs(g['Hips'].x - f['Hips'].x))
        if c.get('loop') and M and (t - a) > (b - a) - M: erro_m = max(erro_m, e, pz)
        elif abs(t - round(t)) > 1e-6: erro_frac = max(erro_frac, e, pz); n_frac += 1
        else: erro = max(erro, e); pelve = max(pelve, pz); n_int += 1
    for o in novos: bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.actions.remove(src)
    res[nome] = {'fbx': r['fonte'], 'quadros': n, 'juntas_comparadas': 45 if nome in COM_PUNHO else 65, 'dedos_da_mao_direita_no_punho_desvio_mm': round(dedos * 1000, 1), 'quadros_em_chave_do_clipe': n_int, 'quadros_entre_chaves': n_frac, 'desvio_entre_chaves_mm': round(erro_frac * 1000, 3), 'erro_max_juntas_mm': round(erro * 1000, 4), 'erro_max_pelve_mm': round(pelve * 1000, 4), 'desvio_nos_quadros_do_fecho_mm': round(erro_m * 1000, 3)}
    print('CONFERIDO', nome, json.dumps(res[nome], ensure_ascii=False), flush=True)
(PAC / 'conferencia_glb.json').write_text(json.dumps(res, indent=1, ensure_ascii=False))
