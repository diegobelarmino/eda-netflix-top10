"""Linha de comando: resumo, relatório completo e verificação de integridade."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from . import __version__
from .analise import comparacao_exclusivo, concentracao
from .carga import ErroDeBase, carregar
from .integridade import criticas_ok, executar
from .nulos import resumo_nulos
from .outliers import comparar_metodos
from .perfil import perfil_geral
from .relatorio import gerar_relatorio

DADOS_PADRAO = "data/raw/netflix_daily_top_10.csv"


def _comando_relatorio(args: argparse.Namespace) -> int:
    base = carregar(args.dados)
    destino = gerar_relatorio(
        base,
        args.saida,
        None if args.sem_figuras else args.figuras,
        origem=args.dados,
    )
    print(f"relatório: {destino}")
    if not args.sem_figuras:
        print(f"figuras:   {args.figuras}")
    return 0


def _comando_resumo(args: argparse.Namespace) -> int:
    base = carregar(args.dados)
    perfil = perfil_geral(base)
    nulos = {coluna.nome: coluna for coluna in resumo_nulos(base)}
    resumo = base.groupby("titulo").agg(dias=("as_of", "size"), sequencia=("days_in_top10", "max"))
    outliers = comparar_metodos(resumo["dias"])
    concentracao_ = concentracao(base)
    comparacao = comparacao_exclusivo(base)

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
    print(f"outliers IQR:  {outliers['iqr'].n_outliers} títulos ({outliers['iqr'].pct}%)")
    print(f"outliers MAD:  {outliers['mad'].n_outliers} títulos ({outliers['mad'].pct}%)")
    print(f"gini:          {concentracao_.gini}")
    print(
        "exclusivo:     "
        f"mediana {comparacao.dias_mediana_exclusivos:.0f} dias contra "
        f"{comparacao.dias_mediana_catalogo:.0f} do licenciado"
    )
    return 0


def _comando_validar(args: argparse.Namespace) -> int:
    base = carregar(args.dados)
    verificacoes = executar(base)

    largura = max(len(item.nome) for item in verificacoes)
    for item in verificacoes:
        status = "ok" if item.ok else ("FALHA" if item.critica else "atenção")
        print(f"[{status:>7}] {item.nome:<{largura}}  {item.detalhe}")

    criticas = sum(1 for item in verificacoes if item.critica)
    aprovadas = sum(1 for item in verificacoes if item.critica and item.ok)
    print(f"\ncríticas: {aprovadas}/{criticas} aprovadas")

    if not criticas_ok(verificacoes):
        print("erro: a base viola verificações críticas.", file=sys.stderr)
        return 1
    return 0


def _construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="eda-netflix",
        description="EDA reprodutível do Netflix Daily Top 10.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="comando", required=True)

    relatorio = sub.add_parser("relatorio", help="Gera reports/relatorio.md e as figuras.")
    relatorio.add_argument("--dados", default=DADOS_PADRAO)
    relatorio.add_argument("--saida", default="reports/relatorio.md")
    relatorio.add_argument("--figuras", default="reports/figuras")
    relatorio.add_argument("--sem-figuras", action="store_true")
    relatorio.set_defaults(func=_comando_relatorio)

    resumo = sub.add_parser("resumo", help="Imprime os números principais no terminal.")
    resumo.add_argument("--dados", default=DADOS_PADRAO)
    resumo.set_defaults(func=_comando_resumo)

    validar = sub.add_parser("validar", help="Roda as verificações de integridade da base.")
    validar.add_argument("--dados", default=DADOS_PADRAO)
    validar.set_defaults(func=_comando_validar)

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
