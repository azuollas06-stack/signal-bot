"""AUDITAS (C1): `n_quarters_hist` 0 / NaN ir užšaldyti E2 modeliai. Neaktyvuojamas prototipas – niekur pipeline'e nenaudojamas.

1. `n_quarters_hist_pit(s, t)` – griežtas PIT variantas: TAS PATS užšaldytas `features_v6.fund_features` kodas, bet su faktais,
   apribotais `filed ≤ t` (`v5.run_stage2.truncate_facts`). Nauja formulė nekuriama.
2. `zero_nan_equivalence()` – ar užšaldytas modelis 0 ir NaN šiam požymiui traktuoja vienodai (struktūriškai, kiekviename skaidyme):
   XGBoost (Yes/No/Missing), LightGBM (missing_type, default_left), HGB (missing_go_to_left), CatBoost (nan_mode Min, ribos),
   logit (mediana / trūkumo indikatorius – tiesinio prediktoriaus Δ). Modeliai tik skaitomi; nieko nemoko ir H1 neatveria.

  python -m v6.audit_c1 --out out_audit/c1_model_equivalence.json
"""
import argparse
import gzip
import json
import os

import numpy as np
import pandas as pd

from . import h1_e2 as E2

FEATURE = "n_quarters_hist"
MANIFEST = "out_v6/h1_models/e2_manifest.json"


def n_quarters_hist_pit(s, t):
    """Griežtas PIT: užšaldyta formulė su faktais, pateiktais ≤ t (trūksta → None, niekada 0 dėl vėlesnių faktų)."""
    from v5.run_stage2 import truncate_facts
    from . import features_v6 as FV
    from .features_v6 import _d
    if not s:
        return None
    return FV.fund_features(truncate_facts(s, _d(t)), t)[0][FEATURE]


def n_quarters_hist_original(s, t):
    from . import features_v6 as FV
    return FV.fund_features(s, t)[0][FEATURE] if s else None


# ---------------------------------------------------------------- modelių struktūra
def _xgb(m, f):
    df = m.get_booster().trees_to_dataframe()
    sp = df[df.Feature == f]
    zero = np.where(0 < sp.Split.astype(float), sp.Yes, sp.No)
    eq = zero == sp.Missing.values
    return {"splits": int(len(sp)), "equivalent": int(eq.sum()), "thresholds_min": float(sp.Split.min()) if len(sp) else None,
            "nonequivalent_examples": sp[~eq][["Tree", "Split", "Yes", "No", "Missing"]].head(5).to_dict("records")}


def _lgbm(b, f):
    dm = b.b.dump_model()
    names = dm["feature_names"]
    res = {"splits": 0, "equivalent": 0, "missing_types": {}, "nonequivalent_examples": []}

    def walk(n, tree):
        if "split_feature" not in n:
            return
        if names[n["split_feature"]] == f:
            res["splits"] += 1
            mt = n.get("missing_type", "None")
            res["missing_types"][mt] = res["missing_types"].get(mt, 0) + 1
            thr = float(n["threshold"])
            if mt in ("None", "Zero"):
                ok = True                                               # NaN → 0 arba abu „trūksta“
            else:
                ok = (0 <= thr) == bool(n["default_left"])
            res["equivalent"] += int(ok)
            if not ok and len(res["nonequivalent_examples"]) < 5:
                res["nonequivalent_examples"].append({"tree": tree, "threshold": thr, "default_left": n["default_left"]})
        walk(n["left_child"], tree)
        walk(n["right_child"], tree)

    for i, t in enumerate(dm["tree_info"]):
        walk(t["tree_structure"], i)
    return res


def _hgb(m, f):
    j = list(m.feature_names_in_).index(f)
    res = {"splits": 0, "equivalent": 0, "nonequivalent_examples": []}
    for i, preds in enumerate(m._predictors):
        for p in preds:
            nd = p.nodes
            sel = (nd["is_leaf"] == 0) & (nd["feature_idx"] == j)
            for r in nd[sel]:
                res["splits"] += 1
                ok = (0 <= r["num_threshold"]) == bool(r["missing_go_to_left"])
                res["equivalent"] += int(ok)
                if not ok and len(res["nonequivalent_examples"]) < 5:
                    res["nonequivalent_examples"].append({"iter": i, "threshold": float(r["num_threshold"]),
                                                          "missing_go_to_left": int(r["missing_go_to_left"])})
    return res


def _cat(m, f):
    """nan_mode = Min: NaN laikomas mažesniu už visas reikšmes. 0 ir NaN sutampa, jei visos naudojamos ribos ≥ 0
    (CatBoost: reikšmė > riba → dešinėn)."""
    j = list(m.feature_names_).index(f)
    params = m.get_all_params()
    borders = m.get_borders().get(j, [])
    return {"nan_mode": params.get("nan_mode"), "n_borders": len(borders), "min_border": float(min(borders)) if borders else None,
            "equivalent_all_borders": bool(params.get("nan_mode") == "Min" and all(b >= 0 for b in borders)),
            "note": "tikrinamos visos požymio ribos (konservatyviau nei tik naudojamos skaidymuose)"}


def _logit(m, f):
    cols = list(m.mu.index)
    if f not in cols:
        return {"uses_feature": False}
    coef = dict(zip(cols, m.m.coef_.ravel()))
    lo, hi, med = float(m.lo[f]), float(m.hi[f]), float(m.med[f])
    z0 = (min(max(0.0, lo), hi) - m.mu[f]) / m.sd[f]
    zn = (med - m.mu[f]) / m.sd[f]
    d = coef[f] * (z0 - zn)
    ind = f"{f}__na"
    if ind in coef:
        d -= coef[ind] * (1 - m.mu[ind]) / m.sd[ind] - coef[ind] * (0 - m.mu[ind]) / m.sd[ind]
    return {"uses_feature": True, "median_fill": med, "winsor_lo": lo, "has_missing_indicator": ind in coef,
            "linear_predictor_delta_zero_minus_nan": float(d), "equivalent": bool(abs(d) < 1e-12)}


def _empirical_xgb(m, f, n=20000, seed=7):
    """Atsitiktinės eilutės prie modelio skaidymo ribų (± 1e-3, 15 % NaN): prognozės su f = 0 ir f = NaN."""
    df = m.get_booster().trees_to_dataframe()
    names = m.get_booster().feature_names
    rng = np.random.default_rng(seed)
    X = np.full((n, len(names)), np.nan)
    for k, c in enumerate(names):
        th = df[df.Feature == c].Split.astype(float).values
        if len(th):
            v = rng.choice(th, n) + rng.choice([-1e-3, 1e-3], n)
            v[rng.random(n) < 0.15] = np.nan
            X[:, k] = v
    X = pd.DataFrame(X, columns=names)
    a = m.predict_proba(X.assign(**{f: 0.0}))[:, 1]
    b = m.predict_proba(X.assign(**{f: np.nan}))[:, 1]
    return {"rows": n, "max_abs_diff": float(np.max(np.abs(a - b)))}


def zero_nan_equivalence(manifest=MANIFEST, feature=FEATURE):
    man = json.load(open(manifest))
    out = {}
    for name, rec in man["models"].items():
        if feature not in rec.get("features", []):
            out[name] = {"uses_feature": False}
            continue
        m = E2.deserialize(rec["format"], gzip.decompress(open(os.path.join("out_v6", rec["file"]), "rb").read()))
        a = rec["algo"]
        r = {"xgb": _xgb, "lgbm": _lgbm, "hgb": _hgb, "cat": _cat, "logit": _logit}[a](m, feature)
        r["uses_feature"] = True
        if a == "xgb":
            r["empirical"] = _empirical_xgb(m, feature)
            r["equivalent_all"] = r["splits"] == r["equivalent"] and r["empirical"]["max_abs_diff"] == 0.0
        elif a in ("lgbm", "hgb"):
            r["equivalent_all"] = r["splits"] == r["equivalent"]
        elif a == "cat":
            r["equivalent_all"] = r["equivalent_all_borders"]
        else:
            r["equivalent_all"] = r["equivalent"]
        out[name] = r
    return out


def main(argv=None):
    from .h1_guard import SealedReadGuard, is_sealed
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out_audit/c1_model_equivalence.json")
    ap.add_argument("--feature", default=FEATURE)
    a = ap.parse_args(argv)
    with SealedReadGuard() as g:
        res = {"feature": a.feature, "manifest_sha256": E2.V.sha256(MANIFEST), "models": zero_nan_equivalence(feature=a.feature)}
        res["sealed_opened"] = sorted(p for p in set(g.opened) if is_sealed(p))
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(res, open(a.out, "w"), ensure_ascii=False, indent=1, default=str)
    print(json.dumps({k: {kk: v.get(kk) for kk in ("splits", "equivalent", "equivalent_all", "linear_predictor_delta_zero_minus_nan")}
                      for k, v in res["models"].items()}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
