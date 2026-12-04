"""Multibagger radaras: modelis, kuris mokosi iš istorijos (walk-forward).

Kiekvienų metų pabaigoje (2012–2021) turime ~1–2 tūkst. įmonių rodiklius (tik tuo metu paskelbtus)
ir žinome, kas nutiko po 3 m. Modelis (logistinė regresija ir gradientinis medžių modelis) mokosi,
kurie rodikliai pirmavo 3× kilimams. Tikrinama sąžiningai: mokomasi tik iš ankstesnių metų,
tikrinama su vėlesniais (kurių modelis nematė). Tikimybės kalibruojamos (izotoninė regresija).
"""
import numpy as np
import pandas as pd

FEATS = ["log_mcap", "fcf_yield", "bm", "roa", "rev_g", "g0", "g1", "accel", "gm", "gm_up", "rs12", "ret12",
         "dist_low", "dilution", "ebitda_g", "asset_g", "rnd_int", "ps"]
CLIP = {"fcf_yield": (-0.5, 0.5), "bm": (-1, 3), "roa": (-1, 0.5), "rev_g": (-0.8, 3), "g0": (-0.8, 3), "g1": (-0.8, 3),
        "gm": (-1, 1), "rs12": (-1, 3), "ret12": (-1, 4), "dist_low": (0, 5), "dilution": (-0.3, 2), "ebitda_g": (-3, 5),
        "asset_g": (-0.8, 3), "rnd_int": (0, 2), "ps": (0, 60)}


def row_features(f):
    """Rodiklių žodynas → modelio įvestis (dict)."""
    g = f.get("q_growth") or []
    r = {"log_mcap": float(np.log10(max(f["mcap"], 1e6))),
         "fcf_yield": f.get("fcf_yield"), "bm": f.get("bm"), "roa": f.get("roa"), "rev_g": f.get("rev_g"),
         "g0": g[0] if len(g) > 0 else None, "g1": g[1] if len(g) > 1 else None, "accel": f.get("accel", 0),
         "gm": f.get("gm"), "gm_up": 1.0 if f.get("gm_up") else 0.0, "rs12": f.get("rs12"), "ret12": f.get("ret12"),
         "dist_low": f.get("dist_low"), "dilution": f.get("dilution"), "ebitda_g": f.get("ebitda_g"),
         "asset_g": f.get("asset_g"), "rnd_int": f.get("rnd_int"),
         "ps": (f["mcap"] / f["rev"]) if f.get("rev") and f["rev"] > 0 else None}
    return r


def matrix(df, med=None):
    X = df[FEATS].astype(float).copy()
    for c, (lo, hi) in CLIP.items():
        X[c] = X[c].clip(lo, hi)
    miss = X.isna().astype(float).add_suffix("_na")
    med = X.median() if med is None else med
    X = X.fillna(med)
    return pd.concat([X, miss[[c + "_na" for c in ("fcf_yield", "bm", "rs12", "g0", "rnd_int", "ebitda_g")]]], axis=1), med


def _models():
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    return {
        "logit": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.3, max_iter=2000, class_weight="balanced")),
        "gbm": lambda: HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=250,
                                                      min_samples_leaf=60, l2_regularization=1.0, class_weight="balanced",
                                                      random_state=42),   # v2: atkuriamumas (anksčiau nebuvo – rezultatai skirdavosi)
    }


def walk_forward(df, target="y3"):
    """Mokymas iki metų T, tikrinimas su vėlesniais. Grąžina OOS metrikas kiekvienam modeliui."""
    from sklearn.metrics import roc_auc_score
    years = sorted(df.t.unique())
    splits = [(years[:5], years[5:7]), (years[:7], years[7:])]   # 2012–16 → 2017–18; 2012–18 → 2019–21
    res = {}
    for name, mk in _models().items():
        preds = []
        for tr, te in splits:
            a, b = df[df.t.isin(tr)], df[df.t.isin(te)]
            if a[target].sum() < 20 or not len(b):
                continue
            Xa, med = matrix(a)
            Xb, _ = matrix(b, med)
            m = mk().fit(Xa, a[target])
            p = m.predict_proba(Xb)[:, 1]
            preds.append(pd.DataFrame({"t": b.t.values, "y": b[target].values, "p": p}))
        if not preds:
            continue
        oos = pd.concat(preds)
        base = oos.y.mean()
        top = oos.groupby("t", group_keys=False).apply(lambda g: g.nlargest(max(1, len(g) // 10), "p"))
        top30 = oos.groupby("t", group_keys=False).apply(lambda g: g.nlargest(30, "p"))
        res[name] = {"auc": float(roc_auc_score(oos.y, oos.p)), "base": float(base), "n": int(len(oos)),
                     "top10pct": float(top.y.mean()), "top30": float(top30.y.mean()),
                     "lift10": float(top.y.mean() / base) if base else None, "lift30": float(top30.y.mean() / base) if base else None}
    return res


def fit_final(df, name, target="y3"):
    """Galutinis modelis visai istorijai + kalibracija (izotoninė, ant OOS prognozių)."""
    from sklearn.isotonic import IsotonicRegression
    years = sorted(df.t.unique())
    mk = _models()[name]
    oos = []
    for i in range(4, len(years)):                       # kalibracijai – tik iš ateities nematytų metų prognozės
        a, b = df[df.t.isin(years[:i])], df[df.t == years[i]]
        Xa, med = matrix(a)
        Xb, _ = matrix(b, med)
        m = mk().fit(Xa, a[target])
        oos.append(pd.DataFrame({"p": m.predict_proba(Xb)[:, 1], "y": b[target].values}))
    oos = pd.concat(oos)
    iso = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(oos.p, oos.y)
    X, med = matrix(df)
    model = mk().fit(X, df[target])
    return model, med, iso


def importance(model, med, df, target="y3"):
    """Kurie rodikliai svarbiausi (permutacinis svarbumas, supaprastintai)."""
    from sklearn.inspection import permutation_importance
    X, _ = matrix(df, med)
    sample = X.sample(min(4000, len(X)), random_state=1)
    r = permutation_importance(model, sample, df.loc[sample.index, target], n_repeats=3, random_state=1, scoring="roc_auc")
    return sorted(((c, float(v)) for c, v in zip(X.columns, r.importances_mean)), key=lambda x: -x[1])[:8]
