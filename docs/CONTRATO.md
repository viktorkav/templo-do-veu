# Contrato do recorte · souls-like do vídeo da Tripo (versão Godot, 30/11/2026)

Fonte única para todos os agentes do projeto. Raiz: `~/dev/roteiros/tripo-jogo-agentes/` (abaixo, `R/`).
Pedido do Victor em 30/11/2026: um recorte de souls-like 3D que, à primeira vista, pareça um jogo AAA.
Régua visual: Elden Ring (capturas em `R/referencia/jogo/` valem só como patamar de imagem: luz, materiais,
densidade de detalhe, escala, pós-processamento). O jogo é original: nenhum personagem, lugar, nome,
interface ou logotipo de jogo existente.

## Prioridades (nesta ordem, quando conflitarem)

1. Qualidade visual (patamar Elden Ring, grandiosidade FromSoftware no chefe e no cenário)
2. Desempenho: 3840×2160 com média ≥ 144 fps no Mac Studio M5 Max (40 núcleos de GPU, 48 GB), Godot 4.7.2, Metal
3. Combate que se lê e pesa (stamina, rolamento com i-frames, hit-stop de 55 ms, mira travada)
4. Tamanho da entrega

## O lugar

Um templo subterrâneo de adoração a um deus ancestral, grandioso, com um teto que mostra uma galáxia / nebulosa.

- **Descida (início):** escadaria estreita e escura talhada na rocha, teto baixo. O jogador nasce aqui. Ao fim dela
  o espaço abre de uma vez (o momento "uau": do aperto para a escala).
- **Grande nave:** caverna-templo colossal, ~80 m de largura × ~170 m de comprimento × ~70 m de altura. Uma via
  processional de pedra (8 m de largura, ~70 m) atravessa um espelho d'água negro e raso. Dos dois lados, fileiras de
  pilares colossais (Ø 5 m, 45 m de altura) talhados na própria rocha, com relevos. Ao longo da via: estátuas de
  adoradores ajoelhados, braseiros acesos, oferendas, estandartes, correntes com incensários.
- **Arena:** plataforma circular de Ø 46 m diante do ídolo, piso de lajes com juntas largas (a pancada do chefe
  racha em linha pelas juntas), degrau baixo na borda, braseiros no perímetro. Livre de obstáculos no miolo de Ø 34 m.
- **O ídolo:** estátua colossal (40–45 m) do deus ancestral no fundo da nave, sentada, talhada na rocha, de mãos
  erguidas em concha para o teto. Não é humana por inteiro: rosto velado/sem olhos, coroa-auréola de pedra, vários
  braços ou asas fundidas à parede. Desgaste de milênios, cera derretida, raízes minerais.
- **O teto:** a abóbada de rocha se abre em nervuras de pedra (como costelas) e, entre elas, não há céu: há uma
  nebulosa / galáxia viva (violeta, azul-petróleo, magenta e ouro no núcleo), que é a principal fonte de luz fria da
  cena. Raios de luz descem pela névoa até a arena. A luz quente vem só do fogo (braseiros, velas).
- **Leitura de cor:** frio cósmico (teto, névoa, água) × quente de fogo (via, arena). Pedra escura, bronze com
  azinhavre, ouro velho gasto. Nada saturado fora do teto e do fogo.

## O chefe

O Guardião: 12 m de altura quando ereto, de basalto e bronze com azinhavre, espada de 6 m com a palavra **VEDA**
gravada na lâmina. Começa ajoelhado diante do ídolo, de costas para o jogador ou de perfil, com a ponta da espada
no piso; ergue-se quando o jogador pisa na arena. Design alvo: silhueta de chefe FromSoftware (proporção alongada,
cabeça pequena em relação ao corpo, 9 a 10 cabeças de altura; assimetria; panos rituais rasgados; coroa/chifres;
detalhe arquitetônico de arcadas no peito e ombreiras, repetindo o templo). Nada atarracado, nada "cartoon".

| Fase e ataque | Sinal | Resposta |
|---|---|---|
| 1 e 2 · Pancada | a mão livre fecha e sobe; o punho desce e racha o piso em linha | sair de lado; 2 golpes na perna |
| 1 e 2 · Varrida | a ponta raspa a laje, o pé da frente gira, a espada cruza a arena à altura da cintura | rolar ao encontro do fio; 1 golpe |
| 2 · Salto | as pernas comprimem; a sombra fecha sobre a posição do jogador na decolagem | sair do ponto de queda; ele cai de joelho |

A 50% de vida: firma a espada no piso, a nebulosa pulsa, fase 2 (mantém os dois gestos e ganha o salto).

## O herói

Cavaleiro de 1,80 m, armadura escurecida, gola de pele, capa. Modelo do Tripo H3.5 Preview (25/11), aprovado pela marca.
Espada de uma mão de 1,05 m (modelo à parte). Câmera atrás do ombro direito.

Regras do combate: stamina 100; ataque custa 24, rolamento 28; recuperação começa 0,6 s depois da última ação, a
30/s; i-frames no meio do rolamento; hit-stop de 55 ms no acerto confirmado; mira travada; vida do herói com
poção (3 usos); morte devolve à entrada da arena.

## Coordenadas e unidades

- Metros. No Blender: Z para cima, origem (0,0,0) no centro da arena, no nível do piso. O jogador vem de **−Y**
  (escadaria em Y ≈ −125) e o ídolo fica em **+Y** (Y ≈ +55). Personagens olham para −Y no arquivo (frente padrão do Blender).
- No Godot (glTF, Y para cima): −Y do Blender vira +Z. Entrada em z ≈ +125, ídolo em z ≈ −55.

## Arquivos de entrega (caminhos fixos)

| Arquivo | Dono | Conteúdo |
|---|---|---|
| `R/blender/cenario/templo.blend` | cenário | a cena inteira, organizada em coleções |
| `R/jogo/assets/cenario/templo.glb` | cenário | arquitetura estática; colisão em malhas simples com sufixo `-colonly` |
| `R/jogo/assets/cenario/marcadores.json` | cenário | posições (coordenadas Godot) de: spawn, soleira da arena, centro da arena, pose inicial do chefe, cada braseiro/fogo (com raio), cada luz sugerida, 6 poses de câmera do crítico, percurso de 60 s |
| `R/jogo/assets/props/<nome>.glb` | props | cada peça da Tripo já leve, com LOD e material PBR |
| `R/jogo/assets/personagens/heroi.glb` | personagens | malha leve + esqueleto + animações |
| `R/jogo/assets/personagens/chefe.glb` | personagens | idem, com a espada como malha separada presa ao osso da mão |
| `R/jogo/assets/personagens/<nome>_anims.json` | personagens | por animação: duração, loop, e nos ataques os tempos (s) de antecipação, janela ativa (início, fim), recuperação, e o alcance/forma do golpe |
| `R/tripo/brutos/v2/` | operador Tripo | downloads originais da Tripo (não editar) |
| `R/tripo/referencias/v2/` | arte | imagens de referência e fichas de cada peça |
| `R/tripo/LOG-v2.md` | operador Tripo | registro com hora (UTC, do `date`), créditos antes e depois, tentativas |
| `R/PROCESSO.md` | todos | diário do processo: uma linha por fato que pode virar fala do vídeo (o que deu errado de primeira, números, horas, quem fez o quê). Hora sempre do `date`. |

Nomes de animação. Herói: `idle`, `walk`, `run`, `roll`, `attack_1`, `attack_2`, `hit`, `death`, `drink`.
Chefe: `kneel_idle`, `rise`, `idle`, `walk`, `turn_l`, `turn_r`, `slam`, `sweep`, `leap`, `stagger`, `phase2`, `death`.
Animações no lugar (in-place), com a velocidade de deslocamento prevista no `_anims.json`; `roll`, `leap` e os
ataques podem trazer root motion no osso raiz, declarado no json.

## Orçamento de desempenho (para fechar 6,9 ms de GPU em 4K)

- Triângulos visíveis por quadro ≤ 3 milhões; draw calls ≤ 900 (peças repetidas viram instâncias).
- Herói ≤ 80 mil triângulos; chefe ≤ 180 mil; ídolo ≤ 350 mil; peça comum ≤ 15 mil (com LOD); peça-herói ≤ 60 mil.
- Texturas: personagens 4K (albedo, normal, ORM); peças 2K; pedra da arquitetura em materiais ladrilháveis 2K/4K + máscaras.
- Luz: quase tudo assado (lightmap); no máximo 3 luzes dinâmicas com sombra na tela. Névoa volumétrica ligada.
- Todo objeto estático precisa de UV2 sem sobreposição para lightmap.

## Verificação (mesmo processo do Circuito do Uno)

- **Crítico visual:** subagente novo a cada rodada, que vê só os renders (6 poses fixas em 3840×2160 e quadros do
  percurso roteirizado de 60 s) e as referências de `R/referencia/jogo/`. Escala: "grave" é o que qualquer pessoa
  nota em 1 segundo como imagem que não é de jogo AAA; "médio" se nota com atenção; "menor" só lado a lado.
  Iterar até nada acima de "menor".
- **Desempenho:** percurso roteirizado de 60 s (descida, via, arena, luta) em tempo real, 3840×2160, sem vsync:
  média, percentil 99 e máximo do tempo de quadro, e tempo de GPU.
- **Controles:** teste automatizado que aperta cada tecla e confere o efeito; o laço fecha (começar, morrer,
  recomeçar, vencer).

## Regras para todos os agentes

- Trabalhe só dentro de `R/` (e do scratch que criar dentro dela). Não toque na vault `~/Documents/Kav`.
- Nunca edite `R/tripo/brutos/`. Converta para uma cópia.
- Registre em `R/PROCESSO.md` cada fato que possa virar fala: números medidos, o que falhou de primeira e como
  resolveu, quanto tempo levou. Hora do `date`, nunca estimada. Sem adjetivo.
- Olhe os seus próprios renders antes de devolver. Devolução curta: o que saiu (com caminho), o que não saiu e
  por quê, e os números.
