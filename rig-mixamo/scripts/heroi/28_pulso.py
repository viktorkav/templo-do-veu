"""Divide com o pulso direito a rotação da espada que passa do que um punho faz: lê a solução "larga" do corretor
(limite de 70°) e manda para `mao_r` o que excede BASE graus de inclinação, até MAX graus, em torno do mesmo eixo.
A pegada (`mao_d_arma`) é resolvida de novo depois, com limite de 40°, sobre o clipe já com o pulso girado.
Cotovelo e ombro não mudam. Saída: rig-mixamo/heroi/pega/pulso.json (quaternion por quadro, no eixo local da mão).
Uso: blender -b rig-mixamo/heroi/rig.blend -P 28_pulso.py -- <clipe> [...]"""
import bpy, sys, json, math, numpy as np
from pathlib import Path
from mathutils import Vector, Quaternion
sys.path.insert(0, str(Path(__file__).parent))
import espada
R = Path(__file__).resolve().parents[3]; D = R / 'rig-mixamo/heroi/pega'
BASE = 35.0
MAX = float(next((x.split('=')[1] for x in sys.argv if x.startswith('--max=')), 25.0))
Mo = espada.Modelo(); A = Mo.A
P = Mo.espada_local; parte = Mo.parte
eixo = P[parte == 0].mean(0) - P[parte == 2].mean(0); eixo /= np.linalg.norm(eixo)
E1 = np.cross(eixo, [1.0, 0, 0]); E1 /= np.linalg.norm(E1); E2 = np.cross(eixo, E1)           # os mesmos eixos do corretor
Rrel = np.array((A.data.bones['mao_r'].matrix_local.inverted() @ Mo.arma_rest).to_3x3())    # osso da arma -> osso da mão
out = json.loads((D / 'pulso.json').read_text()) if (D / 'pulso.json').exists() else {}
for clipe in [x for x in sys.argv[sys.argv.index('--') + 1:] if not x.startswith('--')]:
    par = np.array(json.loads((D / 'largo' / f'{clipe}.json').read_text())[clipe]['parametros_graus'])
    th = np.hypot(par[:, 0], par[:, 1]); w = np.clip(th - BASE, 0, MAX)
    for _ in range(3):
        e = np.r_[w[:1], w, w[-1:]]; w = 0.25 * e[:-2] + 0.5 * e[1:-1] + 0.25 * e[2:]
    quats = []
    for k in range(len(par)):
        if w[k] < 0.05 or th[k] < 1e-6: quats.append([1.0, 0, 0, 0]); continue
        a = Rrel @ ((par[k, 0] * E1 + par[k, 1] * E2) / th[k])
        q = Quaternion(Vector(a), math.radians(w[k]))
        if quats and sum(x * y for x, y in zip(quats[-1], q)) < 0: q.negate()
        quats.append([q.w, q.x, q.y, q.z])
    out[clipe] = {'quat_wxyz': quats, 'max_graus': float(w.max()), 'quadros': int((w > 0.25).sum()), 'variacao_max_graus_por_quadro': float(np.abs(np.diff(w)).max()), 'base_graus': BASE, 'limite_graus': MAX}
    print(f"PULSO {clipe}: máx {w.max():.1f}° em {int((w > 0.25).sum())} quadros, variação máx {np.abs(np.diff(w)).max():.1f}°/quadro")
(D / 'pulso.json').write_text(json.dumps(out))
