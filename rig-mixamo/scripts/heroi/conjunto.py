"""Conjunto de movimentos do herói: de qual clipe do Mixamo sai cada animação do jogo, com trecho e velocidade.

Só o que a ordem permite: cortar início e fim (`a`, `b`, em quadros do clipe original a 30 fps), girar o laço para
começar no contato do pé esquerdo (`fase`), separar o avanço do quadril para a raiz (`raiz`), velocidade até ±15%
(`vel`). Nenhuma pose é editada.

raiz:
  'nenhuma'  o quadril fica como veio (o clipe não sai do lugar ou volta ao ponto de partida);
  'linear'   laço de locomoção: o avanço médio sai do quadril e vira `speed` no manifesto (o jogo desloca a cápsula
             em velocidade constante); a oscilação do quadril em torno da média fica na pose;
  'quadril'  ação com deslocamento: o avanço do quadril, quadro a quadro, vira a curva `root_motion` do manifesto.
"""
CONJUNTO = {
    'idle':        dict(src='mx65', loop=True, raiz='nenhuma'),
    'walk':        dict(src='mx60', loop=True, raiz='linear', fase='contato_esquerdo'),
    'run':         dict(src='mx63', loop=True, raiz='linear', fase='contato_esquerdo'),
    'walk_guarda': dict(src='mx02', loop=True, raiz='linear', fase='contato_esquerdo'),
    'roll':        dict(src='mx23', a=3, b=38, vel=1.15, raiz='quadril', iframes_q=(10, 28)),
    'attack_1':    dict(src='mx07', a=6, b=44, vel=1.15, raiz='nenhuma', golpe=True, corte_q=42, encadeia='attack_2'),
    'attack_2':    dict(src='mx05', a=3, b=47, vel=1.15, raiz='nenhuma', golpe=True),
    'hit':         dict(src='mx12', raiz='nenhuma'),
    'death':       dict(src='mx14', a=0, b=112, vel=1.15, raiz='nenhuma', impacto_q=96),
    'drink':       dict(src='mx26', a=62, b=166, vel=1.15, raiz='nenhuma', frasco=True, cura_q=120, boca_q=(114, 140)),
    # clipe extra, ainda sem uso no controlador: a guarda parada do pacote Sword And Shield, como veio. É a pose de
    # onde saem e para onde voltam os golpes, o impacto, a morte e o walk_guarda (ver ESTADO-heroi.md, "código").
    'idle_guarda': dict(src='mx01', loop=True, raiz='nenhuma'),
    # passos de guarda para a mira travada (pacote Sword And Shield, como vieram): lateral esquerdo, lateral direito e recuo
    'guarda_esq':  dict(src='mx66', loop=True, raiz='linear', fase='contato_esquerdo'),
    'guarda_dir':  dict(src='mx67', loop=True, raiz='linear', fase='contato_esquerdo'),
    'guarda_re':   dict(src='mx68', loop=True, raiz='linear', fase='contato_esquerdo'),
    # parada da corrida: Fast Stop From Full Run inteiro; +12,5% para a velocidade de entrada casar com a do run
    'run_stop':    dict(src='mx75', vel=1.125, raiz='quadril'),
    # ---- clipes do confronto (30/11, terceira leva de FBX) ----
    # aparo: Blocking Outward, do quadro em que a lâmina está na orientação da guarda até a volta
    'parry':       dict(src='mx80', a=5, b=40, vel=1.15, raiz='nenhuma', marcas={'contact_s': 16},
                        extra={'contact_note': 'Instante de maior velocidade da lâmina no desvio para fora: ela cruza a frente do rosto na horizontal, da esquerda para a direita.'}),
    # aguentar um golpe na guarda: Block Reaction (braços e lâmina erguidos à frente do rosto, recuo de 14 cm e volta)
    'block_hit':   dict(src='mx81', a=0, b=32, vel=1.15, raiz='nenhuma', marcas={'impact_s': 3}),
    # queda de costas e levantar: par que casa na pose deitada (giro de +13° no levantar alinha o corpo no chão)
    'knockdown':   dict(src='mx82', a=0, b=58, vel=1.15, raiz='quadril2d', marcas={'ground_s': 31, 'settled_s': 50},
                        extra={'ends_lying': 'back', 'next': 'getup'}),
    'getup':       dict(src='mx85', a=76, b=196, vel=1.15, raiz='quadril2d', giro_z=13.0, marcas={'upright_s': 170, 'actionable_s': 185},
                        extra={'starts_lying': 'back'}),
    # ajoelhar depois da vitória: termina numa pose que fica parada
    'kneel':       dict(src='mx86', a=8, b=83, vel=1.15, raiz='nenhuma', marcas={'settled_s': 64}, extra={'hold_last_frame': True}),
    # ---- golpes do confronto (30/11, 21h30): variedade e golpe de fim ----
    # golpe que sobe: Thrust And Slash With Blade (estocada, corte de lado e corte ascendente, o único de pé em que a lâmina passa da cabeça)
    'attack_alto':  dict(src='mx88', a=3, b=82, vel=1.15, raiz='quadril', ida_e_volta=True, golpe=True, busca_q=(39, 52),
                         batidas={'thrust': (14, 27), 'side_slash': (28, 39), 'rising_cut': (39, 52)}),
    # golpe saltando: Sword And Shield Jump Attack inteiro (parte da pose da corrida do pacote, termina na guarda)
    'attack_salto': dict(src='mx10', a=0, b=70, vel=1.15, raiz='quadril', golpe=True, salto=True),
    # golpe carregado: Sword And Shield Power Slash inteiro (salto curto e corte de cima a baixo até o chão)
    'attack_forte': dict(src='mx06', a=0, b=73, vel=1.15, raiz='quadril', golpe=True),
    # estocada: Upward Weapon Thrust (passo à frente, ponta na altura da cabeça, volta ao lugar)
    'estocada':     dict(src='mx87', a=3, b=62, vel=1.15, raiz='quadril', ida_e_volta=True, golpe=True),
}
ORDEM = ['idle', 'walk', 'run', 'run_stop', 'roll', 'attack_1', 'attack_2', 'hit', 'death', 'drink', 'walk_guarda', 'idle_guarda', 'guarda_esq', 'guarda_dir', 'guarda_re',
         'parry', 'block_hit', 'knockdown', 'getup', 'kneel', 'attack_alto', 'attack_salto', 'attack_forte', 'estocada']
# Regra desde 30/11 15h53 (coordenação): nos clipes de mãos livres do Mixamo, os dedos da mão direita ficam na pose de
# punho fechado do "Sword And Shield Idle" (quadro 0). É pegada de adereço, não edição de movimento.
PUNHO = ['idle', 'walk', 'roll', 'drink', 'run_stop', 'parry', 'block_hit', 'knockdown', 'getup', 'kneel', 'attack_alto', 'estocada']
MISTURAS = {
    'idle->walk': 0.2, 'walk->idle': 0.4, 'idle->run': 0.233333, 'run->idle': 0.233333, 'walk->run': 0.2, 'run->walk': 0.2,
    'idle->attack_1': 0.166667, 'attack_1->attack_2': 0.133333, 'attack_1->idle': 0.25, 'attack_2->idle': 0.25,
    'idle->roll': 0.1, 'roll->idle': 0.2, 'hit->idle': 0.2, 'idle->drink': 0.2, 'drink->idle': 0.25,
    'run->run_stop': 0.166667, 'run_stop->idle': 0.3,
    # clipes do confronto, a partir de e de volta para idle_guarda (o controlador tira o sufixo "_guarda" e consulta "idle")
    'idle->parry': 0.1, 'parry->idle': 0.2, 'idle->block_hit': 0.1, 'block_hit->idle': 0.2,
    'idle->knockdown': 0.1, 'hit->knockdown': 0.1, 'knockdown->getup': 0.3, 'getup->idle': 0.3, 'idle->kneel': 0.3,
    # golpes do confronto
    'idle->attack_alto': 0.15, 'attack_alto->idle': 0.2, 'idle->estocada': 0.15, 'estocada->idle': 0.2,
    'idle->attack_forte': 0.133333, 'attack_forte->idle': 0.2, 'idle->attack_salto': 0.2, 'run->attack_salto': 0.133333, 'walk->attack_salto': 0.2, 'attack_salto->idle': 0.15,
    'action_default': 0.133,
}
# passos de guarda: chaves na forma que o controlador consulta (ele tira o sufixo "_guarda" de idle_guarda e walk_guarda)
for _g in ('guarda_esq', 'guarda_dir', 'guarda_re'):
    MISTURAS.update({f'idle->{_g}': 0.2, f'{_g}->idle': 0.3, f'walk->{_g}': 0.2, f'{_g}->walk': 0.2})
    for _h in ('guarda_esq', 'guarda_dir', 'guarda_re'):
        if _h != _g: MISTURAS[f'{_g}->{_h}'] = 0.25
