"""Folha de quadros de uma captura. Uso: python3 folha.py <pasta> <saida.jpg> <inicio> <passo> <n> [colunas] [largura] [recorte w:h:x:y]"""
import sys, subprocess
pasta, saida, ini, passo, n = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
col = int(sys.argv[6]) if len(sys.argv) > 6 else 6
w = int(sys.argv[7]) if len(sys.argv) > 7 else 640
rec = sys.argv[8] if len(sys.argv) > 8 else None
h = w * 9 // 16 if not rec else int(w * int(rec.split(':')[1]) / int(rec.split(':')[0]))
ins = sum((['-i', f'{pasta}/{ini + i * passo:04d}.jpg'] for i in range(n)), [])
f = ''.join(f'[{i}:v]{"crop=" + rec + "," if rec else ""}scale={w}:{h}[s{i}];' for i in range(n)) + ''.join(f'[s{i}]' for i in range(n))
f += f'xstack=inputs={n}:layout=' + '|'.join(f'{(i % col) * w}_{(i // col) * h}' for i in range(n)) + ':fill=black'
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *ins, '-filter_complex', f, '-q:v', '3', saida], check=True)
