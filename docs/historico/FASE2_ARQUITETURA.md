> **Documento histórico** — registro de uma fase do desenvolvimento, mantido como diário de engenharia. Para a visão atual, veja o [README](../../README.md) e a [arquitetura](../ARQUITETURA.md).

# Reflex Lab Ultimate v1.6 — Fase 2: Núcleo Modular

## Mudanças

- `main.py`: apenas inicialização via `app.runtime.main()`.
- `app/game_registry.py`: catálogo declarativo de 14 jogos, IDs preservadas e fábrica de cenas.
- `app/screens.py`: menu e tela de placares, com paginação original.
- `app/scene_manager.py`: transições, callbacks de entrada/saída e encerramento idempotente.
- `app/display.py`: resolução virtual 900×650, tela cheia F11, redimensionamento e tradução de mouse.
- `app/runtime.py`: loop principal e serviços compartilhados.
- `games/`: todos os 14 módulos originais preservados sem alterações.
- `core/shared.py` e `scores.json`: mesmo formato, sem migração nesta fase.

## Instalação

No terminal dentro de `ReflexLab_Ultimate_v1_6_Fase2`:

```bat
python -m pip install -r requirements.txt
python main.py
```

Execute testes com `python -m pytest -q` (instale `pytest` caso necessário).

## Compatibilidade

- O arquivo `scores.json` deve ficar na raiz, ao lado de `main.py`.
- Copie o arquivo de recordes anterior com o aplicativo fechado.
- Os nomes das cenas, controles, IDs e regras dos jogos foram preservados.
- O Pygame continua usando 900×650 de resolução virtual; F11 alterna janela/tela cheia.
- Dependências já definidas: pygame-ce e python-chess.

## Suposições

- Windows e Python 3.14 como ambiente principal.
- Sem multiplayer pela rede, banco SQLite ou alterações da IA nesta fase.
- Não há alteração de assets, física, design ou dificuldade dos jogos.

## Pontos de atenção

A importação dinâmica só é feita na inicialização das cenas, depois de chamar `pygame.init()` e `init_fonts()`. Esta fase não realiza testes gráficos completos sem o ambiente Windows do usuário. Caso o computador apresente incompatibilidade com versões recentes de bibliotecas, confirmar o suporte aos pacotes binários instalados.

## Adicionar novo jogo

Crie o novo arquivo em `games/` e adicione `GameSpec` no registro. Enquanto o placar usa `MODE_INFO`, também inclua sua ID e cor em `core/shared.py`. A desvinculação completa desses metadados ficará para uma próxima fase, para não alterar a persistência existente.
