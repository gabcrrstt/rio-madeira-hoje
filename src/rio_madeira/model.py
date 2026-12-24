"""Ridge em numpy: prevê a variação da cota em h dias e é avaliado contra a persistência."""

from __future__ import annotations

from datetime import datetime

import numpy as np

from .features import MIN_LAG, SEASONAL_MIN_DAYS, build_xy, row

HORIZONS = range(1, 8)
MIN_TRAIN = 30  # amostras mínimas para ajustar (abaixo disso o modelo não é publicado)


class Ridge:
    def __init__(self, alpha: float = 10.0):
        self.alpha = alpha

    def fit(self, x: np.ndarray, y: np.ndarray) -> Ridge:
        self.mu = x.mean(axis=0)
        self.sd = x.std(axis=0)
        self.sd[self.sd == 0] = 1.0
        z = (x - self.mu) / self.sd
        self.ym = y.mean()
        gram = z.T @ z + self.alpha * np.eye(z.shape[1])
        self.w = np.linalg.solve(gram, z.T @ (y - self.ym))
        return self

    def predict(self, x: np.ndarray) -> np.ndarray:
        return ((x - self.mu) / self.sd) @ self.w + self.ym


def use_seasonal(dates: list[datetime]) -> bool:
    return (dates[-1] - dates[0]).days >= SEASONAL_MIN_DAYS


def backtest(
    pvl, ups, dates, horizon: int, test_frac: float = 0.4, seasonal: bool = False, alpha: float = 10.0
) -> dict:
    """Validação com origem móvel: em cada dia t do trecho final ajusta só com alvos já conhecidos em t."""
    x, y, idx = build_xy(pvl, ups, dates, horizon, seasonal)
    n = len(pvl)
    first_test = max(MIN_LAG + MIN_TRAIN + horizon, int(n * (1 - test_frac)))
    err_model, err_pers = [], []
    for t in range(first_test, n - horizon):
        known = idx + horizon <= t  # só treina com o que já tinha acontecido em t
        sel = np.where(known & (idx < t))[0]
        if len(sel) < MIN_TRAIN:
            continue
        model = Ridge(alpha).fit(x[sel], y[sel])
        xt = np.array([row(pvl, ups, t, dates[t], seasonal)])
        if not np.all(np.isfinite(xt)) or not np.isfinite(pvl[t + horizon]):
            continue
        truth = pvl[t + horizon] - pvl[t]
        err_model.append(abs(model.predict(xt)[0] - truth))
        err_pers.append(abs(truth))  # persistência: cota futura = cota de hoje
    if not err_model:
        return {"h": horizon, "n": 0, "mae_modelo": None, "mae_persistencia": None}
    return {
        "h": horizon,
        "n": len(err_model),
        "mae_modelo": round(float(np.mean(err_model)), 1),
        "mae_persistencia": round(float(np.mean(err_pers)), 1),
    }


def forecast(
    pvl, ups, dates, backtests: list[dict], seasonal: bool = False, alpha: float = 10.0
) -> list[dict]:
    """Cota prevista para 1..7 dias. Usa o modelo só onde ele vence a persistência no backtest."""
    last = len(pvl) - 1
    out = []
    for bt in backtests:
        h = bt["h"]
        level = float(pvl[last])
        source, mae = "persistência", bt["mae_persistencia"]
        pred = level
        if bt["n"] and bt["mae_modelo"] < bt["mae_persistencia"]:
            x, y, _ = build_xy(pvl, ups, dates, h, seasonal)
            if len(x) >= MIN_TRAIN:
                xt = np.array([row(pvl, ups, last, dates[last], seasonal)])
                pred = level + float(Ridge(alpha).fit(x, y).predict(xt)[0])
                source, mae = "modelo", bt["mae_modelo"]
        out.append({"h": h, "cota_cm": round(pred), "mae_cm": mae, "fonte": source})
    return out
