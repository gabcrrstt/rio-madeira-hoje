"""Da série horária à grade diária e às variáveis do modelo."""

from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np

MIN_LAG = 7  # a primeira linha utilizável precisa de 7 dias de passado
SEASONAL_MIN_DAYS = 730  # com menos de 2 anos de histórico a sazonalidade só decoraria o ruído


def fill_gaps(values: np.ndarray, max_gap: int = 3) -> np.ndarray:
    """Interpola buracos internos de até `max_gap` passos e repete o último valor no fim; o resto fica NaN."""
    out = values.astype(float).copy()
    n = len(out)
    i = 0
    while i < n:
        if not np.isnan(out[i]):
            i += 1
            continue
        j = i
        while j < n and np.isnan(out[j]):
            j += 1
        run = j - i
        if run <= max_gap:
            if i > 0 and j < n:
                out[i:j] = np.interp(range(i, j), [i - 1, j], [out[i - 1], out[j]])
            elif i > 0:
                out[i:j] = out[i - 1]
        i = j
    return out


def daily_grid(
    hourly: dict[datetime, float], anchor: datetime, start: datetime | None = None
) -> tuple[list[datetime], np.ndarray]:
    """Uma amostra por dia (valor da hora cheia), ancorada em `anchor`, para que o último ponto seja o mais recente."""
    first = start or min(hourly)
    n = int((anchor - first) / timedelta(days=1)) + 1
    dates = [anchor - timedelta(days=n - 1 - k) for k in range(n)]
    raw = np.array([hourly.get(d, np.nan) for d in dates])
    return dates, fill_gaps(raw)


def row(pvl: np.ndarray, ups: list[np.ndarray], i: int, when: datetime, seasonal: bool) -> list[float]:
    f = [pvl[i], pvl[i] - pvl[i - 1], pvl[i] - pvl[i - 3], pvl[i] - pvl[i - 7]]
    for u in ups:
        f += [u[i], u[i] - u[i - 1], u[i] - u[i - 3]]
    if seasonal:
        ang = 2 * np.pi * when.timetuple().tm_yday / 365.25
        f += [float(np.sin(ang)), float(np.cos(ang))]
    return [float(x) for x in f]


def build_xy(pvl: np.ndarray, ups: list[np.ndarray], dates: list[datetime], horizon: int, seasonal: bool):
    """Linhas (X) e alvo y = cota(t+h) - cota(t), mais o índice t de cada linha. Descarta linhas com NaN."""
    xs, ys, idx = [], [], []
    for i in range(MIN_LAG, len(pvl) - horizon):
        x = row(pvl, ups, i, dates[i], seasonal)
        y = pvl[i + horizon] - pvl[i]
        if np.all(np.isfinite(x)) and np.isfinite(y):
            xs.append(x)
            ys.append(y)
            idx.append(i)
    return np.array(xs), np.array(ys), np.array(idx, dtype=int)
