"""Verificações de integridade da base.

O relatório responde perguntas; este módulo responde "podemos confiar na
resposta?". Cada verificação é um teste booleano com detalhe legível, para que
qualquer anomalia apareça com número e não como opinião.

Verificações **críticas** derrubam o comando `eda-netflix validar` (código 1).
Verificações de **atenção** documentam peculiaridades conhecidas da fonte.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .carga import COLUNAS, duplicadas, lacunas_de_data

TIPOS_CONHECIDOS = {"TV Show", "Movie", "Stand-Up Comedy", "Concert/Performance"}
CHAVE_OBRA = ["titulo", "obra_data"]


@dataclass(frozen=True)
class Verificacao:
    """Resultado de uma checagem, com o detalhe que a sustenta."""

    nome: str
    ok: bool
    detalhe: str
    critica: bool = True

    @property
    def status(self) -> str:
        if not self.ok:
            return "falha"
        return "ok" if self.critica else "atenção"


def executar(base: pd.DataFrame) -> list[Verificacao]:
    """Roda todas as verificações na base já normalizada."""
    return [
        _colunas(base),
        _rank(base),
        _dez_por_dia(base),
        _chave_unica(base),
        _datas_continuas(base),
        _dias_inteiros(base),
        _score_inteiro(base),
        _contador_de_dias(base),
        _score_acumulado(base),
        _tipos(base),
        _obras(base),
        _colisoes(base),
        _rankings_semanais(base),
        _exclusivo(base),
        _titulos(base),
        _sem_mojibake(base),
        _lancamento(base),
    ]


def criticas_ok(verificacoes: list[Verificacao]) -> bool:
    """Todas as verificações críticas passaram."""
    return all(item.ok for item in verificacoes if item.critica)


def _base_por_obra(base: pd.DataFrame) -> pd.DataFrame:
    """Base por obra: título + data de lançamento, sem o dia repetido."""
    com_data = base.assign(obra_data=base["release_date"].fillna(pd.Timestamp("1900-01-01")))
    return (
        com_data.drop_duplicates(CHAVE_OBRA + ["as_of"])
        .sort_values(CHAVE_OBRA + ["as_of"])
        .reset_index(drop=True)
    )


def _dias_fora_da_regra(base: pd.DataFrame, coluna: str, esperado) -> pd.Series:
    """Linhas com anterior no mesmo par (título, lançamento) e valor divergente."""
    ordenado = _base_por_obra(base)
    anterior = ordenado.groupby(CHAVE_OBRA)[coluna].shift()
    return ordenado[anterior.notna() & (ordenado[coluna] != esperado(anterior))]


def _colunas(base: pd.DataFrame) -> Verificacao:
    faltando = [coluna for coluna in COLUNAS if coluna not in base.columns]
    return Verificacao(
        "Colunas obrigatórias",
        ok=not faltando,
        detalhe="as 10 colunas do CSV estão presentes"
        if not faltando
        else f"faltando: {', '.join(faltando)}",
    )


def _rank(base: pd.DataFrame) -> Verificacao:
    rank = pd.to_numeric(base["Rank"], errors="coerce")
    invalidos = int(rank.isna().sum())
    fora = int(((rank < 1) | (rank > 10)).sum())
    return Verificacao(
        "Rank entre 1 e 10",
        ok=invalidos == 0 and fora == 0,
        detalhe=f"{invalidos} não numéricos, {fora} fora do intervalo",
    )


def _dez_por_dia(base: pd.DataFrame) -> Verificacao:
    por_dia = base.groupby("as_of").size()
    fora = por_dia[por_dia != 10]
    return Verificacao(
        "Dez posições por dia",
        ok=fora.empty,
        detalhe="todos os dias têm 10 posições"
        if fora.empty
        else f"{len(fora)} dias com contagem diferente de 10 "
        f"(mín. {fora.min()}, máx. {fora.max()})",
    )


def _chave_unica(base: pd.DataFrame) -> Verificacao:
    repetidas = len(duplicadas(base))
    return Verificacao(
        "Chave (data, posição) única",
        ok=repetidas == 0,
        detalhe=f"{repetidas} linhas repetidas",
    )


def _datas_continuas(base: pd.DataFrame) -> Verificacao:
    lacunas = lacunas_de_data(base)
    return Verificacao(
        "Calendário sem lacunas",
        ok=not lacunas,
        detalhe="nenhum dia ausente no intervalo"
        if not lacunas
        else f"{len(lacunas)} dias ausentes",
    )


def _dias_inteiros(base: pd.DataFrame) -> Verificacao:
    dias = base["days_in_top10"]
    invalidos = int(dias.isna().sum())
    abaixo = int((dias < 1).sum())
    return Verificacao(
        "`Days In Top 10` inteiro ≥ 1",
        ok=invalidos == 0 and abaixo == 0,
        detalhe=f"{invalidos} nulos, {abaixo} abaixo de 1",
    )


def _score_inteiro(base: pd.DataFrame) -> Verificacao:
    score = base["viewership_score"]
    invalidos = int(score.isna().sum())
    abaixo = int((score < 1).sum())
    return Verificacao(
        "`Viewership Score` inteiro ≥ 1",
        ok=invalidos == 0 and abaixo == 0,
        detalhe=f"{invalidos} nulos, {abaixo} abaixo de 1",
    )


def _contador_de_dias(base: pd.DataFrame) -> Verificacao:
    """`Days In Top 10` soma 1 por dia, mesmo depois de uma ausência.

    O contador é acumulado por obra (título + data de lançamento): não reinicia
    quando o título volta ao ranking. Reinícios só aparecem quando duas obras
    diferentes compartilham o mesmo nome.
    """
    fora = _dias_fora_da_regra(base, "days_in_top10", lambda anterior: anterior + 1)
    nomes = ", ".join(sorted(set(fora["titulo"].head(3))))
    return Verificacao(
        "Contador de dias coerente",
        ok=fora.empty,
        detalhe="+1 por dia, inclusive após ausências"
        if fora.empty
        else f"{len(fora)} saltos fora da regra" + (f" ({nomes})" if nomes else ""),
        critica=False,
    )


def _score_acumulado(base: pd.DataFrame) -> Verificacao:
    """`Viewership Score` soma `11 − Rank` a cada dia da obra."""
    ordenado = _base_por_obra(base)
    anterior = ordenado.groupby(CHAVE_OBRA)["viewership_score"].shift()
    esperado = 11 - ordenado["rank"].astype(int)
    fora = ordenado[anterior.notna() & ((ordenado["viewership_score"] - anterior) != esperado)]
    nomes = ", ".join(sorted(set(fora["titulo"].head(3))))
    return Verificacao(
        "`Viewership Score` = Σ (11 − posição)",
        ok=fora.empty,
        detalhe="incremento igual a 11 − posição em toda a base"
        if fora.empty
        else f"{len(fora)} incrementos fora da regra" + (f" ({nomes})" if nomes else ""),
        critica=False,
    )


def _tipos(base: pd.DataFrame) -> Verificacao:
    valores = set(base["tipo"].dropna().unique())
    desconhecidos = sorted(valores - TIPOS_CONHECIDOS)
    return Verificacao(
        "Tipos de conteúdo conhecidos",
        ok=not desconhecidos,
        detalhe="TV Show, Movie, Stand-Up Comedy e Concert/Performance"
        if not desconhecidos
        else f"categorias fora da lista: {', '.join(desconhecidos)}",
        critica=False,
    )


def _obras_duplicadas(base: pd.DataFrame) -> int:
    return int((base.groupby("titulo")["release_date"].nunique() > 1).sum())


def _obras(base: pd.DataFrame) -> Verificacao:
    """Títulos com mais de uma data de lançamento são obras distintas."""
    quantidade = _obras_duplicadas(base)
    return Verificacao(
        "Um título, uma data de lançamento",
        ok=quantidade == 0,
        detalhe="cada título aponta para uma única obra"
        if quantidade == 0
        else f"{quantidade} títulos com duas datas de lançamento (obras distintas)",
        critica=False,
    )


def _colisoes(base: pd.DataFrame) -> Verificacao:
    """O mesmo título aparece duas vezes no mesmo dia?"""
    repetidas = base[base.duplicated(["as_of", "titulo"], keep=False)]
    return Verificacao(
        "Título único por dia",
        ok=repetidas.empty,
        detalhe="nenhum título repetido no mesmo dia"
        if repetidas.empty
        else f"{len(repetidas)} linhas em {repetidas['as_of'].nunique()} datas "
        "(nomes truncados que colidem)",
        critica=False,
    )


def _rankings_semanais(base: pd.DataFrame) -> Verificacao:
    problemas = []
    for coluna in ("last_week_rank", "ytd_rank"):
        valores = base[coluna].dropna()
        fora = int(((valores < 1) | (valores > 10)).sum())
        if fora:
            problemas.append(f"{coluna}: {fora} fora de 1..10")
    return Verificacao(
        "Rankings semanais em 1..10 ou '-'",
        ok=not problemas,
        detalhe="todos os valores preenchidos estão em 1..10"
        if not problemas
        else "; ".join(problemas),
    )


def _exclusivo(base: pd.DataFrame) -> Verificacao:
    valores = set(base["Netflix Exclusive"].dropna().unique())
    invalidos = valores - {"Yes"}
    return Verificacao(
        "`Netflix Exclusive` é 'Yes' ou vazio",
        ok=not invalidos,
        detalhe="apenas 'Yes' e vazio" if not invalidos else f"valores: {sorted(invalidos)}",
    )


def _titulos(base: pd.DataFrame) -> Verificacao:
    vazios = int(base["titulo"].isna().sum() + (base["titulo"].fillna("") == "").sum())
    return Verificacao(
        "Títulos preenchidos",
        ok=vazios == 0,
        detalhe=f"{vazios} linhas sem título",
    )


def _sem_mojibake(base: pd.DataFrame) -> Verificacao:
    restantes = int(base["titulo"].str.contains("\ufffd", regex=False).sum())
    return Verificacao(
        "Nenhum caractere quebrado",
        ok=restantes == 0,
        detalhe=f"{restantes} títulos ainda com U+FFFD",
    )


def _lancamento(base: pd.DataFrame) -> Verificacao:
    futuros = int((base["release_date"] > base["as_of"]).sum())
    return Verificacao(
        "Lançamento não posterior ao ranking",
        ok=futuros == 0,
        detalhe=f"{futuros} linhas com lançamento posterior à data do ranking",
        critica=False,
    )
