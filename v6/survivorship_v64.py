"""V6.4 išlikimo ir tikslų šališkumo tyrimas (be mokymo). Įvestys: užšaldyti V6.3 tikslai (SHA tikrinamas) ir V6.2 lentelė
(artefaktas, SHA tikrinamas) – dydis, sektorius, listingas šiandien ir požymiai vienmačiams zondams.

  python -m v6.survivorship_v64     # → out_v6/stage4/survivorship.json, targets_v6_states_v64.csv.gz

Pirminės V6.3 etiketės nekeičiamos. `status_v64` – išvestinė būsena: exit_in_window išskaidomas pagal išėjimo tipą
(acquired_unknown ir kt.). Jautrumo scenarijai – tik ribos (bounds), niekada nesujungiami su pirminiu rinkiniu.
"""
import datetime as dt
import json
import os
import sys

import numpy as np
import pandas as pd

from . import profile as P
from . import validation_v64 as V

OUT = os.path.join(os.getenv("V6_OUT", "out_v6"), "stage4")
PANEL = os.getenv("V6_PANEL", "work_v6/v62_panel.csv.gz")
PANEL_SHA = "133511da044e7b8262fbb846337d692eedabc54b75d6860972078f18eb6eefe9"
TIDS = ["hg_biz_g12_v1", "hg_biz_g36_v1", "hg_biz_g60_v1", "qv_q12_v1", "qv_q36_v1", "qv_q60_v1", "qv_deterioration36_v1"]
RISK = {"qv_deterioration36_v1"}
NOT_ELIGIBLE = {"excluded_financial", "below_size_threshold", "size_unknown", "base_too_small", "incomplete_window"}
EXIT_STATE = {"acquired": "acquired_unknown", "bankrupt": "bankrupt_exit", "went_private": "private_exit", "delisted_other": "delisted_other_exit"}
r4 = P.r4


def status_v64(status, exit_type):
    if status != "exit_in_window":
        return status
    return EXIT_STATE.get(exit_type if isinstance(exit_type, str) else "", "unknown_exit")


def bounds(x, tid):
    """Pozityvų dalies ribos tarp tinkamų (eligible) eilučių, kai nežinomos būsenos priskiriamos 0 arba 1 (Manski)."""
    lab, st = x[tid], x[f"{tid}__status_v64"]
    known = lab.notna()
    out = {"complete_only": r4(lab[known].mean()) if known.any() else None}
    for name, mask in (("acquired_unknown", st == "acquired_unknown"), ("all_unknown", ~known)):
        n = len(x)
        base_pos = float((lab == 1).sum())
        out[f"{name}_as_0"] = r4(base_pos / max(1, int(known.sum() + mask.sum())))
        out[f"{name}_as_1"] = r4((base_pos + mask.sum()) / max(1, int(known.sum() + mask.sum())))
    bk = st == "bankrupt_exit"
    val = 1.0 if tid in RISK else 0.0
    out["bankrupt_scenario"] = r4((float((lab == 1).sum()) + (bk.sum() if val == 1 else 0)) / max(1, int(known.sum() + bk.sum())))
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    T = V.load_targets()
    if V.sha256(PANEL) != PANEL_SHA:
        raise ValueError("V6.2 lentelės SHA nesutampa")
    panel = pd.read_csv(PANEL, low_memory=False)
    fs = json.load(open("out_v6/stage2/feature_set_v6.json"))
    feats = fs["sets"]["fund_v6_tree"]
    d = T.merge(panel[["cik", "t", "pfq", "szq", "sector_hist", "listed_now", "public_float"] + feats], on=["cik", "t"], how="left", validate="1:1")
    res = {"stage": "V6.4", "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "targets_sha": V.TARGETS_V63_SHA,
           "panel_sha": PANEL_SHA, "feature_set_sha": V.FEATURE_SET_SHA, "rows": int(len(d)), "targets": {}}
    d = pd.concat([d, pd.DataFrame({f"{tid}__status_v64": [status_v64(s, e) for s, e in zip(d[f"{tid}__status"], d[f"{tid}__exit_type"])]
                                    for tid in TIDS}, index=d.index)], axis=1)
    for tid in TIDS:
        x = d[~d[f"{tid}__status"].isin(NOT_ELIGIBLE)].copy()
        avail = (x[f"{tid}__status"] == "complete").astype(float)
        x["_avail"] = avail
        r = {"eligible_rows": int(len(x)), "status_v64": x[f"{tid}__status_v64"].value_counts().to_dict(),
             "acquired_unknown_share_of_eligible": r4((x[f"{tid}__status_v64"] == "acquired_unknown").mean()),
             "bounds": bounds(x, tid)}
        for col in ("priced", "year", "pfq", "sector_hist"):
            g = {}
            for k, y in x.groupby(col, dropna=False):
                g[str(k)] = {"n": int(len(y)), "available": r4(y._avail.mean()), "acquired_unknown": r4((y[f"{tid}__status_v64"] == "acquired_unknown").mean()),
                             "positive_rate": r4(y[tid].mean()) if y[tid].notna().any() else None, "bounds": bounds(y, tid)}
            r[f"by_{col}"] = g
        # ar pilnos etiketės palankios išlikusioms
        r["listed_now_share"] = {"eligible": r4(x.listed_now.mean()), "complete": r4(x.loc[avail == 1, "listed_now"].mean())}
        a = P.auc(x.listed_now.values, avail.values) if x.listed_now.nunique() > 1 and avail.nunique() > 1 else None
        r["availability_auc_listed_now"] = r4(max(a, 1 - a)) if a is not None else None
        # ar etiketės buvimas nuspėjamas iš istorinių požymių (vienmačiai, metų viduje, be mokymo)
        pr = {}
        for f in feats:
            if x[f].notna().sum() < 50:
                continue
            v, vs = P.within_year_auc(x[["year", "_avail", f]], "_avail", f)
            m = pd.DataFrame({"year": x.year, "_avail": x._avail, "_m": x[f].isna().astype(float)})
            mv, _ = P.within_year_auc(m, "_avail", "_m") if 0 < m._m.mean() < 1 else (None, None)
            pr[f] = {"value": v, "value_signed": vs, "missing": mv}
        top = sorted(((max(p["value"] or 0, p["missing"] or 0), f) for f, p in pr.items()), reverse=True)
        r["availability_probes"] = {"n_features": len(pr), "n_above_0_65": sum(1 for s, _ in top if s > 0.65),
                                    "n_above_0_60": sum(1 for s, _ in top if s > 0.60), "top10": [(f, s, pr[f]) for s, f in top[:10]]}
        # COVID: 2020–2021 prieš 2012–2019, standartizuota pagal 2012–2019 dydžio × sektoriaus sudėtį
        c = x[x[tid].notna()].copy()
        early, late = c[c.year <= 2019], c[c.year >= 2020]
        if len(late) and len(early):
            c["cell"] = c.pfq.astype(str) + "|" + c.sector_hist.astype(str)
            w = c[c.year <= 2019].cell.value_counts(normalize=True)
            lr = c[c.year >= 2020].groupby("cell")[tid].mean()
            common = w.index.intersection(lr.index)
            std = float((w[common] * lr[common]).sum() / w[common].sum()) if len(common) else None
            r["covid"] = {"rate_2012_2019": r4(early[tid].mean()), "rate_2020_2021": r4(late[tid].mean()),
                          "rate_2020_2021_standardized_to_2012_2019_mix": r4(std), "cells_weight_covered": r4(float(w[common].sum()))}
        res["targets"][tid] = r
    out = d[["cik", "t", "year"] + [f"{t}__status_v64" for t in TIDS]]
    p = os.path.join(OUT, "targets_v6_states_v64.csv.gz")
    out.to_csv(p, index=False, compression={"method": "gzip", "mtime": 0})
    res["states_file"] = {"path": p, "sha256": V.sha256(p), "note": "išvestinės būsenos; V6.3 etiketės nekeistos"}
    json.dump(res, open(os.path.join(OUT, "survivorship.json"), "w"), ensure_ascii=False, indent=1, default=str)
    print("baigta", p, res["states_file"]["sha256"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
