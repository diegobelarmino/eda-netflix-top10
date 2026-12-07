"""Detecção de outliers com dois métodos e leitura crítica do resultado.

IQR é o padrão de curso: simples, mas assume distribuição aproximadamente
simétrica. Em contagem com cauda longa (dias no Top 10) o IQR marca ~10% da base
como outlier — o que diz mais sobre a forma da distribuição do que sobre erro.

MAD (desvio absoluto mediano) é robusto a cauda e a valores extremos. Quando os
dois métodos discordam muito, a resposta não é "escolher o maior": é perguntar se
o extremo é erro de medição ou fenômeno real.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

FATOR_IQR = 1.5
FATOR_MAD = 1.4826  # torna o MAD comparável ao desvio padrão em distribuição normal
LIMIAR_MAD = 3.5


@dataclass(frozen=True)
class ResultadoIQR:
    n: int
    q1: float
    q3: float
    iqr: float
    limite_inferior: float
    limite_superior: float
    n_outliers: int
    pct: float

    @property
    def metodo(self) -> str:
        return "IQR (1,5×)"

    def como_dict(self) -> dict[str, float | int | str]:
        return {
            "metodo": self.metodo,
            "n": self.n,
            "q1": self.q1,
            "q3": self.q3,
            "iqr": self.iqr,
            "limite_inferior": self.limite_inferior,
            "limite_superior": self.limite_superior,
            "n_outliers": self.n_outliers,
            "pct": self.pct,
        }


@dataclass(frozen=True)
class ResultadoMAD:
    n: int
    mediana: float
    mad: float
    limiar: float
    n_outliers: int
    pct: float

    @property
    def metodo(self) -> str:
        return f"MAD z (>{self.limiar})"

    def como_dict(self) -> dict[str, float | int | str]:
        return {
            "metodo": self.metodo,
            "n": self.n,
            "mediana": self.mediana,
            "mad": self.mad,
            "limiar": self.limiar,
            "n_outliers": self.n_outliers,
            "pct": self.pct,
        }


def iqr(serie: pd.Series, fator: float = FATOR_IQR) -> ResultadoIQR:
    """Regra de Tukey: fora de [Q1 - k·IQR, Q3 + k·IQR]."""
    valores = pd.to_numeric(serie, errors="coerce").dropna().astype(float)
    if valores.empty:
        raise ValueError("Série vazia.")

    q1, q3 = valores.quantile([0.25, 0.75])
    intervalo = q3 - q1
    inferior = q1 - fator * intervalo
    superior = q3 + fator * intervalo
    fora = valores[(valores < inferior) | (valores > superior)]

    return ResultadoIQR(
        n=len(valores),
        q1=float(q1),
        q3=float(q3),
        iqr=float(intervalo),
        limite_inferior=float(inferior),
        limite_superior=float(superior),
        n_outliers=int(len(fora)),
        pct=round(100 * len(fora) / len(valores), 2),
    )


def mad_z(serie: pd.Series, limiar: float = LIMIAR_MAD) -> ResultadoMAD:
    """Z-score modificado: |x - mediana| / (1,4826 · MAD)."""
    valores = pd.to_numeric(serie, errors="coerce").dropna().astype(float)
    if valores.empty:
        raise ValueError("Série vazia.")

    mediana = float(valores.median())
    mad = float((valores - mediana).abs().median())

    if mad == 0:
        # Série quase constante: qualquer desvio é atípico.
        fora = valores[valores != mediana]
    else:
        z = (valores - mediana).abs() / (FATOR_MAD * mad)
        fora = valores[z > limiar]

    return ResultadoMAD(
        n=len(valores),
        mediana=mediana,
        mad=mad,
        limiar=limiar,
        n_outliers=int(len(fora)),
        pct=round(100 * len(fora) / len(valores), 2),
    )


def extremos(serie: pd.Series, quantidade: int = 5) -> pd.Series:
    """Maiores valores, para inspecionar quem são os outliers."""
    return pd.to_numeric(serie, errors="coerce").dropna().nlargest(quantidade)


def comparar_metodos(serie: pd.Series) -> dict[str, ResultadoIQR | ResultadoMAD]:
    """Os dois métodos lado a lado, para avaliar concordância."""
    return {"iqr": iqr(serie), "mad": mad_z(serie)}


def amplitude_robusta(serie: pd.Series) -> float:
    """Razão entre o máximo e a mediana — quão pesada é a cauda."""
    valores = pd.to_numeric(serie, errors="coerce").dropna()
    mediana = valores.median()
    if mediana == 0:
        return float("nan")
    return float(np.round(valores.max() / mediana, 1))
