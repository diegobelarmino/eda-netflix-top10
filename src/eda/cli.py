"""Linha de comando: gera o relatório a partir do CSV."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from .carga import ErroDeBase, carregar
from .nulos import resumo_nulos
from .outliers import comparar_metodos
from .perfil import perfil_geral
from .relatorio import gerar_relatorio


def _comando_relatorio(args: argparse.Namespace) -> int:
    base = carregar(args.dados)
    destino = gerar_relatorio(
        base,
        args.saida,
        None if args.sem_figuras else args.figuras,
    )
    print(f"relatório: {destino}")
    if not args.sem_figuras:
        print(f"figuras:   {args.figuras}")
    return 0


def _comando_resumo(args: argparse.Namespace) -> int:
    base = carregar(args.dados)
    perfil = perfil_geral(base)
    nulos = {coluna.nome: coluna for coluna in resumo_nulos(base)}
    dias = comparar_metodos(base.groupby("titulo")["days_in_top10"].max())

    exclusivo = nulos["Netflix Exclusive"]
    print(f"linhas:        {perfil.linhas}")
    print(f"colunas:       {perfil.colunas}")
    print(f"títulos:       {perfil.titulos}")
    inicio = f"{perfil.inicio:%d/%m/%Y}"
    fim = f"{perfil.fim:%d/%m/%Y}"
    print(f"período:       {inicio} a {fim} ({perfil.duracao_dias} dias)")
    print(f"cobertura:     {perfil.cobertura:.1%} (lacunas: {perfil.dias_esperados - perfil.dias})")
    print(f"memória:       {perfil.memoria_mb} MB")
    print(f"vazios reais:  {exclusivo.nulos} (todas em {exclusivo.nome})")
    print(f"sentinelas:    {sum(c.sentinelas for c in nulos.values())}")
    print(f"outliers IQR:  {dias['iqr'].n_outliers} títulos ({dias['iqr'].pct}%)")
    print(f"outliers MAD:  {dias['mad'].n_outliers} títulos ({dias['mad'].pct}%)")
    return 0


def _construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="eda-netflix",
        description="EDA reprodutível do Netflix Daily Top 10.",
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    padrao_dados = "data/raw/netflix_daily_top_10.csv"

    relatorio = sub.add_parser("relatorio", help="Gera reports/relatorio.md e as figuras.")
    relatorio.add_argument("--dados", default=padrao_dados)
    relatorio.add_argument("--saida", default="reports/relatorio.md")
    relatorio.add_argument("--figuras", default="reports/figuras")
    relatorio.add_argument("--sem-figuras", action="store_true")
    relatorio.set_defaults(func=_comando_relatorio)

    resumo = sub.add_parser("resumo", help="Imprime os números principais no terminal.")
    resumo.add_argument("--dados", default=padrao_dados)
    resumo.set_defaults(func=_comando_resumo)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _construir_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as saida:
        return int(saida.code or 0)

    try:
        return int(args.func(args))
    except (ErroDeBase, ValueError, OSError) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
