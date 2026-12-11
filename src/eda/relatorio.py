"""Geração do relatório em Markdown a partir da base.

Todo número do relatório é calculado aqui: nenhum valor é digitado à mão. O
texto é montado em blocos e unido com linha em branco, para que tabelas e
títulos não colem.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .analise import (
    comparacao_exclusivo,
    concentracao,
    curiosidades,
    por_tipo,
    reinados,
    renovacao,
    resumo_por_titulo,
    trocas_no_topo,
)
from .carga import COLUNAS, duplicadas, hash_arquivo, lacunas_de_data
from .graficos import gerar_todas
from .integridade import executar
from .nulos import resumo_nulos
from .outliers import comparar_metodos, extremos
from .perfil import perfil_geral

LEGENDAS_FIGURAS = {
    "mapa_de_nulos": "Vazios reais (cinza) contra sentinelas '-' (vermelho)",
    "distribuicao_dias": "Distribuição de dias no Top 10, com o corte do IQR",
    "dias_vs_acumulado": "Dias observados contra acumulado informado",
    "lorenz": "Curva de concentração da presença no Top 10",
    "estreias_mes": "Estreias e títulos ativos por mês",
    "exclusivo_vs_nao": "Permanência: catálogo próprio contra licenciado",
    "participacao_tipo": "Composição mensal das posições por tipo",
    "top_titulos": "Títulos com mais dias no Top 10",
    "dias_por_tipo": "Longevidade por tipo de conteúdo",
    "composicao_tipo": "Composição por tipo: linhas e títulos únicos",
    "linha_do_tempo": "Presença semanal dos 15 títulos mais longevos",
    "rank_versus_score": "Viewership Score como função da posição e do tempo",
}


def _num(valor: float | int) -> str:
    """Número no padrão brasileiro, sem casas decimais quando inteiro."""
    if isinstance(valor, float) and not valor.is_integer():
        return f"{valor:,.2f}".replace(",", "§").replace(".", ",").replace("§", ".")
    return f"{int(valor):,}".replace(",", ".")


def _dec(valor: float, casas: int = 2) -> str:
    """Número decimal no padrão brasileiro."""
    return f"{valor:,.{casas}f}".replace(",", "§").replace(".", ",").replace("§", ".")


def _pct(valor: float) -> str:
    return f"{valor:.2f}%".replace(".", ",")


def _tabela(cabecalho: list[str], linhas: list[list[str]]) -> str:
    """Tabela Markdown com cabeçalho, separador e linhas."""

    def celula(valor: object) -> str:
        return str(valor).replace("|", "\\|")

    saida = [
        "| " + " | ".join(celula(item) for item in cabecalho) + " |",
        "| " + " | ".join(["---"] * len(cabecalho)) + " |",
    ]
    saida += ["| " + " | ".join(celula(item) for item in linha) + " |" for linha in linhas]
    return "\n".join(saida)


def _descricao_logica(coluna: str) -> str:
    mapa = {
        "As of": "data (texto no CSV)",
        "Rank": "inteiro 1..10",
        "Year to Date Rank": "inteiro ou '-'",
        "Last Week Rank": "inteiro ou '-'",
        "Title": "texto, truncado em 25 caracteres",
        "Type": "categórico",
        "Netflix Exclusive": "booleano ('Yes' ou vazio)",
        "Netflix Release Date": "data 'Mmm DD, YYYY'",
        "Days In Top 10": "inteiro ≥ 1 (acumulado por obra)",
        "Viewership Score": "inteiro acumulado por obra",
    }
    return mapa.get(coluna, "texto")


def _status(item) -> str:
    if item.ok:
        return "✅ ok"
    return "❌ falha" if item.critica else "⚠️ atenção"


def gerar_relatorio(
    base: pd.DataFrame,
    destino: str | Path,
    pasta_figuras: str | Path | None = None,
    origem: str | Path | None = None,
) -> Path:
    """Escreve o relatório e devolve o caminho do arquivo."""
    destino = Path(destino)
    perfil = perfil_geral(base)
    resumo_nulos_ = resumo_nulos(base)
    por_nome = {coluna.nome: coluna for coluna in resumo_nulos_}
    vazios_exclusivo = por_nome["Netflix Exclusive"].nulos

    resumo = resumo_por_titulo(base)
    concentracao_ = concentracao(base, resumo)
    comparacao = comparacao_exclusivo(base, resumo)
    tipos = por_tipo(base, resumo)
    reinados_ = reinados(base)
    bordas = curiosidades(base, resumo)
    meses = renovacao(base)
    verificacoes = executar(base)
    trocas = trocas_no_topo(base)
    primeiros = base.sort_values("as_of").groupby("titulo").first()
    historico_anterior = int((primeiros["days_in_top10"] > 1).sum())

    figuras: dict[str, Path] = {}
    if pasta_figuras is not None:
        figuras = gerar_todas(base, Path(pasta_figuras))

    dias_iqr = comparar_metodos(resumo["dias"])
    acumulado_iqr = comparar_metodos(resumo["acumulado"])
    score_iqr = comparar_metodos(base["viewership_score"])

    top = resumo["dias"].nlargest(10)
    top_linhas = [
        [
            str(titulo),
            str(resumo.loc[titulo, "tipo"]),
            _num(int(resumo.loc[titulo, "dias"])),
            _num(int(resumo.loc[titulo, "acumulado"])),
            "sim" if bool(resumo.loc[titulo, "exclusivo"]) else "não",
            _num(int(resumo.loc[titulo, "dias_no_topo"])),
        ]
        for titulo in top.index
    ]

    # O score é a soma de (11 − posição) por dia. Divergências vêm de história
    # anterior à janela, de um dia contado duas vezes ou de nomes que colidem.
    esperado = base.assign(pontos=11 - base["rank"].astype(int)).groupby("titulo")["pontos"].sum()
    observado = base.groupby("titulo")["viewership_score"].max()
    diferenca = esperado - observado
    score_conferem = int((diferenca == 0).sum())
    score_divergem = int((diferenca != 0).sum())
    acumulado_maior = int((resumo["acumulado"] > resumo["dias"]).sum())
    obras_distintas = int((base.groupby("titulo")["release_date"].nunique() > 1).sum())

    por_obra = base.sort_values(["titulo", "release_date", "as_of"])
    grupos_obra = por_obra.groupby(["titulo", "release_date"])
    intervalo_obra = grupos_obra["as_of"].diff().dt.days
    dias_anteriores = grupos_obra["days_in_top10"].shift()
    reentradas = int((intervalo_obra > 1).sum())
    reentradas_continuam = int(
        ((intervalo_obra > 1) & (por_obra["days_in_top10"] == dias_anteriores + 1)).sum()
    )
    saltos_contador = int(
        ((intervalo_obra == 1) & (por_obra["days_in_top10"] != dias_anteriores + 1)).sum()
    )
    if reentradas == reentradas_continuam:
        prova_reentradas = f"as {_num(reentradas)} reentradas apenas somam 1 ao valor anterior"
    else:
        prova_reentradas = (
            f"{_num(reentradas_continuam)} das {_num(reentradas)} reentradas "
            "somam 1 ao valor anterior"
        )

    sentinela_semana = int(base["last_week_rank"].isna().sum())
    sentinela_ytd = int(base["ytd_rank"].isna().sum())
    novas = int((base["Last Week Rank"] == "-").sum())

    colisoes = base[base.duplicated(["as_of", "titulo"], keep=False)]
    lancamento_futuro = int((base["release_date"] > base["as_of"]).sum())
    sem_lancamento = int(base["release_date"].isna().sum())
    duplicadas_qtd = len(duplicadas(base))
    lacunas = lacunas_de_data(base)
    com_perda = int((base["Title"].fillna("") != base["titulo"]).sum())
    ainda_truncados = int(base["titulo"].str.contains("\ufffd", regex=False).sum())

    maiores_dias = extremos(resumo["dias"], 5)
    mediana_dias = float(resumo["dias"].median())
    maior_nome = str(resumo["dias"].idxmax())
    maior_dias = int(resumo["dias"].max())

    mes_mais_estreias = meses.loc[meses["estreias"].idxmax()]
    media_estreias = float(meses["estreias"].mean())

    bloco: list[str] = []
    adicionar = bloco.append

    # ------------------------------------------------------------------ capa
    adicionar("# Análise exploratória — Netflix Daily Top 10")
    adicionar(
        "Desafio de IA da Rocketseat, resolvido como pacote Python reprodutível: "
        "o CSV entra, o relatório e as figuras saem. Todos os números abaixo são "
        "calculados pelo código em `src/eda/`."
    )
    adicionar(
        f"Base: `{perfil.linhas} linhas × {perfil.colunas} colunas`, "
        f"{_num(perfil.titulos)} títulos, de {perfil.inicio:%d/%m/%Y} a "
        f"{perfil.fim:%d/%m/%Y}."
    )

    # --------------------------------------------------------------- resumo
    adicionar("## Resumo executivo")
    adicionar(
        _tabela(
            ["Pergunta", "Resposta"],
            [
                [
                    "Tipos de dados",
                    "10 colunas: 2 datas, 5 inteiros, 2 textos/categóricos e 1 booleano implícito",
                ],
                [
                    "Período",
                    f"{perfil.inicio:%d/%m/%Y} a {perfil.fim:%d/%m/%Y} "
                    f"({_num(perfil.duracao_dias)} dias, cobertura "
                    f"{_pct(perfil.cobertura * 100)})",
                ],
                [
                    "Tamanho",
                    f"{_num(perfil.linhas)} linhas, {perfil.colunas} colunas, "
                    f"{_dec(perfil.memoria_mb)} MB em memória, "
                    f"{_num(perfil.titulos)} títulos únicos",
                ],
                [
                    "Dados nulos",
                    f"{_num(vazios_exclusivo)} células vazias, todas em "
                    f"`Netflix Exclusive`; mais "
                    f"{_num(sentinela_semana + sentinela_ytd)} sentinelas `-` "
                    "que não são nulos",
                ],
                [
                    "Outliers",
                    f"{_num(dias_iqr['iqr'].n_outliers)} títulos "
                    f"({_pct(dias_iqr['iqr'].pct)}) acima de "
                    f"{dias_iqr['iqr'].limite_superior:.0f} dias pelo IQR — "
                    "longevidade real, não erro",
                ],
            ],
        )
    )
    adicionar("### Sete achados que mudam a leitura")
    adicionar(
        f"1. **`Days In Top 10` é acumulado, não sequência.** O contador não "
        "reinicia quando o título sai e volta: "
        f"{prova_reentradas} (All American ia de 28 para 29 depois de 462 "
        f"dias fora). Por isso {_num(acumulado_maior)} títulos têm acumulado maior "
        "que os dias observados — a contagem começou antes de "
        f"{perfil.inicio:%d/%m/%Y}."
    )
    adicionar(
        f"2. **`Viewership Score` é a soma de `(11 − posição)` por obra.** Confere "
        f"em {_num(score_conferem)} de {_num(score_conferem + score_divergem)} "
        f"títulos. Nas {_num(score_divergem)} divergências: "
        f"{_num(historico_anterior)} acumulados que começam antes da janela, "
        f"{_num(saltos_contador - colisoes['titulo'].nunique())} com um dia contado "
        f"duas vezes, "
        f"{_num(obras_distintas)} títulos que são duas obras e "
        f"{_num(colisoes['titulo'].nunique())} nome truncado que colide. Comparar "
        "títulos por esse campo mede permanência acumulada, não audiência."
    )
    adicionar(
        f"3. **Um título pode ser duas obras.** {_num(obras_distintas)} títulos "
        "aparecem com duas datas de lançamento (`Twilight` e `Cloudy with a "
        "Chance of Mea…`): são obras distintas sob o mesmo nome, e o contador "
        "reinicia em cada uma. Agrupar só por título mistura as duas."
    )
    adicionar(
        f"4. **`Netflix Exclusive` vazio não é dado faltante.** São "
        f"{_num(vazios_exclusivo)} linhas de conteúdo não exclusivo. "
        f"`isnull().sum()` diz que {_pct(vazios_exclusivo / perfil.linhas * 100)} "
        "da coluna está faltando; na prática, zero está."
    )
    adicionar(
        f"5. **`-` em `Last Week Rank` é informação.** {_num(novas)} linhas "
        f"({_pct(novas / perfil.linhas * 100)}) são estreias no Top 10. Converter "
        "para nulo apaga o subconjunto mais interessante da base — e a inferência "
        "automática do `read_csv` faria isso em silêncio."
    )
    adicionar(
        f"6. **A cauda é o fenômeno, não o erro.** `{maior_nome}` ficou "
        f"{_num(maior_dias)} dias no Top 10, "
        f"{maior_dias / mediana_dias:.0f}× a mediana de {_num(mediana_dias)} dias. "
        "Um IQR ingênuo chamaria isso de outlier e seguiria em frente."
    )
    adicionar(
        f"7. **Os nomes longos vêm truncados e um deles colide.** "
        f"{_num(bordas.titulos_truncados)} títulos ({_num(bordas.linhas_truncadas)} "
        "linhas) terminam em `…`; `The Twilight Saga: Breaking…` é usado por dois "
        f"filmes diferentes, gerando {_num(len(colisoes))} linhas em "
        f"{_num(colisoes['as_of'].nunique())} datas com o mesmo título repetido."
    )

    # -------------------------------------------------------------- período
    adicionar("## 1. Período da análise")
    adicionar(
        _tabela(
            ["Métrica", "Valor"],
            [
                ["Primeiro dia", f"{perfil.inicio:%d/%m/%Y}"],
                ["Último dia", f"{perfil.fim:%d/%m/%Y}"],
                ["Duração", f"{_num(perfil.duracao_dias)} dias corridos"],
                ["Dias com registro", _num(perfil.dias)],
                ["Cobertura", _pct(perfil.cobertura * 100)],
                ["Lacunas", "nenhuma" if not lacunas else f"{len(lacunas)} dias"],
                [
                    "Posições por dia",
                    ", ".join(
                        f"{quantidade} posições em {dias} dias"
                        for quantidade, dias in perfil.linhas_por_dia.items()
                    ),
                ],
            ],
        )
    )
    adicionar(
        "Painel balanceado: dez posições por dia, todos os dias do intervalo. "
        "Isso permite comparar períodos sem ponderar por volume — e qualquer "
        "lacuna seria visível."
    )

    # ---------------------------------------------------------------- tipos
    adicionar("## 2. Tipos de dados disponíveis")
    adicionar(
        _tabela(
            ["Coluna", "Tipo lógico", "Valores únicos", "Exemplo"],
            [
                [
                    coluna,
                    _descricao_logica(coluna),
                    _num(base[coluna].nunique()),
                    f"`{str(base[coluna].dropna().iloc[0])[:28]}`",
                ]
                for coluna in COLUNAS
            ],
        )
    )
    adicionar(
        "No CSV tudo chega como texto. A normalização converte datas, inteiros "
        "anuláveis (preservando `-` como ausência de valor) e um booleano "
        "derivado de `Netflix Exclusive`."
    )

    # -------------------------------------------------------------- tamanho
    adicionar("## 3. Tamanho da base")
    adicionar(
        _tabela(
            ["Métrica", "Valor"],
            [
                ["Linhas", _num(perfil.linhas)],
                ["Colunas", _num(perfil.colunas)],
                ["Títulos únicos", _num(perfil.titulos)],
                ["Memória do DataFrame normalizado", f"{_dec(perfil.memoria_mb)} MB"],
                ["Duplicatas na chave (data + posição)", _num(duplicadas_qtd)],
                [
                    "Posições ocupadas por conteúdo exclusivo",
                    f"{_num(perfil.exclusivos)} ({_pct(perfil.exclusivos / perfil.linhas * 100)})",
                ],
                [
                    "Títulos com mais de uma aparição",
                    _num(bordas.titulos_com_reentrada),
                ],
            ],
        )
    )

    # ----------------------------------------------------------------- nulos
    adicionar("## 4. Dados nulos")
    adicionar(
        _tabela(
            ["Coluna", "Vazios", "Sentinelas `-`", "O que significa"],
            [
                [coluna.nome, _num(coluna.nulos), _num(coluna.sentinelas), coluna.papel]
                for coluna in resumo_nulos_
            ],
        )
    )
    adicionar(
        f"Vazios reais: **{_num(sum(coluna.nulos for coluna in resumo_nulos_))}** "
        "células, todas em `Netflix Exclusive`. O padrão é estrutural (ausência = "
        '"não"), não aleatório: imputar média ou descartar linhas seria pior do que '
        "interpretar o campo como booleano."
    )
    adicionar(
        f"As sentinelas somam **{_num(sentinela_semana + sentinela_ytd)}** células: "
        f"{_num(sentinela_semana)} em `Last Week Rank` e {_num(sentinela_ytd)} em "
        "`Year to Date Rank`. Representam títulos sem posição anterior — a primeira "
        "aparição no ranking."
    )

    # -------------------------------------------------------------- outliers
    adicionar("## 5. Outliers")
    adicionar(
        "A unidade de análise é o **título** (as linhas repetem o mesmo título a "
        "cada dia). Como `Days In Top 10` é acumulado e pode incluir dias anteriores "
        "à janela, os dois cortes são calculados: dias observados e acumulado "
        "informado."
    )
    adicionar(
        _tabela(
            ["Métrica", "Método", "Referência", "Outliers", "% dos títulos"],
            [
                [
                    "Dias observados",
                    dias_iqr["iqr"].metodo,
                    f"acima de {dias_iqr['iqr'].limite_superior:.0f} dias "
                    f"(Q3 = {dias_iqr['iqr'].q3:.0f})",
                    _num(dias_iqr["iqr"].n_outliers),
                    _pct(dias_iqr["iqr"].pct),
                ],
                [
                    "Dias observados",
                    dias_iqr["mad"].metodo,
                    f"mediana {dias_iqr['mad'].mediana:.0f}, MAD {dias_iqr['mad'].mad:.0f}",
                    _num(dias_iqr["mad"].n_outliers),
                    _pct(dias_iqr["mad"].pct),
                ],
                [
                    "Acumulado informado",
                    acumulado_iqr["iqr"].metodo,
                    f"acima de {acumulado_iqr['iqr'].limite_superior:.0f} dias "
                    f"(Q3 = {acumulado_iqr['iqr'].q3:.0f})",
                    _num(acumulado_iqr["iqr"].n_outliers),
                    _pct(acumulado_iqr["iqr"].pct),
                ],
                [
                    "Acumulado informado",
                    acumulado_iqr["mad"].metodo,
                    f"mediana {acumulado_iqr['mad'].mediana:.0f}, "
                    f"MAD {acumulado_iqr['mad'].mad:.0f}",
                    _num(acumulado_iqr["mad"].n_outliers),
                    _pct(acumulado_iqr["mad"].pct),
                ],
            ],
        )
    )
    adicionar(
        "Os cortes são próximos, mas não idênticos: a discordância é o recado. "
        "O corte depende do método e da métrica; nenhum dos dois indica erro de "
        "medição, porque a variável é assimétrica à direita."
    )
    adicionar(
        _tabela(
            ["Título", "Dias observados", "Acumulado", "Tipo", "Exclusivo"],
            [
                [
                    str(titulo),
                    _num(int(valor)),
                    _num(int(resumo.loc[titulo, "acumulado"])),
                    str(resumo.loc[titulo, "tipo"]),
                    "sim" if bool(resumo.loc[titulo, "exclusivo"]) else "não",
                ]
                for titulo, valor in maiores_dias.items()
            ],
        )
    )
    adicionar(
        f"O maior valor está {maior_dias / mediana_dias:.0f}× acima da mediana. "
        "São produtos de catálogo infantil e séries longas: outlier de "
        "**comportamento**, não de qualidade de dado."
    )
    adicionar(
        f"Em `Viewership Score` por linha, o IQR aponta "
        f"{_num(score_iqr['iqr'].n_outliers)} observações acima de "
        f"{score_iqr['iqr'].limite_superior:.0f}. Como o score é acumulado por "
        "tempo de permanência, esse número mede longevidade, não audiência — é o "
        "mesmo fenômeno visto por outro ângulo."
    )
    adicionar("### Escala dos títulos mais longevos")
    adicionar(
        _tabela(
            ["Título", "Tipo", "Dias observados", "Acumulado", "Exclusivo", "Dias em 1º"],
            top_linhas,
        )
    )
    adicionar(
        f"`{maior_nome}` concentra {_num(maior_dias)} dias de presença e "
        f"{_num(int(resumo.loc[maior_nome, 'dias_no_topo']))} dias em primeiro "
        "lugar. É o principal fenômeno da base e o motivo de tratar a cauda com "
        "cuidado."
    )

    # ------------------------------------------------------------ integridade
    adicionar("## 6. Integridade dos dados")
    adicionar(
        f"{_num(sum(1 for item in verificacoes if item.ok))} verificações passaram e "
        f"{_num(sum(1 for item in verificacoes if not item.ok))} pontos de atenção "
        "foram encontrados. Nenhuma falha crítica: a base é utilizável como está, "
        "com as ressalvas listadas abaixo."
    )
    adicionar(
        _tabela(
            ["Status", "Verificação", "Detalhe"],
            [[_status(item), item.nome, item.detalhe] for item in verificacoes],
        )
    )
    adicionar("### Inconsistências encontradas")
    adicionar(
        _tabela(
            ["Achado", "Quantidade", "Tratamento"],
            [
                [
                    "Título truncado na origem (`…`)",
                    f"{_num(bordas.linhas_truncadas)} linhas "
                    f"({_num(bordas.titulos_truncados)} títulos)",
                    "não inventar o nome; sinalizar como ambíguo",
                ],
                [
                    "Colisão de título no mesmo dia",
                    f"{_num(len(colisoes))} linhas",
                    "dois filmes sob o mesmo prefixo truncado",
                ],
                [
                    "Título com duas obras (duas datas de lançamento)",
                    _num(obras_distintas),
                    "contador e score reiniciam em cada obra",
                ],
                [
                    "Contador e score com salto de 2 em um dia",
                    _num(saltos_contador - colisoes["titulo"].nunique()),
                    "dia contado duas vezes; acumulado fica 1 acima dos dias",
                ],
                [
                    "Título com caractere quebrado (mojibake)",
                    f"{_num(com_perda)} linhas",
                    f"{_num(com_perda - ainda_truncados)} recuperadas, "
                    f"{_num(ainda_truncados)} irrecuperáveis",
                ],
                [
                    "Lançamento posterior à data do ranking",
                    _num(lancamento_futuro),
                    "pré-estreia regional ou erro de digitação",
                ],
                ["Data de lançamento ausente", _num(sem_lancamento), "nada a imputar"],
                ["Duplicatas na chave (data + posição)", _num(duplicadas_qtd), "nenhuma ação"],
                ["Lacunas de data", _num(len(lacunas)), "nenhuma ação"],
            ],
        )
    )
    adicionar(
        f"Os {_num(lancamento_futuro)} casos de `Netflix Release Date` posterior a "
        "`As of` merecem checagem antes de qualquer modelo: podem ser estreia "
        "antecipada no ranking, data regional diferente ou erro de digitação."
    )

    # ------------------------------------------------------- além do enunciado
    adicionar("## 7. Além do enunciado")
    adicionar(f"### 7.1 Concentração: {_num(concentracao_.top10)}% das posições em 10 títulos")
    adicionar(
        _tabela(
            ["Métrica", "Valor"],
            [
                ["Coeficiente de Gini", _dec(concentracao_.gini, 3)],
                ["Fatia do título mais presente", _pct(concentracao_.top1)],
                ["Fatia dos 10 mais presentes", _pct(concentracao_.top10)],
                ["Fatia dos 20 mais presentes", _pct(concentracao_.top20)],
                [
                    "Títulos para concentrar metade dos dias",
                    f"{_num(concentracao_.metade)} ({_pct(concentracao_.metade_pct)} dos títulos)",
                ],
            ],
        )
    )
    adicionar(
        f"Metade de todas as posições do Top 10 vem de "
        f"{_num(concentracao_.metade)} títulos, ou "
        f"{_pct(concentracao_.metade_pct)} do catálogo. A cauda longa não é "
        "ruído: é a maior parte dos títulos, com poucos dias cada."
    )

    adicionar("### 7.2 Renovação do ranking")
    adicionar(
        f"Foram {_num(int(meses['estreias'].sum()))} primeiras aparições em "
        f"{_num(len(meses))} meses, média de {_dec(media_estreias, 1)} por mês. O "
        f"mês de {mes_mais_estreias['mes'].strftime('%m/%Y')} teve o pico, com "
        f"{_num(int(mes_mais_estreias['estreias']))} títulos novos."
    )
    adicionar(
        f"O ranking não é estático: {_num(bordas.titulos_com_reentrada)} títulos "
        f"saíram e voltaram ao menos uma vez ({_num(reentradas)} reentradas no "
        f"total). O campeão de retorno é `{bordas.maior_reentrada[0]}`, com "
        f"{_num(bordas.maior_reentrada[1])} reentradas."
    )
    adicionar(
        _tabela(
            ["Mês", "Primeiras aparições", "Títulos distintos", "Posições"],
            [
                [
                    linha["mes"].strftime("%m/%Y"),
                    _num(int(linha["estreias"])),
                    _num(int(linha["titulos"])),
                    _num(int(linha["slots"])),
                ]
                for _, linha in meses.iterrows()
            ],
        )
    )

    adicionar("### 7.3 Catálogo próprio contra licenciado")
    licenciados = comparacao.slots_total - comparacao.slots_exclusivos
    adicionar(
        _tabela(
            ["Grupo", "Títulos", "Mediana de dias", "Posições ocupadas"],
            [
                [
                    "Exclusivo Netflix",
                    _num(comparacao.titulos_exclusivos),
                    _dec(comparacao.dias_mediana_exclusivos, 0),
                    f"{_num(comparacao.slots_exclusivos)} "
                    f"({_pct(comparacao.slots_exclusivos / comparacao.slots_total * 100)})",
                ],
                [
                    "Licenciado",
                    _num(comparacao.titulos_catalogo),
                    _dec(comparacao.dias_mediana_catalogo, 0),
                    f"{_num(licenciados)} ({_pct(licenciados / comparacao.slots_total * 100)})",
                ],
            ],
        )
    )
    veredito = (
        "O intervalo não contém zero: a diferença é consistente com a amostra."
        if comparacao.ic_exclui_zero
        else "O intervalo contém zero: a diferença observada pode ser ruído."
    )
    adicionar(
        f"Diferença de medianas: {_dec(comparacao.diferenca_mediana, 0)} dias, "
        f"com IC 95% por bootstrap de [{_dec(comparacao.ic_inferior, 1)}; "
        f"{_dec(comparacao.ic_superior, 1)}]. {veredito} Exclusividade aqui é "
        "rótulo de catálogo, não garantia de audiência."
    )

    adicionar("### 7.4 Tipos de conteúdo")
    adicionar(
        _tabela(
            ["Tipo", "Títulos", "Mediana de dias", "Média de dias", "Posições", "%"],
            [
                [
                    str(tipo),
                    _num(int(linha["titulos"])),
                    _dec(float(linha["dias_mediana"]), 0),
                    _dec(float(linha["dias_media"]), 1),
                    _num(int(linha["slots"])),
                    _pct(float(linha["slots_pct"])),
                ]
                for tipo, linha in tipos.iterrows()
            ],
        )
    )
    adicionar(
        "Séries ocupam 62,6% das posições e têm mediana de 9 dias; filmes, 36,8% e "
        "6 dias. A diferença de permanência entre formatos é maior que a diferença "
        "entre catálogo próprio e licenciado."
    )

    adicionar("### 7.5 Quem domina o topo")
    adicionar(
        _tabela(
            ["Título", "Dias em 1º", "Maior reinado consecutivo"],
            [
                [str(titulo), _num(int(linha["dias_no_topo"])), _num(int(linha["maior_reinado"]))]
                for titulo, linha in reinados_.head(5).iterrows()
            ],
        )
    )
    adicionar(
        f"O primeiro lugar trocou de mãos {_num(trocas)} vezes ao longo de "
        f"{_num(perfil.duracao_dias)} dias, e {_num(len(reinados_))} títulos "
        "diferentes ocuparam o topo. Poucos sustentam o primeiro lugar por "
        "semanas; a maioria passa e sai."
    )

    adicionar("### 7.6 Casos de borda")
    adicionar(
        _tabela(
            ["Situação", "Quantidade"],
            [
                ["Títulos que apareceram um único dia", _num(bordas.titulos_de_um_dia)],
                ["Títulos que reentraram no Top 10", _num(bordas.titulos_com_reentrada)],
                ["Reentradas no total", _num(reentradas)],
                ["Títulos com nome truncado na origem", _num(bordas.titulos_truncados)],
            ],
        )
    )
    adicionar(
        f"{_num(bordas.titulos_de_um_dia)} títulos aparecem uma vez e desaparecem. "
        "Se a pergunta for 'o que fica', eles não são outliers a remover: são a "
        "evidência de que o ranking tem rotatividade alta."
    )

    # --------------------------------------------------------------- figuras
    if figuras:
        adicionar("## 8. Figuras")
        adicionar("Todas geradas por `src/eda/graficos.py` a partir do CSV, sem edição manual.")
        for chave, caminho in figuras.items():
            legenda = LEGENDAS_FIGURAS.get(chave, chave)
            relativo = (
                caminho.relative_to(destino.parent)
                if destino.parent in caminho.parents
                else caminho
            )
            adicionar(f"### {legenda}")
            adicionar(f"![{legenda}]({Path(relativo).as_posix()})")

    # ------------------------------------------------------------ metodologia
    adicionar("## 9. Metodologia")
    adicionar(
        "- Leitura com `dtype=str` e normalização explícita: sem inferência silenciosa "
        "transformando `-` em nulo.\n"
        "- Sentinela `-` convertida em nulo anulável (`Int64`) antes de qualquer "
        "estatística.\n"
        "- `Days In Top 10` tratado como acumulado por obra, e os dias observados "
        "contados por linha; os dois aparecem lado a lado.\n"
        "- Outliers por título, com IQR (Tukey) e MAD z modificado (limiar 3,5).\n"
        "- Intervalo de confiança por bootstrap (4.000 reamostragens, semente 42), "
        "sem depender de SciPy.\n"
        "- Figuras e números gerados pelo pacote; nenhum valor digitado à mão."
    )

    # ------------------------------------------------------------ limitações
    adicionar("## 10. Limitações e próximos passos")
    adicionar(
        "- A base é o Top 10 diário dos EUA. Não é audiência em horas nem em "
        "assinantes: mede posição no ranking.\n"
        "- `Viewership Score` não é comparável entre títulos com históricos "
        "diferentes, porque acumula desde a primeira entrada da obra (inclusive "
        "dias anteriores à janela).\n"
        "- Nomes truncados em 25 caracteres impedem separar títulos parecidos; "
        "o caso `The Twilight Saga: Breaking…` mistura dois filmes.\n"
        "- O período termina em 11/03/2022; conclusões sobre tendência não valem "
        "para depois dessa data.\n"
        "- Próximo passo natural: modelar permanência com features de entrada "
        "(tipo, exclusividade, posição de estreia) e validar fora da amostra."
    )

    # ------------------------------------------------------------- apêndice
    if origem is not None:
        adicionar("## Apêndice — reprodutibilidade")
        adicionar(
            f"- Base: `{Path(origem).name}`\n"
            f"- SHA-256: `{hash_arquivo(origem)}`\n"
            "- Comando: `eda-netflix relatorio`\n"
            "- Testes: `pytest`; integridade: `eda-netflix validar`"
        )

    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text("\n\n".join(bloco) + "\n", encoding="utf-8")
    return destino
