# EDA — Netflix Daily Top 10

[![CI](https://github.com/diegobelarmino/eda-netflix-top10/actions/workflows/ci.yml/badge.svg)](https://github.com/diegobelarmino/eda-netflix-top10/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Análise exploratória **reprodutível** do dataset *Netflix Daily Top 10* (01/04/2020 a
11/03/2022). Responde às cinco perguntas do desafio da [Rocketseat](https://app.rocketseat.com.br/projects/desenvolvimento-de-ia-estatistica-para-devs)
e vai além: verifica a integridade da base, questiona o significado das colunas e
documenta as armadilhas que uma leitura rasa deixa passar.

O CSV entra; o relatório, as figuras e o veredito de integridade saem. Nenhum
número do relatório é digitado à mão.

```text
7.100 linhas · 10 colunas · 645 títulos · 710 dias · 0 lacunas
01/04/2020 → 11/03/2022 · 24 meses · 100% de cobertura
```

## As cinco perguntas do desafio

| Pergunta | Resposta |
| --- | --- |
| **Tipos de dados** | 10 colunas: 2 datas (`As of`, `Netflix Release Date`), 5 inteiros (`Rank`, `Year to Date Rank`, `Last Week Rank`, `Days In Top 10`, `Viewership Score`), 2 textos/categóricos (`Title`, `Type`) e 1 booleano implícito (`Netflix Exclusive`). A data derivada `as_of` é adicionada na normalização |
| **Período** | 01/04/2020 a 11/03/2022 — 710 dias corridos, cobertura de 100% |
| **Tamanho** | 7.100 linhas × 10 colunas; 645 títulos (647 obras, porque 2 nomes escondem dois lançamentos); 445 KB de CSV, 5,54 MB em memória |
| **Nulos** | 2.501 células vazias, **todas** em `Netflix Exclusive` (vazio = "não"). Mais 4.827 sentinelas `-` em `Last Week Rank` (3.968) e `Year to Date Rank` (859), que **não são nulos** |
| **Outliers** | 54 títulos (8,37%) acima de 24 dias no Top 10 pelo IQR; 61 (9,46%) pelo MAD. Longevidade real, não erro |

## O que a leitura rasa perde

**1. `Days In Top 10` é acumulado, não sequência.** O contador não reinicia quando o
título sai e volta: as 225 reentradas apenas somam 1 ao valor anterior
(`All American` foi de 28 para 29 depois de 462 dias fora). Por isso 20 títulos têm
acumulado maior que os dias observados — a contagem começou antes de 01/04/2020.
`Days In Top 10` também não é audiência: é tempo de permanência.

**2. `Viewership Score` é a soma de `(11 − posição)` por obra.** Confere em 622 de 645
títulos. Nas 23 divergências: 18 acumulados que começam antes da janela, 2 com um dia
contado duas vezes (`Lucifer`, `Too Hot to Handle`), 2 títulos que são duas obras e 1
nome truncado que colide. Comparar títulos por esse campo mede permanência acumulada,
não popularidade.

**3. Um título pode ser duas obras.** `Twilight` e `Cloudy with a Chance of Mea…`
aparecem com duas datas de lançamento: são obras distintas sob o mesmo nome, e o
contador reinicia em cada uma. Agrupar só por `Title` mistura as duas.

**4. `Netflix Exclusive` vazio não é dado faltante.** São 2.501 linhas de conteúdo não
exclusivo. `isnull().sum()` diz que 35,23% da coluna está faltando; na prática, zero
está. O campo é um booleano codificado como ausência.

**5. `-` em `Last Week Rank` é informação.** 3.968 linhas (55,89%) são estreias no
Top 10. Converter para nulo apaga exatamente o subconjunto mais interessante — e a
inferência automática do `read_csv` faria isso em silêncio.

**6. A cauda é o fenômeno, não o erro.** `Cocomelon` ficou 428 dias no Top 10, 61× a
mediana de 7 dias. Um IQR ingênuo chamaria isso de outlier e seguiria em frente.

**7. Os nomes longos vêm truncados e um deles colide.** 59 títulos (505 linhas)
terminam em `…`; `The Twilight Saga: Breaking…` é usado por dois filmes diferentes,
gerando 10 linhas em 5 datas com o mesmo título repetido.

## Além do enunciado

| Análise | Resultado |
| --- | --- |
| **Concentração** | Gini de 0,495; 10 títulos ocupam 14,89% das posições; 105 títulos (16,28%) concentram metade de todos os dias |
| **Renovação** | 645 primeiras aparições em 24 meses (26,9/mês); pico de 43 em 04/2020; 117 títulos reentraram ao menos uma vez |
| **Catálogo × licenciado** | Mediana de 8 dias para exclusivos contra 6 para licenciados; IC 95% da diferença `[0,0; 2,5]` contém zero — não dá para afirmar vantagem |
| **Tipos** | Séries são 62,6% das posições e têm mediana de 9 dias; filmes, 36,8% e 6 dias |
| **Topo** | 154 trocas de líder em 710 dias; 123 títulos passaram pelo 1º lugar; `Cobra Kai` liderou 27 dias |
| **Casos de borda** | 31 títulos de um dia só; 225 reentradas; 505 linhas com nome truncado; 28 lançamentos posteriores à data do ranking |

## Como rodar

Requisitos: Python 3.10+.

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install -e ".[dev]"
```

Três comandos:

```bash
eda-netflix resumo      # números principais no terminal
eda-netflix validar     # verificações de integridade (código 1 se algo crítico falhar)
eda-netflix relatorio   # reports/relatorio.md + 12 figuras
```

Sem o console script: `python -m eda relatorio`. O relatório completo está em
[`reports/relatorio.md`](reports/relatorio.md).

## Resultados

| | |
| --- | --- |
| ![Concentração](reports/figuras/lorenz.png) | ![Estreias por mês](reports/figuras/estreias_mes.png) |
| ![Dias observados contra acumulado](reports/figuras/dias_vs_acumulado.png) | ![Distribuição de dias](reports/figuras/distribuicao_dias.png) |

## Estrutura

```text
src/eda/
  carga.py        leitura, tipagem, sentinelas, reparo de mojibake, hash do CSV
  perfil.py       forma, período, memória, composição
  nulos.py        vazios reais vs sentinelas
  outliers.py     IQR e MAD, lado a lado
  analise.py      concentração, renovação, exclusivo × licenciado, topo, bordas
  integridade.py  17 verificações com status e detalhe
  graficos.py     12 figuras, backend Agg
  relatorio.py    monta reports/relatorio.md
  cli.py          resumo | validar | relatorio
tests/            61 testes (tipagem, sentinela, encoding, outliers, análises,
                  integridade, relatório determinístico)
reports/          relatorio.md + figuras
data/raw/         CSV original, versionado e imutável
docs/             dicionário de dados
```

## Decisões de método

- **Leitura com `dtype=str`**: nada de inferência silenciosa transformando `-` em nulo.
- **Sentinela antes da estatística**: `-` vira nulo anulável (`Int64`) e é contabilizada
  à parte.
- **Unidade de análise é o título**, com a ressalva de que 2 títulos são 2 obras cada;
  as verificações usam a chave `(título, data de lançamento)`.
- **Dois métodos de outlier**: IQR (Tukey) e MAD z modificado (limiar 3,5). Quando
  discordam, a diferença é informação sobre a forma da distribuição.
- **Intervalo de confiança por bootstrap** (4.000 reamostragens, semente 42), sem
  dependência de SciPy.
- **Nenhum número digitado à mão**: todo valor do relatório sai do CSV.

## Comparação com a resolução de referência

O notebook oficial [`rocketseat-education/ia-challenge-eda`](https://github.com/rocketseat-education/ia-challenge-eda)
percorre `head`, `tail`, `shape`, `info`, `isnull().sum()`, `describe`, boxplot,
histograma e um filtro `Days In Top 10 >= 100`. É didático e correto no que se propõe.

O que este projeto faz diferente:

| Referência | Este projeto |
| --- | --- |
| Notebook sequencial, sem reprodutibilidade | pacote com CLI, testes e relatório gerado por código |
| `isnull().sum()` | separa vazio real de sentinela `-` (4.827 células) |
| `describe` + boxplot | IQR e MAD comparados, com interpretação do fenômeno |
| Não trata a dupla codificação do CSV | 276 linhas reparadas |
| Não questiona `Viewership Score` | demonstra que é `Σ (11 − posição)` e aponta as 23 exceções |
| Não interpreta `Days In Top 10` | mostra que é acumulado, não reinicia em reentradas e carrega história anterior à janela |
| Não verifica integridade | 17 verificações automáticas (`eda-netflix validar`) |
| Sem testes | 61 testes, 95% de cobertura |

## Testes e lint

```bash
pytest --cov=eda
ruff check .
ruff format --check .
```

## Limitações

- A base é o Top 10 diário dos **EUA**. Posição no ranking não é audiência em horas
  nem em assinantes.
- `Viewership Score` e `Days In Top 10` acumulam desde a primeira entrada, inclusive
  dias anteriores a 01/04/2020; não são comparáveis entre obras com históricos
  diferentes.
- Nomes truncados em 25 caracteres impedem separar títulos parecidos.
- O período termina em 11/03/2022; tendências não valem para depois dessa data.

## Licença

MIT.
