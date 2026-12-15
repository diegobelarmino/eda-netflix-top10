# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/).
O projeto segue [versionamento semântico](https://semver.org/lang/pt-BR/).

## [Não lançado]

## [0.2.0] - 2026-12-11

### Adicionado

- `analise.py`: concentração (Gini e curva de Lorenz), renovação mensal,
  catálogo próprio contra licenciado (bootstrap de medianas), tipos de conteúdo,
  reinados no topo, reentradas e casos de borda.
- `integridade.py`: 17 verificações com status e detalhe, separando falhas
  críticas de peculiaridades da fonte.
- Comando `eda-netflix validar`, com código de saída 1 quando uma verificação
  crítica falha.
- Cinco figuras novas: Lorenz, estreias por mês, exclusivo × licenciado,
  composição mensal por tipo e dias observados × acumulado (12 no total).
- Relatório com seções de integridade, análises adicionais, limitações e
  apêndice com o SHA-256 da base.
- `docs/dicionario-de-dados.md`, `data/README.md` e este changelog.
- Cobertura de testes (`pytest-cov`), com piso de 90% no CI.
- 22 testes novos (61 no total): análises, integridade e determinismo do relatório.

### Corrigido

- `Days In Top 10` deixou de ser descrito como sequência: é acumulado por obra,
  não reinicia em reentradas e carrega história anterior à janela.
- Divergências de `Viewership Score` explicadas e quantificadas: 18 títulos com
  histórico anterior, 2 com dia contado duas vezes, 2 títulos que são duas obras
  e 1 colisão de nome truncado.
- Figuras de concentração calculavam Gini negativo quando ordenadas do mais para
  o menos presente.
- Seções do relatório não colam mais tabela e título (blocos unidos por linha em
  branco).
- Memória do DataFrame medida antes de operações que alteram o cache do pandas.

### Alterado

- Números decimais no padrão brasileiro em todo o relatório.
- Chave de auditoria passou a ser `(título, data de lançamento)`, reconhecendo
  647 obras contra 645 títulos.
- README reescrito com os resultados verificados e comparação com a resolução
  oficial do desafio.

## [0.1.0] — 2026-12-07

### Adicionado

- Leitura com `dtype=str`, sentinela `-` como `Int64` e reparo de mojibake.
- Perfil, nulos, outliers por título (IQR e MAD) e sete figuras.
- Relatório em Markdown gerado por código, CLI `resumo` e `relatorio`, 39 testes.
- CI em Python 3.10 a 3.13, lint e formatação com Ruff.
