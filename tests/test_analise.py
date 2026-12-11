import pytest

from eda.analise import (
    bootstrap_diferenca_medianas,
    comparacao_exclusivo,
    concentracao,
    curiosidades,
    gini,
    por_tipo,
    reinados,
    renovacao,
    resumo_por_titulo,
    trocas_no_topo,
)
from eda.carga import carregar


@pytest.fixture
def base(csv_bruto):
    return carregar(csv_bruto)


def test_resumo_por_titulo_conta_dias_e_acumulado(base):
    resumo = resumo_por_titulo(base)

    assert resumo.loc["Ozark", "dias"] == 3
    assert resumo.loc["Ozark", "acumulado"] == 7
    assert resumo.loc["Cocomelon", "dias"] == 1
    assert resumo.loc["Ozark", "dias_no_topo"] == 2
    assert resumo.loc["Cocomelon", "acumulado"] == 428


def test_aparicoes_reconhecem_reentrada():
    import pandas as pd

    bruto = pd.DataFrame(
        {
            "As of": ["2020-04-01", "2020-04-02", "2020-04-10"],
            "Rank": ["1", "1", "1"],
            "Year to Date Rank": ["1", "1", "1"],
            "Last Week Rank": ["-", "1", "-"],
            "Title": ["A", "A", "A"],
            "Type": ["TV Show"] * 3,
            "Netflix Exclusive": ["Yes"] * 3,
            "Netflix Release Date": ["Jan 01, 2019"] * 3,
            "Days In Top 10": ["1", "2", "3"],
            "Viewership Score": ["10", "20", "30"],
        }
    )
    from eda.carga import normalizar

    resumo = resumo_por_titulo(normalizar(bruto))

    assert resumo.loc["A", "aparicoes"] == 2
    assert resumo.loc["A", "dias"] == 3


def test_gini_extremos():
    assert gini([10, 10, 10, 10]) == 0
    assert gini([0, 0, 0, 10]) > 0.6
    with pytest.raises(ValueError):
        gini([])


def test_concentracao_na_base_pequena(base):
    valor = concentracao(base)

    assert valor.titulos == 3
    assert valor.top1 == pytest.approx(50.0)
    assert valor.top10 == pytest.approx(100.0)
    assert valor.metade == 1


def test_renovacao_conta_estreias(base):
    meses = renovacao(base)

    assert len(meses) == 1
    assert int(meses["estreias"].iloc[0]) == 3
    assert int(meses["slots"].iloc[0]) == 30


def test_bootstrap_e_deterministico_e_contem_zero():
    a = [1, 2, 3, 4, 5]
    b = [1, 2, 3, 4, 5]

    primeiro = bootstrap_diferenca_medianas(a, b, repeticoes=500)
    segundo = bootstrap_diferenca_medianas(a, b, repeticoes=500)

    assert primeiro == segundo
    assert primeiro[0] <= 0 <= primeiro[1]


def test_comparacao_exclusivo(base):
    resultado = comparacao_exclusivo(base)

    assert resultado.titulos_exclusivos == 2
    assert resultado.titulos_catalogo == 1
    assert resultado.dias_mediana_exclusivos == 2.5
    assert resultado.dias_mediana_catalogo == 1
    assert resultado.slots_exclusivos == 4


def test_por_tipo(base):
    tabela = por_tipo(base)

    assert list(tabela.index) == ["TV Show"]
    assert int(tabela.loc["TV Show", "slots"]) == 6


def test_reinados_e_trocas(base):
    reis = reinados(base)
    assert reis.loc["Ozark", "dias_no_topo"] == 2
    assert reis.loc["Ozark", "maior_reinado"] == 2
    assert trocas_no_topo(base) == 1


def test_curiosidades(base):
    bordas = curiosidades(base)

    assert bordas.titulos_de_um_dia == 1
    assert bordas.titulos_com_reentrada == 0
    assert bordas.titulos_truncados == 0
