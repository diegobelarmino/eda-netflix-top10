# Análise exploratória — Netflix Daily Top 10

Base: `7100 linhas × 10 colunas`, 645 títulos, de 01/04/2020 a 11/03/2022.

## Resumo executivo

| Pergunta | Resposta |
| --- | --- |
| Tipos de dados | 10 colunas: 3 datas, 4 inteiros, 3 textos/categóricos e 1 booleano implícito |
| Período | 01/04/2020 a 11/03/2022 (710 dias, cobertura 100,00%) |
| Tamanho | 7.100 linhas, 10 colunas, 5.57 MB em memória |
| Dados nulos | 1 coluna com vazio real (`Netflix Exclusive`, 2.501); 4.827 sentinelas '-' que não são nulos |
| Outliers | 56 títulos (8,68%) acima de 24 dias pelo IQR; fenômeno real, não erro |

### O que a leitura ingênua perde

1. **`Viewership Score` não é audiência.** É a soma de `(11 − posição)` por dia. Confere em 622 de 645 títulos; nas 23 diferenças, o título já estava no Top 10 antes de 01/04/2020.
2. **`Netflix Exclusive` vazio não é dado faltante.** São 2.501 linhas de conteúdo não exclusivo. Tratar como nulo infla a taxa de falta em 35,23%.
3. **`-` em `Last Week Rank` é informação.** 3.968 linhas (55,89%) são estreias no Top 10 — converter para nulo apaga exatamente o subconjunto mais interessante.
4. **A cauda é o fenômeno.** `Cocomelon` ficou 428 dias no Top 10, 61× a mediana. Chamar isso de outlier sem investigar seria perder o achado principal.

## 1. Período da análise

| Métrica | Valor |
| --- | --- |
| Primeiro dia | 01/04/2020 |
| Último dia | 11/03/2022 |
| Duração | 710 dias corridos |
| Dias com registro | 710 |
| Cobertura | 100,00% |
| Lacunas | nenhuma |
| Linhas por dia | 10 posições em 710 dias |

A base é um painel balanceado: dez posições por dia, todos os dias do intervalo. Isso permite comparar períodos sem ponderar por volume.

## 2. Tipos de dados disponíveis

| Coluna | Tipo lógico | Valores únicos | Exemplo |
| --- | --- | --- | --- |
| As of | data (texto no CSV) | 710 | `2020-04-01` |
| Rank | inteiro 1..10 | 10 | `1` |
| Year to Date Rank | inteiro ou '-' | 11 | `1` |
| Last Week Rank | inteiro ou '-' | 11 | `1` |
| Title | texto | 645 | `Tiger King: Murder, Mayhem …` |
| Type | categórico | 4 | `TV Show` |
| Netflix Exclusive | booleano ('Yes' ou vazio) | 1 | `Yes` |
| Netflix Release Date | data 'Mmm DD, YYYY' | 414 | `Mar 20, 2020` |
| Days In Top 10 | inteiro ≥ 1 | 428 | `9` |
| Viewership Score | inteiro acumulado | 779 | `90` |

No CSV tudo chega como texto. A normalização converte datas, inteiros anuláveis (preservando `-` como ausência de valor) e um booleano derivado de `Netflix Exclusive`.

## 3. Tamanho da base

| Métrica | Valor |
| --- | --- |
| Linhas | 7.100 |
| Colunas | 10 |
| Títulos únicos | 645 |
| Memória em pandas | 5.57 MB |
| Duplicatas na chave (data + posição) | 0 |
| Conteúdo exclusivo Netflix | 4.599 linhas (64,77%) |

## 4. Dados nulos

| Coluna | Vazios | Sentinelas '-' | O que significa |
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

Vazios reais: **2.501** células, todas em `Netflix Exclusive`. O padrão é estrutural (ausência = "não"), não aleatório — imputar média ou descartar linhas seria pior do que interpretar como booleano.

As sentinelas somam **4.827** células: 3.968 em `Last Week Rank` e 859 em `Year to Date Rank`. Representam títulos sem posição anterior — a primeira aparição no ranking.

## 5. Outliers

A unidade de análise é o **título** (as linhas repetem o mesmo título a cada dia). Dois métodos, porque um só esconde a forma da distribuição:

| Método | Referência | Outliers | % da base |
| --- | --- | --- | --- |
| IQR (1,5×) | acima de 24 dias (Q3 = 12) | 56 | 8,68% |
| MAD z (>3.5) | mediana 7, MAD 3 | 63 | 9,77% |

IQR marca 8,68% da base e MAD marca 9,77%. A discordância é o recado: o corte depende do método. Nenhum dos dois indica erro de medição: a variável é assimétrica à direita.

### Os extremos, nominalmente

| Título | Dias no Top 10 |
| --- | --- |
| Cocomelon | 428 |
| Ozark | 89 |
| Cobra Kai | 81 |
| Manifest | 80 |
| The Queen’s Gambit | 73 |
### Títulos mais longevos

| Título | Tipo | Dias no Top 10 | Exclusivo Netflix | Score acumulado |
| --- | --- | --- | --- | --- |
| Cocomelon | TV Show | 428 | não | 1.474 |
| Ozark | TV Show | 89 | sim | 536 |
| Cobra Kai | TV Show | 81 | não | 582 |
| Manifest | TV Show | 80 | não | 590 |
| The Queen’s Gambit | TV Show | 73 | sim | 446 |
| Outer Banks | TV Show | 72 | sim | 534 |
| All American | TV Show | 66 | não | 416 |
| Squid Game | TV Show | 66 | sim | 495 |
| Bridgerton | TV Show | 58 | sim | 432 |
| Lucifer | TV Show | 57 | não | 415 |


O maior valor está 61× acima da mediana. São títulos de catálogo infantil e séries longas — outlier de **comportamento**, não de qualidade de dado.

Em `Viewership Score` (por linha), o IQR aponta 698 observações acima de 292. Como o score é acumulado por tempo de permanência, esse número mede longevidade, não audiência — é o mesmo fenômeno visto por outro ângulo.

## 6. Qualidade além do enunciado

| Achado | Quantidade | Tratamento sugerido |
| --- | --- | --- |
| Categoria truncada (`Concert/Perf…`) | 2 | normalizar para 'Concert/Performance' |
| Título com caractere quebrado (mojibake) | 276 | 276 recuperados, 0 truncados na origem |
| Lançamento posterior à data do ranking | 28 | investigar: pré-estreia ou erro de digitação |
| Data de lançamento ausente | 0 | manter nulo, sem imputar |
| Estreias no Top 10 (`Last Week Rank` = '-') | 3.968 | feature derivada `estreia` |
| Duplicatas (data + posição) | 0 | nenhuma ação |
| Lacunas de data | 0 | nenhuma ação |

> `Netflix Release Date` posterior a `As of` aparece 28 vezes. Pode ser estreia antecipada no ranking, conteúdo com data regional diferente ou erro de digitação — vale checar antes de usar a coluna em modelo.

## 7. Figuras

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

### Vazios reais contra sentinelas

![Vazios reais contra sentinelas](figuras/mapa_de_nulos.png)

## 8. Metodologia

- Leitura com `dtype=str` e normalização explícita: nada de inferência silenciosa.
- Sentinela `-` convertida em nulo anulável **antes** de qualquer estatística.
- Outliers calculados por título (não por linha) e comparados entre IQR e MAD.
- Figuras e números gerados pelo pacote `eda`, não digitados à mão.
- Testes automatizados cobrem sentinela, tipagem, limites de outlier e o relatório.

