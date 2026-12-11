# Análise exploratória — Netflix Daily Top 10

Desafio de IA da Rocketseat, resolvido como pacote Python reprodutível: o CSV entra, o relatório e as figuras saem. Todos os números abaixo são calculados pelo código em `src/eda/`.

Base: `7100 linhas × 10 colunas`, 645 títulos, de 01/04/2020 a 11/03/2022.

## Resumo executivo

| Pergunta | Resposta |
| --- | --- |
| Tipos de dados | 10 colunas: 2 datas, 5 inteiros, 2 textos/categóricos e 1 booleano implícito |
| Período | 01/04/2020 a 11/03/2022 (710 dias, cobertura 100,00%) |
| Tamanho | 7.100 linhas, 10 colunas, 5,54 MB em memória, 645 títulos únicos |
| Dados nulos | 2.501 células vazias, todas em `Netflix Exclusive`; mais 4.827 sentinelas `-` que não são nulos |
| Outliers | 54 títulos (8,37%) acima de 24 dias pelo IQR — longevidade real, não erro |

### Sete achados que mudam a leitura

1. **`Days In Top 10` é acumulado, não sequência.** O contador não reinicia quando o título sai e volta: as 225 reentradas apenas somam 1 ao valor anterior (All American ia de 28 para 29 depois de 462 dias fora). Por isso 20 títulos têm acumulado maior que os dias observados — a contagem começou antes de 01/04/2020.

2. **`Viewership Score` é a soma de `(11 − posição)` por obra.** Confere em 622 de 645 títulos. Nas 23 divergências: 18 acumulados que começam antes da janela, 2 com um dia contado duas vezes, 2 títulos que são duas obras e 1 nome truncado que colide. Comparar títulos por esse campo mede permanência acumulada, não audiência.

3. **Um título pode ser duas obras.** 2 títulos aparecem com duas datas de lançamento (`Twilight` e `Cloudy with a Chance of Mea…`): são obras distintas sob o mesmo nome, e o contador reinicia em cada uma. Agrupar só por título mistura as duas.

4. **`Netflix Exclusive` vazio não é dado faltante.** São 2.501 linhas de conteúdo não exclusivo. `isnull().sum()` diz que 35,23% da coluna está faltando; na prática, zero está.

5. **`-` em `Last Week Rank` é informação.** 3.968 linhas (55,89%) são estreias no Top 10. Converter para nulo apaga o subconjunto mais interessante da base — e a inferência automática do `read_csv` faria isso em silêncio.

6. **A cauda é o fenômeno, não o erro.** `Cocomelon` ficou 428 dias no Top 10, 61× a mediana de 7 dias. Um IQR ingênuo chamaria isso de outlier e seguiria em frente.

7. **Os nomes longos vêm truncados e um deles colide.** 59 títulos (505 linhas) terminam em `…`; `The Twilight Saga: Breaking…` é usado por dois filmes diferentes, gerando 10 linhas em 5 datas com o mesmo título repetido.

## 1. Período da análise

| Métrica | Valor |
| --- | --- |
| Primeiro dia | 01/04/2020 |
| Último dia | 11/03/2022 |
| Duração | 710 dias corridos |
| Dias com registro | 710 |
| Cobertura | 100,00% |
| Lacunas | nenhuma |
| Posições por dia | 10 posições em 710 dias |

Painel balanceado: dez posições por dia, todos os dias do intervalo. Isso permite comparar períodos sem ponderar por volume — e qualquer lacuna seria visível.

## 2. Tipos de dados disponíveis

| Coluna | Tipo lógico | Valores únicos | Exemplo |
| --- | --- | --- | --- |
| As of | data (texto no CSV) | 710 | `2020-04-01` |
| Rank | inteiro 1..10 | 10 | `1` |
| Year to Date Rank | inteiro ou '-' | 11 | `1` |
| Last Week Rank | inteiro ou '-' | 11 | `1` |
| Title | texto, truncado em 25 caracteres | 645 | `Tiger King: Murder, Mayhem …` |
| Type | categórico | 4 | `TV Show` |
| Netflix Exclusive | booleano ('Yes' ou vazio) | 1 | `Yes` |
| Netflix Release Date | data 'Mmm DD, YYYY' | 414 | `Mar 20, 2020` |
| Days In Top 10 | inteiro ≥ 1 (acumulado por obra) | 428 | `9` |
| Viewership Score | inteiro acumulado por obra | 779 | `90` |

No CSV tudo chega como texto. A normalização converte datas, inteiros anuláveis (preservando `-` como ausência de valor) e um booleano derivado de `Netflix Exclusive`.

## 3. Tamanho da base

| Métrica | Valor |
| --- | --- |
| Linhas | 7.100 |
| Colunas | 10 |
| Títulos únicos | 645 |
| Memória do DataFrame normalizado | 5,54 MB |
| Duplicatas na chave (data + posição) | 0 |
| Posições ocupadas por conteúdo exclusivo | 4.599 (64,77%) |
| Títulos com mais de uma aparição | 117 |

## 4. Dados nulos

| Coluna | Vazios | Sentinelas `-` | O que significa |
| --- | --- | --- | --- |
| As of | 0 | 0 | obrigatória, sem lacunas |
| Rank | 0 | 0 | obrigatória, sem lacunas |
| Year to Date Rank | 0 | 859 | sentinela '-': não se aplica (novo no Top 10 / sem ranking) |
| Last Week Rank | 0 | 3.968 | sentinela '-': não se aplica (novo no Top 10 / sem ranking) |
| Title | 0 | 0 | obrigatória, sem lacunas |
| Type | 0 | 0 | obrigatória, sem lacunas |
| Netflix Exclusive | 2.501 | 0 | booleano codificado: vazio = não exclusivo |
| Netflix Release Date | 0 | 0 | sem lacunas |
| Days In Top 10 | 0 | 0 | obrigatória, sem lacunas |
| Viewership Score | 0 | 0 | obrigatória, sem lacunas |

Vazios reais: **2.501** células, todas em `Netflix Exclusive`. O padrão é estrutural (ausência = "não"), não aleatório: imputar média ou descartar linhas seria pior do que interpretar o campo como booleano.

As sentinelas somam **4.827** células: 3.968 em `Last Week Rank` e 859 em `Year to Date Rank`. Representam títulos sem posição anterior — a primeira aparição no ranking.

## 5. Outliers

A unidade de análise é o **título** (as linhas repetem o mesmo título a cada dia). Como `Days In Top 10` é acumulado e pode incluir dias anteriores à janela, os dois cortes são calculados: dias observados e acumulado informado.

| Métrica | Método | Referência | Outliers | % dos títulos |
| --- | --- | --- | --- | --- |
| Dias observados | IQR (1,5×) | acima de 24 dias (Q3 = 12) | 54 | 8,37% |
| Dias observados | MAD z (>3.5) | mediana 7, MAD 3 | 61 | 9,46% |
| Acumulado informado | IQR (1,5×) | acima de 24 dias (Q3 = 12) | 56 | 8,68% |
| Acumulado informado | MAD z (>3.5) | mediana 7, MAD 3 | 63 | 9,77% |

Os cortes são próximos, mas não idênticos: a discordância é o recado. O corte depende do método e da métrica; nenhum dos dois indica erro de medição, porque a variável é assimétrica à direita.

| Título | Dias observados | Acumulado | Tipo | Exclusivo |
| --- | --- | --- | --- | --- |
| Cocomelon | 428 | 428 | TV Show | não |
| Ozark | 85 | 89 | TV Show | sim |
| Cobra Kai | 81 | 81 | TV Show | não |
| Manifest | 80 | 80 | TV Show | não |
| The Queen’s Gambit | 73 | 73 | TV Show | sim |

O maior valor está 61× acima da mediana. São produtos de catálogo infantil e séries longas: outlier de **comportamento**, não de qualidade de dado.

Em `Viewership Score` por linha, o IQR aponta 698 observações acima de 292. Como o score é acumulado por tempo de permanência, esse número mede longevidade, não audiência — é o mesmo fenômeno visto por outro ângulo.

### Escala dos títulos mais longevos

| Título | Tipo | Dias observados | Acumulado | Exclusivo | Dias em 1º |
| --- | --- | --- | --- | --- | --- |
| Cocomelon | TV Show | 428 | 428 | não | 0 |
| Ozark | TV Show | 85 | 89 | sim | 8 |
| Cobra Kai | TV Show | 81 | 81 | não | 27 |
| Manifest | TV Show | 80 | 80 | não | 19 |
| The Queen’s Gambit | TV Show | 73 | 73 | sim | 17 |
| Outer Banks | TV Show | 72 | 72 | sim | 19 |
| Squid Game | TV Show | 66 | 66 | sim | 23 |
| All American | TV Show | 58 | 66 | não | 3 |
| Bridgerton | TV Show | 58 | 58 | sim | 14 |
| Lucifer | TV Show | 56 | 57 | não | 18 |

`Cocomelon` concentra 428 dias de presença e 0 dias em primeiro lugar. É o principal fenômeno da base e o motivo de tratar a cauda com cuidado.

## 6. Integridade dos dados

11 verificações passaram e 6 pontos de atenção foram encontrados. Nenhuma falha crítica: a base é utilizável como está, com as ressalvas listadas abaixo.

| Status | Verificação | Detalhe |
| --- | --- | --- |
| ✅ ok | Colunas obrigatórias | as 10 colunas do CSV estão presentes |
| ✅ ok | Rank entre 1 e 10 | 0 não numéricos, 0 fora do intervalo |
| ✅ ok | Dez posições por dia | todos os dias têm 10 posições |
| ✅ ok | Chave (data, posição) única | 0 linhas repetidas |
| ✅ ok | Calendário sem lacunas | nenhum dia ausente no intervalo |
| ✅ ok | `Days In Top 10` inteiro ≥ 1 | 0 nulos, 0 abaixo de 1 |
| ✅ ok | `Viewership Score` inteiro ≥ 1 | 0 nulos, 0 abaixo de 1 |
| ⚠️ atenção | Contador de dias coerente | 2 saltos fora da regra (Lucifer, Too Hot to Handle) |
| ⚠️ atenção | `Viewership Score` = Σ (11 − posição) | 2 incrementos fora da regra (Lucifer, Too Hot to Handle) |
| ⚠️ atenção | Tipos de conteúdo conhecidos | categorias fora da lista: Concert/Perf… |
| ⚠️ atenção | Um título, uma data de lançamento | 2 títulos com duas datas de lançamento (obras distintas) |
| ⚠️ atenção | Título único por dia | 10 linhas em 5 datas (nomes truncados que colidem) |
| ✅ ok | Rankings semanais em 1..10 ou '-' | todos os valores preenchidos estão em 1..10 |
| ✅ ok | `Netflix Exclusive` é 'Yes' ou vazio | apenas 'Yes' e vazio |
| ✅ ok | Títulos preenchidos | 0 linhas sem título |
| ✅ ok | Nenhum caractere quebrado | 0 títulos ainda com U+FFFD |
| ⚠️ atenção | Lançamento não posterior ao ranking | 28 linhas com lançamento posterior à data do ranking |

### Inconsistências encontradas

| Achado | Quantidade | Tratamento |
| --- | --- | --- |
| Título truncado na origem (`…`) | 505 linhas (59 títulos) | não inventar o nome; sinalizar como ambíguo |
| Colisão de título no mesmo dia | 10 linhas | dois filmes sob o mesmo prefixo truncado |
| Título com duas obras (duas datas de lançamento) | 2 | contador e score reiniciam em cada obra |
| Contador e score com salto de 2 em um dia | 2 | dia contado duas vezes; acumulado fica 1 acima dos dias |
| Título com caractere quebrado (mojibake) | 276 linhas | 276 recuperadas, 0 irrecuperáveis |
| Lançamento posterior à data do ranking | 28 | pré-estreia regional ou erro de digitação |
| Data de lançamento ausente | 0 | nada a imputar |
| Duplicatas na chave (data + posição) | 0 | nenhuma ação |
| Lacunas de data | 0 | nenhuma ação |

Os 28 casos de `Netflix Release Date` posterior a `As of` merecem checagem antes de qualquer modelo: podem ser estreia antecipada no ranking, data regional diferente ou erro de digitação.

## 7. Além do enunciado

### 7.1 Concentração: 14,89% das posições em 10 títulos

| Métrica | Valor |
| --- | --- |
| Coeficiente de Gini | 0,495 |
| Fatia do título mais presente | 6,03% |
| Fatia dos 10 mais presentes | 14,89% |
| Fatia dos 20 mais presentes | 21,38% |
| Títulos para concentrar metade dos dias | 105 (16,28% dos títulos) |

Metade de todas as posições do Top 10 vem de 105 títulos, ou 16,28% do catálogo. A cauda longa não é ruído: é a maior parte dos títulos, com poucos dias cada.

### 7.2 Renovação do ranking

Foram 645 primeiras aparições em 24 meses, média de 26,9 por mês. O mês de 04/2020 teve o pico, com 43 títulos novos.

O ranking não é estático: 117 títulos saíram e voltaram ao menos uma vez (225 reentradas no total). O campeão de retorno é `Cocomelon`, com 38 reentradas.

| Mês | Primeiras aparições | Títulos distintos | Posições |
| --- | --- | --- | --- |
| 04/2020 | 43 | 43 | 300 |
| 05/2020 | 31 | 40 | 310 |
| 06/2020 | 29 | 40 | 300 |
| 07/2020 | 33 | 43 | 310 |
| 08/2020 | 37 | 45 | 310 |
| 09/2020 | 35 | 44 | 300 |
| 10/2020 | 33 | 42 | 310 |
| 11/2020 | 32 | 46 | 300 |
| 12/2020 | 26 | 37 | 310 |
| 01/2021 | 30 | 39 | 310 |
| 02/2021 | 23 | 35 | 280 |
| 03/2021 | 30 | 41 | 310 |
| 04/2021 | 28 | 38 | 300 |
| 05/2021 | 25 | 37 | 310 |
| 06/2021 | 19 | 33 | 300 |
| 07/2021 | 24 | 39 | 310 |
| 08/2021 | 23 | 32 | 310 |
| 09/2021 | 23 | 37 | 300 |
| 10/2021 | 21 | 37 | 310 |
| 11/2021 | 24 | 39 | 300 |
| 12/2021 | 25 | 40 | 310 |
| 01/2022 | 24 | 38 | 310 |
| 02/2022 | 18 | 34 | 280 |
| 03/2022 | 9 | 21 | 110 |

### 7.3 Catálogo próprio contra licenciado

| Grupo | Títulos | Mediana de dias | Posições ocupadas |
| --- | --- | --- | --- |
| Exclusivo Netflix | 409 | 8 | 4.599 (64,77%) |
| Licenciado | 236 | 6 | 2.501 (35,23%) |

Diferença de medianas: 2 dias, com IC 95% por bootstrap de [0,0; 2,5]. O intervalo contém zero: a diferença observada pode ser ruído. Exclusividade aqui é rótulo de catálogo, não garantia de audiência.

### 7.4 Tipos de conteúdo

| Tipo | Títulos | Mediana de dias | Média de dias | Posições | % |
| --- | --- | --- | --- | --- | --- |
| TV Show | 283 | 9 | 15,7 | 4.446 | 62,62% |
| Movie | 355 | 6 | 7,4 | 2.611 | 36,77% |
| Stand-Up Comedy | 6 | 5 | 6,8 | 41 | 0,58% |
| Concert/Perf… | 1 | 2 | 2,0 | 2 | 0,03% |

Séries ocupam 62,6% das posições e têm mediana de 9 dias; filmes, 36,8% e 6 dias. A diferença de permanência entre formatos é maior que a diferença entre catálogo próprio e licenciado.

### 7.5 Quem domina o topo

| Título | Dias em 1º | Maior reinado consecutivo |
| --- | --- | --- |
| Cobra Kai | 27 | 12 |
| Squid Game | 23 | 15 |
| Virgin River | 20 | 7 |
| Manifest | 19 | 11 |
| Outer Banks | 19 | 9 |

O primeiro lugar trocou de mãos 154 vezes ao longo de 710 dias, e 123 títulos diferentes ocuparam o topo. Poucos sustentam o primeiro lugar por semanas; a maioria passa e sai.

### 7.6 Casos de borda

| Situação | Quantidade |
| --- | --- |
| Títulos que apareceram um único dia | 31 |
| Títulos que reentraram no Top 10 | 117 |
| Reentradas no total | 225 |
| Títulos com nome truncado na origem | 59 |

31 títulos aparecem uma vez e desaparecem. Se a pergunta for 'o que fica', eles não são outliers a remover: são a evidência de que o ranking tem rotatividade alta.

## 8. Figuras

Todas geradas por `src/eda/graficos.py` a partir do CSV, sem edição manual.

### Títulos com mais dias no Top 10

![Títulos com mais dias no Top 10](figuras/top_titulos.png)

### Distribuição de dias no Top 10, com o corte do IQR

![Distribuição de dias no Top 10, com o corte do IQR](figuras/distribuicao_dias.png)

### Longevidade por tipo de conteúdo

![Longevidade por tipo de conteúdo](figuras/dias_por_tipo.png)

### Viewership Score como função da posição e do tempo

![Viewership Score como função da posição e do tempo](figuras/rank_versus_score.png)

### Composição por tipo: linhas e títulos únicos

![Composição por tipo: linhas e títulos únicos](figuras/composicao_tipo.png)

### Presença semanal dos 15 títulos mais longevos

![Presença semanal dos 15 títulos mais longevos](figuras/linha_do_tempo.png)

### Vazios reais (cinza) contra sentinelas '-' (vermelho)

![Vazios reais (cinza) contra sentinelas '-' (vermelho)](figuras/mapa_de_nulos.png)

### Dias observados contra acumulado informado

![Dias observados contra acumulado informado](figuras/dias_vs_acumulado.png)

### Curva de concentração da presença no Top 10

![Curva de concentração da presença no Top 10](figuras/lorenz.png)

### Estreias e títulos ativos por mês

![Estreias e títulos ativos por mês](figuras/estreias_mes.png)

### Permanência: catálogo próprio contra licenciado

![Permanência: catálogo próprio contra licenciado](figuras/exclusivo_vs_nao.png)

### Composição mensal das posições por tipo

![Composição mensal das posições por tipo](figuras/participacao_tipo.png)

## 9. Metodologia

- Leitura com `dtype=str` e normalização explícita: sem inferência silenciosa transformando `-` em nulo.
- Sentinela `-` convertida em nulo anulável (`Int64`) antes de qualquer estatística.
- `Days In Top 10` tratado como acumulado por obra, e os dias observados contados por linha; os dois aparecem lado a lado.
- Outliers por título, com IQR (Tukey) e MAD z modificado (limiar 3,5).
- Intervalo de confiança por bootstrap (4.000 reamostragens, semente 42), sem depender de SciPy.
- Figuras e números gerados pelo pacote; nenhum valor digitado à mão.

## 10. Limitações e próximos passos

- A base é o Top 10 diário dos EUA. Não é audiência em horas nem em assinantes: mede posição no ranking.
- `Viewership Score` não é comparável entre títulos com históricos diferentes, porque acumula desde a primeira entrada da obra (inclusive dias anteriores à janela).
- Nomes truncados em 25 caracteres impedem separar títulos parecidos; o caso `The Twilight Saga: Breaking…` mistura dois filmes.
- O período termina em 11/03/2022; conclusões sobre tendência não valem para depois dessa data.
- Próximo passo natural: modelar permanência com features de entrada (tipo, exclusividade, posição de estreia) e validar fora da amostra.

## Apêndice — reprodutibilidade

- Base: `netflix_daily_top_10.csv`
- SHA-256: `96a256f06d0d10717ab3efb9205af74ad436b34003b562980e5e3951b9b26ff5`
- Comando: `eda-netflix relatorio`
- Testes: `pytest`; integridade: `eda-netflix validar`
