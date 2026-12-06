"""FRED / ALFRED makro serijos – tik vidiniam V6.2 profiliavimui (savininko patvirtinta 2026-12-06).

Kiekvienai serijai įrašoma: ID, pavadinimas, pirminis šaltinis, teisių žyma (FRED: „Public Domain: Citation Requested“,
„Copyrighted: Citation Required“ arba „Copyrighted: Pre-approval Required“), kaip žyma patikrinta, gavimo laikas (UTC),
atsakymo SHA-256, PIT taisyklė ir vintažų (ALFRED) būsena. Naudojamos TIK serijos, kurių teisių žyma patikrinta ir yra
„Public Domain“. Jokių viešų ar komercinių išvesčių. Joks šaltinis automatiškai netampa galutinio modelio požymiu.

Režimai:
  * API (jei yra aplinkos kintamasis FRED_API_KEY – nemokamas raktas): /fred/series, /fred/series/tags,
    /fred/series/observations su realtime_start=1776-07-04, realtime_end=9999-12-31 (ALFRED – visi vintažai).
    PIT: reikšmė datai t = naujausias stebėjimas (data ≤ t), kurio vintažas galiojo t (realtime_start ≤ t ≤ realtime_end).
  * Be rakto: serijos puslapis (teisių žymai) ir oficialus CSV atsisiuntimas (fredgraph.csv) – tik naujausias vintažas.
    Vintažai tikrinami bandant atsisiųsti CSV su vintage_date; jei nepavyksta – serija pažymima „PIT nepatikrinta“.
Raktas niekada neįrašomas į žurnalus ar rezultatus.

  python -m v6.fred --out work_fred
"""
import argparse
import datetime as dt
import hashlib
import io
import json
import os
import re
import sys
import time

import numpy as np
import pandas as pd

SERIES = {
    "DGS10": {"feature": "macro_rate10", "expect_source": "Board of Governors of the Federal Reserve System (H.15)", "freq": "D",
              "release_lag_days": 1},
    "DGS3MO": {"feature": "macro_rate3m", "expect_source": "Board of Governors of the Federal Reserve System (H.15)", "freq": "D",
               "release_lag_days": 1},
    "UNRATE": {"feature": "macro_unrate", "expect_source": "U.S. Bureau of Labor Statistics", "freq": "M", "release_lag_days": None},
}
NOT_USED = {"BAA10Y / AAA": "Moody's – autorių teisių saugoma (Copyrighted), nenaudojama",
            "USREC": "NBER recesijų datos paskelbiamos po kelių mėnesių – ateities informacija, nenaudojama"}
FEATURES = ["macro_rate10", "macro_rate3m", "macro_term_spread", "macro_unrate", "macro_unrate_chg12"]
API = "https://api.stlouisfed.org/fred/{ep}"
RIGHTS_RE = re.compile(r"(Public Domain:\s*Citation Requested|Copyrighted:\s*Citation Required|Copyrighted:\s*Pre-approval Required)", re.I)


def _now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _get(sess, url, params=None):
    r = sess.get(url, params=params, timeout=60)
    return r


def rights_from_tags(tags):
    """FRED žymų sąrašas → teisių žyma arba None."""
    for t in tags or []:
        n = (t.get("name") if isinstance(t, dict) else str(t)).lower()
        if n.startswith("public domain"):
            return "Public Domain: Citation Requested"
        if n.startswith("copyrighted"):
            return "Copyrighted: Pre-approval Required" if "pre-approval" in n else "Copyrighted: Citation Required"
    return None


def usable(rec):
    return bool(rec.get("rights_verified")) and (rec.get("rights_tag") or "").lower().startswith("public domain")


def fetch_api(sess, sid, key):
    rec = {"series_id": sid, "mode": "api", "retrieved_at": _now()}
    p = {"series_id": sid, "api_key": key, "file_type": "json"}
    m = _get(sess, API.format(ep="series"), p)
    m.raise_for_status()
    s = (m.json().get("seriess") or [{}])[0]
    rec.update(title=s.get("title"), units=s.get("units"), frequency=s.get("frequency"), last_updated=s.get("last_updated"),
               notes_excerpt=(s.get("notes") or "")[:400])
    tg = _get(sess, API.format(ep="series/tags"), p)
    tg.raise_for_status()
    tags = tg.json().get("tags") or []
    rec["tags"] = [t.get("name") for t in tags]
    rec["rights_tag"] = rights_from_tags(tags)
    rec["rights_verified"] = rec["rights_tag"] is not None
    rec["rights_method"] = "FRED API /fred/series/tags"
    rec["source_tag"] = next((t.get("name") for t in tags if t.get("group_id") == "src"), None)
    obs, off = [], 0
    while True:
        o = _get(sess, API.format(ep="series/observations"), {**p, "realtime_start": "1776-07-04", "realtime_end": "9999-12-31",
                                                             "observation_start": "2008-01-01", "limit": 100000, "offset": off})
        o.raise_for_status()
        j = o.json()
        batch = j.get("observations") or []
        obs += batch
        if len(batch) < 100000:
            break
        off += 100000
    raw = json.dumps(obs, sort_keys=True).encode()
    rec["sha256"] = hashlib.sha256(raw).hexdigest()
    d = pd.DataFrame(obs)
    if len(d):
        d["value"] = pd.to_numeric(d.value, errors="coerce")
        d = d.dropna(subset=["value"])
        d["series_id"] = sid
    rec["vintages"] = "alfred_realtime" if len(d) else "none"
    rec["pit_status"] = "alfred_vintages" if len(d) else "no_data"
    rec["n_vintages"] = int(d.realtime_start.nunique()) if len(d) else 0
    rec["first_realtime_start"] = str(d.realtime_start.min()) if len(d) else None
    return rec, d[["series_id", "date", "value", "realtime_start", "realtime_end"]] if len(d) else d


def fetch_public(sess, sid):
    """Be API rakto: teisių žyma iš serijos puslapio; naujausias vintažas iš oficialaus CSV atsisiuntimo; bandymas su vintage_date."""
    rec = {"series_id": sid, "mode": "public_download", "retrieved_at": _now()}
    pg = _get(sess, f"https://fred.stlouisfed.org/series/{sid}")
    rec["page_http"] = pg.status_code
    m = RIGHTS_RE.search(pg.text if pg.ok else "")
    rec["rights_tag"] = (m.group(1) if m else None)
    rec["rights_verified"] = rec["rights_tag"] is not None
    rec["rights_method"] = "FRED serijos puslapis (žyma tekste)"
    src = re.search(r"Source:\s*</[^>]+>\s*<[^>]+>([^<]{3,120})<", pg.text) if pg.ok else None
    rec["source_tag"] = src.group(1).strip() if src else None
    c = _get(sess, "https://fred.stlouisfed.org/graph/fredgraph.csv", {"id": sid, "cosd": "2008-01-01"})
    rec["csv_http"] = c.status_code
    d = pd.DataFrame()
    if c.ok and c.text[:20].lower().startswith(("observation_date", "date")):
        d = pd.read_csv(io.StringIO(c.text))
        d.columns = ["date", "value"]
        d["value"] = pd.to_numeric(d.value, errors="coerce")
        d = d.dropna(subset=["value"])
        d["series_id"] = sid
        d["realtime_end"] = "9999-12-31"
        if SERIES[sid]["freq"] == "D":
            # H.15 rinkos palūkanos praktiškai nekoreguojamos – prielaida „paskelbta kitą dieną, nekeista“ (NEPATIKRINTA vintažais)
            d["realtime_start"] = (pd.to_datetime(d.date) + pd.Timedelta(days=1)).dt.strftime("%Y-%m-%d")
            rec["pit_status"] = "assumed_unrevised_not_verified"
        else:
            d["realtime_start"] = rec["retrieved_at"][:10]      # tik naujausias vintažas → istorinėms datoms reikšmės nėra
            rec["pit_status"] = "latest_vintage_only_not_pit"
        rec["sha256"] = hashlib.sha256(c.content).hexdigest()
    # vintažų patikra (ALFRED): ar CSV su vintage_date grąžina kitokią (ankstesnę) versiją
    v = _get(sess, "https://alfred.stlouisfed.org/graph/alfredgraph.csv", {"id": sid, "vintage_date": "2016-01-15", "cosd": "2014-01-01",
                                                                         "coed": "2015-12-31"})
    rec["alfred_csv_http"] = v.status_code
    rec["vintages"] = "alfred_csv_available" if v.ok and "," in v.text[:200] else "not_available"
    rec["vintage_probe_head"] = v.text[:120] if v.ok else None
    rec["n_vintages"] = 1
    return rec, d


def value_at(obs, sid, t, lag_days=None):
    """PIT reikšmė datai t: (reikšmė, stebėjimo data, vintažo pradžia) arba (None, ...)."""
    t = pd.Timestamp(t)
    d = obs[obs.series_id == sid]
    if not len(d):
        return None, None, None
    rs, re_ = pd.to_datetime(d.realtime_start), pd.to_datetime(d.realtime_end.replace("9999-12-31", "2262-01-01"))
    od = pd.to_datetime(d.date)
    ok = (rs <= t) & (re_ >= t) & (od <= t - pd.Timedelta(days=lag_days or 0))
    w = d[ok.values]
    if not len(w):
        return None, None, None
    i = pd.to_datetime(w.date).values.argmax()
    r = w.iloc[i]
    return float(r.value), str(r.date), str(r.realtime_start)


def features_for_dates(obs, meta, dates):
    """{data: {požymis: reikšmė}} tik naudojamoms serijoms (teisės patikrintos, Public Domain)."""
    ok = {sid for sid, m in meta.items() if usable(m)}
    out = {}
    for t in dates:
        f = {k: None for k in FEATURES}
        info = {}
        for sid, cfg in SERIES.items():
            if sid not in ok:
                continue
            v, od, rs = value_at(obs, sid, t, cfg["release_lag_days"])
            f[cfg["feature"]] = v
            info[sid] = {"obs_date": od, "vintage_start": rs}
        if f["macro_rate10"] is not None and f["macro_rate3m"] is not None:
            f["macro_term_spread"] = f["macro_rate10"] - f["macro_rate3m"]
        if f["macro_unrate"] is not None and "UNRATE" in info:
            # pokytis per 12 mėn. – ta pati t žinoma versija (vintažas), stebėjimas prieš 12 mėn.
            od = pd.Timestamp(info["UNRATE"]["obs_date"]) - pd.DateOffset(months=12)
            d = obs[(obs.series_id == "UNRATE")]
            rs, re_ = pd.to_datetime(d.realtime_start), pd.to_datetime(d.realtime_end.replace("9999-12-31", "2262-01-01"))
            w = d[((rs <= pd.Timestamp(t)) & (re_ >= pd.Timestamp(t)) & (pd.to_datetime(d.date) == od)).values]
            if len(w):
                f["macro_unrate_chg12"] = f["macro_unrate"] - float(w.value.iloc[0])
        out[str(pd.Timestamp(t).date())] = {"features": f, "provenance": info}
    return out


def main(argv=None):
    import requests
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="work_fred")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    key = os.environ.get("FRED_API_KEY") or ""
    sess = requests.Session()
    sess.headers["User-Agent"] = os.environ.get("SEC_USER_AGENT") or "investai-v6-research"
    meta, frames = {}, []
    for sid in SERIES:
        try:
            rec, d = fetch_api(sess, sid, key) if key else fetch_public(sess, sid)
        except Exception as e:
            msg = str(e).replace(key, "***") if key else str(e)
            rec, d = {"series_id": sid, "mode": "api" if key else "public_download", "error": f"{type(e).__name__}: {msg}"[:200],
                      "rights_verified": False, "retrieved_at": _now()}, pd.DataFrame()
        rec["usable"] = usable(rec)
        meta[sid] = rec
        if len(d):
            frames.append(d)
        print(sid, {k: rec.get(k) for k in ("mode", "rights_tag", "rights_verified", "vintages", "n_vintages", "error")}, flush=True)
        time.sleep(1)
    obs = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["series_id", "date", "value", "realtime_start", "realtime_end"])
    obs.to_csv(os.path.join(a.out, "fred_obs.csv.gz"), index=False)
    json.dump({"api_key_present": bool(key), "series": meta, "not_used": NOT_USED, "generated": _now()},
              open(os.path.join(a.out, "fred_meta.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
