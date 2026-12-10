"""V6.5b papildomas APRAŠOMASIS rodiklis: bendras (eilutėmis pasvertas) out-of-fold AUC iš jau išsaugotų V6.5b prognozių.

Savininko leidimas 2026-12-10 (sprendimas 2). Modeliai nemokomi ir V6.5b nepaleidžiamas iš naujo – skaitomos tik paleidimo
48500743738 prognozės (artefaktai `v65b-pred-*`). Bendras AUC jokio priėmimo sprendimo nekeičia; pagrindinis rodiklis lieka metų vidurkis.
H1 duomenys nenaudojami (tik 2012–2021 kohortos; `load_data` tai tikrina).

Kontrolė: tame pačiame rinkinyje perskaičiuotas metų vidurkis turi sutapti su `results_v65b.json` (|Δ| ≤ 1e-4); kitaip – klaida.
Etalonai: tik nemokomi (taisyklės), su V6.5b mokyme parinktu ženklu iš `results_v65b.json`; parsimoninis logit nepateikiamas,
nes jo balams reikėtų iš naujo mokyti (draudžiama).

  python -m v6.pooled_v65b   # → out_v6/stage5b/pooled_auc_v65b.json; žurnalas
"""
import hashlib
import json
import os
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from . import experiments_v65b as X

SOURCE_RUN = 48500743738
RULES = {"A": ["last_growth", "accel", "size"], "B": ["quality_rule", "fcf_margin_rule", "piotroski"]}
TOL = 1e-4


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def describe(f, score="score"):
    """Bendras AUC / PR-AUC (visos eilutės kartu), bendras AUC iš metų procentilių (pašalina balų skalės skirtumus tarp metų)
    ir metų vidurkis (kontrolė)."""
    y, s = f._y.values, f[score].values
    r = f.groupby("year")[score].rank(pct=True).values
    per = {int(Y): float(roc_auc_score(g._y, g[score])) for Y, g in f.groupby("year") if 0 < g._y.sum() < len(g)}
    return {"n": int(len(f)), "pos": int(y.sum()), "pooled_auc": X.r4(roc_auc_score(y, s)), "pooled_prauc": X.r4(average_precision_score(y, s)),
            "pooled_auc_year_ranked": X.r4(roc_auc_score(y, r)), "annual_mean_auc": X.r4(np.mean(list(per.values()))), "per_year_auc": {k: X.r4(v) for k, v in per.items()}}


def compute(pred_dir=X.WORK, d=None, meta=None, results_path=os.path.join(X.OUT, "results_v65b.json")):
    meta = meta or X.feature_meta()
    d = X.load_data(meta=meta) if d is None else d
    assert d.year.between(2012, 2021).all()                     # jokių H1 kohortų
    R = json.load(open(results_path))
    out = {"stage": "V6.5b papildomas", "label": "APRAŠOMASIS – priėmimo sprendimų nekeičia", "source_run": SOURCE_RUN,
           "source_results_commit": R.get("code_commit"), "generated": X.now(), "targets": {}}
    for tid, fam in X.TARGETS.items():
        RT = R["targets"][tid]
        years = RT["test_years"]
        el = X.eligible(d, tid)
        ev = el[el.year.isin(years) & (el[f"{tid}__status"] == "complete") & el[tid].notna()].copy()
        ev["_y"] = ev[tid].astype(int)
        T = {"test_years": years, "prevalence_by_year": {int(Y): X.r4(g._y.mean()) for Y, g in ev.groupby("year")},
             "models": {}, "baselines": {}, "files": {}, "notes": []}
        for algo in X.ALGOS:
            p = os.path.join(pred_dir, f"pred_{tid}_{algo}.csv.gz")
            if not os.path.exists(p):
                T["models"][algo] = {"status": "missing_predictions"}
                continue
            T["files"][algo] = {"sha256": sha_file(p), "rows": int(sum(1 for _ in pd.read_csv(p, usecols=["variant"]).itertuples()))}
            P = pd.read_csv(p)
            P = P[P.variant == "main"][["cik", "t", "score"]]
            f = ev.merge(P, on=["cik", "t"], how="inner", validate="1:1")
            if len(f) != len(ev):
                T["models"][algo] = {"status": "incomplete_predictions", "matched": len(f), "expected": len(ev)}
                continue
            r = describe(f)
            ref = RT["algorithms"][algo]["summary"]["auc"]
            r["annual_mean_auc_reported"] = ref
            r["consistency_ok"] = bool(abs(r["annual_mean_auc"] - ref) <= TOL)
            if not r["consistency_ok"]:
                raise ValueError(f"{tid}/{algo}: perskaičiuotas metų vidurkis {r['annual_mean_auc']} ≠ {ref}")
            r["pooled_minus_annual_mean"] = X.r4(r["pooled_auc"] - r["annual_mean_auc"])
            T["models"][algo] = r
        for b in RULES[fam]:
            sign = RT["baselines"][b]["sign_by_year"]
            parts = []
            for Y, g in ev.groupby("year"):
                s = X.rule_scores(el[el.year == Y], fam)[b].loc[g.index]
                parts.append(g.assign(score=int(sign[str(Y)]) * s.values))
            r = describe(pd.concat(parts))
            r["annual_mean_auc_reported"] = RT["baselines"][b]["auc"]
            r["consistency_ok"] = bool(abs(r["annual_mean_auc"] - RT["baselines"][b]["auc"]) <= TOL)
            if not r["consistency_ok"]:
                raise ValueError(f"{tid}/{b}: etalono metų vidurkis nesutampa")
            r["pooled_minus_annual_mean"] = X.r4(r["pooled_auc"] - r["annual_mean_auc"])
            T["baselines"][b] = r
        T["baselines"]["random"] = {"pooled_auc": 0.5, "note": "analitinis"}
        T["notes"].append("Parsimoninis logit (stipriausias etalonas) nepateikiamas: jo balams reikėtų iš naujo mokyti modelį (draudžiama).")
        out["targets"][tid] = T
    return out


def main():
    res = compute()
    os.makedirs(X.OUT, exist_ok=True)
    json.dump(res, open(os.path.join(X.OUT, "pooled_auc_v65b.json"), "w"), ensure_ascii=False, indent=1)
    commit = os.popen("git rev-parse HEAD").read().strip()
    with open(X.LOG, "a") as f:
        for tid, T in res["targets"].items():
            rec = {"stage": "V6.5b", "task": "pooled_auc_descriptive", "target": tid, "status": "ok", "ts": X.now(), "code_commit": commit,
                   "source_run": SOURCE_RUN, "descriptive_only": True,
                   "pooled_auc": {a: v.get("pooled_auc") for a, v in T["models"].items()},
                   "annual_mean_auc": {a: v.get("annual_mean_auc") for a, v in T["models"].items()}}
            rec["exp_id"] = hashlib.sha256((json.dumps({"task": rec["task"], "target": tid}, sort_keys=True) + commit).encode()).hexdigest()[:12]
            f.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
    for tid, T in res["targets"].items():
        print(tid, {a: (v.get("annual_mean_auc"), v.get("pooled_auc")) for a, v in T["models"].items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
