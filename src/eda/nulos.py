"""Nulos reais e falsos nulos (sentinela).

`isnull().sum()` responde "quantas células vazias", não "quantos dados faltam".
Nesta base existem dois casos distintos:

1. `Netflix Exclusive` vazio: significa *não é exclusivo*, é um booleano codificado
   como ausência. Contar como nulo superestima a falta de dados em 2.501 linhas.
2. `Last Week Rank` e `Year to Date Rank` com `-`: sentinela de "não se aplica"
   (título novo no Top 10). Se convertida para número, vira nulo — mas o dado
   existe, o valor é que não se aplica.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .carga import COLUNAS, COLUNAS_COM_SENTINELA, SENTINELA


@dataclass(frozen=True)
class Coluna:
    nome: str
    nulos: int
    sentinelas: int
    papel: str

    @property
    def faltantes_reais(self) -> int:
        return self.nulos + self.sentinelas


def resumo_nulos(bruto: pd.DataFrame) -> list[Coluna]:
    """Uma linha por coluna: nulos vazios, sentinelas e o que isso significa."""
    resultado: list[Coluna] = []

    for coluna in COLUNAS:
        nulos = int(bruto[coluna].isna().sum())
        sentinelas = (
            int((bruto[coluna] == SENTINELA).sum()) if coluna in COLUNAS_COM_SENTINELA else 0
        )
        resultado.append(
            Coluna(
                nome=coluna,
                nulos=nulos,
                sentinelas=sentinelas,
                papel=_papel(coluna, nulos, sentinelas),
            )
        )

    return resultado


def _papel(coluna: str, nulos: int, sentinelas: int) -> str:
    if coluna == "Netflix Exclusive":
        return "booleano codificado: vazio = não exclusivo"
    if sentinelas:
        return "sentinela '-': não se aplica (novo no Top 10 / sem ranking)"
    if coluna in ("As of", "Rank", "Title", "Type", "Days In Top 10", "Viewership Score"):
        return "obrigatória, sem lacunas"
    return "sem lacunas" if not nulos else "lacuna real"


def total_nulos_reais(bruto: pd.DataFrame) -> int:
    """Células realmente vazias nas colunas originais, ignorando sentinela e derivadas."""
    return sum(coluna.nulos for coluna in resumo_nulos(bruto))


def colunas_com_lacuna(bruto: pd.DataFrame) -> dict[str, int]:
    """Colunas originais com nulos reais (>0), em ordem decrescente."""
    contagem = {coluna.nome: coluna.nulos for coluna in resumo_nulos(bruto) if coluna.nulos}
    return dict(sorted(contagem.items(), key=lambda item: -item[1]))
