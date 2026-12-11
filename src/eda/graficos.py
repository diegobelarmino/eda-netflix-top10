"""Figuras do relatório.

Cada função salva um PNG e devolve o caminho. Sem `plt.show()`: o objetivo é
gerar artefato versionável, não janela interativa.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .outliers import iqr

VERMELHO = "#E50914"
CINZA = "#4d4d4d"
FUNDO = "#fafafa"


def _estilo() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": FUNDO,
            "axes.facecolor": FUNDO,
            "axes.edgecolor": "#cccccc",
            "axes.labelcolor": CINZA,
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
            "xtick.color": CINZA,
            "ytick.color": CINZA,
            "text.color": CINZA,
            "grid.color": "#e6e6e6",
            "font.family": "DejaVu Sans",
            "figure.autolayout": True,
        }
    )


def _salvar(fig: plt.Figure, destino: Path) -> Path:
    destino.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destino, dpi=150)
    plt.close(fig)
    return destino


def top_titulos(base: pd.DataFrame, destino: Path, quantidade: int = 12) -> Path:
    _estilo()
    serie = base.groupby("titulo")["days_in_top10"].max().nlargest(quantidade).sort_values()
    fig, eixo = plt.subplots(figsize=(9, 5))
    eixo.barh(serie.index, serie.values, color=VERMELHO, height=0.65)
    eixo.set_title(f"Títulos com mais dias no Top 10 (top {quantidade})")
    eixo.set_xlabel("Dias em que apareceu no Top 10 diário")
    eixo.grid(axis="x", linestyle=":", alpha=0.6)
    eixo.set_axisbelow(True)
    for posicao, valor in enumerate(serie.values):
        eixo.text(valor + max(serie.values) * 0.01, posicao, f"{valor}", va="center", fontsize=9)
    return _salvar(fig, destino)


def distribuicao_dias(base: pd.DataFrame, destino: Path) -> Path:
    _estilo()
    dias = base.groupby("titulo")["days_in_top10"].max().astype(float)
    resumo = iqr(dias)
    fig, eixo = plt.subplots(figsize=(9, 5))
    eixo.hist(dias, bins=40, color=VERMELHO, edgecolor="white", log=True)
    eixo.axvline(
        resumo.limite_superior,
        color=CINZA,
        linestyle="--",
        linewidth=1.4,
        label=f"limite IQR = {resumo.limite_superior:.0f} dias",
    )
    eixo.set_title("Distribuição dos dias no Top 10 (escala log)")
    eixo.set_xlabel("Dias no Top 10 por título")
    eixo.set_ylabel("Quantidade de títulos (log)")
    eixo.legend(frameon=False)
    return _salvar(fig, destino)


def dias_por_tipo(base: pd.DataFrame, destino: Path) -> Path:
    _estilo()
    por_titulo = base.groupby("titulo").agg(dias=("days_in_top10", "max"), tipo=("tipo", "first"))
    ordem = por_titulo.groupby("tipo")["dias"].median().sort_values().index
    dados = [por_titulo.loc[por_titulo["tipo"] == tipo, "dias"].astype(float) for tipo in ordem]

    fig, eixo = plt.subplots(figsize=(9, 5))
    caixas = eixo.boxplot(
        dados, tick_labels=list(ordem), orientation="horizontal", patch_artist=True, widths=0.55
    )
    for caixa in caixas["boxes"]:
        caixa.set(facecolor="#f7c5c8", edgecolor=VERMELHO)
    for elemento in ("whiskers", "caps", "medians"):
        for linha in caixas[elemento]:
            linha.set(color=CINZA)
    for outlier in caixas["fliers"]:
        outlier.set(marker="o", markersize=3, markerfacecolor=VERMELHO, markeredgecolor="none")
    eixo.set_title("Dias no Top 10 por tipo de conteúdo")
    eixo.set_xlabel("Dias no Top 10")
    eixo.grid(axis="x", linestyle=":", alpha=0.6)
    eixo.set_axisbelow(True)
    return _salvar(fig, destino)


def rank_versus_score(base: pd.DataFrame, destino: Path) -> Path:
    _estilo()
    amostra = base.sample(min(len(base), 3000), random_state=42)
    fig, eixo = plt.subplots(figsize=(9, 5))
    dispersao = eixo.scatter(
        amostra["rank"].astype(float),
        amostra["viewership_score"].astype(float),
        c=amostra["days_in_top10"].astype(float),
        cmap="Reds",
        s=14,
        alpha=0.55,
        edgecolor="none",
    )
    barra = fig.colorbar(dispersao, ax=eixo)
    barra.set_label("Dias no Top 10")
    eixo.set_title("Viewership Score é acumulado: posição × tempo")
    eixo.set_xlabel("Posição no dia (1 = topo)")
    eixo.set_ylabel("Viewership Score acumulado")
    eixo.set_xticks(range(1, 11))
    eixo.grid(linestyle=":", alpha=0.5)
    return _salvar(fig, destino)


def composicao_tipo(base: pd.DataFrame, destino: Path) -> Path:
    _estilo()
    titulos = base.drop_duplicates("titulo")["tipo"].value_counts()
    linhas = base["tipo"].value_counts()
    fig, eixos = plt.subplots(1, 2, figsize=(10, 4.5))

    for eixo, serie, titulo in (
        (eixos[0], linhas, "Linhas do dataset"),
        (eixos[1], titulos, "Títulos únicos"),
    ):
        eixo.bar(
            serie.index,
            serie.values,
            color=[VERMELHO, "#8c8c8c", "#c9c9c9", "#e0e0e0"][: len(serie)],
        )
        eixo.set_title(titulo)
        eixo.tick_params(axis="x", rotation=20)
        eixo.grid(axis="y", linestyle=":", alpha=0.6)
        eixo.set_axisbelow(True)

    return _salvar(fig, destino)


def linha_do_tempo(base: pd.DataFrame, destino: Path, quantidade: int = 15) -> Path:
    _estilo()
    principais = base.groupby("titulo")["days_in_top10"].max().nlargest(quantidade).index[::-1]
    recorte = base[base["titulo"].isin(principais)].copy()
    recorte["semana"] = recorte["as_of"].dt.to_period("W").dt.start_time

    tabela = recorte.pivot_table(
        index="titulo", columns="semana", values="rank", aggfunc="min"
    ).reindex(principais)

    figura, eixo = plt.subplots(figsize=(11, 6))
    mapa = plt.get_cmap("Reds_r").with_extremes(bad="#f0f0f0")
    eixo.imshow(tabela.to_numpy(dtype=float), aspect="auto", cmap=mapa, vmin=1, vmax=10)
    eixo.set_title("Presença semanal dos títulos mais longevos (1 = topo, cinza = fora)")
    eixo.set_yticks(range(len(tabela.index)))
    eixo.set_yticklabels(tabela.index, fontsize=8)

    colunas = list(tabela.columns)
    passo = max(1, len(colunas) // 12)
    eixo.set_xticks(range(0, len(colunas), passo))
    eixo.set_xticklabels(
        [data.strftime("%b/%y") for data in colunas[::passo]], rotation=45, ha="right"
    )
    return _salvar(figura, destino)


def mapa_de_nulos(base: pd.DataFrame, destino: Path) -> Path:
    _estilo()
    nulos = base.isna().sum()
    sentinelas = {
        "Last Week Rank": int(base["last_week_rank"].isna().sum() - nulos.get("Last Week Rank", 0)),
        "Year to Date Rank": int(base["ytd_rank"].isna().sum() - nulos.get("Year to Date Rank", 0)),
    }

    fig, eixo = plt.subplots(figsize=(9, 4.5))
    rotulos = list(nulos.index) + list(sentinelas)
    valores = list(nulos.values) + list(sentinelas.values())
    cores = ["#8c8c8c"] * len(nulos) + [VERMELHO] * len(sentinelas)
    eixo.barh(rotulos, valores, color=cores)
    eixo.set_title("Células vazias (cinza) e sentinelas '-' (vermelho)")
    eixo.set_xlabel("Quantidade de linhas")
    eixo.invert_yaxis()
    eixo.grid(axis="x", linestyle=":", alpha=0.6)
    eixo.set_axisbelow(True)

    return _salvar(fig, destino)


def lorenz(base: pd.DataFrame, destino: Path) -> Path:
    _estilo()
    dias = base.groupby("titulo").size().sort_values().to_numpy(dtype=float)
    acumulado = np.concatenate([[0.0], np.cumsum(dias) / dias.sum()])
    titulos = np.linspace(0.0, 1.0, len(acumulado))
    # Integral por trapézios, sem depender de np.trapz/np.trapezoid (mudou de nome
    # entre NumPy 1.x e 2.x).
    area = float(np.sum((acumulado[1:] + acumulado[:-1]) / 2 * np.diff(titulos)))
    gini = 1 - 2 * area

    fig, eixo = plt.subplots(figsize=(7.5, 5.5))
    eixo.plot(titulos * 100, acumulado * 100, color=VERMELHO, linewidth=2.2)
    eixo.plot([0, 100], [0, 100], color=CINZA, linestyle="--", linewidth=1.2, label="igualdade")
    eixo.fill_between(titulos * 100, acumulado * 100, titulos * 100, color=VERMELHO, alpha=0.08)
    eixo.set_title(f"Concentração da presença no Top 10 (Gini = {gini:.2f})")
    eixo.set_xlabel("Títulos, do menos ao mais presente (%)")
    eixo.set_ylabel("Dias no Top 10 acumulados (%)")
    eixo.legend(frameon=False, loc="upper left")
    eixo.grid(linestyle=":", alpha=0.5)
    eixo.set_axisbelow(True)
    return _salvar(fig, destino)


def estreias_mes(base: pd.DataFrame, destino: Path) -> Path:
    _estilo()
    presencas = base[["as_of", "titulo"]].drop_duplicates()
    presencas["mes"] = presencas["as_of"].dt.to_period("M").dt.start_time
    primeira = presencas.groupby("titulo")["as_of"].transform("min")
    estreias = presencas[presencas["as_of"].eq(primeira)].groupby("mes").size()
    todas = presencas.groupby("mes")["titulo"].nunique().reindex(estreias.index)

    fig, eixo = plt.subplots(figsize=(10, 4.8))
    eixo.bar(estreias.index, estreias.values, width=20, color=VERMELHO, label="estreias")
    eixo.plot(
        todas.index,
        todas.values,
        color=CINZA,
        linewidth=1.6,
        marker="o",
        markersize=3,
        label="títulos distintos no mês",
    )
    eixo.set_title("Renovação do Top 10: estreias e títulos ativos por mês")
    eixo.set_ylabel("Títulos")
    eixo.legend(frameon=False)
    eixo.grid(axis="y", linestyle=":", alpha=0.6)
    eixo.set_axisbelow(True)
    fig.autofmt_xdate(rotation=45)
    return _salvar(fig, destino)


def exclusivo_vs_nao(base: pd.DataFrame, destino: Path) -> Path:
    _estilo()
    resumo = base.groupby("titulo").agg(dias=("as_of", "size"), exclusivo=("exclusivo", "max"))
    dados = [
        resumo.loc[~resumo["exclusivo"], "dias"].astype(float),
        resumo.loc[resumo["exclusivo"], "dias"].astype(float),
    ]
    rotulos = ["Licenciado", "Exclusivo Netflix"]

    fig, eixo = plt.subplots(figsize=(8.5, 4.8))
    caixas = eixo.boxplot(
        dados, tick_labels=rotulos, patch_artist=True, widths=0.5, showfliers=False
    )
    for caixa, cor in zip(caixas["boxes"], ["#c9c9c9", "#f7c5c8"], strict=True):
        caixa.set(facecolor=cor, edgecolor=CINZA)
    for elemento in ("whiskers", "caps", "medians"):
        for linha in caixas[elemento]:
            linha.set(color=CINZA)
    for posicao, serie in enumerate(dados, start=1):
        eixo.scatter(
            np.full(len(serie), posicao) + np.random.default_rng(7).normal(0, 0.03, len(serie)),
            serie,
            s=8,
            color=VERMELHO,
            alpha=0.25,
            edgecolor="none",
        )
        eixo.text(
            posicao + 0.3,
            float(serie.median()),
            f"mediana {serie.median():.0f} d",
            ha="left",
            va="center",
            fontsize=9,
        )
    eixo.set_yscale("log")
    eixo.set_title("Dias no Top 10 por título: catálogo próprio contra licenciado")
    eixo.set_ylabel("Dias no Top 10 (escala log)")
    eixo.grid(axis="y", linestyle=":", alpha=0.6)
    eixo.set_axisbelow(True)
    return _salvar(fig, destino)


def participacao_tipo(base: pd.DataFrame, destino: Path) -> Path:
    _estilo()
    recorte = base.copy()
    recorte["mes"] = recorte["as_of"].dt.to_period("M").dt.start_time
    tabela = (
        recorte.pivot_table(index="mes", columns="tipo", values="rank", aggfunc="size")
        .fillna(0)
        .pipe(lambda dados: 100 * dados.div(dados.sum(axis=1), axis=0))
    )

    fig, eixo = plt.subplots(figsize=(10, 4.8))
    cores = [VERMELHO, "#8c8c8c", "#c9c9c9", "#4d4d4d"]
    eixo.stackplot(
        tabela.index,
        [tabela[coluna] for coluna in tabela.columns],
        labels=list(tabela.columns),
        colors=cores[: len(tabela.columns)],
        alpha=0.9,
    )
    eixo.set_ylim(0, 100)
    eixo.set_title("Composição mensal das posições do Top 10 por tipo")
    eixo.set_ylabel("% das posições do mês")
    eixo.legend(frameon=False, loc="lower left", ncols=4, fontsize=8)
    eixo.grid(axis="y", linestyle=":", alpha=0.5)
    eixo.set_axisbelow(True)
    fig.autofmt_xdate(rotation=45)
    return _salvar(fig, destino)


def dias_vs_acumulado(base: pd.DataFrame, destino: Path) -> Path:
    """Mostra que `Days In Top 10` acumula dias, inclusive os anteriores à janela."""
    _estilo()
    resumo = base.groupby("titulo").agg(dias=("as_of", "size"), acumulado=("days_in_top10", "max"))
    iguais = resumo["dias"] == resumo["acumulado"]
    diferentes = resumo[~iguais]

    fig, eixo = plt.subplots(figsize=(6.8, 5.8))
    eixo.scatter(
        resumo.loc[iguais, "dias"],
        resumo.loc[iguais, "acumulado"],
        s=14,
        color="#bdbdbd",
        label=f"coincidem ({int(iguais.sum())})",
        edgecolor="none",
    )
    eixo.scatter(
        diferentes["dias"],
        diferentes["acumulado"],
        s=34,
        color=VERMELHO,
        label=f"divergem ({len(diferentes)})",
        edgecolor="none",
        zorder=3,
    )
    limite = float(max(resumo["dias"].max(), resumo["acumulado"].max())) * 1.05
    eixo.plot([0, limite], [0, limite], color=CINZA, linestyle="--", linewidth=1)
    eixo.set_xscale("log")
    eixo.set_yscale("log")
    eixo.set_title("Dias observados contra acumulado informado")
    eixo.set_xlabel("Dias com registro dentro da janela")
    eixo.set_ylabel("`Days In Top 10` máximo")
    eixo.legend(frameon=False, loc="upper left")
    eixo.grid(linestyle=":", alpha=0.5)
    eixo.set_axisbelow(True)
    return _salvar(fig, destino)


def gerar_todas(base: pd.DataFrame, pasta: Path) -> dict[str, Path]:
    """Gera o conjunto completo de figuras do relatório."""
    pasta = Path(pasta)
    figuras = {
        "top_titulos": top_titulos(base, pasta / "top_titulos.png"),
        "distribuicao_dias": distribuicao_dias(base, pasta / "distribuicao_dias.png"),
        "dias_por_tipo": dias_por_tipo(base, pasta / "dias_por_tipo.png"),
        "rank_versus_score": rank_versus_score(base, pasta / "rank_versus_score.png"),
        "composicao_tipo": composicao_tipo(base, pasta / "composicao_tipo.png"),
        "linha_do_tempo": linha_do_tempo(base, pasta / "linha_do_tempo.png"),
        "mapa_de_nulos": mapa_de_nulos(base, pasta / "mapa_de_nulos.png"),
        "dias_vs_acumulado": dias_vs_acumulado(base, pasta / "dias_vs_acumulado.png"),
        "lorenz": lorenz(base, pasta / "lorenz.png"),
        "estreias_mes": estreias_mes(base, pasta / "estreias_mes.png"),
        "exclusivo_vs_nao": exclusivo_vs_nao(base, pasta / "exclusivo_vs_nao.png"),
        "participacao_tipo": participacao_tipo(base, pasta / "participacao_tipo.png"),
    }
    return figuras
