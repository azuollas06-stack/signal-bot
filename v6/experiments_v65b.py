"""V6.5b – A ir B šeimų pagrindinių tikslų eksperimentai (savininko patvirtinta 2026-12-10).

Tik `hg_biz_g12_v1` (A) ir `qv_q12_v1` (B). Tyrimas, ne investavimo signalas: įmonių lygio prognozės į repo nerašomos
(tik trumpalaikiai workflow artefaktai tarp darbų); į repo – tik suvestinės metrikos.

Metodika – iš anksto užregistruota (INVESTAI_V64_MODEL_EXPERIMENT_PLAN.md, INVESTAI_V6_MODEL_EXPERIMENT_PLAN.md 1–2, 4–6 sk.,
INVESTAI_V6_VALIDATION_PROTOCOL.md v1.1). Operacionalizacijos, kurių planai nedetalizavo, užfiksuotos šiame faile PRIEŠ paleidimą
(INVESTAI_V65B_PREREGISTRATION.md); dviprasmybės sprendžiamos griežtesne kryptimi.

  python -m v6.experiments_v65b job --target hg_biz_g12_v1 --algo hgb   # → work_v65b/pred_<tid>_<algo>.csv.gz + meta
  python -m v6.experiments_v65b aggregate                               # → out_v6/stage5b/results_v65b.json; žurnalas
  python -m v6.experiments_v65b sha --out out_v6/stage5b/sha_before.json
"""
import argparse
import datetime as dt
import glob
import hashlib
import json
import math
import os
import platform
import sys
import traceback

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score

from . import profile as P
from . import validation_v64 as V

# ---------------------------------------------------------------- konstantos (užregistruota prieš paleidimą)
OUT = os.path.join(os.getenv("V6_OUT", "out_v6"), "stage5b")
LOG = os.path.join(os.getenv("V6_OUT", "out_v6"), "experiment_log_v6.jsonl")
WORK = os.getenv("V65B_WORK", "work_v65b")
PANEL = os.getenv("V6_PANEL", "work_v6/v62_panel.csv.gz")
PANEL_SHA = "133511da044e7b8262fbb846337d692eedabc54b75d6860972078f18eb6eefe9"
STATES = "out_v6/stage4/targets_v6_states_v64.csv.gz"
STATES_SHA = "cd363aa6bf365abf15ce5925bb73f63e7d0cfc9b76862694751fc25ab227b8d9"
FEATURE_SET = "out_v6/stage2/feature_set_v6.json"
REGISTRY = "out_v6/stage2/feature_registry_v6.json"

TARGETS = {"hg_biz_g12_v1": "A", "qv_q12_v1": "B"}            # V6.5b leidžiami TIK šie du
TEST_YEARS = range(2014, 2022)
NOT_ELIGIBLE = {"excluded_financial", "below_size_threshold", "size_unknown", "base_too_small", "incomplete_window"}
EXIT = {"acquired_unknown", "bankrupt_exit", "private_exit", "delisted_other_exit", "unknown_exit"}
DATA = {"data_missing", "base_stale", "data_missing_base"}
FORBIDDEN_FEATURES = {"priced", "listed_now", "tic", "status_now"}

SEED = 0
THREADS = 4
ALGOS = ["logit", "rf", "hgb", "xgb", "lgbm", "cat"]
E2_ALGOS = ["hgb", "lgbm", "logit"]                            # E-A2 / E-B2: fund_v5 požymiai
GRIDS = {                                                      # V6.1 plano 2 sk.
    "logit": [{"C": c, "penalty": p} for c in (0.01, 0.1, 1.0) for p in ("l1", "l2")],
    "rf": [{"max_depth": d, "min_samples_leaf": m} for d in (6, 12, None) for m in (20, 100)],
    "hgb": [{"learning_rate": lr, "max_leaf_nodes": n, "min_samples_leaf": m} for lr in (0.03, 0.1) for n in (15, 31) for m in (20, 100)],
    "xgb": [{"eta": e, "max_depth": d, "min_child_weight": w} for e in (0.03, 0.1) for d in (3, 6) for w in (5, 20)],
    "lgbm": [{"learning_rate": lr, "num_leaves": n, "min_data_in_leaf": m} for lr in (0.03, 0.1) for n in (15, 31) for m in (20, 100)],
    "cat": [{"learning_rate": lr, "depth": d, "l2_leaf_reg": l} for lr in (0.03, 0.1) for d in (4, 6) for l in (3, 10)],
}
# Atsarginė konfigūracija, kai vidinė validacija neįmanoma (pvz., testo metai 2015: vidinis mokymas ≤ 2011 tuščias).
# Konservatyvi (mažesnis mokymosi greitis, didesni lapai), parinkta be duomenų.
DEFAULTS = {"logit": {"C": 0.1, "penalty": "l2"}, "rf": {"max_depth": 12, "min_samples_leaf": 100},
            "hgb": {"learning_rate": 0.03, "max_leaf_nodes": 15, "min_samples_leaf": 100},
            "xgb": {"eta": 0.03, "max_depth": 3, "min_child_weight": 20},
            "lgbm": {"learning_rate": 0.03, "num_leaves": 15, "min_data_in_leaf": 100},
            "cat": {"learning_rate": 0.03, "depth": 4, "l2_leaf_reg": 10}}
DEFAULT_ITER = 300
ES_MAX, ES_PATIENCE = 2000, 100
BOOSTERS = {"hgb", "xgb", "lgbm", "cat"}

MIN_TRAIN_POS, MIN_TRAIN_COHORTS, MIN_TEST_POS = 20, 2, 30    # V6.4 plano 3 sk.
MIN_INNER_CLASS, MIN_INNER_VAL_POS = 20, 30                   # vidinė validacija (operacionalizacija)
MIN_VALID_YEARS = 4                                            # tikslui vertinti
SUB_SMALL, SUB_LIMITED = 10, 30                                # < 10 „per maža“, < 30 „ribota“
SUB_YEAR_MIN = 5                                               # pogrupio metai: ≥ 5 teig. ir ≥ 5 neig.
N_BOOT, N_BOOT_COMPANY, N_RANDOM = 2000, 1000, 1000
ALPHA_HOLM, Q_BH = 0.05, 0.10
TOP_FRAC, TOP_N = 0.10, 25
PREC_MARGIN = 0.03
MIN_DELTA_AUC = 0.02
YEAR_WIN_SHARE = 0.70
COVID_YEARS = {2020, 2021}
REGIMES = {"2012-16": range(2012, 2017), "2017-19": range(2017, 2020), "2020-21": range(2020, 2022)}
HIST_BINS = [(-1, 11, "<3m"), (11, 28, "3-7m"), (28, 10 ** 6, ">7m")]   # n_quarters_hist ketvirčiais
IPW_CLIPS = ["none", "p99", "p95", "cap20", "cap10"]

PRIMARY = {"A": "last_growth", "B": "quality_rule"}
PARS_LOGIT = {"A": ["rev_g", "g0", "g1", "accel", "rev_consistency", "op_margin", "fcf_margin"],
              "B": ["roa", "op_margin", "fcf_margin", "cfo_pos_share", "op_consistency", "accruals", "debt_equity"]}
PARS_SET = {"A": ["rev_g", "g0", "g1", "accel", "rev_consistency", "rev_cagr3", "gm", "op_margin", "fcf_margin", "log_public_float", "n_quarters_hist"],
            "B": ["roa", "roic", "op_margin", "fcf_margin", "cfo_pos_share", "op_consistency", "accruals", "gp_assets", "liab_assets",
                  "fcf_positive", "margin_stab_5y"]}
AB1_GROUPS = ["augimas", "kokybė", "sveikata", "praskiedimas", "koncentracija", "8-K", "ketvirtiniai", "sąveika", "dydis", "istorija"]

r4 = P.r4


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------- duomenys
def feature_meta():
    fs = json.load(open(FEATURE_SET))
    if P.canonical_sha({k: v for k, v in fs.items() if k not in ("sha256", "sha256_method")}) != V.FEATURE_SET_SHA or fs["sha256"] != V.FEATURE_SET_SHA:
        raise ValueError("užšaldyto požymių rinkinio SHA nesutampa")
    reg = json.load(open(REGISTRY))["features"]
    from v5 import features_v5 as F5
    sets = fs["sets"]
    allowed = set(sets["fund_v6_tree"]) | set(sets["all_v6_tree"])
    fund_v5 = [f for f in F5.SETS["fund"] if f in allowed]       # V5 rinkinys be V6 pašalintų (E1–E7) požymių
    meta = {"tree": list(sets["fund_v6_tree"]), "logit": list(sets["fund_v6_logit"]),
            "all_tree": list(sets["all_v6_tree"]), "all_logit": list(sets["all_v6_logit"]),
            "fund_v5_tree": fund_v5, "fund_v5_logit": [f for f in fund_v5 if reg[f]["logit_eligible"]],
            "reg": {f: {k: reg[f][k] for k in ("group", "origin", "flags", "missing_indicator_allowed", "coverage_dev", "logit_eligible")}
                    for f in reg}, "sha": fs["sha256"]}
    for k in ("tree", "logit", "all_tree", "all_logit", "fund_v5_tree", "fund_v5_logit"):
        assert not set(meta[k]) & FORBIDDEN_FEATURES, "draudžiami požymiai"
    return meta


def load_data(panel_path=PANEL, panel_sha=PANEL_SHA, meta=None):
    meta = meta or feature_meta()
    T = V.load_targets()
    if V.sha256(STATES) != STATES_SHA:
        raise ValueError("V6.4 būsenų SHA nesutampa")
    if panel_sha is not None and V.sha256(panel_path) != panel_sha:
        raise ValueError("V6.2 lentelės SHA nesutampa")
    return prepare(T, pd.read_csv(STATES, low_memory=False), pd.read_csv(panel_path, low_memory=False), meta)


def prepare(T, St, panel, meta):
    feats = sorted(set(meta["tree"]) | set(meta["all_tree"]) | set(meta["fund_v5_tree"]))
    miss = [f for f in feats if f not in panel.columns]
    feats = [f for f in feats if f in panel.columns]
    d = T.merge(St.drop(columns=["year"]), on=["cik", "t"], validate="1:1").merge(
        panel[["cik", "t", "pfq", "sector_hist"] + feats], on=["cik", "t"], validate="1:1")
    d = d.sort_values(["cik", "t"]).reset_index(drop=True)
    assert d.year.between(2012, 2021).all()
    # AB-4: dydžiui neutralūs požymiai – procentilis kohortos ir PF kvintilio grupėje (tik tos pačios datos t įmonės → PIT)
    g = d.groupby([d.year, d.pfq.fillna(-1)])
    sn = pd.DataFrame({f + "__sn": g[f].rank(pct=True) for f in feats if f != "log_public_float"})
    d = pd.concat([d, sn], axis=1)
    d.attrs["missing_panel_features"] = miss
    return d


def eligible(d, tid):
    return d[~d[f"{tid}__status"].isin(NOT_ELIGIBLE)]


# ---------------------------------------------------------------- modeliai
class LogitPipe:
    """V6.1: winsorizavimas 1/99 % mokyme, mediana iš mokymo + trūkumo indikatoriai (tik leidžiami), standartizavimas."""

    def __init__(self, C, penalty, mi_allowed=()):
        self.C, self.penalty, self.mi_allowed = C, penalty, set(mi_allowed)

    def _z(self, X, fit=False):
        X = X.astype(float)
        if fit:
            self.lo, self.hi = X.quantile(0.01), X.quantile(0.99)
            self.med = X.clip(self.lo, self.hi, axis=1).median()
            self.mi = [c for c in X.columns if c in self.mi_allowed and X[c].isna().any()]
        Z = X.clip(self.lo, self.hi, axis=1)
        ind = Z[self.mi].isna().astype(float).add_suffix("__na")
        Z = pd.concat([Z.fillna(self.med), ind], axis=1)
        if fit:
            self.mu, self.sd = Z.mean(), Z.std().replace(0, 1).fillna(1)
        return ((Z - self.mu) / self.sd).fillna(0).values

    def fit(self, X, y):
        self.m = LogisticRegression(C=self.C, l1_ratio=1.0 if self.penalty == "l1" else 0.0, solver="liblinear", max_iter=5000,
                                    random_state=SEED).fit(self._z(X, True), y)
        return self

    def predict_proba(self, X):
        return self.m.predict_proba(self._z(X))


def build(algo, cfg, n_iter=None, es=False, mi_allowed=()):
    n = ES_MAX if es else (n_iter or DEFAULT_ITER)
    if algo == "logit":
        return LogitPipe(cfg["C"], cfg["penalty"], mi_allowed)
    if algo == "rf":
        return RandomForestClassifier(n_estimators=500, max_depth=cfg["max_depth"], min_samples_leaf=cfg["min_samples_leaf"],
                                      n_jobs=THREADS, random_state=SEED)
    if algo == "hgb":
        return HistGradientBoostingClassifier(learning_rate=cfg["learning_rate"], max_leaf_nodes=cfg["max_leaf_nodes"],
                                              min_samples_leaf=cfg["min_samples_leaf"], max_iter=n, early_stopping=es,
                                              n_iter_no_change=ES_PATIENCE, scoring="loss", tol=1e-7, random_state=SEED)
    if algo == "xgb":
        import xgboost as xgb
        return xgb.XGBClassifier(n_estimators=n, learning_rate=cfg["eta"], max_depth=cfg["max_depth"], min_child_weight=cfg["min_child_weight"],
                                 subsample=0.8, colsample_bytree=0.8, tree_method="hist", random_state=SEED, n_jobs=THREADS,
                                 eval_metric="logloss", early_stopping_rounds=ES_PATIENCE if es else None)
    if algo == "lgbm":
        import lightgbm as lgb
        return lgb.LGBMClassifier(n_estimators=n, learning_rate=cfg["learning_rate"], num_leaves=cfg["num_leaves"],
                                  min_child_samples=cfg["min_data_in_leaf"], deterministic=True, force_row_wise=True, random_state=SEED,
                                  n_jobs=THREADS, verbose=-1)
    if algo == "cat":
        import catboost as cb
        kw = dict(early_stopping_rounds=ES_PATIENCE, use_best_model=True) if es else {}
        return cb.CatBoostClassifier(iterations=n, learning_rate=cfg["learning_rate"], depth=cfg["depth"], l2_leaf_reg=cfg["l2_leaf_reg"],
                                     random_seed=SEED, thread_count=THREADS, nan_mode="Min", verbose=0, allow_writing_files=False, **kw)
    raise ValueError(algo)


def usable_cols(X):
    """Mokymo imtyje visiškai tušti stulpeliai praleidžiami (V6.5a v2 apsauga; sprendžiama tik iš mokymo duomenų)."""
    return [c for c in X.columns if X[c].notna().any()]


def fit_es(algo, cfg, Xtr, ytr, Xva, yva, mi_allowed=()):
    """Vienos konfigūracijos vidinė validacija → (val AUC, geriausias iteracijų skaičius)."""
    m = build(algo, cfg, es=algo in BOOSTERS, mi_allowed=mi_allowed)
    if algo == "hgb":
        m.fit(Xtr, ytr, X_val=Xva, y_val=yva)
        best = max(1, m.n_iter_ - ES_PATIENCE) if m.n_iter_ < ES_MAX else m.n_iter_
        s = None
        for i, p in enumerate(m.staged_predict_proba(Xva), 1):
            if i == best:
                s = p[:, 1]
                break
    elif algo == "xgb":
        m.fit(Xtr, ytr, eval_set=[(Xva, yva)], verbose=False)
        best, s = int(m.best_iteration) + 1, m.predict_proba(Xva)[:, 1]
    elif algo == "lgbm":
        import lightgbm as lgb
        m.fit(Xtr, ytr, eval_set=[(Xva, yva)], callbacks=[lgb.early_stopping(ES_PATIENCE, verbose=False)])
        best, s = int(m.best_iteration_ or ES_MAX), m.predict_proba(Xva)[:, 1]
    elif algo == "cat":
        m.fit(Xtr, ytr, eval_set=(Xva, yva))
        best, s = int(m.get_best_iteration()) + 1, m.predict_proba(Xva)[:, 1]
    else:
        m.fit(Xtr, ytr)
        best, s = None, m.predict_proba(Xva)[:, 1]
    return float(roc_auc_score(yva, s)), best


def fit_final(algo, cfg, n_iter, Xtr, ytr, mi_allowed=()):
    return build(algo, cfg, n_iter=n_iter, mi_allowed=mi_allowed).fit(Xtr, ytr)


def tune(algo, feats, inner_tr, inner_va, tid, mi_allowed=()):
    """Vidinė validacija: paskutinė mokymo kohorta (Y − E) su tuo pačiu embargo. Testo metai nenaudojami."""
    ok = (inner_tr[tid].sum() >= MIN_INNER_CLASS and (len(inner_tr) - inner_tr[tid].sum()) >= MIN_INNER_CLASS
          and inner_va[tid].sum() >= MIN_INNER_VAL_POS and (len(inner_va) - inner_va[tid].sum()) >= MIN_INNER_CLASS)
    if not ok:
        return {"cfg": DEFAULTS[algo], "n_iter": DEFAULT_ITER if algo in BOOSTERS else None, "tuned": False, "trials": [],
                "reason": "vidinei validacijai per mažai duomenų – atsarginė konfigūracija"}
    cols = usable_cols(inner_tr[feats])
    trials = []
    for cfg in GRIDS[algo]:
        try:
            auc, best = fit_es(algo, cfg, inner_tr[cols], inner_tr[tid].astype(int), inner_va[cols], inner_va[tid].astype(int), mi_allowed)
            trials.append({"cfg": cfg, "val_auc": r4(auc), "best_iter": best})
        except Exception as e:
            trials.append({"cfg": cfg, "error": f"{type(e).__name__}: {e}"})
    good = [t for t in trials if "val_auc" in t]
    if not good:
        return {"cfg": DEFAULTS[algo], "n_iter": DEFAULT_ITER if algo in BOOSTERS else None, "tuned": False, "trials": trials,
                "reason": "visos konfigūracijos nepavyko – atsarginė"}
    b = max(good, key=lambda t: t["val_auc"])                   # lygybė → pirma tinklelio tvarka
    return {"cfg": b["cfg"], "n_iter": b["best_iter"], "tuned": True, "trials": trials,
            "inner_train_cohorts": sorted(map(int, inner_tr.year.unique())), "inner_val_cohort": int(inner_va.year.iloc[0])}


# ---------------------------------------------------------------- variantai (ablacijos ir kt.)
def variants(meta, family, algo):
    """→ {variantas: (požymiai, parinktys)}. Pagrindinis – fund_v6 (medžiams tree, logit – logit rinkinys)."""
    key = "logit" if algo == "logit" else "tree"
    base = meta[key]
    reg = meta["reg"]
    v = {"main": (base, {})}
    for g in AB1_GROUPS:
        v[f"ab1_{g}"] = ([f for f in base if reg[f]["group"] != g], {"ablation": "AB-1", "group": g})
    v["ab1_new_v6"] = ([f for f in base if reg[f]["origin"] != "v6"], {"ablation": "AB-1", "group": "nauji V6"})
    v["ab2_all"] = (meta["all_logit" if algo == "logit" else "all_tree"], {"ablation": "AB-2"})
    v["ab3_no_missing"] = (base, {"ablation": "AB-3", "no_missing": True})
    v["ab4_size_neutral"] = ([f + "__sn" for f in base if f != "log_public_float"], {"ablation": "AB-4"})
    v["ab5_cov40"] = ([f for f in base if reg[f]["coverage_dev"] >= 0.40], {"ablation": "AB-5"})
    v["ab6_parsimonious"] = ([f for f in PARS_SET[family] if f in base], {"ablation": "AB-6"})
    v["ab8_no_2020_21"] = (base, {"ablation": "AB-8", "drop_train_years": {2020, 2021}})
    v["ab8b_no_covid_label_windows"] = (base, {"ablation": "AB-8b", "drop_train_years": {2019, 2020, 2021}})
    v["abf1_no_f1"] = ([f for f in base if "F1" not in reg[f]["flags"]], {"ablation": "F1"})
    return v


def mi_for(meta, feats, opts):
    if opts.get("no_missing"):
        return ()
    reg = meta["reg"]
    return [f for f in feats if reg.get(f.replace("__sn", ""), {}).get("missing_indicator_allowed")]


# ---------------------------------------------------------------- darbas: vienas tikslas × algoritmas
def run_job(tid, algo, d=None, meta=None, years=TEST_YEARS, out_dir=WORK):
    meta = meta or feature_meta()
    d = load_data(meta=meta) if d is None else d
    fam = TARGETS[tid]
    E = V.embargo_years(tid)
    el = eligible(d, tid)
    var = variants(meta, fam, algo)
    var = {k: (f, o) for k, (f, o) in var.items() if f is not None}
    jobs = [("main", var["main"][0], {}, True), ("cd", var["main"][0], {"company_disjoint": True}, False)]
    jobs += [(k, f, o, False) for k, (f, o) in var.items() if k != "main"]
    if algo in E2_ALGOS:
        jobs.append(("fund_v5", meta["fund_v5_logit" if algo == "logit" else "fund_v5_tree"], {"feature_variant": "fund_v5"}, True))
    preds, info = [], {"target": tid, "algo": algo, "embargo_years": E, "years": {}, "variants": {}, "started": now(),
                       "missing_panel_features": d.attrs.get("missing_panel_features", [])}
    base_feats = var["main"][0]
    for name, feats, opts, _ in jobs:
        miss = [f for f in feats if f not in d.columns]
        info["variants"][name] = {"n_features": len(feats), "opts": {k: (sorted(v) if isinstance(v, set) else v) for k, v in opts.items()},
                                  "missing_columns": miss, "noop": name != "main" and name != "cd" and not opts.get("no_missing")
                                  and not opts.get("drop_train_years") and list(feats) == list(base_feats)}
    tuned = {}
    for Y in years:
        tr, te = V.split(d, tid, Y)
        V.validate_split(tr, te, tid)
        npos = int(tr[tid].sum())
        yi = {"train_rows": len(tr), "train_pos": npos, "train_cohorts": sorted(map(int, tr.year.unique())), "test_rows": len(te),
              "test_pos": int(te[tid].sum()), "purged": tr.attrs["purged"]}
        usable = npos >= MIN_TRAIN_POS and tr.year.nunique() >= MIN_TRAIN_COHORTS and yi["test_pos"] >= MIN_TEST_POS \
            and (len(te) - yi["test_pos"]) >= 1
        yi["usable"] = bool(usable)
        info["years"][int(Y)] = yi
        if not usable:
            continue
        inner_tr, inner_va = V.split(d, tid, Y - E)
        inner_va = inner_va[inner_va.index.isin(tr.index)]
        if len(inner_tr):
            assert inner_tr.year.max() < Y and inner_va.year.max() < Y            # derinimas be testo metų
        pred_rows = el[el.year == Y]
        for name, feats, opts, own_tune in jobs:
            if info["variants"][name]["noop"] or info["variants"][name]["missing_columns"]:
                continue
            try:
                mi = mi_for(meta, feats, opts)
                if own_tune:
                    t0 = tune(algo, feats, inner_tr, inner_va, tid, mi)
                    tuned[(name, Y)] = t0
                    info["variants"][name].setdefault("tuning", {})[int(Y)] = t0
                t0 = tuned[("fund_v5" if name == "fund_v5" else "main", Y)]
                trn = tr
                if opts.get("company_disjoint"):
                    trn = trn[~trn.cik.isin(set(pred_rows.cik))]
                if opts.get("drop_train_years"):
                    if not set(trn.year) & set(opts["drop_train_years"]):
                        info["variants"][name].setdefault("noop_years", []).append(int(Y))   # tų kohortų mokyme nėra (embargo)
                        continue
                    trn = trn[~trn.year.isin(opts["drop_train_years"])]
                if trn[tid].sum() < MIN_TRAIN_POS or trn.year.nunique() < MIN_TRAIN_COHORTS:
                    info["variants"][name].setdefault("skipped_years", {})[int(Y)] = "per mažai mokymo duomenų"
                    continue
                X = trn[feats]
                if opts.get("no_missing") and algo != "logit":
                    med = X.median()
                    X, Xp = X.fillna(med), pred_rows[feats].fillna(med)
                else:
                    Xp = pred_rows[feats]
                cols = usable_cols(X)
                dropped = sorted(set(feats) - set(cols))
                m = fit_final(algo, t0["cfg"], t0["n_iter"], X[cols], trn[tid].astype(int), mi)
                s = m.predict_proba(Xp[cols])[:, 1]
                preds.append(pd.DataFrame({"variant": name, "year": int(Y), "cik": pred_rows.cik.values, "t": pred_rows.t.values, "score": s}))
                info["variants"][name].setdefault("fits", {})[int(Y)] = {"train_rows": int(len(trn)), "train_pos": int(trn[tid].sum()),
                                                                          "dropped_all_nan": dropped, "cfg": t0["cfg"], "n_iter": t0["n_iter"]}
            except Exception as e:
                info["variants"][name].setdefault("failed", {})[int(Y)] = f"{type(e).__name__}: {e}"
                info["variants"][name].setdefault("traceback", traceback.format_exc()[-1500:])
        print(tid, algo, Y, "ok", flush=True)
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.join(out_dir, f"pred_{tid}_{algo}")
    (pd.concat(preds) if preds else pd.DataFrame(columns=["variant", "year", "cik", "t", "score"])).to_csv(stem + ".csv.gz", index=False)
    info["finished"] = now()
    json.dump(info, open(stem + ".json", "w"), ensure_ascii=False, indent=1, default=str)
    return info


# ---------------------------------------------------------------- etalonai
def pct_rank(s):
    return s.rank(pct=True)


def piotroski(x):
    """Piotroski F-score aproksimacija iš turimų PIT požymių (7 iš 9 komponentų; ΔROA ir Δturto apyvartos nėra). Dalis teigiamų."""
    comp = pd.DataFrame({
        "roa_pos": (x.roa > 0).where(x.roa.notna()),
        "cfo_pos": (x.ttm_cfo > 0).where(x.ttm_cfo.notna()),
        "accrual": (x.accruals < 0).where(x.accruals.notna()),
        "lever_down": (x.debt_g < 0).where(x.debt_g.notna()),
        "liquid_up": (x.current_ratio_chg > 0).where(x.current_ratio_chg.notna()),
        "no_issue": (x.dilution <= 0).where(x.dilution.notna()),
        "gm_up": (x.q_gm_chg_pp_yoy > 0).where(x.q_gm_chg_pp_yoy.notna()),
    }).astype(float)
    return comp.mean(axis=1)


def rule_scores(x, family):
    """Nemokomi etalonai (skerspjūvis datai t; trūkstama → kohortos mediana, kaip V5)."""
    med = lambda s: s.astype(float).fillna(s.astype(float).median())
    if family == "A":
        return {"last_growth": med(x.rev_g), "accel": med(x.accel), "size": med(x.log_public_float)}
    q = pd.concat([pct_rank(x.roa), pct_rank(x.gp_assets), pct_rank(x.cfo_pos_share)], axis=1).mean(axis=1, skipna=True).fillna(0.5)
    return {"quality_rule": q, "fcf_margin_rule": med(x.fcf_margin), "piotroski": med(piotroski(x))}


def wy_auc(y, s, years):
    a = []
    for yr in np.unique(years):
        m = years == yr
        if 0 < y[m].sum() < m.sum():
            a.append(roc_auc_score(y[m], s[m]))
    return float(np.mean(a)) if a else 0.5


def baseline_scores(d, tid, family, meta, Y, tr, rows):
    """Etalonų balai eilutėms `rows` (testo kohorta). Ženklas parenkamas TIK mokymo duomenyse (metų viduje AUC ≥ 0,5)."""
    out = {}
    rs_te = rule_scores(rows, family)
    rs_tr = {}
    for yr, g in tr.groupby("year"):
        for k, v in rule_scores(g, family).items():
            rs_tr.setdefault(k, []).append(v)
    ytr, yrs = tr[tid].astype(int).values, tr.year.values
    for k, v in rs_te.items():
        s_tr = pd.concat(rs_tr[k]).loc[tr.index].values
        sign = 1 if wy_auc(ytr, s_tr, yrs) >= 0.5 else -1
        out[k] = (sign * v.values, sign)
    feats = [f for f in PARS_LOGIT[family] if f in meta["logit"]]
    m = LogitPipe(0.1, "l2", mi_for(meta, feats, {})).fit(tr[feats], tr[tid].astype(int))
    out["pars_logit"] = (m.predict_proba(rows[feats])[:, 1], 1)
    return out


# ---------------------------------------------------------------- metrikos ir statistika
def metrics(y, s):
    y, s = np.asarray(y, int), np.asarray(s, float)
    n, pos = len(y), int(y.sum())
    if pos == 0 or pos == n:
        return None
    o = np.lexsort((np.arange(n), -s))                         # deterministinis lygybių skaidymas
    k10 = max(1, int(math.ceil(TOP_FRAC * n)))
    return {"auc": float(roc_auc_score(y, s)), "prauc": float(average_precision_score(y, s)), "p10": float(y[o[:k10]].mean()),
            "p25": float(y[o[:TOP_N]].mean()), "n": n, "pos": pos, "prev": pos / n}


def random_metrics(y):
    p = float(np.mean(y))
    return {"auc": 0.5, "prauc": p, "p10": p, "p25": p, "n": len(y), "pos": int(np.sum(y)), "prev": p}


def compare(ma, mb, metric, years=None, seed=0):
    """Metų lygio skirtumai (ma − mb). PI – blokinis bootstrap pagal kohortos metus (2 000); p – vienpusis t testas per metus."""
    ys = sorted(set(ma) & set(mb) if years is None else set(ma) & set(mb) & set(years))
    ys = [y for y in ys if ma[y] is not None and mb[y] is not None]
    if not ys:
        return {"n_years": 0}
    dlt = np.array([ma[y][metric] - mb[y][metric] for y in ys])
    rng = np.random.default_rng(seed)
    bs = dlt[rng.integers(0, len(dlt), size=(N_BOOT, len(dlt)))].mean(axis=1)
    sd = dlt.std(ddof=1) if len(dlt) > 1 else float("nan")
    if len(dlt) > 1 and sd > 0:
        p = float(1 - stats.t.cdf(dlt.mean() / (sd / math.sqrt(len(dlt))), df=len(dlt) - 1))
    else:
        p = 0.0 if (len(dlt) > 1 and dlt.mean() > 0) else 1.0
    return {"n_years": len(ys), "years": ys, "a": r4(np.mean([ma[y][metric] for y in ys])), "b": r4(np.mean([mb[y][metric] for y in ys])),
            "delta": r4(dlt.mean()), "ci95": [r4(np.quantile(bs, .025)), r4(np.quantile(bs, .975))], "p_one_sided": p,
            "p_boot_empirical": float((1 + (bs <= 0).sum()) / (N_BOOT + 1)), "wins": int((dlt > 0).sum()),
            "per_year": {int(y): r4(x) for y, x in zip(ys, dlt)}}


def holm(ps):
    """→ Holm pakoreguotos p (tvarka kaip įvestis)."""
    ps = np.asarray(ps, float)
    o = np.argsort(ps, kind="stable")
    m = len(ps)
    adj = np.empty(m)
    run = 0.0
    for i, j in enumerate(o):
        run = max(run, min(1.0, (m - i) * ps[j]))
        adj[j] = run
    return adj


def bh(ps):
    ps = np.asarray(ps, float)
    m = len(ps)
    o = np.argsort(ps, kind="stable")
    adj = np.empty(m)
    run = 1.0
    for i in range(m - 1, -1, -1):
        j = o[i]
        run = min(run, ps[j] * m / (i + 1))
        adj[j] = run
    return adj


def sub_label(pos):
    return "per maža" if pos < SUB_SMALL else ("ribota" if pos < SUB_LIMITED else "pakankama")


# ---------------------------------------------------------------- agregavimas
def yearly(frame, score_col, label_col, w_col=None):
    """{metai: metrikos} vienam balui."""
    out = {}
    for yr, g in frame.groupby("year"):
        if w_col is None:
            out[int(yr)] = metrics(g[label_col].values, g[score_col].values)
        else:
            y, s, w = g[label_col].values.astype(int), g[score_col].values, g[w_col].values
            if 0 < y.sum() < len(y):
                out[int(yr)] = {"auc": float(roc_auc_score(y, s, sample_weight=w)), "prauc": float(average_precision_score(y, s, sample_weight=w))}
            else:
                out[int(yr)] = None
    return out


def mean_metric(ym, k):
    v = [x[k] for x in ym.values() if x is not None]
    return r4(np.mean(v)) if v else None


def aggregate(pred_dir=WORK, d=None, meta=None, commit=None, out_dir=OUT, log_path=LOG):
    meta = meta or feature_meta()
    d = load_data(meta=meta) if d is None else d
    commit = commit or os.popen("git rev-parse HEAD").read().strip()
    res = {"stage": "V6.5b", "purpose": "A ir B pagrindinių tikslų eksperimentai – tyrimas, ne investavimo signalas", "code_commit": commit,
           "generated": now(), "feature_set_sha": meta["sha"], "targets_sha": V.TARGETS_V63_SHA, "states_sha": STATES_SHA, "panel_sha": PANEL_SHA,
           "scope_note": "Standartiniai rezultatai galioja turimų (complete) etikečių imčiai, ne visai rinkai.", "targets": {}}
    log_recs = []
    for tid, fam in TARGETS.items():
        try:
            res["targets"][tid] = aggregate_target(tid, fam, d, meta, pred_dir, commit, log_recs)
        except Exception as e:
            res["targets"][tid] = {"status": "failed", "error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc()[-3000:]}
            log_recs.append({"stage": "V6.5b", "task": "aggregate", "target": tid, "status": "failed", "error": str(e)})
    os.makedirs(out_dir, exist_ok=True)
    json.dump(res, open(os.path.join(out_dir, "results_v65b.json"), "w"), ensure_ascii=False, indent=1, default=str)
    os.makedirs(os.path.dirname(log_path) or ".", exist_ok=True)
    with open(log_path, "a") as f:
        for r in log_recs:
            r.setdefault("ts", now())
            r.setdefault("code_commit", commit)
            r["exp_id"] = hashlib.sha256((json.dumps({k: r.get(k) for k in ("target", "algo", "variant", "task", "baseline")}, sort_keys=True)
                                          + commit).encode()).hexdigest()[:12]
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True, default=str) + "\n")
    return res


def aggregate_target(tid, fam, d, meta, pred_dir, commit, log_recs):
    E = V.embargo_years(tid)
    el = eligible(d, tid).copy()
    st = el[f"{tid}__status_v64"]
    el["_complete"] = (el[f"{tid}__status"] == "complete") & el[tid].notna()
    el["_acq_unknown"] = st == "acquired_unknown"
    el["_hist"] = pd.cut(el.n_quarters_hist, [b[0] for b in HIST_BINS] + [HIST_BINS[-1][1]], labels=[b[2] for b in HIST_BINS]).astype(str)
    el["_regime"] = el.year.map(lambda y: next(k for k, r in REGIMES.items() if y in r))
    key = ["cik", "t"]
    # modelių prognozės
    infos, P_ = {}, []
    for algo in ALGOS:
        stem = os.path.join(pred_dir, f"pred_{tid}_{algo}")
        if not os.path.exists(stem + ".json"):
            infos[algo] = {"status": "missing"}
            continue
        infos[algo] = json.load(open(stem + ".json"))
        p = pd.read_csv(stem + ".csv.gz")
        p["algo"] = algo
        P_.append(p)
    Pm = pd.concat(P_) if P_ else pd.DataFrame(columns=["variant", "year", "cik", "t", "score", "algo"])
    years_info = next((i["years"] for i in infos.values() if "years" in i), {})
    years = sorted(int(y) for y, v in years_info.items() if v.get("usable"))
    out = {"family": fam, "embargo_years": E, "test_years": years, "years_info": years_info,
           "sample_sufficient": len(years) >= MIN_VALID_YEARS, "algorithms": {}, "baselines": {}, "jobs": {}}
    for a, i in infos.items():
        out["jobs"][a] = {"status": i.get("status", "ok"), "variants": {k: {kk: vv for kk, vv in v.items() if kk not in ("traceback",)}
                                                                        for k, v in i.get("variants", {}).items()}}
    # etalonų balai (standartinis ir be testo įmonių mokymas)
    B = {}
    for Y in years:
        tr, te = V.split(d, tid, Y)
        rows = el[el.year == Y]
        for mode, trn in (("std", tr), ("cd", tr[~tr.cik.isin(set(rows.cik))])):
            for k, (s, sign) in baseline_scores(d, tid, fam, meta, Y, trn, rows).items():
                B.setdefault((mode, k), []).append(pd.DataFrame({"cik": rows.cik.values, "t": rows.t.values, "year": Y, "score": s, "sign": sign}))
    B = {k: pd.concat(v) for k, v in B.items()}
    base_names = list(dict.fromkeys(k for (_, k) in B))

    def frame(scores):
        return el[el.year.isin(years)].merge(scores[key + ["score"]], on=key, how="inner")

    def ym_for(scores, scen="base", mask=None):
        f = frame(scores)
        if mask is not None:
            f = f[mask(f)]
        if scen == "base":
            f = f[f._complete]
            return yearly(f.assign(_y=f[tid].astype(int)), "score", "_y")
        f = f[f._complete | f._acq_unknown]
        lab = np.where(f._acq_unknown, 0 if scen == "L" else 1, f[tid].fillna(0)).astype(int)
        return yearly(f.assign(_y=lab), "score", "_y")

    def ym_random(scen="base"):
        f = el[el.year.isin(years)]
        f = f[f._complete] if scen == "base" else f[f._complete | f._acq_unknown]
        lab = f[tid].fillna(0) if scen == "base" else np.where(f._acq_unknown, 0 if scen == "L" else 1, f[tid].fillna(0))
        return {int(y): random_metrics(np.asarray(lab)[f.year.values == y].astype(int)) for y in years}

    YM = {}                                                         # (rūšis, vardas, scenarijus) → {metai: metrikos}
    for scen in ("base", "L", "U"):
        for (mode, k), s in B.items():
            YM[("b_" + mode, k, scen)] = ym_for(s, scen)
        YM[("b_std", "random", scen)] = ym_random(scen)
        YM[("b_cd", "random", scen)] = YM[("b_std", "random", scen)]
        for (algo, var), s in Pm.groupby(["algo", "variant"]):
            if scen != "base" and var not in ("main",):
                continue
            YM[("m_" + algo, var, scen)] = ym_for(s, scen)
    bnames = base_names + ["random"]
    for mode in ("std", "cd"):                                     # pastovus balas (AUC 0,5) – tik jungimams, jei stipriausias būtų „random“
        r_ = el[el.year.isin(years)]
        B[(mode, "random")] = pd.DataFrame({"cik": r_.cik.values, "t": r_.t.values, "year": r_.year.values, "score": 0.5, "sign": 1})
    # atsitiktinio etalono pasiskirstymas (≥ 1 000 sėklų) – informacija
    rnd = {}
    for Y in years:
        f = el[(el.year == Y) & el._complete]
        yv = f[tid].astype(int).values
        rng = np.random.default_rng(1000 + Y)
        a = np.array([roc_auc_score(yv, rng.random(len(yv))) for _ in range(N_RANDOM)])
        rnd[Y] = {"mean": r4(a.mean()), "q2.5": r4(np.quantile(a, .025)), "q97.5": r4(np.quantile(a, .975))}
    out["random_baseline_distribution"] = {"seeds": N_RANDOM, "by_year": rnd}
    # etalonų suvestinė ir stipriausias
    for b in bnames:
        ym = YM[("b_std", b, "base")]
        out["baselines"][b] = {m: mean_metric(ym, m) for m in ("auc", "prauc", "p10", "p25")}
        if b in base_names:
            sg = B[("std", b)].groupby("year").sign.first().to_dict()
            out["baselines"][b]["sign_by_year"] = {int(k): int(v) for k, v in sg.items()}
    strongest = {m: max(bnames, key=lambda b: out["baselines"][b][m] or -1) for m in ("auc", "prauc", "p10", "p25")}
    out["strongest_baseline"] = strongest
    out["primary_baseline"] = PRIMARY[fam]
    log_recs += [{"stage": "V6.5b", "task": "baseline", "target": tid, "baseline": b, "status": "ok", "metrics": out["baselines"][b]} for b in bnames]
    # hipotezės (Holm šeima = šis tikslas / šeima: algoritmai × požymių variantai × etalonai × metrikos + ablacijos)
    H = []
    for algo in ALGOS:
        for var in ("main", "fund_v5"):
            if ("m_" + algo, var, "base") not in YM:
                continue
            for b in bnames:
                for m in ("auc", "prauc"):
                    c = compare(YM[("m_" + algo, var, "base")], YM[("b_std", b, "base")], m)
                    if c.get("n_years"):
                        H.append({"id": f"{algo}|{var}|{b}|{m}", "algo": algo, "variant": var, "baseline": b, "metric": m, **c})
        for var in sorted({v for (k, v, s) in YM if k == "m_" + algo and s == "base" and (v.startswith("ab"))}):
            c = compare(YM[("m_" + algo, var, "base")], YM[("b_std", strongest["auc"], "base")], "auc")
            if c.get("n_years"):
                H.append({"id": f"{algo}|{var}|{strongest['auc']}|auc", "algo": algo, "variant": var, "baseline": strongest["auc"], "metric": "auc", **c})
    ps = [h["p_one_sided"] for h in H]
    for h, a, q in zip(H, holm(ps) if H else [], bh(ps) if H else []):
        h["p_holm"], h["p_bh"] = float(a), float(q)
        h["holm_reject"], h["bh_reject"] = bool(a <= ALPHA_HOLM), bool(q <= Q_BH)
    out["holm_family_size"] = len(H)
    out["hypotheses"] = H
    Hd = {h["id"]: h for h in H}
    # algoritmų vertinimas
    for algo in ALGOS:
        k = ("m_" + algo, "main", "base")
        if k not in YM:
            out["algorithms"][algo] = {"status": "missing"}
            continue
        out["algorithms"][algo] = evaluate_algo(tid, fam, algo, el, years, YM, Pm, B, strongest, bnames, Hd, frame, ym_for, d, meta, E,
                                                infos[algo].get("variants", {}))
        log_recs.append({"stage": "V6.5b", "task": "model", "target": tid, "algo": algo, "variant": "main", "status": "ok",
                         "metrics": out["algorithms"][algo]["summary"], "acceptance": out["algorithms"][algo]["acceptance"]["passed"],
                         "configs": infos[algo].get("variants", {}).get("main", {}).get("tuning")})
        for var, vi in infos[algo].get("variants", {}).items():
            if var == "main":
                continue
            ym = YM.get(("m_" + algo, var, "base"))
            log_recs.append({"stage": "V6.5b", "task": "model_variant", "target": tid, "algo": algo, "variant": var,
                             "status": "failed" if vi.get("failed") else ("noop" if vi.get("noop") else ("ok" if ym else "skipped")),
                             "error": vi.get("failed"), "metrics": {m: mean_metric(ym, m) for m in ("auc", "prauc")} if ym else None})
    # sprendimas tikslui
    passed = [a for a, v in out["algorithms"].items() if v.get("acceptance", {}).get("passed")]
    unstable = any(v.get("acceptance", {}).get("criteria", {}).get("C5_bounds", {}).get("unstable") for v in out["algorithms"].values())
    if not out["sample_sufficient"]:
        verdict = "INSUFFICIENT EVIDENCE"
    elif passed:
        verdict = "ADVANTAGE SHOWN ON DEVELOPMENT DATA (tiriamasis; ne naudojimui; H1 neatidarytas)"
    else:
        verdict = "PREDICTIVE VALUE NOT PROVEN"
    flags = []
    if unstable:
        flags.append("INSUFFICIENT EVIDENCE: acquired_unknown 0/1 ribos keičia išvadą (nestabilu)")
    out["verdict"] = {"label": verdict, "algorithms_passing_all": passed, "flags": flags}
    out["ipw_sensitivity"] = ipw(tid, fam, el, years, Pm, B, strongest, d, meta)
    log_recs.append({"stage": "V6.5b", "task": "decision", "target": tid, "status": "ok", "verdict": out["verdict"],
                     "holm_family_size": len(H)})
    return out


def evaluate_algo(tid, fam, algo, el, years, YM, Pm, B, strongest, bnames, Hd, frame, ym_for, d, meta, E, vinfo):
    mk = lambda var, scen="base": YM.get(("m_" + algo, var, scen))
    main = mk("main")
    o = {"summary": {m: mean_metric(main, m) for m in ("auc", "prauc", "p10", "p25")},
         "per_year": {y: ({k: r4(v) for k, v in m.items()} if m else None) for y, m in main.items()}}
    sb = strongest["auc"]
    C = {}
    # C1: ΔAUC ir ΔPR-AUC prieš stipriausią (pagal tą metriką) ir pirminį etaloną; PI > 0 ir Holm
    c1 = {}
    for m in ("auc", "prauc"):
        for role, b in (("strongest", strongest[m]), ("primary", PRIMARY[fam])):
            h = Hd.get(f"{algo}|main|{b}|{m}", {})
            c1[f"{m}_{role}"] = {"baseline": b, "delta": h.get("delta"), "ci95": h.get("ci95"), "p_holm": h.get("p_holm"),
                                 "ok": bool(h and h["ci95"][0] > 0 and h["holm_reject"])}
    C["C1_ranking"] = {"detail": c1, "passed": all(v["ok"] for v in c1.values())}
    # C2: Precision@K ≥ stipriausias (pagal tą K) + 3 p. p.; K = top 10 % (V6.4) ir top 25 (protokolas)
    c2 = {}
    for m in ("p10", "p25"):
        bm = max(bnames, key=lambda b: mean_metric(YM[("b_std", b, "base")], m) or -1)
        a, bv = mean_metric(main, m), mean_metric(YM[("b_std", bm, "base")], m)
        c2[m] = {"model": a, "strongest": bm, "baseline": bv, "margin": r4(a - bv) if a is not None and bv is not None else None,
                 "ok": a is not None and bv is not None and a >= bv + PREC_MARGIN}
    C["C2_precision"] = {"detail": c2, "passed": all(v["ok"] for v in c2.values())}
    # C3: ≥ 70 % metų geriau; be 2020–2021 pranašumas išlieka (PI > 0); jokiame režime reikšmingai blogiau
    cy = compare(main, YM[("b_std", sb, "base")], "auc")
    need = math.ceil(YEAR_WIN_SHARE * cy["n_years"] - 1e-9)
    no_covid = compare(main, YM[("b_std", sb, "base")], "auc", years=[y for y in years if y not in COVID_YEARS])
    covid = compare(main, YM[("b_std", sb, "base")], "auc", years=[y for y in years if y in COVID_YEARS])
    reg = {}
    for rname, rr in REGIMES.items():
        c = compare(main, YM[("b_std", sb, "base")], "auc", years=[y for y in years if y in rr])
        if c.get("n_years"):
            reg[rname] = {k: c[k] for k in ("n_years", "delta", "ci95")}
            reg[rname]["significantly_worse"] = bool(c["ci95"][1] < 0)
    C["C3_stability"] = {"wins": cy["wins"], "n_years": cy["n_years"], "needed": need, "per_year_delta": cy["per_year"],
                         "without_2020_21": {k: no_covid.get(k) for k in ("n_years", "delta", "ci95")},
                         "only_2020_21": {k: covid.get(k) for k in ("n_years", "delta", "ci95")}, "regimes": reg,
                         "passed": bool(cy["wins"] >= need and no_covid.get("n_years") and no_covid["ci95"][0] > 0
                                        and not any(v["significantly_worse"] for v in reg.values()))}
    # C4: pogrupiai (kainų buvimas, dydžio kvintiliai, sektorius, istorijos ilgis) – nė viename pakankamame reikšmingai blogiau
    subs = subgroup_table(tid, algo, el, years, Pm, B, sb)
    worse = [f"{g}={v}" for g, gv in subs.items() for v, r in gv.items() if r["sample"] == "pakankama" and r.get("significantly_worse")]
    pr = subs.get("priced", {})
    only_priced = bool(pr.get("1", {}).get("delta") is not None and pr["1"]["delta"] > 0 and pr.get("0", {}).get("sample") == "pakankama"
                       and pr["0"].get("delta") is not None and pr["0"]["delta"] <= 0)
    C["C4_subgroups"] = {"significantly_worse": worse, "advantage_only_priced": only_priced, "passed": not worse and not only_priced}
    # C5: išlikimo kontrolės – acquired_unknown = 0 / 1 ribos nekeičia C1 (AUC prieš stipriausią) išvados ir ženklo
    bnd = {}
    for scen in ("base", "L", "U"):
        c = compare(mk("main", scen), YM[("b_std", sb, scen)], "auc")
        bnd[scen] = {"delta": c.get("delta"), "ci95": c.get("ci95"), "ci_lower_gt0": bool(c.get("ci95") and c["ci95"][0] > 0)}
    concl = {bnd[s]["ci_lower_gt0"] for s in bnd}
    signs = {np.sign(bnd[s]["delta"]) for s in bnd if bnd[s]["delta"] is not None}
    unstable = len(concl) > 1 or len(signs) > 1
    C["C5_bounds"] = {"detail": bnd, "unstable": unstable, "passed": not unstable}
    # C6: ablacija – pašalinus bet kurią vieną požymių grupę (AB-1), pranašumas išlieka (PI > 0 ir Holm)
    ab = {}
    for g in AB1_GROUPS + ["new_v6"]:
        var = f"ab1_{g}"
        h = Hd.get(f"{algo}|{var}|{sb}|auc")
        if h is None:
            vi = vinfo.get(var, {})
            ab[g] = {"status": "noop" if vi.get("noop") else "missing_or_failed", "ok": bool(vi.get("noop")), "error": vi.get("failed")}
            continue
        ab[g] = {"delta": h["delta"], "ci95": h["ci95"], "p_holm": h["p_holm"], "ok": bool(h["ci95"][0] > 0 and h["holm_reject"])}
    other_ab = {}
    for var in ("ab2_all", "ab3_no_missing", "ab4_size_neutral", "ab5_cov40", "ab6_parsimonious", "ab8_no_2020_21",
                "ab8b_no_covid_label_windows", "abf1_no_f1"):
        h = Hd.get(f"{algo}|{var}|{sb}|auc")
        other_ab[var] = {"delta": h["delta"], "ci95": h["ci95"], "p_holm": h["p_holm"]} if h else {"status": "noop_or_missing"}
    C["C6_ablation"] = {"ab1": ab, "other": other_ab, "passed": all(v["ok"] for v in ab.values()) and any("delta" in v for v in ab.values())}
    C["C7_calibration"] = {"passed": True, "note": "Tikimybės nerodomos – tik rangai (kriterijus netaikomas)."}
    # 8 sk.: pranašumas prieš stipriausią < 0,02 AUC → neįrodyta
    d_auc = Hd.get(f"{algo}|main|{sb}|auc", {}).get("delta")
    C["F_min_delta"] = {"delta_auc": d_auc, "min": MIN_DELTA_AUC, "passed": bool(d_auc is not None and d_auc >= MIN_DELTA_AUC)}
    o["acceptance"] = {"criteria": C, "passed": all(v["passed"] for v in C.values())}
    o["subgroups"] = subs
    # įmonių atskyrimas (jautrumas): galutinis AUC, pokytis nuo standartinio, skirtumas nuo etalono (taip pat be testo įmonių)
    cdm = mk("cd")
    if cdm:
        ch = compare(cdm, main, "auc")
        cb = compare(cdm, YM[("b_cd", sb, "base")], "auc")
        o["company_disjoint"] = {"auc_final": mean_metric(cdm, "auc"), "prauc_final": mean_metric(cdm, "prauc"),
                                 "auc_standard": mean_metric(main, "auc"),
                                 "change_vs_standard": {k: ch.get(k) for k in ("delta", "ci95")},
                                 "delta_vs_strongest_baseline_cd": {"baseline": sb, "baseline_auc_cd": mean_metric(YM[("b_cd", sb, "base")], "auc"),
                                                                    "delta": cb.get("delta"), "ci95": cb.get("ci95")}}
    # įmonių klasterių bootstrap (jautrumas) – ΔAUC prieš stipriausią
    o["company_cluster_bootstrap"] = company_boot(tid, el, years, Pm, B, algo, sb, frame)
    # etikečių prieinamumo mechanizmas: ar modelio balas susijęs su etiketės buvimu
    o["label_availability"] = availability(tid, el, years, Pm, B, algo, sb)
    return o


def company_boot(tid, el, years, Pm, B, algo, sb, frame):
    s_m = Pm[(Pm.algo == algo) & (Pm.variant == "main")]
    f = frame(s_m)
    f = f[f._complete].merge(B[("std", sb)][["cik", "t", "score"]].rename(columns={"score": "sb"}), on=["cik", "t"])
    y, sm, sbv, yr = f[tid].astype(int).values, f.score.values, f.sb.values, f.year.values
    ciks = f.cik.values
    uc, inv = np.unique(ciks, return_inverse=True)
    rng = np.random.default_rng(11)
    ds = []
    for _ in range(N_BOOT_COMPANY):
        w = np.bincount(rng.integers(0, len(uc), len(uc)), minlength=len(uc))[inv].astype(float)
        a = []
        for Y in years:
            m = (yr == Y) & (w > 0)
            if 0 < y[m].sum() < m.sum():
                a.append(roc_auc_score(y[m], sm[m], sample_weight=w[m]) - roc_auc_score(y[m], sbv[m], sample_weight=w[m]))
        if a:
            ds.append(np.mean(a))
    return {"n": len(ds), "ci95": [r4(np.quantile(ds, .025)), r4(np.quantile(ds, .975))] if ds else None, "baseline": sb}


def subgroup_table(tid, algo, el, years, Pm, B, sb):
    s_m = Pm[(Pm.algo == algo) & (Pm.variant == "main")][["cik", "t", "score"]]
    f = el[el.year.isin(years) & el._complete].merge(s_m, on=["cik", "t"]).merge(
        B[("std", sb)][["cik", "t", "score"]].rename(columns={"score": "sb"}), on=["cik", "t"])
    f["_y"] = f[tid].astype(int)
    f["pfq_"] = f.pfq.map(lambda x: "nan" if pd.isna(x) else str(int(x)))
    f["priced_"] = f.priced.map(lambda x: "nan" if pd.isna(x) else str(int(x)))
    out = {}
    for g, col in (("priced", "priced_"), ("size_quintile", "pfq_"), ("sector", "sector_hist"), ("history", "_hist"), ("regime", "_regime")):
        res = {}
        for v, h in f.groupby(col, dropna=False):
            pos = int(h._y.sum())
            ma, mb = {}, {}
            for Y, hy in h.groupby("year"):
                if hy._y.sum() >= SUB_YEAR_MIN and (len(hy) - hy._y.sum()) >= SUB_YEAR_MIN:
                    ma[int(Y)], mb[int(Y)] = metrics(hy._y, hy.score), metrics(hy._y, hy.sb)
            r = {"n": int(len(h)), "pos": pos, "sample": sub_label(pos), "years_evaluable": len(ma)}
            if ma:
                c = compare(ma, mb, "auc")
                r.update(auc_model=mean_metric(ma, "auc"), auc_baseline=mean_metric(mb, "auc"), prauc_model=mean_metric(ma, "prauc"),
                         p10_model=mean_metric(ma, "p10"), p10_baseline=mean_metric(mb, "p10"), delta=c["delta"], ci95=c["ci95"],
                         significantly_worse=bool(c["n_years"] >= 2 and c["ci95"][1] < 0))
            res[str(v)] = r
        out[g] = res
    return out


def availability(tid, el, years, Pm, B, algo, sb):
    """Modelio ir stipriausio etalono balų ryšys su etiketės buvimu (V6.5a mechanizmai), testo kohortose, AUC metų viduje."""
    s_m = Pm[(Pm.algo == algo) & (Pm.variant == "main")][["cik", "t", "score"]]
    f = el[el.year.isin(years)].merge(s_m, on=["cik", "t"]).merge(B[("std", sb)][["cik", "t", "score"]].rename(columns={"score": "sb"}),
                                                                   on=["cik", "t"])
    st = f[f"{tid}__status_v64"]
    mech = {"avail": (np.ones(len(f), bool), (st == "complete")), "exit": (st.isin(EXIT | {"complete"}), st.isin(EXIT)),
            "acq": (st.isin({"acquired_unknown", "complete"}), st == "acquired_unknown"), "data": (st.isin(DATA | {"complete"}), st.isin(DATA))}
    out = {"available_share": r4((st == "complete").mean()), "n_eligible": int(len(f))}
    for k, (m, y) in mech.items():
        m, y = np.asarray(m), np.asarray(y).astype(int)
        g = f[m]
        yy, yrs = y[m], g.year.values
        if 0 < yy.sum() < len(yy):
            out[k] = {"n": int(m.sum()), "pos": int(yy.sum()), "auc_model_score": r4(wy_auc(yy, g.score.values, yrs)),
                      "auc_strongest_baseline": r4(wy_auc(yy, g.sb.values, yrs))}
    return out


def ipw(tid, fam, el, years, Pm, B, strongest, d, meta):
    """PAPILDOMA jautrumo analizė (ne pagrindinis rezultatas). Svoriai = 1 / P(etiketė prieinama | PIT požymiai); P modelis mokomas
    tik ankstesnėse kohortose (≤ Y − E), kurių etiketės būsena žinoma iki testo datos. IPW negali pataisyti neidentifikuojamų
    (nuo nestebimų rezultatų priklausančių) trūkumo mechanizmų."""
    E = V.embargo_years(tid)
    feats = meta["logit"]
    mi = mi_for(meta, feats, {})
    sb = strongest["auc"]
    W, single = [], []
    for Y in years:
        trn = el[el.year <= Y - E]
        h = V.load_config()["targets"][tid]["horizon_months"]
        known = pd.to_datetime(trn.t) + pd.DateOffset(months=h) + pd.Timedelta(days=120)
        trn = trn[known <= pd.Timestamp(f"{Y}-12-31")]
        ya = (trn[f"{tid}__status_v64"] == "complete").astype(int)
        te = el[(el.year == Y) & el._complete]
        if ya.nunique() < 2:                                       # visos etiketės prieinamos → svoriai 1 (registruojama)
            single.append(int(Y))
            p = np.ones(len(te))
        else:
            p = LogitPipe(0.1, "l2", mi).fit(trn[feats], ya).predict_proba(te[feats])[:, 1]
        W.append(pd.DataFrame({"cik": te.cik.values, "t": te.t.values, "year": Y, "p_avail": p, "w_raw": 1 / np.clip(p, 1e-6, 1)}))
    W = pd.concat(W)
    out = {"warning": "Papildoma jautrumo analizė. Pagrindiniai rezultatai – be svorių. IPW koreguoja tik dėl stebimų PIT požymių; "
                      "jei etiketės buvimas priklauso nuo paties (nestebimo) rezultato (pvz., įsigijimai, acquired_unknown), "
                      "IPW to neišsprendžia – toks mechanizmas neidentifikuojamas.", "availability_model": "L2 logit (C = 0,1), fund_v6_logit, "
           "mokymas ≤ Y − E", "single_class_years": single, "clips": {}}
    for clip in IPW_CLIPS:
        Wc = W.copy()
        parts = []
        for Y, g in Wc.groupby("year"):
            w = g.w_raw.values.copy()
            if clip == "p99":
                w = np.minimum(w, np.quantile(w, .99))
            elif clip == "p95":
                w = np.minimum(w, np.quantile(w, .95))
            elif clip.startswith("cap"):
                w = np.minimum(w, float(clip[3:]))
            w = w / w.mean()
            parts.append(g.assign(w=w))
        Wc = pd.concat(parts)
        ess = {int(Y): r4(g.w.sum() ** 2 / (g.w ** 2).sum() / len(g)) for Y, g in Wc.groupby("year")}
        q = np.quantile(Wc.w, [0, .5, .9, .99, 1])
        res = {"weight_quantiles_normalized": {"min": r4(q[0]), "p50": r4(q[1]), "p90": r4(q[2]), "p99": r4(q[3]), "max": r4(q[4])},
               "ess_share_by_year": ess, "ess_total": int(sum(g.w.sum() ** 2 / (g.w ** 2).sum() for _, g in Wc.groupby("year"))),
               "n_total": int(len(Wc)), "algorithms": {}}
        sbs = el[["cik", "t", "year", tid]].merge(B[("std", sb)][["cik", "t", "score"]], on=["cik", "t"]).merge(Wc[["cik", "t", "w"]], on=["cik", "t"])
        ymb = yearly(sbs.assign(_y=sbs[tid].astype(int)), "score", "_y", "w")
        for algo in ALGOS:
            s = Pm[(Pm.algo == algo) & (Pm.variant == "main")][["cik", "t", "score"]]
            if not len(s):
                continue
            f = el[["cik", "t", "year", tid]].merge(s, on=["cik", "t"]).merge(Wc[["cik", "t", "w"]], on=["cik", "t"])
            yma = yearly(f.assign(_y=f[tid].astype(int)), "score", "_y", "w")
            ca, cp = compare(yma, ymb, "auc"), compare(yma, ymb, "prauc")
            res["algorithms"][algo] = {"auc_w": mean_metric(yma, "auc"), "auc_w_baseline": mean_metric(ymb, "auc"),
                                       "delta_auc_w": ca.get("delta"), "ci95_auc": ca.get("ci95"),
                                       "delta_prauc_w": cp.get("delta"), "ci95_prauc": cp.get("ci95")}
        out["clips"][clip] = res
    return out


# ---------------------------------------------------------------- SHA patikra
def sha_report():
    fs = json.load(open(FEATURE_SET))
    rep = {"generated": now(),
           "feature_set": {"expected": V.FEATURE_SET_SHA, "stored": fs["sha256"],
                           "recomputed": P.canonical_sha({k: v for k, v in fs.items() if k not in ("sha256", "sha256_method")})},
           "targets_v63": {"expected": V.TARGETS_V63_SHA, "actual": V.sha256(V.TARGETS_V63)},
           "states_v64": {"expected": STATES_SHA, "actual": V.sha256(STATES)}}
    if os.path.exists(PANEL):
        rep["panel_v62"] = {"expected": PANEL_SHA, "actual": V.sha256(PANEL)}
    ok = rep["feature_set"]["stored"] == rep["feature_set"]["recomputed"] == V.FEATURE_SET_SHA
    ok &= all(v["expected"] == v["actual"] for k, v in rep.items() if isinstance(v, dict) and "actual" in v)
    rep["all_match"] = bool(ok)
    return rep


def env_report():
    import importlib
    libs = {}
    for m in ("numpy", "pandas", "sklearn", "scipy", "xgboost", "lightgbm", "catboost"):
        try:
            libs[m] = importlib.import_module(m).__version__
        except Exception as e:
            libs[m] = f"nėra: {e}"
    return {"python": sys.version.split()[0], "platform": platform.platform(), "runner_os": os.getenv("RUNNER_OS"), "libs": libs,
            "seed": SEED, "threads": THREADS}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["job", "aggregate", "sha"])
    ap.add_argument("--target")
    ap.add_argument("--algo")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if a.cmd == "job":
        assert a.target in TARGETS and a.algo in ALGOS
        run_job(a.target, a.algo)
    elif a.cmd == "aggregate":
        res = aggregate()
        json.dump(env_report(), open(os.path.join(OUT, "env_v65b.json"), "w"), indent=1)
        for t, r in res["targets"].items():
            print(t, r.get("verdict", r.get("status")))
    else:
        rep = sha_report()
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        json.dump(rep, open(a.out, "w"), indent=1)
        print("SHA", "OK" if rep["all_match"] else "NESUTAMPA")
        if not rep["all_match"]:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
