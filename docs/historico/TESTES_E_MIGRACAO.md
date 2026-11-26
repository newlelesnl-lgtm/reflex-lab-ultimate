> **Documento histórico** — registro de uma fase do desenvolvimento, mantido como diário de engenharia. Para a visão atual, veja o [README](../../README.md) e a [arquitetura](../ARQUITETURA.md).

# Reflex Lab Ultimate — Fase 1 (estabilização)

## Escopo entregue

Base: v1.4. Os 14 jogos, modos, tela cheia (F11), 50 níveis do Aim Trainer e níveis de IA existentes foram mantidos.

Correções pontuais em `core/shared.py`:
- O campo `jogadas` das partidas de Damas/Xadrez é preservado na leitura dos resultados.
- `ScoreBoard._save()` grava um arquivo temporário na mesma pasta e só depois substitui o `scores.json` de maneira atômica. Em falha, o último arquivo salvo não é sobrescrito pela metade.

## Instalação e execução no Windows

Abra o CMD na pasta `ReflexLab_Ultimate`:

```bat
python -m pip install -r requirements.txt
python main.py
```

## Testes mínimos

```bat
python -m pip install pytest
python -m pytest -q
```

Cobrem: sintaxe de todos os arquivos Python; existência dos 14 módulos e suas cenas; compatibilidade do JSON antigo; persistência de adversário, dificuldade, jogadas e resultados; falha simulada na substituição do placar.

## Migração / atualização

1. Faça backup da pasta atual e do `scores.json`.
2. Extraia a nova pasta em outro local.
3. Copie **seu** `scores.json` para a raiz `ReflexLab_Ultimate` nova.
4. Rode os testes e inicie o programa.

**Atenção:** como na versão anterior, apenas os 1000 melhores registros por jogo são retidos. Esta versão não migra para SQLite, não fortalece a IA e não implementa novos modos de jogo. Não há mecanismo de recuperação de registros que já tenham sido descartados nas versões antigas.

## Limites de validação

Os testes de lógica/persistência são executáveis sem janela gráfica. O comportamento visual, desempenho em tela cheia e as regras completas dos 14 jogos ainda exigem testes em um ambiente Pygame Windows.

## Premissas explícitas

- `[LINGUAGEM] = Python`.
- `[PROJETO] = Reflex Lab Ultimate v1.4`.
- `[FUNCIONALIDADE] = Fase 1: estabilização inicial, proteção de dados e testes mínimos`, por ser a próxima etapa indicada na análise arquitetural.
- Nenhuma alteração de arquitetura ampla ou migração de banco nesta entrega.
