import pytest

from rio_madeira import status


@pytest.mark.parametrize(
    ("cota", "nivel"),
    [
        (25, "normal"),
        (1399.9, "normal"),
        (1400, "atencao"),
        (1499, "atencao"),
        (1500, "alerta"),
        (1974, "alerta"),
    ],
)
def test_classify_boundaries(cota, nivel):
    assert status.classify(cota)["nivel"] == nivel


def test_classify_flood_text():
    assert "inundação" in status.classify(1700)["texto"]
    assert "inundação" not in status.classify(1500)["texto"]


def test_trend():
    assert status.trend(25) == "subindo"
    assert status.trend(-25) == "descendo"
    assert status.trend(3) == "estável"


def test_references_have_sources():
    assert all(r["fonte"].startswith("https://") for r in status.REFERENCES)
    assert {r["id"] for r in status.REFERENCES} == {"min2024", "min2023", "cheia2014"}
