"""Estações da via processional. Uma tabela só para os encaixes (encaixes.build), os soclos
(tribunas.dress_plinths), a colisão (arquitetura.collision) e os assentos (pecas.support_shell).

A via não se repete: espaçamento irregular, os dois lados diferentes, dois pares de adoradores,
o santuário do construtor à direita, urnas só à esquerda e nenhuma peça alta entre y = −34 e a
arena (a câmera do início da luta passa por ali). As contagens por tipo de peça são as da
4ª passada: o jogo recebe os mesmos 136 encaixes com as mesmas chaves.
"""

# lado → [(x, y, estátua, yaw, escala, elevação do soclo)]
TRIBUNAS = {
    -1: [
        (-5.0, -85.5, "adorador_a", 1.12, 1.00, 0.0),
        (-5.2, -73.0, "adorador_b", 0.95, 1.05, 0.0),
        (-6.9, -70.4, "adorador_a", 1.46, 0.94, -0.22),
        (-5.0, -52.5, "adorador_b", 1.12, 1.10, 0.0),
        (-4.9, -38.6, "adorador_a", 0.86, 1.00, 0.0),
    ],
    1: [
        (5.0, -80.0, "adorador_a", -1.12, 1.00, 0.0),
        (5.0, -68.0, "adorador_b", -1.12, 1.05, 0.0),  # a pose 3 do crítico olha para este
        (5.7, -60.2, "adorador_a", -1.30, 1.00, 0.0),
        (7.5, -58.1, "adorador_b", -0.80, 0.92, -0.20),
        (5.4, -41.0, "estatua_construtor", -1.35, 1.10, 0.50),  # santuário, soclo mais alto
    ],
}
SANTUARIO = TRIBUNAS[1][4]

# (x, y, yaw, tamanho)
BRASEIROS = [
    (-3.48, -89.5, 0.00, 1.00),
    (-3.48, -78.5, 0.38, 0.88),
    (-3.48, -66.0, 0.76, 1.06),
    (-3.48, -55.5, 1.14, 0.90),
    (-3.48, -44.5, 1.52, 1.00),
    (3.48, -86.5, 0.21, 0.92),
    (3.48, -74.0, 0.61, 1.04),
    (3.48, -63.5, 1.03, 0.88),
    (3.48, -49.5, 1.37, 1.00),
    (3.48, -35.2, 1.75, 0.90),
]

# (x, y, yaw, escala)
ESTANDARTES = [
    (-3.94, -82.0, -0.33, 1.00),
    (-3.94, -61.5, -0.21, 0.90),
    (3.94, -77.0, 0.33, 0.94),
    (4.05, -44.2, 0.52, 1.08),  # os dois do santuário, de alturas diferentes (04 e 06)
    # PECA_estandarte_05: o jogo (world/stage.gd) deita esta peça ao longo do meio-fio, de face
    # para cima, caída na direção da arena. Precisa de 5,5 m livres depois dela.
    (3.94, -58.0, 0.40, 1.00),
    (4.20, -37.9, 0.18, 0.80),
]

# Velas e urnas: (x, y, cota do apoio, yaw, escala, apoio). Apoios: "prateleira" (laje em balanço
# junto a um soclo), "degrau" (bloco que sai da água) e "chao" (laje baixa sobre o pavimento).
def _prateleira(tribuna, lado_de_fora=False):
    x, y = tribuna[0], tribuna[1]
    s = 1 if x > 0 else -1
    if lado_de_fora:
        return (x + s * 1.48, y - 1.16)
    return (x - s * 1.02, y - 1.58)


VELAS = [
    (*_prateleira(TRIBUNAS[-1][0]), 0.47, 0.00, 1.0, "prateleira"),
    (*_prateleira(TRIBUNAS[-1][1]), 0.47, 0.54, 1.0, "prateleira"),
    (*_prateleira(TRIBUNAS[-1][3]), 0.47, 1.62, 1.0, "prateleira"),
    (*_prateleira(TRIBUNAS[1][0]), 0.47, 0.00, 1.0, "prateleira"),
    (*_prateleira(TRIBUNAS[1][1]), 0.47, 0.54, 1.0, "prateleira"),
    # Santuário: quatro aglomerados em degraus de alturas diferentes.
    (3.35, -41.0, 0.075, 2.10, 1.05, "chao"),
    (4.55, -42.75, 0.66, 0.70, 0.95, "degrau"),
    (4.42, -39.45, 0.52, 3.90, 1.10, "degrau"),
    (6.55, -42.55, 0.92, 5.10, 0.85, "degrau"),
    # Zona livre antes da arena: só peças baixas.
    (-4.55, -29.6, 0.36, 1.30, 1.15, "degrau"),
]
URNAS = [
    (*_prateleira(TRIBUNAS[-1][0], True), 0.47, -0.0, 0.68, "prateleira"),
    (*_prateleira(TRIBUNAS[-1][1], True), 0.47, -1.0, 0.62, "prateleira"),
    (*_prateleira(TRIBUNAS[-1][3], True), 0.47, -2.0, 0.74, "prateleira"),
    (-7.05, -55.0, 0.30, 0.90, 0.60, "degrau"),
    (-3.42, -63.6, 0.075, 2.40, 0.66, "chao"),
    (-5.05, -27.3, 0.28, 4.00, 0.72, "degrau"),
]

# Malha estática, sem encaixe: o marcador do jogo só aceita yaw.
BRASEIRO_TOMBADO = (4.75, -71.4)
MASTRO_QUEBRADO = (-3.94, -48.4)
