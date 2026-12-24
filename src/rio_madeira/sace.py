"""Cliente do SACE/SGB: níveis (cm) de 15 em 15 minutos das estações da bacia do Madeira.

Fonte: https://sace.sgb.gov.br/ (Serviço Geológico do Brasil, rede da ANA). Sem autenticação.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from datetime import datetime

import requests

BASE = "https://sace.sgb.gov.br/niveis/api/dados"
USER_AGENT = os.environ.get(
    "RIO_MADEIRA_UA", "rio-madeira-hoje (+https://github.com/gabcrrstt/rio-madeira-hoje)"
)
PVL = "15400000"


@dataclass(frozen=True)
class Station:
    code: str  # código ANA
    pm: int  # identificador da estação na API do SACE
    name: str
    river: str


# Porto Velho + estações a montante com série longa no SACE (ordem: da mais próxima à mais distante).
STATIONS = {
    PVL: Station(PVL, 12, "Porto Velho", "Madeira"),
    "15326000": Station("15326000", 28, "Morada Nova Jusante", "Madeira"),
    "15318000": Station("15318000", 32, "UHE Jirau Jusante Rio Beni", "Madeira"),
    "15250000": Station("15250000", 9, "Guajará-Mirim", "Mamoré"),
}


class ParseError(ValueError):
    pass


def parse_csv(text: str) -> list[tuple[datetime, float]]:
    """Lê `data_hora_medicao;indice` e devolve pares (instante local, cota em cm) ordenados e sem duplicatas."""
    lines = text.lstrip("\ufeff").splitlines()
    if not lines or lines[0].strip() != "data_hora_medicao;indice":
        raise ParseError("cabeçalho inesperado (a fonte devolveu algo que não é o CSV de cotas)")
    out: dict[datetime, float] = {}
    for line in lines[1:]:
        if not line.strip():
            continue
        try:
            when, value = line.split(";")
            out[datetime.fromisoformat(when.strip())] = float(value)
        except ValueError:
            continue  # linha isolada corrompida: ignora; o conjunto vazio é tratado abaixo
    if not out:
        raise ParseError("CSV sem nenhuma medição válida")
    return sorted(out.items())


def fetch(
    station: Station, session: requests.Session | None = None, retries: int = 3
) -> list[tuple[datetime, float]]:
    url = f"{BASE}/madeira_{station.pm}_cota.csv"
    sess = session or requests.Session()
    last: Exception | None = None
    for attempt in range(retries):
        try:
            resp = sess.get(url, headers={"User-Agent": USER_AGENT}, timeout=45)
            resp.raise_for_status()
            return parse_csv(resp.text)
        except (requests.RequestException, ParseError) as exc:
            last = exc
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"falha ao baixar {station.name} ({url}): {last}")
