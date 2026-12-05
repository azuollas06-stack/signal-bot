"""Klientų koncentracija iš SEC „Financial Statement and Notes“ (FS&Notes) dimensinių duomenų.

Kiekvienas rinkinys (ketvirtis) apdorojamas atskirai (GitHub matrix job), rezultatas – ataskaitų lygio lentelė:
  cik, adsh, forma, pateikimo data (filed), priėmimo laikas (accepted), ataskaitinio laikotarpio pabaiga (period), SIC,
  rev_top1_pct, rev_n_ge10, rev_named_sum, rev_unnamed_max, ar_top1_pct, supplier_disclosed, disclosure,
  kilmė: n_pct_rows, n_amount_rows, n_scaled.

Klasifikacija (iš dimensijų, ne iš spėjimų):
  ConcentrationRiskByBenchmark – pajamos (Revenue/Sales) ar gautinos sumos (Receivable), kita – „other“;
  ConcentrationRiskByType – klientų (Customer), kredito (Credit), tiekėjų (Supplier/Vendor) koncentracija;
  kliento narys – ašis, kurios pavadinime yra „Customer“ (pvz., MajorCustomers=CustomerA).
Dvigubas skaičiavimas: vienam (ataskaita, etalonas, tipas, klientas) – viena reikšmė (didžiausia iš lygiaverčių žymų).
Trūkstami duomenys niekada nelaikomi nuliu: būsena „disclosed“ / „filed_no_disclosure“ / „no_data“.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import zipfile

import numpy as np
import pandas as pd

BASE = "https://www.sec.gov/files/dera/data/financial-statement-notes-data-sets/"
PERIODIC = ("10-K", "10-K/A", "10-Q", "10-Q/A", "10-KT", "10-KT/A")
ANNUAL = ("10-K", "10-K/A", "10-KT", "10-KT/A")
PCT_TAGS = ("ConcentrationRiskPercentage1", "ConcentrationRiskPercentage2")
REV_TAGS = ("RevenueFromContractWithCustomerExcludingAssessedTax", "RevenueFromContractWithCustomerIncludingAssessedTax", "Revenues",
            "SalesRevenueNet", "SalesRevenueGoodsNet", "SalesRevenueServicesNet", "RevenuesNetOfInterestExpense")
MAX_AGE_DAYS = 550


def urls_for_year(y):
    return [BASE + f"{y}q{q}_notes.zip" for q in (1, 2, 3, 4)]


def monthly_fallback(url):
    """Jei ketvirtinio rinkinio nėra (404) – tie patys mėnesiai mėnesiniais failais."""
    name = url.rsplit("/", 1)[-1]
    y, q = int(name[:4]), int(name[5])
    return [BASE + f"{y}_{m:02d}_notes.zip" for m in range(3 * q - 2, 3 * q + 1)]


def parse_segments(s):
    out = {}
    for part in str(s or "").split(";"):
        if "=" in part:
            a, m = part.split("=", 1)
            out[a.strip()] = m.strip()
    return out


def bench_class(seg):
    b = seg.get("ConcentrationRiskByBenchmark")
    if not b:
        return "unknown"
    if re.search(r"receivable", b, re.I):
        return "receivable"
    if re.search(r"revenue|sales", b, re.I):
        return "revenue"
    return "other"


def type_class(seg):
    t = seg.get("ConcentrationRiskByType")
    if t:
        if re.search(r"customer", t, re.I):
            return "customer"
        if re.search(r"supplier|vendor|purchase", t, re.I):
            return "supplier"
        if re.search(r"credit", t, re.I):
            return "credit"
        return "other"
    return "customer" if customer_member(seg) else "unknown"


def customer_member(seg):
    for a, m in seg.items():
        if a != "ConcentrationRiskByType" and re.search(r"customer", a, re.I):
            return m
    return None


def scale_pct(v):
    """Procentai turi būti dalimis (0,35). 1 < v ≤ 100 → v/100 (pažymima); kitos reikšmės – netinkamos (None)."""
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None, False
    if 0 <= v <= 1:
        return v, False
    if 1 < v <= 100:
        return v / 100, True
    return None, False


def process_zip(path, log=print):
    """Vienas FS&Notes rinkinys → ataskaitų lygio lentelė + statistika."""
    z = zipfile.ZipFile(path)
    names = {n.lower(): n for n in z.namelist()}
    sub = pd.read_csv(z.open(names["sub.tsv"]), sep="\t", dtype=str, on_bad_lines="skip",
                      usecols=lambda c: c in ("adsh", "cik", "name", "sic", "form", "period", "filed", "accepted"))
    sub = sub[sub.form.isin(PERIODIC)].copy()
    keep_adsh = set(sub.adsh)
    parts = []
    for ch in pd.read_csv(z.open(names["num.tsv"]), sep="\t", dtype=str, chunksize=500_000, on_bad_lines="skip",
                          usecols=lambda c: c in ("adsh", "tag", "ddate", "qtrs", "uom", "dimh", "dimn", "value")):
        ch = ch[ch.tag.isin(PCT_TAGS + REV_TAGS) & ch.adsh.isin(keep_adsh)]
        if len(ch):
            parts.append(ch)
    num = pd.concat(parts) if parts else pd.DataFrame(columns=["adsh", "tag", "ddate", "qtrs", "uom", "dimh", "dimn", "value"])
    need = set(num.dimh.dropna())
    dims = []
    for ch in pd.read_csv(z.open(names["dim.tsv"]), sep="\t", dtype=str, chunksize=500_000, on_bad_lines="skip",
                          usecols=lambda c: c in ("dimhash", "segments")):
        dims.append(ch[ch.dimhash.isin(need)])
    dim = pd.concat(dims).drop_duplicates("dimhash") if dims else pd.DataFrame(columns=["dimhash", "segments"])
    num = num.merge(dim, left_on="dimh", right_on="dimhash", how="left")
    num["n_dim"] = pd.to_numeric(num.dimn, errors="coerce").fillna(0)
    num["segments"] = num.segments.where(num.n_dim > 0)
    num = num.merge(sub[["adsh", "period"]], on="adsh", how="left")
    num = num[num.ddate == num.period]                       # tik ataskaitinio laikotarpio reikšmės
    num["qtrs_i"] = pd.to_numeric(num.qtrs, errors="coerce").fillna(0).astype(int)
    stats = {"file": os.path.basename(path), "periodic_filings": int(len(sub)), "num_rows_kept": int(len(num))}
    return summarize_filings(sub, num, stats), stats


def summarize_filings(sub, num, stats=None):
    stats = stats if stats is not None else {}
    recs = {}
    # procentinės žymos
    pct = num[num.tag.isin(PCT_TAGS)]
    n_scaled = n_invalid = 0
    for adsh, tag, seg_s, val, q in zip(pct.adsh, pct.tag, pct.segments, pct.value, pct.qtrs_i):
        seg = parse_segments(seg_s)
        v, scaled = scale_pct(val)
        if v is None:
            n_invalid += 1
            continue
        n_scaled += int(scaled)
        key = (adsh, bench_class(seg), type_class(seg), customer_member(seg))
        cur = recs.get(key)
        if cur is None or (q, v) > (cur[1], cur[0]):
            recs[key] = (v, q, "pct")
    # sumos pagal klientą → dalis nuo bendrų pajamų (tos pačios ataskaitos, to paties laikotarpio, be dimensijų)
    rev = num[num.tag.isin(REV_TAGS)]
    tot = {}
    for adsh, tag, q, val, nd in zip(rev.adsh, rev.tag, rev.qtrs_i, rev.value, rev.n_dim):
        if nd == 0:
            try:
                fv = float(val)
            except (TypeError, ValueError):
                continue
            k = (adsh, q)
            pri = REV_TAGS.index(tag)
            if k not in tot or pri < tot[k][1]:
                tot[k] = (fv, pri)
    n_amount = 0
    for adsh, tag, seg_s, val, q, nd in zip(rev.adsh, rev.tag, rev.segments, rev.value, rev.qtrs_i, rev.n_dim):
        if nd == 0:
            continue
        seg = parse_segments(seg_s)
        mem = customer_member(seg)
        if not mem or len(seg) > 2:                          # tik kliento ašis (± koncentracijos tipas), be kitų sluoksnių
            continue
        t = tot.get((adsh, q))
        try:
            amt = float(val)
        except (TypeError, ValueError):
            continue
        if not t or t[0] <= 0 or amt < 0 or amt > t[0] * 1.0001:
            continue
        key = (adsh, "revenue", "customer", mem)
        if key in recs and recs[key][2] == "pct":
            continue                                          # procentas pirmenybinis – nedubliuojama
        n_amount += 1
        cur = recs.get(key)
        v = amt / t[0]
        if cur is None or (q, v) > (cur[1], cur[0]):
            recs[key] = (v, q, "amount")
    stats.update({"pct_scaled": n_scaled, "pct_invalid": n_invalid, "amount_rows_used": n_amount})
    by = {}
    for (adsh, b, ty, mem), (v, q, src) in recs.items():
        by.setdefault(adsh, []).append((b, ty, mem, v, src))
    rows = []
    for _, s in sub.iterrows():
        items = by.get(s.adsh, [])
        rc = [v for b, ty, mem, v, src in items if b == "revenue" and ty == "customer" and mem]
        ru = [v for b, ty, mem, v, src in items if b == "revenue" and ty == "customer" and not mem]
        ar = [v for b, ty, mem, v, src in items if b == "receivable" and ty in ("customer", "credit")]
        rows.append({"cik": int(s.cik), "adsh": s.adsh, "form": s.form, "sic": s.get("sic"),
                     "filed": pd.to_datetime(s.filed, format="%Y%m%d", errors="coerce"),
                     "accepted": s.get("accepted"), "period": pd.to_datetime(s.period, format="%Y%m%d", errors="coerce"),
                     "rev_top1_pct": max(rc) if rc else np.nan, "rev_n_ge10": sum(1 for v in rc if v >= 0.10) if rc else np.nan,
                     "rev_named_sum": min(1.0, sum(rc)) if rc else np.nan, "rev_unnamed_max": max(ru) if ru else np.nan,
                     "ar_top1_pct": max(ar) if ar else np.nan,
                     "supplier_disclosed": any(ty == "supplier" for b, ty, mem, v, src in items),
                     "any_conc_item": bool(items), "disclosure": bool(rc or ru),
                     "n_pct_items": sum(1 for x in items if x[4] == "pct"), "n_amount_items": sum(1 for x in items if x[4] == "amount")})
    return pd.DataFrame(rows)


def features(filings, keys, max_age=MAX_AGE_DAYS):
    """PIT: imamos tik ataskaitos, pateiktos ≤ t ir ne seniau kaip max_age d. Naujausias metinis pranešimas ir vėlesni
    ketvirtiniai; naujausias su atskleidimu. Būsenos: disclosed / filed_no_disclosure / no_data (trūksta – ne 0)."""
    f = filings.dropna(subset=["filed"]).sort_values(["cik", "filed", "adsh"], kind="mergesort")
    by = {c: g for c, g in f.groupby("cik")}
    cols = ["conc_rev_top1", "conc_rev_n10", "conc_rev_named_sum", "conc_rev_unnamed", "conc_ar_top1", "conc_age_days"]
    out = pd.DataFrame(np.nan, index=keys.index, columns=cols)
    status = []
    for idx, cik, t in zip(keys.index, keys.cik, keys.t):
        t = pd.Timestamp(t)
        g = by.get(int(cik))
        if g is None:
            status.append("no_data")
            continue
        w = g[(g.filed <= t) & (g.filed > t - pd.Timedelta(days=max_age))]
        if not len(w):
            status.append("no_data")
            continue
        ann = w[w.form.isin(ANNUAL)]
        cand = w[w.filed >= ann.filed.max()] if len(ann) else w
        disc = cand[cand.disclosure.astype(bool) | cand.ar_top1_pct.notna()]       # pajamų ARBA gautinų sumų koncentracija
        if not len(disc):
            status.append("filed_no_disclosure")
            continue
        r = disc.iloc[-1]
        out.loc[idx, cols] = [r.rev_top1_pct, r.rev_n_ge10, r.rev_named_sum, r.rev_unnamed_max, r.ar_top1_pct, (t - r.filed).days]
        status.append("disclosed")
    out["conc_status"] = status
    return out


def coverage(filings, keys_with_feats):
    """Aprėptis pagal metus, dydį ir sektorių (keys_with_feats: year, size_bucket, sector, conc_status)."""
    k = keys_with_feats
    res = {}
    for col in ("year", "size_bucket", "sector"):
        if col in k:
            res[f"by_{col}"] = {str(v): {"n": int(len(g)), **{s: round(float((g.conc_status == s).mean()), 4)
                                                            for s in ("disclosed", "filed_no_disclosure", "no_data")}}
                                for v, g in k.groupby(col)}
    f = filings.copy()
    f["year"] = f.filed.dt.year
    res["filings_by_year"] = {int(y): {"periodic": int(len(g)), "with_any_concentration_item": round(float(g.any_conc_item.mean()), 4),
                                       "with_customer_revenue_disclosure": round(float(g.disclosure.mean()), 4)}
                              for y, g in f.groupby("year")}
    return res


def main():
    """Matrix job: python -m v5.fsn_concentration --year 2015 --out work_fsn"""
    import requests
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--out", default="work_fsn")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    from v5 import store as ST
    ua = os.getenv("SEC_USER_AGENT") or "InvestAI research"
    frames, raws, stats = [], [], []
    queue = list(urls_for_year(a.year))
    while queue:
        url = queue.pop(0)
        path = os.path.join(a.out, url.rsplit("/", 1)[-1])
        ok = False
        for attempt in range(3):
            try:
                with requests.get(url, headers={"User-Agent": ua}, stream=True, timeout=1800) as r:
                    if r.status_code == 200:
                        with open(path + ".part", "wb") as fh:
                            for b in r.iter_content(1 << 20):
                                fh.write(b)
                        os.replace(path + ".part", path)
                        ok = True
                        break
                    if r.status_code == 404 and "q" in os.path.basename(path)[4:6]:
                        queue = monthly_fallback(url) + queue
                        stats.append({"file": os.path.basename(path), "note": "404 – bandomi mėnesiniai failai"})
                    else:
                        stats.append({"file": os.path.basename(path), "error": f"HTTP {r.status_code}"})
                    break
            except Exception as e:
                stats.append({"file": os.path.basename(path), "error": type(e).__name__})
        if not ok:
            continue
        raws.append({"source": "sec_fsn", "name": os.path.basename(path), "sha256": ST.sha256_file(path), "bytes": os.path.getsize(path),
                     "url": url, "retrieved_at": ST.now(), "license": "SEC EDGAR – vieši duomenys"})
        try:
            df, st = process_zip(path)
            frames.append(df)
            stats.append(st)
            print(st, flush=True)
        except Exception as e:
            stats.append({"file": os.path.basename(path), "error": f"{type(e).__name__}: {e}"[:200]})
        os.remove(path)
    out = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    sha = ST.write_csv_gz(out, os.path.join(a.out, f"fsn_conc_{a.year}.csv.gz"), ("cik", "filed", "adsh")) if len(out) else None
    json.dump({"year": a.year, "raws": raws, "stats": stats, "rows": int(len(out)), "content_sha256": sha},
              open(os.path.join(a.out, f"fsn_conc_{a.year}.json"), "w"), indent=1, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
