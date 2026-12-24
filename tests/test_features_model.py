from datetime import datetime, timedelta

import numpy as np

from rio_madeira import features, model

T0 = datetime(2026, 1, 1)


def synthetic(n=120, lag=2, seed=0):
    """Montante sobe e desce; Porto Velho repete a montante com `lag` dias de atraso."""
    rng = np.random.default_rng(seed)
    up = 800 + 300 * np.sin(np.arange(n) / 9.0) + rng.normal(0, 2, n)
    pvl = np.concatenate([np.full(lag, up[0]), up[:-lag]]) - 150
    dates = [T0 + timedelta(days=i) for i in range(n)]
    return pvl, [up], dates


def test_fill_gaps_interpolates_short_and_keeps_long():
    a = np.array([1.0, np.nan, 3.0, np.nan, np.nan, np.nan, np.nan, np.nan, 9.0])
    out = features.fill_gaps(a, max_gap=3)
    assert out[1] == 2.0
    assert np.isnan(out[3:8]).all()


def test_fill_gaps_trailing_repeat():
    out = features.fill_gaps(np.array([5.0, np.nan, np.nan]), max_gap=3)
    assert out.tolist() == [5.0, 5.0, 5.0]


def test_daily_grid_is_anchored_on_last_hour():
    anchor = datetime(2026, 3, 10, 14)
    hourly = {anchor - timedelta(days=k): 100.0 + k for k in range(5)}
    dates, vals = features.daily_grid(hourly, anchor)
    assert dates[-1] == anchor
    assert len(dates) == 5
    assert vals[-1] == 100.0 and vals[0] == 104.0


def test_build_xy_target_and_shapes():
    pvl, ups, dates = synthetic()
    x, y, idx = features.build_xy(pvl, ups, dates, horizon=3, seasonal=False)
    assert x.shape == (len(idx), 4 + 3)
    assert y[0] == pvl[idx[0] + 3] - pvl[idx[0]]
    assert idx[0] == features.MIN_LAG and idx[-1] == len(pvl) - 1 - 3


def test_features_do_not_see_the_future():
    pvl, ups, dates = synthetic()
    base = features.row(pvl, ups, 50, dates[50], False)
    pvl2 = pvl.copy()
    pvl2[51:] += 999
    ups2 = [ups[0].copy()]
    ups2[0][51:] += 999
    assert features.row(pvl2, ups2, 50, dates[50], False) == base


def test_seasonal_features_only_with_long_history():
    short = [T0 + timedelta(days=i) for i in range(300)]
    long = [T0 + timedelta(days=i) for i in range(800)]
    assert not model.use_seasonal(short)
    assert model.use_seasonal(long)
    pvl = np.linspace(100, 200, 20)
    assert len(features.row(pvl, [], 10, T0, True)) == len(features.row(pvl, [], 10, T0, False)) + 2


def test_ridge_recovers_linear_relation():
    rng = np.random.default_rng(1)
    x = rng.normal(size=(200, 3))
    y = 2 * x[:, 0] - x[:, 2] + 5
    m = model.Ridge(alpha=1e-6).fit(x, y)
    assert np.allclose(m.predict(x), y, atol=1e-3)


def test_backtest_beats_persistence_when_upstream_leads():
    pvl, ups, dates = synthetic()
    bt = model.backtest(pvl, ups, dates, horizon=2)
    assert bt["n"] > 20
    assert bt["mae_modelo"] < bt["mae_persistencia"]


def test_forecast_falls_back_to_persistence_when_model_loses():
    pvl, ups, dates = synthetic()
    bts = [
        {"h": 1, "n": 30, "mae_modelo": 50.0, "mae_persistencia": 10.0},
        {"h": 2, "n": 0, "mae_modelo": None, "mae_persistencia": None},
    ]
    out = model.forecast(pvl, ups, dates, bts)
    assert [o["fonte"] for o in out] == ["persistência", "persistência"]
    assert out[0]["cota_cm"] == round(pvl[-1])


def test_forecast_uses_model_when_it_wins():
    pvl, ups, dates = synthetic()
    bt = model.backtest(pvl, ups, dates, horizon=2)
    out = model.forecast(pvl, ups, dates, [bt])
    assert out[0]["fonte"] == "modelo"
    assert abs(out[0]["cota_cm"] - round(pvl[-1])) < 400
