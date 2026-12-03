# Herói no rig do Mixamo · estado (2026-11-30 21:56:50 -0300)

Agente: Fable · herói rig Mixamo. Raiz `R = ~/dev/roteiros/tripo-jogo-agentes`.

## Resumo

- **Instalado** em `R/jogo/assets/personagens/`: `heroi.glb` (SHA-256 `0494e1dbd83188db276f5f404e8e38e80b352967b9a10243a53a68c5a9baf3a0`, 46.377.812 bytes) e `heroi_anims.json` (SHA-256 `aadc102735312c48ea604a0f090b926afe08891137a534da42b4f64495a3c68a`). 24 animações.
- `godot --headless --path R/jogo --import`: saída 0. `--teste-controles`: **60/60 duas vezes no jogo** (21h51 e 21h53 de 30/11/2026), sobre o commit `16ff7c2`. Antes, 60/60 duas vezes num clone novo desse commit (`rig-mixamo/heroi/clone7`, 21h48 e 21h50). Nenhum GDScript foi editado por mim. A reimportação criou `tools/confronto/camera_heroi.gd.uid`, que faltava no repositório (arquivo do Godot, não rastreado).
- Versão que estava instalada (`d1acb9ad…`, das 18h22) guardada em `R/blender/personagens/heroi/versoes/heroi-mixamo-antes-golpes-2026-11-30_214409.glb` e `heroi_anims-mixamo-antes-golpes-2026-11-30_214409.json` (`8dfdce2f…`). Houve uma instalação intermediária às 21h44 (`2389787f…`, 60/60 duas vezes), sem as chaves `reach_radial_m` e `reach_from_start_m`; está em `…-antes-golpes-b-2026-11-30_215135.*`.
- **Quinta passada (21h31 a 21h56): golpes do confronto.** Entraram `attack_alto`, `attack_salto`, `attack_forte` e `estocada`. Os 20 clipes anteriores ficaram idênticos; os dois golpes antigos só ganharam chaves de altura da ponta no manifesto. Seção "Golpes do confronto".
- Quarta passada (17h29 a 18h26): clipes do confronto. Entraram `parry`, `block_hit`, `knockdown`, `getup` e `kneel`, pela mesma regra (clipe do Mixamo como veio; corte, raiz e velocidade até +15%; mão fechada no cabo; pegada corrigida). Os 15 clipes anteriores ficaram idênticos no manifesto e na medida da espada. Seção "Clipes do confronto".
- Terceira passada (16h31 a 17h17), só de acabamento de rig: (1) a espada não entra mais no corpo nem no piso com a lâmina, por uma correção da pegada (rotação de `mao_d_arma`) em quatro clipes; (2) o frasco foi reassentado na frente do cinto, encostado na armadura; (3) no andar, a ponta da espada fica mais baixa; (4) a capa dura na morte é das molas do jogo, não do GLB (seção própria). O movimento do corpo não mudou: o GLB confere com os FBX do Mixamo a até 0,253 mm, como antes, e o manifesto só ganhou a chave `grip_correction` nos cinco clipes com rotação da pegada.
- Segunda passada (15h54 a 16h12): mão direita fechada no cabo como regra; passos de guarda (`guarda_esq`, `guarda_dir`, `guarda_re`) e `run_stop`.
- Esqueleto: os 65 ossos do Mixamo como vieram (repouso intacto, diferença 0), renomeados, mais 14 ossos de serviço. Todo movimento sai dos FBX que o Mixamo retargetou para este corpo, só com corte, giro de laço, raiz e velocidade (aceleração máxima 14,8%).
- Desempenho não medido. O percurso roteirizado (`--percurso`) não foi rodado.

## Esqueleto

79 ossos: 65 do Mixamo + `capa_centro_1..4`, `capa_d_1..4`, `capa_e_1..4` (filhas de `coluna_3`, com o repouso do rig anterior) + `mao_d_arma` (filho de `mao_r`) + `frasco` (filho de `pelve`). Não há osso `root`: o GLB anterior ao rig novo também não tinha osso de raiz no esqueleto, e o deslocamento vem das curvas do manifesto, como antes.

Nomes procurados pelo GDScript no herói (conferidos por `grep`): `pelve`, `coluna_2`, `cabeca`, `mao_l`, `mao_r`, `canela_l/r`, `pe_l/r`, `ponta_pe_l/r`, `mao_d_arma`, prefixo `capa_`. Os ossos de ponta do Mixamo ganharam nomes sem `pe_`, `foot` nem `ankle`, porque `actor_visual.bind_feet` fica com o último osso que casa com esses trechos.

| Mixamo (`mixamorig:`) | Jogo | | Mixamo | Jogo |
|---|---|---|---|---|
| Hips | `pelve` | | LeftFoot | `pe_l` |
| Spine | `coluna_1` | | LeftToeBase | `ponta_pe_l` |
| Spine1 | `coluna_2` | | LeftToe_End | `biqueira_fim_l` |
| Spine2 | `coluna_3` | | RightShoulder | `clavicula_r` |
| Neck | `pescoco` | | RightArm | `braco_r` |
| Head | `cabeca` | | RightForeArm | `antebraco_r` |
| HeadTop_End | `cabeca_fim` | | RightHand | `mao_r` |
| LeftShoulder | `clavicula_l` | | RightHandThumb1 | `polegar_1_r` |
| LeftArm | `braco_l` | | RightHandThumb2 | `polegar_2_r` |
| LeftForeArm | `antebraco_l` | | RightHandThumb3 | `polegar_3_r` |
| LeftHand | `mao_l` | | RightHandThumb4 | `polegar_4_r` |
| LeftHandThumb1 | `polegar_1_l` | | RightHandIndex1 | `indicador_1_r` |
| LeftHandThumb2 | `polegar_2_l` | | RightHandIndex2 | `indicador_2_r` |
| LeftHandThumb3 | `polegar_3_l` | | RightHandIndex3 | `indicador_3_r` |
| LeftHandThumb4 | `polegar_4_l` | | RightHandIndex4 | `indicador_4_r` |
| LeftHandIndex1 | `indicador_1_l` | | RightHandMiddle1 | `medio_1_r` |
| LeftHandIndex2 | `indicador_2_l` | | RightHandMiddle2 | `medio_2_r` |
| LeftHandIndex3 | `indicador_3_l` | | RightHandMiddle3 | `medio_3_r` |
| LeftHandIndex4 | `indicador_4_l` | | RightHandMiddle4 | `medio_4_r` |
| LeftHandMiddle1 | `medio_1_l` | | RightHandRing1 | `anelar_1_r` |
| LeftHandMiddle2 | `medio_2_l` | | RightHandRing2 | `anelar_2_r` |
| LeftHandMiddle3 | `medio_3_l` | | RightHandRing3 | `anelar_3_r` |
| LeftHandMiddle4 | `medio_4_l` | | RightHandRing4 | `anelar_4_r` |
| LeftHandRing1 | `anelar_1_l` | | RightHandPinky1 | `minimo_1_r` |
| LeftHandRing2 | `anelar_2_l` | | RightHandPinky2 | `minimo_2_r` |
| LeftHandRing3 | `anelar_3_l` | | RightHandPinky3 | `minimo_3_r` |
| LeftHandRing4 | `anelar_4_l` | | RightHandPinky4 | `minimo_4_r` |
| LeftHandPinky1 | `minimo_1_l` | | RightUpLeg | `coxa_r` |
| LeftHandPinky2 | `minimo_2_l` | | RightLeg | `canela_r` |
| LeftHandPinky3 | `minimo_3_l` | | RightFoot | `pe_r` |
| LeftHandPinky4 | `minimo_4_l` | | RightToeBase | `ponta_pe_r` |
| LeftUpLeg | `coxa_l` | | RightToe_End | `biqueira_fim_r` |
| LeftLeg | `canela_l` | |  |  |

## Malha e pele

- Malha texturizada do jogo, `Armadura, gola e capa`: 64.002 vértices, 2 materiais, texturas com os mesmos bytes (8 imagens conferidas por SHA-256 contra o GLB anterior ao rig novo).
- 58.938 vértices do corpo: pesos copiados do FBX do Mixamo por posição de repouso. **Desvio máximo 0,28 µm** (médio 0,09 µm). A malha tem vértices repetidos nas costuras (27.268 posições distintas); vértices do Mixamo na mesma posição têm pesos idênticos.
- 5.064 vértices da capa: mantêm os pesos nos ossos `capa_*`; o resto do peso foi para o osso novo de mesmo nome. 1.525 vértices do corpo tinham parte do peso na capa: essa parte foi mantida e o restante segue o Mixamo.
- O Mixamo usa até 7 influências por vértice; o glTF do jogo usa 4. 2.864 vértices foram podados para as 4 maiores e renormalizados. Nenhum vértice sem peso.
- Espada e frasco: malhas rígidas, com os dados de malha intocados (as constantes `HERO_BLADE_BASE/TIP` de `actor_pose.gd` continuam valendo).

## Espada na mão

- `mao_d_arma` é constante: centro e eixo do punho fechado do `Sword And Shield Idle`, mão a 0,86 m da ponta, mais um giro único de 20° em torno do Y da mão e −10° em torno do Z (`scripts/heroi/11_otimizar_pega.py`), que tira a lâmina das pernas, do tronco e do piso.
- **Mão fechada no cabo (regra desde 15h53):** nos clipes de mãos livres do Mixamo (`idle`, `walk`, `roll`, `drink`, `run_stop`, `parry`, `block_hit`, `knockdown`, `getup`, `kneel`, `attack_alto`, `estocada`) os 15 ossos dos dedos da mão direita ficam na pose de punho do `Sword And Shield Idle` (quadro 0). Nos demais o punho já vem fechado no clipe. `pacote.sh` faz isso por padrão; `--mao-aberta` reproduz a entrega anterior.

Folga e penetração: ver a seção "Espada contra corpo, capa e piso".

Prova em close: `prova/heroi/espada-na-mao.jpg` (guarda_esq, attack_1, hit, walk e idle).

## Espada contra corpo, capa e piso (terceira passada)

**Medida** (`scripts/heroi/espada.py`, `20_espada_medir.py`): triângulos da espada (lâmina, guarda, pomo; o cabo fica dentro da mão) contra triângulos da malha deformada do corpo, sem a capa e sem a mão direita. Profundidade = maior distância à superfície entre os vértices da espada que estão dentro do corpo (número de voltas > 0,5); piso em z = 0. "q" = quadros a 30 fps. A primeira tentativa de medida, pela normal do triângulo mais próximo, acusava 30 cm de penetração em quase todo clipe: a malha tem cascas abertas e camadas duplas, e esse teste não vale nela.

| Clipe | Lâmina no corpo (antes → depois) | Lâmina no piso | Guarda no corpo | Guarda no piso | Pomo no corpo | Pomo no piso | Rotação máx. da pegada |
|---|---|---|---|---|---|---|---|
| `idle` | 0 | 0 | 0 | 0 | 0 | 0 | — |
| `walk` | 0 | 0 | 0 | 0 | 0 | 0 | 25,2° (21 q) |
| `run` | 0 | 0 | 0 | 0 | 0 | 0 | — |
| `run_stop` | 0 | 0 | 0 | 0 | 0 | 0 | — |
| `roll` | 6 q · 6,8 cm → 0 | 3 q · 8,0 cm → 0 | 2 q · 1,8 cm → 0 | 2 q · 0,5 cm → 2 q · 0,7 cm | 0 | 6 q · 20,0 cm → 6 q · 19,5 cm | 24,2° (31 q) |
| `attack_1` | 0 | 0 | 2 q · 0,9 cm → 0 | 0 | 1 q · 0,7 cm → 1 q · 0,5 cm | 0 | 17,6° (11 q) |
| `attack_2` | 0 | 0 | 0 | 0 | 0 | 0 | — |
| `hit` | 0 | 0 | 0 | 0 | 0 | 0 | — |
| `death` | 0 | 25 q · 8,9 cm → 0 | 0 | 20 q · 6,9 cm → 18 q · 5,9 cm | 0 | 17 q · 11,9 cm → 17 q · 14,1 cm | 11,2° (35 q) |
| `drink` | 0 | 0 | 15 q · 0,8 cm → 0 | 0 | 0 | 0 | 33,7° (21 q) |
| `walk_guarda` | 0 | 0 | 0 | 0 | 0 | 0 | — |
| `idle_guarda` | 0 | 0 | 0 | 0 | 0 | 0 | — |
| `guarda_esq` | 0 | 0 | 0 | 0 | 0 | 0 | — |
| `guarda_dir` | 0 | 0 | 0 | 0 | 0 | 0 | — |
| `guarda_re` | 0 | 0 | 0 | 0 | 0 | 0 | — |
| `parry` | 0 | 0 | 0 | 0 | 1 q · 4,1 cm → 1 q · 4,1 cm | 0 | 0,0° (0 q) |
| `block_hit` | 29 q · 5,8 cm → 0 | 0 | 29 q · 3,2 cm → 14 q · 0,8 cm | 0 | 0 | 0 | 40,0° (29 q) |
| `knockdown` | 4 q · 4,2 cm → 0 | 6 q · 37,9 cm → 0 | 0 | 0 | 0 | 17 q · 12,9 cm → 17 q · 12,9 cm | 59,5° (38 q) |
| `getup` | 44 q · 8,7 cm → 0 | 51 q · 46,4 cm → 2 q · 1,2 cm | 28 q · 0,8 cm → 0 | 59 q · 17,0 cm → 53 q · 10,3 cm | 0 | 64 q · 16,5 cm → 67 q · 18,0 cm | 58,9° (106 q) |
| `kneel` | 34 q · 8,6 cm → 0 | 0 | 52 q · 8,5 cm → 42 q · 2,5 cm | 0 | 0 → 7 q · 4,9 cm | 0 | 41,4° (55 q) |
| `attack_alto` | 4 q · 9,5 cm → 0 | 0 | 0 | 0 | 4 q · 8,0 cm → 0 | 0 | 35,4° (28 q) |
| `attack_salto` | 0 | 0 | 0 | 0 | 23 q · 2,9 cm → 23 q · 2,9 cm | 0 | — |
| `attack_forte` | 0 | 13 q · 28,8 cm → 0 | 0 | 10 q · 16,5 cm → 8 q · 9,6 cm | 1 q · 0,0 cm → 0 | 3 q · 3,1 cm → 7 q · 14,6 cm | 59,5° (26 q) |
| `estocada` | 0 | 0 | 0 | 0 | 1 q · 5,2 cm → 1 q · 5,2 cm | 0 | — |

Lâmina dentro do corpo, somando os 15 clipes: 121 → 0 quadros; dentro do piso: 98 → 2.

**Nas passagens do jogo** (1229 quadros capturados do próprio jogo, com as poses dos 79 ossos lidas depois das molas e reproduzidas na malha; `22_espada_no_jogo.py`):

| Parte | No corpo (antes → depois) | No piso | Na capa movida pelas molas |
|---|---|---|---|
| Lâmina | 17 → 0 q | 37 → 0 q | 0 → 1 q |
| Guarda | 29 → 0 q | 56 → 54 q | 0 → 1 q |
| Pomo | 3 → 3 q | 67 → 67 q | 14 → 14 q |

**Correção** (`21_espada_corrigir.py`): em cada quadro, a menor rotação de `mao_d_arma` em torno do centro do punho que tira a espada do corpo e do piso (lâmina com 1 cm de folga), escolhida por programação dinâmica com custo de ângulo e de variação entre quadros, suavizada e conferida de novo com a medida exata. A rotação tem duas partes: inclinação da lâmina e giro da espada em torno do próprio eixo. Nos golpes a pegada não sai da base da entrada da janela ativa até o quadro seguinte ao de maior alcance: alcance, janelas e demais números do manifesto ficaram idênticos.

| Clipe | Inclinação máx. | Giro no próprio eixo máx. | Rotação total máx. | Variação máx. por quadro | Começa na base | Termina na base |
|---|---|---|---|---|---|---|
| `attack_1` | 1,9° | 17,6° | 17,6° | 1,9° | sim | sim |
| `attack_alto` | 35,4° | 11,2° | 35,4° | 11,6° | sim | sim |
| `attack_forte` | 40,0° | 45,0° | 59,5° | 5,3° | sim | sim |
| `block_hit` | 40,0° | 10,5° | 40,0° | 6,5° | não | não |
| `death` | 11,2° | 0,0° | 11,2° | 3,1° | sim | sim |
| `drink` | 4,7° | 33,8° | 33,7° | 1,9° | sim | não |
| `getup` | 39,1° | 45,0° | 58,9° | 6,6° | não | não |
| `kneel` | 35,7° | 33,0° | 41,4° | 5,3° | sim | não |
| `knockdown` | 40,0° | 45,0° | 59,5° | 9,1° | sim | não |
| `parry` | 0,0° | 0,0° | 0,0° | 0,0° | sim | sim |
| `roll` | 11,7° | 21,8° | 24,2° | 4,5° | não | sim |
| `walk` | 25,2° | 0,0° | 25,2° | 4,7° | não | não |

O que sobra e por quê:

- **Guarda e pomo no piso, no rolamento (6 q) e na morte (pose final):** nesses quadros a própria mão direita do clipe está dentro do piso: de 4 a 7 cm no rolamento (q10–14, mão apoiada no chão com a espada na vertical) e de 8 a 12 cm na morte (q84–98), com o centro do punho entre −3 e +1 cm do piso. Só sairia mexendo o braço, que é movimento do corpo. A parte enterrada fica escondida pelo piso.
- **Pomo no `attack_1`, 1 quadro (q15), 0,5 cm na coxa esquerda:** fica logo depois da janela ativa. Tirá-lo exige um salto de 25° da pegada num único quadro (no quadro anterior a mesma rotação cruza a perna); deixei como está em vez de criar um estalo.
- **Rolamento começa fora da base (11°):** o quadro 0 do clipe já cruzava a canela direita; a mistura de entrada do jogo leva a pegada até lá.
- **`drink` termina fora da base (giro de 34°):** a guarda roçava a coxa direita nos últimos quadros; a mistura de saída devolve.
- **Capa:** no jogo, com a capa movida pelas molas, a guarda não a cruza no andar; o pomo roça a capa em cerca de 3 quadros por passada, antes e depois. A correção não trata a capa no rolamento nem na morte (quem a move é a simulação). Uma primeira medida minha dizia 10 a 20 quadros de guarda na capa por trecho de andar: estava errada, lia a capa rígida (ver "Capa na morte").

Provas: `prova/heroi/pega-tabela.md`, `pega-piores-quadros-1.jpg` e `-2.jpg` (antes × depois na mesma vista), `pega-rolamento-tira-perfil-1/2.jpg` e `pega-rolamento-tira-tresq-1/2.jpg` (os 32 quadros do rolamento, linhas alternadas antes e depois).

## Frasco (M1 do parecer)

- O frasco "a um palmo do peito" dos vídeos por clipe era defeito das minhas provas: só o `drink` tinha chaves do osso `frasco`, e no Blender o osso herdava a pose que sobrava (o frasco na mão). No GLB instalado o frasco estava em repouso em todos os outros clipes (`scripts/heroi/glb_trilhas.py`). Agora `frasco` e `mao_d_arma` têm chave em todos os clipes.
- Havia um problema real por baixo: o assento antigo ficava sobre armadura que acompanha a coxa esquerda (até 61% de peso de `coxa_l`), e a frente do frasco era engolida pela armadura em 62 de 230 quadros amostrados (até 5,2 cm), principalmente na guarda e nos golpes.
- Assento novo (`26_frasco_assento.py`, escolhido entre 40 candidatos): na frente do cinto, 10° para a esquerda, centro a 1,06 m, embutido 12 mm na armadura, osso `frasco` filho de `pelve`. Em 230 quadros de 14 clipes: fica encostado em todos (folga máxima 0,4 cm, na morte) e é engolido em 3 (2 do rolamento encolhido, 1 do `attack_1`). No andar, na corrida e nos passos de guarda não cruza a perna.
- `drink.flask` no manifesto tem as mesmas chaves; o frasco vai do cinto à mão esquerda na mistura de entrada e fica na mão do primeiro ao último quadro (`prova/heroi/frasco-na-pocao.jpg`). Provas do assento: `prova/heroi/frasco-no-cinto.jpg` (perfil direito, perfil esquerdo, frente, três quartos e costas em idle, walk, run, idle_guarda, guarda_esq, attack_1 e roll).

## Capa na morte (M2 do parecer): é do código, não do GLB

- A capa do herói não vem de trilha do GLB. `render/actor_visual.gd`, função `bind_cloth` (linhas 191–228), cria um `SpringBoneSimulator3D` chamado `InerciaDosPanos` com as três cadeias `capa_*_1..4`, e `free_cloak_rotations` (linha 230) apaga de todas as animações as trilhas de rotação dessas 12 juntas. As trilhas que o GLB leva são o repouso.
- As molas ficam ligadas na morte; não há desligamento por estado. O que acontece é que elas são duras demais para a gravidade que têm: rigidez 4,4, arrasto 0,42, gravidade 0,70 (linhas 217–219), influência 1,0 (linha 226). Medido na captura do jogo, lendo as poses dentro do sinal `skeleton_updated`: enquanto o tronco dobra e cai (quadros 12 a 36 da morte), as juntas da capa se afastam do repouso só de 2° a 6° em média; no rolamento chegam a 14° em média e 46° no pico; na corrida, 5° em média e 19° no pico. Ou seja, a capa acompanha as costas quase como placa, que é o que o crítico viu.
- O que resolveria, no código: gravidade maior e rigidez menor enquanto `state == "death"` (e talvez no `roll`), ou colisão das cadeias com costas e pernas. Se a decisão for outra (não apagar as trilhas da capa na morte e desligar a mola nesse estado), eu asso no GLB uma capa simulada para esse clipe; hoje ela seria apagada na carga.
- Nota de método: fora do sinal `skeleton_updated`, `get_bone_global_pose` devolve a pose sem as molas (desvio 0,0° em todo trecho). A minha primeira captura desta passada lia assim.

## Ponta da espada no andar (menor 1 do parecer)

No `walk` a pegada deixa a ponta cair quando o braço vai à frente (`24_andar_ponta.py`): até 25,2° em torno do eixo horizontal perpendicular à lâmina, nada quando a lâmina já aponta para baixo. A elevação da lâmina ia de -42° a +32° (média -8°) e passou a ir de -42° a +7° (média -16°); no parado ela fica a −12°. É um laço: a correção é periódica e não volta à base no quadro 0; a passagem para a pegada dos golpes e da corrida é a mistura normal do jogo. Antes × depois: `prova/heroi/pega-andar-antes-mosaico.jpg` × `walk-mosaico.jpg`.

## Conjunto de movimentos

Erro de transferência = `transferir.py` contra o clipe (FBX sem pele). Ponta a ponta = `heroi.glb` final reimportado contra o FBX original, em todo quadro que cai numa chave do clipe (`scripts/heroi/14_conferir_glb.py`): 65 juntas, ou 45 nos clipes com o punho imposto (os 20 ossos dos dedos da mão direita saem da conta; neles o desvio é de 12 a 15 cm, que é a própria mão fechando).

| Animação | Clipe do Mixamo (arquivo) | Trecho (quadros) | Velocidade | Duração | Erro de transferência | Ponta a ponta |
|---|---|---|---|---|---|---|
| `idle` | Male Standing Idle 01 (`heroi__65__Male_Standing_Idle_01.fbx`) | 0–133 | ×1,000 | 4,433 s | 0,080 mm | 0,229 mm |
| `walk` | Standard Walk (`heroi__60__Standard_Walk.fbx`) | 0–35 | ×1,000 | 1,167 s | 0,080 mm | 0,219 mm |
| `run` | Running With A Sword In The Right Hand (`heroi__63__Running_With_A_Sword_In_The_Right_Hand.fbx`) | 0–24 | ×1,000 | 0,800 s | 0,056 mm | 0,178 mm |
| `run_stop` | Fast Stop From Full Run (`heroi__75__Fast_Stop_From_Full_Run.fbx`) | 0–27 | ×1,125 | 0,800 s | 0,073 mm | 0,215 mm |
| `roll` | Quick Roll Eveade To Run (`heroi__23__Quick_Roll_Eveade_To_Run.fbx`) | 3–38 | ×1,129 | 1,033 s | 0,079 mm | 0,193 mm |
| `attack_1` | Sword And Shield Downward Slash (`heroi__07__Sword_And_Shield_Downward_Slash.fbx`) | 6–44 | ×1,118 | 1,133 s | 0,080 mm | 0,217 mm |
| `attack_2` | Sword And Shield Cross Slash (`heroi__05__Sword_And_Shield_Cross_Slash.fbx`) | 3–47 | ×1,128 | 1,300 s | 0,080 mm | 0,155 mm |
| `hit` | Sword And Shield Head Impact (`heroi__12__Sword_And_Shield_Head_Impact.fbx`) | 0–21 | ×1,000 | 0,700 s | 0,070 mm | 0,208 mm |
| `death` | Sword And Shield Falling Forward Death (`heroi__14__Sword_And_Shield_Falling_Forward_Death.fbx`) | 0–112 | ×1,143 | 3,267 s | 0,080 mm | 0,216 mm |
| `drink` | Male Drinking (`heroi__26__Male_Drinking.fbx`) | 62–166 | ×1,143 | 3,033 s | 0,048 mm | 0,160 mm |
| `walk_guarda` | Sword And Shield Walk (`heroi__02__Sword_And_Shield_Walk.fbx`) | 0–33 | ×1,000 | 1,100 s | 0,064 mm | 0,151 mm |
| `idle_guarda` | Sword And Shield Idle (`heroi__01__Sword_And_Shield_Idle.fbx`) | 0–76 | ×1,000 | 2,533 s | 0,058 mm | 0,152 mm |
| `guarda_esq` | Sword And Shield Left Strafe Walk (`heroi__66__Sword_And_Shield_Left_Strafe_Walk.fbx`) | 0–39 | ×1,000 | 1,300 s | 0,060 mm | 0,154 mm |
| `guarda_dir` | Sword And Shield Right Strafe Walk (`heroi__67__Sword_And_Shield_Right_Strafe_Walk.fbx`) | 0–34 | ×1,000 | 1,133 s | 0,066 mm | 0,161 mm |
| `guarda_re` | Sword And Shield Backward Walk (`heroi__68__Sword_And_Shield_Backward_Walk.fbx`) | 0–38 | ×1,000 | 1,267 s | 0,060 mm | 0,151 mm |
| `parry` | Blocking Outward (`heroi__80__Blocking_Outward.fbx`) | 5–40 | ×1,129 | 1,033 s | 0,058 mm | 0,140 mm |
| `block_hit` | Block Reaction (`heroi__81__Block_Reaction.fbx`) | 0–32 | ×1,143 | 0,933 s | 0,076 mm | 0,178 mm |
| `knockdown` | Male Knocked Down From A Punch (`heroi__82__Male_Knocked_Down_From_A_Punch.fbx`) | 0–58 | ×1,137 | 1,700 s | 0,080 mm | 0,198 mm |
| `getup` | Getting Up From Back (`heroi__85__Getting_Up_From_Back.fbx`) | 76–196 | ×1,143 | 3,500 s | 0,079 mm | 0,253 mm |
| `kneel` | Standing To Kneeling Down (`heroi__86__Standing_To_Kneeling_Down.fbx`) | 8–83 | ×1,136 | 2,200 s | 0,077 mm | 0,181 mm |
| `attack_alto` | Thrust And Slash With Blade (`heroi__88__Thrust_And_Slash_With_Blade.fbx`) | 3–82 | ×1,145 | 2,300 s | 0,080 mm | 0,192 mm |
| `attack_salto` | Sword And Shield Jump Attack (`heroi__10__Sword_And_Shield_Jump_Attack.fbx`) | 0–70 | ×1,148 | 2,033 s | 0,079 mm | 0,156 mm |
| `attack_forte` | Sword And Shield Power Slash (`heroi__06__Sword_And_Shield_Power_Slash.fbx`) | 0–73 | ×1,141 | 2,133 s | 0,080 mm | 0,151 mm |
| `estocada` | Upward Weapon Thrust (`heroi__87__Upward_Weapon_Thrust.fbx`) | 3–62 | ×1,135 | 1,733 s | 0,079 mm | 0,191 mm |

Todos abaixo de 1 mm (pior: 0,253 mm). Nos clipes acelerados só alguns quadros caem exatamente numa chave do clipe; nos demais a pose é a interpolação linear entre duas chaves vizinhas (o que um motor faz ao tocar o clipe mais rápido). Contra a interpolação própria do Blender no FBX, o desvio entre chaves chega a 11,5 mm no quadro mais rápido; não há pose de referência entre chaves.

Por que cada um:

- **idle**: *Male Standing Idle 01*, ereto. O laço do clipe não fecha (1,9° entre o último e o primeiro quadro): os 10 últimos quadros recebem a mistura que a ordem permite.
- **walk**: *Standard Walk*, ereto, 1,54 m/s. Deslize com a cápsula em velocidade constante: 2,6 cm e 3,9 cm por apoio.
- **run**: *Running With A Sword In The Right Hand*, 3,67 m/s. Deslize 2,6 cm e 3,4 cm.
- **run_stop** (novo): *Fast Stop From Full Run* inteiro, ×1,125. Entra a 3,65 m/s (o `run` vai a 3,67), percorre 0,80 m pela curva da raiz em 0,80 s; o pé esquerdo finca no quadro 5 e o direito no 13. Termina ereto, com o pé esquerdo 0,57 m à frente do direito. O *Running Forwards To Standing Idle* (74) ficou de fora: entra a 4,3–4,8 m/s (mais rápido que a corrida do jogo), leva 1,73 s e 2,81 m, para com um salto de pés juntos e mantém o braço esquerdo erguido (mão a 1,26–1,41 m) do começo ao fim.
- **roll**: *Quick Roll Eveade To Run* (grafia do Mixamo), quadros 3 a 38, 4,85 m, i-frames de 0,21 a 0,74 s. **Mantido.** O *Action Move Running And Rolling* (76) não serve: começa com 0,3 s parado, rola para o lado (4,26 m para a esquerda e 1,27 m para trás, direção média de 100°), e com a espada na mão a lâmina fica sob o piso em 22 quadros (até 50,8 cm) e cruza perna, tronco e cabeça (até 7,2 cm). No atual, antes da correção da pegada, a lâmina cruzava a cabeça e a canela em 6 quadros (até 6,8 cm) e o piso em 3 (até 8,0 cm); com a correção, zero.
- **attack_1**: *Sword And Shield Downward Slash*, quadros 6 a 44. Janela ativa 0,300–0,467 s, alcance 1,99 m (pedido: ≥ 1,70), pico de 49,5 m/s. Os 6 primeiros quadros foram cortados para o golpe chegar antes de o Guardião tirar o pé (com o clipe inteiro o teste dava 49/50).
- **attack_2**: *Sword And Shield Cross Slash*, quadros 3 a 47. Janela 0,533–0,733 s, alcance 2,03 m (pedido: ≥ 1,57). `chain_cut_s` do attack_1 = 1,067 s: o corte acontece com o primeiro golpe já de volta à guarda, porque os pés dos dois clipes só coincidem ali.
- **hit**: *Sword And Shield Head Impact* inteiro, no lugar, com curva de raiz nula para o jogo não aplicar recuo por código. O *Blocked Impact* (72) é uma reação agachada atrás do escudo (quadril a 0,51 m): não substitui.
- **death**: *Sword And Shield Falling Forward Death*, quadros 0 a 112. **Mantido.** A lâmina entrava no piso em 25 quadros (até 8,9 cm) antes da correção da pegada; com ela, zero. O único outro clipe de morte da pasta, *Falling Back Death* (13), deixa a lâmina 36,3 cm dentro do piso em 17 quadros.
- **drink**: *Male Drinking*, quadros 62 a 166. O frasco fica rígido na mão esquerda do primeiro ao último quadro. Cura em 1,69 s. O catálogo não tem um beber mais curto.
- **walk_guarda**: *Sword And Shield Walk* como veio, 1,48 m/s.
- **idle_guarda**: *Sword And Shield Idle* como veio. Já usado pelo controlador (commit `4ca4ab2`) com a mira travada e na saída dos golpes e do impacto.
- **guarda_esq, guarda_dir, guarda_re** (novos): *Sword And Shield Left Strafe Walk*, *Right Strafe Walk* e *Backward Walk*, inteiros, velocidade ×1, laço fechado sem mistura (emenda do clipe abaixo de 0,005°). Ver a seção seguinte.
- **run_start: ausente.** O controlador o trata como opcional.
- Baixados e não usados: *Backward Run* (69), *Left/Right Run Strafe* (70, 71), *Blocked Impact* (72), *Hilt Melee* (73, golpe curto de pomo, 1,0 s; alcance não medido), 74 e 76.

## Passos de guarda: o que o controlador deve ler

Os três são laços no lugar, na postura de guarda, com o corpo voltado para a frente (para o alvo) e os pés andando no sentido indicado. Em `heroi_anims.json`, `animations.<clipe>`:

| Clipe | `direction` | `stick` | `speed` (m/s) | `cycle_duration_s` | `phase_zero_contact` | `right_contact_phase` | Deslize no clipe (pé E / pé D) |
|---|---|---|---|---|---|---|---|
| `walk_guarda` | `forward` | `[0, -1]` | 1,476 | 1,100 | `left` | 0,52 | 2,3 cm / 1,8 cm |
| `guarda_esq` | `left` | `[-1, 0]` | 1,070 | 1,300 | `left` | 0,44 | 0,6 cm / 14,4 cm |
| `guarda_dir` | `right` | `[1, 0]` | 1,209 | 1,133 | `left` | 0,41 | 0,3 cm / 1,5 cm |
| `guarda_re` | `back` | `[0, 1]` | 1,116 | 1,267 | `left` | 0,47 | 8,5 cm / 5,9 cm |

- `stick` usa a convenção de `commands.move`: x = +1 para a direita, y = +1 para trás, no referencial do herói que encara o alvo. O clipe certo é o de `stick` mais próximo do comando.
- `speed` é a velocidade da cápsula no sentido de `direction`, medida do deslocamento real do quadril no clipe (`stride_m` ÷ `cycle_duration_s`). Com ela o pé não desliza além do que o próprio clipe desliza (última coluna, medida na base dos dedos; no passo à esquerda o pé direito se desloca 14 cm rente ao piso no próprio clipe).
- Todos os laços começam no contato do pé esquerdo (fase 0); `right_contact_phase` é a fase normalizada do contato do pé direito. Os ciclos têm durações diferentes: ao trocar de um para outro, preservar a fase normalizada, como `walk` ↔ `run` (`locomotion_sync.walk_run`).
- Não aplicar `redirect_stride` (`combat/hero_feet.gd:73`, chamado por `actor_pose.gd:117–119`) a estes três: os pés já andam na direção do deslocamento. Ele só faz sentido para o `walk_guarda` usado fora do eixo.
- Diagonais: não há clipe diagonal. Ou o clipe do eixo dominante, ou a mistura de dois por peso (os dois na mesma fase normalizada).
- Misturas em `recommended_blend_s`, nas chaves que `hero.gd:135` monta depois de tirar o sufixo `_guarda` da origem e do destino: `idle->guarda_*` 0,2 s, `guarda_*->idle` 0,3 s, `walk->guarda_*` e `guarda_*->walk` 0,2 s, entre passos de guarda 0,25 s.
- Para o código aceitar: incluir os três em `OPTIONAL_CLIPS` e `LOCOMOTION` (`combat/hero.gd:18` e `:20`), escolher em `select_gait` (`:249`) e incluí-los no ramo de deslocamento por `speed` (`:217`).
- `run_stop`: `duration`, `travel`, curva `root_motion`, `entry_phase` 0, `entry_speed_m_s`, `plant_frame`, `braking_frames`; `locomotion_sync.run_stop_entry_phase` = 0 e `optional_brake` = `run_stop`. O controlador atual já o usa sem mudança.

## Clipes do confronto (quarta passada)

| Clipe | Clipe do Mixamo | Trecho (quadros) | Velocidade | Duração | Marcas no manifesto |
|---|---|---|---|---|---|
| `parry` | Blocking Outward (`heroi__80__Blocking_Outward.fbx`) | 5–40 | ×1,129 | 1,03 s | `contact_s` 0,32 |
| `block_hit` | Block Reaction (`heroi__81__Block_Reaction.fbx`) | 0–32 | ×1,143 | 0,93 s | `impact_s` 0,09 |
| `knockdown` | Male Knocked Down From A Punch (`heroi__82__Male_Knocked_Down_From_A_Punch.fbx`) | 0–58 | ×1,137 | 1,70 s | `ground_s` 0,91, `settled_s` 1,47 |
| `getup` | Getting Up From Back (`heroi__85__Getting_Up_From_Back.fbx`) | 76–196 | ×1,143 | 3,50 s | `upright_s` 2,74, `actionable_s` 3,18 |
| `kneel` | Standing To Kneeling Down (`heroi__86__Standing_To_Kneeling_Down.fbx`) | 8–83 | ×1,136 | 2,20 s | `settled_s` 1,64 |

**Por que cada um**

- **parry** = *Blocking Outward* (80): o braço da espada sobe, cruza à frente do rosto e desvia para fora; com a espada na mão a lâmina passa na horizontal à altura do rosto, da esquerda para a direita. O corte começa no quadro 5, em que a lâmina está na orientação da guarda (57° de elevação). `contact_s` é o instante de maior velocidade da lâmina no desvio. O trio de bloqueio (77/78/79) é levantar escudo, não desvio com a espada; ficou de fora.
- **block_hit** = *Block Reaction* (81): braços e lâmina erguidos à frente do rosto, recuo de 14 cm do quadril e volta, pés quase no lugar. O *Blocked Impact* (72) é agachado atrás do escudo (quadril a 0,51 m): não serve a partir da guarda.
- **knockdown** = *Male Knocked Down From A Punch* (82): parte de uma postura de luta com o quadril virado como na guarda (−54°), cai de costas, 1,01 m para trás e 0,22 m para a direita.
- **getup** = *Getting Up From Back* (85), quadros 76 a 196: é o levantar que casa com o fim da queda (os dois de costas, corpo estendido). Os 76 primeiros quadros do clipe são o corpo parado no chão e saíram: quem quiser o herói caído por mais tempo segura o último quadro do `knockdown`. O *Getting Up From Being Knocked Down* (84) é mais rápido (2,4 s) mas começa com o tronco apoiado nos cotovelos: 33 cm de diferença média das juntas contra 25 cm. O *Knocked Down To Stomach* (83) cai de bruços e não tem levantar correspondente na pasta.
- **kneel** = *Standing To Kneeling Down* (86): na prática é agachar sobre os calcanhares com as mãos nos joelhos, não um joelho no chão. Parte da postura do `idle` (7,7 cm de diferença média), não da guarda: entrar pelo `idle`.

**O que o controlador deve ler** (`heroi_anims.json`, `animations.<clipe>`; tempos em segundos do clipe já na velocidade final)

| Clipe | Chaves | Significado |
|---|---|---|
| `parry` | `duration`, `contact_s` | o aparo acontece em `contact_s`; antes é preparação, depois recuperação para a guarda |
| `block_hit` | `duration`, `impact_s` | o golpe chega em `impact_s`; alinhar com o contato do chefe |
| `knockdown` | `duration`, `ground_s`, `settled_s`, `travel`, `root_motion`, `root_motion_lateral`, `ends_lying`, `next` | o quadril encosta no chão em `ground_s` e o corpo assenta em `settled_s`; o último quadro pode ficar parado pelo tempo que se quiser; depois vem `getup` |
| `getup` | `duration`, `upright_s`, `actionable_s`, `travel`, `root_motion`, `root_motion_lateral`, `root_yaw_offset_deg`, `starts_lying` | de pé em `upright_s`; pode voltar a agir em `actionable_s` |
| `kneel` | `duration`, `settled_s`, `hold_last_frame` | assentado em `settled_s`; o último quadro fica parado |

- **Raiz de `knockdown` e `getup`:** `root_motion.curve_time_s_distance_m` é o deslocamento para a frente (negativo = para trás), na convenção que o jogo já lê; `root_motion_lateral.curve_time_s_distance_m` é o deslocamento para a direita do herói, chave nova que o código atual ignora. Com as duas, o corpo deitado do fim da queda cai no mesmo lugar do começo do levantar (o quadril fica sobre a raiz nos dois clipes). Queda: -1,01 m para a frente e 0,22 m para a direita. Levantar: 0,66 m e -0,20 m.
- **`root_yaw_offset_deg` do `getup` = 13:** o clipe inteiro foi girado 13° em torno da vertical para o corpo deitado apontar para o mesmo lado do fim da queda. Por isso ele termina com o quadril a −38° (a guarda fica a −55°); a mistura de saída cobre os 17°.
- **Misturas** (`recommended_blend_s`, nas chaves que `hero.gd` monta sem o sufixo `_guarda`): `idle->parry` 0,1 s, `parry->idle` 0,2 s, `idle->block_hit` 0,1 s, `block_hit->idle` 0,2 s, `idle->knockdown` e `hit->knockdown` 0,1 s, `knockdown->getup` 0,3 s, `getup->idle` 0,3 s, `idle->kneel` 0,3 s.
- **`grip_correction`:** informativo; a rotação da pegada e do pulso já está assada no GLB.

**Encaixe das poses nas junções** (diferença das juntas, na raiz)

| Passagem | Diferença média | Pés | Observação |
|---|---|---|---|
| `idle_guarda` → `parry` | 36 cm | 42 e 45 cm | a guarda é de lado (quadril a −55°) e o aparo é de frente (+1°): os pés trocam de lugar na mistura |
| `idle_guarda` → `block_hit` | 37 cm | 9 e 11 cm | pés quase no lugar; o tronco gira 46° e os braços sobem |
| `idle_guarda` ou `hit` → `knockdown` | 22 cm | 11 e 24 cm | |
| `knockdown` → `getup` | 23,5 cm | 36 e 20 cm | mesmos lugar e rumo do corpo; braços e uma perna em posições diferentes (pior: canela direita, 47,5 cm) |
| `getup` → `idle_guarda` | 31 cm | 20 e 33 cm | |
| `idle` → `kneel` | 7,7 cm | 16 e 6 cm | a partir do `idle_guarda` seriam 34 cm |

**Espada contra corpo e piso nos clipes novos** (mesma medida exata; antes = clipe cru com a mão fechada, depois = instalado)

| Clipe | Lâmina no corpo (antes → depois) | Lâmina no piso | Guarda no corpo | Guarda no piso | Pomo no corpo | Pomo no piso | Pegada (inclinação / giro) | Pulso |
|---|---|---|---|---|---|---|---|---|
| `parry` | 0 | 0 | 0 | 0 | 1 q · 4,1 cm → 1 q · 4,1 cm | 0 | 0,0° / 0,0° | — |
| `block_hit` | 29 q · 5,8 cm → 0 | 0 | 29 q · 3,2 cm → 14 q · 0,8 cm | 0 | 0 | 0 | 40,0° / 10,5° | — |
| `knockdown` | 4 q · 4,2 cm → 0 | 6 q · 37,9 cm → 0 | 0 | 0 | 0 | 17 q · 12,9 cm → 17 q · 12,9 cm | 40,0° / 45,0° | — |
| `getup` | 44 q · 8,7 cm → 0 | 51 q · 46,4 cm → 2 q · 1,2 cm | 28 q · 0,8 cm → 0 | 59 q · 17,0 cm → 53 q · 10,3 cm | 0 | 64 q · 16,5 cm → 67 q · 18,0 cm | 39,1° / 45,0° | 23,8° |
| `kneel` | 34 q · 8,6 cm → 0 | 0 | 52 q · 8,5 cm → 42 q · 2,5 cm | 0 | 0 → 7 q · 4,9 cm | 0 | 35,7° / 33,0° | 25,0° |

- Lâmina dentro do corpo: zero nos cinco. No piso: só o `getup`, 2 quadros, 1,2 cm (a ponta encosta no instante em que a mão direita empurra o chão; cru, eram 51 quadros e até 46 cm).
- `getup` e `kneel` pediam 62° e 66° de rotação da espada, mais do que um punho faz. A pegada ficou em até 40° e o resto foi para o pulso direito (`mao_r`, `28_pulso.py`): 23,8° e 25,0°, sem tocar cotovelo nem ombro. "Giro" é a espada girando em torno do próprio eixo dentro da mão.
- No fim do `knockdown` e no começo do `getup` a espada fica apontada para cima na mão do herói deitado: com a mão no nível do piso, deitá-la a enterraria.
- Sobras: guarda e pomo no piso enquanto a mão direita está apoiada no chão (`knockdown` e `getup`); a guarda roça a coxa direita no `kneel` (até 2,5 cm, 1,5 cm na pose final) e os dedos da mão esquerda no `block_hit` (até 0,8 cm); pomo 1 quadro na coxa no fim do `parry`.

**O que eu procuraria no Mixamo** (nomes não conferidos no catálogo)

1. Um aparo que parta da guarda de lado do *Sword And Shield*: buscaria "parry" e "deflect" nesse pacote. O *Blocking Outward* funciona, mas troca os pés de lugar ao entrar e sair da guarda.
2. Ajoelhar com um joelho no chão, se for essa a imagem do fim: buscaria "kneel" (por exemplo "Kneeling Down", "Stand To Kneel").
3. Um levantar de costas mais curto que termine em guarda, se 3,5 s for demais para o ritmo da luta.

Provas: `prova/heroi/<clipe>.mp4` e `<clipe>-mosaico.jpg` (frente, perfil e vista do jogo) dos cinco, e `prova/heroi/confronto-tabela.md`.

## Golpes do confronto (quinta passada)

| Clipe | Clipe do Mixamo | Trecho (quadros) | Duração | Janela ativa | Contato | Alcance: à frente / radial / desde o início | Ponta na janela: máx / mín | Raiz |
|---|---|---|---|---|---|---|---|---|
| `attack_alto` | Thrust And Slash With Blade (`88`) | 3–82 | 2,30 s | 1,07–1,30 s | 1,20 s | 1,04 / 1,46 / 2,09 m | 2,19 / 1,17 m | vai 1,07 m e volta |
| `attack_salto` | Sword And Shield Jump Attack (`10`) | 0–70 | 2,03 s | 0,90–1,13 s | 1,00 s | 1,44 / 1,59 / 4,44 m | 2,94 / 0,19 m | 3,58 m à frente |
| `attack_forte` | Sword And Shield Power Slash (`06`) | 0–73 | 2,13 s | 1,13–1,27 s | 1,23 s | 1,21 / 1,23 / 1,98 m | 1,85 / 0,10 m | 1,02 m à frente |
| `estocada` | Upward Weapon Thrust (`87`) | 3–62 | 1,73 s | 0,40–0,63 s | 0,57 s | 1,52 / 1,67 / 2,58 m | 1,70 / 1,36 m | vai 1,18 m e volta |

Altura da ponta nos seis golpes do herói (topo do elmo: 1,80 m; ponta em guarda: 1,62 m):

| Clipe | Ponta mais alta na janela ativa | Altura da ponta no maior alcance | Alcance à frente | Alcance radial |
|---|---|---|---|---|
| `attack_1` | 1,64 m | 1,07 m | 1,99 m | 2,07 m |
| `attack_2` | 2,42 m | 1,22 m | 2,03 m | 2,04 m |
| `attack_alto` | 2,19 m | 1,84 m | 1,04 m | 1,46 m |
| `attack_salto` | 2,94 m | 1,11 m | 1,44 m | 1,59 m |
| `attack_forte` | 1,85 m | 0,45 m | 1,21 m | 1,23 m |
| `estocada` | 1,70 m | 1,54 m | 1,52 m | 1,67 m |

**Por que cada um**

- **`attack_alto` = *Thrust And Slash With Blade* (88), e não o 08 nem o 87.** Medi os dois pedidos e nenhum passa da cabeça: no *High Attack* (08) a ponta chega a 1,85 m por um quadro (é um giro que parte da pose de corrida, anda 2,66 m à frente e 1,09 m para o lado); no *Upward Weapon Thrust* (87) chega a 1,73 m (estocada na altura do rosto). O 88 tem três batidas, estocada, corte de lado e corte ascendente, e na terceira a ponta sobe de 1,17 a 2,19 m, com os braços abertos: é o arco que mais sobe de pé e o que se lê de costas. `active` é o corte ascendente; as três batidas estão em `hits`.
- **Teto de pé:** nenhum clipe de pé da pasta leva a ponta acima de 2,4 m; o `attack_2` que já existia chega a 2,42 m na janela dele. Para a máscara do chefe entre 2 e 3,5 m, de pé só se alcança a faixa de baixo. Acima disso, só o `attack_salto` (2,94 m).
- **`attack_salto` = *Sword And Shield Jump Attack* (10) inteiro. Serve.** Duas passadas, salto com a espada nas duas mãos acima da cabeça e corte de cima a baixo; pousa agachado com a lâmina 19 cm acima do piso no ponto mais baixo e termina na pose da guarda (0,3 cm de diferença). Zero quadros de lâmina no corpo ou no piso, sem correção de pegada.
- **`attack_forte` = *Sword And Shield Power Slash* (06) inteiro.** Arma o golpe atrás do ombro, dá um salto curto e desce a espada até o chão, terminando de joelho dobrado; 1,13 s de preparação e 1,02 m de avanço. Começa e termina na guarda (4,6 cm).
- **`estocada` = *Upward Weapon Thrust* (87).** Passo longo à frente com a ponta entre 1,36 e 1,70 m, e volta ao lugar.

**Batidas do `attack_alto`** (`hits`)

| Batida | Janela | Alcance: à frente / radial / desde o início | Altura da ponta | Pico de velocidade |
|---|---|---|---|---|
| `thrust` | 0,43–0,60 s | 1,57 / 1,64 / 2,50 m | 0,75–1,36 m | 14,9 m/s |
| `side_slash` | 0,77–1,00 s | 1,55 / 1,58 / 2,62 m | 1,17–1,36 m | 21,8 m/s |
| `rising_cut` | 1,07–1,30 s | 1,04 / 1,46 / 2,09 m | 1,17–2,19 m | 22,8 m/s |

**O que o código deve ler** (`heroi_anims.json`, `animations.<clipe>`)

- As chaves dos golpes atuais: `duration`, `anticipation`, `active`, `recovery`, `impact_frame`, `reach`, `half_angle`, `shape`, `tip_speed_peak_m_s`, `chain_window` (vazia), `chains_to` (nulo), e `root_motion` com `travel`.
- **`tip_height_max_m`**, `tip_height_min_m` e `tip_height_at_reach_m`: altura da ponta na janela ativa (maior, menor e no quadro de maior alcance). Também nos dois golpes antigos.
- **`tip_path_m`**: a ponta na janela ativa, quadro a quadro, como `[tempo, frente, direita, altura]` em metros, no espaço do herói naquele instante. É o dado para pôr volume de acerto na cabeça e nas mãos do chefe.
- **`contact_s`**: instante de maior velocidade da ponta dentro da janela.
- **`reach` é medido à frente e a partir da posição do herói naquele instante**, porque a cápsula acompanha o quadril pela curva `root_motion`. `reach_radial_m` é a distância horizontal máxima da ponta ao eixo do herói; `reach_from_start_m` é o alcance à frente contado do lugar onde o golpe começou.
- `templo.gd:313` descarta contato a mais de `reach` + 5,5 cm do herói, medido em distância horizontal em qualquer direção. Como `reach` é só para a frente, um contato lateral legítimo cai fora: para os golpes novos o limite certo é `reach_radial_m`.
- **`attack_salto`**: `takeoff_s` 0,43, `apex_s` 0,77, `contact_s` 1,00, `land_s` 1,07, `crouch_lowest_s` 1,33; `jump_height_m` 0,86 (o quadril sobe a 1,76 m); `travel_at_takeoff_m` 1,07, `travel_at_contact_m` 2,86, `travel_at_land_m` 3,13, `travel` 3,58. O salto está na pose: a cápsula anda no chão pela curva e o corpo sobe sozinho. No contato, a ponta está 4,24 m à frente de onde o golpe começou, a 1,96 m de altura; o alcance máximo desde o início é 4,44 m, com a ponta já a 1,11 m.
- **`attack_alto` e `estocada`**: a curva `root_motion` vai e volta (`lunge_m` 1,07 e 1,18 m, pico em `lunge_peak_s`); `travel` fica perto de zero. Quem ler só `travel` deixa o corpo parado e os pés deslizando.
- **`attack_alto`**: se a estocada e o corte de lado também devem acertar, ler `hits` (cada item com `active`, `reach`, alturas e `tip_path_m`).
- **Misturas** (`recommended_blend_s`): `idle->attack_alto` 0,15, `idle->estocada` 0,15, `idle->attack_forte` 0,13, `idle->attack_salto` 0,2, `run->attack_salto` 0,13, `walk->attack_salto` 0,2; saídas `attack_alto->idle`, `estocada->idle` e `attack_forte->idle` 0,2, `attack_salto->idle` 0,15.
- `combat/hero.gd:31` (`ATTACK_FALLBACKS`) já usa estes quatro nomes; com os clipes no GLB, `offers()` passa a devolvê-los. Não capturei o jogo com eles: a ligação ao sequenciador é do agente de código.

**Encaixe das poses** (diferença média das juntas; pés esquerdo e direito)

| Passagem | Diferença | Pés |
|---|---|---|
| `idle_guarda` → `attack_forte` e volta | 4,6 cm | 6 e 6 cm |
| `idle_guarda` → `attack_alto` / volta | 15,0 / 16,1 cm | 2 e 7 / 5 e 5 cm |
| `idle_guarda` → `estocada` / volta | 15,7 / 16,1 cm | 10 e 5 / 7 e 4 cm |
| `idle_guarda` → `attack_salto` | 39,9 cm | 58 e 12 cm |
| `run` → `attack_salto` | 14,7 cm no melhor quadro da corrida, 36,1 no pior | 9 e 18 cm |
| `attack_salto` → `idle_guarda` | 0,3 cm | 0 e 0 cm |

O `attack_salto` começa na pose de corrida do pacote *Sword And Shield* (quadril de frente, um pé no ar): entra melhor vindo do `run`. A partir da guarda parada, os pés trocam de lugar na mistura (58 cm o esquerdo).

**Espada contra corpo e piso** (antes = clipe cru; depois = instalado)

| Clipe | Lâmina no corpo (antes → depois) | Lâmina no piso | Guarda no corpo | Guarda no piso | Pomo no corpo | Pomo no piso | Pegada (inclinação / giro) |
|---|---|---|---|---|---|---|---|
| `attack_alto` | 4 q · 9,5 cm → 0 | 0 | 0 | 0 | 4 q · 8,0 cm → 0 | 0 | 35,4° / 11,2° |
| `attack_salto` | 0 | 0 | 0 | 0 | 23 q · 2,9 cm → 23 q · 2,9 cm | 0 | 0,0° / 0,0° |
| `attack_forte` | 0 | 13 q · 28,8 cm → 0 | 0 | 10 q · 16,5 cm → 8 q · 9,6 cm | 1 q · 0,0 cm → 0 | 3 q · 3,1 cm → 7 q · 14,6 cm | 40,0° / 45,0° |
| `estocada` | 0 | 0 | 0 | 0 | 1 q · 5,2 cm → 1 q · 5,2 cm | 0 | 0,0° / 0,0° |

- Lâmina: zero quadros no corpo e no piso nos quatro. No `attack_forte` ela termina deitada no chão, 0,3 cm acima dele (cru, ficava 13 quadros enterrada até 28,8 cm).
- No `attack_forte` a mão direita do clipe chega ao nível do piso: guarda e pomo ficam dentro dele em 8 e 7 quadros. Levantar a lâmina empurrou o pomo para baixo (de 3,1 para 14,6 cm).
- Nestes golpes a pegada não fica presa na janela ativa, como ficou nos dois antigos: no `attack_forte` ela já gira 10° a 25° durante o corte, e no `attack_alto` até 20° no começo do corte ascendente. Alcance, alturas e trajetória do manifesto foram medidos depois da correção.
- `attack_salto`: o pomo encosta na mão esquerda em 23 quadros (até 2,9 cm): é a pegada de duas mãos do salto. `estocada`: o pomo entra 5,2 cm no quadril em 1 quadro; tirar isso pedia 25° de rotação da pegada durante a estocada, então ficou.

**Ficaram fora, medidos:** *High Attack* (08; giro vindo da corrida, 2,66 m à frente e 1,09 m para o lado, ponta a 1,85 m) e *One Handed Sword Combo Attack* (18; três cortes em 4,5 s, ponta a 2,31 m, 1,14 m de avanço). Os dois servem como variedade se o sequenciador pedir.

**O que eu procuraria no Mixamo para um golpe que suba de verdade** (nomes não conferidos): um corte de baixo para cima com a espada de uma mão ("upward slash", "uppercut"), e um segundo ataque saltando ("jump attack", "jumping slash") para variar o golpe de fim.

Provas: `prova/heroi/{attack_alto,attack_salto,attack_forte,estocada}.mp4` e `-mosaico.jpg` (frente, perfil e vista do jogo), e `prova/heroi/golpes-tabela.md`.

## Defeitos conhecidos (medidos)

1. **Rolamento**: resolvido para a lâmina (corpo e piso). Guarda e pomo ainda entram no piso em 6 quadros, porque a mão do clipe está dentro dele (ver "Espada contra corpo, capa e piso").
2. **Morte**: resolvido para a lâmina. Guarda e pomo ficam no piso na pose final, pelo mesmo motivo; e a capa quase não dobra na queda (molas do jogo; ver "Capa na morte").
3. **Da guarda para o parado**: com o código novo, a volta do golpe para o `idle_guarda` não desliza (0,7 cm medidos na captura; eram 37 cm). Quando a guarda relaxa para o `idle` ereto, de pés juntos, os pés mudam de lugar sem dar passo: 25 a 30 cm depois dos golpes e até 55 cm depois do impacto, em 0,2 a 0,4 s. Não há clipe de transição na pasta.
4. **Mira travada**: o controlador (commit `0923dad`) já usa `guarda_esq`, `guarda_dir` e `guarda_re`.
5. **Fim da parada da corrida**: o `run_stop` termina com um pé 0,57 m à frente do outro; a mistura de 0,3 s para o `idle` junta os pés (26 a 31 cm) sem passo.
6. **Arrancada**: sem clipe de partida, a mistura de 0,2 s do parado para o andar desliza os pés 12 a 18 cm.
7. **Tempos**: attack_1 1,13 s, attack_2 1,30 s, roll 1,03 s e 4,85 m, drink 3,03 s, death 3,27 s. São os tempos dos clipes, já acelerados até o limite.
8. A capa é movida pelas molas do jogo, sem colisão. Nos vídeos por clipe do Blender ela aparece rígida.
9. **Aparo**: o `parry` é de frente e a guarda é de lado; na entrada e na saída os pés trocam de lugar (42 e 45 cm) dentro da mistura de 0,1 e 0,2 s, sem passo. De costas, na vista do jogo, lê-se o braço e a lâmina; os pés ficam atrás da capa.
10. **Levantar**: 3,5 s, já no limite de +15%. O herói só fica de pé aos 2,74 s.
11. **Ajoelhar**: o `kneel` é um agachar sobre os calcanhares, com as mãos nos joelhos e a espada atravessada à frente; não há joelho no chão.
12. **Queda e levantar**: guarda e pomo dentro do piso enquanto a mão direita do clipe está apoiada no chão (até 18 cm no pomo); a lâmina fica fora.

## O que o código ainda precisa (nada disso impede o 60/60 de hoje)

| Arquivo e linha | O quê |
|---|---|
| `render/actor_visual.gd:217–219`, `:226`, `:230` | Capa na morte e no rolamento: gravidade maior e rigidez menor nesses estados, ou colisão das cadeias; ver "Capa na morte". |
| `combat/hero.gd:258`, `:342–344` | Opcional, para o defeito 3: segurar o `idle_guarda` por mais tempo ou alongar a mistura para o `idle` depois de golpe e impacto. É decisão de jogo. |
| `tools/control_test.gd:166–172` | A verificação "golpe confirmado" depende de o Guardião não tirar o pé do lugar antes do golpe; passa hoje com 24 cm de folga no meio do corte. Para não depender do giro do chefe: mantê-lo parado nessa verificação. |
| `combat/hero.gd:80–83` | Já lê `parry.contact_s` e abre a janela de aparo em ±0,08 s em volta dele (0,24 a 0,40 s). Nada a fazer. |
| `combat/hero.gd:403–410` | `knockdown` e `getup` já andam pela curva `root_motion` na direção do golpe. Falta, se quiserem o lugar exato do clipe, somar `root_motion_lateral` (eixo `right`): 0,22 m para a direita na queda e 0,20 m para a esquerda no levantar. Sem isso nada quebra: o corpo fica sobre a cápsula e os dois clipes continuam casando. |
| `combat/hero.gd:453–460` | O `getup` devolve o controle no fim do clipe (3,5 s). Para devolver antes, ler `getup.actionable_s` (3,18 s); `upright_s` (2,74 s) é quando ele já está de pé. O `knockdown` passa ao `getup` em `duration`; para segurar o herói caído, manter o último quadro. |
| `combat/hero.gd:217–225` | O `block_hit` entra no instante do dano e o braço já está erguido em `impact_s` (0,09 s). Nada a fazer. |
| `templo.gd:313` | Golpes novos: comparar a distância horizontal do contato com `reach_radial_m`, não com `reach` (que é só para a frente). Ver "Golpes do confronto". |
| sequenciador do confronto | Ligar `attack_alto`, `attack_salto`, `attack_forte` e `estocada`; volume de acerto na cabeça e nas mãos do chefe a partir de `tip_path_m` e `tip_height_max_m`. |
| `tools/route.gd` | O percurso foi afinado para golpes de 0,87 s e rolamento de 2,7 m. Não foi rodado. |

## Clipes que ainda fariam diferença (personagem "heroi", sem pele, 30 fps)

Segundo a coordenação, o catálogo não tem andar ereto com espada, beber mais curto nem outro rolamento. Sobram dois pedidos, sem nome conferido:

1. Uma transição da guarda para o parado relaxado (e de volta), para o defeito 3.
2. Uma arrancada de parado para a corrida, se o `run_start` voltar.

## Provas (olhadas uma a uma)

`R/rig-mixamo/prova/heroi/`:

- por clipe: `<clipe>.mp4` e `<clipe>-mosaico.jpg` (frente, perfil direito e vista do jogo; malha texturizada, espada e capa; grade de 0,5 m com a cápsula andando como no jogo, no sentido de `stick`) para os 24 clipes: os 15 primeiros das 17h06–17h09, os cinco do confronto das 18h19–18h20 e os quatro golpes das 21h38–21h40;
- `transicoes.mp4` e `transicoes-recorte.mp4`: captura do próprio jogo no clone do commit `2e10251`, com o controlador e a câmera reais e a capa nas molas, agora com os passos de guarda e rolamentos com a mira travada; `transicoes-indice.md` e `transicoes-deslize.txt`;
- as provas da terceira passada: `pega-*`, `frasco-no-cinto.jpg`, `frasco-na-pocao.jpg`;
- `espada-na-mao.jpg` e `juntas.jpg` (ombro, cotovelo, quadril e joelho em poses extremas: sem rasgo nem afundamento visível), das 16h12: o frasco aparece nelas na pose residual antiga.
- `variante-estrita-mao.jpg` × `variante-punho-mao.jpg`: comparação antiga (15h41–15h46) entre mão aberta e punho fechado.

## Como refazer

```sh
cd ~/dev/roteiros/tripo-jogo-agentes
S=rig-mixamo/scripts/heroi
blender -b -P $S/01_transferir_todos.py                              # 55 clipes -> rig-mixamo/heroi/base.blend (cerca de 2 min)
blender -b rig-mixamo/heroi/base.blend -P $S/03_analisar_espada.py   # geometria da espada e do punho (só na primeira vez)
blender -b rig-mixamo/heroi/base.blend -P $S/04_montar_rig.py        # esqueleto, pesos, espada, frasco -> rig.blend
$S/pacote.sh $PWD/rig-mixamo/entrega/heroi                           # assa, mede, exporta e acerta o GLB (25 s); usa heroi/pega/correcao.json e heroi/frasco_assento.json
# correção da pegada (só se o conjunto de clipes mudar): pacote sem ela, medida, corretor, ponta do andar
#   $S/pacote.sh <pasta antes> --sem-pega ; copiar para rig-mixamo/heroi/pega/antes/ ; $S/medir_tudo.sh <antes>/heroi-mixamo.blend heroi/pega/antes/medida.json
#   OPC_death="--peso-guarda-pomo=0" OPC_attack_1="--ignorar=15" $S/corrigir_tudo.sh ; blender -b <antes>/heroi-mixamo.blend -P $S/24_andar_ponta.py -- heroi/pega/sol/walk.json 30 ; python3 $S/juntar_pega.py
$S/medir_tudo.sh $PWD/rig-mixamo/entrega/heroi/heroi-mixamo.blend $PWD/rig-mixamo/heroi/pega/depois/medida.json   # espada × corpo, capa e piso
# clipes do confronto: mesma coisa em três etapas, porque dois deles dividem a rotação com o pulso
#   $S/pacote.sh <cru> --sem-pega --sem-pulso ; $S/medir_novos.sh <cru>/heroi-mixamo.blend heroi/pega/antes2/medida.json
#   blender -b <cru>/heroi-mixamo.blend -P $S/21_espada_corrigir.py -- heroi/pega/antes2/medida.json heroi/pega/largo/getup.json getup --limite=70 (idem kneel) ; blender -b -P $S/28_pulso.py -- getup --max=29 ; blender -b -P $S/28_pulso.py -- kneel   # -> heroi/pega/pulso.json
#   $S/pacote.sh <com pulso> --sem-pega ; copiar para heroi/pega/antes3/ ; ANTES=heroi/pega/antes3 CLIPES="parry block_hit kneel knockdown getup" $S/corrigir_tudo.sh ; python3 $S/juntar_pega.py
$S/medir_novos.sh $PWD/rig-mixamo/entrega/heroi/heroi-mixamo.blend $PWD/rig-mixamo/heroi/pega/depois2/medida.json  # os cinco do confronto
# golpes do confronto: pacote cru em heroi/pega/antes4 (--sem-pega --sem-pulso), $S/medir_golpes.sh, e o corretor sem prender a janela ativa:
#   blender -b heroi/pega/antes4/heroi-mixamo.blend -P $S/21_espada_corrigir.py -- heroi/pega/antes4/medida.json heroi/pega/sol/attack_alto.json attack_alto --sem-pino (idem attack_forte) ; python3 $S/juntar_pega.py
$S/medir_golpes.sh $PWD/rig-mixamo/entrega/heroi/heroi-mixamo.blend $PWD/rig-mixamo/heroi/pega/depois4/medida.json  # os quatro golpes
# análise dos candidatos a golpe (arco da ponta, encaixe com a guarda e a corrida): blender -b rig-mixamo/heroi/rig.blend -P $S/31_golpes_analise.py -- --resumo mx08 mx87 ; idem 32_golpes_encaixe.py
blender -b -P $S/14_conferir_glb.py -- $PWD/rig-mixamo/entrega/heroi # GLB final contra os FBX originais
blender -b rig-mixamo/entrega/heroi/heroi-mixamo.blend -P $S/10_folgas.py -- $PWD/rig-mixamo/entrega/heroi   # lâmina contra corpo e piso
blender -b rig-mixamo/entrega/heroi/heroi-mixamo.blend -P $S/09_provas.py -- $PWD/rig-mixamo/entrega/heroi $PWD/rig-mixamo/prova/heroi
python3 $S/16_estado.py "$(date '+%Y-%m-%d %H:%M:%S %z')"            # este arquivo (só roda se o pacote for o instalado)
```

Trocar ou acrescentar um clipe é uma linha em `scripts/heroi/conjunto.py` (clipe, trecho, velocidade, tipo de raiz). A pasta `rig-mixamo/entrega/heroi-punho/` é a variante das 15h41, superada por `entrega/heroi/`. Os clones de teste (`rig-mixamo/heroi/clone`, `clone2` a `clone7`, cópias APFS) podem ser apagados.

O caminho antigo (`capturar.py`, `assar.py`, `clipes.py` e os clipes retrabalhados de `blender/personagens/heroi/mixamo/`) não foi usado em nada.
