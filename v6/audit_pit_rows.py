"""AUDITAS (C4 pasirengimas): eilučių lygio PIT užterštumo įrodymai visoms 26 073 kūrimo eilutėms + poveikis ankstesniems modeliams.

1. Kiekvienai kūrimo eilutei požymiai perskaičiuojami su VISAIS faktais ir su GRIEŽTAI apkarpytais faktais (filed ≤ t; tuščios serijos
   pašalinamos – `audit_pit_v4.truncate_strict`). Šaltiniai: V3 `features_fin`, V4 `extra`, V5 `extra5`, V5 ketvirtiniai, V6 `fund_features`.
   Eilutė klasifikuojama kiekvienam požymiui: užteršta (reikšmės skiriasi) / švari (sutampa) / nepakanka duomenų (nėra faktų, klaida).
   Užterštoms eilutėms įrašoma ankstyviausia susijusios serijos pateikimo data (įrodymas, kad faktai pateikti po t).
2. Atkūrimo patikra: perskaičiuota „visų faktų“ reikšmė lyginama su V6.2 lentele (dabartinė SEC versija gali skirtis – A1).
3. Poveikis: kiekvienam V6.3 tikslui – paveiktų tinkamų / pilnų eilučių skaičius pagal metus (kūrimo etiketės leidžiamos).
4. V6.5b: išsaugotos testo metų prognozės (run 48500743738) – AUC su visomis eilutėmis ir be užterštų. Jokio mokymo.
H1 neliečiama (tik 2012–2021). `SealedReadGuard`.

  python -m v6.audit_pit_rows --pred-dir work_v65b --out out_audit/pit_rows
"""
import argparse
import datetime as dt
import gzip
import json
import os

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from .audit_pit_v4 import classify, truncate_strict
from .h1_guard import SealedReadGuard, is_sealed

PANEL = os.getenv("V6_PANEL", "work_v6/v62_panel.csv.gz")
TARGETS = "out_v6/stage3/targets_v6.csv.gz"
NOT_ELIGIBLE = {"excluded_financial", "below_size_threshold", "size_unknown", "base_too_small", "incomplete_window"}
SERIES_OF = {"eq_issue_assets": ("ttm", "eq_issue"), "eq_issue_mcap": ("ttm", "eq_issue"), "acq_int": ("ttm", "acq"),
             "n_quarters_hist": ("q", "rev")}


def first_filed(s, key):
    grp, name = key
    ser = ((s or {}).get(grp) or {}).get(name) or []
    return min((x[2] for x in ser), default=None), len(ser)


def recompute(s, st, r, td, F4M, F5, FV, FT3, QF):
    row = r._asdict()
    fns = {"v3_fin": lambda q: FT3.row(FT3.features_fin(q, td, r.mcap)[0] or {}),
           "v4_extra": lambda q: F4M.extra(q, td, r.mcap, None, row),
           "v5_extra5": lambda q: F5.extra5(q, td, row),
           "v5_quarterly": lambda q: QF.features(q, td)[0],
           "v6_fund": lambda q: FV.fund_features(q, r.t)[0]}
    out = {}
    for src, fn in fns.items():
        try:
            A = fn(s)
        except Exception as e:
            out[src] = ("error_full", type(e).__name__)
            continue
        try:
            B = fn(st)
        except Exception as e:
            out[src] = ("error_strict", type(e).__name__, A)
            continue
        out[src] = ("ok", A, B)
    return out


def auc(y, s):
    y, s = np.asarray(y, int), np.asarray(s, float)
    return float(roc_auc_score(y, s)) if 0 < y.sum() < len(y) else None


def v65b_subsets(pred_dir, T, bad):
    """V6.5b testo metų AUC: visos eilutės / be užterštų / tik užterštos (jei ≥ 10 teig. ir ≥ 10 neig.)."""
    out = {}
    for tid in ("hg_biz_g12_v1", "qv_q12_v1"):
        y = T[T[f"{tid}__status"] == "complete"][["cik", "t", tid]]
        for algo in ("logit", "rf", "hgb", "xgb", "lgbm", "cat"):
            p = os.path.join(pred_dir, f"pred_{tid}_{algo}.csv.gz")
            if not os.path.exists(p):
                out[f"{tid}|{algo}"] = {"status": "missing"}
                continue
            P = pd.read_csv(p)
            P = P[P.variant == "main"].merge(y, on=["cik", "t"])
            P["_bad"] = [(c, t) in bad for c, t in zip(P.cik, P.t)]
            yr = {}
            for Y, g in P.groupby("year"):
                c = g[g._bad]
                yr[int(Y)] = {"n": int(len(g)), "n_contaminated": int(len(c)), "auc_all": auc(g[tid], g.score),
                              "auc_clean_only": auc(g[~g._bad][tid], g[~g._bad].score),
                              "auc_contaminated_only": auc(c[tid], c.score) if c[tid].sum() >= 10 and (len(c) - c[tid].sum()) >= 10 else None,
                              "pos_rate_contaminated": float(c[tid].mean()) if len(c) else None, "pos_rate_clean": float(g[~g._bad][tid].mean()),
                              "mean_score_pct_contaminated": float(g.score.rank(pct=True)[g._bad].mean()) if len(c) else None}
            v = [x for x in yr.values() if x["auc_all"] is not None and x["auc_clean_only"] is not None]
            out[f"{tid}|{algo}"] = {"by_year": yr, "annual_mean_auc_all": float(np.mean([x["auc_all"] for x in v])) if v else None,
                                    "annual_mean_auc_clean_only": float(np.mean([x["auc_clean_only"] for x in v])) if v else None}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred-dir", default="work_v65b")
    ap.add_argument("--out", default="out_audit/pit_rows")
    a = ap.parse_args(argv)
    from v2 import settings as S2
    from v2 import sources as SRC
    from v3 import dataset as DS
    from v3 import features as FT3
    from v4 import features_v4 as F4M
    from v5 import features_v5 as F5
    from v5 import quarterly as QF
    from . import features_v6 as FV
    model_feats = set()
    for v in json.load(open("out_v6/h1_models/feature_lists.json")).values():
        model_feats |= set(v["features"])
    os.makedirs(a.out, exist_ok=True)
    res = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "scope": "kūrimo 2012–2021 (V6.2 lentelė); H1 neliečiama",
           "method": "visi faktai vs griežtas apkarpymas (filed ≤ t, tuščios serijos pašalinamos)"}
    with SealedReadGuard() as g:
        F5.extend_xbrl()
        FV.extend_xbrl()
        F4M.extend_xbrl()
        os.makedirs("work_audit", exist_ok=True)
        man = SRC.download(S2.SEC_COMPANYFACTS, "work_audit/companyfacts.zip")
        res["companyfacts_sha256"] = man.get("sha256")
        panel = pd.read_csv(PANEL, low_memory=False)
        facts, *_ = DS.build_facts("work_audit/companyfacts.zip", sorted(set(panel.cik.astype(int))), print, with_v2_compare=False)
        rows, stat, errs, repro = [], {}, {}, {}
        no_facts = 0
        for r in panel.itertuples(index=False):
            s = facts.get(int(r.cik))
            if not s:
                no_facts += 1
                continue
            td = dt.date.fromisoformat(r.t)
            st = truncate_strict(s, td)
            for src, x in recompute(s, st, r, td, F4M, F5, FV, FT3, QF).items():
                if x[0] != "ok":
                    errs[f"{src}|{x[0]}|{x[1]}"] = errs.get(f"{src}|{x[0]}|{x[1]}", 0) + 1
                    continue
                A, B = x[1], x[2]
                for k in set(A) | set(B):
                    c = classify(A.get(k), B.get(k))
                    d = stat.setdefault(f"{src}|{k}", {"clean": 0, "contaminated": 0})
                    d["contaminated" if c else "clean"] += 1
                    if k in panel.columns and k in model_feats:          # atkūrimo patikra: visų faktų reikšmė vs V6.2 lentelė
                        pv = getattr(r, k, None) if k.isidentifier() else None
                        rp = repro.setdefault(k, [0, 0])
                        same = (pd.isna(pv) and A.get(k) is None) or (A.get(k) is not None and not pd.isna(pv)
                                                                         and abs(float(A[k]) - float(pv)) <= 1e-9 * max(1, abs(float(pv))))
                        rp[0 if same else 1] += 1
                    if c:
                        ff, n = first_filed(s, SERIES_OF[k]) if k in SERIES_OF else (None, None)
                        rows.append({"cik": int(r.cik), "t": r.t, "year": int(r.year), "source": src, "feature": k, "model_feature": k in model_feats,
                                     "full": A.get(k), "strict": B.get(k), "class": c, "series_first_filed": ff, "series_n_facts": n,
                                     "first_filed_after_t": (ff > r.t) if ff else None})
        R = pd.DataFrame(rows)
        R.to_csv(os.path.join(a.out, "pit_contaminated_rows_dev.csv.gz"), index=False)
        res["rows_total"] = int(len(panel))
        res["rows_no_facts_insufficient"] = no_facts
        res["errors"] = errs
        res["feature_status"] = {k: {**v, "model_feature": k.split("|")[1] in model_feats,
                                     "status": "verified_contaminated" if v["contaminated"] else "verified_clean_by_truncation"}
                                 for k, v in sorted(stat.items())}
        res["contaminated_model_features"] = sorted({k.split("|")[1] for k, v in stat.items() if v["contaminated"] and k.split("|")[1] in model_feats})
        res["model_features_not_covered"] = sorted(model_feats - {k.split("|")[1] for k in stat})
        res["repro_full_vs_v62_panel"] = {k: {"same": v[0], "different": v[1]} for k, v in sorted(repro.items())}
        if len(R):
            res["contaminated_summary"] = {f: {"rows": int(len(z)), "by_year": z.year.value_counts().sort_index().to_dict(),
                                               "all_series_first_filed_after_t": bool(z.first_filed_after_t.fillna(False).all()) if f in SERIES_OF else None,
                                               "classes": z["class"].value_counts().to_dict()}
                                           for f, z in R[R.model_feature].groupby("feature")}
        # ---- poveikis tikslams (kūrimas)
        T = pd.read_csv(TARGETS, low_memory=False)
        bad_rows = R[R.model_feature] if len(R) else R
        bad = set(zip(bad_rows.cik, bad_rows.t))
        by_feat = {f: set(zip(z.cik, z.t)) for f, z in bad_rows.groupby("feature")} if len(bad_rows) else {}
        exp = {}
        for col in [c for c in T.columns if c.endswith("__status")]:
            tid = col[:-8]
            el = T[~T[col].isin(NOT_ELIGIBLE)]
            comp = el[el[col] == "complete"]
            keys = list(zip(comp.cik, comp.t))
            exp[tid] = {"eligible_complete_rows": int(len(comp)),
                        "exposed_any": int(sum(k in bad for k in keys)),
                        "by_feature": {f: int(sum(k in s for k in keys)) for f, s in by_feat.items()},
                        "by_year_any": {int(y): int(sum((c, t) in bad for c, t in zip(z.cik, z.t))) for y, z in comp.groupby("year")}}
        res["target_exposure"] = exp
        res["v65b_subsets"] = v65b_subsets(a.pred_dir, T, bad)
        res["sealed_opened"] = sorted(x for x in set(g.opened) if is_sealed(x))
    json.dump(res, open(os.path.join(a.out, "pit_rows_summary.json"), "w"), ensure_ascii=False, indent=1, default=str)
    print(json.dumps({k: res[k] for k in ("contaminated_model_features", "model_features_not_covered", "errors")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
