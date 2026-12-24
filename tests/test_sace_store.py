from datetime import datetime
from pathlib import Path

import pytest

from rio_madeira import sace, store

FIX = Path(__file__).parent / "fixtures"


def test_parse_csv_real_sample():
    rows = sace.parse_csv((FIX / "sace_pvl_sample.csv").read_text())
    assert rows[0] == (datetime(2026, 8, 23, 21, 15), 425.0)
    assert rows == sorted(rows)
    assert rows[-1][0] == datetime(2026, 12, 24, 12, 15)
    assert rows[-1][1] == pytest.approx(790.1)


def test_parse_csv_rejects_html_page():
    with pytest.raises(sace.ParseError):
        sace.parse_csv((FIX / "sace_html_error.html").read_text())


def test_parse_csv_skips_bad_lines_and_duplicates():
    text = "data_hora_medicao;indice\n2026-01-01 00:00:00;100\nlixo\n2026-01-01 00:00:00;101\n2026-01-01 00:15:00;\n"
    assert sace.parse_csv(text) == [(datetime(2026, 1, 1), 101.0)]


def test_parse_csv_empty_after_header():
    with pytest.raises(sace.ParseError):
        sace.parse_csv("data_hora_medicao;indice\n")


def test_hourly_means_and_merge_prefers_new():
    rows = [
        (datetime(2026, 1, 1, 10, 0), 100.0),
        (datetime(2026, 1, 1, 10, 45), 102.0),
        (datetime(2026, 1, 1, 11, 0), 110.0),
    ]
    h = store.hourly_means(rows)
    assert h == {datetime(2026, 1, 1, 10): 101.0, datetime(2026, 1, 1, 11): 110.0}
    merged = store.merge({datetime(2026, 1, 1, 9): 90.0, datetime(2026, 1, 1, 11): 1.0}, h)
    assert merged[datetime(2026, 1, 1, 9)] == 90.0
    assert merged[datetime(2026, 1, 1, 11)] == 110.0


def test_store_roundtrip(tmp_path):
    h = {datetime(2026, 1, 1, 11): 110.5, datetime(2026, 1, 1, 10): 101.0}
    p = tmp_path / "sub" / "x.csv"
    store.save(p, h)
    assert store.load(p) == h
    assert store.load(tmp_path / "nao_existe.csv") == {}
