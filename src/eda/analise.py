"""Análises além do enunciado do desafio.

O enunciado pede tipos, período, tamanho, nulos e outliers. Este módulo cobre o
que vem depois: concentração da presença, renovação do Top 10, diferença entre
catálogo próprio e licenciado, tipos de conteúdo e quem domina o topo.

A unidade de análise é o **título**: as linhas repetem o mesmo título a cada dia
em que ele aparece. O contador `Days In Top 10` é acumulado por obra (título +
data de lançamento), então os dias efetivamente observados também são contados.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

COLUNAS_RESUMO = [
    "tipo",
    "exclusivo",
    "dias",
    "acumulado",
    "aparicoes",
    "dias_no_topo",
    "primeiro_dia",
    "ultimo_dia",
]


@dataclass(frozen=True)
class Concentracao:
    """Quanto da presença no Top 10 está nas mãos de poucos títulos."""

    titulos: int
    gini: float
    top1: float
    top10: float
    top20: float
    metade: int

    @property
    def metade_pct(self) -> float:
        """Fração dos títulos necessária para concentrar metade dos dias."""
        return 100 * self.metade / self.titulos


@dataclass(frozen=True)
class ComparacaoExclusivo:
    """Catálogo próprio contra conteúdo licenciado, por título."""

    titulos_exclusivos: int
    titulos_catalogo: int
    dias_mediana_exclusivos: float
    dias_mediana_catalogo: float
    diferenca_mediana: float
    ic_inferior: float
    ic_superior: float
    slots_exclusivos: int
    slots_total: int

    @property
    def ic_exclui_zero(self) -> bool:
        """O intervalo de confiança não contém zero."""
        return self.ic_inferior > 0 or self.ic_superior < 0


@dataclass(frozen=True)
class Curiosidades:
    """Fatos de borda que ajudam a descrever o fenômeno."""

    titulos_de_um_dia: int
    titulos_com_reentrada: int
    reentradas: int
    maior_reentrada: tuple[str, int]
    titulos_truncados: int
    linhas_truncadas: int


def resumo_por_titulo(base: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por título: dias observados, acumulado, aparições e dias no topo.

    `dias` é o número de dias com registro dentro da janela; `acumulado` é o
    maior valor informado em `Days In Top 10`, que carrega também a história
    anterior a 01/04/2020. Os dois coincidem em 624 dos 645 títulos.
    """
    ordenado = base.sort_values(["titulo", "as_of"])
    grupos = ordenado.groupby("titulo", sort=False)

    dias = grupos.size().rename("dias")
    acumulado = grupos["days_in_top10"].max().rename("acumulado")
    inicio = grupos["as_of"].min().rename("primeiro_dia")
    fim = grupos["as_of"].max().rename("ultimo_dia")
    tipo = grupos["tipo"].first().rename("tipo")
    exclusivo = grupos["exclusivo"].max().astype(bool).rename("exclusivo")

    topo = (
        base[base["rank"] == 1]
        .groupby("titulo")
        .size()
        .reindex(dias.index, fill_value=0)
        .rename("dias_no_topo")
    )

    datas = ordenado[["titulo", "as_of"]].drop_duplicates()
    intervalo = datas.groupby("titulo")["as_of"].diff().dt.days
    comeca_aparicao = intervalo.isna() | (intervalo > 1)
    aparicoes = comeca_aparicao.groupby(datas["titulo"]).sum().rename("aparicoes")

    resumo = pd.concat([tipo, exclusivo, dias, acumulado, aparicoes, topo, inicio, fim], axis=1)
    resumo.index.name = "titulo"
    return resumo[COLUNAS_RESUMO]


def gini(valores: pd.Series | np.ndarray) -> float:
    """Coeficiente de Gini de uma distribuição não negativa (0 = igual, 1 = total)."""
    dados = np.sort(np.asarray(valores, dtype=float))
    if dados.size == 0:
        raise ValueError("Série vazia.")
    if dados.min() < 0:
        raise ValueError("O Gini exige valores não negativos.")
    total = dados.sum()
    if total == 0:
        return 0.0
    posicoes = np.arange(1, dados.size + 1)
    return float(
        (2 * np.sum(posicoes * dados)) / (dados.size * total) - (dados.size + 1) / dados.size
    )


def concentracao(base: pd.DataFrame, resumo: pd.DataFrame | None = None) -> Concentracao:
    """Gini e fatias de presença dos títulos mais longevos."""
    resumo = resumo_por_titulo(base) if resumo is None else resumo
    dias = resumo["dias"].sort_values(ascending=False)
    total = int(dias.sum())
    acumulado = dias.cumsum() / total

    def fatia(quantidade: int) -> float:
        return float(100 * dias.head(quantidade).sum() / total)

    metade = int((acumulado < 0.5).sum() + 1)
    return Concentracao(
        titulos=len(dias),
        gini=round(gini(dias), 3),
        top1=fatia(1),
        top10=fatia(10),
        top20=fatia(20),
        metade=metade,
    )


def renovacao(base: pd.DataFrame) -> pd.DataFrame:
    """Por mês: títulos distintos, estreias e dias cobertos.

    `estreias` conta títulos que nunca haviam aparecido antes do mês; um título
    que volta depois de um intervalo não é estreia, é reentrada.
    """
    presencas = base[["as_of", "titulo"]].drop_duplicates()
    presencas["mes"] = presencas["as_of"].dt.to_period("M")
    primeira_vez = presencas.groupby("titulo")["as_of"].transform("min")
    presencas["estreia"] = presencas["as_of"].eq(primeira_vez)

    por_mes = presencas.groupby("mes").agg(
        titulos=("titulo", "nunique"),
        estreias=("estreia", "sum"),
    )
    dias = base.groupby(base["as_of"].dt.to_period("M"))["as_of"].nunique().rename("dias")
    por_mes = por_mes.join(dias)
    por_mes["slots"] = por_mes["dias"] * 10
    por_mes.index.name = "mes"
    return por_mes.reset_index()


def bootstrap_diferenca_medianas(
    grupo_a: pd.Series,
    grupo_b: pd.Series,
    repeticoes: int = 4000,
    semente: int = 42,
    nivel: float = 0.95,
) -> tuple[float, float]:
    """Intervalo de confiança por bootstrap para a diferença de medianas.

    Sem dependência de SciPy: reamostra os dois grupos com reposição e toma os
    quantis da distribuição empírica da diferença.
    """
    a = np.asarray(grupo_a, dtype=float)
    b = np.asarray(grupo_b, dtype=float)
    if a.size == 0 or b.size == 0:
        raise ValueError("Os dois grupos precisam ter ao menos uma observação.")

    gerador = np.random.default_rng(semente)
    diferencas = np.empty(repeticoes)
    for indice in range(repeticoes):
        diferencas[indice] = np.median(gerador.choice(a, a.size)) - np.median(
            gerador.choice(b, b.size)
        )

    alfa = (1 - nivel) / 2
    return (
        float(np.quantile(diferencas, alfa)),
        float(np.quantile(diferencas, 1 - alfa)),
    )


def comparacao_exclusivo(
    base: pd.DataFrame, resumo: pd.DataFrame | None = None
) -> ComparacaoExclusivo:
    """Permanência de títulos exclusivos contra os licenciados."""
    resumo = resumo_por_titulo(base) if resumo is None else resumo
    exclusivos = resumo.loc[resumo["exclusivo"], "dias"].astype(float)
    catalogo = resumo.loc[~resumo["exclusivo"], "dias"].astype(float)
    inferior, superior = bootstrap_diferenca_medianas(exclusivos, catalogo)

    return ComparacaoExclusivo(
        titulos_exclusivos=len(exclusivos),
        titulos_catalogo=len(catalogo),
        dias_mediana_exclusivos=float(exclusivos.median()),
        dias_mediana_catalogo=float(catalogo.median()),
        diferenca_mediana=float(exclusivos.median() - catalogo.median()),
        ic_inferior=inferior,
        ic_superior=superior,
        slots_exclusivos=int(base["exclusivo"].sum()),
        slots_total=len(base),
    )


def por_tipo(base: pd.DataFrame, resumo: pd.DataFrame | None = None) -> pd.DataFrame:
    """Permanência e presença por tipo de conteúdo."""
    resumo = resumo_por_titulo(base) if resumo is None else resumo
    tabela = resumo.groupby("tipo").agg(
        titulos=("dias", "size"),
        dias_mediana=("dias", "median"),
        dias_media=("dias", "mean"),
        dias_max=("dias", "max"),
    )
    tabela["slots"] = base["tipo"].value_counts()
    tabela["slots_pct"] = 100 * tabela["slots"] / len(base)
    return tabela.sort_values("slots", ascending=False)


def reinados(base: pd.DataFrame) -> pd.DataFrame:
    """Dias em 1º lugar e o maior reinado consecutivo de cada título."""
    topo = (
        base[base["rank"] == 1]
        .sort_values(["titulo", "as_of"])
        .drop_duplicates(["titulo", "as_of"])
    )
    intervalo = topo.groupby("titulo")["as_of"].diff().dt.days
    comeca_reinado = intervalo.isna() | (intervalo > 1)
    sequencia = topo.groupby(["titulo", comeca_reinado.cumsum()]).size()

    tabela = pd.DataFrame(
        {
            "dias_no_topo": topo.groupby("titulo").size(),
            "maior_reinado": sequencia.groupby(level=0).max(),
        }
    )
    return tabela.sort_values(["dias_no_topo", "maior_reinado"], ascending=False)


def trocas_no_topo(base: pd.DataFrame) -> int:
    """Quantas vezes o primeiro lugar mudou de título."""
    topo = base[base["rank"] == 1].sort_values("as_of").drop_duplicates("as_of")
    titulos = topo["titulo"].reset_index(drop=True)
    return int((titulos != titulos.shift()).sum() - 1)


def curiosidades(base: pd.DataFrame, resumo: pd.DataFrame | None = None) -> Curiosidades:
    """Títulos de um dia só, reentradas e truncamento de nomes."""
    resumo = resumo_por_titulo(base) if resumo is None else resumo
    reentradas = resumo["aparicoes"] - 1
    maior = resumo.loc[reentradas.idxmax()] if len(resumo) else None
    truncados = base["titulo"].str.endswith("\u2026", na=False)

    return Curiosidades(
        titulos_de_um_dia=int((resumo["dias"] == 1).sum()),
        titulos_com_reentrada=int((resumo["aparicoes"] > 1).sum()),
        reentradas=int(reentradas.sum()),
        maior_reentrada=(
            str(maior.name) if maior is not None else "",
            int(reentradas.max()) if maior is not None else 0,
        ),
        titulos_truncados=int(base.loc[truncados, "titulo"].nunique()),
        linhas_truncadas=int(truncados.sum()),
    )


def correlacao_spearman(serie_a: pd.Series, serie_b: pd.Series) -> float:
    """Correlação de Spearman sem SciPy: Pearson entre os postos."""
    a = pd.Series(serie_a).astype(float)
    b = pd.Series(serie_b).astype(float)
    if len(a) != len(b) or len(a) < 2:
        raise ValueError("Séries de tamanhos incompatíveis ou curtas demais.")
    postos_a = a.rank(method="average")
    postos_b = b.rank(method="average")
    return float(postos_a.corr(postos_b))
