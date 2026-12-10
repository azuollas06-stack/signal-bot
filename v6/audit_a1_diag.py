"""AUDITAS (A1, tik kūrimo 2021 duomenys; H1 neliečiama): kodėl E3 2021 m. atkuriamumas nepraėjo.

1. CIK 1847590 (trūkstama 2021 eilutė): V6.2 lentelės eilutė + dabartiniai SEC submissions / companyfacts / Yahoo duomenys.
2. 8-K požymių skirtumai: V6.2 vertė (2026-12-06 bulk) ir E3 vertė (2026-12-10 bulk) lyginamos su
   (a) dabartiniu per-CIK SEC submissions JSON per tą patį V5 8-K kodą ir (b) EDGAR quarterly full-index (kanoninis pateikimų sąrašas).
3. `n_quarters_hist` kūrimo lentelėje: kiek eilučių turi 0 (= ateities faktų nulemtas 0; griežtas PIT – NaN).

Nieko nemoko, neprognozuoja, neatveria H1. Vykdoma `SealedReadGuard` viduje.
  python -m v6.audit_a1_diag --out out_audit/a1_sec_diag.json
"""
import argparse
import datetime as dt
import io
import json
import os
import time
import zipfile

import numpy as np
import pandas as pd
import requests

from .h1_guard import SealedReadGuard, is_sealed

PANEL = os.getenv("V6_PANEL", "work_v6/v62_panel.csv.gz")
E3_SUMMARY = "out_v6/h1_e3/e3_summary.json"
TARGETS = "out_v6/stage3/targets_v6.csv.gz"
MISSING_CIK = 1847590
T = "2021-12-31"
QUARTERS = [(y, q) for y in (2019, 2020, 2021) for q in (1, 2, 3, 4)]
NOT_ELIGIBLE = {"excluded_financial", "below_size_threshold", "size_unknown", "base_too_small", "incomplete_window"}


def headers():
    from v2 import sources as SRC
    return SRC._headers()


def get(url, tries=4):
    for i in range(tries):
        r = requests.get(url, headers=headers(), timeout=120)
        if r.status_code == 200:
            time.sleep(0.15)
            return r
        time.sleep(2 * (i + 1))
    r.raise_for_status()


def submissions(cik):
    m = get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json").json()
    ex = [get(f"https://data.sec.gov/submissions/{f['name']}").json() for f in (m.get("filings", {}).get("files") or [])]
    return m, ex


def k8_now(cik, m, ex):
    """Dabartinės 8-K požymių vertės tuo pačiu V5 kodu (E8.parse_zip + EF.compute), iš per-CIK JSON."""
    from v5 import event_features as EF
    from v5 import events_8k as E8
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(f"CIK{cik:010d}.json", json.dumps(m))
        for k, e in enumerate(ex, 1):
            z.writestr(f"CIK{cik:010d}-submissions-{k:03d}.json", json.dumps(e))
    p = f"/tmp/a1_sub_{cik}.zip"
    open(p, "wb").write(buf.getvalue())
    ev = E8.parse_zip(p, [cik], print)
    f = EF.compute(ev, pd.DataFrame({"cik": [cik], "t": [T]}))
    return {k: (None if pd.isna(v) else float(v)) for k, v in f.iloc[0].items()}, int(len(ev))


def full_index():
    """EDGAR full-index form.idx: 8-K ir 8-K/A pateikimai (cik, data, forma)."""
    rows = []
    for y, q in QUARTERS:
        txt = get(f"https://www.sec.gov/Archives/edgar/full-index/{y}/QTR{q}/form.idx").content.decode("latin-1")
        for line in txt.splitlines():
            if line.startswith("8-K ") or line.startswith("8-K/A "):
                tok = line.split()
                rows.append({"form": tok[0], "cik": int(tok[-3]), "date": tok[-2]})
    return pd.DataFrame(rows)


def idx_counts(idx, cik):
    t = pd.Timestamp(T)
    g = idx[(idx.cik == cik) & (idx.form == "8-K")]
    d = pd.to_datetime(g.date)
    return {"k8_total_365d": int(((d > t - pd.Timedelta(days=365)) & (d <= t)).sum()),
            "k8_total_90d": int(((d > t - pd.Timedelta(days=90)) & (d <= t)).sum()),
            "k8_any_3y": float(((d > t - pd.Timedelta(days=3 * 365)) & (d <= t)).any()),
            "amendments_365d": int(((pd.to_datetime(idx[(idx.cik == cik) & (idx.form == "8-K/A")].date) > t - pd.Timedelta(days=365))).sum())}


def missing_cik(panel):
    from v2 import universe as UV
    from v2 import settings as S2
    out = {"v62_row": panel[(panel.cik == MISSING_CIK) & (panel.year == 2021)][
        [c for c in ("cik", "t", "priced", "tic", "mcap", "public_float", "pfq", "szq", "sic", "sector_hist", "fin_class", "ttm_rev",
                     "n_quarters_hist", "listed_now") if c in panel]].to_dict("records")}
    m, ex = submissions(MISSING_CIK)
    info = UV.classify(m, ex, dt.date.today(), S2.NATIONAL_EXCHANGES)
    ok, iv = UV.listing_at(info, dt.date(2021, 12, 31))
    out["sec_now"] = {"name": m.get("name"), "tickers": m.get("tickers"), "exchanges": m.get("exchanges"), "sic": m.get("sic"),
                      "formerNames": m.get("formerNames"), "listed_at_2021_12_31": bool(ok), "interval": iv,
                      "intervals": info.get("intervals"), "ever_listed": info.get("ever_listed")}
    cf = get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{MISSING_CIK:010d}.json").json()
    pf = (cf.get("facts", {}).get("dei", {}).get("EntityPublicFloat", {}).get("units", {}).get("USD") or [])
    out["public_float_facts"] = [{k: x.get(k) for k in ("val", "end", "filed", "form")} for x in pf]
    tic = (out["v62_row"][0].get("tic") if out["v62_row"] else None) or ((m.get("tickers") or [None])[0])
    if isinstance(tic, str):
        try:
            from v2 import prices as PR
            px = PR.download_monthly([tic], log=lambda *a: None).get(tic)
            out["yahoo_now"] = {"ticker": tic, "rows": None if px is None else int(len(px)),
                                "first": None if px is None or not len(px) else str(px.index[0].date()),
                                "has_2021_12": bool(px is not None and (px.index <= pd.Timestamp(T)).any())}
        except Exception as e:
            out["yahoo_now"] = {"ticker": tic, "error": f"{type(e).__name__}: {e}"}
    return out


def n_quarters_dev(panel):
    T3 = pd.read_csv(TARGETS, low_memory=False, usecols=["cik", "t", "hg_biz_g12_v1__status"])
    d = panel[["cik", "t", "year", "n_quarters_hist"]].merge(T3, on=["cik", "t"], how="left")
    el = ~d["hg_biz_g12_v1__status"].isin(NOT_ELIGIBLE)
    by = {}
    for y, g in d.groupby("year"):
        e = el.loc[g.index]
        by[int(y)] = {"rows": int(len(g)), "zero": int((g.n_quarters_hist == 0).sum()), "nan": int(g.n_quarters_hist.isna().sum()),
                      "eligible": int(e.sum()), "eligible_zero": int(((g.n_quarters_hist == 0) & e).sum()),
                      "eligible_nan": int((g.n_quarters_hist.isna() & e).sum())}
    tot = {k: int(sum(v[k] for v in by.values())) for k in ("rows", "zero", "nan", "eligible", "eligible_zero", "eligible_nan")}
    q = d.n_quarters_hist.dropna()
    return {"by_year": by, "total": tot, "min_positive": float(q[q > 0].min()) if (q > 0).any() else None,
            "quantiles": {str(p): float(q.quantile(p)) for p in (0.01, 0.05, 0.5)}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out_audit/a1_sec_diag.json")
    a = ap.parse_args(argv)
    res = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "scope": "tik kūrimo 2021 / 2012–2021; H1 neliečiama"}
    with SealedReadGuard() as g:
        s = json.load(open(E3_SUMMARY))
        r = s["R1_R2_panel_2021"]
        panel = pd.read_csv(PANEL, low_memory=False)
        diffs = {}
        for c in r["failing_columns"]:
            for k, e3v, v62v in r["columns"][c].get("examples", []):
                diffs.setdefault(int(k.split("|")[0]), {})[c] = {"e3": e3v, "v62": v62v}
        res["e3_examples"] = {str(k): v for k, v in diffs.items()}
        res["missing_cik"] = missing_cik(panel)
        idx = full_index()
        res["full_index_rows_8k"] = int(len(idx))
        comp = {}
        for cik, cols in diffs.items():
            if not any(c.startswith("k8_") for c in cols):
                continue
            m, ex = submissions(cik)
            now, nev = k8_now(cik, m, ex)
            row = panel[(panel.cik == cik) & (panel.year == 2021)]
            v62 = {c: (None if row.empty or pd.isna(row.iloc[0][c]) else float(row.iloc[0][c])) for c in now if c in panel}
            comp[str(cik)] = {"name": m.get("name"), "pages": len(ex), "events_now": nev, "full_index": idx_counts(idx, cik),
                              "v62": {c: v62.get(c) for c in ("k8_total_365d", "k8_total_90d", "k8_any_3y")},
                              "api_now": {c: now.get(c) for c in ("k8_total_365d", "k8_total_90d", "k8_any_3y")},
                              "e3_examples": cols, "api_now_vs_v62_all_k8_diff": sorted(c for c in now if v62.get(c) != now.get(c))}
            fi = comp[str(cik)]["full_index"]["k8_total_365d"]
            comp[str(cik)]["matches_full_index_365d"] = {"v62": v62.get("k8_total_365d") == fi, "api_now": now.get("k8_total_365d") == fi}
        res["k8_comparison"] = comp
        res["n_quarters_hist_dev"] = n_quarters_dev(panel)
        res["guard"] = {"opened": len(set(g.opened)), "sealed_opened": sorted(p for p in set(g.opened) if is_sealed(p))}
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(res, open(a.out, "w"), ensure_ascii=False, indent=1, default=str)
    print(json.dumps({k: v for k, v in res.items() if k in ("k8_comparison", "n_quarters_hist_dev")}, ensure_ascii=False, default=str)[:4000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
