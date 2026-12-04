"""Dydžio grupės ir metrikos grupių viduje.

Kvintiliai skaičiuojami kiekvienai prognozės datai atskirai, iš tos dienos kapitalizacijos (kaina tą dieną × iki tos dienos
pateiktas akcijų skaičius) – jokios ateities kapitalizacijos. Absoliučios grupės – fiksuotos ribos doleriais.
"""
import numpy as np
import pandas as pd
from scipy.stats import rankdata

from . import settings as S


def add_groups(df, date_col="t"):
    """Eilutės be baigtinės teigiamos kapitalizacijos negali būti priskirtos dydžio grupei – jos pašalinamos (skaičius – df.attrs)."""
    m = pd.to_numeric(df.mcap, errors="coerce")
    ok = np.isfinite(m) & (m > 0)
    absurd = ok & (m > S.MAX_PLAUSIBLE_MCAP)          # didesnė už bet kurią kada egzistavusią įmonę – duomenų klaida
    keep = ok & ~absurd
    dropped = int((~ok).sum())
    examples = df.loc[absurd, [c for c in ("cik", "tic", "t", "mcap") if c in df]].head(10).to_dict("records")
    df = df[keep].copy()
    df["mcap"] = m[keep].astype(float)
    df.attrs["dropped_no_mcap"] = dropped
    df.attrs["dropped_absurd_mcap"] = int(absurd.sum())
    df.attrs["absurd_examples"] = examples
    df["szq"] = df.groupby(date_col).mcap.transform(lambda m: pd.qcut(m.rank(method="first"), S.N_Q, labels=False)).astype(int)
    df["szbin"] = pd.cut(df.mcap, S.ABS_BINS, labels=False, right=False).astype(int)
    return df


def auc(y, s):
    y = np.asarray(y, dtype=float)
    s = np.asarray(s, dtype=float)
    n1 = y.sum()
    n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return None
    r = rankdata(s)
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def _cells(o, key=("year", "szq")):
    return [g for _, g in o.groupby(list(key))]


def sn_auc(o, col, target, key=("year", "szq")):
    num = den = 0.0
    for g in _cells(o, key):
        a = auc(g[target], g[col])
        if a is not None:
            num += a * len(g)
            den += len(g)
    return num / den if den else None


def wg_top(o, col, per_q, key="szq"):
    """Kasmet top per_q iš kiekvienos dydžio grupės."""
    return o.groupby(["year", key], group_keys=False).apply(lambda g: g.nlargest(per_q, col))


def top_overall(o, col, k):
    return o.groupby("year", group_keys=False).apply(lambda g: g.nlargest(k, col))


def top_within_frac(o, col, frac=0.1, key="szq"):
    return o.groupby(["year", key], group_keys=False).apply(lambda g: g.nlargest(max(1, int(round(len(g) * frac))), col))


def r4(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), 4)


def metrics(o, col, target):
    o = o[o[target].notna()]
    y = o[target]
    m = {"n": int(len(o)), "pos": int(y.sum()), "base": r4(y.mean()), "auc": r4(auc(y, o[col])), "sn_auc": r4(sn_auc(o, col, target))}
    for k in S.TOP_K:
        t = top_overall(o, col, k)
        m[f"p_at_{k}"] = r4(t[target].mean())
        w = wg_top(o, col, max(1, k // S.N_Q))
        m[f"wg_p_at_{k}"] = r4(w[target].mean())
    t10 = top_within_frac(o, col)
    m["top10_within_hit"] = r4(t10[target].mean())
    m["top10_within_recall"] = r4(t10[target].sum() / max(1, y.sum()))
    m["per_quintile"] = {int(q): {"n": int(len(g)), "base": r4(g[target].mean()), "auc": r4(sn_auc(g, col, target)),
                                  "p_at_10": r4(g.groupby("year", group_keys=False).apply(lambda h: h.nlargest(10, col))[target].mean())}
                         for q, g in o.groupby("szq")}
    m["per_bin"] = {}
    for b, g in o.groupby("szbin"):
        ok = g.groupby("year").size()
        g2 = g[g.year.isin(ok[ok >= 30].index)]
        m["per_bin"][S.ABS_LABELS[int(b)]] = {"n": int(len(g)), "base": r4(g[target].mean()),
                                              "auc": r4(sn_auc(g, col, target, ("year", "szbin"))),
                                              "p_at_10": r4(g2.groupby("year", group_keys=False).apply(lambda h: h.nlargest(10, col))[target].mean()) if len(g2) else None}
    m["per_year"] = {int(yr): {"n": int(len(g)), "base": r4(g[target].mean()), "sn_auc": r4(sn_auc(g, col, target)),
                               "wg_p_at_30": r4(wg_top(g, col, S.WG_PER_Q)[target].mean()), "p_at_30": r4(g.nlargest(30, col)[target].mean())}
                     for yr, g in o.groupby("year")}
    return m


def bootstrap_vs(o, a, b, target, n=S.BOOT, seed=S.SEED):
    """a − b: SN_AUC, WG_P30, P30 ir bendro AUC skirtumai. Įmonių bootstrap (metai × kvintilis) langelių viduje.
    Grąžina vidurkį, 95 % PI ir vienpusę p reikšmę (dalis kartojimų, kai skirtumas ≤ 0)."""
    o = o[o[target].notna()]
    rng = np.random.default_rng(seed)
    cells = [(g[target].values.astype(float), g[a].values.astype(float), g[b].values.astype(float), int(g.year.iloc[0]))
             for g in _cells(o)]
    years = sorted({c[3] for c in cells})
    d_sn, d_wg, d_p30 = [], [], []
    for _ in range(n):
        num_a = num_b = den = 0.0
        hw_a = hw_b = nw = 0
        by_year = {y: ([], [], []) for y in years}
        for yv, av, bv, yr in cells:
            idx = rng.integers(0, len(yv), len(yv))
            y_, a_, b_ = yv[idx], av[idx], bv[idx]
            xa, xb = auc(y_, a_), auc(y_, b_)
            if xa is not None and xb is not None:
                num_a += xa * len(y_)
                num_b += xb * len(y_)
                den += len(y_)
            k = min(S.WG_PER_Q, len(y_))
            hw_a += y_[np.argsort(-a_, kind="stable")[:k]].sum()
            hw_b += y_[np.argsort(-b_, kind="stable")[:k]].sum()
            nw += k
            by_year[yr][0].append(y_)
            by_year[yr][1].append(a_)
            by_year[yr][2].append(b_)
        if den:
            d_sn.append((num_a - num_b) / den)
        d_wg.append((hw_a - hw_b) / max(1, nw))
        ha = hb = cnt = 0
        for yr, (ys, as_, bs_) in by_year.items():
            Y, A, B = np.concatenate(ys), np.concatenate(as_), np.concatenate(bs_)
            k = min(30, len(Y))
            ha += Y[np.argsort(-A, kind="stable")[:k]].sum()
            hb += Y[np.argsort(-B, kind="stable")[:k]].sum()
            cnt += k
        d_p30.append((ha - hb) / max(1, cnt))

    def summ(v, alpha=0.05):
        v = np.asarray(v)
        if not len(v):
            return None
        return {"mean": r4(v.mean()), "ci95": [r4(np.percentile(v, 2.5)), r4(np.percentile(v, 97.5))], "p_one_sided": r4((v <= 0).mean())}
    wins_wg = sum(1 for yr, g in o.groupby("year") if wg_top(g, a, S.WG_PER_Q)[target].mean() > wg_top(g, b, S.WG_PER_Q)[target].mean())
    sn_years = {int(yr): r4(sn_auc(g, a, target)) for yr, g in o.groupby("year")}
    return {"sn_auc_diff": summ(d_sn), "wg_p30_diff": summ(d_wg), "p30_diff": summ(d_p30), "years_wg_p30_better": wins_wg,
            "years": len(years), "sn_auc_by_year_a": sn_years}


def holm(pvals, alpha=0.05):
    """Holm-Bonferroni: {raktas: p} → {raktas: (p, slenkstis, atmesta H0)}."""
    items = sorted(((k, v) for k, v in pvals.items() if v is not None), key=lambda kv: kv[1])
    m = len(items)
    out, still = {}, True
    for i, (k, p) in enumerate(items):
        thr = alpha / (m - i)
        rej = still and p <= thr
        if not rej:
            still = False
        out[k] = {"p": p, "threshold": r4(thr), "significant": bool(rej)}
    return out
