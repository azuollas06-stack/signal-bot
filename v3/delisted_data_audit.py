"""Iš biržos išbrauktų įmonių duomenų auditas (empirinis, nemokami šaltiniai).

1. Kiek tuo metu biržoje buvusių įmonių neturi kainų (pagal metus, išėjimo tipą, dydį).
2. Istoriniai tickeriai: archyvuoti SEC failai company_tickers.json (Internet Archive / Wayback), CIK ↔ tickeris tam tikrą dieną.
   Tai TIKRAS SEC susiejimas, ne spėjimas pagal dabartinį tickerį.
3. Kainų šaltinių patikra imčiai: Yahoo (yfinance) ir Stooq. Tapatybės patikra: ar kainų istorija baigiasi prie SEC išbraukimo datos
   (jei tęsiasi > 6 mėn. – tickerį perėmė kita įmonė → „užteršta“), ar kaina × akcijos atitinka viešąją akcijų dalį.
4. Tiingo supported_tickers.zip (nemokami metaduomenys): ar tickeris su atitinkama pabaigos data egzistuoja (kainoms reikia rakto).
Rezultatai NĖRA įtraukiami į pagrindinį vertinimą (kainų koregavimo metodika neaiški) – tik aprėpties įvertinimas.
"""
import datetime as dt
import io
import json
import random
import time
import zipfile

import pandas as pd
import requests

from v2 import universe as UV

from . import features as FT
from . import settings as S

UA = {"User-Agent": "InvestAI research contact@example.com"}


def wayback_ticker_history(years=range(2016, 2025), log=print):
    """{cik: [(ticker, snapshot_date)]} iš archyvuotų SEC company_tickers.json."""
    hist, snaps = {}, []
    rows = []
    for attempt in range(4):
        try:
            r = requests.get("https://web.archive.org/cdx/search/cdx", params={"url": "www.sec.gov/files/company_tickers.json", "output": "json",
                             "fl": "timestamp,statuscode", "filter": "statuscode:200", "collapse": "timestamp:6"}, headers=UA, timeout=90)
            if r.ok:
                rows = r.json()[1:]
                break
            log(f"  wayback CDX HTTP {r.status_code} (bandymas {attempt + 1})")
        except Exception as e:
            log(f"  wayback CDX klaida (bandymas {attempt + 1}):", e)
        time.sleep(20 * (attempt + 1))
    by_year = {}
    for ts, _ in rows:
        y = int(ts[:4])
        if y in years and y not in by_year:
            by_year[y] = ts
    for y, ts in sorted(by_year.items()):
        try:
            r = requests.get(f"https://web.archive.org/web/{ts}id_/https://www.sec.gov/files/company_tickers.json", headers=UA, timeout=120)
            j = r.json()
        except Exception as e:
            log("  wayback snapshot klaida", ts, e)
            continue
        d = dt.date(int(ts[:4]), int(ts[4:6]), int(ts[6:8]))
        snaps.append(d.isoformat())
        for v in j.values():
            try:
                hist.setdefault(int(v["cik_str"]), []).append((str(v["ticker"]).upper().replace(".", "-"), d.isoformat()))
            except Exception:
                pass
        time.sleep(1)
    return hist, snaps


def stooq_monthly(ticker):
    try:
        r = requests.get(f"https://stooq.com/q/d/l/?s={ticker.lower()}.us&i=m", headers=UA, timeout=30)
        if not r.ok or not r.text.startswith("Date"):
            return None
        df = pd.read_csv(io.StringIO(r.text), parse_dates=["Date"]).set_index("Date")
        return df if len(df) else None
    except Exception:
        return None


def yahoo_monthly(ticker):
    try:
        import yfinance as yf
        df = yf.download(ticker, period="max", interval="1mo", auto_adjust=False, progress=False)
        if df is None or not len(df):
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.dropna(subset=["Close"])
        return df if len(df) else None
    except Exception:
        return None


def tiingo_meta(log=print):
    try:
        r = requests.get("https://apimedia.tiingo.com/docs/tiingo/daily/supported_tickers.zip", headers=UA, timeout=120)
        z = zipfile.ZipFile(io.BytesIO(r.content))
        df = pd.read_csv(z.open(z.namelist()[0]))
        return df
    except Exception as e:
        log("  tiingo metaduomenų klaida:", e)
        return None


def run(uni, facts, unp, diag, sample_n=300, log=print):
    res = {"generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")}
    # 1. Kas trūksta
    res["missing_by_year"] = {str(k): {"listed_pit": v["listed_pit"], "no_price": v["no_price"], "unpriced_eligible": v["unpriced_rows"],
                                       "priced": v["priced_rows"]} for k, v in diag.items()}
    if len(unp):
        u = unp[unp.year <= 2021]
        res["unpriced_eligible_by_exit_36m"] = u[u.exit_in_36m].exit_type_36m.value_counts().to_dict()
        res["unpriced_eligible_no_exit_36m"] = int((~u.exit_in_36m).sum())
        res["unpriced_by_status_now"] = u.status_now.value_counts().to_dict()
        cut = pd.cut(u.mcap, [0, 300e6, 2e9, 1e16], labels=["<300M", "0.3-2B", ">2B"])
        res["unpriced_by_size_public_float"] = {str(k): int(v) for k, v in cut.value_counts().items()}
    # 2. Istoriniai tickeriai
    hist, snaps = wayback_ticker_history(log=log)
    res["wayback_snapshots"] = snaps
    res["wayback_ciks"] = len(hist)
    missing_ciks = sorted(set(int(c) for c in unp.cik)) if len(unp) else []
    with_hist = [c for c in missing_ciks if c in hist]
    res["missing_ciks"] = len(missing_ciks)
    res["missing_with_historical_ticker"] = len(with_hist)
    res["missing_with_historical_ticker_share"] = round(len(with_hist) / max(1, len(missing_ciks)), 4)
    # 3. Kainų šaltinių patikra
    random.seed(S.SEED)
    smp = random.sample(with_hist, min(sample_n, len(with_hist)))
    tm = tiingo_meta(log)
    stats = {"sampled": len(smp), "yahoo_found": 0, "yahoo_ends_near_delisting": 0, "yahoo_continues_after_delisting": 0,
             "stooq_found": 0, "stooq_ends_near_delisting": 0, "stooq_continues_after_delisting": 0, "tiingo_ticker_with_matching_end": 0,
             "verified_public_float": 0}
    examples = []
    for k, cik in enumerate(smp):
        info = uni.get(cik) or {}
        ivs = [iv for iv in info.get("intervals", []) if iv.get("end")]
        if not ivs:
            continue
        end = dt.date.fromisoformat(ivs[-1]["end"])
        tick = sorted(hist[cik], key=lambda x: x[1])[-1][0]
        row = {"cik": cik, "ticker": tick, "sec_end": end.isoformat(), "exit": ivs[-1].get("exit")}
        for src, fn in (("yahoo", yahoo_monthly), ("stooq", stooq_monthly)):
            df = fn(tick)
            if df is None:
                continue
            stats[f"{src}_found"] += 1
            last = df.index[-1].date()
            gap = (last - end).days
            if abs(gap) <= 120:
                stats[f"{src}_ends_near_delisting"] += 1
                row[src] = "ends_near_delisting"
                if src == "yahoo" or "yahoo" not in row:
                    s = facts.get(cik)
                    pf = FT.known(s["inst"].get("public_float"), end, 500) if s else None
                    sh = FT.known(s["inst"].get("shares"), end, 400) if s else None
                    if pf and sh:
                        p = float(df["Close"].squeeze().loc[:pd.Timestamp(pf[0])].iloc[-1]) if len(df.loc[:pd.Timestamp(pf[0])]) else None
                        if p and 0.03 <= pf[1] / (p * sh[1]) <= 3:
                            stats["verified_public_float"] += 1
            elif gap > 180:
                stats[f"{src}_continues_after_delisting"] += 1
                row[src] = "continues_after_delisting (tikėtinai kita įmonė)"
        if tm is not None:
            m = tm[(tm.ticker.str.upper() == tick) & (tm.assetType == "Stock")]
            if len(m) and any(abs((pd.Timestamp(e).date() - end).days) <= 180 for e in m.endDate.dropna()):
                stats["tiingo_ticker_with_matching_end"] += 1
                row["tiingo"] = "matching_end_date"
        if len(examples) < 25:
            examples.append(row)
        if k % 50 == 0:
            log(f"  išbrauktų patikra: {k}/{len(smp)}")
    res["probe"] = stats
    res["probe_examples"] = examples
    if tm is not None:
        st = tm[tm.assetType == "Stock"]
        res["tiingo_us_stock_tickers"] = int(len(st))
        res["tiingo_ended_before_2026"] = int((pd.to_datetime(st.endDate, errors="coerce") < "2026-01-01").sum())
    return res


def conclusion(res):
    p = res.get("probe") or {}
    if not res.get("wayback_snapshots") or not p.get("sampled"):
        return ("Šiame paleidime patikra NEĮVYKDYTA: archyvuotų SEC tickerių sąrašų (web.archive.org) gauti nepavyko, todėl nebuvo ką tikrinti "
                "Yahoo / Stooq šaltiniuose. Tai ne įrodymas, kad nemokami šaltiniai netinka, o duomenų trūkumas – bus bandoma kitame paleidime. "
                "Iki tol išbrauktos įmonės į pagrindinį vertinimą neįtraukiamos; poveikis vertinamas delisted_sensitivity.py scenarijais.")
    n = max(1, p.get("sampled", 0))
    near = max(p.get("yahoo_ends_near_delisting") or 0, p.get("stooq_ends_near_delisting") or 0) / n
    hist = res.get("missing_with_historical_ticker_share") or 0
    eff = near * hist
    if eff < 0.3:
        return (f"Nemokamais šaltiniais patikimai atkurti pavyktų tik apie {eff * 100:.0f} % trūkstamų įmonių kainų "
                f"(istorinis tickeris – {hist * 100:.0f} %, iš jų kainos baigiasi prie išbraukimo – {near * 100:.0f} %). "
                "To neužtenka pašalinti išgyvenusiųjų šališkumą; be to, Stooq kainų koregavimo metodika nedokumentuota. "
                "Todėl šie duomenys į pagrindinį vertinimą neįtraukti; poveikis vertinamas delisted_sensitivity.py scenarijais.")
    return (f"Nemokamais šaltiniais galima atkurti apie {eff * 100:.0f} % trūkstamų įmonių kainų. Prieš įtraukiant reikia patikrinti "
            "kainų koregavimą ir tapatybę kiekvienai įmonei; šiame etape jie į pagrindinį vertinimą neįtraukti.")


def report_md(res):
    p = res.get("probe") or {}
    n = p.get("sampled", 0)
    L = ["# Išbrauktų įmonių duomenų aprėptis (delisted_coverage_report)", "",
         f"Sugeneruota {res.get('generated_at')}. Tai empirinis nemokamų šaltinių patikrinimas, NE pataisytas vertinimas.", "",
         "## 1. Kas trūksta (tuo metu biržoje, bet be kainų)", "",
         "| Metai | Biržoje | Be kainos | Iš jų tinkamos (viešoji dalis ≥ 30 mln. $) | Su kainomis |", "|---|---|---|---|---|"]
    for y, v in sorted((res.get("missing_by_year") or {}).items()):
        L.append(f"| {y} | {v['listed_pit']} | {v['no_price']} | {v['unpriced_eligible']} | {v['priced']} |")
    L += ["", f"Tinkamos be kainų (2012–2021), išėjusios per 36 mėn.: {res.get('unpriced_eligible_by_exit_36m')}; neišėjusios: {res.get('unpriced_eligible_no_exit_36m')}.",
          f"Dabartinė būsena: {res.get('unpriced_by_status_now')}. Dydis pagal viešąją akcijų dalį: {res.get('unpriced_by_size_public_float')}.", "",
          "## 2. Istoriniai tickeriai (archyvuoti SEC company_tickers.json)", "",
          f"Archyvo momentai: {', '.join(res.get('wayback_snapshots') or []) or 'nepavyko gauti'}. CIK archyve: {res.get('wayback_ciks')}.",
          f"Įmonių be kainų: {res.get('missing_ciks')}; turi istorinį SEC tickerį: {res.get('missing_with_historical_ticker')} "
          f"({(res.get('missing_with_historical_ticker_share') or 0) * 100:.1f} %). Archyvas prasideda ~2016 m., todėl anksčiau išbrauktos įmonės dažniausiai neaprėptos.", "",
          "## 3. Kainų šaltinių patikra (atsitiktinė imtis)", "",
          "| Šaltinis | Rasta | Baigiasi prie SEC išbraukimo (±120 d.) | Tęsiasi > 180 d. po išbraukimo (kita įmonė) |", "|---|---|---|---|",
          f"| Yahoo | {p.get('yahoo_found')}/{n} | {p.get('yahoo_ends_near_delisting')} | {p.get('yahoo_continues_after_delisting')} |",
          f"| Stooq | {p.get('stooq_found')}/{n} | {p.get('stooq_ends_near_delisting')} | {p.get('stooq_continues_after_delisting')} |", "",
          f"Tiingo metaduomenyse tickeris su atitinkančia pabaigos data: {p.get('tiingo_ticker_with_matching_end')}/{n} (kainoms reikia API rakto; nemokamas planas ribotas). "
          f"Tiingo JAV akcijų tickerių: {res.get('tiingo_us_stock_tickers')}, iš jų baigėsi iki 2026: {res.get('tiingo_ended_before_2026')}.",
          f"Tapatybė patvirtinta viešąja akcijų dalimi: {p.get('verified_public_float')}.", "",
          "## 4. Išvada", "", conclusion(res), "",
          "Rekomendacija: EODHD „EOD Historical Data – All World“ (~20 $/mėn.; išbraukti tickeriai, skaidymai, dividendai) arba Sharadar SEP + TICKERS "
          "(Nasdaq Data Link; turi išbraukimo datas ir lengviau susiejama su SEC). Užtenka vieno mėnesio prenumeratos istorijai atsisiųsti (asmeniniam naudojimui).", ""]
    return "\n".join(L)
