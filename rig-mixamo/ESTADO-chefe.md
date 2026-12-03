# Guardião no rig do Mixamo — ESTADO

Gravado em 30/11/2026, 22h16 (-0300) por Fable · chefe rig Mixamo. Quinta passada (última da rodada): parecer rodada 02, clipes novos do confronto e `prostrado`. As passadas anteriores seguem descritas abaixo; onde houver conflito, vale esta.

## Situação

- **Instalado às 22h15 de 30/11/2026.** `jogo/assets/personagens/chefe.glb` SHA-256 `42015fdc8f2cb0c07e63a31df0d7f247f92965eeb918582cd55b5b8a972ad85f`; `chefe_anims.json` SHA-256 `59aae93d38bd3911a87795b5b5b4e6801909bcf8e93a32af6c02532c8a1bab89`. Cópia idêntica em `rig-mixamo/entrega/chefe/`.
- 18 clipes: os 12 do contrato, `parried`, `posture_break`, `threat`, e três novos: `posture_rise`, `prostrado`, `death_prostrado`.
- Versão anterior em `blender/personagens/chefe/versoes/instalada-ate-20261130-221233` (`4143c622…`, instalada às 18h22). As mais antigas continuam lá.
- Clone do jogo no HEAD `16ff7c2` (com alterações de outro agente ainda sem commit em `combat/contact.gd`, `combat/hero.gd`, `templo.gd`): `--teste-controles` 60/60; roteiro de dano: pisão 150 → 92, varrida 150 → 108, salto 150 → 86; `-- --confronto --validar` até o fim (13.920 passos, 315 eventos, 0 erros). No jogo, depois de instalar e reimportar: 60/60 duas vezes.
- Nenhum GDScript do jogo foi editado.

## O que depende de código (não fiz: não edito GDScript)

1. **`parried` recua 8,8 m na raiz** (`root_motion: "root"`, `root_displacement_m: [0, 0, -8.82]`, janela 0–2,37 s). O jogo já separa a trilha `root` de qualquer clipe que a declare (`combat/actor_pose.gd:76`), mas só o `leap` move o ator. Enquanto ninguém ligar, o chefe dá os passos de recuo **no lugar** (os pés deslizam). Para ligar: em `combat/guardian.gd`, no ramo `"parried":` do `match state` (linha ~413), antes do teste de fim, `if visual != null and visual.has_root_motion(): global_position = departure + basis * visual.motion_at(state, elapsed, move)` (`departure` já é gravado em `enter()`).
2. **`posture_break` avança 3,8 m na raiz e `posture_rise` 0,6 m**, pelo mesmo mecanismo: mesma linha nos ramos `"posture_break"` e `"posture_rise"`. Sem isso, a queda de joelhos acontece no lugar (os pés escorregam 1,9 m para trás enquanto os joelhos descem; lê como perna que cede) e não há estalo.
3. **Depois do `posture_break` o jogo chama `rise`** (`combat/guardian.gd:422`, `enter("rise")`), que parte da pose de um joelho do `kneel_idle`. O `posture_break` novo termina sobre os dois joelhos: até trocar por `enter("posture_rise")` (e incluir `"posture_rise"` no ramo `"rise", "stagger", "phase2", "threat"` da linha ~405 e na lista de `take_damage`), há um estalo de 0,16 s entre a pose de dois joelhos e a de um. `Data.BOSS_CONFRONTATION` precisa ganhar `posture_rise`, `prostrado` e `death_prostrado` para o manifesto ser lido.
4. **`prostrado` e `death_prostrado`** não têm estado no código. Sequência pensada: `posture_break` → `prostrado` (mistura de entrada 0: a queda sobre as mãos está assada a partir da pose final do `posture_break`; se entrar antes do fim, usar 0,25 s) → `death_prostrado` (mistura 0) ou `posture_rise` (mistura de 0,5 s; não há clipe de levantar de quatro apoios).
5. **`leap`**: o osso de pouso passou a `ponta_veda` (`effect_bones[0]`): é a lâmina que cai no marcador; os pés pousam 9,4 m antes dela. A janela ativa andou 0,44 s para a frente (ver tabela).

## O que achei no item 3 do parecer (pisão "segurado 5 s")

Não é o pisão. No vídeo `demo/percurso-colisao-*.mp4`, o relatório da própria gravação (`medicao/percurso-2026-11-30T18-01-01.json`, lista `route.states`) mostra o chefe em `slam` de 31,77 s a 34,25 s (2,48 s, a duração do clipe) e em **`phase2` de 39,83 s a 46,18 s**. O trecho 40,5–45,7 s que o crítico descreveu ("num pé só, joelho alto, espada na horizontal") é o clipe antigo do `phase2` (Mutant Roaring, agachado de base larga), visto de baixo. Nada no código segura o `slam`: `tick_attack` (`combat/guardian.gd:493`) só avança o relógio; o congelamento de impacto de `templo.gd` (`HITSTOP = 0.055`) dura centésimos. O manifesto do `slam` não mudou. A espada "dentro do joelho" em 41,2–42,5 s era o mesmo `phase2` antigo (cabo e guarda na coxa direita em 35 quadros, pela medida nova). O `phase2` foi trocado nesta passada.

## Clipes do confronto

### O que mudou de tempo (para o diretor)

Nomes de clipes e de chaves do manifesto mantidos. Tempos em segundos do clipe.

| clipe | duração antes → depois | janelas antes → depois |
|---|---|---|
| `slam` | 2,47 → 2,47 | nada mudou (ativa 1,23–1,57; impacto no quadro 37) |
| `sweep` | 4,57 → 4,57 | ativa 2,73–3,97 → 2,77–4,00; exposto 3,97–4,57 → 4,00–4,57; alcance 7,43 → 7,63 m (só a pegada mudou) |
| `leap` | 5,13 → 5,17 | `takeoff_s` 0,70 → 0,80; pés no chão 2,23 → 2,07; **ativa 2,43–2,90 → 2,87–3,33** (impacto do quadro 73 para o 86: agora é a lâmina que desce depois do pouso); voo 1,53 → 1,27 s; ápice 13,3 → 5,6 m; exposto 2,90–3,50 → 3,33–3,77; `effect_bones[0]` `punho_l` → `ponta_veda` |
| `phase2` | 6,33 → 6,33 | `roar_window_s` 0,43–3,40 → 0,43–5,63 (braços e espada ao alto em 4,4 s); o impacto continua no fim do clipe |
| `parried` | 2,67 → 2,67 | exposto 0–1,73 → 0–1,87; mistura de entrada 0,35 → 0,12 s; **recuo de 8,82 m na raiz, 0–2,37 s** (ver "O que depende de código") |
| `posture_break` | **3,83 → 6,27** | cede 1,50 → 0,97; **joelhos no piso 2,57 → 1,77**; exposto 2,57–3,83 → 1,77–6,27; avanço de 3,8 m na raiz, 0,30–2,00 s; `ends_in` `kneel_idle` → `posture_rise`. O tempo total no jogo não muda: `max(duração, 6,25, joelho + 3,5)` dava 6,25 s e dá 6,27 s |
| `posture_rise` (novo) | 5,43 | igual ao `rise` (5,43 s): começa a subir em 3,10 s, de pé em 3,60 s, pode agir em 5,43 s |
| `prostrado` (novo) | 3,50 | mãos no piso em 0,87 s; exposto 0,87–3,50; o último quadro pode ficar parado (`hold_last_frame`) |
| `death_prostrado` (novo) | 2,40 | parte da pose final do `prostrado`; impacto do corpo medido no manifesto |
| demais (`kneel_idle`, `rise`, `idle`, `walk`, giros, `stagger`, `death`, `threat`) | iguais | iguais |

### Os clipes desta passada

| clipe | origem (Mixamo) | trecho, fator | o que faz |
|---|---|---|---|
| `parried` | 103 Large Hit Reaction From The Front | q0–41, ×0,51 | parte da pose em que a volta rasante do `sweep` termina (quadro 113 do `sweep`, mistura assada de 8 quadros), a espada é jogada 7,7 m para o alto e o corpo recua dois passos (8,8 m), desequilibrado; último passo em 1,60 s; volta à espera |
| `posture_break` | 107 Falling To Knees In Prayer | q12–125, ×0,60 | cede e cai sobre os **dois** joelhos (queda de até 5 m/s, joelhos no piso em 1,77 s) e fica de joelhos, vivo, até 6,27 s |
| `posture_rise` | 51 Kneeling In Prayer To Standing Up | q108–206, ×0,60 | levanta dos dois joelhos até a espera (é o clipe de levantar do `posture_break`) |
| `prostrado` | 115 Crawling Forward On Hands And Knees | q36–41, ×0,048 | da pose final do `posture_break` desaba sobre as mãos (mistura assada de 26 quadros, 0,87 s) e fica de quatro apoios, arrastando-se devagar, espada deitada no piso na mão direita |
| `death_prostrado` | 55 Dying Rear Impact Falling On Two Knees | q116–150, ×0,47 | a queda final de bruços do mesmo clipe do `death`, a partir do `prostrado` |
| `phase2` | 110 Yelling In Anger | q92–206, ×0,60 | de pé, tronco para trás, braços abertos; braços e espada ao alto em 4,4 s; sem agachar |
| `leap` | 112 Running Jump With Attack With Axe | q14–99, ×0,55 | último passo da corrida, salto de corpo estendido com a espada no alto e golpe de cima para baixo no pouso |
| `threat` | 98 (mantido) | — | só a pegada mudou: lâmina e guarda fora da máscara e dos chifres em todos os quadros |

**`prostrado`, altura da máscara** (osso `mascara`, a base da cabeça; o topo, `topo_mascara`, fica na mesma altura porque a cabeça está na horizontal): 7,02 m no início (de joelhos), 3,82 m quando as mãos tocam (0,87 s), 3,67 m no fim. A máscara fica 4,3–4,7 m à frente da origem do ator e o topo dela 5,5–5,9 m. No manifesto: `mask_bone`, `mask_height_m`, `mask_point_local_m`, `mask_top_point_local_m` (X, altura, Z no espaço do ator do Godot) e `mask_height_curve_s_m` (a cada 0,2 s). O pedido era 2–3,5 m: o eixo da cabeça fica em 3,7 m e a face de baixo da máscara perto de 3,2 m; mais baixo que isso o clipe não vai.

Liberdades novas, para a coordenação aceitar ou recusar: (a) no `leap`, a parte da altura da pelve acima da reta entre decolagem e pouso foi multiplicada por 0,62 (ápice de 9,9 m para 6,2 m sobre a reta; pose intocada); (b) no `prostrado`, a pelve sobe 0,30 m (constante) porque as mãos e os joelhos do clipe afundavam no piso neste corpo, e o clipe inteiro gira 12° (constante) para alinhar com o `posture_break`; (c) a queda sobre as mãos do `prostrado` é a mistura assada entre duas poses (0,87 s), porque não há na pasta um clipe que vá de joelhos a quatro apoios. Nomes que eu procuraria no Mixamo para trocar isso por um clipe: "Kneeling To Crawl", "Fall To Hands And Knees", "Defeated", "Exhausted". Para levantar de quatro apoios: "Crawl To Stand" ou "Getting Up".

### Espada contra o corpo nesta passada (medida nova)

A medida antiga (vértice mais próximo + normal) subnotificava dentro de peças com cascas (joelheira, coxa): acrescentei o **miolo** de cada osso (`scripts/chefe/capsulas.py`: perfil de raio por fatia, medido na malha em repouso, mais esferas nas joelheiras). Também corrigi um defeito do medidor em lote: a trilha de posição da espada solta do `death` vazava para os clipes medidos depois dele (por isso `threat`, `parried` e `posture_break` apareciam piores do que eram na passada 4). Conto em separado **lâmina + guarda** (o que a pegada pode tirar) e **cabo + pomo** (vão com a mão: quando a mão encosta na perna, encostam junto).

| clipe | lâmina + guarda: quadros (prof. máx) antes → depois | espada inteira depois | observação |
|---|---|---|---|
| `slam` | 2 (0,10 m; lâmina no pé direito em q23 e na joelheira em q16, medidos no arquivo instalado antes da troca) → **0** | 0 de 75 | pegada com folga de 0,40 m da perna em todo o gesto (até 43°) |
| `sweep` | sem medida separada antes (espada inteira: 35 quadros, 0,55 m, na medida de miolo preliminar) → 6 (0,33 m), por volta de q84 | 17 de 138 (0,41 m) | **parcial**: de q77 a q91 é a mão direita que passa por dentro do joelho esquerdo (corpo × corpo, do clipe 72 neste corpo); a pegada não tira. A volta que o crítico apontou (q92–q104) está limpa |
| `threat` | sem medida válida antes (a da passada 4 estava contaminada pelo defeito do lote) → **0** | 0 de 177 | o punho passa a 2,3 m da máscara: o que o crítico viu é sobreposição na vista de frente |
| `phase2` | clipe antigo: 35 quadros com o cabo e a guarda na coxa direita (0,20 m, medida preliminar) → **0** | 0 de 191 | clipe novo |
| `leap` | clipe trocado → 1 (0,13 m, q14) | 4 de 156 | clipe novo; guarda roça a joelheira direita no agachamento |
| `parried` | — → **0** | 0 de 81 | clipe novo |
| `posture_break` | — → 2 (0,04 m, q8) | 2 de 189 | clipe novo |
| `posture_rise` | — → **0** | 10 de 164 (pomo na coxa) | clipe novo |
| `prostrado` | — → **0** | 0 de 106 | espada deitada no piso |
| `death_prostrado` | — → **0** | 29 de 73 (pomo no antebraço) | ponta 0,19 m abaixo do piso no pior quadro |
| `turn_l`, `turn_r`, `stagger`, `idle`, `walk` | 0 | cabo na coxa em ~21 q nos giros | pegada refeita nos giros e no `stagger` |
| `death` | depois: 6 (0,04 m) | 14 de 201 | pegada refeita |
| **`rise`** | **131 de 164 (0,55 m)** | 131 | **não resolvido**: a lâmina sai de dentro da coxa direita (confirmado em imagem, `chefe/diag-rise3.jpg`). Sempre esteve assim; a medida antiga e o crítico não viram. É a mão que passa por dentro da coxa de q30 a q84; tentei três buscas de pegada e todas giram a espada a mais de 300°/s. Ficou como estava (pegada da passada 4) |
| **`kneel_idle`** | **256 de 256 (0,21 m)** | 256 | **não resolvido**: guarda dentro da coxa direita, mão apoiada na perna. Existe pegada com 0,02 m, mas muda a silhueta aprovada e não casa com o `rise`; ficou como estava |

Texto da quarta passada (os clipes `parried` e `posture_break` descritos a seguir foram trocados; vale a tabela acima):

O código atual ignora estes três clipes; estão no GLB e no manifesto para um agente de código ligar. Todos seguem a regra dos demais: clipe do Mixamo como veio, trecho, fator uniforme, mistura assada nas pontas, pegada corrigida e medida.

| Clipe | Origem no Mixamo | Trecho | Fator | Duração | Começa em | Termina em | Espada no corpo (antes → depois) | Correção máx. |
|---|---|---|---|---|---|---|---|---|
| `parried` | Great Sword Crouching Blocked Impact | 0–20 | 0,25 | 2,67 s | pose agachada do clipe (o jogo mistura a partir do `sweep`) | pose de espera (mistura assada de 28 quadros) | 63 → 33 de 81 quadros; máx 0,17 → 0,09 m | 35,1°, 69°/s |
| `posture_break` | Standing To Kneeling Down | 14–83 | 0,60 | 3,83 s | pose de espera (mistura de 20 quadros) | pose do `kneel_idle` (mistura de 20 quadros) | 98 → 92 de 116; máx 0,52 → 0,44 m | 82,2°, 52°/s |
| `threat` | Taunting Throwing Arms Back | 0–97 | 0,55 | 5,87 s | pose de espera (22 quadros) | pose de espera (24 quadros) | 80 → 0 de 177; máx 0,39 → 0,00 m | 45,6°, 84°/s |

**`parried` (golpe aparado).** Para tocar quando o herói apara a volta rasante do `sweep` (janela ativa do `sweep`, 2,73–3,97 s). O chefe fica agachado com a espada jogada para o alto, na horizontal, a mão esquerda apoiando a lâmina, e depois se ergue para a espera. O que o código lê no manifesto:
- `follows: "sweep"`; `recommended_blend_s.in` 0,35 s (do quadro do `sweep` em que o aparo acontece para o quadro 0 daqui: é nessa mistura que o braço sobe e o pé da frente recolhe até 3 m); `recommended_blend_s.out` 0,25 s.
- `recoil_start_s` 0,00; `shudder_peak_s` 0,07 (tranco); `exposed` [0,00; 1,73]; `can_act_s` 2,67 (fim do clipe; termina na pose de espera).
- O que sobra de espada no corpo é a lâmina na palma da mão esquerda, que a apoia (até 9 cm): contato do próprio gesto.
- Limite honesto: o clipe é uma reação de quem bloqueia, quase parada; lê como "espada repelida para cima, exposto", não como recuo com passos. Se quiser recuo de corpo inteiro a partir do agachado, eu procuraria no Mixamo "Great Sword Crouch To Stand" (para a saída) e reações de "stagger back" / "knockback" do pacote Sword And Shield em pose agachada. Dos da pasta, `Great Sword Blocked Impact` (92) é o mesmo gesto de pé (pelve 2,3 m acima da base do `sweep`) e `Injured Stumbling Idle` (59) é um tropeço de pé.

**`posture_break` (quebra de postura).** O chefe cede e cai sobre o joelho direito. Termina na pose do `kneel_idle` (diferença do clipe para ela: pés 0,63 m, pelve 0,37 m, absorvida na mistura final), com a espada já na pegada de repouso do ajoelhado. Sequência para o código: `posture_break` → `kneel_idle` em laço pelo tempo que a cena pedir → `rise`. O que o código lê:
- `yield_start_s` 1,50 (a pelve começa a descer); `knee_contact_s` 2,57 (joelho direito no piso; evento `joelho_no_piso` com o ponto); `exposed` [2,57; 3,83] e segue exposto enquanto durar o `kneel_idle`.
- `ends_in: "kneel_idle"`, `then: ["kneel_idle", "rise"]`; `recommended_blend_s` 0,25 s de entrada e 0,20 s de saída.
- A espada sobe para a pegada de repouso entre os quadros 5 e 50, antes de ele ajoelhar: assim a lâmina não cruza o antebraço esquerdo. O que sobra é o cabo contra a coxa e a canela direitas, onde a mão apoia, como no `rise` e no `kneel_idle`.
- A pelve desce 3,76 m em 1,07 s.

**`threat` (ameaça, para a cutscene).** Depois de erguer-se: abre os braços para trás e ergue a espada na vertical, acima da cabeça, a ponta a 15,2 m; pico aos 4,53 s (evento `espada_no_alto`). `recommended_blend_s` 0,25 s nas duas pontas; começa e termina na pose de espera. Zero quadros de espada no corpo. Visto de baixo, a 14 m: terceira faixa do mosaico.
- Só um gesto. `Being Threatening While Standing` (97) ficou fora: a lâmina fica dentro dos chifres e da ombreira direita em 101 de 223 quadros e não sai com até 50° de correção. O urro (`phase2`) já existe como segundo gesto.

**Golpe extra: não entrou.** `Great Sword Hilt Melee` (99): a mão passa a 5,7 m do piso e a ponta a 7,7 m; o herói vai até 1,48 m.

Provas: `prova/chefe/parried.mp4`, `posture_break.mp4`, `threat.mp4` e os `-mosaico.jpg` (perfil, frente, jogador a 1,60 m e 14 m com o boneco). Medição: `chefe/penetracao/antes-parried.json`, `antes-posture_break.json`, `antes-taunt.json` (é o `threat` antes da correção) e os `depois-*`.

## Espada contra o corpo: antes × depois

Medição com a malha deformada de cada quadro (`scripts/chefe/40_penetracao.py`): 2.365 pontos da VEDA contra o corpo (tronco, bacia e saiote, pernas, pés, cabeça e chifres, ombreiras, braço esquerdo, mão esquerda, antebraço direito com o punho da armadura). Conta o ponto que fica atrás da superfície. Não contam o cabo junto do punho direito nem a mão esquerda fechada no cabo ou no pomo. "Antes" é o GLB das 16h06; `slam`, `phase2`, `death` e `leap` mudaram de trecho ou de velocidade entre as duas medições, então neles os quadros não são os mesmos.

| Clipe | Antes: quadros com a espada no corpo | Antes: máximo (m) e onde | Depois: quadros | Depois: máximo (m) e onde | Correção máxima da pegada | Velocidade máx. da correção |
|---|---|---|---|---|---|---|
| `kneel_idle` | 256 de 256 | 0.34, lâmina contra canela esquerda | 256 de 256 | 0.09, cabo contra canela direita | 82.2° | 0°/s |
| `rise` | 164 de 164 | 0.76, lâmina contra antebraço esquerdo | 130 de 164 | 0.52, cabo contra coxa direita | 82.2° | 40°/s |
| `idle` | 203 de 203 | 0.23, guarda contra antebraço direito | 0 de 203 | 0.00 | 5.0° | 0°/s |
| `walk` | 103 de 103 | 1.28, guarda contra antebraço direito | 0 de 103 | 0.00 | 5.0° | 0°/s |
| `turn_l` | 101 de 101 | 1.09, lâmina contra antebraço direito | 19 de 101 | 0.16, cabo contra coxa direita | 48.9° | 222°/s |
| `turn_r` | 69 de 101 | 0.27, cabo contra coxa direita | 7 de 101 | 0.06, cabo contra coxa direita | 42.8° | 85°/s |
| `slam` | 89 de 130 | 0.47, lâmina contra canela direita | 1 de 75 | 0.10, lâmina contra pé direito | 37.2° | 84°/s |
| `sweep` | 81 de 138 | 0.76, guarda contra antebraço direito | 17 de 138 | 0.41, cabo contra canela esquerda | 36.9° | 173°/s |
| `leap` | 186 de 223 | 0.66, guarda contra antebraço direito | 5 de 155 | 0.08, guarda contra canela direita | 17.3° | 30°/s |
| `stagger` | 88 de 91 | 0.49, guarda contra antebraço direito | 0 de 91 | 0.02 | 23.7° | 54°/s |
| `phase2` | 232 de 271 | 0.52, guarda contra coxa direita | 5 de 191 | 0.05, cabo contra canela direita | 30.7° | 85°/s |
| `death` | 138 de 269 | 0.36, guarda contra antebraço direito | 12 de 201 | 0.20, cabo contra canela direita | 41.3° | 116°/s |

Total: 1710 quadros com penetração antes, 452 depois. A meta de zero não fechou. O que sobra, por causa:

- **`rise` e `kneel_idle`: a mão direita está apoiada na perna.** No ajoelhado ela fica sobre o joelho; no erguer, empurra a coxa durante quase todo o clipe. Com a espada nessa mão, o cabo, a guarda ou o pomo encostam na perna qualquer que seja a rotação (testei até 170°). A lâmina, que era o que atravessava as coxas, saiu: ver `prova/chefe/espada-antes-depois.jpg`. Tirar o resto exige levantar a mão da perna, que é movimento do corpo.
- **`sweep`, `turn_l`, `death`, `turn_r`**: é o cabo (não a lâmina) contra a perna do lado da mão, de 6 a 41 cm, em trechos de 7 a 19 quadros.
- **`slam`, `leap`, `phase2`**: de 1 a 5 quadros, até 10 cm.

## Como a espada foi tirada

1. **Pegada mais baixa no cabo** (constante, todos os clipes): a mão segura 30 cm mais perto do pomo. Era a causa de quase tudo: a guarda (1,5 m de largura) ficava dentro do punho da armadura do antebraço direito em todos os quadros de `idle` e `walk`. `altura_no_cabo` 0,25 em `10_montar.py`.
2. **Correção quadro a quadro** (`41_resolver.py`): rotação de `mao_d_arma` em torno da pegada, assada como trilha do osso. Para cada quadro avalia cerca de 260 rotações candidatas contra a malha do corpo (245 pontos da espada, com reforço na guarda e no pomo) e o piso; escolhe o caminho no tempo por programação dinâmica (custo = penetração + afastamento da pegada de espera + salto entre quadros) e passa uma curva de mínimos quadrados com penalidade de velocidade e de aceleração angular. Sem projeção dura no fim: onde não há saída suave, fica o resíduo da tabela em vez de um tranco.
3. **Pegada de espera**: 5° em relação à base, constante em `idle`; todos os clipes começam e terminam nela, então as misturas do jogo entre clipes partem da mesma orientação.
4. **Pegada de repouso do ajoelhado** (família própria, como previsto no item 2b): a lâmina sobe à frente, inclinada (82° em relação à base). No `rise` ela passa para a pegada de espera numa curva só, do quadro 30 ao 150 (40°/s no máximo).
5. **Duas mãos** (`stagger`): a espada desliza os 30 cm de volta na mão direita durante a mistura de entrada, para a esquerda achar o pomo, e volta na saída. A mão esquerda fica fora da conta de penetração.
6. **Limites usados**: 50° nos golpes e giros (o máximo usado foi 48,9° no `turn_l`); 82° só na pegada de repouso do ajoelhado e no começo do `rise`. Não dividi a correção com o pulso nem troquei clipe.

O que o jogo lê depois da correção: na janela ativa da varrida o ponto a 90% da lâmina fica entre 0.77 e 1.94 m, de 71° à esquerda a 58° à direita, raio 7.43 m; o primeiro corte agora também desce (mínimo de 0.42 m), mas a janela ativa continua sendo a volta. A espada não passa do piso (ponta mínima 0.01 m fora da morte).

## Pano, correntes e luzes

**Caso misto.** As 10 molas (`mola_velo_0..3`, `mola_correnteD/E_0..2`) têm trilha assada no GLB, feita por mim, e o jogo roda por cima um `SpringBoneSimulator3D` (`render/actor_visual.gd`, função `bind_cloth()`, linhas 191–227) com influência 0,48 no chefe e sem nenhum colisor. O resultado em jogo é 52% da minha trilha e 48% da mola do jogo.

O que mudou no bake (`20_clipes.py`, `simular_molas`): achei e corrigi um erro meu que fazia o pano voar na horizontal e ficar de pé acima do ombro (o ponto de fixação pulava de um quadro para o outro no primeiro subpasso, a 8 vezes a velocidade real, e o limitador arrastava o pano junto). Agora o ponto de fixação é interpolado nos 8 subpassos; gravidade real, amortecimento 6/s, velocidade limitada a 12 m/s em relação à fixação, obstáculos por cápsula (meio das costas e braço esquerdo para o pano; coxas e canelas para as correntes) e piso. Nos giros a simulação roda no referencial do mundo. O pano cai junto às costas em todos os clipes (`prova/chefe/*-mosaico.jpg`).

| Clipe | Cendal antes → depois (quadros > 10 cm; máx m) | Corrente D | Corrente E |
|---|---|---|---|
| `kneel_idle` | 256; 0.15 → 256; 0.15 | 256; 0.36 → 0; 0.07 | 0; 0.00 → 0; 0.00 |
| `rise` | 149; 0.38 → 102; 0.35 | 76; 0.30 → 26; 0.12 | 7; 0.19 → 4; 0.10 |
| `idle` | 203; 0.38 → 203; 0.30 | 0; 0.04 → 0; 0.04 | 0; 0.07 → 0; 0.07 |
| `walk` | 56; 0.50 → 53; 0.33 | 31; 0.14 → 28; 0.14 | 44; 0.73 → 28; 0.74 |
| `turn_l` | 69; 0.57 → 79; 0.64 | 0; 0.09 → 16; 0.25 | 3; 0.12 → 1; 0.10 |
| `turn_r` | 71; 0.57 → 48; 0.52 | 0; 0.08 → 5; 0.12 | 0; 0.10 → 29; 0.29 |
| `slam` | 44; 0.38 → 51; 0.34 | 32; 0.42 → 0; 0.08 | 12; 0.16 → 15; 0.22 |
| `sweep` | 119; 0.45 → 74; 0.38 | 52; 0.48 → 33; 0.37 | 1; 0.11 → 0; 0.09 |
| `leap` | 110; 0.72 → 79; 0.62 | 84; 1.30 → 37; 0.58 | 103; 0.73 → 53; 0.51 |
| `stagger` | 61; 0.42 → 43; 0.33 | 12; 0.16 → 17; 0.28 | 0; 0.08 → 2; 0.13 |
| `phase2` | 213; 0.76 → 142; 0.69 | 22; 0.14 → 22; 0.27 | 18; 0.18 → 6; 0.12 |
| `death` | 124; 0.39 → 74; 0.42 | 119; 0.78 → 103; 0.58 | 218; 0.77 → 165; 0.68 |

Estes números valem como ordem de grandeza: o cendal é uma tira presa na face de trás da ombreira e cai encostado nas costas, e as correntes pendem entre o saiote e as coxas; a medida conta como "dentro" o ponto atrás de uma casca fina. Não fechei em zero. Brasa e luz da máscara: 0 quadros, antes e depois.

**O que o código precisa para fechar** (não editei): em `render/actor_visual.gd`, `bind_cloth()`, depois de `skeleton.add_child(cloth)`, criar colisores `SpringBoneCollisionCapsule3D` filhos do simulador, presos aos ossos `peito` (raio 1,25 m, altura 2,5 m), `braco_l` (0,55 m), `femur_l`, `femur_r` (0,78 m), `canela_l`, `canela_r` (0,64 m), e ligar em cada cadeia com `cloth.set_collision_count(i, n)` e `cloth.set_collision_path(i, k, caminho)`. Sem isso, os 48% da mola do jogo atravessam o corpo mesmo com a trilha certa. Alternativa sem colisor: `cloth.influence = 0.0` para o chefe, e vale só a trilha assada.

## Os sete itens do parecer

1. **Estalo na troca de postura**: misturas alongadas. `slam` 20 e 26 quadros (0,67 e 0,87 s); `sweep` 24 e 20; `stagger` 16 e 28; `rise` 34 no fim; `death` 20 no início; `phase2` 22 no início. No `slam` o corte de entrada é o quadro em que o pé direito já sai do chão e o de saída é com ele no ar, voltando: a mistura pousa o pé na base da espera em vez de arrastá-lo. O `leap` não tem mistura (começa na pose de espera); a troca de base que o parecer viu no fim dele é do próprio clipe. O `idle` Great Sword não foi adotado: trocaria a base de todos os clipes Mutant.
2. **`slam`**: o floreio saiu. Trecho q6–q34 do Mixamo, 2,47 s; impacto aos 1,23 s.
3. **`death`**: começa no q56, 12 quadros antes de a pelve ceder; 6,67 s (eram 8,93 s). As pernas quicando depois da queda ficaram: estão no meio do trecho, antes da pose assentada, e só sairiam emendando dois pedaços do clipe.
4. **`phase2`**: trecho q48–q162 do Mutant Roaring (o pé esquerdo já pousou; o levantar de perna de q24–q42 saiu); 6,33 s (eram 9,00 s). Sobra um giro de tronco de +17° para −37° no começo do urro, que é do clipe. Os dois alternativos (`Belting Out A Load Roar`, `Long Yell`) têm o mesmo levantar de perna ou partem agachados.
5. **`leap`**: fator 0,72 (era 0,50). Voo de 1,53 s (eram 2,20 s); decola aos 0,70 s, pés tocam aos 2,23 s, pancada aos 2,43 s; a raiz continua escalada para 20 m. A pose de ajoelhado no ar é do clipe e continua lá, mais curta.
6. **`stagger`**: mistura de entrada de 16 quadros (eram 8) e a correção de pegada, com 54°/s no máximo. A lâmina não entra mais na cabeça nem nos chifres (0 quadros na medição).
7. **Pano e correntes**: ver a seção acima.

## Clipes instalados

| Clipe | Origem no Mixamo | Trecho (quadros a 30 fps) | Fator | Duração | Mistura ini/fim (quadros) |
|---|---|---|---|---|---|
| `kneel_idle` | Kneeling On One Knee Idle | 0–140 | 0.549 | 8.50 s | –/– |
| `rise` | Standing Up From A Kneeling Position | 0–62 | 0.380 | 5.43 s | –/34 |
| `idle` | Mutant Breathing Idle | 0–121 | 0.599 | 6.73 s | –/– |
| `walk` | Mutant Brutal Walk | 0–43 | 0.422 | 3.40 s | –/– |
| `turn_l` | Mutant 45 Degree Left Turn ESPELHADO | 2–57 | 0.550 | 3.33 s | 4/8 |
| `turn_r` | Mutant 45 Degree Right Turn From Idle | 2–57 | 0.550 | 3.33 s | 4/8 |
| `slam` | Stomping Foot On Ground | 6–34 | 0.378 | 2.47 s | 20/26 |
| `sweep` | Sword And Shield Crouch Slash | 0–41 | 0.299 | 4.57 s | 24/20 |
| `leap` | Mutant Jump Attack To Idle | 0–111 | 0.721 | 5.13 s | –/– |
| `stagger` | Great Sword Unblocked Impact | 0–36 | 0.400 | 3.00 s | 16/28 |
| `phase2` | Mutant Roaring | 48–162 | 0.600 | 6.33 s | 22/– |
| `death` | Dying Rear Impact Falling On Two Knees | 56–150 | 0.470 | 6.67 s | 20/– |

Janelas (s): `slam` ativa [1.23, 1.57], exposto [1.57, 2.47]; `sweep` ativa [2.73, 3.97]; `leap` decola 0.70, ativa [2.43, 2.9], exposto [2.9, 3.5].

Esqueleto, pele, peças rígidas, tabela de ossos e liberdades das passadas anteriores não mudaram: estão no histórico deste arquivo em `PROCESSO.md` (entradas das 15h29 e das 16h12) e em `chefe/montagem.json`. Resumo: 65 ossos do Mixamo na escala do jogo mais 15 de serviço; `peito` = Spine1, `mascara` = Head, `bacia` = Hips, `canela` = Leg, `pe` = Foot, `ponta_pe` = ToeBase; `impacto_punho_l` é a sola do pé direito (pisão); `punho_l` é o osso de pouso do salto; dedos da mão direita fechados em todos os clipes; a espada é solta na morte no quadro em que deita.

## Provas

- `prova/chefe/espada-antes-depois.jpg`: oito piores quadros, mesma vista, GLB das 16h06 × o instalado.
- `prova/chefe/<clipe>.mp4` e `<clipe>-mosaico.jpg`: os 12 refeitos.
- `prova/chefe/tira-rise.jpg`, `tira-turn_l.jpg`, `tira-slam.jpg`, `tira-sweep.jpg`, `tira-leap.jpg`: tiras densas dos trechos de maior correção, extraídas dos vídeos finais.
- `prova/chefe/jogo-clone-quatro-momentos.jpg`: pisão, varrida, salto e morte no jogo.
- `chefe/penetracao/antes-*.json` e `depois-*.json`: a medição quadro a quadro. `chefe/correcao/*.json`: ângulo, velocidade e aceleração da correção por clipe.

## Como refazer

```sh
cd ~/dev/roteiros/tripo-jogo-agentes
blender -b -P rig-mixamo/scripts/chefe/10_montar.py
blender -b rig-mixamo/chefe/base.blend -P rig-mixamo/scripts/chefe/20_clipes.py -- --sem-correcao      # corpo, sem a correção da pegada
S=rig-mixamo/scripts/chefe/41_resolver.py; B=rig-mixamo/chefe/guardiao-sem-correcao.blend; G=rig-mixamo/chefe/correcao/idle.json; K=rig-mixamo/chefe/correcao/kneel_idle.json
blender -b $B -P $S -- idle --const
blender -b $B -P $S -- kneel_idle --const --limite 170 --piso 0.0 --alvo "-0.3,-0.6,0.74"
blender -b $B -P $S -- rise --ini $K --fim $G --mistura "30,150"     # depois: cp "correcao/rise-mistura-30,150.npz" correcao/rise.npz
blender -b $B -P $S -- walk --laco --ini $G --limite 50
blender -b $B -P $S -- death --ini $G --ate 147 --limite 50
blender -b $B -P $S -- parried --ini $G --fim $G --inicio-livre --limite 50
blender -b $B -P $S -- threat --ini $G --fim $G --limite 50
blender -b $B -P $S -- posture_break --ini $G --fim $K --mistura "5,50"   # depois: cp "correcao/posture_break-mistura-5,50.npz" correcao/posture_break.npz
for c in turn_l turn_r slam sweep leap stagger phase2; do blender -b $B -P $S -- $c --ini $G --fim $G --limite 50; done
blender -b rig-mixamo/chefe/base.blend -P rig-mixamo/scripts/chefe/20_clipes.py                          # aplica a correção, exporta
blender -b rig-mixamo/chefe/guardiao-mixamo.blend -P rig-mixamo/scripts/chefe/40_penetracao.py -- depois idle walk   # mede
```

Se o corpo de um clipe mudar (trecho, fator, mistura), a correção dele tem de ser resolvida de novo: o construtor avisa e ignora a correção quando o número de quadros não bate. `10_montar.py` lê as malhas da versão guardada `7a5686f3…`, não do GLB instalado.
