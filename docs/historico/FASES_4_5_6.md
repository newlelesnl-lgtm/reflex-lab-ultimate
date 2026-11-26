> **Documento histórico** — registro de uma fase do desenvolvimento, mantido como diário de engenharia. Para a visão atual, veja o [README](../../README.md) e a [arquitetura](../ARQUITETURA.md).

# Reflex Lab Ultimate v1.7 — Fases 4, 5 e 6

## Fase 4 — IA
- Damas: motor de busca separado, avaliação posicional, ordenação de movimentos, poda alfa-beta, busca iterativa e limites de nós/tempo.
- Xadrez: motor separado com avaliação posicional e busca alfa-beta iterativa.
- Easy, Medium, Hard e Broken têm orçamentos progressivos; Broken não é um motor profissional.
- Processamento em thread permite manter os desenhos/eventos responsivos. Não encerra à força trabalhos iniciados; respostas desatualizadas são descartadas.
- O limite configurado é por análise, mas a thread pode consumir CPU enquanto conclui o trabalho. Validar o desempenho nos computadores de destino.

## Fase 5 — UX e áudio
- F1: tela de ajuda. F11: tela cheia. M: liga/desliga efeito curto de clique, quando o mixer está disponível.
- Preferências em JSON por computador. Não adicionamos SQL.
- Design dos 14 jogos preservado, com recursos compartilhados novos e opcionais.

## Fase 6 — Windows
- `build_windows.bat`: empacota em `dist\ReflexLabUltimate` usando PyInstaller `--onedir`.
- Distribuir a pasta inteira, não apenas o EXE.
- `data/scores.json` e `data/settings.json` ficam ao lado do executável quando houver permissão; caso contrário, em `%LOCALAPPDATA%\ReflexLabUltimate`.
- O placar legado da raiz é importado automaticamente quando o novo arquivo ainda não existir.
- Compilação do executável deve ser feita **no Windows**, na versão do Python escolhida, e validada nesse sistema. Não incluímos binário compilado.

## Testes
`python -m pip install -r requirements.txt pytest` e `python -m pytest -q`.
Executar `python main.py`, conferir som opcional, F1/F11/M, Damas e Xadrez contra IA, reiniciar enquanto a IA pensa, placares após fechar/reabrir, e distribuição em outro computador.

## Limitações
- O Python `ThreadPoolExecutor` não garante paralelismo completo para pesquisa CPU-bound no CPython; a interface pode ficar menos fluida em CPU fraca. Uma futura versão pode migrar para processos.
- Sons procedurais são discretos; não há trilha musical nem biblioteca de assets.
- A força da IA não foi aferida por partidas com adversários humanos ou motores profissionais.
