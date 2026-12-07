import pandas as pd
import pytest

COLUNAS_BRUTO = [
    "As of",
    "Rank",
    "Year to Date Rank",
    "Last Week Rank",
    "Title",
    "Type",
    "Netflix Exclusive",
    "Netflix Release Date",
    "Days In Top 10",
    "Viewership Score",
]


@pytest.fixture
def bruto() -> pd.DataFrame:
    """Base mínima no formato do CSV original, incluindo sentinelas."""
    return pd.DataFrame(
        [
            ["2020-04-01", "1", "1", "1", "Ozark", "TV Show", "Yes", "Jul 21, 2017", "5", "45"],
            ["2020-04-01", "2", "2", "-", "Tiger King", "TV Show", None, "Mar 20, 2020", "2", "18"],
            ["2020-04-02", "1", "1", "1", "Ozark", "TV Show", "Yes", "Jul 21, 2017", "6", "55"],
            [
                "2020-04-02",
                "2",
                "2",
                "2",
                "Tiger King",
                "TV Show",
                "Yes",
                "Mar 20, 2020",
                "3",
                "26",
            ],
            [
                "2020-04-03",
                "1",
                "1",
                "1",
                "Cocomelon",
                "TV Show",
                None,
                "Jun 01, 2020",
                "428",
                "4280",
            ],
            ["2020-04-03", "2", "2", "1", "Ozark", "TV Show", "Yes", "Jul 21, 2017", "7", "64"],
        ],
        columns=COLUNAS_BRUTO,
    )


@pytest.fixture
def csv_bruto(bruto, tmp_path):
    caminho = tmp_path / "netflix.csv"
    bruto.to_csv(caminho, index=False)
    return caminho
