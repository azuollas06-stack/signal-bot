"""v2 validavimas: 3 m. embargo walk-forward, palyginimai, kalibracija, jautrumo analizė, 2022 holdout.

Griežtas atskyrimas kiekvieniems testo metams Y:
  mokymas      – kohortos t ≤ Y−3 (jų 36 mėn. rezultatas pasibaigęs iki Y-12-31; patikrinama guards.split_is_clean);
  validavimas  – tik kalibracijai: ankstesnių kohortų c ≤ Y−3 OOS prognozės (kiekviena iš modelio, mokyto ≤ c−3);
  testas       – kohorta Y; modelio parametrai NEderinami (užfiksuoti mb_model._models).
Galutinis holdout – 2022 m. kohorta, niekur kitur nenaudojama.
"""
import numpy as np
import pandas as pd

import mb_model as MM

from . import settings as S

KINDS = ("gbm", "logit", "size", "random")


def _auc(y, p):
    from sklearn.metrics import roc_auc_score
    y = np.asarray(y)
    return float(roc_auc_score(y, p)) if 0 < y.sum() < len(y) else None


def _ap(y, p):
    from sklearn.metrics import average_precision_score
    y = np.asarray(y)
    return float(average_precision_score(y, p)) if 0 < y.sum() < len(y) else None


def wilson(k, n, z=1.96):
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def r(x, k=4):
    if x is None:
        return None
    try:
        x = float(x)
    except Exception:
        return None
    return None if np.isnan(x) or np.isinf(x) else round(x, k)


def fit_score(train, test, kind, seed=S.SEED):
    """(prognozės testui, modelis arba None, medianos)."""
    if kind == "size":
        return (-test.log_mcap).values, None, None
    if kind == "random":
        return np.random.default_rng(seed + int(test.year.iloc[0])).random(len(test)), None, None
    mk = MM._models()[kind]
    Xa, med = MM.matrix(train)
    Xb, _ = MM.matrix(test, med)
    m = mk().fit(Xa, train.y3.astype(int))
    return m.predict_proba(Xb)[:, 1], m, med


def walk_forward(df, years, guards, name="embargo"):
    """OOS prognozės kiekvieniems metams iš `years` (mokymas t ≤ Y−3). Grąžina (oos_df, modeliai)."""
    from . import guards as G
    lab = df[df.y3.notna()].copy()
    out, models = [], {}
    for y in years:
        tr = lab[lab.year <= y - S.EMBARGO_YEARS]
        te = lab[lab.year == y]
        if not len(te) or tr.y3.sum() < S.MIN_TRAIN_POSITIVES:
            continue
        G.split_is_clean(guards, tr, y, name)
        part = te[["cik", "tic", "year", "y3", "r3", "m3", "r5", "m5", "log_mcap", "mcap", "sector", "in_old_universe"]].copy()
        part["train_years"] = f"{int(tr.year.min())}–{int(tr.year.max())}"
        part["n_train"] = len(tr)
        for k in KINDS:
            p, m, med = fit_score(tr, te, k)
            part[f"p_{k}"] = p
            if m is not None:
                models[(y, k)] = (m, med)
        out.append(part)
    return (pd.concat(out) if out else pd.DataFrame()), models


def walk_forward_old_splits(df, guards):
    """Senosios versijos padalijimai (be embargo) su v2 duomenimis – nutekėjimo poveikiui parodyti. Tik palyginimui."""
    lab = df[df.y3.notna()]
    out = []
    for tr_y, te_y in S.OLD_SPLITS:
        tr, te = lab[lab.year.isin(tr_y)], lab[lab.year.isin(te_y)]
        if not len(te):
            continue
        p, _, _ = fit_score(tr, te, "gbm")
        out.append(te[["year", "y3", "r3"]].assign(p_gbm=p))
    return pd.concat(out) if out else pd.DataFrame()


def topk(oos, col, k):
    return oos.groupby("year", group_keys=False).apply(lambda g: g.nlargest(k, col))


def outcome_rates(sel):
    m5 = sel.m5.dropna()
    r5 = sel.r5.dropna()
    return {"n": int(len(sel)), "x3_3y": r((sel.r3 >= 3).mean()), "max5x_3y": r((sel.m3 >= 5).mean()), "max10x_3y": r((sel.m3 >= 10).mean()),
            "n_5y": int(len(m5)), "max5x_5y": r((m5 >= 5).mean()) if len(m5) else None, "end5x_5y": r((r5 >= 5).mean()) if len(r5) else None,
            "max10x_5y": r((m5 >= 10).mean()) if len(m5) else None,
            "mean_r3": r(sel.r3.mean()), "median_r3": r(sel.r3.median()), "lost_half_3y": r((sel.r3 <= 0.5).mean())}


def size_neutral_auc(oos, col):
    """AUC kiekvieno dydžio kvintilio viduje (kiekvienais metais), svertinis vidurkis – ar yra vertės be dydžio efekto."""
    num = den = 0.0
    for _, g in oos.groupby("year"):
        q = pd.qcut(g.log_mcap.rank(method="first"), 5, labels=False)
        for _, h in g.groupby(q):
            a = _auc(h.y3, h[col])
            if a is not None:
                num += a * len(h)
                den += len(h)
    return r(num / den) if den else None


def metrics(oos, col):
    y = oos.y3.astype(int).values
    o = {"n": int(len(oos)), "pos": int(y.sum()), "base": r(y.mean()), "auc": r(_auc(y, oos[col])), "pr_auc": r(_ap(y, oos[col])),
         "size_neutral_auc": size_neutral_auc(oos, col)}
    for k in S.TOP_K:
        tk = topk(oos, col, k)
        o[f"p_at_{k}"] = r(tk.y3.mean())
        o[f"hits_at_{k}"] = int(tk.y3.sum())
        o[f"n_at_{k}"] = int(len(tk))
        o[f"p_at_{k}_ci95"] = wilson(int(tk.y3.sum()), int(len(tk)))
    t10 = oos.groupby("year", group_keys=False).apply(lambda g: g.nlargest(max(1, len(g) // 10), col))
    o["top10pct_precision"] = r(t10.y3.mean())
    o["top10pct_recall"] = r(t10.y3.sum() / y.sum()) if y.sum() else None
    o["top30_outcomes"] = outcome_rates(topk(oos, col, 30))
    o["per_year"] = {int(yr): {"n": int(len(g)), "base": r(g.y3.mean()), "auc": r(_auc(g.y3, g[col])),
                               "p_at_30": r(g.nlargest(30, col).y3.mean()), "top30_mean_r3": r(g.nlargest(30, col).r3.mean())}
                     for yr, g in oos.groupby("year")}
    return o


def random_baseline(oos, draws=S.RANDOM_DRAWS, seed=S.SEED):
    rng = np.random.default_rng(seed)
    groups = [g.y3.values for _, g in oos.groupby("year")]
    vals = []
    for _ in range(draws):
        hits = n = 0
        for yv in groups:
            idx = rng.choice(len(yv), size=min(30, len(yv)), replace=False)
            hits += yv[idx].sum()
            n += len(idx)
        vals.append(hits / n)
    return {"p_at_30_mean": r(np.mean(vals)), "p_at_30_p2_5": r(np.percentile(vals, 2.5)), "p_at_30_p97_5": r(np.percentile(vals, 97.5)), "draws": draws}


def bootstrap_diff(oos, a, b, n=S.BOOTSTRAP, seed=S.SEED):
    """Skirtumas (a − b) AUC ir P@30: eilučių bootstrap kiekvienų metų viduje. PASTABA: neįvertina bendrų metų šokų – intervalai per siauri."""
    rng = np.random.default_rng(seed)
    years = [g for _, g in oos.groupby("year")]
    da, dp = [], []
    for _ in range(n):
        smp = pd.concat([g.iloc[rng.integers(0, len(g), len(g))] for g in years])
        x, y_ = _auc(smp.y3, smp[a]), _auc(smp.y3, smp[b])
        if x is not None and y_ is not None:
            da.append(x - y_)
        pa = smp.groupby("year", group_keys=False).apply(lambda g: g.nlargest(30, a)).y3.mean()
        pb = smp.groupby("year", group_keys=False).apply(lambda g: g.nlargest(30, b)).y3.mean()
        dp.append(pa - pb)
    q = lambda v: [r(np.percentile(v, 2.5)), r(np.percentile(v, 97.5))] if v else None
    return {"auc_diff_mean": r(np.mean(da)) if da else None, "auc_diff_ci95": q(da), "p30_diff_mean": r(np.mean(dp)), "p30_diff_ci95": q(dp), "draws": n}


def benchmarks(oos, bench_prices):
    """Top 30 vienodai svertinio portfelio 3 m. grąža prieš: visų akcijų vienodą svorį, IWM, SPY (be kaštų)."""
    from . import prices as PR
    import datetime as dt
    out = {}
    for yr, g in oos.groupby("year"):
        t = dt.date(int(yr), 12, 31)
        row = {"ew_universe_mean_r3": r(g.r3.mean()), "ew_universe_median_r3": r(g.r3.median())}
        for k in ("gbm", "logit", "size", "random"):
            if f"p_{k}" in g:
                row[f"top30_{k}_mean_r3"] = r(g.nlargest(30, f"p_{k}").r3.mean())
        for b, px in bench_prices.items():
            rr = PR.forward(px, t, 36)[0] if px is not None else None
            row[f"{b}_r3"] = r(rr)
        out[int(yr)] = row
    keys = sorted({k for v in out.values() for k in v})
    out["mean"] = {k: r(np.nanmean([v[k] for v in out.values() if isinstance(v, dict) and v.get(k) is not None])) for k in keys}
    return out


def company_overlap(df, years):
    """Ar tos pačios įmonės kartojimasis sukuria nutekėjimą? (su embargo langai nepersidengia; matuojame, kiek remiamasi įmonės tapatybe)"""
    lab = df[df.y3.notna()]
    out = {}
    for y in years:
        tr, te = lab[lab.year <= y - S.EMBARGO_YEARS], lab[lab.year == y]
        pos_tr = set(tr[tr.y3 == 1].cik)
        tp, tn = te[te.y3 == 1], te[te.y3 == 0]
        out[int(y)] = {"test_in_train_share": r(te.cik.isin(set(tr.cik)).mean()),
                       "pos_were_pos_in_train": r(tp.cik.isin(pos_tr).mean()) if len(tp) else None,
                       "neg_were_pos_in_train": r(tn.cik.isin(pos_tr).mean()) if len(tn) else None,
                       "max_train_label_end": str(pd.to_datetime(tr.label_end).max().date()) if len(tr) else None}
    return out


def group_purged(df, years, guards):
    """Diagnostika: mokyme pašalinamos visos testo metų įmonės (CIK) – kiek rezultatas priklauso nuo įmonės tapatybės."""
    from . import guards as G
    lab = df[df.y3.notna()]
    parts = []
    for y in years:
        te = lab[lab.year == y]
        tr = lab[(lab.year <= y - S.EMBARGO_YEARS) & ~lab.cik.isin(set(te.cik))]
        if not len(te) or tr.y3.sum() < S.MIN_TRAIN_POSITIVES:
            continue
        G.split_is_clean(guards, tr, y, "group-purged")
        p, _, _ = fit_score(tr, te, "gbm")
        parts.append(te[["year", "y3", "r3", "m3", "r5", "m5", "log_mcap"]].assign(p_gbm=p))
    return pd.concat(parts) if parts else pd.DataFrame()


# ---------------------------------------------------------------- kalibracija
def _logit(p):
    p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def calibrate(oos_all, test_years, col="p_gbm"):
    """Platt kalibracija kiekvieniems testo metams Y – tik iš ankstesnių OOS kohortų c ≤ Y−3."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import brier_score_loss
    res, frames = {}, []
    for y in test_years:
        cal = oos_all[oos_all.year <= y - S.EMBARGO_YEARS]
        te = oos_all[oos_all.year == y]
        if not len(te) or len(cal) < 200 or cal.y3.sum() < 10:
            res[int(y)] = {"available": False, "calibration_years": sorted(int(x) for x in set(cal.year))}
            continue
        lr = LogisticRegression(C=1e6, max_iter=1000).fit(_logit(cal[col]).reshape(-1, 1), cal.y3.astype(int))
        pc = lr.predict_proba(_logit(te[col]).reshape(-1, 1))[:, 1]
        base = float(cal.y3.mean())
        b = brier_score_loss(te.y3.astype(int), pc)
        bb = brier_score_loss(te.y3.astype(int), np.full(len(te), base))
        slope = LogisticRegression(C=1e6, max_iter=1000).fit(_logit(pc).reshape(-1, 1), te.y3.astype(int))
        bins = pd.qcut(pd.Series(pc).rank(method="first"), 10, labels=False)
        rel = [{"pred": r(pc[bins == i].mean()), "obs": r(te.y3.values[bins == i].mean()), "n": int((bins == i).sum())} for i in range(10)]
        res[int(y)] = {"available": True, "calibration_years": sorted(int(x) for x in set(cal.year)), "prior_base_rate": r(base),
                       "test_base_rate": r(te.y3.mean()), "brier": r(b), "brier_base": r(bb), "bss": r(1 - b / bb) if bb else None,
                       "slope": r(slope.coef_[0][0]), "intercept": r(slope.intercept_[0]), "mean_pred": r(pc.mean()), "reliability": rel}
        frames.append(te[["year", "y3"]].assign(p_cal=pc))
    avail = [v for v in res.values() if v.get("available")]
    show = bool(avail) and all((v["bss"] or -1) > S.BSS_SHOW_PROB for v in avail)
    pooled = None
    if frames:
        allc = pd.concat(frames)
        from sklearn.metrics import brier_score_loss as bs
        pooled = {"brier": r(bs(allc.y3.astype(int), allc.p_cal)), "n": int(len(allc))}
    return {"per_year": res, "pooled": pooled, "show_probabilities": show, "method": S.CAL_METHOD,
            "rule": f"Tikimybės rodomos tik jei Brier skill score > {S.BSS_SHOW_PROB} VISAIS testo metais"}


# ---------------------------------------------------------------- jautrumo analizė (įmonės be kainų)
def sensitivity(oos, models, unpriced, years, seed=S.SEED):
    """Kaip pasikeistų AUC ir P@30, jei įtrauktume tuo metu biržoje buvusias įmones be kainų istorijos.
    Jų tikslas NEŽINOMAS – nagrinėjami scenarijai (ne faktai):
      S1 (pesimistinis modeliui): visų jų y = 0;
      S2 (bazinis dažnis): išėjusių per langą y = 0, likusių y ~ Bernoulli(tų metų bazinio dažnio), 200 kartų;
      S3 (optimistinis modeliui): išėjusių per langą y = 0, likusių y = 1, jei jos patektų į modelio top 30, kitaip bazinis dažnis."""
    if unpriced is None or not len(unpriced):
        return {"available": False}
    rng = np.random.default_rng(seed)
    res = {"rows_unpriced_eligible": {}, "scenarios": {}}
    base_parts, extra_parts = [], []
    for y in years:
        mm = models.get((y, "gbm"))
        u = unpriced[unpriced.year == y].copy()
        o = oos[oos.year == y]
        res["rows_unpriced_eligible"][int(y)] = {"unpriced": int(len(u)), "priced": int(len(o)),
                                                 "unpriced_share": r(len(u) / (len(u) + len(o))) if len(u) + len(o) else None,
                                                 "exit_in_window": int(u.exit_in_window.sum()) if len(u) else 0,
                                                 "by_exit": u[u.exit_in_window].exit_type.value_counts().to_dict() if len(u) else {}}
        if mm is None or not len(u):
            continue
        m, med = mm
        X, _ = MM.matrix(u, med)
        u["p_gbm"] = m.predict_proba(X)[:, 1]
        u["base"] = float(o.y3.mean())
        base_parts.append(o[["year", "y3", "p_gbm"]])
        extra_parts.append(u[["year", "p_gbm", "exit_in_window", "base"]])
    if not extra_parts:
        return res
    B, U = pd.concat(base_parts), pd.concat(extra_parts)

    def score(yu):
        a = pd.concat([B.assign(src="priced"), U.assign(y3=yu, src="unpriced")[["year", "y3", "p_gbm", "src"]]])
        t30 = topk(a, "p_gbm", 30)
        return _auc(a.y3, a.p_gbm), float(t30.y3.mean()), float((t30.src == "unpriced").mean())

    a1 = score(np.zeros(len(U)))
    s2 = [score(np.where(U.exit_in_window, 0, (rng.random(len(U)) < U.base).astype(int))) for _ in range(200)]
    top_flag = U.groupby("year", group_keys=False).apply(lambda g: g.assign(rk=g.p_gbm.rank(ascending=False)))
    yu3 = np.where(U.exit_in_window, 0, np.where(top_flag.loc[U.index, "rk"] <= 30, 1, (rng.random(len(U)) < U.base).astype(int)))
    a3 = score(yu3)
    main = (_auc(B.y3, B.p_gbm), float(topk(B, "p_gbm", 30).y3.mean()))
    res["scenarios"] = {
        "main_priced_only": {"auc": r(main[0]), "p_at_30": r(main[1])},
        "S1_all_unpriced_y0": {"auc": r(a1[0]), "p_at_30": r(a1[1]), "unpriced_share_in_top30": r(a1[2])},
        "S2_base_rate": {"auc": r(np.mean([x[0] for x in s2])), "auc_range": [r(min(x[0] for x in s2)), r(max(x[0] for x in s2))],
                         "p_at_30": r(np.mean([x[1] for x in s2])), "unpriced_share_in_top30": r(np.mean([x[2] for x in s2]))},
        "S3_optimistic": {"auc": r(a3[0]), "p_at_30": r(a3[1]), "unpriced_share_in_top30": r(a3[2])},
    }
    return res


# ---------------------------------------------------------------- 2022 holdout
def holdout(df, train_max, guards, name):
    from . import guards as G
    lab = df[df.y3.notna()]
    tr = lab[lab.year <= train_max]
    te = lab[lab.year == S.HOLDOUT_YEAR]
    G.split_is_clean(guards, tr, S.HOLDOUT_YEAR, name)
    part = te[["cik", "tic", "year", "y3", "r3", "m3", "r5", "m5", "log_mcap", "mcap", "sector", "in_old_universe"]].copy()
    models = {}
    for k in KINDS:
        p, m, med = fit_score(tr, te, k)
        part[f"p_{k}"] = p
        if m is not None:
            models[(S.HOLDOUT_YEAR, k)] = (m, med)
    part["train_years"] = f"{int(tr.year.min())}–{int(tr.year.max())}"
    return part, models


def by_group(oos, col, key, buckets=None):
    out = {}
    g = oos.copy()
    if buckets:
        g[key] = pd.cut(g.mcap, [b[0] for b in buckets] + [buckets[-1][1]], labels=[b[2] for b in buckets], include_lowest=True)
    for k, h in g.groupby(key, observed=True):
        t30 = h.nlargest(min(30, len(h)), col)
        out[str(k)] = {"n": int(len(h)), "pos": int(h.y3.sum()), "base": r(h.y3.mean()), "auc": r(_auc(h.y3, h[col])),
                       "top30_hit_rate": r(t30.y3.mean()), "top30_n": int(len(t30))}
    return out


MCAP_BUCKETS = [(0, 300e6, "< 300 mln. $"), (300e6, 2e9, "0,3–2 mlrd. $"), (2e9, 10e9, "2–10 mlrd. $"), (10e9, 1e16, "> 10 mlrd. $")]
