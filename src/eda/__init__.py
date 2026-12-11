"""Análise exploratória do Netflix Daily Top 10."""

from .analise import (
    comparacao_exclusivo,
    concentracao,
    curiosidades,
    gini,
    por_tipo,
    reinados,
    renovacao,
    resumo_por_titulo,
)
from .carga import COLUNAS, carregar, hash_arquivo, normalizar, validar
from .integridade import criticas_ok, executar
from .nulos import resumo_nulos
from .outliers import comparar_metodos, iqr, mad_z
from .perfil import perfil_geral
from .relatorio import gerar_relatorio

__version__ = "0.2.0"

__all__ = [
    "COLUNAS",
    "carregar",
    "comparacao_exclusivo",
    "comparar_metodos",
    "concentracao",
    "criticas_ok",
    "curiosidades",
    "executar",
    "gerar_relatorio",
    "gini",
    "hash_arquivo",
    "iqr",
    "mad_z",
    "normalizar",
    "perfil_geral",
    "por_tipo",
    "reinados",
    "renovacao",
    "resumo_nulos",
    "resumo_por_titulo",
    "validar",
]
