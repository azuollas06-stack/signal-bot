"""INVESTAI V5 – 4.4.1 etapas: švaresnis aprašomasis žlugimo tikslas ir atsitiktinio baseline'o tyrimas.

  python -m v5.run_stage441  → out_v5/stage441/results.json, out_v5/stage441/target_provenance.csv.gz

Naujas tikslas `distress36_clean_v1` (aprašomasis, IŠJUNGTAS reitingams; originali S2 nekeičiama):
  1 – per 36 mėn. listingo pabaiga su patvirtintu bankrotu (8-K 1.03) arba išbraukimu dėl sunkumų (8-K 3.01 iki išbraukimo);
  0 – per 36 mėn. listingas nesibaigė, o stebėjimo langas pilnas (originali S2 etiketė yra);
  nepriskirta – biržos pakeitimas, išbraukimas be priežasties, savanoriškas, įsigijimas, privatizavimas, nežinoma priežastis,
                nepilnas langas / nežinomas išėjimo tipas (S2 nėra). Nežinoma niekada nepaverčiama 0.
Vertinimas – ta pati walk-forward schema (testas 2015–2021, embargo 3 m.), tie patys V4 požymiai. Jokių reitingų ar signalų.
"""
import datetime as dt
import json
import os
import sys
import time

import numpy as np
import pandas as pd

from v2 import guards as G2
from v2 import universe as UV
from v4 import features_v4 as F4
from v4 import run_v4 as R4

from . import exit_semantics as XS
from . import models_s2 as M
from .run_stage2 import baselines
from .run_stage4 import build_universe
from .run_stage44 import TEST_YEARS, EMB, by_dim, exit_details, r4, section, sub_metrics

OUT = os.path.join(os.getenv("V5_OUT", "out_v5"), "stage441")
TARGET = "distress36_clean_v1"
POS = ("bankruptcy", "distress_delisting")
T0 = time.time()


def _missing(x):
    return x is None or (isinstance(x, float) and x != x) or x == ""


def clean_target(s2, exit_end, category):
    """→ (etiketė arba NaN, priežastis). s2 – originali S2 (NaN, jei langas nepilnas / tipas nežinomas).
    exit_end – listingo pabaiga per 36 mėn. arba None / NaN (pandas None stulpelyje paverčia NaN – 4.4.1 pirmojo paleidimo klaida)."""
    if _missing(s2):
        return np.nan, "s2_unlabeled (nepilnas langas arba nežinomas išėjimo tipas)"
    if _missing(exit_end):
        return (0.0, "no_exit_36m") if s2 == 0 else (np.nan, "s2_positive_without_exit_record")
    if category in POS:
        return 1.0, category
    return np.nan, category or "unknown"


def random_baseline_study(oos, target, n_rep=100):
    """Atsitiktinio balo AUC: (a) tiksliai ta pati funkcija ir eilutės kaip walk-forward; (b) 100 kartų su kitomis sėklomis;
    (c) eilučių tvarkos ir teigiamų pasiskirstymo patikra; (d) atkuriamumas; (e) lygybės ir trūkstamos reikšmės."""
    o = oos[oos[target].notna()].copy()
    y = o[target].astype(int).values
    rnd = baselines(target)["random"]
    # (a) ta pati funkcija tose pačiose eilutėse, metai atskirai (kaip walk_forward)
    re_ = np.concatenate([rnd(o[o.year == Y]) for Y in sorted(o.year.unique())])
    oo = pd.concat([o[o.year == Y] for Y in sorted(o.year.unique())])
    yy = oo[target].astype(int).values
    a_fixed = M.auc(yy, re_)
    same_rows = bool((oo.index.values == oos[oos[target].notna()].sort_values("year", kind="stable").index.values).all())
    stored = M.auc(o[target].astype(int).values, o["p_random"].values) if "p_random" in o else None
    identical_scores = bool(np.allclose(oo["p_random"].values, re_)) if "p_random" in oo else None
    per_year_fixed = {int(Y): r4(M.auc(x[target].astype(int).values, rnd(x))) for Y, x in oo.groupby("year")}
    # (b) 100 pakartojimų: kiekvieniems metams nauja fiksuota sėkla (rep, metai)
    reps = []
    for k in range(n_rep):
        sc = np.concatenate([np.random.default_rng([k, int(Y)]).random(int((oo.year == Y).sum())) for Y in sorted(oo.year.unique())])
        reps.append(M.auc(yy, sc))
    reps = np.array(reps)
    # analitinė nulinė SD (Hanley–McNeil, AUC = 0,5)
    n1, n0 = int(yy.sum()), int(len(yy) - yy.sum())
    sd_null = float(np.sqrt((n1 + n0 + 1) / (12 * n1 * n0)))
    # (c) teigiamų vieta eilutėse: ar teigiami telkiasi metų bloko gale (įmonės be kainų pridedamos po įmonių su kainomis)
    pos_rank = {}
    for Y, x in oo.groupby("year"):
        rel = np.arange(len(x)) / max(1, len(x) - 1)
        pos_rank[int(Y)] = {"pos_mean_relative_position": r4(rel[x[target].values == 1].mean()),
                            "priced_share_first_half": r4(x.priced.values[: len(x) // 2].mean()),
                            "auc_of_row_position": r4(M.auc(x[target].astype(int).values, rel))}
    # tie patys fiksuoti atsitiktiniai vektoriai, bet eilutės sumaišytos kiekvienais metais (100 kartų)
    shuf = []
    for k in range(n_rep):
        acc_y, acc_s = [], []
        for Y in sorted(oo.year.unique()):
            x = oo[oo.year == Y]
            perm = np.random.default_rng([10_000 + k, int(Y)]).permutation(len(x))
            acc_y.append(x[target].astype(int).values[perm])
            acc_s.append(rnd(x))
        shuf.append(M.auc(np.concatenate(acc_y), np.concatenate(acc_s)))
    shuf = np.array(shuf)
    # (d) atkuriamumas; (e) lygybės ir trūkstamos
    again = np.concatenate([rnd(oo[oo.year == Y]) for Y in sorted(oo.year.unique())])
    return {"target": target, "n": int(len(yy)), "pos": n1,
            "fixed_seed_auc_recomputed": r4(a_fixed), "fixed_seed_auc_stored_column": r4(stored),
            "stored_equals_recomputed_scores": identical_scores, "rows_identical_to_walk_forward": same_rows,
            "fixed_seed_auc_by_year": per_year_fixed,
            "reps": {"n": n_rep, "mean": r4(reps.mean()), "sd": r4(reps.std(ddof=1)), "p2_5": r4(np.percentile(reps, 2.5)),
                     "p97_5": r4(np.percentile(reps, 97.5)), "min": r4(reps.min()), "max": r4(reps.max()),
                     "ci95_mean": [r4(reps.mean() - 1.96 * reps.std(ddof=1) / np.sqrt(n_rep)), r4(reps.mean() + 1.96 * reps.std(ddof=1) / np.sqrt(n_rep))],
                     "share_le_fixed": r4(float((reps <= a_fixed).mean())), "values": [r4(x) for x in reps]},
            "null_sd_analytic": r4(sd_null), "fixed_seed_z": r4((a_fixed - 0.5) / sd_null),
            "fixed_seed_p_two_sided_normal": r4(float(2 * (1 - __import__("scipy").stats.norm.cdf(abs((a_fixed - 0.5) / sd_null))))),
            "row_order": pos_rank,
            "fixed_vectors_with_shuffled_rows": {"mean": r4(shuf.mean()), "sd": r4(shuf.std(ddof=1)), "min": r4(shuf.min()), "max": r4(shuf.max())},
            "reproducible": bool(np.array_equal(re_, again)), "ties_in_scores": int(len(re_) - len(np.unique(re_))),
            "missing_scores": int(np.isnan(re_).sum()), "missing_labels_in_eval": 0}


def main():
    os.makedirs(OUT, exist_ok=True)
    today = dt.date.today()
    g = G2.Guards()
    res = {"stage": "4.4.1", "started": dt.datetime.now(dt.timezone.utc).isoformat(), "target": TARGET, "test_years": TEST_YEARS, "embargo": EMB}
    D = R4.load(today, g)
    res["data_version"] = "v5s441-" + D["data_version"]
    d = build_universe(D, today)
    ends = []
    for c, t in zip(d.cik, d.t):
        ok, iv = UV.listing_at(D["uni"].get(int(c)) or {}, dt.date.fromisoformat(t))
        ex, typ = UV.exit_within(iv, dt.date.fromisoformat(t), 36) if iv else (False, None)
        ends.append(iv["end"] if ex else None)
    d["exit_end"] = ends
    s2_before = pd.util.hash_pandas_object(d.distress36, index=True).sum()
    det = exit_details(D["man"]["submissions"]["path"], D["uni"], sorted({int(c) for c, e in zip(d.cik, d.exit_end) if not _missing(e)}))
    cats, evid = [], []
    for c, e in zip(d.cik, d.exit_end):
        e = None if _missing(e) else e
        x = (det.get(int(c)) or {}).get(e) if e else None
        cats.append(x[0] if x else ("unknown" if e else None))
        evid.append(";".join(x[1].get("evidence") or []) if x else "")
    d["exit_detail"] = cats
    d["exit_evidence"] = evid
    lab = [clean_target(s, e, c) for s, e, c in zip(d.distress36, d.exit_end, d.exit_detail)]
    d[TARGET] = [x[0] for x in lab]
    d["label_reason"] = [x[1] for x in lab]
    g.check("S2 nepakeista (tik skaitoma)", pd.util.hash_pandas_object(d.distress36, index=True).sum() == s2_before)
    g.check("naujame tiksle nežinoma niekada nėra 0", not ((d[TARGET] == 0) & d.exit_end.notna()).any())
    g.check("naujas tikslas turi abi klases", (d[TARGET] == 0).sum() > 0 and (d[TARGET] == 1).sum() > 0)
    prov = d[["cik", "name", "t", "year", "priced", "distress36", "exit36_type", "exit_end", "exit_detail", "exit_evidence", "label_reason", TARGET]]
    prov.assign(label_version=TARGET, exit_detail_version=XS.VERSION).to_csv(os.path.join(OUT, "target_provenance.csv.gz"), index=False)

    def counts():
        out = {"definition": __doc__, "exit_detail_version": XS.VERSION, "rows": int(len(d))}
        for p, x in d.groupby("priced"):
            out[("su kainomis" if p else "be kainų")] = {"pos": int((x[TARGET] == 1).sum()), "neg": int((x[TARGET] == 0).sum()),
                                                          "unlabeled": int(x[TARGET].isna().sum()),
                                                          "unlabeled_by_reason": x[x[TARGET].isna()].label_reason.value_counts().to_dict(),
                                                          "pos_by_reason": x[x[TARGET] == 1].label_reason.value_counts().to_dict(),
                                                          "s2_pos": int((x.distress36 == 1).sum()), "s2_neg": int((x.distress36 == 0).sum())}
        out["by_year"] = {int(y): {"pos": int((x[TARGET] == 1).sum()), "neg": int((x[TARGET] == 0).sum()), "unlabeled": int(x[TARGET].isna().sum())}
                          for y, x in d.groupby("year")}
        out["crosstab_s2_vs_new"] = {str(k): {str(kk): int(vv) for kk, vv in v.items()}
                                     for k, v in pd.crosstab(d.distress36.fillna(-1), d[TARGET].fillna(-1)).to_dict().items()}
        return out
    section(res, "target_counts", counts)

    feats = [f for f in F4.SURV_MODEL if f in d]
    store = {}

    b = {k: v for k, v in baselines("distress36").items() if k in ("runway_rule", "size", "random")}

    def s2_wf():
        store["s2"], info = M.walk_forward(d, "distress36", feats, TEST_YEARS, EMB, b)
        return {"folds": info, "s2_hgb_auc_check": r4(M.auc(store["s2"].distress36.astype(int), store["s2"].p_hgb))}
    section(res, "s2_walk_forward", s2_wf)

    def evaluate():
        oos, info = M.walk_forward(d, TARGET, feats, TEST_YEARS, EMB, b)
        oos_s2 = store["s2"]
        out = {"folds": info, "features": feats,
               "overall": {c[2:]: sub_metrics(oos, c, TARGET) for c in ("p_hgb", "p_l1", "p_logit", "p_runway_rule", "p_size", "p_random")},
               "by_priced": {m: by_dim(oos, f"p_{m}", TARGET, "priced") for m in ("hgb", "l1", "runway_rule", "size")},
               "by_year": {"hgb": by_dim(oos, "p_hgb", TARGET, "year")},
               "by_reason_vs_negatives": {}}
        neg = oos[oos[TARGET] == 0]
        for r_, x in oos[oos[TARGET] == 1].groupby("label_reason"):
            z = pd.concat([neg, x]).assign(_y=lambda q: (q[TARGET] == 1).astype(float))
            out["by_reason_vs_negatives"][r_] = {"all": sub_metrics(z, "p_hgb", "_y"),
                                                "priced": sub_metrics(z[z.priced == 1], "p_hgb", "_y"),
                                                "unpriced": sub_metrics(z[z.priced == 0], "p_hgb", "_y")}
        # S2 modelio balai, vertinant naujuoju tikslu (tos pačios eilutės)
        s2 = oos_s2[["cik", "year", "p_hgb"]].rename(columns={"p_hgb": "p_s2_hgb"})
        j = oos.merge(s2, on=["cik", "year"], how="left")
        out["s2_model_scores_on_new_target"] = {"all": sub_metrics(j, "p_s2_hgb", TARGET),
                                                **{("su kainomis" if p else "be kainų"): sub_metrics(x, "p_s2_hgb", TARGET) for p, x in j.groupby("priced")}}
        return json.loads(json.dumps(out, default=str))
    section(res, "evaluation", evaluate)

    def rnd_study():
        if "s2" not in store:
            raise RuntimeError("nėra S2 walk-forward rezultatų")
        return random_baseline_study(store["s2"], "distress36")
    section(res, "random_baseline", rnd_study)

    res["guards"] = g.results
    res["finished"] = dt.datetime.now(dt.timezone.utc).isoformat()
    res["status"] = "ok" if all(v.get("_status") == "ok" for v in res.values() if isinstance(v, dict) and "_status" in v) else "partial"
    json.dump(res, open(os.path.join(OUT, "results.json"), "w"), ensure_ascii=False, indent=1, default=str)
    print("baigta", res["status"], round(time.time() - T0), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
