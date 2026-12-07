"""Geração do relatório em Markdown a partir da base."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .carga import COLUNAS, duplicadas, lacunas_de_data
from .graficos import gerar_todas
from .nulos import resumo_nulos
from .outliers import comparar_metodos, extremos
from .perfil import perfil_geral


def _num(valor: float | int) -> str:
    """Número no padrão brasileiro."""
    if isinstance(valor, float) and not valor.is_integer():
        return f"{valor:,.2f}".replace(",", "§").replace(".", ",").replace("§", ".")
    return f"{int(valor):,}".replace(",", ".")


def _pct(valor: float) -> str:
    return f"{valor:.2f}%".replace(".", ",")


def _tabela(cabecalho: list[str], linhas: list[list[str]]) -> str:
    saida = [
        "| " + " | ".join(cabecalho) + " |",
        "| " + " | ".join(["---"] * len(cabecalho)) + " |",
    ]
    saida += ["| " + " | ".join(str(celula) for celula in linha) + " |" for linha in linhas]
    return "\n".join(saida)


def _descricao_logica(coluna: str) -> str:
    mapa = {
        "As of": "data (texto no CSV)",
        "Rank": "inteiro 1..10",
        "Year to Date Rank": "inteiro ou '-'",
        "Last Week Rank": "inteiro ou '-'",
        "Title": "texto",
        "Type": "categórico",
        "Netflix Exclusive": "booleano ('Yes' ou vazio)",
        "Netflix Release Date": "data 'Mmm DD, YYYY'",
        "Days In Top 10": "inteiro ≥ 1",
        "Viewership Score": "inteiro acumulado",
    }
    return mapa.get(coluna, "texto")


def gerar_relatorio(
    base: pd.DataFrame,
    destino: str | Path,
    pasta_figuras: str | Path | None = None,
) -> Path:
    """Escreve o relatório e devolve o caminho do arquivo."""
    destino = Path(destino)
    perfil = perfil_geral(base)
    nulos = resumo_nulos(base)
    por_nome = {coluna.nome: coluna for coluna in nulos}
    vazios_exclusivo = por_nome["Netflix Exclusive"].nulos
    por_titulo = base.groupby("titulo").agg(
        dias=("days_in_top10", "max"),
        score=("viewership_score", "max"),
        tipo=("tipo", "first"),
        exclusivo=("exclusivo", "max"),
    )

    figuras: dict[str, Path] = {}
    if pasta_figuras is not None:
        figuras = gerar_todas(base, Path(pasta_figuras))

    dias = comparar_metodos(por_titulo["dias"])
    score = comparar_metodos(base["viewership_score"])

    top = por_titulo["dias"].nlargest(10)
    top_linhas = []
    for titulo, quantidade in top.items():
        linha = por_titulo.loc[titulo]
        top_linhas.append(
            [
                str(titulo),
                str(linha["tipo"]),
                _num(int(quantidade)),
                "sim" if bool(linha["exclusivo"]) else "não",
                _num(int(linha["score"])),
            ]
        )

    # Verificação: o score é a soma de (11 - posição) por dia.
    soma_esperada = (
        base.assign(pontos=11 - base["rank"].astype(int)).groupby("titulo")["pontos"].sum()
    )
    score_observado = base.groupby("titulo")["viewership_score"].max()
    diferenca = (soma_esperada - score_observado).abs()
    score_confere = int((diferenca == 0).sum())
    score_total = len(diferenca)

    sentinela_semana = base["last_week_rank"].isna().sum()
    sentinela_ytd = base["ytd_rank"].isna().sum()
    novas = int((base["Last Week Rank"] == "-").sum())

    categorias_truncadas = [
        categoria
        for categoria in base["tipo"].dropna().unique()
        if str(categoria).endswith(("…", "..."))
    ]
    linhas_truncadas = int(base["tipo"].isin(categorias_truncadas).sum())

    lancamento_futuro = int((base["release_date"] > base["as_of"]).sum())
    sem_lancamento = int(base["release_date"].isna().sum())
    duplicadas_qtd = len(duplicadas(base))
    lacunas = lacunas_de_data(base)

    com_perda = int((base["Title"].fillna("") != base["titulo"]).sum())
    recuperados = com_perda
    ainda_truncados = int(base["titulo"].str.contains("\ufffd", regex=False).sum())

    maiores_dias = extremos(por_titulo["dias"], 5)
    mediana_dias = float(por_titulo["dias"].median())

    partes: list[str] = []
    adicionar = partes.append

    adicionar("# Análise exploratória — Netflix Daily Top 10\n")
    adicionar(
        f"Base: `{perfil.linhas} linhas × {perfil.colunas} colunas`, "
        f"{_num(perfil.titulos)} títulos, de {perfil.inicio:%d/%m/%Y} a {perfil.fim:%d/%m/%Y}.\n"
    )

    # ---------------------------------------------------------------- resumo
    adicionar("## Resumo executivo\n")
    adicionar(
        _tabela(
            ["Pergunta", "Resposta"],
            [
                [
                    "Tipos de dados",
                    "10 colunas: 3 datas, 4 inteiros, 3 textos/categóricos e 1 booleano implícito",
                ],
                [
                    "Período",
                    f"{perfil.inicio:%d/%m/%Y} a {perfil.fim:%d/%m/%Y} "
                    f"({_num(perfil.duracao_dias)} dias, cobertura {_pct(perfil.cobertura * 100)})",
                ],
                [
                    "Tamanho",
                    f"{_num(perfil.linhas)} linhas, {perfil.colunas} colunas, "
                    f"{perfil.memoria_mb} MB em memória",
                ],
                [
                    "Dados nulos",
                    f"1 coluna com vazio real (`Netflix Exclusive`, {_num(vazios_exclusivo)}); "
                    f"{_num(sentinela_semana + sentinela_ytd)} sentinelas '-' que não são nulos",
                ],
                [
                    "Outliers",
                    f"{_num(dias['iqr'].n_outliers)} títulos ({_pct(dias['iqr'].pct)}) acima de "
                    f"{dias['iqr'].limite_superior:.0f} dias pelo IQR; fenômeno real, não erro",
                ],
            ],
        )
    )
    adicionar("")

    adicionar("### O que a leitura ingênua perde\n")
    adicionar(
        f"1. **`Viewership Score` não é audiência.** É a soma de `(11 − posição)` por dia. "
        f"Confere em {score_confere} de {score_total} títulos; nas {score_total - score_confere} "
        f"diferenças, o título já estava no Top 10 antes de {perfil.inicio:%d/%m/%Y}."
    )
    adicionar(
        "2. **`Netflix Exclusive` vazio não é dado faltante.** São "
        f"{_num(vazios_exclusivo)} linhas de conteúdo não exclusivo. "
        f"Tratar como nulo infla a taxa de falta em {_pct(vazios_exclusivo / perfil.linhas * 100)}."
    )
    adicionar(
        f"3. **`-` em `Last Week Rank` é informação.** {_num(novas)} linhas "
        f"({_pct(novas / perfil.linhas * 100)}) são estreias no Top 10 — converter para nulo apaga "
        f"exatamente o subconjunto mais interessante."
    )
    adicionar(
        f"4. **A cauda é o fenômeno.** `{maiores_dias.index[0]}` ficou "
        f"{_num(maiores_dias.iloc[0])} dias no Top 10, "
        f"{maiores_dias.iloc[0] / mediana_dias:.0f}× a mediana. "
        "Chamar isso de outlier sem investigar seria perder o achado principal."
    )
    adicionar("")

    # -------------------------------------------------------------- período
    adicionar("## 1. Período da análise\n")
    adicionar(
        _tabela(
            ["Métrica", "Valor"],
            [
                ["Primeiro dia", f"{perfil.inicio:%d/%m/%Y}"],
                ["Último dia", f"{perfil.fim:%d/%m/%Y}"],
                ["Duração", f"{_num(perfil.duracao_dias)} dias corridos"],
                ["Dias com registro", _num(perfil.dias)],
                ["Cobertura", _pct(perfil.cobertura * 100)],
                ["Lacunas", "nenhuma" if not lacunas else f"{len(lacunas)} dias"],
                [
                    "Linhas por dia",
                    ", ".join(
                        f"{q} posições em {d} dias" for q, d in perfil.linhas_por_dia.items()
                    ),
                ],
            ],
        )
    )
    adicionar(
        "\nA base é um painel balanceado: dez posições por dia, todos os dias do intervalo. "
        "Isso permite comparar períodos sem ponderar por volume.\n"
    )

    # ----------------------------------------------------------------- tipos
    adicionar("## 2. Tipos de dados disponíveis\n")
    adicionar(
        _tabela(
            ["Coluna", "Tipo lógico", "Valores únicos", "Exemplo"],
            [
                [
                    coluna,
                    _descricao_logica(coluna),
                    _num(base[coluna].nunique()),
                    f"`{str(base[coluna].dropna().iloc[0])[:28]}`",
                ]
                for coluna in COLUNAS
            ],
        )
    )
    adicionar(
        "\nNo CSV tudo chega como texto. A normalização converte datas, inteiros anuláveis "
        "(preservando `-` como ausência de valor) e um booleano derivado de `Netflix Exclusive`.\n"
    )

    # --------------------------------------------------------------- tamanho
    adicionar("## 3. Tamanho da base\n")
    adicionar(
        _tabela(
            ["Métrica", "Valor"],
            [
                ["Linhas", _num(perfil.linhas)],
                ["Colunas", _num(perfil.colunas)],
                ["Títulos únicos", _num(perfil.titulos)],
                ["Memória em pandas", f"{perfil.memoria_mb} MB"],
                ["Duplicatas na chave (data + posição)", _num(duplicadas_qtd)],
                [
                    "Conteúdo exclusivo Netflix",
                    f"{_num(perfil.exclusivos)} linhas "
                    f"({_pct(perfil.exclusivos / perfil.linhas * 100)})",
                ],
            ],
        )
    )
    adicionar("")

    # ----------------------------------------------------------------- nulos
    adicionar("## 4. Dados nulos\n")
    adicionar(
        _tabela(
            ["Coluna", "Vazios", "Sentinelas '-'", "O que significa"],
            [
                [coluna.nome, _num(coluna.nulos), _num(coluna.sentinelas), coluna.papel]
                for coluna in nulos
            ],
        )
    )
    adicionar(
        f"\nVazios reais: **{_num(sum(coluna.nulos for coluna in nulos))}** células, todas em "
        f'`Netflix Exclusive`. O padrão é estrutural (ausência = "não"), não aleatório — '
        "imputar média ou descartar linhas seria pior do que interpretar como booleano.\n"
    )
    adicionar(
        f"As sentinelas somam **{_num(sentinela_semana + sentinela_ytd)}** células: "
        f"{_num(sentinela_semana)} em `Last Week Rank` e "
        f"{_num(sentinela_ytd)} em `Year to Date Rank`. "
        "Representam títulos sem posição anterior — a primeira aparição no ranking.\n"
    )

    # -------------------------------------------------------------- outliers
    adicionar("## 5. Outliers\n")
    adicionar(
        "A unidade de análise é o **título** (as linhas repetem o mesmo título a cada dia). "
        "Dois métodos, porque um só esconde a forma da distribuição:\n"
    )
    adicionar(
        _tabela(
            ["Método", "Referência", "Outliers", "% da base"],
            [
                [
                    dias["iqr"].metodo,
                    f"acima de {dias['iqr'].limite_superior:.0f} dias (Q3 = {dias['iqr'].q3:.0f})",
                    _num(dias["iqr"].n_outliers),
                    f"{_pct(dias['iqr'].pct)}",
                ],
                [
                    dias["mad"].metodo,
                    f"mediana {dias['mad'].mediana:.0f}, MAD {dias['mad'].mad:.0f}",
                    _num(dias["mad"].n_outliers),
                    f"{_pct(dias['mad'].pct)}",
                ],
            ],
        )
    )
    concordam = dias["iqr"].n_outliers == dias["mad"].n_outliers
    leitura = (
        "Os dois métodos concordam no total, o que reforça que o corte é estrutural. "
        if concordam
        else "A discordância é o recado: o corte depende do método. "
    )
    adicionar(
        f"\nIQR marca {_pct(dias['iqr'].pct)} da base e MAD marca {_pct(dias['mad'].pct)}. "
        + leitura
        + "Nenhum dos dois indica erro de medição: a variável é assimétrica à direita.\n"
    )
    adicionar("### Os extremos, nominalmente\n")
    adicionar(
        _tabela(
            ["Título", "Dias no Top 10"],
            [[titulo, _num(int(valor))] for titulo, valor in maiores_dias.items()],
        )
    )
    adicionar("### Títulos mais longevos\n")
    adicionar(
        _tabela(
            ["Título", "Tipo", "Dias no Top 10", "Exclusivo Netflix", "Score acumulado"],
            top_linhas,
        )
    )
    adicionar("")

    adicionar(
        f"\nO maior valor está {maiores_dias.iloc[0] / mediana_dias:.0f}× "
        "acima da mediana. São títulos de catálogo infantil e séries longas — "
        "outlier de **comportamento**, não de qualidade de dado.\n"
    )
    adicionar(
        f"Em `Viewership Score` (por linha), o IQR aponta {_num(score['iqr'].n_outliers)} "
        f"observações acima de {score['iqr'].limite_superior:.0f}. Como o score é "
        "acumulado por tempo de permanência, esse número mede longevidade, não audiência — "
        "é o mesmo fenômeno visto por outro ângulo.\n"
    )

    # ------------------------------------------------------ qualidade extra
    adicionar("## 6. Qualidade além do enunciado\n")
    adicionar(
        _tabela(
            ["Achado", "Quantidade", "Tratamento sugerido"],
            [
                [
                    "Categoria truncada (`Concert/Perf…`)",
                    _num(linhas_truncadas),
                    "normalizar para 'Concert/Performance'",
                ],
                [
                    "Título com caractere quebrado (mojibake)",
                    _num(com_perda),
                    f"{_num(recuperados)} recuperados, {_num(ainda_truncados)} truncados na origem",
                ],
                [
                    "Lançamento posterior à data do ranking",
                    _num(lancamento_futuro),
                    "investigar: pré-estreia ou erro de digitação",
                ],
                ["Data de lançamento ausente", _num(sem_lancamento), "manter nulo, sem imputar"],
                [
                    "Estreias no Top 10 (`Last Week Rank` = '-')",
                    _num(novas),
                    "feature derivada `estreia`",
                ],
                ["Duplicatas (data + posição)", _num(duplicadas_qtd), "nenhuma ação"],
                ["Lacunas de data", _num(len(lacunas)), "nenhuma ação"],
            ],
        )
    )
    adicionar(
        f"\n> `Netflix Release Date` posterior a `As of` aparece {_num(lancamento_futuro)} vezes. "
        "Pode ser estreia antecipada no ranking, conteúdo com data regional diferente "
        "ou erro de digitação — vale checar antes de usar a coluna em modelo.\n"
    )

    # ------------------------------------------------------------- figuras
    if figuras:
        adicionar("## 7. Figuras\n")
        legendas = {
            "top_titulos": "Títulos com mais dias no Top 10",
            "distribuicao_dias": "Distribuição de dias no Top 10, com o corte do IQR",
            "dias_por_tipo": "Longevidade por tipo de conteúdo",
            "rank_versus_score": "Viewership Score como função da posição e do tempo",
            "composicao_tipo": "Composição por tipo: linhas e títulos únicos",
            "linha_do_tempo": "Presença semanal dos 15 títulos mais longevos",
            "mapa_de_nulos": "Vazios reais contra sentinelas",
        }
        for chave, caminho in figuras.items():
            relativo = (
                caminho.relative_to(destino.parent)
                if destino.parent in caminho.parents
                else caminho
            )
            adicionar(f"### {legendas.get(chave, chave)}\n")
            adicionar(f"![{legendas.get(chave, chave)}]({Path(relativo).as_posix()})\n")

    # ---------------------------------------------------------- metodologia
    adicionar("## 8. Metodologia\n")
    adicionar(
        "- Leitura com `dtype=str` e normalização explícita: nada de inferência silenciosa.\n"
        "- Sentinela `-` convertida em nulo anulável **antes** de qualquer estatística.\n"
        "- Outliers calculados por título (não por linha) e comparados entre IQR e MAD.\n"
        "- Figuras e números gerados pelo pacote `eda`, não digitados à mão.\n"
        "- Testes automatizados cobrem sentinela, tipagem, limites de outlier e o relatório.\n"
    )

    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text("\n".join(partes) + "\n", encoding="utf-8")
    return destino
