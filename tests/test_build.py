import json
from datetime import datetime, timedelta, timezone

import numpy as np

from rio_madeira import build, sace, store

NOW = datetime(2026, 12, 24, 12, 0, tzinfo=timezone(timedelta(hours=-4)))


def hourly_history(days=100, base=800.0, amp=200.0, shift=0.0):
    end = datetime(2026, 12, 24, 12)
    out = {}
    for h in range(days * 24):
        t = end - timedelta(hours=h)
        out[t] = base + amp * np.sin((h / 24 + shift) / 9.0)
    return out


def histories():
    h = {sace.PVL: hourly_history(base=700)}
    for i, code in enumerate(list(sace.STATIONS)[1:]):
        h[code] = hourly_history(base=1000 + 100 * i, shift=2.0)
    return h


def test_compute_shape():
    out = build.compute(histories(), NOW)
    assert out["estacao"]["codigo"] == "15400000"
    assert out["situacao"]["nivel"] == "normal"
    assert len(out["previsao"]) == 7 and out["previsao"][0]["data"] == "2026-12-25"
    assert len(out["avaliacao"]["horizontes"]) == 7
    assert len(out["montante"]) == 3
    assert out["serie"]["datas"][-1].startswith("2026-12-24T12:00")
    json.dumps(out)  # serializável


def test_compute_without_upstream_still_works():
    out = build.compute({sace.PVL: hourly_history()}, NOW)
    assert out["montante"] == []
    assert len(out["previsao"]) == 7


def test_compute_flood_status():
    out = build.compute({sace.PVL: hourly_history(base=1550, amp=10)}, NOW)
    assert out["situacao"]["nivel"] == "alerta"


def test_update_history_keeps_old_data_on_failure(tmp_path, monkeypatch):
    path = tmp_path / "15400000.csv"
    store.save(path, {datetime(2026, 1, 1): 100.0})

    def boom(station, session=None):
        raise RuntimeError("fora do ar")

    monkeypatch.setattr(sace, "fetch", boom)
    monkeypatch.setattr(build.time, "sleep", lambda s: None)
    errors = build.update_history(tmp_path, offline=False)
    assert set(errors) == set(sace.STATIONS)
    assert store.load(path) == {datetime(2026, 1, 1): 100.0}


def test_update_history_merges(tmp_path, monkeypatch):
    path = tmp_path / "15400000.csv"
    store.save(path, {datetime(2026, 1, 1, 9): 90.0})
    monkeypatch.setattr(sace, "fetch", lambda st, session=None: [(datetime(2026, 1, 1, 10, 15), 100.0)])
    monkeypatch.setattr(build.time, "sleep", lambda s: None)
    assert build.update_history(tmp_path, offline=False) == {}
    assert store.load(path) == {datetime(2026, 1, 1, 9): 90.0, datetime(2026, 1, 1, 10): 100.0}
