"""Leitura e tipagem da base.

O CSV original guarda números como texto e usa `-` como sentinela de "não se
aplica" (título que entrou agora no Top 10). Tratar isso na entrada evita que
`isnull().sum()` minta e que uma média seja calculada sobre sentinela.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pandas as pd

COLUNAS = [
    "As of",
    "Rank",
    "Year to Date Rank",
    "Last Week Rank",
    "Title",
    "Type",
    "Netflix Exclusive",
    "Netflix Release Date",
    "Days In Top 10",
    "Viewership Score",
]

# Colunas em que `-` significa "não se aplica" e não "zero".
COLUNAS_COM_SENTINELA = ("Year to Date Rank", "Last Week Rank")

SENTINELA = "-"

# Sequências que sobraram de uma decodificação com `errors="replace"`:
# o byte inicial (0xE2) virou U+FFFD e os dois seguintes sobreviveram.
_PADRAO_LATIN1 = re.compile(r"[\u00c2-\u00ef][\u0080-\u00bf]{1,3}")

REPAROS_MOJIBAKE = {
    "\ufffd\x80\x99": "\u2019",  # ’
    "\ufffd\x80\x98": "\u2018",  # ‘
    "\ufffd\x80\x9c": "\u201c",  # “
    "\ufffd\x80\x9d": "\u201d",  # ”
    "\ufffd\x80\x93": "\u2013",  # –
    "\ufffd\x80\x94": "\u2014",  # —
}


def reparar_mojibake(texto: str) -> str:
    """Recupera acentos e aspas que chegaram quebrados no CSV.

    O arquivo tem dupla codificação: os bytes UTF-8 originais foram lidos como
    latin-1 e regravados. O reparo é feito por trechos, porque o título pode
    misturar trecho quebrado com `…` legítimo (que não existe em latin-1).
    O que não for recuperável (truncamento no meio de um caractere) fica como
    está — é informação perdida na origem, não algo para inventar.
    """
    if not isinstance(texto, str) or not texto:
        return texto

    if "\ufffd" in texto:
        for ruim, bom in REPAROS_MOJIBAKE.items():
            texto = texto.replace(ruim, bom)
        return texto

    for _ in range(2):
        reparado = _PADRAO_LATIN1.sub(_reparar_trecho, texto)
        if reparado == texto:
            break
        texto = reparado

    return texto


def _reparar_trecho(trecho: re.Match[str]) -> str:
    """Reencoda um trecho latin-1 como UTF-8, quando o resultado é válido."""
    bruto = trecho.group(0)
    try:
        return bruto.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return bruto


class ErroDeBase(ValueError):
    """A base não tem o formato esperado."""


def carregar(caminho: str | Path) -> pd.DataFrame:
    """Lê o CSV sem inferência de tipos e devolve a base normalizada."""
    origem = Path(caminho)
    if not origem.exists():
        raise ErroDeBase(f"Arquivo não encontrado: {origem}")

    bruto = pd.read_csv(origem, dtype=str, keep_default_na=False, na_values=[""])
    validar(bruto)
    return normalizar(bruto)


def validar(bruto: pd.DataFrame) -> None:
    """Falha cedo se a base não tiver as colunas ou os limites esperados."""
    faltando = [coluna for coluna in COLUNAS if coluna not in bruto.columns]
    if faltando:
        raise ErroDeBase(f"Colunas ausentes: {', '.join(faltando)}")

    rank = pd.to_numeric(bruto["Rank"], errors="coerce")
    if rank.isna().any():
        raise ErroDeBase("Rank com valor não numérico.")
    if rank.min() < 1 or rank.max() > 10:
        raise ErroDeBase("Rank fora do intervalo 1..10.")

    datas = pd.to_datetime(bruto["As of"], format="ISO8601", errors="coerce")
    if datas.isna().any():
        raise ErroDeBase("Data 'As of' inválida.")

    dias = pd.to_numeric(bruto["Days In Top 10"], errors="coerce")
    if dias.isna().any() or dias.min() < 1:
        raise ErroDeBase("'Days In Top 10' precisa ser inteiro positivo.")


def _numerico(serie: pd.Series) -> pd.Series:
    """Converte texto em inteiro anulável, trocando a sentinela por nulo."""
    return pd.to_numeric(serie.replace(SENTINELA, pd.NA), errors="coerce").astype("Int64")


def normalizar(bruto: pd.DataFrame) -> pd.DataFrame:
    """Acrescenta colunas tipadas sem descartar as originais."""
    base = bruto.copy()

    base["as_of"] = pd.to_datetime(base["As of"], format="ISO8601", errors="coerce")
    base["rank"] = _numerico(base["Rank"])
    base["ytd_rank"] = _numerico(base["Year to Date Rank"])
    base["last_week_rank"] = _numerico(base["Last Week Rank"])
    base["days_in_top10"] = _numerico(base["Days In Top 10"])
    base["viewership_score"] = _numerico(base["Viewership Score"])
    base["release_date"] = pd.to_datetime(
        base["Netflix Release Date"], format="%b %d, %Y", errors="coerce"
    )

    # "Netflix Exclusive" vazio significa "não", não "desconhecido".
    base["exclusivo"] = base["Netflix Exclusive"].fillna("No").eq("Yes")
    base["tipo"] = base["Type"].map(reparar_mojibake).str.strip()
    base["titulo"] = base["Title"].map(reparar_mojibake).str.strip()

    return base


def duplicadas(base: pd.DataFrame) -> pd.DataFrame:
    """Linhas repetidas na chave natural (data + posição no ranking)."""
    return base[base.duplicated(["as_of", "rank"], keep=False)]


def lacunas_de_data(base: pd.DataFrame) -> list[pd.Timestamp]:
    """Dias ausentes no intervalo coberto pela base."""
    inicio, fim = base["as_of"].min(), base["as_of"].max()
    esperado = pd.date_range(inicio, fim, freq="D")
    return [dia for dia in esperado if dia not in set(base["as_of"])]


def hash_arquivo(caminho: str | Path) -> str:
    """SHA-256 do arquivo, para amarrar o relatório a uma versão exata da base."""
    digest = hashlib.sha256()
    with Path(caminho).open("rb") as arquivo:
        for trecho in iter(lambda: arquivo.read(1 << 20), b""):
            digest.update(trecho)
    return digest.hexdigest()
