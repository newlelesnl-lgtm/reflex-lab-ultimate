> **Documento histórico** — registro de uma fase do desenvolvimento, mantido como diário de engenharia. Para a visão atual, veja o [README](../../README.md) e a [arquitetura](../ARQUITETURA.md).

# Reflex Lab Ultimate v1.8 — Polimento

Base: v1.7 (fases 4, 5 e 6 preservadas: IA em thread, F1/F11/M, preferências, build do EXE).

## Efeitos a cada acerto e erro (novo `core/fx.py`)
Todo jogo tem `self.fx`: partículas, textos flutuantes (+1, COMBO, NÍVEL), clarão de tela, tremida de tela e brilho (glow).
O `SceneManager` desenha os efeitos por cima de cada cena e o `DisplayManager` aplica a tremida.
Acertos soltam partículas e texto; erros tremem a tela com clarão vermelho; subir de nível dá clarão amarelo e aviso.
Xadrez e Damas: faíscas ao mover, explosão nas capturas, aviso de xeque, xeque-mate, roque, promoção e dama coroada.

## Design e layout
Fundo animado (estrelas e vinheta), placar superior com relevo, painel padrão de pausa e fim de jogo (P pausa em todos os jogos de arcade),
menu com brilho nos cartões ao passar o mouse e recorde (V/E/D em Damas e Xadrez), peças com relevo e coroa nas Damas, alvos, botões e pistas com brilho.
Blocos: peça fantasma, reserva e próxima peça desenhadas, painel lateral com pontos, linhas, nível, tempo e recorde.

## Balanceamento (validado por simulação com robôs)
- **Semáforos:** carros fazem fila, perdem a paciência e custam vida; troca de sinal tem 0,8 s de vermelho duplo. Sem jogar, a partida acaba em ~27 s.
- **Metrô:** passageiros têm destino; a demanda (linhas amarelas) muda a cada 14-26 s; máximo de 4 linhas. Ligações fixas não bastam mais.
- **Construtor de Trilhos:** entrada, saída e pedras aleatórios, rota validada automaticamente, peças limitadas, botão de pular.
- **Controle Aéreo:** aviões sem comando cruzam a tela e saem do radar (custa vida) em vez de ficar parados no centro.
- **Inspetor:** regras novas por nível (validade, nascimento), tempo por documento que diminui, 3 vidas.
- **Memória:** 3 vidas, repete a mesma sequência após o erro, luzes aceleram, feedback no clique.

## Correções de regras
- **Blocos:** a peça I não "anda" mais ao girar; sacola de 7 peças; teclas repetem ao segurar; tempo de travamento; queda total pontua.
- **Damas:** captura que chega à última fileira continua se houver mais peças; peças já capturadas bloqueiam o caminho e nunca são capturadas duas vezes (a IA da v1.7 usa as mesmas regras).
- **Serpente:** fila de viradas (toques rápidos), paredes nunca nascem sobre a cobra, fruta dourada (+3), pausa.

## Testes
`python -m pytest -q` (inclui `tests/test_polish.py`).

Na publicação do repositório, a suíte (17 testes) foi executada com **pygame-ce 2.5.8 e python-chess 1.11** reais em modo headless
(`SDL_VIDEODRIVER=dummy`), e todas as 14 cenas foram percorridas por um teste de fumaça com eventos aleatórios, sem exceções.
O Xadrez foi jogado de ponta a ponta contra a IA (cliques, xeque-mate, promoção e desfazer). Ainda vale uma jogatina manual em PC Windows
para avaliar a sensação de jogo, desempenho em tela cheia e áudio.
