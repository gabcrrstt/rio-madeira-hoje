"""`python -m rio_madeira.build [--offline]`: baixa, atualiza o histórico e gera docs/data/status.json."""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import requests

from . import sace, status, store
from .features import daily_grid
from .model import HORIZONS, backtest, forecast, use_seasonal

ROOT = Path(__file__).resolve().parents[2]
TZ = timezone(timedelta(hours=-4))  # America/Porto_Velho
MIN_COVERAGE = 0.8  # fração de dias de uma estação a montante que precisa existir para entrar no modelo


def update_history(data_dir: Path, offline: bool) -> dict[str, str]:
    """Baixa cada estação e funde no histórico. Em falha mantém o que já existe e registra o erro."""
    errors: dict[str, str] = {}
    if offline:
        return errors
    session = requests.Session()
    for code, st in sace.STATIONS.items():
        path = data_dir / f"{code}.csv"
        try:
            fresh = store.hourly_means(sace.fetch(st, session))
            store.save(path, store.merge(store.load(path), fresh))
        except RuntimeError as exc:
            errors[code] = str(exc)
            print(f"AVISO: {exc}", file=sys.stderr)
        time.sleep(2)  # cortesia com o servidor do SGB
    return errors


def compute(
    histories: dict[str, dict[datetime, float]], now: datetime, errors: dict[str, str] | None = None
) -> dict:
    pvl_hourly = histories[sace.PVL]
    anchor = max(pvl_hourly)
    first = min(pvl_hourly)
    dates, pvl = daily_grid(pvl_hourly, anchor, first)

    ups, ups_info = [], []
    for code in list(sace.STATIONS)[1:]:
        h = histories.get(code)
        if not h:
            continue
        _, series = daily_grid(h, anchor, first)
        if np.isfinite(series[-1]) and np.isfinite(series).mean() >= MIN_COVERAGE:
            ups.append(np.where(np.isfinite(series), series, np.nanmean(series)))
            st = sace.STATIONS[code]
            ups_info.append(
                {
                    "codigo": code,
                    "nome": st.name,
                    "rio": st.river,
                    "cota_cm": round(float(series[-1])),
                    "var_3d_cm": round(float(series[-1] - series[-4])),
                }
            )

    seasonal = use_seasonal(dates)
    bts = [backtest(pvl, ups, dates, h, seasonal=seasonal) for h in HORIZONS]
    fc = forecast(pvl, ups, dates, bts, seasonal=seasonal)
    for item in fc:
        item["data"] = (anchor + timedelta(days=item["h"])).date().isoformat()

    level = float(pvl[-1])
    delta_24h = float(pvl[-1] - pvl[-2])
    updated = anchor.replace(tzinfo=TZ)
    return {
        "gerado_em": now.isoformat(timespec="minutes"),
        "erros_de_coleta": errors or {},
        "estacao": {"codigo": sace.PVL, "nome": "Porto Velho", "rio": "Madeira"},
        "ultima_medicao": {
            "instante": updated.isoformat(timespec="minutes"),
            "cota_cm": round(level),
            "var_24h_cm": round(delta_24h),
            "tendencia": status.trend(delta_24h),
        },
        "situacao": status.classify(level),
        "cotas_oficiais": status.THRESHOLDS,
        "referencias": status.REFERENCES,
        "serie": {
            "datas": [
                d.date().isoformat() if d != anchor else anchor.isoformat(timespec="minutes") for d in dates
            ],
            "cota_cm": [None if not np.isfinite(v) else round(float(v)) for v in pvl],
        },
        "montante": ups_info,
        "previsao": fc,
        "previsao_nivel_max_cm": max(f["cota_cm"] for f in fc),
        "avaliacao": {
            "metodo": "origem móvel nos últimos 40% dos dias; treino só com alvos já conhecidos em cada origem",
            "dias_de_historico": len(dates),
            "primeiro_dia": dates[0].date().isoformat(),
            "sazonalidade": seasonal,
            "horizontes": bts,
        },
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--offline", action="store_true", help="não baixa; recalcula a partir de data/hourly")
    ap.add_argument("--root", type=Path, default=ROOT)
    args = ap.parse_args(argv)
    data_dir = args.root / "data" / "hourly"
    errors = update_history(data_dir, args.offline)
    histories = {c: store.load(data_dir / f"{c}.csv") for c in sace.STATIONS}
    if not histories[sace.PVL]:
        print("ERRO: sem histórico de Porto Velho e sem como baixar", file=sys.stderr)
        return 1
    out = compute(histories, datetime.now(TZ), errors)
    target = args.root / "docs" / "data" / "status.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print(
        f"cota {out['ultima_medicao']['cota_cm']} cm ({out['situacao']['nivel']}) em {out['ultima_medicao']['instante']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
