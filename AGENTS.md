# AGENTS.md

Instruções para agentes que trabalharem neste repositório.

## Comandos

```bash
pip install -e ".[dev]"
eda-netflix resumo        # números principais no terminal
eda-netflix relatorio     # reports/relatorio.md + reports/figuras
pytest
ruff check .
ruff format .
```

## Regras

- **Nenhum número digitado à mão** no relatório: tudo vem do CSV via `src/eda/`.
- `data/raw/` é imutável. Correção de dado vai em `normalizar()`, nunca editando o CSV.
- Sentinela `-` sempre vira nulo anulável (`Int64`), nunca `0`.
- Outlier é calculado **por título** (`groupby("titulo").max()`), não por linha.
- Toda função pública tem type hint e docstring em português.
- Mudança de comportamento exige teste em `tests/`.

## Estrutura

```text
src/eda/carga.py      leitura, tipagem, sentinelas, reparo de mojibake
src/eda/perfil.py     forma, período, memória
src/eda/nulos.py      vazios reais vs sentinelas
src/eda/outliers.py   IQR e MAD
src/eda/graficos.py   figuras (backend Agg)
src/eda/relatorio.py  Markdown
src/eda/cli.py        argparse
```

## Armadilhas conhecidas da base

- `Viewership Score` é acumulado (`Σ 11 − Rank`), não audiência.
- `Netflix Exclusive` vazio = "não", não nulo.
- `Last Week Rank` e `Year to Date Rank` usam `-` como sentinela.
- O CSV tem dupla codificação em 276 linhas; `reparar_mojibake` conserta.
- `Days In Top 10` é cumulativo na linha: pegue o `max` por título.
