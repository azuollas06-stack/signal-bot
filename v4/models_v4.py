"""V4 modeliai: dydžiui neutralūs požymių režimai, walk-forward su embargo, dydžio atkūrimo patikra.

Režimai:
  raw – V4 požymiai su apkarpymu (A metodas: be log_mcap; liq paliekama ir dokumentuojama)
  B   – visi požymiai be log_mcap ir liq, paversti procentiliais (data × dydžio kvintilis) skerspjūvyje (pirminis)
  R   – rezidualizuoti: kiekvienas požymis − f(log_mcap, log_mcap²), koeficientai tik iš mokymo eilučių (antrinis)
"""
import numpy as np
import pandas as pd

from v3 import validation_v3 as V3

from . import features_v4 as F
from . import settings as S

BASELINES = ("size", "momentum", "quality", "random")


def add_within_q(df, feats):
    df = df.copy()
    g = df.groupby(["t", "szq"])
    for f in feats:
        df[f + "__b"] = g[f].rank(pct=True)
    return df


def _resid_fit(tr, feats):
    coefs = {}
    x = tr.log_mcap.values
    for f in feats:
        y = tr[f].astype(float)
        if f in F.CLIP:
            y = y.clip(*F.CLIP[f])
        ok = y.notna().values
        if ok.sum() < 50:
            continue
        A = np.column_stack([np.ones(ok.sum()), x[ok], x[ok] ** 2])
        coefs[f] = np.linalg.lstsq(A, y.values[ok], rcond=None)[0]
    return coefs


def _resid_apply(df, feats, coefs):
    out = pd.DataFrame(index=df.index)
    x = df.log_mcap.values
    for f in feats:
        y = df[f].astype(float)
        if f in F.CLIP:
            y = y.clip(*F.CLIP[f])
        c = coefs.get(f)
        out[f + "__r"] = (y - (c[0] + c[1] * x + c[2] * x * x)) if c is not None else y
    return out


def design(tr, te, mode, feats):
    """(X_train, X_test, info)."""
    if mode == "raw":
        Xa, med, flags = F.matrix(tr, feats)
        Xb, _, _ = F.matrix(te, feats, med, flags)
        return Xa, Xb, {"features": feats, "flags": flags}
    if mode == "B":
        cols = [f + "__b" for f in feats]
        Xa, med, flags = F.matrix(tr, cols, clip=False)
        Xb, _, _ = F.matrix(te, cols, med, flags, clip=False)
        return Xa, Xb, {"features": cols, "flags": flags}
    if mode == "R":
        co = _resid_fit(tr, feats)
        ra, rb = _resid_apply(tr, feats, co), _resid_apply(te, feats, co)
        cols = list(ra.columns)
        Xa, med, flags = F.matrix(ra, cols, clip=False)
        Xb, _, _ = F.matrix(rb, cols, med, flags, clip=False)
        return Xa, Xb, {"features": cols, "flags": flags}
    raise ValueError(mode)


def fit_predict(tr, te, algo, mode, feats, target):
    Xa, Xb, info = design(tr, te, mode, feats)
    y = tr[target].astype(int).values
    pos = max(1, y.sum())
    m = V3.make_model(algo, (len(y) - pos) / pos)
    m.fit(Xa, y)
    return m.predict_proba(Xb)[:, 1], m, info


def baseline(te, name):
    if name in ("size", "momentum", "quality", "random"):
        return V3.baseline_score(te, name)
    raise ValueError(name)


def train_rows(df, target, y, emb):
    lab = df[df[target].notna() & (df.year != S.HOLDOUT_YEAR_V2)]
    return lab[lab.year <= y - emb]


def walk_forward(df, target, specs, years, emb, guards=None, keep_models=False, min_pos=None):
    """specs: [(label, algo, mode, feats)]. Grąžina (oos, modeliai {(Y,label)}, praleisti metai)."""
    from v3 import leakage_tests as LT
    min_pos = min_pos or 20
    lab = df[df[target].notna()]
    out, models, skipped = [], {}, {}
    for y in years:
        tr, te = train_rows(df, target, y, emb), lab[lab.year == y]
        if not len(te) or tr[target].sum() < min_pos:
            skipped[int(y)] = {"train_pos": int(tr[target].sum()), "test_n": int(len(te))}
            continue
        if guards is not None and target in S.EMBARGO:
            LT.split_clean(guards, tr, te, target, y)
        part = te.copy()
        part["train_years"] = f"{int(tr.year.min())}–{int(tr.year.max())}"
        part["n_train"] = len(tr)
        for label, algo, mode, feats in specs:
            if algo in BASELINES:
                part[f"p_{label}"] = baseline(te, algo)
                continue
            p, m, info = fit_predict(tr, te, algo, mode, feats, target)
            part[f"p_{label}"] = p
            if keep_models:
                models[(int(y), label)] = (m, info)
        out.append(part)
    return (pd.concat(out) if out else pd.DataFrame()), models, skipped


def size_reconstruction(df, years, emb=3):
    """Ar ne dydžio požymiai leidžia atkurti dydį? HGB regresorius log_mcap ← požymiai (mokymas ≤ Y−emb, testas Y): R² ir ρ."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    res = {}
    for mode, feats in (("A_raw_be_log_mcap", [f for f in F.ALL if f != "log_mcap"]), ("B_kvintilio_procentiliai", F.NON_SIZE)):
        r2s = {}
        for y in years:
            tr = df[(df.year <= y - emb) & (df.year != S.HOLDOUT_YEAR_V2)]
            te = df[df.year == y]
            Xa, Xb, _ = design(tr, te, "raw" if mode.startswith("A") else "B", feats)
            m = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.05, random_state=S.SEED).fit(Xa, tr.log_mcap.values)
            p = m.predict(Xb)
            yy = te.log_mcap.values
            r2s[int(y)] = round(float(1 - ((yy - p) ** 2).sum() / ((yy - yy.mean()) ** 2).sum()), 4)
        res[mode] = {"r2_by_year": r2s, "r2_mean": round(float(np.mean(list(r2s.values()))), 4)}
    return res
