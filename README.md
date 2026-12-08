# EDA — Netflix Daily Top 10

[![CI](https://github.com/diegobelarmino/eda-netflix-top10/actions/workflows/ci.yml/badge.svg)](https://github.com/diegobelarmino/eda-netflix-top10/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Análise exploratória **reprodutível** do dataset *Netflix Daily Top 10*: tipos de
dados, período, tamanho, nulos e outliers — com o que a leitura rasa deixa passar.

Desafio da jornada de IA da [Rocketseat](https://app.rocketseat.com.br/projects/desenvolvimento-de-ia-estatistica-para-devs).
A resolução vai além do notebook: é um pacote Python testado que gera o relatório
e as figuras a partir do CSV.

```
7.100 linhas · 10 colunas · 645 títulos · 710 dias · 0 lacunas
01/04/2020 → 11/03/2022
```

## As cinco perguntas do desafio

| Pergunta | Resposta |
| --- | --- |
| **Tipos de dados** | 3 datas (`As of`, `Netflix Release Date`, e a derivada), 4 inteiros (`Rank`, `Year to Date Rank`, `Last Week Rank`, `Days In Top 10`, `Viewership Score`), 3 textos/categóricos (`Title`, `Type`, mais os rankings como texto) e 1 booleano implícito (`Netflix Exclusive`) |
| **Período** | 01/04/2020 a 11/03/2022 — 710 dias corridos, **cobertura de 100%** (nenhum dia faltando) |
| **Tamanho** | 7.100 linhas × 10 colunas; 645 títulos únicos; ~5,6 MB em memória após normalização |
| **Nulos** | 2.501 células vazias, **todas** em `Netflix Exclusive` (vazio = "não é exclusivo"). Mais 4.827 sentinelas `-` em `Last Week Rank` (3.968) e `Year to Date Rank` (859), que **não são nulos** |
| **Outliers** | 56 títulos (8,68%) acima de 24 dias no Top 10 pelo IQR; 63 (9,77%) pelo MAD. São longevidade real, não erro |

## Os quatro achados que mudam a leitura

**1. `Viewership Score` não é audiência.** É a soma de `(11 − posição)` por dia.
Confere em **622 de 645 títulos**; nas 23 diferenças, o título já estava no Top 10
antes de 01/04/2020 — ou seja, o score carrega histórico anterior à base.
Comparar títulos por esse campo mede tempo de permanência, não popularidade.

**2. `Netflix Exclusive` vazio não é dado faltante.** São 2.501 linhas de conteúdo
não exclusivo. `isnull().sum()` diz que 35% da coluna está faltando; na prática,
zero está faltando. O campo é um booleano codificado como ausência.

**3. `-` em `Last Week Rank` é informação.** 3.968 linhas (55,9%) são estreias no
Top 10. Converter para nulo apaga exatamente o subconjunto mais interessante —
e o `read_csv` com inferência numérica faria isso silenciosamente.

**4. A cauda é o fenômeno, não o erro.** `Cocomelon` ficou **428 dias** no Top 10,
61× a mediana de 7 dias. Um IQR ingênuo chamaria isso de outlier e seguiria em
frente; é o principal achado da base.

## Outras inconsistências encontradas

| Achado | Quantidade | Tratamento |
| --- | --- | --- |
| Títulos com dupla codificação (`The Queenâ€™s Gambit`) | 276 linhas | reparados por reencodificação; 0 perdas |
| Lançamento posterior à data do ranking | 28 linhas | investigar antes de usar em modelo |
| Categoria truncada (`Concert/Perf…`) | 2 linhas | normalizar para `Concert/Performance` |
| Duplicatas (data + posição) | 0 | — |
| Dias sem registro | 0 | — |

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

Resumo no terminal:

```bash
eda-netflix resumo
```

Relatório completo + figuras:

```bash
eda-netflix relatorio
# relatório: reports/relatorio.md
# figuras:   reports/figuras
```

Sem o console script: `python -m eda relatorio`.

## Estrutura

```text
src/eda/
  carga.py      leitura, tipagem, sentinelas, reparo de encoding
  perfil.py     forma, período, memória, composição
  nulos.py      vazios reais vs sentinelas
  outliers.py   IQR e MAD, lado a lado
  graficos.py   sete figuras, geradas a partir dos dados
  relatorio.py  monta reports/relatorio.md
  cli.py        eda-netflix resumo | relatorio
tests/          39 testes (sentinela, tipagem, encoding, outliers, relatório)
reports/        relatorio.md + figuras
data/raw/       CSV original, versionado
```

## Decisões de método

- **Leitura com `dtype=str`**: nada de inferência silenciosa transformando `-` em nulo.
- **Sentinela antes da estatística**: `-` vira nulo anulável (`Int64`) e é contabilizada à parte.
- **Outlier por título, não por linha**: as linhas repetem o mesmo título a cada dia;
  analisar por linha responderia "quantos registros", não "quais títulos".
- **Dois métodos de outlier**: IQR (Tukey) e MAD z modificado (limiar 3,5). Quando
  discordam, a diferença é informação sobre a forma da distribuição.
- **Nada de número digitado à mão no relatório**: todo valor sai do CSV.

## Comparação com a resolução de referência

O notebook de referência (`eda-solution.ipynb`) percorre `head`, `tail`, `shape`,
`info`, `isnull().sum()`, `describe`, boxplot, histograma e um filtro
`Days In Top 10 >= 100`. É didático e correto no que se propõe.

O que foi feito diferente aqui:

| Referência | Este projeto |
| --- | --- |
| Notebook sequencial, sem reprodutibilidade | pacote com CLI e testes; qualquer pessoa roda igual |
| `isnull().sum()` | separa vazio real de sentinela `-` (4.827 células) |
| `describe` + boxplot | IQR e MAD comparados, com interpretação do fenômeno |
| Não trata a dupla codificação do CSV | 276 linhas reparadas |
| Trata `Days In Top 10` por linha | agrega por título (unidade correta) |
| Não questiona `Viewership Score` | demonstra que é derivado de posição × tempo |
| Sem testes | 39 testes, incluindo os casos de borda do encoding |

## Testes e lint

```bash
pytest
ruff check .
ruff format --check .
```

## Licença

MIT
