"""Klientų koncentracijos ir skolų grąžinimo grafiko duomenų aprėpties auditas.

1) SEC companyfacts (jau naudojamas, PIT pagal `filed`) – TIK nedimensiniai faktai. Klientų koncentracija dažniausiai
   pateikiama su dimensijomis (CustomerAxis, ConcentrationRiskByBenchmarkAxis), todėl čia jos gali beveik nebūti.
2) SEC „Financial Statement and Notes“ duomenų rinkinys (vienas naujausias laikotarpis) – su dimensijomis (`segments`):
   matuojama, ar dimensinė informacija iš viso prieinama ir kokiai daliai įmonių.
Rezultatas – tik aprėptis; reikšmės požymiais netampa šiame etape.
"""
import datetime as dt
import io
import re
import zipfile

import numpy as np
import pandas as pd

FAMILIES = {
    "customer_concentration": re.compile(r"^(ConcentrationRiskPercentage\d*|ConcentrationRiskCreditRisk.*|.*MajorCustomer.*)$"),
    "debt_maturity": re.compile(r"^LongTermDebtMaturitiesRepaymentsOfPrincipal.*$"),
    "lease_maturity": re.compile(r"^LesseeOperatingLeaseLiabilityPaymentsDue.*$"),
    "purchase_obligations": re.compile(r"^(UnrecordedUnconditionalPurchaseObligation.*|PurchaseObligation.*)$"),
}
PERIODIC = ("10-K", "10-Q", "10-K/A", "10-Q/A")
SIZE_BUCKETS = [(0, 3e8, "< 300 mln."), (3e8, 2e9, "0,3–2 mlrd."), (2e9, 1e16, "> 2 mlrd.")]


def scan_company(cf, years):
    """Vienos įmonės faktai: {šeima: {metai: (ar yra, žymų rinkinys)}}, viešosios dalies reikšmės metų pabaigoje (PIT)."""
    facts = (cf.get("facts") or {})
    gaap = facts.get("us-gaap") or {}
    fam_years = {f: {} for f in FAMILIES}
    for tag, body in gaap.items():
        fam = next((f for f, rx in FAMILIES.items() if rx.match(tag)), None)
        if not fam:
            continue
        for unit_vals in (body.get("units") or {}).values():
            for v in unit_vals:
                if v.get("form") not in PERIODIC or not v.get("filed"):
                    continue
                y = int(v["filed"][:4])
                if y in years:
                    fam_years[fam].setdefault(y, set()).add(tag)
    pf = []
    for v in ((facts.get("dei") or {}).get("EntityPublicFloat") or {}).get("units", {}).get("USD", []):
        if v.get("filed") and v.get("end"):
            pf.append((v["end"], v["filed"], float(v["val"])))
    pf_at = {}
    for y in years:
        ts = f"{y}-12-31"
        known = [p for p in pf if p[1] <= ts and p[0] <= ts]
        if known:
            e, _, val = max(known)
            age = (dt.date(y, 12, 31) - dt.date.fromisoformat(e)).days
            if age <= 600:   # viešoji dalis – birželio 30 d., skelbiama kitų metų 10-K → ~550 d. metų pabaigoje
                pf_at[y] = (val, age)
    return fam_years, pf_at


def scan_zip(zip_path, ciks, years, listed_at, min_pf=30e6, log=print):
    """listed_at(cik, year) → bool (PIT listingas metų pabaigoje). Grąžina aprėpties lentelę."""
    import orjson
    rows = []
    with zipfile.ZipFile(zip_path) as z:
        names = {int(n[3:13]): n for n in z.namelist() if n.startswith("CIK") and n.endswith(".json")}
        for k, cik in enumerate(ciks):
            n = names.get(cik)
            if not n:
                continue
            try:
                cf = orjson.loads(z.read(n))
            except Exception:
                continue
            fam, pf = scan_company(cf, years)
            for y in years:
                if not listed_at(cik, y) or pf.get(y, (0, 0))[0] < min_pf:
                    continue
                r = {"cik": cik, "year": y, "pf": pf[y][0], "pf_age_days": pf[y][1]}
                for f in FAMILIES:
                    r[f] = y in fam[f]
                    r[f + "_tags"] = ",".join(sorted(fam[f].get(y, ())))
                rows.append(r)
            if k % 2000 == 0:
                log(f"  XBRL aprėptis: {k}/{len(ciks)}")
    return pd.DataFrame(rows)


def summarize(cov):
    if not len(cov):
        return {}
    out = {"eligible_company_years": int(len(cov)), "by_year": {}, "by_size": {}, "top_tags": {},
           "pf_age_over_500_share": round(float((cov.pf_age_days > 500).mean()), 4)}
    for y, g in cov.groupby("year"):
        out["by_year"][int(y)] = {"eligible": int(len(g)), **{f: round(float(g[f].mean()), 4) for f in FAMILIES}}
    for lo, hi, lab in SIZE_BUCKETS:
        g = cov[(cov.pf >= lo) & (cov.pf < hi)]
        if len(g):
            out["by_size"][lab] = {"eligible": int(len(g)), **{f: round(float(g[f].mean()), 4) for f in FAMILIES}}
    for f in FAMILIES:
        tags = pd.Series([t for s in cov[f + "_tags"] for t in s.split(",") if t]).value_counts().head(8)
        out["top_tags"][f] = {k: int(v) for k, v in tags.items()}
    return out


# ---------------------------------------------------------------- dimensiniai duomenys (Financial Statement and Notes)
FSN_BASE = "https://www.sec.gov/files/dera/data/financial-statement-notes-data-sets/"


def fsn_candidates(today):
    """Pirmiausia ketvirtiniai rinkiniai su daugiausia metinių 10-K (I ketv.), tada naujausi mėnesiniai."""
    out = [FSN_BASE + f"{y}q1_notes.zip" for y in (2025, 2024)]
    d = dt.date(today.year, today.month, 1)
    for k in range(2, 10):
        m = (d.month - k - 1) % 12 + 1
        y = d.year + (d.month - k - 1) // 12
        out.append(FSN_BASE + f"{y}_{m:02d}_notes.zip")
    return out


def fsn_audit(get, today, universe_ciks, log=print):
    """get(url) → kelias į atsisiųstą failą arba None. Pirmas pavykęs rinkinys analizuojamas."""
    import os
    tried = []
    for url in fsn_candidates(today):
        path = get(url)
        tried.append({"url": url, "ok": path is not None, "bytes": os.path.getsize(path) if path else 0})
        if not path:
            continue
        try:
            z = zipfile.ZipFile(path)
            names = {n.lower(): n for n in z.namelist()}
            sub = pd.read_csv(z.open(names["sub.tsv"]), sep="\t", usecols=["adsh", "cik", "form"], dtype=str, on_bad_lines="skip")
            sub = sub[sub.form.isin(PERIODIC)]
            keep = []
            for ch in pd.read_csv(z.open(names["num.tsv"]), sep="\t", usecols=lambda c: c in ("adsh", "tag", "dimh", "dimn"), dtype=str,
                                  chunksize=500_000, on_bad_lines="skip"):
                ch = ch[ch.tag.str.match(r"^(ConcentrationRiskPercentage\d*|LongTermDebtMaturitiesRepaymentsOfPrincipal.*)$", na=False)]
                keep.append(ch)
            num = pd.concat(keep) if keep else pd.DataFrame(columns=["adsh", "tag", "dimh", "dimn"])
            # dimensijos – atskiroje lentelėje dim.tsv (dimhash → segments)
            need = set(num.dimh.dropna())
            dims = []
            for ch in pd.read_csv(z.open(names["dim.tsv"]), sep="\t", usecols=lambda c: c in ("dimhash", "segments"), dtype=str,
                                  chunksize=500_000, on_bad_lines="skip"):
                dims.append(ch[ch.dimhash.isin(need)])
            dim = pd.concat(dims) if dims else pd.DataFrame(columns=["dimhash", "segments"])
            num = num.merge(dim.drop_duplicates("dimhash"), left_on="dimh", right_on="dimhash", how="left")
            num["segments"] = num.segments.where(pd.to_numeric(num.dimn, errors="coerce").fillna(0) > 0)
            num = num.merge(sub, on="adsh")
            num["cik"] = num.cik.astype(int)
            filers = sub.cik.astype(int)
            uni = filers[filers.isin(universe_ciks)]
            conc = num[num.tag.str.startswith("ConcentrationRisk")]
            conc_cust = conc[conc.segments.fillna("").str.contains("Customer", case=False)]
            debt = num[num.tag.str.startswith("LongTermDebtMaturities")]
            res = {"source": url, "periodic_filers": int(filers.nunique()), "universe_filers": int(uni.nunique()),
                   "concentration_any_share": round(float(conc.cik[conc.cik.isin(uni)].nunique() / max(1, uni.nunique())), 4),
                   "concentration_customer_dim_share": round(float(conc_cust.cik[conc_cust.cik.isin(uni)].nunique() / max(1, uni.nunique())), 4),
                   "concentration_nondim_share": round(float(conc[conc.segments.isna()].cik.pipe(lambda s: s[s.isin(uni)]).nunique() / max(1, uni.nunique())), 4),
                   "debt_maturity_share": round(float(debt.cik[debt.cik.isin(uni)].nunique() / max(1, uni.nunique())), 4),
                   "example_segments": conc_cust.segments.dropna().head(5).tolist()}
            log(f"  FSN: {url} – koncentracija su klientų dimensija {res['concentration_customer_dim_share']:.1%}")
            return {"status": "ok", "tried": tried, "path": path, **res}
        except Exception as e:
            tried[-1]["error"] = f"{type(e).__name__}: {e}"[:160]
    return {"status": "nepavyko gauti nė vieno rinkinio", "tried": tried}
