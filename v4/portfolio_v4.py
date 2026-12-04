"""V4 portfelių simuliacijos: top 10 / 30 / 50, vienodi svoriai.

(1) Kohortos buy & hold 36 mėn. – kiekvienos kohortos grąža (vidurkis, mediana, blogiausia, geriausia kohorta).
(2) Metinis perbalansavimas gruodžio 31 d. – mėnesinė vertės kreivė, CAGR, didžiausias nuosmukis, apyvarta, kaštai nuo apyvartos.
Jei pozicijos kainų istorija nutrūksta per metus (išbraukimas), likusi vertė laikoma grynaisiais iki perbalansavimo – tai
pažymima (n_truncated). Mėnesinis perbalansavimas neatliekamas: požymiai skaičiuojami tik metų pabaigai.
"""
import datetime as dt

import numpy as np
import pandas as pd

from v2 import prices as PR

from . import settings as S


def cost(mcap):
    for lo, hi, c in S.COSTS:
        if lo <= mcap < hi:
            return c
    return S.COSTS[-1][2]


def r4(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), 4)


def select(g, col, k, mode, liq=False):
    if liq:
        g = g[g.dollar_vol_d.fillna(0) >= S.LIQ_MIN]
    if mode == "wg":
        per = max(1, k // S.N_Q)
        return g.groupby("szq", group_keys=False).apply(lambda h: h.nlargest(per, col))
    return g.nlargest(k, col)


def _path(px, t, months):
    """Mėnesinė vertės kreivė (1 = pradžia) ir ar nutrūko."""
    i = px.index.searchsorted(pd.Timestamp(t), side="right") - 1
    if i < 0:
        return None, True
    w = px["adjclose"].iloc[i:i + months + 1].astype(float).values
    if not len(w) or not w[0] or w[0] != w[0]:
        return None, True
    v = w / w[0]
    trunc = len(v) < months + 1
    if trunc:
        v = np.concatenate([v, np.repeat(v[-1], months + 1 - len(v))])
    return v, trunc


def cohort_buy_hold(o, col, target, prices, k=30, mode="wg", liq=False, horizon=36):
    rcol = f"r{horizon}"
    per = {}
    for yr, g in o.groupby("year"):
        top = select(g, col, k, mode, liq)
        if not len(top):
            continue
        rs = top[rcol].values.astype(float)
        net = rs - np.array([cost(m) for m in top.mcap])
        paths = [p for p in (_path(prices[tk], dt.date(int(yr), 12, 31), horizon)[0] for tk in top.tic if tk in prices) if p is not None]
        v = np.mean(np.vstack(paths), axis=0) if paths else None
        per[int(yr)] = {"n": int(len(top)), "mean": r4(np.nanmean(rs)), "median": r4(np.nanmedian(rs)), "net_mean": r4(np.nanmean(net)),
                        "hit": r4(top[target].mean()), "severe_loss": r4((rs <= S.SEVERE_LOSS).mean()),
                        "mdd": r4((v / np.maximum.accumulate(v) - 1).min()) if v is not None else None}
    if not per:
        return {}
    means = [v["net_mean"] for v in per.values()]
    return {"per_cohort": per, "mean_net": r4(np.mean(means)), "median_cohort_net": r4(np.median(means)),
            "worst_cohort_net": r4(min(means)), "best_cohort_net": r4(max(means)),
            "mean_hit": r4(np.mean([v["hit"] for v in per.values()])), "mean_severe_loss": r4(np.mean([v["severe_loss"] for v in per.values()])),
            "worst_mdd": r4(min(v["mdd"] for v in per.values() if v["mdd"] is not None)) if any(v["mdd"] is not None for v in per.values()) else None}


def annual_rebalance(o, col, prices, k=30, mode="wg", liq=False):
    """Kasmet (test metų pabaigoje) perbalansuojama; laikoma 12 mėn. Grąžina CAGR, MDD, metines grąžas, apyvartą."""
    years = sorted(o.year.unique())
    curve, annual, prev, turns, trunc_n, held_n = [1.0], {}, None, [], 0, 0
    for yr in years:
        g = o[o.year == yr]
        top = select(g, col, k, mode, liq)
        t = dt.date(int(yr), 12, 31)
        paths = []
        for tk in top.tic:
            px = prices.get(tk)
            if px is None:
                continue
            p, tr = _path(px, t, 12)
            if p is not None:
                paths.append(p)
                trunc_n += int(tr)
                held_n += 1
        if not paths:
            continue
        v = np.mean(np.vstack(paths), axis=0)
        cur = set(top.cik)
        turn = 1.0 if prev is None else 1 - len(cur & prev) / max(1, len(cur))
        prev = cur
        turns.append(turn)
        c = turn * float(np.mean([cost(m) for m in top.mcap]))
        base = curve[-1] * (1 - c)
        curve.extend(list(base * v[1:]))
        annual[int(yr) + 1] = r4(v[-1] * (1 - c) - 1)
    arr = np.array(curve)
    n_years = (len(arr) - 1) / 12
    return {"cagr_net": r4(arr[-1] ** (1 / n_years) - 1) if n_years > 0 else None, "total_net": r4(arr[-1] - 1),
            "mdd": r4((arr / np.maximum.accumulate(arr) - 1).min()), "annual_net": annual,
            "worst_year": r4(min(annual.values())) if annual else None, "best_year": r4(max(annual.values())) if annual else None,
            "median_year": r4(np.median(list(annual.values()))) if annual else None,
            "avg_turnover": r4(np.mean(turns[1:])) if len(turns) > 1 else None, "positions": held_n, "positions_truncated": trunc_n,
            "curve": [r4(x) for x in arr]}


def benchmark_rebalance(px, years):
    curve, annual = [1.0], {}
    for yr in years:
        p, _ = _path(px, dt.date(int(yr), 12, 31), 12)
        if p is None:
            continue
        curve.extend(list(curve[-1] * p[1:]))
        annual[int(yr) + 1] = r4(p[-1] - 1)
    arr = np.array(curve)
    n_years = (len(arr) - 1) / 12
    return {"cagr_net": r4(arr[-1] ** (1 / n_years) - 1) if n_years else None, "total_net": r4(arr[-1] - 1),
            "mdd": r4((arr / np.maximum.accumulate(arr) - 1).min()), "annual_net": annual,
            "worst_year": r4(min(annual.values())) if annual else None, "best_year": r4(max(annual.values())) if annual else None,
            "curve": [r4(x) for x in arr]}


def benchmark_36(px, years):
    vals = {int(y): r4(PR.forward(px, dt.date(int(y), 12, 31), 36)[0]) for y in years}
    return {"per_cohort": vals, "mean": r4(np.mean([v for v in vals.values() if v is not None]))}
