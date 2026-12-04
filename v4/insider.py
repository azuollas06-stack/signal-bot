"""SEC Form 3/4/5 („Insider Transactions Data Sets“) – insider sandorių požymiai ir aprėpties auditas.

Šaltinis: https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/{YYYY}q{Q}_form345.zip (nemokamas, viešas).
PIT: naudojama tik FILING_DATE ≤ t. Atveriami tik atviros rinkos pirkimai (TRANS_CODE = P) ir pardavimai (S) ne išvestinėmis
priemonėmis, atlikti direktorių ar vadovų (RPTOWNER_RELATIONSHIP turi „Director“ arba „Officer“).
Emitentas identifikuojamas ISSUERCIK – tickerių susiejimas nereikalingas.
"""
import datetime as dt
import io
import os
import time
import zipfile

import numpy as np
import pandas as pd
import requests

URL = "https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/{y}q{q}_form345.zip"


def _read(z, name, cols):
    match = [n for n in z.namelist() if n.upper().endswith(name)]
    if not match:
        return None
    df = pd.read_csv(z.open(match[0]), sep="\t", dtype=str, usecols=lambda c: c.upper() in cols, on_bad_lines="skip", low_memory=False)
    df.columns = [c.upper() for c in df.columns]
    return df


def download(years, work, ua, log=print):
    """Atsisiunčia ketvirčius; grąžina (sandoriai DataFrame, auditas)."""
    os.makedirs(os.path.join(work, "insider"), exist_ok=True)
    frames, audit = [], {"quarters_ok": [], "quarters_failed": {}}
    for y in years:
        for q in (1, 2, 3, 4):
            if dt.date(y, 3 * q, 1) > dt.date.today():
                continue
            path = os.path.join(work, "insider", f"{y}q{q}.zip")
            if not os.path.exists(path):
                ok = False
                for attempt in range(3):
                    try:
                        r = requests.get(URL.format(y=y, q=q), headers={"User-Agent": ua}, timeout=180)
                        if r.ok and r.content[:2] == b"PK":
                            open(path, "wb").write(r.content)
                            ok = True
                            break
                        audit["quarters_failed"][f"{y}q{q}"] = f"HTTP {r.status_code}"
                    except Exception as e:
                        audit["quarters_failed"][f"{y}q{q}"] = f"{type(e).__name__}"
                    time.sleep(3 * (attempt + 1))
                time.sleep(0.3)
                if not ok:
                    continue
            try:
                with zipfile.ZipFile(path) as z:
                    sub = _read(z, "SUBMISSION.TSV", {"ACCESSION_NUMBER", "FILING_DATE", "ISSUERCIK", "DOCUMENT_TYPE"})
                    own = _read(z, "REPORTINGOWNER.TSV", {"ACCESSION_NUMBER", "RPTOWNERCIK", "RPTOWNER_RELATIONSHIP"})
                    tr = _read(z, "NONDERIV_TRANS.TSV", {"ACCESSION_NUMBER", "TRANS_CODE", "TRANS_SHARES", "TRANS_PRICEPERSHARE",
                                                         "TRANS_ACQUIRED_DISP_CD", "TRANS_DATE"})
                if sub is None or tr is None:
                    audit["quarters_failed"][f"{y}q{q}"] = "trūksta lentelių"
                    continue
                sub = sub[sub.DOCUMENT_TYPE.isin(["3", "4", "5", "4/A", "5/A", "3/A"])]
                filings = sub[["ACCESSION_NUMBER", "FILING_DATE", "ISSUERCIK"]].copy()
                filings["kind"] = "filing"
                tr = tr[tr.TRANS_CODE.isin(["P", "S"])]
                if own is not None:
                    rel = own.groupby("ACCESSION_NUMBER").agg(rel=("RPTOWNER_RELATIONSHIP", lambda v: ",".join(map(str, v))),
                                                              owner=("RPTOWNERCIK", "first"))
                    tr = tr.merge(rel, left_on="ACCESSION_NUMBER", right_index=True, how="left")
                else:
                    tr["rel"], tr["owner"] = "", None
                tr = tr.merge(sub[["ACCESSION_NUMBER", "FILING_DATE", "ISSUERCIK"]], on="ACCESSION_NUMBER", how="inner")
                tr = tr[tr.rel.fillna("").str.contains("Director|Officer", case=False)]
                tr["value"] = pd.to_numeric(tr.TRANS_SHARES, errors="coerce") * pd.to_numeric(tr.TRANS_PRICEPERSHARE, errors="coerce")
                tr["kind"] = np.where(tr.TRANS_CODE == "P", "buy", "sell")
                frames.append(tr[["FILING_DATE", "ISSUERCIK", "owner", "value", "kind"]])
                frames.append(filings[["FILING_DATE", "ISSUERCIK", "kind"]].drop_duplicates())
                audit["quarters_ok"].append(f"{y}q{q}")
            except Exception as e:
                audit["quarters_failed"][f"{y}q{q}"] = f"{type(e).__name__}: {e}"[:120]
        log(f"  insider {y}: ok {len(audit['quarters_ok'])}, nepavyko {len(audit['quarters_failed'])}")
    if not frames:
        return pd.DataFrame(columns=["date", "cik", "owner", "value", "kind"]), audit
    d = pd.concat(frames, ignore_index=True)
    d["date"] = pd.to_datetime(d.FILING_DATE, errors="coerce", format="mixed", dayfirst=False)
    d["cik"] = pd.to_numeric(d.ISSUERCIK, errors="coerce")
    d = d.dropna(subset=["date", "cik"])
    d["cik"] = d.cik.astype(int)
    audit["rows"] = int(len(d))
    audit["buys"] = int((d.kind == "buy").sum())
    audit["sells"] = int((d.kind == "sell").sum())
    return d[["date", "cik", "owner", "value", "kind"]], audit


def features(ins, rows):
    """rows: DataFrame su cik, t, mcap. Grąžina požymius tuo pačiu indeksu + 'ins_has_filings' (aprėpčiai)."""
    out = pd.DataFrame(index=rows.index, columns=["ins_buyers12", "ins_buy_val12_mcap", "ins_net_val12_mcap", "ins_any_buy6",
                                                  "ins_has_filings"], dtype=float)
    if ins is None or not len(ins):
        return out
    by = {c: g for c, g in ins.groupby("cik")}
    for idx, r in rows.iterrows():
        g = by.get(int(r.cik))
        t = pd.Timestamp(r.t)
        if g is None:
            out.loc[idx] = [0, 0, 0, 0, 0]
            continue
        w12 = g[(g.date <= t) & (g.date > t - pd.Timedelta(days=365))]
        w6 = w12[w12.date > t - pd.Timedelta(days=182)]
        has = float(len(w12) > 0)
        b, s_ = w12[w12.kind == "buy"], w12[w12.kind == "sell"]
        mc = r.mcap if r.mcap and r.mcap > 0 else np.nan
        out.loc[idx] = [b.owner.nunique(), b.value.sum() / mc, (b.value.sum() - s_.value.sum()) / mc, float(len(w6[w6.kind == "buy"]) > 0), has]
    return out.astype(float)
