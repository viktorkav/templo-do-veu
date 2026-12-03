"""Ponta da espada mais baixa no andar: quando o braço vai à frente e a lâmina sobe acima da elevação do parado
(−12°), a pegada deixa a ponta cair (até MAX graus), em torno do eixo horizontal perpendicular à lâmina. Onde a lâmina
já aponta para baixo, nada muda. O movimento do corpo não muda.
Uso: blender -b <pacote sem correção>/heroi-mixamo.blend -P 24_andar_ponta.py -- <saida.json> [max] [clipe]"""
import bpy, sys, json, math, numpy as np
from pathlib import Path
from mathutils import Vector, Matrix
sys.path.insert(0, str(Path(__file__).parent))
import cena, espada
args = sys.argv[sys.argv.index('--') + 1:]
saida = Path(args[0]); MAX = float(args[1]) if len(args) > 1 else 25.0; nome = args[2] if len(args) > 2 else 'walk'
REF, GANHO = -12.0, 0.85
sc = bpy.context.scene; Mo = espada.Modelo(); A = Mo.A
BASE = Vector((-0.725, -0.089, 0.971)); TIP = Vector((-1.4388, -0.1301, 1.3628))
Sw0 = Mo.S.matrix_world.copy()               # espada em repouso (Modelo deixa o esqueleto em repouso)
dl = np.array(Mo.arma_rest.inverted().to_3x3() @ (Sw0.to_3x3() @ (TIP - BASE))); dl /= np.linalg.norm(dl)   # direção da lâmina no osso
act = cena.acao(A, nome); n = int(round(act.frame_range[1]))
elev = []; Bs = []
for k in range(n + 1):
    sc.frame_set(k); bpy.context.view_layer.update()
    B = Mo.arma_pose()[:3, :3]; d = B @ dl; Bs.append(B); elev.append(math.degrees(math.asin(d[2])))
elev = np.array(elev)
delta = MAX * np.tanh(GANHO * np.maximum(0, elev - REF) / MAX)
# laço: suavização circular (o quadro n é o quadro 0)
x = delta[:-1].copy()
for _ in range(2): x = 0.25 * np.roll(x, 1) + 0.5 * x + 0.25 * np.roll(x, -1)
delta = np.r_[x, x[0]]
quats = []; par = []
for k in range(n + 1):
    d = Bs[k] @ dl; a = np.cross(d, [0, 0, 1.0]); a /= np.linalg.norm(a)
    Rw = espada.rot_de_vetor(-math.radians(delta[k]) * a)             # no mundo: baixa a ponta
    Rl = Bs[k].T @ Rw @ Bs[k]
    q = Matrix(Rl.tolist()).to_quaternion()
    if quats and sum(x_ * y_ for x_, y_ in zip(quats[-1], q)) < 0: q.negate()
    quats.append([q.w, q.x, q.y, q.z]); par.append([float(delta[k]), 0.0, 0.0])
depois = elev - delta
res = {nome: {'quadros': n + 1, 'quat_wxyz': quats, 'parametros_graus': par, 'inclinacao_max_graus': float(delta.max()), 'giro_max_graus': 0.0,
              'rotacao_total_max_graus': float(delta.max()), 'variacao_max_graus_por_quadro': float(np.abs(np.diff(delta)).max()),
              'quadros_corrigidos': int((delta > 0.25).sum()), 'quadros_com_problema_antes': 0, 'inicio_fora_da_base': bool(delta[0] > 0.25), 'fim_fora_da_base': bool(delta[-1] > 0.25),
              'tipo': 'ponta mais baixa no andar (pedido do parecer do crítico)', 'elevacao_da_lamina_graus': {'antes': [float(elev.min()), float(elev.max())], 'depois': [float(depois.min()), float(depois.max())], 'media_antes': float(elev[:-1].mean()), 'media_depois': float(depois[:-1].mean())},
              'limite_graus': MAX, 'limite_giro_graus': 0.0, 'quadros_presos_na_suavizacao': 0, 'quadros_que_ainda_cruzam_na_conferencia_exata': [], 'quadros_deixados_como_estao': []}}
saida.write_text(json.dumps(res))
print(f"PONTA {nome} máx {delta.max():.1f}° variação máx {np.abs(np.diff(delta)).max():.1f}°/quadro | elevação antes {elev.min():.0f}..{elev.max():.0f} (média {elev[:-1].mean():.0f}) depois {depois.min():.0f}..{depois.max():.0f} (média {depois[:-1].mean():.0f})")
