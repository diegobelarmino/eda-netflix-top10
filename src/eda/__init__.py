"""Análise exploratória do Netflix Daily Top 10."""

from .carga import COLUNAS, carregar, normalizar, validar
from .nulos import resumo_nulos
from .outliers import comparar_metodos, iqr, mad_z
from .perfil import perfil_geral
from .relatorio import gerar_relatorio

__version__ = "0.1.0"

__all__ = [
    "COLUNAS",
    "carregar",
    "comparar_metodos",
    "gerar_relatorio",
    "iqr",
    "mad_z",
    "normalizar",
    "perfil_geral",
    "resumo_nulos",
    "validar",
]
