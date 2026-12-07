import pandas as pd

from eda.carga import normalizar, reparar_mojibake


class TestReparoDeTexto:
    def test_desfaz_dupla_codificacao(self):
        # bytes UTF-8 de "’" lidos como latin-1
        assert reparar_mojibake("The Queen\u00e2\u0080\u0099s Gambit") == "The Queen\u2019s Gambit"

    def test_preserva_texto_legitimo(self):
        assert reparar_mojibake("Ação normal") == "Ação normal"
        assert reparar_mojibake("Concert/Perf…") == "Concert/Perf…"

    def test_texto_vazio(self):
        assert reparar_mojibake("") == ""


def test_normalizar_repara_titulo_e_tipo(bruto):
    bruto.loc[0, "Title"] = "The Queen\u00e2\u0080\u0099s Gambit"
    bruto.loc[0, "Type"] = "Concert/Perf\u00e2\u0080\u0099"

    base = normalizar(bruto)

    assert base.loc[0, "titulo"] == "The Queen\u2019s Gambit"
    assert base.loc[0, "tipo"] == "Concert/Perf\u2019"


def test_normalizar_preserva_coluna_original(bruto):
    bruto.loc[0, "Title"] = "The Queen\u00e2\u0080\u0099s Gambit"
    base = normalizar(bruto)

    assert base.loc[0, "Title"] == "The Queen\u00e2\u0080\u0099s Gambit"
    assert pd.notna(base.loc[0, "titulo"])
