"""Tabela antes × depois da espada contra corpo, capa e piso (clipes e passagens do jogo) em Markdown.
Uso: python3 27_tabela_pega.py  -> rig-mixamo/prova/heroi/pega-tabela.md"""
import json
from pathlib import Path
R = Path(__file__).resolve().parents[3]; D = R / 'rig-mixamo/heroi/pega'
a = json.loads((D / 'antes/medida.json').read_text()); b = json.loads((D / 'depois/medida.json').read_text())
ja = json.loads((D / 'antes/jogo.json').read_text()); jb = json.loads((D / 'depois/jogo.json').read_text())
cor = json.loads((D / 'correcao.json').read_text())
man = json.loads((R / 'rig-mixamo/entrega/heroi/heroi_anims.json').read_text())['animations']
def cm(x): return f'{x * 100:.1f}'.replace('.', ',')
def cel(v, parte):
    p = v[parte]
    corpo = f"{p['quadros_no_corpo']} q · {cm(p['prof_max_m'])} cm" if p['quadros_no_corpo'] else '0'
    piso = f"{p['quadros_no_piso']} q · {cm(p['piso_max_m'])} cm" if p['quadros_no_piso'] else '0'
    return corpo, piso
L = ['# Espada do herói contra corpo, capa e piso · antes × depois', '',
     'Antes = `heroi.glb` 6522ff49… (instalado às 16h08). Depois = pacote instalado às 17h14. Medida exata: triângulos da espada (lâmina, guarda, pomo; o cabo fica na mão) contra triângulos da malha deformada do corpo, sem a capa e sem a mão direita; profundidade = maior distância à superfície entre os vértices da espada que estão dentro do corpo; piso em z = 0. "q" = quadros a 30 fps.', '',
     '## Por clipe', '',
     '| Clipe | Quadros | Lâmina no corpo (antes → depois) | Lâmina no piso | Guarda no corpo | Guarda no piso | Pomo no corpo | Pomo no piso | Rotação máx. da pegada |', '|---|---|---|---|---|---|---|---|---|']
for k in man:
    A_, B_ = a[k], b[k]
    cols = []
    for parte in ('lamina', 'guarda', 'pomo'):
        (ca, pa), (cb, pb) = cel(A_, parte), cel(B_, parte)
        cols += [f'{ca} → {cb}' if (ca, cb) != ('0', '0') else '0', f'{pa} → {pb}' if (pa, pb) != ('0', '0') else '0']
    g = man[k].get('grip_correction')
    rot = f"{str(g['max_total_deg']).replace('.', ',')}° ({g['frames']} q)" if g else '—'
    L.append(f"| `{k}` | {A_['quadros']} | " + ' | '.join(cols) + f' | {rot} |')
tl = lambda m: (sum(m[k]['lamina']['quadros_no_corpo'] for k in m), sum(m[k]['lamina']['quadros_no_piso'] for k in m))
L += ['', f"Total de quadros com a **lâmina** dentro do corpo: {tl(a)[0]} → {tl(b)[0]}; dentro do piso: {tl(a)[1]} → {tl(b)[1]}.", '',
      '## Nas passagens que o jogo faz', '',
      f"Captura do próprio jogo ({ja['quadros']} quadros a 30 fps: andar, correr, parar, golpes, encadeamento, rolamentos, mira travada com passos e rolamentos, impacto, poção e morte), com as poses dos 79 ossos lidas depois das molas da capa e reproduzidas na malha.", '',
      '| Parte | No corpo (antes → depois) | No piso | Na capa (molas do jogo) |', '|---|---|---|---|']
for parte, nm in (('lamina', 'Lâmina'), ('guarda', 'Guarda'), ('pomo', 'Pomo')):
    L.append(f"| {nm} | {ja['total'][parte]['corpo']} → {jb['total'][parte]['corpo']} q | {ja['total'][parte]['piso']} → {jb['total'][parte]['piso']} q | {ja['total'][parte]['capa']} → {jb['total'][parte]['capa']} q |")
L += ['', '## Correção por clipe', '', '| Clipe | Inclinação máx. | Giro no próprio eixo máx. | Rotação total máx. | Variação máx. por quadro | Começa na base | Termina na base |', '|---|---|---|---|---|---|---|']
for k, v in cor.items():
    L.append(f"| `{k}` | {v['inclinacao_max_graus']:.1f}° | {v['giro_max_graus']:.1f}° | {v['rotacao_total_max_graus']:.1f}° | {v['variacao_max_graus_por_quadro']:.1f}° | {'não' if v['inicio_fora_da_base'] else 'sim'} | {'não' if v['fim_fora_da_base'] else 'sim'} |".replace('.', ','))
(R / 'rig-mixamo/prova/heroi/pega-tabela.md').write_text('\n'.join(L) + '\n')
print('\n'.join(L))
