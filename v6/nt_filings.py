"""Vėlavimo pranešimai (NT 10-K, NT 10-Q ir jų /A) iš SEC submissions – PIT pagal pateikimo datą.

Požymiai datai t (langas (t − 365 d., t]): nt_10k_365d, nt_any_365d. Įmonė be submissions įrašo → NaN; kitaip 0 – tikras nulis.
"""
import zipfile

import numpy as np
import pandas as pd

FEATURES = ["nt_10k_365d", "nt_any_365d"]


def _rows(cik, block):
    forms = block.get("form") or []
    dates = block.get("filingDate") or []
    for i, f in enumerate(forms):
        if f and f.startswith("NT 10-") and i < len(dates):
            yield cik, f, dates[i]


def parse_zip(zip_path, ciks):
    import orjson
    want = {f"CIK{int(c):010d}" for c in ciks}
    rows, seen = [], set()
    with zipfile.ZipFile(zip_path) as z:
        for n in z.namelist():
            if n[:13] not in want or not n.endswith(".json"):
                continue
            try:
                j = orjson.loads(z.read(n))
            except Exception:
                continue
            cik = int(n[3:13])
            seen.add(cik)
            block = ((j.get("filings") or {}).get("recent") or {}) if "-submissions-" not in n else j
            rows.extend(_rows(cik, block))
    d = pd.DataFrame(rows, columns=["cik", "form", "filing_date"])
    d["filing_date"] = pd.to_datetime(d.filing_date, errors="coerce")
    return d.dropna(subset=["filing_date"]).drop_duplicates(), seen


def features(nt, seen, keys):
    out = pd.DataFrame(np.nan, index=keys.index, columns=FEATURES)
    by = {c: g for c, g in nt.groupby("cik")}
    for idx, cik, t in zip(keys.index, keys.cik, keys.t):
        if int(cik) not in seen:
            continue
        t = pd.Timestamp(t)
        g = by.get(int(cik))
        if g is None:
            out.loc[idx] = [0.0, 0.0]
            continue
        w = g[(g.filing_date <= t) & (g.filing_date > t - pd.Timedelta(days=365))]
        out.loc[idx] = [float(w.form.str.startswith("NT 10-K").sum()), float(len(w))]
    return out
