from eda.carga import carregar
from eda.perfil import perfil_geral


def test_perfil_basico(csv_bruto):
    perfil = perfil_geral(carregar(csv_bruto))

    assert perfil.linhas == 6
    assert perfil.colunas == 10
    assert perfil.titulos == 3
    assert perfil.dias == 3
    assert perfil.duracao_dias == 3
    assert perfil.cobertura == 1.0
    assert perfil.completo is False  # 2 posições por dia, não 10


def test_periodo(csv_bruto):
    perfil = perfil_geral(carregar(csv_bruto))

    assert str(perfil.inicio.date()) == "2020-04-01"
    assert str(perfil.fim.date()) == "2020-04-03"


def test_memoria_e_composicao(csv_bruto):
    perfil = perfil_geral(carregar(csv_bruto))

    assert perfil.memoria_mb >= 0
    assert perfil.por_tipo == {"TV Show": 6}
    assert perfil.exclusivos == 4
