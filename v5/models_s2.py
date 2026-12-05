"""V5 2 etapo modeliai ir validacija.

Modeliai (parametrai užfiksuoti iš anksto, nederinami pagal testą):
  logit – L2 logistinė regresija (C = 1), standartizuota, mokymo medianos + trūkumo žymės;
  l1    – L1 logistinė regresija, C iš {0,03; 0,1; 0,3; 1} parenkamas CHRONOLOGINIU vidiniu validavimu
          (vidinis mokymas ≤ v − embargo, validavimas v = paskutiniai mokymo metai); jei duomenų per mažai – C = 0,1;
  hgb   – HistGradientBoosting (NaN natūraliai), fiksuoti parametrai.
Walk-forward: testo metai Y, mokymas – kohortos ≤ Y − horizonto metai (embargo = horizontas), 2022+ niekada.
"""
import numpy as np
import pandas as pd
from scipy.stats import rankdata
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.preprocessing import StandardScaler

from v3 import features as FT3
from v4 import features_v4 as F4

from . import features_v5 as F5

SEED = 42
HGB = dict(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=40, l2_regularization=1.0, random_state=SEED)
L1_GRID = (0.03, 0.1, 0.3, 1.0)
CLIP = {**FT3.CLIP, **F4.CLIP, **F5.CLIP5}
LAST_COHORT = 2021


def _clip(X):
    X = X.astype(float).copy()
    for c in X.columns:
        if c in CLIP:
            X[c] = X[c].clip(*CLIP[c])
    return X


class Prep:
    """Mokymo duomenimis „išmokstama“ apdorojimo būsena (medianos, žymės, skalė) – taikoma testui be pakeitimų."""

    def __init__(self, feats, kind):
        self.feats, self.kind = feats, kind

    def fit(self, df):
        X = _clip(df[self.feats])
        self.dropped = [c for c in self.feats if X[c].notna().sum() < 2]      # mokymo aibėje (beveik) nėra reikšmių
        self.feats = [c for c in self.feats if c not in self.dropped]
        X = X[self.feats]
        if self.kind == "hgb":
            return self
        self.flags = [c for c in self.feats if X[c].isna().mean() > 0.02]
        self.med = X.median()
        Z = self._fill(X)
        self.sc = StandardScaler().fit(Z.values)
        return self

    def _fill(self, X):
        Z = X.fillna(self.med).fillna(0.0)
        for c in self.flags:
            Z[c + "_na"] = X[c].isna().astype(float)
        return Z

    def transform(self, df):
        X = _clip(df[self.feats])
        if self.kind == "hgb":
            return X.values
        return self.sc.transform(self._fill(X).values)


def make(kind, C=None):
    if kind == "hgb":
        return HistGradientBoostingClassifier(class_weight="balanced", **HGB)
    if kind == "l1":
        return LogisticRegression(l1_ratio=1.0, solver="liblinear", C=C or 0.1, class_weight="balanced", max_iter=3000, random_state=SEED)
    return LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000)


def fit_predict(tr, te, feats, kind, target, C=None):
    p = Prep(feats, kind).fit(tr)
    m = make(kind, C).fit(p.transform(tr), tr[target].astype(int).values)
    return m.predict_proba(p.transform(te))[:, 1], m


def auc(y, s):
    y, s = np.asarray(y, float), np.asarray(s, float)
    n1 = y.sum()
    n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return None
    r = rankdata(s)
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def train_rows(df, target, Y, emb):
    lab = df[df[target].notna() & (df.year <= LAST_COHORT)]
    return lab[lab.year <= Y - emb]


def choose_C(tr, feats, target, emb):
    v = int(tr.year.max())
    itr, va = tr[tr.year <= v - emb], tr[tr.year == v]
    if itr[target].sum() < 20 or va[target].sum() < 5:
        return 0.1, {"status": "per mažai duomenų – C = 0,1 (iš anksto nustatyta)"}
    scores = {}
    for C in L1_GRID:
        p, _ = fit_predict(itr, va, feats, "l1", target, C)
        scores[C] = auc(va[target], p)
    best = max(L1_GRID, key=lambda c: (scores[c] or 0, -c))
    return best, {"validation_year": v, "inner_train": f"≤ {v - emb}", "auc_by_C": {str(k): (round(x, 4) if x else None) for k, x in scores.items()}}


def walk_forward(df, target, feats, years, emb, baselines, min_pos=20):
    """Grąžina (oos, info). baselines: {vardas: funkcija(df) → balas}."""
    lab = df[df[target].notna() & (df.year <= LAST_COHORT)]
    parts, info = [], {}
    for Y in years:
        tr, te = train_rows(df, target, Y, emb), lab[lab.year == Y]
        if not len(te) or tr[target].sum() < min_pos:
            info[int(Y)] = {"skipped": True, "train_pos": int(tr[target].sum()), "test_n": int(len(te))}
            continue
        assert tr.year.max() <= Y - emb and (tr.year <= LAST_COHORT).all()
        part = te.copy()
        part["p_logit"], _ = fit_predict(tr, te, feats, "logit", target)
        C, cinfo = choose_C(tr, feats, target, emb)
        part["p_l1"], m1 = fit_predict(tr, te, feats, "l1", target, C)
        part["p_hgb"], _ = fit_predict(tr, te, feats, "hgb", target)
        for b, fn in baselines.items():
            part[f"p_{b}"] = fn(te)
        nz = int((np.abs(m1.coef_) > 1e-9).sum())
        info[int(Y)] = {"train_years": f"{int(tr.year.min())}–{int(tr.year.max())}", "n_train": int(len(tr)), "train_pos": int(tr[target].sum()),
                        "n_test": int(len(te)), "test_pos": int(te[target].sum()), "l1_C": C, "l1_choice": cinfo, "l1_nonzero": nz}
        parts.append(part)
    return (pd.concat(parts) if parts else pd.DataFrame()), info


def _r(x, d=4):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), d)


def metrics(o, col, target, prob=False):
    o = o[o[target].notna() & o[col].notna()]
    y = o[target].astype(int).values
    s = o[col].astype(float).values
    m = {"n": int(len(o)), "pos": int(y.sum()), "base_rate": _r(y.mean()), "auc": _r(auc(y, s)),
         "pr_auc": _r(average_precision_score(y, s)) if 0 < y.sum() < len(y) else None}
    # sprendimo taisyklė: kasmet viršutinis 10 % pažymimas
    flag = o.groupby("year")[col].transform(lambda v: v >= v.quantile(0.9)).astype(bool).values
    tp, fp = int((flag & (y == 1)).sum()), int((flag & (y == 0)).sum())
    fn, tn = int((~flag & (y == 1)).sum()), int((~flag & (y == 0)).sum())
    m["top10"] = {"precision": _r(tp / max(1, tp + fp)), "recall": _r(tp / max(1, tp + fn)), "lift": _r((tp / max(1, tp + fp)) / max(1e-9, y.mean())),
                  "confusion": {"tp": tp, "fp": fp, "fn": fn, "tn": tn}}
    if prob:
        brier = float(np.mean((s - y) ** 2))
        ref = float(np.mean((y.mean() - y) ** 2))
        m["calibration"] = {"brier": _r(brier), "bss": _r(1 - brier / ref) if ref else None,
                            "bins": [{"pred": _r(g.s.mean()), "obs": _r(g.y.mean()), "n": int(len(g))}
                                     for _, g in pd.DataFrame({"s": s, "y": y}).assign(b=lambda d: pd.qcut(d.s.rank(method="first"), 10, labels=False)).groupby("b")]}
    return m


def segments(o, col, target):
    o = o[o[target].notna()]
    res = {"by_size": {}, "by_sector": {}, "by_regime": {}}
    for q, g in o.groupby("szq"):
        res["by_size"][int(q)] = {"n": int(len(g)), "pos": int(g[target].sum()), "auc": _r(auc(g[target], g[col]))}
    for sct, g in o.groupby(o.sector.fillna("?")):
        if g[target].sum() >= 5 and len(g) >= 50:
            res["by_sector"][str(sct)] = {"n": int(len(g)), "pos": int(g[target].sum()), "auc": _r(auc(g[target], g[col]))}
    regime = o.year.map(lambda y: "2012–2016" if y <= 2016 else ("2017–2019" if y <= 2019 else "2020–2021"))
    for rg, g in o.groupby(regime):
        res["by_regime"][rg] = {"n": int(len(g)), "pos": int(g[target].sum()), "auc": _r(auc(g[target], g[col]))}
    res["by_year"] = {int(y): {"n": int(len(g)), "pos": int(g[target].sum()), "auc": _r(auc(g[target], g[col]))} for y, g in o.groupby("year")}
    return res


def bootstrap_diff(o, a, b, target, n=1000, seed=SEED):
    """AUC ir PR-AUC skirtumas a − b; įmonių bootstrap metų viduje. Grąžina vidurkį, 95 % PI, vienpusę p."""
    o = o[o[target].notna()]
    rng = np.random.default_rng(seed)
    groups = [(g[target].values.astype(int), g[a].values.astype(float), g[b].values.astype(float)) for _, g in o.groupby("year")]
    da, dp = [], []
    for _ in range(n):
        Y, A, B = [], [], []
        for y, sa, sb in groups:
            i = rng.integers(0, len(y), len(y))
            Y.append(y[i]); A.append(sa[i]); B.append(sb[i])
        Y, A, B = np.concatenate(Y), np.concatenate(A), np.concatenate(B)
        x, z = auc(Y, A), auc(Y, B)
        if x is not None and z is not None:
            da.append(x - z)
            dp.append(average_precision_score(Y, A) - average_precision_score(Y, B))

    def s(v):
        v = np.asarray(v)
        return {"mean": _r(v.mean()), "ci95": [_r(np.percentile(v, 2.5)), _r(np.percentile(v, 97.5))], "p_one_sided": _r((v <= 0).mean())} if len(v) else None
    return {"auc_diff": s(da), "pr_auc_diff": s(dp)}


def holm(p, alpha=0.05):
    items = sorted(((k, v) for k, v in p.items() if v is not None), key=lambda kv: kv[1])
    out, still = {}, True
    for i, (k, v) in enumerate(items):
        thr = alpha / (len(items) - i)
        ok = still and v <= thr
        still = still and ok
        out[k] = {"p": v, "threshold": _r(thr, 5), "significant": bool(ok)}
    return out


def errors(o, col, target, k=8, cols=("cik", "tic", "name", "year", "sector", "mcap")):
    o = o[o[target].notna()]
    hi = o[o[col] >= o.groupby("year")[col].transform(lambda v: v.quantile(0.9))]
    lo = o[o[col] <= o.groupby("year")[col].transform(lambda v: v.quantile(0.5))]
    keep = [c for c in cols if c in o]
    fp = hi[hi[target] == 0].nlargest(k, col)[keep + [col]]
    fn = lo[lo[target] == 1].nsmallest(k, col)[keep + [col]]
    return {"false_positives": fp.to_dict("records"), "false_negatives": fn.to_dict("records")}
