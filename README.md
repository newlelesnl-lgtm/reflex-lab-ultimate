<div align="center">

# 🎮 Reflex Lab Ultimate

**14 minigames de reflexo, precisão, lógica e tabuleiro em Python + Pygame — com IA, efeitos visuais e placar persistente.**

[![Testes](https://github.com/newlelesnl-lgtm/reflex-lab-ultimate/actions/workflows/tests.yml/badge.svg)](https://github.com/newlelesnl-lgtm/reflex-lab-ultimate/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![Pygame CE](https://img.shields.io/badge/pygame--ce-2.5%2B-5eead4)
![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-green)

<img src="docs/screenshots/menu.png" alt="Menu principal do Reflex Lab Ultimate" width="640">

</div>

---

## Sobre o projeto

O Reflex Lab nasceu como um treino simples de mira e digitação (Aim Trainer e Chuva de Letras) e evoluiu, por iterações, para uma
suíte com **14 jogos**, menu paginado, placar com histórico, tela cheia, ajuda in-game e um motor de IA para Damas e Xadrez.

Os destaques de engenharia:

- **Arquitetura em camadas** com padrão de cenas (`Scene`), registro declarativo de jogos e resolução virtual 900×650 que escala para qualquer janela.
- **IA própria** para Damas (regras brasileiras) e Xadrez: minimax com poda alfa-beta, busca iterativa, 4 dificuldades e processamento em thread, sem travar a interface.
- **Sistema de efeitos** compartilhado (partículas, textos flutuantes, brilho aditivo, clarão e tremida de tela) disparado com uma linha por jogo.
- **Persistência segura**: recordes em JSON com escrita atômica (arquivo temporário + substituição), limite por modo e migração de formatos antigos.
- **Gráficos 100% em código**: sem imagens ou sons externos; o projeto é leve e portátil.
- **Testes automatizados** (pytest) e CI no GitHub Actions rodando em modo headless.

## Capturas de tela

<table>
  <tr>
    <td align="center"><img src="docs/screenshots/aim-trainer.png" width="300"><br><sub><b>Aim Trainer</b> — 50 níveis e combos</sub></td>
    <td align="center"><img src="docs/screenshots/chuva-de-letras.png" width="300"><br><sub><b>Chuva de Letras</b></sub></td>
    <td align="center"><img src="docs/screenshots/digitacao.png" width="300"><br><sub><b>Digitação de Palavras</b></sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/xadrez.png" width="300"><br><sub><b>Xadrez</b> contra IA ou 2 jogadores</sub></td>
    <td align="center"><img src="docs/screenshots/damas.png" width="300"><br><sub><b>Damas</b> (regras brasileiras)</sub></td>
    <td align="center"><img src="docs/screenshots/blocos.png" width="300"><br><sub><b>Blocos em Queda</b></sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/trens.png" width="300"><br><sub><b>Trens e Trilhos</b></sub></td>
    <td align="center"><img src="docs/screenshots/semaforos.png" width="300"><br><sub><b>Semáforos em Caos</b></sub></td>
    <td align="center"><img src="docs/screenshots/metro.png" width="300"><br><sub><b>Metrô Inteligente</b></sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/controle-aereo.png" width="300"><br><sub><b>Controle Aéreo</b></sub></td>
    <td align="center"><img src="docs/screenshots/inspetor.png" width="300"><br><sub><b>Inspetor de Documentos</b></sub></td>
    <td align="center"><img src="docs/screenshots/memoria.png" width="300"><br><sub><b>Memória de Sequências</b></sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/construtor-de-trilhos.png" width="300"><br><sub><b>Construtor de Trilhos</b></sub></td>
    <td align="center"><img src="docs/screenshots/serpente.png" width="300"><br><sub><b>Serpente</b> — fases e infinito</sub></td>
    <td></td>
  </tr>
</table>

## Os 14 jogos

| # | Jogo | Categoria | Como jogar |
|---|------|-----------|-----------|
| 1 | **Aim Trainer** | Precisão | Clique nos alvos. 50 níveis: alvos menores, depois móveis e com tempo de vida cada vez mais curto; combos a cada acerto seguido. |
| 2 | **Chuva de Letras** | Reflexo | Digite a letra antes que ela chegue ao chão. Você tem vidas. |
| 3 | **Digitação de Palavras** | Digitação | 30 s para digitar palavras completas; `ENTER` confirma. |
| 4 | **Trens e Trilhos** | Lógica | Desvie os trens para a estação certa (cliques ou `1`–`6`). Modo fases e modo infinito. |
| 5 | **Controle Aéreo** | Reflexo | Clique no avião e depois na pista da mesma cor. Aviões ignorados saem do radar e custam vida. |
| 6 | **Semáforos em Caos** | Gestão | Alterne os sinais (`ESPAÇO` ou clique). Filas longas irritam os motoristas. |
| 7 | **Memória de Sequências** | Memória | Repita a sequência de luzes (cliques ou `1`–`4`). |
| 8 | **Inspetor de Documentos** | Atenção | Compare cadastro e documento: aprove (`A`) ou rejeite (`N`). As regras mudam por nível. |
| 9 | **Metrô Inteligente** | Planejamento | Ligue estações para levar passageiros ao destino; a demanda muda com o tempo. |
| 10 | **Construtor de Trilhos** | Quebra-cabeça | Monte uma rota da entrada à saída com um número limitado de peças. |
| 11 | **Damas** | Tabuleiro | Regras brasileiras, contra o computador (4 níveis) ou 2 jogadores. |
| 12 | **Xadrez** | Tabuleiro | Regras completas (roque, en passant, promoção), desfazer, contra IA ou 2 jogadores. |
| 13 | **Serpente** | Clássico | Fases com obstáculos ou modo infinito; fruta dourada vale +3. |
| 14 | **Blocos em Queda** | Clássico | Peça fantasma, reserva (`C`), 7-bag, rotação, queda total (`ESPAÇO`). |

### Controles gerais

| Tecla | Ação |
|-------|------|
| `F1` | Ajuda |
| `F11` | Alterna tela cheia / janela |
| `M` | Liga/desliga os efeitos sonoros |
| `P` | Pausa (nos jogos de arcade) |
| `R` | Reinicia a partida |
| `ESC` | Volta (modo → menu → sair) |
| `←` `→` (no menu) | Trocar de página |
| `P` (no menu) | Abrir o placar |

## Como executar

Requer **Python 3.11 ou superior**.

```bash
git clone https://github.com/newlelesnl-lgtm/reflex-lab-ultimate.git
cd reflex-lab-ultimate

python -m venv .venv
# Windows:  .venv\Scripts\activate
# Linux/macOS:  source .venv/bin/activate

python -m pip install -r requirements.txt
python main.py
```

> Usa **`pygame-ce`** (e não `pygame`), que já oferece pacotes prontos para as versões mais novas do Python.
> Se aparecer `No module named pygame`, rode `python -m pip install pygame-ce`.

No Windows também dá para clicar duas vezes em `iniciar_windows.bat`.

### Gerar um executável (Windows)

`build_windows.bat` empacota o jogo com PyInstaller (`--onedir`). Distribua a **pasta inteira** `dist\ReflexLabUltimate`, não só o `.exe`.

## Testes

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

A suíte (17 testes) cobre persistência e migração de placares, escrita atômica, preferências, registro de jogos, a IA, regras
das Damas (captura com promoção, peças capturadas como bloqueio, sem captura dupla) e expiração dos efeitos. Em ambiente sem monitor,
use `SDL_VIDEODRIVER=dummy`. O CI roda tudo nas versões 3.11 e 3.13 do Python.

## Estrutura

```
main.py            ponto de entrada
app/               laço principal, gerenciador de cenas, registro de jogos, tela, menu
core/              base de cenas, HUD, placar, efeitos (fx), IA e tarefas em thread
games/             um módulo por jogo
tests/             testes automatizados
docs/              arquitetura, capturas de tela e histórico de desenvolvimento
```

Veja [`docs/ARQUITETURA.md`](docs/ARQUITETURA.md) para o padrão de cenas, o registro de jogos, a IA e as decisões de projeto.
O caminho percorrido, fase por fase, está em [`docs/historico/`](docs/historico/).

## Onde ficam os recordes

`data/scores.json` e `data/settings.json`, ao lado do programa. Se a pasta não for gravável, usa `%LOCALAPPDATA%\ReflexLabUltimate`.
Esses arquivos não vão para o Git (veja `.gitignore`).

## Limitações conhecidas

- A IA de Damas e Xadrez não é um motor profissional; a força de cada nível não foi medida contra adversários externos.
- A busca da IA roda em thread; em CPUs fracas a taxa de quadros pode oscilar enquanto ela pensa.
- Os sons são procedurais e discretos; não há trilha musical.
- O balanceamento foi ajustado com robôs simuladores e testes de fumaça (todas as 14 cenas, com eventos aleatórios); falta uma rodada com jogadores reais.

## Roadmap

- Mover a busca da IA para processos (`multiprocessing`) para aproveitar vários núcleos.
- Trilha sonora e mais efeitos sonoros.
- Perfis de jogador e ranking com nome.
- Versão para navegador (pygbag / WebAssembly).

## Licença e créditos

Código sob licença [MIT](LICENSE). O Xadrez usa [`python-chess`](https://python-chess.readthedocs.io/) (GPL-3.0) para regras e
geração de lances, instalado como dependência e não incluído neste repositório; o executável gerado com PyInstaller o inclui,
então quem redistribuir esse binário deve observar os termos da GPL-3.0.

Feito por **Wendel Leles** com apoio do Claude (Anthropic) no desenvolvimento e na revisão.
