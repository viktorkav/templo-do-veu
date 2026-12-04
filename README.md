# Templo do Véu

> Faz parte da [base de IA do ViktorKav](https://github.com/viktorkav/ia), com prompts, skills e projetos inteiros para usar como ponto de partida.

Desça até o templo sob a Via Láctea e enfrente o Guardião de 12 metros. Este é o recorte de souls-like do vídeo de ViktorKav com a Tripo, construído em Blender e Godot 4.7.2.

**[Jogar no navegador](https://viktorkav.com.br/apoio/templo-do-veu/)** · [Baixar os modelos](https://github.com/viktorkav/templo-do-veu/releases/download/v1.0/modelos-templo.zip)

[Baixar a edição jogável do site para hospedar localmente](https://github.com/viktorkav/templo-do-veu/releases/download/v1.1/templo-web.zip). Extraia e execute `python3 -m http.server 8000` dentro da pasta extraída. Abra `http://localhost:8000/jogo.html`. Esse pacote preserva os personagens e clipes finais do vídeo.

SHA-256 do pacote de modelos: `4d64a1e6a5b7b9949c7b0a4a7c0813adab91e35aa3850f6ce43f4cc019f08263`.

## O que foi pedido à IA

Comece pelo [pedido original do Victor](docs/PEDIDO.md) e pelo [contrato do construtor](docs/CONTRATO.md). O contrato reúne o desenho do templo, as dimensões dos personagens, os estados do combate, os arquivos que cada frente precisava entregar e o critério de revisão. O [relato da construção](docs/PROCESSO.md) mostra o que aconteceu nas rodadas, como os críticos avaliaram a imagem e por que a equipe trocou os esqueletos. As [fichas de geração](docs/fichas/) descrevem os personagens, as armas e as peças.

## Abrir o projeto

1. Instale o Godot 4.7.2 e baixe ou clone este repositório.
2. Extraia o ZIP de modelos da release **dentro de `jogo/`**. Confira se existe `jogo/assets/cenario/templo.glb`.
3. Importe `jogo/project.godot` no editor, aguarde a importação das texturas e aperte **F6** com a cena Templo aberta ou **F5** para iniciar o projeto.

Para rodar pela linha de comando, use `godot --headless --path jogo --import` e depois `godot --path jogo -- --res=1280x720`. Os scripts em `combat/` leem as janelas de ataque e esquiva. Em `world/` ficam o carregamento dos modelos, os marcadores e as colisões. Em `render/` ficam luz, materiais e efeitos. Essas três pastas estão dentro de `jogo/`.

O ZIP contém o templo, as peças, texturas, herói e chefe editáveis. Nos dois GLBs de personagens, incluímos a versão animada pela equipe no Blender. O jogo publicado usa as capturas do Mixamo ajustadas aos rigs finais. Os registros e scripts em [rig-mixamo](rig-mixamo/) documentam os clipes, a preparação e a transferência para quem trabalhar com os próprios downloads da Adobe. O [guia da Adobe](https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html) descreve o uso em jogos.

## Controles

| Ação | Mouse e teclado | Controle Xbox |
|---|---|---|
| Iniciar ou recomeçar | Enter | A |
| Andar e correr | WASD, Shift para correr | Analógico esquerdo, curso cheio ou L3 para correr |
| Girar a câmera | Mouse | Analógico direito |
| Travar ou soltar o Guardião | Q ou clique da roda | R3 |
| Golpear | Botão esquerdo | RB ou RT |
| Rolar | Espaço | B |
| Aparar | F | Y |
| Manter guarda | G | LB ou LT |
| Beber poção | E | X |
| Pausar e retomar | Esc | Menu |

O navegador precisa de WebGL 2. Depois de entrar, clique na área de jogo para capturar o mouse. Com controle, pressione um botão com a janela do jogo ativa.

## Exportar para WebGL

Instale os templates de exportação da mesma versão do Godot e execute `python3 web/exportar.py` na raiz. A cópia de trabalho e a página exportada ficam em `build/`. Sirva `build/web/` por HTTP local ou HTTPS. O arquivo de entrada é `jogo.html`.

[Créditos do céu](docs/CREDITOS-CEU.md) · [Licença do Godot](https://godotengine.org/license/)

## Licença

O código e o material autoral deste repositório estão sob a [licença MIT](LICENSE). O céu vem da visualização da NASA/SVS, com o crédito descrito em [Créditos do céu](docs/CREDITOS-CEU.md), e as animações dos personagens usam capturas do Mixamo, que seguem os termos da Adobe.
