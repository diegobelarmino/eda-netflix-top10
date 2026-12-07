import pandas as pd
import pytest

from eda.outliers import (
    amplitude_robusta,
    comparar_metodos,
    extremos,
    iqr,
    mad_z,
)


def test_iqr_sem_outlier_em_serie_uniforme():
    resultado = iqr(pd.Series(range(1, 11)))

    assert resultado.q1 == 3.25
    assert resultado.q3 == 7.75
    assert resultado.iqr == 4.5
    assert resultado.limite_superior == 14.5
    assert resultado.n_outliers == 0


def test_iqr_detecta_extremo():
    resultado = iqr(pd.Series([1, 2, 3, 4, 5, 100]))

    assert resultado.n_outliers == 1
    assert resultado.pct == pytest.approx(16.67, abs=0.01)


def test_iqr_ignora_nulos_e_texto():
    resultado = iqr(pd.Series([1, 2, 3, 4, 100, None, "x"]))

    assert resultado.n == 5
    assert resultado.n_outliers == 1


def test_mad_serie_constante_nao_marca_nada():
    resultado = mad_z(pd.Series([5, 5, 5, 5]))

    assert resultado.mad == 0
    assert resultado.n_outliers == 0


def test_mad_serie_quase_constante_marca_desvio():
    resultado = mad_z(pd.Series([5, 5, 5, 5, 9]))

    assert resultado.n_outliers == 1


def test_mad_detecta_cauda_longa():
    resultado = mad_z(pd.Series([1, 1, 2, 2, 3, 3, 4, 100]))

    assert resultado.n_outliers >= 1
    assert resultado.limiar == 3.5


def test_serie_vazia_falha():
    with pytest.raises(ValueError):
        iqr(pd.Series([], dtype=float))
    with pytest.raises(ValueError):
        mad_z(pd.Series([], dtype=float))


def test_comparar_metodos_devolve_os_dois():
    resultado = comparar_metodos(pd.Series([1, 2, 3, 4, 100]))

    assert set(resultado) == {"iqr", "mad"}
    assert resultado["iqr"].metodo.startswith("IQR")
    assert resultado["mad"].metodo.startswith("MAD")


def test_extremos_traz_os_maiores():
    assert list(extremos(pd.Series([3, 90, 7, 42]), 2)) == [90, 42]


def test_amplitude_robusta():
    assert amplitude_robusta(pd.Series([1, 2, 3, 4, 100])) == pytest.approx(33.3, abs=0.1)
