"""AUDITAS (8-K šaltinio stabilumas, tik kūrimo 2012–2021 eilutės): V6.2 lentelės `k8_total_365d` / `k8_total_90d` / `k8_any_3y`
lyginami su EDGAR quarterly full-index (kanoniniu, nekintamu pateikimų sąrašu; tik forma „8-K“, be pataisų, pagal pateikimo datą).
Tikslas – išmatuoti, kiek mokymo eilučių 8-K skaičiai skiriasi nuo kanoninio šaltinio (A1 radinys: V6.2 bulk submissions
2026-12-06 kai kuriems bendrai teikiantiems emitentams pateikė per mažai 8-K). Nieko nemoko, H1 neliečia.

  python -m v6.audit_k8_fullindex --out out_audit/k8_fullindex_dev.json
"""
import argparse
import datetime as dt
import json
import os

import numpy as np
import pandas as pd

from .audit_a1_diag import get
from .h1_guard import SealedReadGuard, is_sealed

PANEL = os.getenv("V6_PANEL", "work_v6/v62_panel.csv.gz")
QUARTERS = [(y, q) for y in range(2008, 2022) for q in (1, 2, 3, 4)]


QC = {}


def _parse(txt):
    """form.idx: po brūkšnių eilutės – fiksuoto pločio įrašai; forma – pirmas žodis, CIK – trečias nuo galo, data – antra nuo galo.
    Patikrinama, ar failas pilnas (paskutinė eilutė – failo kelias)."""
    lines = txt.splitlines()
    try:
        start = next(i for i, l in enumerate(lines) if l.startswith("-----")) + 1
    except StopIteration:
        return [], {"no_separator": True}
    rows, forms = [], {}
    for l in lines[start:]:
        tok = l.split()
        if len(tok) < 4:
            continue
        forms[tok[0]] = forms.get(tok[0], 0) + 1
        if tok[0] == "8-K":
            rows.append((int(tok[-3]), tok[-2]))
    last = lines[-1] if lines else ""
    return rows, {"records": sum(forms.values()), "n_8k": len(rows), "last_line_ok": last.strip().endswith(".txt"),
                  "top_forms": sorted(forms.items(), key=lambda x: -x[1])[:3]}


def index_8k():
    rows = []
    for y, q in QUARTERS:
        for attempt in range(3):
            txt = get(f"https://www.sec.gov/Archives/edgar/full-index/{y}/QTR{q}/form.idx").content.decode("latin-1")
            r, qc = _parse(txt)
            qc["bytes"], qc["attempt"] = len(txt), attempt + 1
            if r and qc.get("last_line_ok"):
                break
        QC[f"{y}Q{q}"] = qc
        rows += r
    return pd.DataFrame(rows, columns=["cik", "date"]).assign(date=lambda d: pd.to_datetime(d.date))


def counts(idx, keys):
    by = {c: np.sort(g.date.values.astype("datetime64[D]")) for c, g in idx.groupby("cik")}
    out = []
    for c, t in zip(keys.cik, keys.t):
        T = np.datetime64(t, "D")
        a = by.get(int(c), np.array([], dtype="datetime64[D]"))
        n = lambda w: int(np.searchsorted(a, T, "right") - np.searchsorted(a, T - np.timedelta64(w, "D"), "right"))
        out.append((n(365), n(90), float(n(3 * 365) > 0)))
    return pd.DataFrame(out, columns=["fi_365", "fi_90", "fi_any3"], index=keys.index)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out_audit/k8_fullindex_dev_v2.json")
    a = ap.parse_args(argv)
    feats = set()
    for v in json.load(open("out_v6/h1_models/feature_lists.json")).values():
        feats |= set(v["features"])
    with SealedReadGuard() as g:
        p = pd.read_csv(PANEL, low_memory=False, usecols=["cik", "t", "year", "k8_total_365d", "k8_total_90d", "k8_any_3y"])
        idx = index_8k()
        c = pd.concat([p, counts(idx, p)], axis=1)
        res = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "rows": int(len(c)), "index_8k_rows": int(len(idx)),
               "model_features": {f: f in feats for f in ("k8_total_365d", "k8_total_90d", "k8_any_3y")}, "by_year": {}}
        for y, z in c.groupby("year"):
            d365 = z.k8_total_365d - z.fi_365
            res["by_year"][int(y)] = {"rows": int(len(z)), "k8_total_365d_mismatch": int((d365 != 0).sum()),
                                      "panel_lower": int((d365 < 0).sum()), "panel_higher": int((d365 > 0).sum()),
                                      "k8_total_90d_mismatch": int((z.k8_total_90d != z.fi_90).sum()),
                                      "k8_any_3y_mismatch": int((z.k8_any_3y != z.fi_any3).sum()),
                                      "abs_diff_365_p99": float(d365.abs().quantile(0.99))}
        tot = {k: int(sum(v[k] for v in res["by_year"].values())) for k in ("rows", "k8_total_365d_mismatch", "panel_lower", "panel_higher",
                                                                          "k8_total_90d_mismatch", "k8_any_3y_mismatch")}
        res["total"] = tot
        big = c.assign(d=c.k8_total_365d - c.fi_365)
        res["largest_365d_mismatches"] = big.reindex(big.d.abs().sort_values(ascending=False).index).head(15)[
            ["cik", "t", "k8_total_365d", "fi_365"]].to_dict("records")
        res["index_quality"] = QC
        res["index_complete"] = all(v.get("n_8k", 0) > 0 and v.get("last_line_ok") for v in QC.values())
        res["sealed_opened"] = sorted(x for x in set(g.opened) if is_sealed(x))
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(res, open(a.out, "w"), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(res["total"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
