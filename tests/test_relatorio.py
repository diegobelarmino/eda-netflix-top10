from eda.carga import carregar, hash_arquivo
from eda.cli import main
from eda.relatorio import gerar_relatorio


def test_relatorio_tem_as_cinco_respostas(csv_bruto, tmp_path):
    base = carregar(csv_bruto)
    destino = gerar_relatorio(base, tmp_path / "relatorio.md")

    texto = destino.read_text(encoding="utf-8")
    for secao in (
        "Resumo executivo",
        "Período da análise",
        "Tipos de dados disponíveis",
        "Tamanho da base",
        "Dados nulos",
        "Outliers",
        "Integridade dos dados",
        "Além do enunciado",
        "Metodologia",
        "Limitações",
    ):
        assert secao in texto


def test_relatorio_cita_os_numeros_da_base(csv_bruto, tmp_path):
    base = carregar(csv_bruto)
    destino = gerar_relatorio(base, tmp_path / "relatorio.md")
    texto = destino.read_text(encoding="utf-8")

    assert "6 linhas" in texto
    assert "01/04/2020" in texto
    assert "03/04/2020" in texto


def test_relatorio_gera_figuras(csv_bruto, tmp_path):
    base = carregar(csv_bruto)
    pasta = tmp_path / "figuras"
    destino = gerar_relatorio(base, tmp_path / "relatorio.md", pasta)

    pngs = sorted(p.name for p in pasta.glob("*.png"))
    assert len(pngs) == 12
    assert "top_titulos.png" in pngs
    assert "lorenz.png" in pngs
    assert "dias_vs_acumulado.png" in pngs

    texto = destino.read_text(encoding="utf-8")
    assert "figuras/top_titulos.png" in texto


def test_sem_figuras_nao_cria_pasta(csv_bruto, tmp_path):
    base = carregar(csv_bruto)
    pasta = tmp_path / "figuras"
    gerar_relatorio(base, tmp_path / "relatorio.md")

    assert not pasta.exists()


def test_relatorio_e_deterministico(csv_bruto, tmp_path):
    base = carregar(csv_bruto)
    primeiro = gerar_relatorio(base, tmp_path / "a.md").read_text(encoding="utf-8")
    segundo = gerar_relatorio(carregar(csv_bruto), tmp_path / "b.md").read_text(encoding="utf-8")

    assert primeiro == segundo


def test_relatorio_registra_hash_da_base(csv_bruto, tmp_path):
    base = carregar(csv_bruto)
    destino = gerar_relatorio(base, tmp_path / "relatorio.md", origem=csv_bruto)
    texto = destino.read_text(encoding="utf-8")

    assert hash_arquivo(csv_bruto) in texto
    assert "SHA-256" in texto


def test_cli_resumo(csv_bruto, capsys):
    codigo = main(["resumo", "--dados", str(csv_bruto)])
    saida = capsys.readouterr().out

    assert codigo == 0
    assert "linhas:        6" in saida
    assert "outliers IQR" in saida
    assert "gini:" in saida


def test_cli_arquivo_invalido(tmp_path, capsys):
    codigo = main(["resumo", "--dados", str(tmp_path / "nada.csv")])

    assert codigo == 2
    assert "erro:" in capsys.readouterr().err
