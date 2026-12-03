"""Akcijų sąrašas skenavimui: S&P 500 + Nasdaq 100 papildomos + stebimos + tavo portfelis.
S&P 500 sąrašas atsisiunčiamas kartą per savaitę (datasets/s-and-p-500-companies, GitHub)."""
import csv
import io
import json
import os
import time

import requests

import config as C

SP500_URL = "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/main/data/constituents.csv"
# Nasdaq 100 narės, kurių nėra S&P 500 (dažniausiai užsienio ar neseniai įtrauktos)
NDX_EXTRA = ["ASML", "ARM", "AZN", "PDD", "MELI", "TEAM", "MDB", "ZS", "SHOP", "CCEP", "GFS", "MRVL",
             "BIDU", "JD", "NTES", "TRI", "WDAY", "ROP", "LULU", "ON", "BKR", "FANG", "TTWO", "DASH", "APP",
             "MSTR", "PLTR", "AXON", "CDW", "DXCM", "IDXX", "BIIB", "ILMN", "SIRI", "WBD", "INSM", "RKLB"]


def _cache():
    try:
        with open(C.UNIVERSE_CACHE_FILE) as fh:
            return json.load(fh)
    except Exception:
        return {}


def sp500():
    """[(ticker, pavadinimas, sektorius)] – su savaitės kešu ir atsarginiu variantu."""
    c = _cache()
    if c.get("sp500") and time.time() - c.get("t", 0) < 7 * 86400:
        return c["sp500"]
    try:
        r = requests.get(SP500_URL, timeout=30)
        r.raise_for_status()
        rows = [(row["Symbol"].replace(".", "-"), row["Security"], row["GICS Sector"])
                for row in csv.DictReader(io.StringIO(r.text)) if row.get("Symbol")]
        if len(rows) > 400:
            with open(C.UNIVERSE_CACHE_FILE, "w") as fh:
                json.dump({"sp500": rows, "t": time.time()}, fh)
            return rows
    except Exception as e:
        print("S&P 500 sąrašo nepavyko atsisiųsti:", e)
    return c.get("sp500") or []


def stock_universe():
    """Unikalūs tikeriai: stebimi ir portfelis pirmi, tada S&P 500 ir Nasdaq 100 papildomos."""
    names = {t: (n, s) for t, n, s in sp500()}
    tickers = list(dict.fromkeys(C.STOCK_WATCHLIST + C.MY_PORTFOLIO + list(names) + NDX_EXTRA))
    return tickers if C.SCAN_SP500 else list(dict.fromkeys(C.STOCK_WATCHLIST + C.MY_PORTFOLIO)), names
