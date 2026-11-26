# Arquitetura

Reflex Lab Ultimate é uma aplicação Pygame organizada em camadas pequenas, com dependências em um só sentido:
`app/` (orquestração) → `core/` (serviços compartilhados) ← `games/` (jogos independentes).

```
main.py                 ponto de entrada (só chama app.runtime.main)
app/
  runtime.py            laço principal: eventos → cena atual → desenho → tela
  scene_manager.py      troca de cenas, on_enter/on_exit, efeitos por cima da cena
  game_registry.py      catálogo declarativo dos jogos (GameSpec) e fábrica de cenas
  display.py            resolução virtual 900×650, F11, redimensionamento, mouse traduzido
  screens.py            menu paginado e tela de placares
  preferences.py        settings.json e pasta de dados (ao lado do EXE ou em %LOCALAPPDATA%)
  experience.py         ajuda (F1) e som procedural opcional (M)
core/
  shared.py             Scene base, fontes, cores, HUD, painéis, ScoreBoard (JSON atômico)
  arcade.py             ArcadeScene: cronômetro, vidas, pausa, ranking, nível e efeitos
  fx.py                 partículas, textos flutuantes, brilho, clarão e tremida de tela
  ai_engines.py         IA de Damas e Xadrez (minimax com poda alfa-beta)
  ai_tasks.py           ThinkingTask: IA em thread, com descarte de respostas obsoletas
games/                  14 módulos, um por jogo
tests/                  pytest (lógica, persistência, registro, regras e efeitos)
```

## Padrão de cena

Todo jogo é uma `Scene` com cinco métodos: `on_enter`, `on_exit`, `handle_event`, `update(dt)` e `draw(surface)`.
`handle_event` devolve o nome da próxima cena (ou `'quit'`), então um jogo nunca conhece os outros.
O `SceneManager` chama `update/draw` e depois desenha `scene.fx` por cima, de modo que os jogos só **disparam** efeitos
(`self.fx.burst(...)`, `self.fx.text(...)`, `self.fx.shake(...)`) e não se preocupam em desenhá-los.

## Resolução virtual

Os jogos desenham sempre num canvas 900×650. O `DisplayManager` escala para a janela ou tela cheia, mantém a proporção e
converte as coordenadas do mouse de volta para o espaço virtual. A tremida de tela é só um deslocamento no `present()`.

## Registro de jogos

Adicionar um jogo exige um módulo em `games/`, uma linha `GameSpec` em `app/game_registry.py` e a entrada correspondente
em `MODE_INFO` (`core/shared.py`). O módulo só é importado depois de `pygame.init()` e `init_fonts()`, e uma validação
na inicialização garante que registro e `MODE_INFO` tenham as mesmas IDs.

## ArcadeScene

Os jogos de fases cronometradas (Semáforos, Metrô, Controle Aéreo, Memória, Inspetor e Construtor de Trilhos) herdam de
`ArcadeScene`; os demais (Aim Trainer, Chuva de Letras, Digitação, Trens, Damas, Xadrez, Serpente e Blocos) usam `Scene` direto
porque têm regras ou ciclos próprios. `ArcadeScene` já traz cronômetro, vidas opcionais, pausa (P), tela de resultado, gravação no placar,
posição no ranking, detecção de recorde e efeitos de acerto/erro/subida de nível. Quem herda dela implementa apenas `setup`,
a entrada, o `tick` e o desenho do campo.

## IA de Damas e Xadrez

`core/ai_engines.py` implementa minimax com poda alfa-beta, busca iterativa e limite de nós/tempo por dificuldade
(Easy, Medium, Hard, Broken). A busca roda numa thread (`ThinkingTask`) para a interface não travar; cada pedido recebe um token
e respostas de partidas já reiniciadas ou desfeitas são descartadas. O Xadrez usa `python-chess` para regras e geração de lances.
A IA não é um motor profissional e sua força não foi medida contra adversários externos.

## Persistência

`ScoreBoard` grava `scores.json` por modo (até 1000 registros) com escrita atômica: arquivo temporário na mesma pasta e
substituição só depois de gravar por completo, então uma falha não corrompe o último arquivo salvo. Registros de Damas e Xadrez
guardam resultado, adversário, dificuldade, jogadas e duração. As preferências ficam em `settings.json`.

## Decisões e limites conhecidos

- **pygame-ce** em vez de pygame: tem wheels para versões novas do Python (usado no Python 3.14 no Windows).
- Sem arquivos de imagem ou som: gráficos desenhados em código e sons procedurais, o que deixa o projeto leve e portátil.
- Em CPython, uma thread de IA divide a CPU com a interface por causa da GIL; em máquinas fracas o quadro pode oscilar.
  Migrar a busca para processos é o caminho natural.
- Os testes automatizados cobrem lógica, persistência e regras; a sensação de jogo (balanceamento) foi ajustada com robôs
  simuladores e ainda se beneficia de testes com jogadores reais.
