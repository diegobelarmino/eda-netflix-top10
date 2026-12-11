# Dicionário de dados

Base: `data/raw/netflix_daily_top_10.csv` — CSV distribuído no desafio da
Rocketseat, versionado sem alterações. SHA-256 em [data/README.md](../data/README.md).

Cada linha é uma posição do Top 10 diário da Netflix nos EUA. A chave natural é
`(As of, Rank)`; `(Title, Netflix Release Date)` identifica a obra.

## Colunas originais

| Coluna | No CSV | Após normalização | Semântica | Cuidados |
| --- | --- | --- | --- | --- |
| `As of` | data `YYYY-MM-DD` | `as_of` (datetime) | Dia a que o ranking se refere | 710 dias consecutivos, sem lacunas |
| `Rank` | inteiro 1..10 | `rank` (`Int64`) | Posição no Top 10 do dia | 10 posições por dia; chave única com `As of` |
| `Year to Date Rank` | inteiro 1..10 ou `-` | `ytd_rank` (`Int64`) | Posição acumulada no ano | `-` = sem ranking no período; **não é nulo** |
| `Last Week Rank` | inteiro 1..10 ou `-` | `last_week_rank` (`Int64`) | Posição na semana anterior | `-` = estreia no Top 10; 3.968 linhas |
| `Title` | texto | `titulo` (texto reparado) | Nome do título | Truncado em 25 caracteres + `…`; 59 títulos ambíguos |
| `Type` | texto | `tipo` (texto) | Formato do conteúdo | `TV Show`, `Movie`, `Stand-Up Comedy`, `Concert/Perf…` |
| `Netflix Exclusive` | `Yes` ou vazio | `exclusivo` (bool) | Conteúdo exclusivo Netflix | Vazio significa **não**, não desconhecido |
| `Netflix Release Date` | `Mmm DD, YYYY` | `release_date` (datetime) | Data de lançamento no catálogo | 28 lançamentos posteriores à data do ranking |
| `Days In Top 10` | inteiro ≥ 1 | `days_in_top10` (`Int64`) | Dias acumulados da obra no Top 10 | Acumulado, **não** sequência; não reinicia em reentradas |
| `Viewership Score` | inteiro ≥ 1 | `viewership_score` (`Int64`) | `Σ (11 − Rank)` por dia da obra | Acumulado por obra; carrega história anterior à janela |

## Colunas derivadas

| Coluna | Fórmula | Uso |
| --- | --- | --- |
| `as_of`, `release_date` | `pd.to_datetime` | Datas comparáveis |
| `rank`, `ytd_rank`, `last_week_rank`, `days_in_top10`, `viewership_score` | `Int64`, com `-` → `pd.NA` | Estatística sem sentinela disfarçada de número |
| `exclusivo` | `Netflix Exclusive == "Yes"` | Booleano explícito |
| `titulo`, `tipo` | `reparar_mojibake` + `strip` | Corrige as 276 linhas com dupla codificação |

## Três armadilhas verificadas nos dados

### 1. `Days In Top 10` é acumulado, não sequência

O contador soma 1 por dia em que a obra aparece, inclusive depois de ausências.
Em 225 das 226 reentradas o valor continua de onde parou — por exemplo,
`All American` vai de 28 para 29 depois de 462 dias fora do ranking. Se a obra
começou antes de 01/04/2020, o contador já vem maior que o número de linhas
observadas (18 títulos). Portanto:

- **dias observados** na janela = número de linhas da obra;
- **dias acumulados informados** = maior `Days In Top 10` da obra.

### 2. O contador reinicia quando muda a data de lançamento

`Twilight` e `Cloudy with a Chance of Mea…` aparecem com duas datas de
lançamento. São duas obras diferentes sob o mesmo nome: o contador e o score
reiniciam em cada uma. Agrupar só por `Title` mistura as duas. Use a chave
`(titulo, release_date)` (647 obras contra 645 títulos).

### 3. Nomes truncados colidem

`The Twilight Saga: Breaking…` é usado por dois filmes no mesmo dia, gerando 10
linhas em 5 datas com o mesmo título repetido. A chave `(As of, Rank)` continua
única, mas `(As of, Title)` não é. Nenhum nome foi inventado: o truncamento é
perda na origem e está sinalizado em `eda-netflix validar`.

## Verificações automáticas

`eda-netflix validar` roda 17 checagens, entre críticas e de atenção. As críticas
cobrem esquema, faixa de `Rank`, 10 posições por dia, chave única, calendário,
tipos inteiros, rankings semanais, exclusividade, títulos e encoding.
