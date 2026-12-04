# InvestAI v2 – duomenų ir validavimo pagrindas

Senoji sistema (`mb_data.py`, `mb_score.py`, `mb_model.py`, `mb_run.py`, `radar.yml`) veikia kaip anksčiau.
v2 – atskiras, griežtesnis vertinimo kelias tam pačiam modeliui.

| Failas | Paskirtis |
|---|---|
| `settings.py` | Visi iš anksto užfiksuoti nustatymai (seed, embargo, metai, filtrai) |
| `sources.py` | SEC failų atsisiuntimas, SHA-256 manifestas, duomenų versijos ID |
| `universe.py` | Istorinė visata iš SEC Submissions: listingo intervalai ir išėjimo tipai |
| `prices.py` | Kainos: `close` (tik skaidymai), `adjclose` (grąžai), dividendai, skaidymai atskirai |
| `dataset.py` | Kohortų eilutės (požymiai – esama `mb_score.features`), tikslai, ketvirtinių pjūvių vertinimas |
| `validate.py` | Embargo walk-forward, palyginimai, kalibracija, jautrumo analizė, holdout |
| `guards.py` | Automatiniai testai – nepavykus stabdo paleidimą |
| `registry.py` | Aplinka, parametrai, konfigūracijos maiša, eksperimentų žurnalas |
| `report.py` | `INVESTAI_V2_DATA_QUALITY.md`, `INVESTAI_V2_VALIDATION_RESULTS.md`, grafikai `docs/v2/` |
| `holdout_protocol.json` | Iš anksto užregistruotas 2022 m. holdout protokolas |

Paleidimas (GitHub Actions `v2.yml`, šaka `investai-v2-data-validation`):

```
python -m pytest -q tests/test_v2.py      # automatiniai testai
python -m v2.run_v2                       # walk-forward 2017–2021
V2_HOLDOUT=1 python -m v2.run_v2          # + 2022 holdout (tik pagal protokolą)
```

Kiekvienas paleidimas (ir nepavykęs) įrašomas į `INVESTAI_V2_EXPERIMENT_LOG.json`.
