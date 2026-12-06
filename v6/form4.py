"""SEC Form 3/4/5 (Insider Transactions Data Sets) – V6.2 profiliavimui (savininko patvirtinta 2026-12-06: tik vidiniai tyrimai).

Šaltinis: https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/{YYYY}q{Q}_form345.zip (SEC, nemokama).
Kiekvienam ketvirčio failui įrašoma kilmė: URL, atsisiuntimo laikas (UTC), HTTP Last-Modified, dydis, SHA-256.

PIT: požymiui datai t naudojami tik pranešimai su FILING_DATE ≤ t (ne sandorio data). Duomenų rinkinys skelbiamas po ketvirčio,
bet kiekvienas Form 4 buvo viešas EDGAR'e pateikimo dieną – todėl taisyklė „filed ≤ t“ yra teisinga PIT riba.
Sandoriai: ne išvestiniai (NONDERIV_TRANS), kodai P (atviros rinkos pirkimas) ir S (pardavimas), tik direktoriai ir vadovai
(RPTOWNER_RELATIONSHIP turi „Director“ arba „Officer“). Pataisymai (4/A, 5/A) skaičiuojami kaip pranešimai, bet jų sandoriai
neįtraukiami (kad originalas ir pataisymas nebūtų skaičiuojami du kartus).
Trūkumas: jei emitentas iki t neturi nė vieno Form 3/4/5 pranešimo duomenų rinkinyje (nuo 2010 Q1) – visi požymiai NaN.
Kitaip 0 sandorių – tikras nulis (sandoriai privalomai deklaruojami per 2 darbo dienas).

  python -m v6.form4 --from 2010 --to 2021 --out work_f4
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import sys
import time
import zipfile

import numpy as np
import pandas as pd

URL = "https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/{y}q{q}_form345.zip"
FEATURES = ["f4_buyers_12m", "f4_sellers_12m", "f4_buy_n_12m", "f4_sell_n_12m", "f4_net_n_12m", "f4_net_value_pf_12m", "f4_any_buy_6m",
            "f4_filings_12m"]
DOCS = {"3", "4", "5", "3/A", "4/A", "5/A"}


def _read(z, name, cols):
    m = [n for n in z.namelist() if n.upper().endswith(name)]
    if not m:
        return None
    d = pd.read_csv(z.open(m[0]), sep="\t", dtype=str, usecols=lambda c: c.upper() in cols, on_bad_lines="skip", low_memory=False)
    d.columns = [c.upper() for c in d.columns]
    return d


def parse_quarter(path):
    """→ (pranešimai, sandoriai) DataFrame'ai iš vieno ketvirčio ZIP."""
    with zipfile.ZipFile(path) as z:
        sub = _read(z, "SUBMISSION.TSV", {"ACCESSION_NUMBER", "FILING_DATE", "ISSUERCIK", "DOCUMENT_TYPE"})
        own = _read(z, "REPORTINGOWNER.TSV", {"ACCESSION_NUMBER", "RPTOWNERCIK", "RPTOWNER_RELATIONSHIP"})
        tr = _read(z, "NONDERIV_TRANS.TSV", {"ACCESSION_NUMBER", "TRANS_CODE", "TRANS_SHARES", "TRANS_PRICEPERSHARE", "TRANS_DATE"})
    if sub is None or tr is None or own is None:
        raise ValueError("trūksta lentelių")
    sub = sub[sub.DOCUMENT_TYPE.isin(DOCS)].copy()
    sub["filing_date"] = pd.to_datetime(sub.FILING_DATE, errors="coerce", format="mixed")
    sub["cik"] = pd.to_numeric(sub.ISSUERCIK, errors="coerce")
    sub = sub.dropna(subset=["filing_date", "cik"])
    sub["cik"] = sub.cik.astype(int)
    filings = sub[["ACCESSION_NUMBER", "filing_date", "cik", "DOCUMENT_TYPE"]].rename(columns={"ACCESSION_NUMBER": "accession", "DOCUMENT_TYPE": "doc"})
    rel = own.groupby("ACCESSION_NUMBER").agg(rel=("RPTOWNER_RELATIONSHIP", lambda v: ",".join(map(str, v))),
                                              owner=("RPTOWNERCIK", "first"))
    tr = tr[tr.TRANS_CODE.isin(["P", "S"])].merge(rel, left_on="ACCESSION_NUMBER", right_index=True, how="left")
    tr = tr.merge(filings, left_on="ACCESSION_NUMBER", right_on="accession", how="inner")
    tr = tr[tr.rel.fillna("").str.contains("Director|Officer", case=False) & ~tr.doc.str.endswith("/A")]
    tr["value"] = pd.to_numeric(tr.TRANS_SHARES, errors="coerce") * pd.to_numeric(tr.TRANS_PRICEPERSHARE, errors="coerce")
    tr["kind"] = np.where(tr.TRANS_CODE == "P", "buy", "sell")
    tx = tr[["accession", "filing_date", "cik", "owner", "kind", "value"]]
    return filings, tx


def download(years, out, ua, log=print):
    import requests
    os.makedirs(out, exist_ok=True)
    prov, F, T = [], [], []
    for y in years:
        for q in (1, 2, 3, 4):
            url = URL.format(y=y, q=q)
            path = os.path.join(out, f"{y}q{q}_form345.zip")
            rec = {"quarter": f"{y}q{q}", "url": url}
            for attempt in range(4):
                try:
                    r = requests.get(url, headers={"User-Agent": ua}, timeout=240)
                    if r.ok and r.content[:2] == b"PK":
                        open(path, "wb").write(r.content)
                        rec.update(status="ok", http_last_modified=r.headers.get("Last-Modified"), bytes=len(r.content),
                                   sha256=hashlib.sha256(r.content).hexdigest(),
                                   downloaded_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
                        break
                    rec.update(status=f"HTTP {r.status_code}")
                except Exception as e:
                    rec.update(status=type(e).__name__)
                time.sleep(4 * (attempt + 1))
            time.sleep(0.25)                     # SEC fair access: ≤ 10 užklausų/s
            if rec.get("status") == "ok":
                try:
                    f, t = parse_quarter(path)
                    rec.update(filings=int(len(f)), transactions=int(len(t)),
                               filing_date_min=str(f.filing_date.min().date()) if len(f) else None,
                               filing_date_max=str(f.filing_date.max().date()) if len(f) else None)
                    F.append(f)
                    T.append(t)
                except Exception as e:
                    rec.update(status=f"parse_error: {type(e).__name__}: {e}"[:160])
                os.remove(path)
            prov.append(rec)
            log(f"  form345 {y}q{q}: {rec.get('status')} {rec.get('filings')} {rec.get('transactions')}")
    filings = pd.concat(F, ignore_index=True).drop_duplicates("accession") if F else pd.DataFrame(columns=["accession", "filing_date", "cik", "doc"])
    tx = pd.concat(T, ignore_index=True) if T else pd.DataFrame(columns=["accession", "filing_date", "cik", "owner", "kind", "value"])
    filings.to_csv(os.path.join(out, "form345_filings.csv.gz"), index=False)
    tx.to_csv(os.path.join(out, "form345_transactions.csv.gz"), index=False)
    json.dump({"source_id": "sec_insider_form345", "years": list(years), "quarters": prov,
               "rule": "FILING_DATE ≤ t; P/S; Director|Officer; be 4/A, 5/A sandorių"},
              open(os.path.join(out, "form345_provenance.json"), "w"), indent=1)
    return filings, tx, prov


def load(work):
    f = pd.read_csv(os.path.join(work, "form345_filings.csv.gz"), parse_dates=["filing_date"])
    t = pd.read_csv(os.path.join(work, "form345_transactions.csv.gz"), parse_dates=["filing_date"])
    p = json.load(open(os.path.join(work, "form345_provenance.json")))
    return f, t, p


def features(filings, tx, keys, data_start):
    """keys: DataFrame su cik, t, public_float (gali būti NaN). → požymiai tuo pačiu indeksu."""
    out = pd.DataFrame(np.nan, index=keys.index, columns=FEATURES)
    fb = {c: g.filing_date.values for c, g in filings.sort_values("filing_date").groupby("cik")}
    tb = {c: g for c, g in tx.groupby("cik")}
    ds = np.datetime64(pd.Timestamp(data_start))
    for idx, cik, t, pf in zip(keys.index, keys.cik, keys.t, keys.public_float):
        t = np.datetime64(pd.Timestamp(t))
        fd = fb.get(int(cik))
        if fd is None or not ((fd >= ds) & (fd <= t)).any():
            continue                                         # iki t nėra nė vieno pranešimo → nežinoma
        lo, lo6 = t - np.timedelta64(365, "D"), t - np.timedelta64(182, "D")
        n_f = int(((fd > lo) & (fd <= t)).sum())
        g = tb.get(int(cik))
        if g is not None:
            w = g[(g.filing_date.values > lo) & (g.filing_date.values <= t)]
        else:
            w = tx.iloc[:0]
        b, s_ = w[w.kind == "buy"], w[w.kind == "sell"]
        net = b.value.sum() - s_.value.sum()
        out.loc[idx] = [b.owner.nunique(), s_.owner.nunique(), len(b), len(s_), len(b) - len(s_),
                        (net / pf) if pf == pf and pf and pf > 0 else np.nan,
                        float((b.filing_date.values > lo6).any()), n_f]
    return out.astype(float)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="y0", type=int, default=2010)
    ap.add_argument("--to", dest="y1", type=int, default=2021)
    ap.add_argument("--out", default="work_f4")
    a = ap.parse_args(argv)
    ua = os.environ.get("SEC_USER_AGENT")
    if not ua:
        print("SEC_USER_AGENT nenurodytas", flush=True)
        return 2
    f, t, p = download(range(a.y0, a.y1 + 1), a.out, ua)
    ok = sum(1 for x in p if x.get("status") == "ok")
    print(f"baigta: ketvirčių ok {ok}/{len(p)}, pranešimų {len(f)}, sandorių {len(t)}", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
