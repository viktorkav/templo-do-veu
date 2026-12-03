# Parecer: animações do Guardião (rig Mixamo), rodada 02

**1 grave, 8 médios, 6 menores.**

**Veredito:** o conjunto está suave e quase todo correto. Na maior parte, a espada já não entra no corpo, e o chefe lê como colosso graças à câmera baixa, à poeira e ao ritmo lento. A espada ainda atravessa a perna de forma visível em um ponto, o pisão (`slam`), e esse ponto aparece no jogo, em close, a dois passos do jogador. No salto e na morte o movimento ainda lê como homem em câmera lenta, não como 12 m de pedra.

Método: extraí todos os quadros dos 15 clipes (30 fps, contados do 0) e examinei folhas a cada 3–5 quadros nas três vistas. Revi quadro a quadro, com recortes ampliados, os trechos em que a espada passa perto do corpo. Do vídeo do jogo extraí 4 fps de 20 s a 61 s, mais recortes 4K a 15–20 fps nos golpes. Só usei o material indicado.

---

## Achados por gravidade

### GRAVE

1. **`slam`: a perna direita atravessa a lâmina quando o joelho sobe.** ESPADA.
   - No clipe, entre q18 e q19 (vista de frente, confirmado no perfil), a canela direita passa através da lâmina quando o joelho sobe. Do q18 ao q33 a lâmina fica cravada na coxa e no joelho erguido.
   - No jogo, entre 41,2 s e 42,5 s, câmera baixa ao lado do pé: o cabo e o terço de baixo da lâmina somem dentro do joelho erguido. Em 41,7 s só a metade de cima da lâmina sai da joelheira; em 42,2 s, só a ponta. É exatamente o defeito que o dono apontou na versão anterior. Fica em primeiro plano por mais de um segundo, e qualquer jogador vê.

### MÉDIOS

2. **`sweep`: na volta do golpe, a lâmina cruza a canela esquerda.** ESPADA.
   - Quadros q92–q104, vista de frente: a lâmina, rasante, passa por dentro da canela esquerda. No perfil e na vista do jogador a passagem é rente.
   - No jogo (38,4–39,1 s) a câmera mostra a lâmina por fora da greva, então ali passa. Em outro ângulo de câmera pode aparecer.
3. **O pisão segura a perna erguida por tempo demais no jogo.** VELOCIDADE.
   - De 40,5 s a 45,7 s, uns 5 s, o chefe fica num pé só, joelho alto e espada na horizontal.
   - Antecipação de colosso segura entre 1 e 1,5 s. Com 5 s, a pose lê como equilíbrio de cegonha, não como carga, e o tempo longo deixa à vista o defeito do item 1.
4. **`parried` não lê como espada repelida.** CLIPE e INTEGRAÇÃO.
   - De q0 a q50 (1,7 s) a espada fica parada na horizontal acima da cabeça, sem impulso de recuo. É uma guarda alta, não o efeito de ter o golpe aparado.
   - Nesse trecho o corpo está girado uns 90° em relação ao `idle`: a vista "de frente" mostra o chefe de perfil. De q50 a q80 ele gira de volta e baixa a espada até a pose do `idle`.
   - A pose do q0 não casa com o fim de nenhum golpe. Sem uma mescla longa, o jogo terá salto de pose e de orientação na entrada.
   - A lâmina passa rente ao topo da máscara e dos chifres. Não confirmei penetração.
5. **`posture_break` não cai sobre um joelho.** CLIPE.
   - De q36 a q115 o corpo desce num agachamento contínuo, com os dois pés plantados (perfil q60–q115). Nenhum joelho toca o chão.
   - Lê como "agachou devagar", não como "cedeu". Falta o tranco da quebra de postura, a perda de base com o joelho batendo no chão.
6. **`threat`: o punho e o cabo encostam na máscara.** ESPADA.
   - Nos dois blocos com a espada em pé diante do rosto (q15–q50 e q100–q160), o punho e o cabo sobrepõem a lateral esquerda da máscara e o chifre. Isso aparece de frente (q120, q150) e na vista do jogador.
   - Visto de baixo, parece a mão grudada no rosto. Um olho treinado nota.
7. **`leap` é um salto de ginasta.** CLIPE.
   - No ar (q28–q56) o corpo se encolhe com os joelhos ao peito, típico de salto humano.
   - No jogo (48,0–49,5 s) ele sobe até a altura dos arcos e fica cerca de 1,3 s no ar. Para 12 m de pedra cobrindo 20 m, isso lê leve e acrobático.
   - A aterrissagem (q64–q70; no jogo, 49,5 s, com poeira) é boa e pesada, e a lâmina termina no chão ao lado do pé direito.
   - No ápice (q36–q48) a espada some atrás das costas. Não deu para confirmar se entra no pano.
8. **`death`: as pernas sobem na queda de bruços.** CLIPE.
   - De q140 a q175, já deitado, ele levanta as canelas a partir do joelho e as deixa cair. É coisa de corpo humano leve, não de estátua tombando.
   - A pose final (q190–q200) é boa: de bruços, inteiro no chão, sem afundar.
   - A espada termina debaixo do corpo (frente, q175–q200), o que esconde se ela atravessa o braço ou o tronco.
9. **`phase2` não tem urro.** CLIPE.
   - O clipe é um agachamento de base larga, com a espada trazida em pé diante da ombreira (q110–q160).
   - A cabeça não sobe, o peito não abre e não há a sacudida que vende a troca de fase. Sem efeitos, lê como pose de guarda.
   - No jogo, o brilho azul em 46,75 s ajuda, mas não substitui o gesto.
   - A lâmina passa à frente do domo (q116–q136, vista do jogador). Aí não há interpenetração.

### MENORES

10. **`stagger`: espada erguida e rente à ombreira.** CLIPE e ESPADA.
    - De q12 a q42 ele ergue a espada em pé diante da máscara enquanto se curva. Um chefe cambaleando não levantaria a arma assim.
    - De frente (q24–q36), a base da lâmina some atrás do domo. Na vista do jogador a lâmina está fora do corpo; ou passa rente, ou entra pouco na ombreira.
11. **`turn_l`: a lâmina cruza a frente da coxa esquerda.** ESPADA.
    - De q25 a q45 a lâmina atravessa na horizontal à frente da coxa esquerda, com a mão esquerda pousada ao lado.
    - O resultado é ambíguo: se não for interpenetração, é um contato de raspão.
12. **`posture_break`: o cabo entra na coxa.** ESPADA.
    - Com a mão direita apoiada na perna, como previsto, o cabo afunda na coxa e no joelho de q75 a q115 (perfil).
    - Fica coberto pela mão e é pouco visível.
13. **`threat` tem cara de saudação.** CLIPE.
    - A espada em pé diante do rosto duas vezes, com uma volta lateral no meio (q55–q95), lê como saudação de esgrima mais do que como ameaça.
    - Funciona como provocação, mas não intimida.
14. **`walk`: passada humana.** CLIPE.
    - A espada oscila da horizontal (q0–q44) para baixo e para trás (q52–q90), com uma rotação rápida do punho em q48–q50.
    - No jogo (28–31,5 s), a lentidão e a poeira a cada passo salvam o peso.
15. **Laços.** INTEGRAÇÃO.
    - `idle`, `kneel_idle` e `walk` fecham sem estalo: diferença entre o primeiro e o último quadro de 1,3–1,9%, o nível de respiração.
    - `turn_l` e `turn_r` terminam em outra orientação, como esperado (12%), e dependem da mescla no jogo.

---

## Clipe por clipe

- **kneel_idle:** limpo. A espada fica na diagonal fora do corpo, o laço é estável e a mão apoiada na perna está de propósito. Boa silhueta de "guardião adormecido".
- **rise:** limpo e suave. A espada vai de ponta para baixo ao longo da perna, sem entrar; no fim, horizontal à frente. A subida é lenta e convincente.
- **idle:** limpo. A respiração é discreta e a espada fica horizontal à altura do quadril, apontando o jogador. Sem estalo.
- **walk:** ver item 14. A espada não atravessa; no perfil sobrepõe a coxa, mas a vista de frente mostra que vai ao lado.
- **turn_l / turn_r:** ver item 11. O `turn_r` está limpo, com a espada para fora à direita.
- **slam:** item 1 (grave). O golpe em si, o pé batendo com poeira e faísca (33,5 s no jogo), funciona.
- **sweep:** item 2. O agachamento e a passada rasante leem bem e pesados.
- **leap:** item 7.
- **stagger:** item 10.
- **phase2:** item 9.
- **death:** item 8.
- **parried:** item 4.
- **posture_break:** itens 5 e 12. O fim casa com a pose inicial do `rise`, o que é bom para encadear.
- **threat:** itens 6 e 13.

## Passagens e o chefe no jogo

- **20–27 s:** a entrada e o despertar estão bem. O chefe ajoelhado, depois de pé, lê como estátua que acorda.
- **28–32 s:** a caminhada em direção ao jogador tem poeira a cada passada e lê pesada.
- **32,7–33,6 s:** o pisão tem contato claro com o chão (faísca e poeira). Bom.
- **34–36 s:** uma nuvem de poeira forte cobre a passagem e esconde qualquer salto de pose.
- **36–39 s:** o rasante em close, com a câmera baixa e a lâmina "VEDA" legível, é o melhor trecho do vídeo. A lâmina passa por fora da greva.
- **40,5–45,7 s:** pisão segurado e espada dentro do joelho (itens 1 e 3). É o pior trecho.
- **46,5–47,5 s:** a passagem para a fase 2 troca de pose de base larga sob o brilho azul. Visível, mas aceitável com o efeito.
- **48–49,5 s:** salto alto e leve demais (item 7); aterrissagem boa.
- **52–55 s:** a postura de luta com a espada horizontal diante do peito está limpa.
- **56–61 s:** o chefe termina de bruços ao fundo; a câmera se afasta. Contato com o chão correto.
- **Pano e correntes:** as correntes pendem e balançam com o corpo, sem atravessar a perna de forma notável nos trechos vistos. O pano da ombreira acompanha sem explodir.
- **Silhueta da altura do jogador:** forte. Ombreira em domo, chifres e espada larga leem bem contra o céu. O jogador na altura do pé dá a escala de 12 m.

## Prioridade de correção

1. Afastar a espada da perna no `slam`, com offset de punho ou cabo durante q15–q42, e encurtar a antecipação no jogo.
2. Afastar a lâmina da canela na volta do `sweep` e o punho da máscara no `threat`.
3. Trocar ou editar os clipes de `parried` e `posture_break` para que façam o que o nome diz, com recuo e joelho no chão.
