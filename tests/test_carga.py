import pandas as pd
import pytest

from eda.carga import ErroDeBase, carregar, duplicadas, lacunas_de_data, validar


class TestCarregar:
    def test_le_e_normaliza_tipos(self, csv_bruto):
        base = carregar(csv_bruto)

        assert pd.api.types.is_datetime64_any_dtype(base["as_of"])
        assert str(base["rank"].dtype) == "Int64"
        assert base["exclusivo"].dtype == bool
        assert pd.api.types.is_datetime64_any_dtype(base["release_date"])

    def test_sentinela_vira_nulo(self, csv_bruto):
        base = carregar(csv_bruto)
        linha = base[base["titulo"] == "Tiger King"].iloc[0]

        assert pd.isna(linha["last_week_rank"])
        assert linha["last_week_rank"] is not None
        assert base["last_week_rank"].notna().sum() == 5

    def test_exclusivo_vazio_e_falso(self, csv_bruto):
        base = carregar(csv_bruto)
        tiger = base[base["titulo"] == "Tiger King"].iloc[0]

        assert bool(tiger["exclusivo"]) is False
        assert base["exclusivo"].sum() == 4

    def test_data_de_lancamento_com_formato_ingles(self, csv_bruto):
        base = carregar(csv_bruto)
        ozark = base[base["titulo"] == "Ozark"].iloc[0]

        assert ozark["release_date"] == pd.Timestamp("2017-07-21")

    def test_arquivo_inexistente(self, tmp_path):
        with pytest.raises(ErroDeBase, match="não encontrado"):
            carregar(tmp_path / "nao_existe.csv")


class TestValidar:
    def test_rank_fora_do_intervalo(self, bruto):
        bruto.loc[0, "Rank"] = "11"
        with pytest.raises(ErroDeBase, match="Rank fora"):
            validar(bruto)

    def test_rank_nao_numerico(self, bruto):
        bruto.loc[0, "Rank"] = "top"
        with pytest.raises(ErroDeBase, match="não numérico"):
            validar(bruto)

    def test_coluna_ausente(self, bruto):
        with pytest.raises(ErroDeBase, match="Colunas ausentes"):
            validar(bruto.drop(columns=["Type"]))

    def test_data_invalida(self, bruto):
        bruto.loc[0, "As of"] = "ontem"
        with pytest.raises(ErroDeBase, match="Data 'As of' inválida"):
            validar(bruto)


class TestQualidadeEstrutural:
    def test_sem_duplicatas_na_chave(self, csv_bruto):
        assert duplicadas(carregar(csv_bruto)).empty

    def test_lacuna_de_data_detectada(self, bruto, tmp_path):
        bruto = bruto.drop(index=[2, 3])  # remove o dia 2020-04-02
        caminho = tmp_path / "com_lacuna.csv"
        bruto.to_csv(caminho, index=False)

        lacunas = lacunas_de_data(carregar(caminho))
        assert [str(dia.date()) for dia in lacunas] == ["2020-04-02"]
