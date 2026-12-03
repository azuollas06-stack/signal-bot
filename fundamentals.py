"""Įmonės duomenys kandidatams (Yahoo Finance): analitikai, augimas, maržos, skola, short %, aprašymas.
Kešuojama vienai dienai, kad nebūtų per daug užklausų."""
import datetime as dt
import json

import config as C

FIELDS = {
    "name": "shortName", "sector": "sector", "industry": "industry", "country": "country",
    "mcap": "marketCap", "pe": "trailingPE", "fpe": "forwardPE", "ps": "priceToSalesTrailing12Months",
    "rev_growth": "revenueGrowth", "eps_growth": "earningsGrowth", "gross_margin": "grossMargins",
    "op_margin": "operatingMargins", "profit_margin": "profitMargins", "de": "debtToEquity",
    "fcf": "freeCashflow", "cash": "totalCash", "debt": "totalDebt",
    "target_mean": "targetMeanPrice", "target_high": "targetHighPrice", "target_low": "targetLowPrice",
    "rec": "recommendationKey", "rec_mean": "recommendationMean", "analysts": "numberOfAnalystOpinions",
    "short_float": "shortPercentOfFloat", "short_ratio": "shortRatio",
    "inst": "heldPercentInstitutions", "insiders": "heldPercentInsiders", "beta": "beta",
    "div_yield": "dividendYield", "employees": "fullTimeEmployees",
}


def _load():
    try:
        with open(C.FUND_CACHE_FILE) as fh:
            return json.load(fh)
    except Exception:
        return {}


def get(tickers):
    """{ticker: {...}} – tik akcijoms. Kiekvienas kešuojamas vienai dienai."""
    import yfinance as yf
    cache, today, out = _load(), str(dt.date.today()), {}
    for t in tickers:
        c = cache.get(t)
        if c and c.get("_day") == today:
            out[t] = c
            continue
        try:
            info = yf.Ticker(t).info or {}
        except Exception:
            info = {}
        d = {k: info.get(v) for k, v in FIELDS.items() if info.get(v) is not None}
        summ = info.get("longBusinessSummary")
        if summ:
            d["about"] = summ[:600] + ("…" if len(summ) > 600 else "")
        d["_day"] = today
        cache[t] = out[t] = d
    with open(C.FUND_CACHE_FILE, "w") as fh:
        json.dump({k: v for k, v in cache.items() if v.get("_day") == today}, fh)
    return out
