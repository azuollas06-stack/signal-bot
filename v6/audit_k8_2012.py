"""AUDITAS: 2012 kohortos 8-K anomalija (V6.2 lentelėje `k8_total_365d` ~4 × didesnis už EDGAR full-index; 2013–2021 – sutampa
≥ 99 %). Keliems CIK: per-CIK submissions → V5 8-K kodas, full-index pagal ketvirčius. Tik kūrimo 2012; H1 neliečiama.

  python -m v6.audit_k8_2012 --out out_audit/k8_2012_diag.json
"""
import argparse
import json
import os

import pandas as pd

from .audit_a1_diag import get, k8_now, submissions
from .h1_guard import SealedReadGuard, is_sealed

CIKS = [1308161, 936402, 1101215, 1335190]
PANEL = os.getenv("V6_PANEL", "work_v6/v62_panel.csv.gz")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out_audit/k8_2012_diag.json")
    a = ap.parse_args(argv)
    res = {"ciks": {}}
    with SealedReadGuard() as g:
        p = pd.read_csv(PANEL, low_memory=False, usecols=["cik", "t", "year", "k8_total_365d", "k8_total_90d", "k8_any_3y"])
        fi = {}
        for q in (1, 2, 3, 4):
            txt = get(f"https://www.sec.gov/Archives/edgar/full-index/2012/QTR{q}/form.idx").content.decode("latin-1")
            lines = [l for l in txt.splitlines() if l.startswith("8-K ")]
            fi[q] = {"total_8k_lines": len(lines), "header": txt.splitlines()[:3]}
            for c in CIKS:
                fi[q][c] = sum(1 for l in lines if int(l.split()[-3]) == c)
        res["full_index_2012"] = {str(q): {k if isinstance(k, str) else str(k): v for k, v in d.items()} for q, d in fi.items()}
        from v5 import events_8k as E8
        for c in CIKS:
            m, ex = submissions(c)
            now, nev = k8_now(c, m, ex)
            ev = E8.parse_zip(f"/tmp/a1_sub_{c}.zip", [c], print)
            e12 = ev[(ev.filing_date >= "2012-01-01") & (ev.filing_date <= "2012-12-31")]
            res["ciks"][str(c)] = {"name": m.get("name"), "pages": len(ex), "panel_2012": p[(p.cik == c) & (p.year == 2012)].to_dict("records"),
                                   "api_now_k8_total_365d_2012": None, "events_2012": int(len(e12)),
                                   "events_2012_non_amend": int((~e12.amendment).sum()),
                                   "events_2012_unique_accession": int(e12.accession.nunique()),
                                   "events_2012_forms": e12.form.value_counts().to_dict(),
                                   "full_index_2012_by_q": {str(q): fi[q][c] for q in fi}}
            f = __import__("v5.event_features", fromlist=["compute"]).compute(ev, pd.DataFrame({"cik": [c], "t": ["2012-12-31"]}))
            res["ciks"][str(c)]["api_now_k8_total_365d_2012"] = float(f.iloc[0]["k8_total_365d"])
        res["sealed_opened"] = sorted(x for x in set(g.opened) if is_sealed(x))
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(res, open(a.out, "w"), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(res, ensure_ascii=False, default=str)[:3000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
