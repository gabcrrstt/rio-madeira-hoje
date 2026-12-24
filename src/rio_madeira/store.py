"""Armazenamento do histórico: uma média horária por estação em `data/hourly/<código>.csv`."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from pathlib import Path

HEADER = "hora;cota_cm"


def hourly_means(rows: list[tuple[datetime, float]]) -> dict[datetime, float]:
    buckets: dict[datetime, list[float]] = defaultdict(list)
    for when, value in rows:
        buckets[when.replace(minute=0, second=0, microsecond=0)].append(value)
    return {hour: round(sum(v) / len(v), 2) for hour, v in buckets.items()}


def load(path: Path) -> dict[datetime, float]:
    if not path.exists():
        return {}
    out: dict[datetime, float] = {}
    for line in path.read_text().splitlines()[1:]:
        if line.strip():
            when, value = line.split(";")
            out[datetime.fromisoformat(when)] = float(value)
    return out


def merge(old: dict[datetime, float], new: dict[datetime, float]) -> dict[datetime, float]:
    """A medição nova vence na mesma hora (a última hora baixada pode estar incompleta)."""
    return {**old, **new}


def save(path: Path, hourly: dict[datetime, float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = "\n".join(f"{h.isoformat(sep=' ')};{v:g}" for h, v in sorted(hourly.items()))
    path.write_text(f"{HEADER}\n{body}\n")
