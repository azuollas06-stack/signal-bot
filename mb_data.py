"""Multibagger radaras: duomenų sluoksnis.

SEC companyfacts.zip (visų JAV įmonių XBRL ataskaitos, nemokamai) → kiekvienai įmonei
point-in-time eilutės: TTM (paskutinių 12 mėn.) ir ketvirčių reikšmės su PATEIKIMO data,
kad istoriniame teste būtų naudojama tik tai, ką rinka tuo metu jau žinojo.
Kainos: Yahoo Finance mėnesinės (su akcijų skaidymais, kad rinkos kapitalizacija būtų teisinga).
"""
import datetime as dt
import gzip
import io
import json
import os
import zipfile

import requests

import config as C

SEC_ZIP = "https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip"
SEC_TICKERS = "https://www.sec.gov/files/company_tickers_exchange.json"

# Rodiklis → XBRL žymos pagal prioritetą (įmonės per laiką keičia žymas)
DURATION = {
    "rev": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet",
            "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueGoodsNet", "RevenuesNetOfInterestExpense"],
    "gp": ["GrossProfit"],
    "cogs": ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"],
    "opinc": ["OperatingIncomeLoss"],
    "ni": ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"],
    "cfo": ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
    "da": ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization", "DepreciationAmortizationAndAccretionNet", "Depreciation"],
    "rnd": ["ResearchAndDevelopmentExpense"],
}
INSTANT = {
    "equity": ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
    "assets": ["Assets"],
    "cash": ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"],
    "debt": ["LongTermDebt", "LongTermDebtNoncurrent"],
}
FORMS = {"10-K", "10-Q", "10-K/A", "10-Q/A", "10-KT", "10-QT"}


def _d(s):
    return dt.date.fromisoformat(s)


def _days(a, b):
    return (b - a).days


# ---------------------------------------------------------------- XBRL → eilutės
def _collect(facts, tags, duration):
    """{(start,end) arba end: (val, filed)} – pirmasis pateikimas (be vėlesnių pataisymų)."""
    out = {}
    for prio, tag in enumerate(tags):
        node = facts.get(tag)
        if not node:
            continue
        units = node.get("units", {})
        arr = units.get("USD") or units.get("shares") or next(iter(units.values()), [])
        for f in arr:
            if f.get("form") not in FORMS or "end" not in f or "filed" not in f:
                continue
            try:
                end = _d(f["end"]); filed = _d(f["filed"]); val = float(f["val"])
            except Exception:
                continue
            if duration:
                if "start" not in f:
                    continue
                key = (_d(f["start"]), end)
            else:
                key = end
            cur = out.get(key)
            # aukštesnis prioritetas (mažesnis indeksas) laimi; tos pačios žymos – ankstesnis pateikimas
            if cur is None or prio < cur[2] or (prio == cur[2] and filed < cur[1]):
                out[key] = (val, filed, prio)
    return out


def _near(a, b, tol=20):
    return abs((a - b).days) <= tol


def quarters(dur):
    """Ketvirčių reikšmės {end: (val, filed)} iš 3 mėn. faktų ir YTD skirtumų."""
    q = {}
    by_start = {}
    for (s, e), (v, f, _) in dur.items():
        d = _days(s, e)
        if 80 <= d <= 100:
            q[e] = (v, f)
        by_start.setdefault(s, []).append((e, v, f, d))
    for s, arr in by_start.items():
        arr.sort()
        for (e1, v1, f1, d1), (e2, v2, f2, d2) in zip(arr, arr[1:]):
            if 70 <= _days(e1, e2) <= 110 and e2 not in q:
                q[e2] = (v2 - v1, max(f1, f2))
    return q


def ttm(dur, q):
    """TTM {end: (val, filed)}: metinis faktas, arba metinis + YTD − praeitų metų YTD, arba 4 ketvirčių suma."""
    out = {}
    annual = {}
    for (s, e), (v, f, _) in dur.items():
        if 350 <= _days(s, e) <= 380:
            annual[e] = (s, v, f)
            out[e] = (v, f)
    for (s, e), (v, f, _) in dur.items():
        d = _days(s, e)
        if e in out or not (80 <= d <= 290):
            continue
        prev_fy = next((a for ae, a in annual.items() if _near(ae, s - dt.timedelta(days=1), 10)), None)
        if not prev_fy:
            continue
        prior = next(((pv, pf) for (ps, pe), (pv, pf, _) in dur.items()
                      if _near(ps, s - dt.timedelta(days=365), 12) and _near(pe, e - dt.timedelta(days=365), 12)
                      and abs(_days(ps, pe) - d) <= 12), None)
        if prior:
            out[e] = (prev_fy[1] + v - prior[0], f)
    ends = sorted(q)
    for i, e in enumerate(ends):
        if e in out or i < 3:
            continue
        last4 = ends[i - 3:i + 1]
        if _days(last4[0], e) <= 300:
            out[e] = (sum(q[x][0] for x in last4), max(q[x][1] for x in last4))
    return out


def company_series(cf):
    """Iš vienos įmonės companyfacts JSON → kompaktiškos eilutės."""
    facts = cf.get("facts", {})
    g, dei = facts.get("us-gaap", {}), facts.get("dei", {})
    if not g:
        return None
    s = {"ttm": {}, "q": {}, "inst": {}}
    for k, tags in DURATION.items():
        dur = _collect(g, tags, True)
        if not dur:
            continue
        qq = quarters(dur)
        s["q"][k] = sorted((e.isoformat(), v, f.isoformat()) for e, (v, f) in qq.items())
        s["ttm"][k] = sorted((e.isoformat(), v, f.isoformat()) for e, (v, f) in ttm(dur, qq).items())
    for k, tags in INSTANT.items():
        ins = _collect(g, tags, False)
        if ins:
            s["inst"][k] = sorted((e.isoformat(), v, f.isoformat()) for e, (v, f, _) in ins.items())
    sh = _collect(dei, ["EntityCommonStockSharesOutstanding"], False) or _collect(g, ["CommonStockSharesOutstanding"], False)
    if sh:
        s["inst"]["shares"] = sorted((e.isoformat(), v, f.isoformat()) for e, (v, f, _) in sh.items())
    # bendrasis pelnas, jei nėra – pajamos − savikaina
    if "gp" not in s["ttm"] and "rev" in s["ttm"] and "cogs" in s["ttm"]:
        cg = {e: v for e, v, _ in s["ttm"]["cogs"]}
        s["ttm"]["gp"] = [(e, v - cg[e], f) for e, v, f in s["ttm"]["rev"] if e in cg]
        cq = {e: v for e, v, _ in s["q"].get("cogs", [])}
        s["q"]["gp"] = [(e, v - cq[e], f) for e, v, f in s["q"].get("rev", []) if e in cq]
    return s


# ---------------------------------------------------------------- atsisiuntimas
def _sec_headers():
    return {"User-Agent": C.SEC_USER_AGENT, "Accept-Encoding": "gzip, deflate"}


def universe():
    """[(cik, ticker, pavadinimas, birža)] – tik Nasdaq ir NYSE."""
    j = requests.get(SEC_TICKERS, headers=_sec_headers(), timeout=60).json()
    f = j["fields"]
    rows = [dict(zip(f, r)) for r in j["data"]]
    out, seen = [], set()
    for r in rows:
        if r.get("exchange") not in ("Nasdaq", "NYSE"):
            continue
        t = str(r["ticker"]).upper().replace(".", "-")
        if r["cik"] in seen:
            continue           # viena klasė vienai įmonei (pirmoji – dažniausiai pagrindinė)
        seen.add(r["cik"])
        out.append((int(r["cik"]), t, r["name"], r["exchange"]))
    return out


def build_facts(path_zip, ciks, out_path):
    """Perskaito companyfacts.zip ir išsaugo kompaktiškas eilutes (gzip JSON)."""
    want = {f"CIK{c:010d}.json": c for c in ciks}
    res, n = {}, 0
    with zipfile.ZipFile(path_zip) as z:
        for name in z.namelist():
            c = want.get(name)
            if c is None:
                continue
            try:
                s = company_series(json.loads(z.read(name)))
            except Exception:
                s = None
            if s and s["ttm"]:
                res[str(c)] = s
            n += 1
            if n % 1000 == 0:
                print(f"  XBRL: {n}/{len(want)}")
    with gzip.open(out_path, "wt") as fh:
        json.dump(res, fh)
    return res


def download_zip(path):
    with requests.get(SEC_ZIP, headers=_sec_headers(), stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(path, "wb") as fh:
            for chunk in r.iter_content(1 << 20):
                fh.write(chunk)
    return path


def monthly_prices(tickers, chunk=250):
    """{ticker: DataFrame[close, split]} – mėnesinės kainos (skaidymams pakoreguotos) ir skaidymų koeficientai."""
    import pandas as pd
    import yfinance as yf
    out = {}
    for i in range(0, len(tickers), chunk):
        part = tickers[i:i + chunk]
        try:
            raw = yf.download(part, period="max", interval="1mo", actions=True, auto_adjust=True,
                              group_by="ticker", threads=True, progress=False)
        except Exception as e:
            print("  kainų klaida:", e)
            continue
        for t in part:
            try:
                df = raw[t] if isinstance(raw.columns, pd.MultiIndex) else raw
            except KeyError:
                continue
            df = df.dropna(subset=["Close"])
            if len(df) < 13:
                continue
            sp = df["Stock Splits"] if "Stock Splits" in df else pd.Series(0, index=df.index)
            out[t] = pd.DataFrame({"close": df["Close"].astype(float), "split": sp.fillna(0).astype(float)})
        print(f"  kainos: {min(i + chunk, len(tickers))}/{len(tickers)}")
    return out
