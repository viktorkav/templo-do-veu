# Pedidos da direção do confronto

Escritos por Fable · diretor do confronto, em 30/11/2026. Nenhum bloqueia o roteiro atual (`confronto.json`, 235 s, 45 planos); cada um diz o que hoje é contornado só com dados e o que melhoraria.

## 1. Giro do chefe em tempo, não num quadro

`virar: true` e a decolagem do `leap` giram a raiz do chefe num único passo. Em três ordens o giro é grande: salto curto da fase 1 (cerca de 110°), salto que derruba o herói (cerca de 36°) e último salto (cerca de 49°). Hoje cada uma coincide com um corte de câmera, e por isso esses três saltos começam sempre em plano de cinema.

Pedido: um campo `virar_s` (giro suave em N segundos, antes ou durante a antecipação), ou um movimento `pivo` com passo de pés. Com isso esses saltos poderiam começar na câmera de jogo.

**atendido em `10d7f62`**. Use `virar_s` em segundos de simulação. Para o salto curto, ensaie `virar_s: 0.55` com `alvo` explícito. Reserve tempo antes do golpe quando usar o passo de 45°.

## 2. Mira do herói durante a varrida

Com a mira ligada o herói encara o pé mais próximo (`hero_target`). No aparo (2:15,5) o pé avançado do chefe está ao lado dele, então ele apara virado para o pé, de lado para o corpo do chefe e para a origem da lâmina. O plano do aparo foi posto atrás dele para o gesto ler.

Pedido: enquanto o chefe estiver em `sweep` (ou sempre que o herói estiver em `parry`), mirar o peito ou a mão da espada.

**atendido em `10d7f62`**. Use a mira habitual na varrida e as ordens existentes de aparo e guarda. O peito é a referência da defesa.

## 3. Deslocamento do herói no aparo

Entre 2:15,2 e 2:16,2 o herói sai de (1,25; 0,81) e para em (1,49; −1,22): cerca de 2,0 m de lado durante o clipe `parry`, sem passo. O plano acompanha o herói (`seguir`) e corta os pés, o que disfarça.

Pedido: conferir se é raiz do clipe aplicada na direção errada ou recuo do contato; o esperado é ele ficar no lugar ou recuar meio passo para trás.

**atendido em `10d7f62`**. Mantenha a ordem `parry` e confira o ponto de partida do trajeto seguinte. O herói fica plantado durante o clipe.

## 4. Poeira do pouso do salto

A nuvem do `leap` cobre chefe e herói por cerca de 3,5 s em qualquer plano a menos de uns 15 m (e a câmera de jogo fica dentro dela). Contorno atual: depois do primeiro salto o herói espera 1,6 s antes de voltar para punir; a queda do herói (2:55) fica em plano aberto e o plano do herói caído só entra 3,3 s depois do impacto; o penúltimo golpe (3:21,8) acontece dentro da poeira.

Pedido: um controle por roteiro (por exemplo `tela` com `poeira: 0..1`, ou `poeira` na ordem do chefe) para reduzir densidade, altura ou duração, só no modo confronto.

**atendido em `26fa0cc`**. Use `poeira: 0.25` na ordem do golpe para abrir o plano ou `poeira: 0` para suprimir a nuvem.

## 5. `attack_1` erra a perna de frente

O golpe 1 (corte descendente, arco estreito) só acerta quando o herói chega pelo lado do tornozelo; chegando pela ponta do pé ele passa no vazio, enquanto o golpe 2 acerta do mesmo lugar. Em seis trocas usei só o golpe 2 por isso.

Pedido: conferir o volume do pé (`ponta_pe`) contra o alcance do `attack_1`, ou alargar um pouco o arco de contato.

**atendido em `10d7f62`**. Use `golpe` com `tipo: 1` e contato natural ao chegar pela biqueira.

## 6. Herói e nome do chefe na câmera de jogo

Na câmera de jogo com mira, o herói fica com 15 a 20% da altura do quadro, encostado na borda de baixo, em cima do nome e da barra do chefe; perto da perna ele se confunde com o pé (mesmos tons). Em 4K lê; em tela de telefone, pouco.

Pedido: subir o enquadramento da mira uns 4% (o herói sair de cima da barra) ou uma luz de recorte fraca no herói durante a luta. Não mexi nisso com `altura` nos planos de jogo porque a correção certa é no solucionador.

**atendido em `5d8d769`**. Use o plano `tipo: "jogo"` com a mira e o HUD habituais. O enquadramento já abre espaço acima da barra.

## 7. Braseiro na frente do plano lateral da boca da arena

Só registro: o braseiro em (8,9; 19,4) fica na linha de qualquer câmera lateral que enquadre o herói na soleira e o chefe no centro. O plano `frente-a-frente` passou para dentro do anel de braseiros. Não é pedido de mudança no cenário aprovado.

câmera de duelo e retorno dos golpes: disponíveis em 824d1bb

## 8. Clímax do confronto

**Disponível para a quarta passada.** Os ensaios curtos ficam em `testes/climax-*.json` e a sintaxe está em [FORMATO.md](FORMATO.md).

- **Aparo-chave.** Ponha `lenta` na ordem `parry` e cubra o contato com um plano `aparo` com `no_contato: true`. O aparo comum mantém a reação seca.
- **Segunda quebra e golpe final.** Enfileire `prostrado` com `encadear: true` durante a quebra. Só `attack_salto` alcança a borda inferior da máscara a partir do piso. Use `mira_osso: "mascara"`, parta pelo lado direito a cerca de 2,3 m da máscara e deixe o contato acontecer com a pose assentada. Confira `dano.parte: "mascara"` e o clipe `death_prostrado`. O [ensaio de ligação](testes/ligacao-chefe.json) tem a posição, o plano e o dano crítico de 100 sobre 40.
- **Salto e reação.** Mantenha o plano `salto` até a batida da ponta em 2,87 s do clipe. Os pés chegam em 2,07 s. Para um salto para a frente, posicione a raiz do chefe a mais de 13,55 m do marcador. `lado`, `abertura` e `antecipacao` ajustam o quadro. `encarar` com `passo` move o herói em guarda durante a antecipação. O piso reage também nas esquivas e o contato no herói só emite o clarão se descontar vida.
- **Remarcação com os clipes novos.** No roteiro de 232 s, os dois aparos da versão anterior e as duas quebras decorrentes saíram da montagem com as novas posições de salto. Refaça o ponto do encontro e valide o evento natural de aparo antes de remontar os golpes. Depois do aparo, conte até 8,82 m de recuo e 3,81 m de avanço na quebra. Para a batida da fase 2, deixe `phase2` completar 6,33 s ou encadeie o salto seguinte.
