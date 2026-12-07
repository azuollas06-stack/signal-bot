"""D1 duomenų vartų skaičiuoklė (provider-agnostinė). Ribos iš V5 4 etapo plano – nekeičiamos:
bendra išbrauktų įmonių kainų aprėptis ≥ 90 %, bankrutavusių ≥ 80 %.

Įmonė laikoma padengta, jei kainų eilutė turi stebėjimą ne vėliau kaip t (kohortos pradžia) ir paskutinį stebėjimą ne anksčiau kaip
45 d. iki išėjimo. Aprėptis skaičiuojama atskirai: išėjimo tipas, kohortos metai, dydžio grupė.
Šis modulis NEATSISIUNČIA duomenų – vertina pateiktą kainų rinkinį (pvz., tiekėjo bandomąjį failą, kai tai bus patvirtinta).
"""
import pandas as pd

GATE_ALL, GATE_BK = 0.90, 0.80
TAIL_DAYS = 45


def covered(series, cohort_year, exit_date):
    if series is None or not len(series):
        return False
    idx = pd.to_datetime(series.index)
    start = pd.Timestamp(f"{int(cohort_year)}-12-31")
    return bool(idx.min() <= start and idx.max() >= pd.Timestamp(exit_date) - pd.Timedelta(days=TAIL_DAYS))


def evaluate(exits, prices):
    """exits: DataFrame su cik, exit_type, exit_date, cohort_year, size_group. prices: {cik: pd.Series kainų (indeksas – datos)}."""
    e = exits.copy()
    e["covered"] = [covered(prices.get(c), y, d) for c, y, d in zip(e.cik, e.cohort_year, e.exit_date)]

    def agg(x):
        return {"n": int(len(x)), "covered": int(x.covered.sum()), "coverage": round(float(x.covered.mean()), 4) if len(x) else None}
    out = {"overall": agg(e), "by_exit_type": {k: agg(x) for k, x in e.groupby("exit_type")},
           "by_cohort_year": {int(k): agg(x) for k, x in e.groupby("cohort_year")},
           "by_size_group": {str(k): agg(x) for k, x in e.groupby("size_group", dropna=False)}}
    bk = out["by_exit_type"].get("bankrupt", {"coverage": None, "n": 0})
    out["gate_pass"] = bool(out["overall"]["coverage"] is not None and out["overall"]["coverage"] >= GATE_ALL
                            and (bk["n"] == 0 or bk["coverage"] >= GATE_BK))
    out["thresholds"] = {"overall": GATE_ALL, "bankrupt": GATE_BK, "tail_days": TAIL_DAYS}
    return out
