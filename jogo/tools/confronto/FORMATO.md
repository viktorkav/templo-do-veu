# Roteiro do confronto

O jogo lê `res://tools/confronto/confronto.json` por padrão. Passe `--roteiro=` seguido de um caminho relativo a `jogo/`, um caminho `res://` ou um caminho absoluto para ensaiar outra versão.

## Relógio e coordenadas

Tempos em segundos, arredondados ao passo mais próximo de 1/60 s. Trilhas de eventos ficam em ordem crescente de `em`. O primeiro plano começa em zero. Os planos são contíguos, com início inclusivo e fim exclusivo, até `duracao_s`. O quadro na duração exata registra o fim do último plano.

Vetores usam `[x, y, z]` em metros no Godot. `+Y` é para cima, a entrada fica em `+Z` e o ídolo em `−Z`. `+X` é a direita de quem entra olhando para o ídolo. Uma rotação `yaw_graus: 0` olha para `−Z`. A origem é o centro da arena ao nível das lajes.

| Referência | Posição no cenário instalado |
| --- | --- |
| `"spawn"` | Escadaria `[0, 10.268, 125]` |
| `"percurso:0"` a `"percurso:8"` | Pontos da lista `percurso_60s` em `assets/cenario/marcadores.json`, os mesmos de `tools/route.gd` |
| `"soleira"` ou `"soleira_arena"` | Entrada da arena `[0, 0.025, 22.65]` |
| `"centro_arena"` | `[0, 0, 0]` |
| `"pose_inicial_chefe"` ou `"chefe_inicio"` | `[0.4, 0.025, -7.7]` |
| `"idolo"` | Base do ídolo `[0, 2.24, -52.4]` |

O percurso legado também usa a frente do tablado em `z ≈ 14.5`. O alvo do salto e os deslocamentos de reação ficam limitados a 16,9 m em torno da origem. A região de combate é plana. O herói anda com colisão e segue os pontos no plano XZ. A altura do chão é determinada pelo cenário.

## Raiz do JSON

| Campo | Conteúdo |
| --- | --- |
| `versao` | `1` |
| `duracao_s` | Duração da apresentação. O exemplo usa `240` |
| `inicio` | Objeto opcional com `heroi` e/ou `chefe`. Cada um aceita `posicao`, `yaw_graus`, `vida_max` e `vida`. Os padrões vêm do jogo e dos marcadores. A vida inicial é limitada ao máximo |
| `heroi`, `chefe`, `tela`, `tempo`, `atos` | Listas opcionais de eventos com `em` |
| `planos` | Lista obrigatória de planos com IDs únicos |
| `poeira_padrao`, `poeira_teto_m` | Intensidade padrão dos golpes (0 a 1) e teto de poeira em metros acima da laje |
| `cinzas` | Parâmetros da dissolução depois da morte |
| `fase2_intensidade` | Intensidade visual padrão da fase 2 (1) |
| `mescla_camera_s` | Tempo de mescla padrão entre os tipos `jogo` e cinema (zero) |

No mesmo passo, o sequenciador aplica atos, tela e tempo antes das ordens de chefe e herói. Ordens de atores aguardam o próximo passo ativo durante congelamento de impacto ou pausa por escala zero. A duração dos clipes, as janelas e o movimento usam tempo de simulação escalado. Os horários em `em`, os planos e as transições de tela continuam no relógio da apresentação.

## Herói

Todo evento usa `acao` além de `em`.

| `acao` | Outros campos e efeito |
| --- | --- |
| `andar`, `correr` | `ate` recebe um ponto ou nome de marcador. `caminho` aceita uma lista deles. O trajeto persiste até chegar, receber outro trajeto ou `parar`. Corrida respeita stamina |
| `parar` | Limpa o trajeto e encerra a pose `kneel`, se estiver ativa |
| `mira` | `ligada` booleana trava ou solta a mira |
| `golpe` | `golpe` recebe o nome de um ataque do manifesto. Os atalhos `tipo: 1`, `tipo: 2` e `tipo: "combo"` mantêm o significado anterior. Veja os campos de dano, mira e encadeamento abaixo |
| `rolar` | `direcao` opcional como vetor de mundo no plano XZ. O padrão segue o trajeto ou a direção para a qual o herói olha |
| `beber` | Consome uma poção quando há vida faltando. A cura entra no quadro de beber |
| `parry` | Inicia o aparo no lugar, olhando para o peito do chefe. O manifesto pode indicar `parry_window_s` ou a marca central `contact_s` |
| `guarda` | `ligada` booleana. Reduz o dano recebido enquanto em locomoção, para 35%. Usa `block_hit` se instalado |
| `encarar` | Olha para o peito do Guardião em guarda. Use `passo: "recuar"`, `"esquerda"` ou `"direita"` para mover com os passos de guarda. O padrão é `"parado"` |
| `kneel` | Ajoelha e mantém a pose até `parar` |

Ações instantâneas precisam de um passo ativo, stamina e um estado disponível. O relatório marca ordens recusadas. Coloque apenas uma ação instantânea de herói por passo. Mira, guarda e navegação podem dividir esse passo, na ordem da lista.

Com mira ligada, a locomoção encara o peito durante `sweep`. Em `parry` e `block_hit`, o herói acompanha o peito com a mira ligada ou solta. Golpes e rolagens mantêm a direção assumida na entrada da ação. Durante `parry`, as pernas animadas do chefe atravessam temporariamente a cápsula do herói, que segue colidindo com o chão e o cenário. Para iniciar o aparo em 134,9 s, use `{"em":134.9,"acao":"parry"}`.

`encarar` dura até `parar`, `andar`, `correr` ou `guarda` com `ligada: false`. Esquerda e direita circulam o Guardião na perspectiva do herói. A guarda retoma os passos ao voltar à locomoção após um golpe ou uma esquiva.

### Golpes pelo nome do clipe

O controlador usa a janela ativa e o alcance de `heroi_anims.json`. `damage` do manifesto define o dano bruto. Um ataque novo sem esse campo usa 50 pontos proporcionais ao alcance em relação a 2,4 m. `dano` na ordem substitui o valor bruto antes dos multiplicadores de ato e de ponto fraco. `mira_osso` aponta a direção horizontal do golpe para um osso do Guardião. `reach_radial_m`, quando presente, limita a distância horizontal ao ponto de contato. A máscara e as mãos usam a trajetória da ponta (`tip_path_m`) quando o clipe a fornece. Na ausência do rig, `tip_height_max_m` limita a altura do teste aproximado.

`encadear` pode nomear o próximo ataque. Com `tipo: "combo"`, o próximo vem de `chains_to` do manifesto. A segunda ação paga a stamina habitual e usa `chain_window` e `chain_cut_s` do primeiro clipe, quando disponíveis. Para clipes sem janela declarada, um encadeamento explícito espera a recuperação. `dano`, `mira_osso` e `contato` valem para os dois golpes.

```json
[
  {"em":13.1,"acao":"encarar","passo":"recuar"},
  {"em":14.2,"acao":"parar"},
  {"em":14.2,"acao":"golpe","golpe":"attack_forte","encadear":"attack_salto","mira_osso":"mascara","dano":80}
]
```

## Chefe

Todo evento usa `movimento` e `em`. O chefe não patrulha no confronto. A luta normal continua com a IA habitual.

| `movimento` | Efeito |
| --- | --- |
| `kneel_idle`, `idle` | Espera ajoelhado ou de pé |
| `rise`, `posture_rise`, `threat` | Ergue-se ou ameaça, depois volta a esperar. A saída da quebra usa `posture_rise` quando disponível |
| `prostrado` | Desaba sobre as mãos e mantém a pose final. Fica exposto a partir de 0,87 s até levantar ou morrer |
| `encarar` | Vira na direção atual do herói, mantendo o movimento vigente |
| `walk` | Caminha até `alvo`, um ponto ou marcador, com colisão |
| `turn_l`, `turn_r` | Gira no ângulo e no tempo do manifesto |
| `slam`, `sweep`, `leap` | Pisão, varrida de espada e salto, respectivamente. `alvo` em `leap` marca a batida da espada. Sem alvo, vale a posição do herói na decolagem |
| `stagger`, `parried`, `posture_break` | Cambaleio, recuo do aparo ou queda sobre os dois joelhos. A quebra começa com o medidor cheio e termina com o levantar ou a próxima ordem encadeada |
| `phase2` | Inicia a fase 2 e a aura no peito. O urro e o reforço da aura acompanham a janela do clipe, com uma batida no fim |
| `fase2_visual` | Ativa, ajusta ou apaga a luz e as brasas da fase 2 durante o movimento vigente |
| `death` | Zera a vida e dispara a morte. Para a morte decorrer de um golpe, deixe a vida chegar a zero pelas regras dos atos |

As ordens do chefe aceitam `virar: true` para encarar o herói antes de iniciar o movimento. Um novo movimento pode cortar o anterior, inclusive um giro com ordem pendente. Para deixar o clipe terminar, confira a duração no manifesto. `parried` explícito serve para marcar a pose e o recuo. Apenas o contato aparado no combate concede postura.

`virar_s` é a duração opcional do giro suave, em segundos de simulação. Um valor positivo já pede o giro. Em `leap`, o chefe vira para o ponto de pouso, definido pelo `alvo` ou pela posição do herói quando a ordem roda. Quando o giro cabe na antecipação, ele começa com o golpe. Se precisar de mais tempo, o golpe começa depois do giro. Perto de 45° (até 8° de diferença) e com pelo menos 75% da duração do clipe, o chefe pode usar `turn_l` ou `turn_r` antes do golpe. Nas ordens explícitas `turn_l` e `turn_r`, `virar_s` define o tempo para girar os 45° do manifesto. Na ordem `encarar`, um chefe em ação continua o movimento vigente enquanto vira. Com `virar_s` omitido ou zero, valem o giro instantâneo de `virar: true` e o cálculo do salto na decolagem.

`poeira` é a intensidade de poeira por golpe, de 0 a 1, em `slam`, `sweep` e `leap`. O padrão 1 mantém o efeito inteiro. Valores intermediários reduzem densidade, altura e duração. O valor 0 suprime as baforadas do golpe. Lascas e marcas no chão seguem a batida no piso. O clarão e as faíscas no herói acompanham a perda de vida.

```json
{"em":124.3,"movimento":"leap","alvo":[4.5,0,-0.1],"virar_s":0.55,"poeira":0.25}
```

### Ritmo e visual da fase 2

`velocidade` multiplica o avanço uniforme do clipe e de suas janelas de movimento, contato e recuperação (padrão 1, faixa 0,10–4). `em` continua em segundos da apresentação. `contato_s` continua medido no tempo do clipe. `virar_s` mede o tempo de simulação do giro.

Use `encadear: true` **na ordem seguinte**, durante o movimento anterior. O Guardião termina o movimento atual e emenda na ordem da fila sem passar por `idle`. A mistura usa o maior tempo entre a saída do clipe anterior e a entrada do próximo indicados nos manifestos, com o tempo de entrada habitual quando omisso. O relatório registra a ordem enfileirada e o evento `encadeamento_chefe`. Uma ordem de movimento imediata limpa a fila. Se o Guardião já estiver esperando, a ordem encadeada começa na hora.

`phase2` e `fase2_visual` aceitam `intensidade`, com padrão de `fase2_intensidade` na raiz (ou 1). Zero apaga a luz persistente e interrompe a emissão de brasas. Em `phase2`, o urro começa em 0,43 s e o reforço da aura acaba em 5,63 s, conforme `roar_window_s`. O anel dispara ao fim do clipe, em 6,33 s. Para ter a batida, deixe o clipe terminar ou encadeie a ordem seguinte.

```json
[
  {"em":0,"movimento":"phase2","intensidade":1.4},
  {"em":3.1,"movimento":"sweep","velocidade":1.22},
  {"em":4,"movimento":"slam","velocidade":1.22,"encadear":true},
  {"em":8,"movimento":"fase2_visual","intensidade":0.7}
]
```

### Prostração, morte e poeira

O `parried` recua 8,82 m em dois passos (0–2,37 s). A quebra leva 6,27 s, avança 3,81 m e expõe o chefe ao tocar os joelhos em 1,77 s. `posture_rise` avança mais 0,60 m e dura 5,43 s. Paredes e o limite da arena podem encurtar os deslocamentos. Recalcule a aproximação do herói depois do recuo.

Durante `posture_break`, enfileire `{"em":16.8,"movimento":"prostrado","encadear":true}` para cair sobre as mãos ao fim da quebra. A mistura dura 0,25 s se a ordem interromper a quebra e zero se vier depois do último quadro dela. O início da exposição vem de `exposed` ou `exposed_window_s`, com `settled_s` como alternativa. Depois de 3,50 s o clipe segura a pose final. `rise` a partir dela mistura para `posture_rise` por 0,50 s, se o clipe estiver instalado.

Um golpe letal em `prostrado` ou a ordem `death` nessa pose toca `death_prostrado` (2,40 s), com a batida do corpo a 0,50 s. O relatório mantém o estado `death` e registra `death_prostrado` como clipe. Se o clipe faltar, a morte baixa procura em `death` uma pose próxima à altura da bacia e da máscara. O manifesto pode fixar o ponto de entrada com `start_from_prostrado_s`, `start_from_posture_break_s` ou `start_from_kneel_idle_s`. O relatório registra essa entrada em `inicio_clipe_s`.

No piso da arena, só `attack_salto` alcançou a borda inferior da máscara prostrada. Comece pela direita do chefe, cerca de 2,3 m da máscara no plano do chão, com `mira_osso: "mascara"`. Com o chefe na origem e `yaw_graus: 0`, use o herói em `[3.09, 0.025, -3.63]` como referência. Deixe a ponta chegar após 3,50 s do `prostrado`. O contato entra cerca de 0,90–0,93 s após começar o golpe, a 2,90–2,94 m de altura, e multiplica o dano por 2,5. O ensaio em [testes/ligacao-chefe.json](testes/ligacao-chefe.json) confirma 40 → 100 com contato natural.

No golpe letal, a vida chega a zero e a morte começa no mesmo passo, com cinco quadros de parada. O clarão letal é quente. Um acerto na máscara usa o clarão frio do ponto fraco. O objeto opcional `cinzas` recebe `inicio_s` (tempo desde a entrada no clipe de morte), `duracao_s` (padrão 3), `borda`, `particulas` e `brilho_particulas` (ganhos com padrão 1). Sem `inicio_s`, a dissolução começa em 82% da duração do clipe. A câmera lenta também prolonga o avanço da dissolução.

Na raiz, `poeira_padrao` vale para todos os golpes sem `poeira` própria e começa em 1. `poeira_teto_m` limita a altura da nuvem desde o piso. Lascas, clarões, rachaduras e ondas de impacto conservam seus controles.

```json
{
  "cinzas":{"inicio_s":4.5,"duracao_s":4,"borda":3,"particulas":1.7,"brilho_particulas":2.2},
  "poeira_padrao":0.45,
  "poeira_teto_m":1.2
}
```

### Contato e vida

Golpes do herói em contato geram faíscas, lascas, luz, uma parada de aproximadamente três quadros e um tranco leve. A exposição dobra o dano e usa clarão frio. A máscara dá 2,5 vezes o dano em qualquer pose em que esteja ao alcance, com clarão frio maior e cinco quadros de parada. Os dois fatores de dano são exclusivos. Pés, canelas, mãos e máscara seguem os ossos durante o combate. A exposição acrescenta coxas, antebraços, tronco e pescoço.

O evento `dano` registra `parte`. Para acertos no Guardião, `contato_visual` também contém `lamina`, `superficie_chefe` e `distancia_m`. A marca `forcado: true` indica que o roteiro resolveu o dano sem cruzamento geométrico. Nesse caso, a parte registrada é a mais próxima e a máscara só concede o multiplicador quando a lâmina toca o volume. Uma distância positiva permite corrigir a posição do herói no ensaio. Exemplo de golpe a ensaiar no plano de ombro.

```json
{"em":4.65,"acao":"golpe","tipo":2,"contato":"acerta"}
```

Os golpes de ambos aceitam `contato` com `"natural"` (padrão), `"acerta"` ou `"esquiva"`. Em `natural`, o contato vem das hitboxes. `acerta` garante um contato na janela ativa mesmo com a geometria fora de alcance. As defesas válidas e o dano continuam sendo resolvidos pelo combate. `esquiva` suprime o contato. No chefe, um contato dirigido pode usar `contato_s`, segundos a partir do começo do clipe. O padrão é o instante de impacto do clipe e o valor é limitado à janela ativa. O contato dirigido aparece como tal na ordem registrada.

Apenas a lâmina da varrida pode ser aparada. A janela padrão do herói é de 0,24 a 0,40 s após iniciar `parry`. O acerto da lâmina dentro dela causa faíscas, tranco de câmera, recuo e 46 pontos de postura. Golpes do herói dão 13,5 pontos. Depois de 8 s sem acumular pontos, a postura cai a 7 pontos/s. Ao chegar a 100, o chefe cai de joelho. A partir de `knee_contact_s`, quando indicado no manifesto, fica exposto por pelo menos 3,5 s e recebe dano dobrado. Se a postura encher com um aparo, o recuo acontece antes da quebra. O salto ou pisão direto pode derrubar o herói. Ele fica invulnerável durante a queda e ao se levantar. Quando o piso do ato impede toda perda de vida, o contato aparece como `contato_sem_dano` e o herói mantém sua ação. Para ensaiar ambos os casos, use um ato com piso igual à vida atual e um segundo com piso abaixo dela.

A cura sobe no `heal_at` do manifesto de `drink`, limitado pela janela do frasco na boca quando o clipe declara essa janela. No mesmo quadro o herói recebe um brilho âmbar. O evento `drink` registra `vida_heroi` e `tempo_clipe_s`. Para enquadrar o gole, use um plano `impacto_heroi` com `enquadrar: "meio"` e a reação por intervalo desativada.

```json
{"em":0.1,"acao":"beber"}
```

Cada evento de `atos` tem `id`, `piso_heroi`, `piso_chefe`, `dano_heroi` e `dano_chefe`. Os pisos são inteiros em pontos de vida (padrão zero). Os campos de dano são multiplicadores do personagem que golpeia (padrão 1). Valores omitidos retornam ao padrão no novo ato. Piso limita a perda de vida, sem curar o personagem. No golpe final, use piso zero para o chefe. No exemplo, o herói fica com pelo menos 12 pontos.

## Planos

Cada plano exige `id`, `tipo`, `inicio` e `fim`.

| `tipo` | Outros campos |
| --- | --- |
| `jogo` | Usa a câmera de jogo e a mira corrente |
| `duelo` | Câmera baixa de ombro. Prioriza a leitura do herói e permite cortar o Guardião |
| `salto` | Plano aberto de lado. Enquadra Guardião e herói durante a decolagem, o arco e o pouso |
| `aparo` | Plano de três quartos do herói com as lâminas. `no_contato: true` inicia em duelo e corta quando um aparo for confirmado dentro do intervalo |
| `impacto_heroi` | Enquadra o herói de frente ou em três quartos, inclusive no chão |
| `fixa` | `posicao` e `alvo` |
| `travelling` | `posicao`, `fim_posicao`, `alvo` e `alvo_final` opcional |
| `orbita` | `alvo`, `raio` (padrão 10 m), `angulo` (0° em +Z, 90° em +X), `raio_final` e `angulo_final` opcionais |
| `seguir` | `referencia` e `deslocamento` da câmera em eixos de mundo (padrão `[0, 2, 5]`). `alvo` opcional, por padrão a própria referência |

`posicao`, `fim_posicao`, `alvo`, `alvo_final` e `referencia` aceitam coordenadas, marcadores ou objetos da forma `{"ator":"chefe","osso":"mascara","deslocamento":[0,1,0]}`. `ator` é `heroi` ou `chefe`. Sem `osso`, a origem é a raiz. Com osso indisponível, o sistema usa a raiz mais uma altura aproximada. Ossos úteis incluem `cabeca` no herói e `mascara`, `peito`, `bacia` ou `ponta_veda` no chefe. O deslocamento de referência soma-se em eixos de mundo.

Todos os tipos aceitam `fov` e `fov_final` em graus verticais (padrão 60° nos planos de cinema e dinâmico em `jogo`), `altura` e `altura_final` em metros somados ao Y da câmera, e `curva` para interpolar o plano. Valores finais omitidos mantêm o inicial. As curvas são `linear`, `suave` (padrão), `entrada` (acelera) e `saida` (desacelera). O corte é seco por padrão. `mescla_s` faz o plano entrar gradualmente a partir da última pose e lente do anterior. Na raiz, `mescla_camera_s` aplica o mesmo movimento em passagens entre `jogo` e qualquer plano de cinema. O `mescla_s` de um plano tem prioridade, inclusive quando vale zero. A câmera soma os trancos dos impactos depois de calcular o plano. A câmera de jogo evita o cenário. Com a mira ligada, o enquadramento procura manter as botas a 86,5% da altura, contando do topo, com margem para o HUD do chefe. A câmera dá prioridade à cabeça do chefe quando ele preenche o quadro. Um plano de jogo de 0 a 3 s usa `{"id":"mira","tipo":"jogo","inicio":0,"fim":3}`. Os planos de cinema usam os pontos escritos no roteiro.

### Câmeras junto do herói

`duelo`, `aparo` e `impacto_heroi` aceitam `lado` (`"direita"` ou `"esquerda"`), `angulo` em graus a partir das costas na direção do chefe, `distancia` em metros no plano do chão, `altura` em metros e `fracao_heroi` (0,10 a 0,85 da altura total da imagem). A lente ajusta o campo de visão à fração pedida. `suavizacao_s` define o tempo de resposta do deslocamento (padrão 0,12 s; zero para seguir no mesmo quadro). A lente contorna cenário, canelas, tronco, braços e arma do chefe por cápsulas do rig. A posição livre mais próxima do lado pedido tem preferência. Quando nenhum ângulo limpa a visada, `enquadramento.visada_heroi` no relatório sinaliza o trecho para revisão.

- `duelo` começa com 25°, 4,4 m, 1,45 m e 37% do quadro. `manter_osso` tenta preservar um ponto alto ou lateral do chefe, dentro da margem do herói. O ponto pode sair do quadro quando os dois não couberem juntos na lente.
- `aparo` começa com 128°, 3 m e 1,45 m. A lente enquadra do quadril ao elmo, com espaço para a lâmina. `lado`, `angulo` e `distancia` ajustam o ponto de vista. Com `no_contato: true`, o relatório inclui o ID do plano no campo `corte` do evento `parry`.
- `salto` começa com 90°, 23 m e 2,6 m. Aceita `lado`, `angulo`, `distancia`, `abertura` (0,8 a 2, padrão 1) e `antecipacao` (0 a 1, padrão 0,85). A abertura multiplica a lente calculada para manter os dois personagens. Quanto maior a antecipação, mais espaço a câmera reserva para a altura prevista do salto a partir de `apex_height_m`. `pouso` pode fixar um ponto. O padrão usa o alvo da ordem ou o ponto registrado na decolagem. No clipe atual, a decolagem é em 0,80 s, os pés chegam em 2,07 s e a ponta da VEDA bate no marcador em 2,87 s, abrindo a janela de dano até 3,33 s. Reserve mais de 13,55 m da raiz do chefe ao alvo para haver avanço em direção à batida. Para distâncias menores, a raiz recua para encaixar a ponta no ponto marcado. O enquadramento inclui a espada. Sem override de `poeira` ou `poeira_padrao`, o plano reduz a poeira de pouso a 0,22.
- `impacto_heroi` começa com 110°, 3 m, 1,15 m e 60%. Na queda, a posição padrão baixa e vai para o lado para abrir espaço para o Guardião ao fundo. `enquadrar` vale `"inteiro"` ou `"meio"`; a queda e o levantar sempre usam o corpo inteiro. `reacao_apenas: true` mantém o enquadramento de duelo até entrar em `hit`, `block_hit`, `knockdown`, `getup` ou `death`, quando corta para o herói. O intervalo do plano deve cobrir a reação inteira. Com o campo omitido, o enquadramento do herói vale o plano inteiro e serve também para a poção.

```json
[
  {"id":"ombro","tipo":"duelo","inicio":0,"fim":3,"lado":"direita","fracao_heroi":0.38,"manter_osso":"punho_l"},
  {"id":"pouso","tipo":"salto","inicio":3,"fim":6,"pouso":[3,0,2],"lado":"esquerda","abertura":1.1,"antecipacao":0.85},
  {"id":"queda","tipo":"impacto_heroi","inicio":6,"fim":10,"lado":"esquerda","reacao_apenas":true}
]
```

## Tela e câmera lenta

`tela` usa `em` mais os campos que mudam naquele instante. `hud` é um booleano (inicia escondido). `faixas` vai de 0 a 1 (10,5% da altura em cada borda quando em 1). `escuro` é a opacidade do preto de 0 a 1. `transicao_s` aplica uma rampa suave a `faixas`, `escuro` e à opacidade do `hud`. `hud_transicao_s` substitui a duração só para a interface. `cartela` usa `texto`, `duracao_s` e os opcionais `entrada_s` (padrão 0,5) e `saida_s` (0,6).

```json
{"em":2.5,"hud":false,"faixas":1,"transicao_s":0.2,"hud_transicao_s":0.3}
```

`tempo` usa `em`, `escala` de 0 a 1, `rampa_s` (padrão zero) e `curva` (padrão `suave`). A escala começa em 1. Marque o fim da câmera lenta com um segundo evento que volta a 1. Para destacar um aparo, declare `lenta` na ordem do herói. O contato confirmado dispara a lenta, a reação `parried`, o clarão, as faíscas maiores, o anel e o tranco no mesmo passo. A escala multiplica a trilha de `tempo` durante a rampa. `duracao_s`, `entrada_s` e `saida_s` são segundos da apresentação. Os padrões são 0,22 de escala, 0,9 s de duração, 0,04 s de entrada e 0,28 s de saída. Um aparo sem `lenta` usa a reação seca.

```json
{
  "heroi":[{"em":3.21,"acao":"parry","lenta":{"escala":0.22,"duracao_s":0.9}}],
  "planos":[{"id":"aparo-chave","tipo":"aparo","inicio":0,"fim":7,"no_contato":true,"lado":"esquerda"}]
}
```

## Ensaiar e conferir

A partir de `jogo/`:

```sh
godot --headless --path . -- --confronto --validar --res=1920x1080 --saida=medicao/confronto
godot --path . --fixed-fps 60 -- --quadros-confronto --res=960x540 --saida=critico/confronto --de=130 --ate=160 --cada=0.5
godot --path . -- --confronto --demo --res=1920x1080
```

`--de` e `--ate` delimitam um intervalo inclusivo, por padrão toda a linha do tempo. `--cada` vale 1 s por padrão. Os PNGs incluem as faixas, a cartela e o HUD conforme a trilha. O modo reexecuta o roteiro e renderiza cada passo até o último PNG para preservar a idade das partículas e dos efeitos de impacto. `quadro-000060.png` é o quadro do segundo 1. Saídas relativas ficam na pasta-pai de `jogo/`. O roteiro relativo é resolvido dentro de `jogo/`.

`eventos.json` inclui as ordens, golpes, aparos, dano e vida antes/depois, quedas, recuperações, quebras, planos, a série de posições e estados a 10 Hz e a lista `atencao`. Em cada plano, `atencao` indica quantas amostras contêm cada personagem, os dois juntos e as frações mínima, média e máxima da altura total da imagem. A estimativa projeta o segmento da raiz à cabeça e desconta a parte atrás das faixas ou fora da janela. O relatório usa a resolução indicada em `--res`, que determina a proporção do quadro. Oclusões por cenário e a largura da silhueta precisam de revisão nos PNGs.

Para gravar pela janela do Godot, use na raiz do projeto:

```sh
demo/gravar.sh ensaio 1920 1080 confronto
demo/gravar.sh percurso-antigo 1920 1080
```

Os manifestos de `assets/personagens/` definem os tempos usados pelos controladores. Quando faltar um clipe novo, `parry` e `knockdown` usam `hit`, `getup` e `kneel` usam `idle`, `parried` usa `stagger`, `posture_break` usa `kneel_idle`, `posture_rise` dá lugar a `rise`, `threat` usa `phase2`, `prostrado` usa `kneel_idle` e `death_prostrado` dá lugar a `death`. Na falta dos novos ataques, `attack_alto` e `estocada` usam `attack_1`, enquanto `attack_forte` e `attack_salto` usam `attack_2`. O relatório guarda o estado de combate e o clipe exibido em campos separados.
