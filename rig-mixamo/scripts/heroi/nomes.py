"""Tabela de nomes: osso do Mixamo (sem o prefixo `mixamorig:`) -> nome usado pelo jogo.
Os nomes à direita que o GDScript procura hoje no herói: pelve, coluna_2, cabeca, mao_l/r, canela_l/r, pe_l/r,
ponta_pe_l/r, mao_d_arma, capa_* (prefixo) e frasco (pelo manifesto). Os ossos de ponta do Mixamo (HeadTop_End,
*Toe_End, dedo 4) não podem conter `pe_`, `foot` nem `ankle`: `actor_visual.bind_feet` fica com o último osso que
casa com esses trechos."""
PREFIXO = 'mixamorig:'
NOMES = {
    'Hips': 'pelve', 'Spine': 'coluna_1', 'Spine1': 'coluna_2', 'Spine2': 'coluna_3',
    'Neck': 'pescoco', 'Head': 'cabeca', 'HeadTop_End': 'cabeca_fim',
}
_DEDOS = {'Thumb': 'polegar', 'Index': 'indicador', 'Middle': 'medio', 'Ring': 'anelar', 'Pinky': 'minimo'}
for _lado, _s in (('Left', 'l'), ('Right', 'r')):
    NOMES[f'{_lado}Shoulder'] = f'clavicula_{_s}'
    NOMES[f'{_lado}Arm'] = f'braco_{_s}'
    NOMES[f'{_lado}ForeArm'] = f'antebraco_{_s}'
    NOMES[f'{_lado}Hand'] = f'mao_{_s}'
    for _d, _n in _DEDOS.items():
        for _k in (1, 2, 3, 4):
            NOMES[f'{_lado}Hand{_d}{_k}'] = f'{_n}_{_k}_{_s}'
    NOMES[f'{_lado}UpLeg'] = f'coxa_{_s}'
    NOMES[f'{_lado}Leg'] = f'canela_{_s}'
    NOMES[f'{_lado}Foot'] = f'pe_{_s}'
    NOMES[f'{_lado}ToeBase'] = f'ponta_pe_{_s}'
    NOMES[f'{_lado}Toe_End'] = f'biqueira_fim_{_s}'
assert len(NOMES) == 65 and len(set(NOMES.values())) == 65
INVERSO = {v: k for k, v in NOMES.items()}
