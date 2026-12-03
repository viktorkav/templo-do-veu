# Herói — animações no rig Mixamo — rodada 01 (crítico independente)

**0 graves, 3 médios, 6 menores.**

Veredito: **sim, o set está suave e correto.** Todos os clipes leem como gente de verdade, os ciclos fecham sem estalo e as passagens no jogo não saltam. O andar agachado de pernas abertas que o dono reprovou não está mais aqui. O que sobra é acabamento de rig (o frasco e a capa) e um giro rápido demais na saída do rolamento. Nada disso quebra a ilusão para o jogador comum.

Material examinado: quadros extraídos de cada `<clipe>.mp4` (30 fps, contados do 0) nas três vistas; `transicoes-recorte.mp4` quadro a quadro (30 fps); `percurso-mixamo-4k60.mp4` em recortes ao redor do herói, a 5, 10, 20 e 60 fps nos trechos de 7–8 s, 21–30 s, 35–45 s, 47–58 s. Para o laço dos ciclos, além da inspeção visual, medi a diferença RMSE entre o último e o primeiro quadro e comparei com a de um passo normal.

---

## Médios

### M1. O frasco flutua solto à frente do peito (RIG/PELE)
- **Onde:** vista de perfil em `idle` (todos os quadros), `walk` (por exemplo 102–104 e 0–2), `idle_guarda` e `drink` antes da pegada.
- **O que se vê:** o frasco laranja fica pendurado a um palmo do peitoral. Há ar visível entre o frasco e a armadura, e ele balança como se estivesse preso a um fio invisível. Não encosta no cinto nem na correia.
- **No jogo:** de costas não aparece. Aparece quando o herói fica de lado para a câmera, nos passos laterais em guarda (`transicoes` 20,2–21,0 s) e nas saídas de rolamento na luta (4K 36,0–36,2 s).
- **Correção:** prender o frasco no osso do quadril ou do peito com encaixe na correia, sem distância. É problema de onde o objeto está preso, não do clipe.

### M2. A capa não acompanha a queda em `death` (RIG/PELE)
- **Onde:** `death`, vista do jogo, quadros ~6–30.
- **O que se vê:** o corpo dobra e tomba, mas a capa continua uma placa reta presa às costas. Ela não se descola, não abre e não assenta no chão de outro jeito quando o corpo para. Nos outros clipes a rigidez passa porque o movimento é vertical. Na queda, a capa parece de papelão.
- **Correção:** dar mais ossos à capa ou um balanço secundário (física de pano, ou spring bones na cadeia da capa), ao menos nos clipes de queda (`death`, `roll`).

### M3. Giro e reerguida em ~0,15 s na saída do rolamento (INTEGRAÇÃO)
- **Onde:** `percurso-mixamo-4k60.mp4` em 57,30–57,45 s (o rolamento começa em ~56,3 s) e, mais brando, em 36,05–36,25 s.
- **O que se vê:** o herói sai do rolamento agachado, virado para a esquerda da tela, espada à frente. Em uns 9 quadros a 60 fps ele gira ~90° para ficar de costas e já está ereto, de capa caída, no `idle`. O corpo vira sem passo de pé que o sustente. A rotação do personagem anda mais rápido do que a perna consegue acompanhar.
- **Correção:** limitar a velocidade de giro nos ~0,3 s depois do rolamento, ou alongar a mistura entre `roll` e `idle` ou `idle_guarda` para 0,25–0,3 s. O clipe em si está bom; a falha está na passagem.

---

## Menores

1. **`walk`: espada em riste (CLIPE/RIG).** No perfil, a lâmina sai quase na horizontal à frente do quadril, como lança, durante o andar casual. Em `idle` ela já fica apontada para baixo, e o andar fora de combate leria melhor assim. De costas quase não aparece.
2. **Guardas: mão livre em punho de boxeador (CLIPE).** Em `walk_guarda`, `guarda_esq`, `guarda_dir` e `guarda_re` a mão esquerda vai fechada à altura do peito, cotovelo aberto. Lê bem como guarda, mas é a pose de uma captura de luta sem armas. Para espada de uma mão, a mão livre mais baixa e solta ficaria mais natural. É detalhe para olho treinado.
3. **`guarda_esq` / `guarda_dir`: pés quase cruzam (CLIPE).** Em torno dos quadros 24–36, na frente, os joelhos se aproximam e o pé de trás passa perto do da frente. Na câmera do jogo não chega a ler como tropeço.
4. **`run_stop`: a espada abana para fora (CLIPE + INTEGRAÇÃO).** Em `transicoes` 6,20–6,33 s, na freada, o braço da espada abre e a lâmina fica na horizontal para a direita, um chicote de braço. Depois assenta no `idle`. É rápido, mas na câmera de costas é a parte mais visível do herói nessa hora.
5. **`roll`: a lâmina varre para o lado na reerguida (CLIPE).** Em `transicoes` 15,33–15,43 s (quadros 460–463), ao sair do chão, a espada sai na horizontal bem para fora do corpo antes de voltar. A espada fica firme na mão o tempo todo; só o arco é largo.
6. **`drink`: o gesto quase não se lê de costas (CLIPE/LEITURA).** Em `transicoes` 29,4–30,1 s a mão sobe até a viseira, mas de costas o frasco quase some atrás do capacete. É aceitável no gênero. Se quiser leitura, um brilho ou partícula no frasco resolve sem mexer na animação.

---

## Clipe por clipe

- **`idle`:** respiração e peso discretos, base estreita, espada baixa. O laço fecha limpo (diferença do último para o primeiro quadro equivalente a um quadro comum). Só o frasco (M1).
- **`idle_guarda`:** guarda de lado, joelhos dobrados, espada alta à direita. Está estável, sem tremor, e o laço fecha limpo. De costas lê como guarda de souls-like.
- **`walk`:** ereto, passada de largura normal, joelhos sem afundar. **O problema antigo do agachado de pernas abertas está resolvido.** O laço é limpo: o salto que aparece na medição é o piso andando com o movimento da raiz, a pose em si não salta. Espada em riste (menor 1) e frasco (M1).
- **`run`:** inclinação à frente correta, braços curtos, a espada fica na mão. O laço é limpo (de novo, o salto medido é só o piso). No 4K a 60 fps (7,0–8,2 s) a corrida de costas lê como personagem de jogo; a capa balança de verdade.
- **`run_stop`:** a desaceleração tem peso e o tronco recupera. Só o braço da espada abana (menor 4).
- **`walk_guarda` / `guarda_re`:** são clipes distintos (comparei pose a pose; um não é o outro tocado ao contrário). Passada curta e base firme, sem deslize visível no 4K a 60 fps (24,6–25,8 s). Mão livre em punho (menor 2).
- **`guarda_esq` / `guarda_dir`:** são clipes distintos, com a mesma orientação de lado coerente com `idle_guarda`. Pés quase cruzam (menor 3).
- **`roll`:** cambalhota completa e bem ordenada (ombro, costas, pés, de pé), e a espada fica no punho. No 4K (35,1–36,3 s) está fluido. Capa rígida (ver M2) e o arco largo da lâmina na saída (menor 5).
- **`attack_1`:** golpe horizontal largo com antecipação, impacto e recuperação legíveis. De costas o arco é claro (`transicoes` 9,27–10,07 s). Sem falha que eu tenha visto.
- **`attack_2`:** golpe de volta em diagonal que sobe da esquerda baixa até acima do ombro direito, com arco claro. A transição de volta à guarda (`transicoes` 12,0–13,4 s) é limpa. Sem falha relevante.
- **`hit`:** a cabeça e o tronco recuam e voltam, com reação curta e crível. Sem falha relevante.
- **`death`:** a queda tem ordem certa (joelhos, tronco, chão) e o corpo assenta sem atravessar o piso. Capa rígida (M2).
- **`drink`:** a mão leva o frasco à viseira e volta. A pegada fecha. Leitura de costas fraca (menor 6).

## Passagens (`transicoes-recorte.mp4`)

- **`idle` → `walk` → `run` (0–4,5 s):** mistura suave. A espada sobe de baixo para a posição de corrida em ~6 quadros, sem estalo.
- **`run` → `run_stop` → `idle` (5,7–7,0 s):** suave, sem deslize que eu tenha notado; só o abano da espada (menor 4).
- **`idle` → `attack_1` → `attack_2` → `idle_guarda` (9,2–14,0 s):** limpa; os golpes encadeiam sem salto de pose.
- **`idle` → `roll` → `idle` (14,4–16,2 s e 17,2–19,0 s):** limpa no vídeo de transições. No 4K a saída gira rápido demais (M3).
- **Guarda e passos em guarda (20–27 s):** limpa; a orientação de lado se mantém entre os clipes.
- **`drink`, `hit`, `death` (27–36 s):** limpas.

## O herói no jogo (`percurso-mixamo-4k60.mp4`)

No corredor (0–20 s) o herói anda e corre de costas com peso convincente, capa viva e espada estável. Lê como personagem de jogo AAA de orçamento modesto, sem nada que denuncie captura mal aplicada. Na luta (21–58 s) os passos em guarda mantêm a frente para o chefe, os pés assentam e os rolamentos têm velocidade de souls-like. O ponto que mais quebra o padrão FromSoftware é a saída de rolamento (M3). Em seguida vêm o frasco que aparece solto quando o herói fica de lado (M1) e a capa dura nas quedas (M2).
