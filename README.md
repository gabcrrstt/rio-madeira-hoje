# 🌊 Rio Madeira hoje

Nível do rio Madeira em **Porto Velho (RO)**, com a situação (normal, atenção ou alerta), comparação com a cheia de 2014 e as mínimas de 2023 e 2024, e previsão de 1 a 7 dias. Atualizado 4 vezes por dia por GitHub Actions, sem servidor.

[![CI](https://github.com/gabcrrstt/rio-madeira-hoje/actions/workflows/ci.yml/badge.svg)](https://github.com/gabcrrstt/rio-madeira-hoje/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-3776ab)
![License](https://img.shields.io/badge/license-MIT-green)

**🔗 Demo:** https://gabcrrstt.github.io/rio-madeira-hoje/

<img src="docs/screenshot-mobile.png" alt="Captura do site no celular" width="320">

## 📌 Sobre

O Madeira sobe e desce muitos metros por ano. Em março de 2014 a cota chegou a 19,74 m em Porto Velho, e em setembro de 2024 caiu a 0,25 m, a menor desde 1967. Quem mora ou trabalha perto do rio quer saber duas coisas: onde ele está agora em relação às cotas oficiais, e para onde vai nos próximos dias. Este projeto responde as duas com dados públicos do SGB/ANA.

## ✨ Funcionalidades

- Cota atual da estação **15400000 Porto Velho** e tendência em 24 h.
- Situação em três estados, pelas cotas de referência da própria estação no SACE: **normal** (< 14,00 m), **atenção** (≥ 14,00 m), **alerta** (≥ 15,00 m; a cota de inundação é 17,00 m).
- Régua com as cotas oficiais e marcos históricos, cada um com fonte citada.
- Previsão de 1 a 7 dias com o erro típico (MAE) de cada dia.
- Avaliação do modelo contra a persistência, exibida na página.
- Se a fonte cair, o site mantém o último dado bom e avisa que a leitura está velha.

## 🏗 Arquitetura

```mermaid
flowchart LR
  A[SACE/SGB<br/>CSV 15 min, 4 estações] --> B[rio_madeira.build<br/>Actions, 4x/dia]
  B --> C[data/hourly/*.csv<br/>histórico acumulado]
  C --> D[features + ridge<br/>backtest vs persistência]
  D --> E[docs/data/status.json]
  E --> F[GitHub Pages<br/>HTML + SVG]
```

O SACE entrega só cerca de 4 meses de série por vez. Cada execução funde a série nova (médias horárias) em `data/hourly/` e faz commit, então o histórico cresce com o tempo.

## 🧠 Modelo e avaliação honesta

- **Alvo:** variação da cota de Porto Velho em *h* dias (h = 1 a 7).
- **Variáveis:** cota e variações de 1, 3 e 7 dias em Porto Velho; cota e variações de 1 e 3 dias em Morada Nova Jusante, Jirau Jusante Beni e Guajará-Mirim (a montante). Seno e cosseno do dia do ano só entram com 2 anos ou mais de histórico.
- **Modelo:** regressão ridge em numpy (alpha = 10), um modelo por horizonte.
- **Teste:** origem móvel nos últimos 40% dos dias. Em cada dia de teste, o treino usa só alvos já conhecidos naquele dia. Comparação com a **persistência** (a cota de amanhã é a de hoje).
- **Publicação:** em cada horizonte, a previsão vem do modelo só se ele vence a persistência no teste; senão, vem da persistência.

Resultado na execução de 24/12/2026 (123 dias de histórico, MAE em cm):

| Horizonte | 1 d | 2 d | 3 d | 4 d | 5 d | 6 d | 7 d |
|---|---|---|---|---|---|---|---|
| Ridge | 10,9 | 23,5 | 42,2 | 73,0 | 107,5 | 142,3 | 174,2 |
| Persistência | 21,5 | 40,2 | 56,3 | 69,6 | 80,4 | 90,4 | 99,1 |

O ridge vence de 1 a 3 dias e perde de 4 a 7, quando a previsão publicada passa a ser a persistência. **Limite importante:** são 123 dias de histórico e um único trecho de subida, não anos inteiros nem uma cheia. A avaliação em anos separados só será possível quando o histórico acumulado permitir; os números da página mudam a cada atualização.

## 📏 Cotas e marcos citados

| Marco | Cota | Fonte |
|---|---|---|
| Cota de atenção / alerta / inundação | 14,00 / 15,00 / 17,00 m | [SACE, estação Porto Velho](https://sace.sgb.gov.br/niveis/relatorio.php?bacia=madeira&pm=12&s=10) |
| Cheia de 30/03/2014 | 19,74 m (o estudo do SGB cita 19,69 m) | [g1, dado da ANA](https://g1.globo.com/ro/rondonia/noticia/2014/04/em-ro-rio-madeira-apresenta-sinais-de-baixa-apos-atingir-1974-metros.html), [SGB/RIGeo](https://rigeo.sgb.gov.br/items/de50f48a-a4fd-4dad-94e2-6f9bfe117775) |
| Mínima de 2023 | 1,10 m | [SGB, 24/09/2024](https://www.sgb.gov.br/sala-de-imprensa/-/asset_publisher/ujyx/content/apos-minima-historica-rio-madeira-registra-40-cm-em-porto-velho-ro-) |
| Mínima histórica, 23/09/2024 | 0,25 m (série desde 1967) | mesma matéria do SGB |

O SGB/ANA não publica cota oficial de **estiagem** para Porto Velho, então as mínimas aparecem só como referência histórica, sem faixa inventada.

## 🛠 Tecnologias

Python 3.12, numpy, requests, pytest, ruff; HTML, CSS e JavaScript puros (gráficos em SVG); GitHub Actions e GitHub Pages.

## ▶ Como rodar

```bash
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m rio_madeira            # baixa, atualiza data/hourly e gera docs/data/status.json
.venv/bin/python -m rio_madeira --offline  # recalcula sem baixar
python3 -m http.server 8000 --bind 127.0.0.1 -d docs
```

## 🧪 Testes

```bash
.venv/bin/pytest -q
.venv/bin/ruff check . && .venv/bin/ruff format --check src tests
```

Cobrem o parsing do CSV (com amostra real salva), o armazenamento, a classificação das cotas, as variáveis (sem vazamento do futuro), o ridge, o backtest e o pipeline com falha de fonte. Nenhum teste faz chamada de rede.

## 📂 Estrutura

```
src/rio_madeira/   sace.py store.py status.py features.py model.py build.py
tests/             testes e fixtures
data/hourly/       histórico acumulado (média horária por estação)
docs/              site estático e data/status.json
.github/workflows/ ci.yml, update.yml (4x/dia), pages.yml
```

## 📡 Fontes e licença dos dados

- Níveis: [SACE/SGB](https://sace.sgb.gov.br/niveis/estacoes_mapa.php?bacia=madeira), rede da [ANA](https://www.gov.br/ana/pt-br/sala-de-situacao/rio-madeira). Dados públicos do governo federal; confira os termos de uso no site de origem.
- O serviço SOAP `telemetriaws1.ana.gov.br` não respondeu nos testes (timeout e 504, de duas redes diferentes) e a API nova do HidroWeb exige token de login; por isso este projeto usa o SACE.
- Cliente identificado com User-Agent do repositório, uma requisição por estação e pausa de 2 s.

⚠️ Projeto independente. Não substitui os boletins do SGB nem os avisos da Defesa Civil.

## 🗺 Próximos passos

- Importar a série histórica longa do HidroWeb (precisa de token da ANA) para validar em anos separados e incluir sazonalidade.
- Incluir chuva e a estação de Ji-Paraná como variáveis.
- Avisos por e-mail ou Telegram ao cruzar a cota de atenção.

## 👩‍💻 Autora

[Gabrielly Cristine](https://gabcrrstt.github.io/) · [@gabcrrstt](https://github.com/gabcrrstt)

<details>
<summary>English summary</summary>

Static site that shows the Madeira river level at Porto Velho (ANA station 15400000), the official attention/alert levels, comparisons with the 2014 flood and the 2023/2024 record lows, and a 1–7 day forecast (ridge regression vs. a persistence baseline, with walk-forward MAE per horizon). Data comes from the SGB/ANA SACE service; GitHub Actions refreshes it 4 times a day and accumulates the history in `data/hourly/`. Only about 4 months of history exist so far, so the evaluation is not yet across held-out years.
</details>
