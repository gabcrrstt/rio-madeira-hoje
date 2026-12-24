"""Cotas de referência oficiais de Porto Velho e classificação do nível."""

from __future__ import annotations

# Cotas de referência da estação 15400000 exibidas pelo SACE/SGB (cm).
# Fonte: https://sace.sgb.gov.br/niveis/relatorio.php?bacia=madeira&pm=12&s=10
ATENCAO_CM = 1400
ALERTA_CM = 1500
INUNDACAO_CM = 1700

THRESHOLDS = [
    {"id": "atencao", "rotulo": "Cota de atenção", "cota_cm": ATENCAO_CM},
    {"id": "alerta", "rotulo": "Cota de alerta", "cota_cm": ALERTA_CM},
    {"id": "inundacao", "rotulo": "Cota de inundação", "cota_cm": INUNDACAO_CM},
]

# Marcos históricos (cm), todos com fonte pública citada.
REFERENCES = [
    {
        "id": "min2024",
        "rotulo": "Mínima histórica (23/09/2024)",
        "cota_cm": 25,
        "fonte": "https://www.sgb.gov.br/sala-de-imprensa/-/asset_publisher/ujyx/content/apos-minima-historica-rio-madeira-registra-40-cm-em-porto-velho-ro-",
        "fonte_nome": "SGB, 24/09/2024",
    },
    {
        "id": "min2023",
        "rotulo": "Mínima de 2023",
        "cota_cm": 110,
        "fonte": "https://www.sgb.gov.br/sala-de-imprensa/-/asset_publisher/ujyx/content/apos-minima-historica-rio-madeira-registra-40-cm-em-porto-velho-ro-",
        "fonte_nome": "SGB, 24/09/2024",
    },
    {
        "id": "cheia2014",
        "rotulo": "Cheia histórica (30/03/2014)",
        "cota_cm": 1974,
        "fonte": "https://g1.globo.com/ro/rondonia/noticia/2014/04/em-ro-rio-madeira-apresenta-sinais-de-baixa-apos-atingir-1974-metros.html",
        "fonte_nome": "ANA, via g1 (o SGB cita 1.969 cm no estudo da cheia)",
    },
]


def classify(level_cm: float) -> dict[str, str]:
    """Três estados: normal (< atenção), atenção (>= 1400 cm), alerta (>= 1500 cm, inclui inundação)."""
    if level_cm >= ALERTA_CM:
        text = "Acima da cota de inundação." if level_cm >= INUNDACAO_CM else "Acima da cota de alerta."
        return {"nivel": "alerta", "texto": text}
    if level_cm >= ATENCAO_CM:
        return {"nivel": "atencao", "texto": "Acima da cota de atenção."}
    return {"nivel": "normal", "texto": "Abaixo da cota de atenção."}


def trend(delta_24h_cm: float, tol: float = 10.0) -> str:
    if delta_24h_cm > tol:
        return "subindo"
    if delta_24h_cm < -tol:
        return "descendo"
    return "estável"
