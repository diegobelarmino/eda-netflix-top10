# AGENTS.md

Instruções para agentes que trabalharem neste repositório.

## Comandos

```bash
pip install -e ".[dev]"
eda-netflix resumo        # números principais no terminal
eda-netflix validar       # integridade da base (código 1 se algo crítico falhar)
eda-netflix relatorio     # reports/relatorio.md + 12 figuras
pytest --cov=eda          # testes e cobertura
ruff check .
ruff format .
```

## Regras

- **Nenhum número digitado à mão** no relatório: tudo vem do CSV via `src/eda/`.
- `data/raw/` é imutável. Correção de dado vai em `normalizar()`, nunca editando o CSV.
- Sentinela `-` sempre vira nulo anulável (`Int64`), nunca `0`.
- Outlier é calculado **por título** (`groupby("titulo")`), não por linha.
- Toda função pública tem type hint e docstring em português.
- Mudança de comportamento exige teste em `tests/`.
- Relatório precisa continuar determinístico: sem datas de geração, sem números
  aleatórios sem semente.

## Estrutura

```text
src/eda/carga.py        leitura, tipagem, sentinelas, reparo de mojibake, hash
src/eda/perfil.py       forma, período, memória
src/eda/nulos.py        vazios reais vs sentinelas
src/eda/outliers.py     IQR e MAD
src/eda/analise.py      concentração, renovação, exclusivo × licenciado, topo
src/eda/integridade.py  17 verificações com status
src/eda/graficos.py     figuras (backend Agg)
src/eda/relatorio.py    Markdown
src/eda/cli.py          argparse: resumo | validar | relatorio
```

## Armadilhas conhecidas da base

- `Days In Top 10` é **acumulado por obra** (título + data de lançamento), não
  sequência: não reinicia quando o título volta ao ranking.
- O contador e o `Viewership Score` já vêm com história anterior a 01/04/2020 em
  18 títulos; máximos podem superar os dias observados.
- `Twilight` e `Cloudy with a Chance of Mea…` são duas obras cada (duas datas de
  lançamento): agrupar só por título mistura as duas.
- `Viewership Score` é `Σ (11 − Rank)`, não audiência.
- `Netflix Exclusive` vazio = "não", não nulo.
- `Last Week Rank` e `Year to Date Rank` usam `-` como sentinela.
- O CSV tem dupla codificação em 276 linhas; `reparar_mojibake` conserta.
- Títulos longos são truncados em 25 caracteres + `…`; 59 títulos são ambíguos e
  um deles colide (`The Twilight Saga: Breaking…`, dois filmes no mesmo dia).
