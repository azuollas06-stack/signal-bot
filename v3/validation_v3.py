"""V3 validavimas: vienodos sąlygos visiems modeliams ir baseline'ams.

Kiekvienam tikslui ir testo metams Y: mokymas – kohortos t ≤ Y − embargo(tikslas) su pilnu tikslu
(purging: visų mokymo eilučių rezultato langas baigiasi ≤ Y-12-31); testas – kohorta Y. 2022 kohorta nenaudojama.
Modelių parametrai užfiksuoti (be derinimo); visi seed = 42.
"""
import datetime as dt

import numpy as np
import pandas as pd

import mb_model as MM

from v2 import prices as PR

from . import features as FT
from . import settings as S

MODELS = ("logit", "rf", "xgb", "lgbm", "cat", "hgb")
BASELINES = ("size", "momentum", "quality", "random")


def make_model(name, pos_ratio=None):
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    if name == "logit":
        return make_pipeline(StandardScaler(), LogisticRegression(C=0.3, max_iter=3000, class_weight="balanced"))
    if name == "rf":
        return RandomForestClassifier(n_estimators=400, min_samples_leaf=50, max_features="sqrt", class_weight="balanced_subsample",
                                      random_state=S.SEED, n_jobs=1)
    if name == "xgb":
        from xgboost import XGBClassifier
        return XGBClassifier(n_estimators=300, max_depth=3, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, min_child_weight=5,
                             reg_lambda=1.0, tree_method="hist", random_state=S.SEED, n_jobs=4, eval_metric="logloss",
                             scale_pos_weight=pos_ratio or 1.0)
    if name == "lgbm":
        from lightgbm import LGBMClassifier
        return LGBMClassifier(n_estimators=300, learning_rate=0.05, num_leaves=15, min_child_samples=50, subsample=0.8, subsample_freq=1,
                              colsample_bytree=0.8, reg_lambda=1.0, class_weight="balanced", random_state=S.SEED, deterministic=True,
                              force_row_wise=True, n_jobs=1, verbose=-1)
    if name == "cat":
        from catboost import CatBoostClassifier
        return CatBoostClassifier(iterations=300, depth=4, learning_rate=0.05, l2_leaf_reg=3, auto_class_weights="Balanced",
                                  random_seed=S.SEED, verbose=False, thread_count=1, allow_writing_files=False)
    if name == "hgb":
        return MM._models()["gbm"]()
    raise ValueError(name)


def model_params(name):
    m = make_model(name, 1.0)
    try:
        p = m.get_params()
    except Exception:
        p = {}
    return {k: v for k, v in sorted(p.items()) if isinstance(v, (int, float, str, bool, type(None)))}


def pct_rank(s):
    return s.rank(pct=True)


def baseline_score(te, name, seed=S.SEED):
    if name == "size":
        return (-te.log_mcap).values
    if name == "momentum":
        return te.ret12.fillna(te.ret12.median()).values
    if name == "quality":
        gp_assets = te.gm * te.asset_turn
        parts = [pct_rank(te.roa), pct_rank(gp_assets), pct_rank(te.cfo_pos_share)]
        return pd.concat(parts, axis=1).mean(axis=1, skipna=True).fillna(0.5).values
    if name == "random":
        return np.random.default_rng(seed + int(te.year.iloc[0])).random(len(te))
    raise ValueError(name)


def fit_predict(tr, te, name, feats, target):
    """(prognozės, modelis, medianos)."""
    if name in BASELINES:
        return baseline_score(te, name), None, None
    Xa, med = FT.matrix(tr, feats)
    Xb, _ = FT.matrix(te, feats, med)
    y = tr[target].astype(int).values
    pos = max(1, y.sum())
    m = make_model(name, (len(y) - pos) / pos)
    m.fit(Xa, y)
    return m.predict_proba(Xb)[:, 1], m, med


def train_rows(df, target, y):
    emb = S.TARGET_EMBARGO[target]
    lab = df[df[target].notna() & (df.year != S.HOLDOUT_YEAR_V2)]
    return lab[lab.year <= y - emb]


def walk_forward(df, target, names, feats, guards=None, years=None):
    """OOS prognozės. Grąžina (oos DataFrame, {(Y, modelis): (modelis, medianos)}, praleisti metai)."""
    from . import leakage_tests as LT
    years = years or S.WF_TEST[target]
    lab = df[df[target].notna()]
    out, models, skipped = [], {}, {}
    for y in years:
        tr, te = train_rows(df, target, y), lab[lab.year == y]
        if not len(te) or tr[target].sum() < S.MIN_TRAIN_POS:
            skipped[y] = {"train_pos": int(tr[target].sum()), "test_n": int(len(te))}
            continue
        if guards is not None:
            LT.split_clean(guards, tr, te, target, y)
        keep = ["cik", "tic", "name", "year", "t", target, "log_mcap", "mcap", "sector", "etf", "r36", "m36", "r60", "m60",
                "dollar_vol_d", "in_old_universe"]
        part = te[[c for c in keep if c in te]].copy()
        part["train_years"] = f"{int(tr.year.min())}–{int(tr.year.max())}"
        part["n_train"] = len(tr)
        for n in names:
            p, m, med = fit_predict(tr, te, n, feats, target)
            part[f"p_{n}"] = p
            if m is not None:
                models[(y, n)] = (m, med)
        out.append(part)
    return (pd.concat(out) if out else pd.DataFrame()), models, skipped


# ---------------------------------------------------------------- metrikos
def _auc(y, p):
    from sklearn.metrics import roc_auc_score
    y = np.asarray(y)
    return float(roc_auc_score(y, p)) if 0 < y.sum() < len(y) else None


def _ap(y, p):
    from sklearn.metrics import average_precision_score
    y = np.asarray(y)
    return float(average_precision_score(y, p)) if 0 < y.sum() < len(y) else None


def r4(x, k=4):
    try:
        x = float(x)
    except Exception:
        return None
    return None if np.isnan(x) or np.isinf(x) else round(x, k)


def wilson(k, n, z=1.96):
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def topk(o, col, k):
    o = o.assign(**{col: pd.to_numeric(o[col], errors="coerce").astype(float)})
    return o.groupby("year", group_keys=False).apply(lambda g: g.nlargest(k, col))


def size_neutral_auc(o, col, target):
    num = den = 0.0
    for _, g in o.groupby("year"):
        q = pd.qcut(g.log_mcap.rank(method="first"), 5, labels=False)
        for _, h in g.groupby(q):
            a = _auc(h[target], h[col])
            if a is not None:
                num += a * len(h)
                den += len(h)
    return r4(num / den) if den else None


def metrics(o, col, target):
    y = o[target].astype(int).values
    m = {"n": int(len(o)), "pos": int(y.sum()), "base": r4(y.mean()), "auc": r4(_auc(y, o[col])), "pr_auc": r4(_ap(y, o[col])),
         "size_neutral_auc": size_neutral_auc(o, col, target)}
    for k in S.TOP_K:
        tk = topk(o, col, k)
        m[f"p_at_{k}"] = r4(tk[target].mean())
        m[f"hits_at_{k}"] = int(tk[target].sum())
        m[f"n_at_{k}"] = int(len(tk))
        m[f"p_at_{k}_ci95"] = wilson(int(tk[target].sum()), int(len(tk)))
    t10 = o.groupby("year", group_keys=False).apply(lambda g: g.nlargest(max(1, len(g) // 10), col))
    m["top10pct_hit"] = r4(t10[target].mean())
    m["recall_top10pct"] = r4(t10[target].sum() / y.sum()) if y.sum() else None
    m["per_year"] = {int(yr): {"n": int(len(g)), "base": r4(g[target].mean()), "auc": r4(_auc(g[target], g[col])),
                               "p_at_30": r4(g.nlargest(30, col)[target].mean())} for yr, g in o.groupby("year")}
    return m


def bootstrap_vs(o, a, b, target, n=S.BOOT, seed=S.SEED):
    """a − b: AUC ir P@30 skirtumai (eilučių bootstrap metų viduje; intervalai per siauri, nes neįvertina bendrų metų šokų)."""
    rng = np.random.default_rng(seed)
    groups = [(g[target].astype(int).values, g[a].values.astype(float), g[b].values.astype(float)) for _, g in o.groupby("year")]
    da, dp = [], []
    for _ in range(n):
        ys, pa, pb = [], [], []
        ha = hb = cnt = 0
        for yv, av, bv in groups:
            idx = rng.integers(0, len(yv), len(yv))
            y_, a_, b_ = yv[idx], av[idx], bv[idx]
            ys.append(y_); pa.append(a_); pb.append(b_)
            k = min(30, len(y_))
            ha += y_[np.argpartition(-a_, k - 1)[:k]].sum()
            hb += y_[np.argpartition(-b_, k - 1)[:k]].sum()
            cnt += k
        Y = np.concatenate(ys)
        x, z = _auc(Y, np.concatenate(pa)), _auc(Y, np.concatenate(pb))
        if x is not None and z is not None:
            da.append(x - z)
        dp.append((ha - hb) / cnt)
    q = lambda v: [r4(np.percentile(v, 2.5)), r4(np.percentile(v, 97.5))] if v else None
    wins = sum(1 for _, g in o.groupby("year") if g.nlargest(30, a)[target].mean() > g.nlargest(30, b)[target].mean())
    return {"auc_diff": r4(np.mean(da)) if da else None, "auc_diff_ci95": q(da), "p30_diff": r4(np.mean(dp)), "p30_diff_ci95": q(dp),
            "years_p30_better": wins, "years": len(groups)}


def advantage(bs, target):
    need = 3 if target == "y10x60" else 4
    c1 = bool(bs["auc_diff_ci95"] and bs["auc_diff_ci95"][0] is not None and bs["auc_diff_ci95"][0] > 0)
    c2 = bool(bs["p30_diff_ci95"] and bs["p30_diff_ci95"][0] is not None and bs["p30_diff_ci95"][0] > 0)
    c3 = bs["years_p30_better"] >= min(need, bs["years"])
    return {"auc_ci_above_0": c1, "p30_ci_above_0": c2, "wins_enough_years": c3, "proven": c1 and c2 and c3}


def random_draws(o, target, draws=S.RANDOM_DRAWS, seed=S.SEED):
    rng = np.random.default_rng(seed)
    groups = [g[target].values for _, g in o.groupby("year")]
    v = []
    for _ in range(draws):
        h = n = 0
        for yv in groups:
            idx = rng.choice(len(yv), size=min(30, len(yv)), replace=False)
            h += yv[idx].sum()
            n += len(idx)
        v.append(h / n)
    return {"p_at_30_mean": r4(np.mean(v)), "p_at_30_p2_5": r4(np.percentile(v, 2.5)), "p_at_30_p97_5": r4(np.percentile(v, 97.5))}


# ---------------------------------------------------------------- portfelis
def _cost(mcap):
    for lo, hi, c in S.COSTS:
        if lo <= mcap < hi:
            return c
    return S.COSTS[-1][2]


def portfolio(o, col, target, prices, bench, horizon, liq_filter=False):
    """Top 30 kasmet, vienodi svoriai, laikoma visą horizontą (buy & hold). Grąža, po kaštų, MDD, apyvarta, palyginimas."""
    rcol = f"r{horizon}"
    out, prev = {}, None
    for yr, g in o.groupby("year"):
        if liq_filter and "dollar_vol_d" in g:
            g = g[g.dollar_vol_d.fillna(0) >= S.LIQ_MIN_DOLLAR_VOL]
        top = g.nlargest(30, col)
        t = dt.date(int(yr), 12, 31)
        paths = []
        for _, rr in top.iterrows():
            px = prices.get(rr.tic)
            if px is None:
                continue
            i = px.index.searchsorted(pd.Timestamp(t), side="right") - 1
            w = px["adjclose"].iloc[i:i + horizon + 1]
            if len(w) == horizon + 1 and w.iloc[0] > 0:
                paths.append((w / w.iloc[0]).values)
        mdd = None
        if paths:
            v = np.mean(np.vstack(paths), axis=0)
            mdd = float((v / np.maximum.accumulate(v) - 1).min())
        gross = top[rcol].mean()
        net = float(np.mean([r * (1 - _cost(m)) for r, m in zip(top[rcol], top.mcap)])) if len(top) else None
        sect = []
        for _, rr in top.iterrows():
            e = bench.get(rr.etf) if rr.get("etf") else None
            br = PR.forward(e, t, horizon)[0] if e is not None else None
            if br is not None:
                sect.append(rr[rcol] - br)
        turnover = None
        cur = set(top.cik)
        if prev is not None:
            turnover = 1 - len(cur & prev) / max(1, len(cur))
        prev = cur
        out[int(yr)] = {"n": int(len(top)), "mean_r": r4(gross), "median_r": r4(top[rcol].median()), "mean_r_net_costs": r4(net),
                        "mdd": r4(mdd), "turnover_vs_prev": r4(turnover), "hit_rate": r4(top[target].mean()),
                        "excess_vs_sector_etf": r4(np.mean(sect)) if sect else None,
                        "ew_universe_mean_r": r4(g[rcol].mean()),
                        "SPY_r": r4(PR.forward(bench.get("SPY"), t, horizon)[0]) if bench.get("SPY") is not None else None,
                        "IWM_r": r4(PR.forward(bench.get("IWM"), t, horizon)[0]) if bench.get("IWM") is not None else None}
    keys = sorted({k for v in out.values() for k in v})
    out["mean"] = {k: r4(np.nanmean([v[k] for v in out.values() if isinstance(v, dict) and v.get(k) is not None])) for k in keys
                   if any(isinstance(v, dict) and v.get(k) is not None for v in out.values())}
    return out


# ---------------------------------------------------------------- kalibracija
def calibrate(oos_all, test_years, col, target):
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import brier_score_loss
    emb = S.TARGET_EMBARGO[target]
    res = {}
    lg = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6))).reshape(-1, 1)
    for y in test_years:
        cal, te = oos_all[oos_all.year <= y - emb], oos_all[oos_all.year == y]
        if len(cal) < 200 or cal[target].sum() < 10 or not len(te):
            res[int(y)] = {"available": False}
            continue
        lr = LogisticRegression(C=1e6, max_iter=1000).fit(lg(cal[col].values), cal[target].astype(int))
        pc = lr.predict_proba(lg(te[col].values))[:, 1]
        b = brier_score_loss(te[target].astype(int), pc)
        bb = brier_score_loss(te[target].astype(int), np.full(len(te), cal[target].mean()))
        bins = pd.qcut(pd.Series(pc).rank(method="first"), 10, labels=False)
        res[int(y)] = {"available": True, "brier": r4(b), "brier_base": r4(bb), "bss": r4(1 - b / bb) if bb else None,
                       "mean_pred": r4(pc.mean()), "test_base": r4(te[target].mean()),
                       "reliability": [{"pred": r4(pc[bins == i].mean()), "obs": r4(te[target].values[bins == i].mean())} for i in range(10)]}
    av = [v for v in res.values() if v.get("available")]
    return {"per_year": res, "show_probabilities": bool(av) and all((v["bss"] or -1) > 0 for v in av)}


# ---------------------------------------------------------------- požymių analizė
def ablation(df, target, names=("hgb", "logit")):
    """Tiriamoji (ne pasirinkimui): ar grupė prideda informacijos. Embargo walk-forward, tie patys metai."""
    G = FT.GROUPS
    sets = {"base": G["base"], "full": FT.ALL}
    for g in G:
        if g != "base":
            sets[f"base+{g}"] = G["base"] + G[g]
            sets[f"full-{g}"] = [f for f in FT.ALL if f not in G[g]]
    out = {}
    for sname, feats in sets.items():
        o, _, _ = walk_forward(df, target, names, feats)
        if not len(o):
            continue
        out[sname] = {n: {"auc": r4(_auc(o[target], o[f"p_{n}"])), "size_neutral_auc": size_neutral_auc(o, f"p_{n}", target),
                          "p_at_30": r4(topk(o, f"p_{n}", 30)[target].mean())} for n in names}
    return out


def univariate(df, target, years):
    o = df[df[target].notna() & df.year.isin(years)]
    out = {}
    for c in FT.ALL:
        x = o[list(dict.fromkeys([c, target, "log_mcap", "year"]))].dropna(subset=[c])
        if len(x) < 200 or not (0 < x[target].sum() < len(x)):
            continue
        a = _auc(x[target], x[c])
        out[c] = {"auc": r4(a), "direction": "+" if a and a >= 0.5 else "−", "size_neutral_auc": size_neutral_auc(x.assign(p=x[c]), "p", target),
                  "corr_log_mcap": 1.0 if c == "log_mcap" else r4(x[[c, "log_mcap"]].corr(method="spearman").iloc[0, 1]), "missing": r4(df[c].isna().mean())}
    return out


def collinearity(df, feats):
    X = df[feats].astype(float)
    corr = X.corr(method="spearman")
    pairs = [(a, b, r4(corr.loc[a, b])) for i, a in enumerate(feats) for b in feats[i + 1:] if abs(corr.loc[a, b]) >= 0.8]
    Z, _ = FT.matrix(df, feats)
    Z = Z[feats]
    Z = (Z - Z.mean()) / Z.std(ddof=0).replace(0, 1)
    vif = {}
    for c in feats:
        y = Z[c].values
        A = np.column_stack([Z.drop(columns=[c]).values, np.ones(len(Z))])
        coef, *_ = np.linalg.lstsq(A, y, rcond=None)
        r2 = 1 - ((y - A @ coef) ** 2).sum() / max(1e-12, ((y - y.mean()) ** 2).sum())
        vif[c] = r4(1 / max(1e-6, 1 - r2), 2)
    return {"high_corr_pairs": pairs, "vif": vif}


def permutation_importance_oos(df, target, name, feats, years):
    """Permutacinė svarba testo metais (OOS), AUC kritimas; vidurkis per metus."""
    rng = np.random.default_rng(S.SEED)
    lab = df[df[target].notna()]
    acc = {c: [] for c in feats}
    for y in years:
        tr, te = train_rows(df, target, y), lab[lab.year == y]
        if not len(te) or tr[target].sum() < S.MIN_TRAIN_POS:
            continue
        p, m, med = fit_predict(tr, te, name, feats, target)
        base = _auc(te[target], p)
        Xb, _ = FT.matrix(te, feats, med)
        for c in feats:
            drops = []
            for _ in range(2):
                Xp = Xb.copy()
                Xp[c] = rng.permutation(Xp[c].values)
                if c + "_na" in Xp:
                    Xp[c + "_na"] = Xb[c + "_na"].values[rng.permutation(len(Xb))]
                drops.append(base - _auc(te[target], m.predict_proba(Xp)[:, 1]))
            acc[c].append(np.mean(drops))
    return sorted(((c, r4(np.mean(v))) for c, v in acc.items() if v), key=lambda x: -(x[1] or 0))
