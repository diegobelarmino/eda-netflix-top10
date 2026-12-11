# Base de dados

`raw/netflix_daily_top_10.csv` é o arquivo distribuído no desafio de IA da
Rocketseat, versionado **sem alterações**. Toda correção (sentinela, mojibake,
tipagem) acontece na leitura, em `src/eda/carga.py`; o CSV é imutável.

| Propriedade | Valor |
| --- | --- |
| Linhas | 7.100 (sem cabeçalho) |
| Colunas | 10 |
| Tamanho | 445 KB |
| Período | 01/04/2020 a 11/03/2022 |
| SHA-256 | `96a256f06d0d10717ab3efb9205af74ad436b34003b562980e5e3951b9b26ff5` |

Conferir a integridade do arquivo:

```bash
python -c "from eda.carga import hash_arquivo; print(hash_arquivo('data/raw/netflix_daily_top_10.csv'))"
```

## Origem

Dataset *Netflix Daily Top 10* — ranking diário dos Estados Unidos, reunido a
partir de dados públicos da Netflix. O arquivo do desafio usa o nome
`netflix daily top 10.csv`; a cópia local foi renomeada com sublinhados para
facilitar o uso no terminal, sem alteração de conteúdo.

O dataset descreve posição no ranking, **não audiência**: não há horas
assistidas, número de lares ou receita.
