from eda.carga import carregar
from eda.nulos import colunas_com_lacuna, resumo_nulos, total_nulos_reais


def test_nulos_reais_apenas_em_exclusivo(csv_bruto):
    base = carregar(csv_bruto)

    assert total_nulos_reais(base) == 2
    assert colunas_com_lacuna(base) == {"Netflix Exclusive": 2}


def test_exclusivo_nao_e_lacuna_e_sim_booleano(csv_bruto):
    resumo = {coluna.nome: coluna for coluna in resumo_nulos(carregar(csv_bruto))}
    exclusivo = resumo["Netflix Exclusive"]

    assert exclusivo.nulos == 2
    assert "booleano" in exclusivo.papel


def test_sentinela_contada_separadamente(csv_bruto):
    resumo = {coluna.nome: coluna for coluna in resumo_nulos(carregar(csv_bruto))}

    assert resumo["Last Week Rank"].sentinelas == 1
    assert resumo["Last Week Rank"].nulos == 0
    assert resumo["Year to Date Rank"].sentinelas == 0


def test_colunas_obrigatorias_sem_lacuna(csv_bruto):
    resumo = {coluna.nome: coluna for coluna in resumo_nulos(carregar(csv_bruto))}

    for coluna in ("As of", "Rank", "Title", "Type", "Days In Top 10", "Viewership Score"):
        assert resumo[coluna].nulos == 0
        assert resumo[coluna].sentinelas == 0
