"""Junta as soluções por clipe (pega/sol/*.json) em pega/correcao.json. Uso: python3 juntar_pega.py [clipes a incluir...]"""
import json, sys, glob
from pathlib import Path
D = Path(__file__).resolve().parents[3] / 'rig-mixamo/heroi/pega'
out = {}
for f in sorted(glob.glob(str(D / 'sol/*.json'))):
    for k, v in json.load(open(f)).items():
        if len(sys.argv) > 1 and k not in sys.argv[1:]: continue
        out[k] = v
(D / 'correcao.json').write_text(json.dumps(out))
for k, v in out.items(): print(k, 'inclinação', round(v['inclinacao_max_graus'], 1), 'giro', round(v['giro_max_graus'], 1), 'total', round(v['rotacao_total_max_graus'], 1), 'quadros', v['quadros_corrigidos'])
