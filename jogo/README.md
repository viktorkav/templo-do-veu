# Templo do Véu

Recorte de souls-like 3D. Godot 4.7.2, Forward+ e Metal. A janela recebe a imagem de um SubViewport de 3840×2160. O argumento `--res=LxA`, depois de `--`, muda a resolução interna. `--caixa-cinza` força os provisórios para repetir a medição de referência com os assets finais instalados.

```sh
/opt/homebrew/bin/godot --path .
/opt/homebrew/bin/godot --path . -- --teste-controles
/opt/homebrew/bin/godot --path . -- --percurso
/opt/homebrew/bin/godot --path . -- --poses
/opt/homebrew/bin/godot --path . -- --quadros-percurso
```

O percurso usa 3.600 passos de física e a medição grava 60 s de tempo real em `../medicao`. A medição renderiza o SubViewport fora da tela e mede a cena sem a apresentação da janela. A captura liga cada passo de 1/60 s a um render e salva os PNGs em `../critico/rodada-atual`. As rajadas começam no impacto de cada ataque. O relatório de percurso inclui os eventos do combate e uma linha por quadro com as colunas declaradas em `columns`. Quando o driver Metal devolve zero na consulta de GPU, a medição compila uma sonda com as Command Line Tools da Apple e usa os tempos dos command buffers na fila gráfica do quadro. O relatório identifica a fonte e a cobertura.

A cena carrega os GLBs e JSONs nos caminhos do contrato ao iniciar. O terreno provisório e os rigs entram quando faltam os GLBs correspondentes. `world/` carrega cenário, marcadores e coloca props. Os modelos opcionais `espada_heroi.glb` e `espada_chefe.glb` em `assets/props/` usam o osso da mão direita ou a mão provisória. `combat/` controla as ações e lê os tempos dos golpes. `render/` concentra ambiente, materiais, animação visual e HUD. O sinal `audio_cue(event, where)` em `templo.gd` permite conectar áudio aos eventos de combate.

## Dados da integração

As posições em JSON são coordenadas Godot em metros. `marcadores.json` aceita `spawn`, `soleira`, `centro_arena` e `pose_inicial_chefe`. Para pose inicial com rotação, use `{"position":[0,0,-8],"yaw_deg":180}`. `fogos` e `luzes` recebem objetos com posição e raio. `poses_critico` recebe câmera, alvo e pose de personagem por quadro. `percurso` pode definir `waypoints` ou uma faixa de `commands` com `start`, `end`, `move`, `look`, `sprint`, `roll` e `attack`. `props` recebe instâncias com `asset`, posição, rotação e escala.

Os arquivos de movimentos podem trazer os nomes das animações na raiz ou em `animations`. `duration`, `anticipation`, `active: [início,fim]` e `recovery` usam segundos. `reach` usa metros e `shape` pode ser `line`, `arc` ou `shockwave`. `root_motion` identifica o osso ou o caminho do track quando o clipe traz deslocamento.

## Locomoção do herói

No controle, meio curso do analógico esquerdo anda. O direcional digital e o analógico em curso cheio correm. No teclado, WASD anda e Shift + WASD corre. A corrida usa a velocidade do ciclo importado, com impulso na saída da guarda e frenagem ao soltar o direcional. Com a mira travada, o andar usa a guarda de combate e mantém o herói voltado para o chefe, inclusive ao andar de lado ou recuar.

O manifesto do herói define velocidades, fases de contato, misturas, curvas de raiz e a janela do combo. O comando abaixo captura a sequência com a câmera do jogo e grava os quadros e o índice em `../critico/heroi-no-jogo/`.

```sh
godot --path . --fixed-fps 60 --script res://tools/hero_capture.gd -- --res=1280x720
```

## Edição de 3 de dezembro

A câmera livre orbita o ombro do herói e recolhe o braço ao encontrar uma parede. Q, o clique da roda ou R3 travam e soltam o Guardião, inclusive ainda ajoelhado. No controle Xbox, RB e RT atacam, LB e LT mantêm a guarda.

[Jogar a edição WebGL](https://viktorkav.com.br/apoio/templo-do-veu/) · [Código, modelos e processo](https://github.com/viktorkav/templo-do-veu)
