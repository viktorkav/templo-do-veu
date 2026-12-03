# Como o templo foi construído

## Do pedido à cena

O pedido de 24 de novembro escolheu Elden Ring como referência de escala, física e combate. Na construção de 30 de novembro, o contrato fixou o que cada frente devia entregar para que o Godot conseguisse juntar tudo. Um exemplo é a soleira da arena. O Blender fornece sua posição em metros no arquivo de marcadores. Quando o herói cruza essa linha, o jogo manda o Guardião se erguer. Outra interface é a janela ativa de um ataque. O modelo carrega o gesto, o manifesto informa quando ele pode causar dano, e o código verifica alcance e contato nesse intervalo.

O GPT-6.2 Astra fez as referências visuais, a arquitetura em Blender e a primeira passagem de personagens e luz. O GPT-6.2 Sol operou o Tripo Studio, integrou os modelos abertos e escreveu o código do jogo. O Fable 5.2 coordenou a construção e assumiu o acabamento visual e as animações à tarde. O Victor decidiu a direção e avaliou o movimento jogando e assistindo às capturas.

O Tripo H3.5 Preview produziu o herói, o Guardião, as armas, o ídolo e as peças repetidas do templo. O herói bruto tinha 4.818.338 faces. A retopologia usada na integração chegou a 59.995 triângulos. O cenário combina peças instanciadas com a arquitetura criada por scripts de Blender. Oito peças de fundo vieram do TripoSG e aparecem em 45 posições. O céu usa mapas astronômicos da visualização Deep Star Maps 2020. [Créditos](CREDITOS-CEU.md)

## O contrato do construtor e o trabalho do crítico

O construtor recebia prioridades ordenadas, escala, orçamento de triângulos, nomes dos arquivos e das animações, duração e marcos do combate. Para avaliar cada entrega, um crítico independente recebia as imagens da rodada e as referências visuais. O contrato pedia seis poses fixas e quadros de um percurso repetível. Um problema evidente em um segundo era grave. Um detalhe perceptível com atenção era médio. Uma diferença visível só lado a lado era menor.

Cada devolução precisava apontar onde olhar. Na primeira avaliação do templo, a pedra lembrava argila e as nervuras do teto pareciam tubos. O construtor refez as camadas de rocha, os blocos dos pilares e o perfil das nervuras. Repetir os enquadramentos permitia verificar se a alteração resolvia o defeito. [Parecer do cenário](pareceres/cenario-rodada-04.md)

O movimento expôs o limite dessa avaliação. O crítico conseguia descrever o passo estranho, mas o diagnóstico veio quando o Victor questionou o esqueleto. O herói tinha 57 ossos e os clipes de referência usavam um corpo de 65 ossos com outra pose de repouso. Os personagens voltaram ao rig automático do Mixamo e os movimentos foram ajustados para cada corpo. A rodada do herói passou a zero graves. O parecer também registrou o frasco afastado do peito, a capa na morte e o giro do rolamento. O chefe teve sua própria revisão. [Parecer do herói](pareceres/heroi-animacoes-rig-mixamo-rodada-01.md) · [Parecer do chefe](pareceres/chefe-animacoes-rig-mixamo-rodada-02.md)

## Do Mac para a web

O contrato pediu 144 fps em 3840 × 2160 no M5 Max. Duas medições do percurso nativo, fora da tela, registraram 189,33 e 189,18 fps de média. Houve uma janela de cinco segundos a 118 fps. Esses números pertencem à versão Metal de 30 de novembro.

A edição de navegador usa o renderizador Compatibility, um quadro interno de 960 × 540 e texturas menores. A nave recebe luz indireta pré-calculada, iluminação direcional e a luz dos quatro braseiros mais próximos. Os avisos de impacto e de pouso aparecem no piso da arena. A câmera de exploração gira em torno do ombro do herói. Travar a mira entrega o enquadramento à câmera de duelo, que considera o herói, a coroa do chefe e os obstáculos. O mesmo combate aceita mouse, teclado e controle de Xbox.

## Verificação da edição pública

O teste de controles simula eventos de teclado, mouse, botões e eixos do controle. O jogo com os rigs finais passou por 73 verificações, incluindo travar no Guardião ajoelhado, liberar a mira em R3, atacar em RT, guardar em LT, morrer, recomeçar e vencer. A suíte rodou no Godot nativo e na exportação WebGL 2 em WebKit. O controle físico não participou do teste.

Uma instalação limpa com os personagens animados no Blender passou nas 65 verificações aplicáveis ao conjunto de clipes desses rigs. Na página pública verificamos também a entrada pelo menu, o HUD de jogo e a pausa. O pacote servido pelo site tem SHA-256 `93be0eb3857d3af77c77060e4eed29aa635cdcec9ab99e5eff1f80131a1170fc`.
