"""Perfil geral: forma, período, memória e composição."""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd


@dataclass(frozen=True)
class Perfil:
    linhas: int
    colunas: int
    titulos: int
    inicio: pd.Timestamp
    fim: pd.Timestamp
    dias: int
    dias_esperados: int
    linhas_por_dia: dict[int, int]
    memoria_mb: float
    por_tipo: dict[str, int]
    exclusivos: int
    colunas_tipos: dict[str, str] = field(default_factory=dict)

    @property
    def duracao_dias(self) -> int:
        return (self.fim - self.inicio).days + 1

    @property
    def cobertura(self) -> float:
        """Fração dos dias do intervalo que têm registro."""
        return self.dias / self.duracao_dias

    @property
    def completo(self) -> bool:
        """Dez posições em todos os dias do intervalo."""
        return set(self.linhas_por_dia) == {10} and self.dias == self.duracao_dias


def perfil_geral(base: pd.DataFrame, colunas_originais: int = 10) -> Perfil:
    # Medir a memória antes de qualquer operação que crie cache interno.
    memoria_mb = round(base.memory_usage(deep=True).sum() / 1024**2, 2)
    linhas_por_dia = base.groupby("as_of").size().value_counts().to_dict()

    return Perfil(
        linhas=len(base),
        colunas=colunas_originais,
        titulos=int(base["titulo"].nunique()),
        inicio=base["as_of"].min(),
        fim=base["as_of"].max(),
        dias=int(base["as_of"].nunique()),
        dias_esperados=len(pd.date_range(base["as_of"].min(), base["as_of"].max(), freq="D")),
        linhas_por_dia={int(k): int(v) for k, v in linhas_por_dia.items()},
        memoria_mb=memoria_mb,
        por_tipo={str(k): int(v) for k, v in base["tipo"].value_counts().items()},
        exclusivos=int(base["exclusivo"].sum()),
        colunas_tipos={str(k): str(v) for k, v in base.dtypes.items()},
    )
