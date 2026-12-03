# Imagem do Templo do Véu

O perfil padrão, `--qualidade=nativo`, renderiza 3840 × 2160 com FXAA. Em `--qualidade=metalfx`, o MetalFX temporal reconstrói a mesma saída a partir de 1920 × 1080. O argumento `--res=LxA` escolhe outra dimensão de saída e mantém a proporção de cada perfil. As opções funcionam no jogo, no percurso e nas capturas.

A luz fria principal e até dois fogos próximos projetam sombra. As claraboias fixas entram no lightmap UV2. Os raios que escapam pelo teto amostram os mesmos mapas de nebulosa e estrelas usados na cena. Os atores consultam o campo assado de irradiância. Quando a arquitetura é reexportada, as assinaturas de posição, normal, UV2, índices e transformadas conservam o lightmap das partes idênticas. Os trechos alterados usam o campo de sondas até o próximo bake. Os mapas de cor e relevo dos props entregues continuam nos materiais da Tripo. As duas malhas de distância reutilizam esses materiais. Cada arquivo de geometria derivado tem uma assinatura da fonte.

No primeiro carregamento local, o jogo prepara blocos BC com mipmaps no cache de usuário do Godot para os mapas de cor, normais e ORM. A chave identifica o conteúdo do arquivo. Os mapas mantêm suas dimensões originais. Para comparar com o importador sem esse cache, use `--texturas-originais`.

A água amostra quatro cubos projetados em caixa, capturados junto às margens. O reflexo acompanha as ondas de vento, os seis fogos mais próximos, quatro pegadas e a última pancada. A cor rasa e a espuma consultam a profundidade e a distância à pedra num mapa de 256 × 512 gerado do GLB. Uma troca de arquitetura usa o material sem esse mapa até o próximo bake. Para comparar, `--reflexo=ceu` amostra a galáxia e `--reflexo=ssr` ativa o SSR do Forward+. O modo de caixa é `--reflexo=sonda`. Para medir o rebote por volume em toda a arquitetura, use `--gi=volume`. O modo UV2 é `--gi=lightmap`.

## Regerar depois de editar o cenário ou receber as peças

Na pasta `jogo`, execute os comandos na ordem abaixo. Os três primeiros atualizam as sombras, o rebote e as margens da água. O quarto atualiza as malhas distantes das peças novas. O último captura os reflexos com a galeria, os fogos e o ídolo instalados. A abóbada vem do cenário. O recorte histórico de `abertura.py` é usado apenas com o GLB de mesma assinatura.

```sh
blender -b --python-exit-code 1 -P render/bake/sombras.py
blender -b --python-exit-code 1 -P render/bake/irradiancia.py -- --lightmaps
blender -b --python-exit-code 1 -P render/bake/margens.py
blender -b --python-exit-code 1 -P render/bake/distancia.py
godot --headless --path . --import
godot --path . -s res://render/bake/reflexos.gd -- --assar-reflexos --res=320x180
```

A ferramenta UV2 usa o compilador C++ local para rasterizar as ilhas antes de traçar os raios. Os geradores de galáxia, pedra e decalque de fratura ficam em `render/bake/`. O jogo já inclui as texturas geradas. As medições ficam em `../medicao/lookdev/` e as seis poses de cada rodada em `../critico/lookdev/`.

No percurso de demonstração, a vida do Guardião segue os limiares 100, 75, 50, 25 e 0. O controlador planeja as seis entradas de estado a partir da duração dos clipes atuais. O JSON de cada percurso registra os horários, a escala de reprodução, os impactos reais e a vitória. A partida usa as regras normais de dano.


No herói, o carregador encontra as cadeias da capa pelo nome dos ossos. Cria uma biblioteca de animações local ao ator e entrega as rotações dessas juntas ao simulador de molas. A pelve, a coluna e os pontos de fixação acompanham o clipe importado. A massa da barra responde à aceleração e à parada do personagem.
