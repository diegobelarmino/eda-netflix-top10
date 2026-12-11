import pandas as pd

from eda.carga import normalizar
from eda.cli import main
from eda.integridade import criticas_ok, executar


def _normalizada(base_valida: pd.DataFrame) -> pd.DataFrame:
    """Normaliza direto pelo DataFrame, sem passar pelo CSV."""
    return normalizar(base_valida.copy())


def _por_nome(base: pd.DataFrame) -> dict:
    return {item.nome: item for item in executar(base)}


def test_base_completa_passa_em_tudo(base_valida):
    verificacoes = executar(_normalizada(base_valida))
    falhas = [item.detalhe for item in verificacoes if not item.ok]

    assert not falhas, falhas
    assert criticas_ok(verificacoes)


def test_dez_posicoes_por_dia_e_critico(base_valida):
    base = _normalizada(base_valida.iloc[:-1])

    verificacoes = _por_nome(base)

    assert verificacoes["Dez posições por dia"].ok is False
    assert criticas_ok(list(verificacoes.values())) is False


def test_chave_repetida_e_critica(base_valida):
    base = _normalizada(pd.concat([base_valida, base_valida.iloc[[0]]], ignore_index=True))

    verificacoes = _por_nome(base)

    assert verificacoes["Chave (data, posição) única"].ok is False


def test_salto_no_contador_e_atencao(base_valida):
    alterada = base_valida.copy()
    alterada.loc[alterada["Days In Top 10"] == "2", "Days In Top 10"] = "4"
    base = _normalizada(alterada)

    verificacoes = _por_nome(base)

    assert verificacoes["Contador de dias coerente"].ok is False
    assert verificacoes["Contador de dias coerente"].critica is False
    assert criticas_ok(list(verificacoes.values())) is True


def test_score_fora_da_regra_e_atencao(base_valida):
    alterada = base_valida.copy()
    alterada.loc[alterada["Viewership Score"] == "20", "Viewership Score"] = "99"
    base = _normalizada(alterada)

    verificacoes = _por_nome(base)

    assert verificacoes["`Viewership Score` = Σ (11 − posição)"].ok is False
    assert criticas_ok(list(verificacoes.values())) is True


def test_sem_coluna_e_critico(base_valida):
    base = _normalizada(base_valida).drop(columns=["Type"])

    verificacoes = _por_nome(base)

    assert verificacoes["Colunas obrigatórias"].ok is False


def test_mojibake_residual_e_critico(base_valida):
    alterada = base_valida.copy()
    alterada.loc[alterada.index[0], "Title"] = "Título \ufffd"
    base = _normalizada(alterada)

    assert _por_nome(base)["Nenhum caractere quebrado"].ok is False


def test_lancamento_futuro_e_atencao(base_valida):
    alterada = base_valida.copy()
    alterada.loc[alterada.index[0], "Netflix Release Date"] = "Dec 31, 2022"
    base = _normalizada(alterada)

    item = _por_nome(base)["Lançamento não posterior ao ranking"]

    assert item.ok is False
    assert item.critica is False


def test_cli_validar_ok(csv_valido, capsys):
    codigo = main(["validar", "--dados", str(csv_valido)])
    saida = capsys.readouterr().out

    assert codigo == 0
    assert "críticas: 11/11" in saida
    assert "atenção" not in saida.lower()


def test_cli_validar_falha(base_valida, tmp_path, capsys):
    caminho = tmp_path / "quebrado.csv"
    pd.concat([base_valida, base_valida.iloc[[0]]], ignore_index=True).to_csv(caminho, index=False)

    codigo = main(["validar", "--dados", str(caminho)])

    assert codigo == 1
    assert "erro:" in capsys.readouterr().err
