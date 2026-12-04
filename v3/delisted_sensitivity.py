"""Jautrumo analizė: kaip pasikeistų rezultatai, jei į testą įtrauktume tuo metu biržoje buvusias įmones BE kainų.

REALŪS STEBĖJIMAI: tik įmonės su kainomis (pagrindinis vertinimas).
HIPOTETINIAI SCENARIJAI (ne faktai!): įmonėms be kainų grąža PRISKIRIAMA pagal aiškiai užrašytas prielaidas:
  išėjimo tipas per 36 mėn. – iš SEC dokumentų (bankrotas 8-K 1.03, įsigijimas, privatizavimas, kitas, nežinomas);
  grąžos dydžiai – prielaidos (žr. SCENARIOS); neišėjusioms – ištraukiama iš tų pačių metų ir dydžio įmonių su kainomis grąžų.
Kapitalizacija be kainos = viešoji akcijų dalis (SEC, apatinė riba); kainos požymiai – trūkstami.
"""
import numpy as np
import pandas as pd

from . import features as FT
from . import settings as S
from . import validation_v3 as V

SCENARIOS = {
    "conservative": {"bankrupt": 0.0, "delisted_other": 0.1, "unknown": 0.1, "acquired": 1.0, "went_private": 1.0, "no_exit": ("fixed", 0.8)},
    "base": {"bankrupt": 0.05, "delisted_other": 0.3, "unknown": 0.3, "acquired": 1.3, "went_private": 1.25, "no_exit": ("bootstrap", 0.9)},
    "optimistic": {"bankrupt": 0.1, "delisted_other": 0.5, "unknown": 0.5, "acquired": 1.5, "went_private": 1.4, "no_exit": ("bootstrap", 1.0)},
}
NAMES = ("hgb", "logit", "size", "momentum", "quality")


def _scores(df, models, y):
    out = {}
    for n in NAMES:
        if n in V.BASELINES:
            out[n] = V.baseline_score(df, n)
        else:
            mm = models.get((y, n))
            if mm is None:
                return None
            m, med = mm
            X, _ = FT.matrix(df, FT.ALL, med)
            out[n] = m.predict_proba(X)[:, 1]
    return out


def run(df, models, unp, years, draws=100, seed=S.SEED):
    """df – eilutės su kainomis ir tikslais (visi požymiai); models – walk-forward modeliai {(Y, vardas): (modelis, medianos)}."""
    rng = np.random.default_rng(seed)
    res = {"real_only": {}, "scenarios": {}, "assumptions": SCENARIOS, "counts": {}}
    combined_years = []
    for y in years:
        o = df[(df.year == y) & df.y3x36.notna()].copy()
        u = unp[(unp.year == y)].copy() if len(unp) else pd.DataFrame()
        res["counts"][int(y)] = {"priced": int(len(o)), "unpriced": int(len(u)),
                                 "unpriced_exit_types": u[u.exit_in_36m].exit_type_36m.value_counts().to_dict() if len(u) else {}}
        if not len(u):
            continue
        both = pd.concat([o.assign(src="real"), u.assign(src="hypothetical")], ignore_index=True)
        sc = _scores(both, models, y)
        if sc is None:
            continue
        for n, p in sc.items():
            q = pd.to_numeric(pd.Series(np.asarray(p).ravel(), index=both.index), errors="coerce").astype(float)
            # be kainų eilutėms kainos požymiai (pvz., momentum) nežinomi – neutralus (medianos) balas, kad nebūtų nei iškeltos, nei paslėptos
            both[f"q_{n}"] = q.fillna(q.median())
        both["size_b"] = pd.qcut(both.log_mcap.rank(method="first"), 3, labels=False)
        combined_years.append(both)
    if not combined_years:
        return res
    real = pd.concat([b[b.src == "real"] for b in combined_years])
    res["real_only"] = {n: {k: v for k, v in V.metrics(real, f"q_{n}", "y3x36").items() if k != "per_year"} for n in NAMES}
    for n in NAMES:
        t30 = V.topk(real, f"q_{n}", 30)
        res["real_only"][n]["top30_mean_r"] = V.r4(t30.r36.mean())
    for sname, sp in SCENARIOS.items():
        agg = {n: {"auc": [], "p_at_30": [], "top10_hit": [], "top30_mean_r": [], "hyp_share_top30": []} for n in NAMES}
        for _ in range(draws):
            frames = []
            for both in combined_years:
                b = both.copy()
                hyp = b.src == "hypothetical"
                r = b.r36.copy()
                ex = b.exit_in_36m.fillna(False).astype(bool) & hyp
                r[ex] = b.loc[ex, "exit_type_36m"].map(lambda e: sp.get(e or "unknown", sp["unknown"])).astype(float)
                ne = hyp & ~ex
                kind, mult = sp["no_exit"]
                if kind == "fixed":
                    r[ne] = mult
                else:
                    for sb, grp in b[ne].groupby("size_b"):
                        pool = b[(~hyp) & (b.size_b == sb)].r36.dropna().values
                        if len(pool):
                            r[grp.index] = rng.choice(pool, len(grp)) * mult
                b["r36s"] = r
                b["ys"] = (r >= 3).astype(int)
                frames.append(b)
            a = pd.concat(frames)
            for n in NAMES:
                col = f"q_{n}"
                agg[n]["auc"].append(V._auc(a.ys, a[col]))
                t30 = a.groupby("year", group_keys=False).apply(lambda g: g.nlargest(30, col))
                agg[n]["p_at_30"].append(t30.ys.mean())
                agg[n]["top30_mean_r"].append(t30.r36s.mean())
                agg[n]["hyp_share_top30"].append((t30.src == "hypothetical").mean())
                t10 = a.groupby("year", group_keys=False).apply(lambda g: g.nlargest(max(1, len(g) // 10), col))
                agg[n]["top10_hit"].append(t10.ys.mean())
            if kind == "fixed":
                break
        res["scenarios"][sname] = {n: {k: V.r4(np.nanmean([x for x in v if x is not None])) for k, v in d.items()} for n, d in agg.items()}
    return res
