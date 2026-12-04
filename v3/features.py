"""V3 požymiai: V2 (mb_score) logika + naujos grupės, su kilme ir duomenų amžiumi.

Kiekvienas finansinis įvesties dydis turi (žyma, laikotarpio pabaiga, pateikimo data). Naudojama tik tai,
kas pateikta iki t (filed ≤ t) ir kurio laikotarpis baigėsi iki t. Pasenę duomenys (TTM > 200 d.) pažymimi.
Kainų požymiai – tik iš mėnesių ≤ t.
"""
import datetime as dt
import math

import numpy as np
import pandas as pd

GROUPS = {
    "base": ["log_mcap", "fcf_yield", "bm", "roa", "rev_g", "g0", "g1", "accel", "gm", "gm_up", "rs12", "ret12",
             "dist_low", "dilution", "ebitda_g", "asset_g", "rnd_int", "ps"],
    "growth": ["rev_cagr3", "gp_g", "ebitda_margin_chg", "opmargin_chg"],
    "health": ["cash_runway_y", "netdebt_ebitda", "fcf_conv", "int_cov", "debt_g", "current_ratio"],
    "dilution": ["sbc_rev"],
    "valuation": ["ev_sales", "ebitda_ev"],
    "momentum": ["mom3", "mom6", "rs_sector12", "vol12", "mdd12", "liq"],
    "quality": ["gm_stab", "roic", "asset_turn", "cfo_pos_share"],
}
ALL = [f for g in GROUPS.values() for f in g]
CLIP = {"fcf_yield": (-0.5, 0.5), "bm": (-1, 3), "roa": (-1, 0.5), "rev_g": (-0.8, 3), "g0": (-0.8, 3), "g1": (-0.8, 3),
        "gm": (-1, 1), "rs12": (-1, 3), "ret12": (-1, 4), "dist_low": (0, 5), "dilution": (-0.3, 2), "ebitda_g": (-3, 5),
        "asset_g": (-0.8, 3), "rnd_int": (0, 2), "ps": (0, 60), "rev_cagr3": (-0.5, 2), "gp_g": (-1, 3), "ebitda_margin_chg": (-1, 1),
        "opmargin_chg": (-1, 1), "cash_runway_y": (0, 10), "netdebt_ebitda": (-10, 20), "fcf_conv": (-5, 5), "int_cov": (-20, 50),
        "debt_g": (-1, 5), "current_ratio": (0, 10), "sbc_rev": (0, 1), "ev_sales": (0, 60), "ebitda_ev": (-0.5, 0.5),
        "mom3": (-0.9, 2), "mom6": (-0.9, 3), "rs_sector12": (-1, 3), "vol12": (0, 3), "mdd12": (-1, 0), "liq": (3, 10),
        "gm_stab": (0, 0.5), "roic": (-1, 1), "asset_turn": (0, 5), "cfo_pos_share": (0, 1)}
NA_FLAGS = ["fcf_yield", "bm", "rs12", "g0", "rnd_int", "ebitda_g", "rev_cagr3", "netdebt_ebitda", "int_cov", "sbc_rev", "gm_stab", "cash_runway_y", "roic"]
STALE_DAYS = 200


def _iso(t):
    return t.isoformat() if isinstance(t, dt.date) else str(t)[:10]


def known(series, t, max_age_days=500):
    """(end, val, filed, tag) – naujausia iki t pateikta reikšmė."""
    if not series:
        return None
    ts = _iso(t)
    best = None
    for x in series:
        if x[2] <= ts and x[0] <= ts and (best is None or x[0] > best[0]):
            best = x
    if best and (dt.date.fromisoformat(ts) - dt.date.fromisoformat(best[0])).days > max_age_days:
        return None
    return best


def at_end(series, end, t, tol=25):
    if not series:
        return None
    ts = _iso(t)
    ed = dt.date.fromisoformat(end) if isinstance(end, str) else end
    for x in series:
        if x[2] <= ts and abs((dt.date.fromisoformat(x[0]) - ed).days) <= tol:
            return x[1]
    return None


def _yago(e, years=1):
    return dt.date.fromisoformat(e) - dt.timedelta(days=365 * years)


def price_at(px, t):
    i = px.index.searchsorted(pd.Timestamp(t), side="right") - 1
    if i < 0:
        return None, None, i
    close = float(px["close"].iloc[i])
    f = 1.0
    for s in px["split"].iloc[i + 1:]:
        if s > 0:
            f *= s
    return close, close * f, i


def _ret(series, i, k):
    if i - k < 0:
        return None
    a, b = series.iloc[i - k], series.iloc[i]
    return float(b / a - 1) if a and a == a and b == b else None


def _div(a, b):
    return a / b if a is not None and b not in (None, 0) else None


def features(s, px, t, spy=None, sector_px=None):
    """(požymiai, kilmė) arba (None, priežastis)."""
    I = s["inst"]
    if px is None or px.empty:
        return None, "no_price"
    close, raw, i = price_at(px, t)
    if close is None:
        return None, "no_price_at_t"
    sh = known(I.get("shares"), t, 400)
    if not sh:
        return None, "no_shares_or_revenue"
    mcap = sh[1] * raw
    if mcap <= 0:
        return None, "bad_mcap"
    f, prov = features_fin(s, t, mcap)
    if f is None:
        return None, prov
    f["price"] = raw
    prov["shares"] = (sh[3], sh[0], sh[2])
    prov["price_month"] = str(px.index[i].date())
    return price_features(f, px, t, i, close, spy, sector_px), prov


def features_fin(s, t, mcap):
    """Finansiniai požymiai, kai kapitalizacija žinoma (kaina × akcijos) arba jos įvertis (viešoji akcijų dalis – jautrumui)."""
    T, Q, I = s["ttm"], s["q"], s["inst"]
    rev = known(T.get("rev"), t)
    if not rev:
        return None, "no_shares_or_revenue"
    ts = _iso(t)
    prov = {"rev": (rev[3], rev[0], rev[2])}
    age = (dt.date.fromisoformat(ts) - dt.date.fromisoformat(rev[0])).days
    f = {"price": None, "mcap": mcap, "rev": rev[1], "rev_end": rev[0], "data_age_days": age, "stale": age > STALE_DAYS}
    re = rev[0]
    r1 = at_end(T.get("rev"), _yago(re), t)
    r3 = at_end(T.get("rev"), _yago(re, 3), t, 40)
    f["rev_g"] = (rev[1] / r1 - 1) if r1 and r1 > 0 else None
    f["rev_cagr3"] = ((rev[1] / r3) ** (1 / 3) - 1) if r3 and r3 > 0 and rev[1] > 0 else None
    gp = at_end(T.get("gp"), re, t, 5)
    gp1 = at_end(T.get("gp"), _yago(re), t)
    f["gm"] = gp / rev[1] if gp is not None and rev[1] > 0 else None
    f["gp_g"] = (gp / gp1 - 1) if gp is not None and gp1 and gp1 > 0 else None
    ni = at_end(T.get("ni"), re, t, 5)
    assets = known(I.get("assets"), t)
    f["roa"] = ni / assets[1] if ni is not None and assets and assets[1] > 0 else None
    cfo = at_end(T.get("cfo"), re, t, 5)
    capex = at_end(T.get("capex"), re, t, 5)
    fcf = (cfo - (capex or 0)) if cfo is not None else None
    f["fcf"] = fcf
    f["fcf_yield"] = fcf / mcap if fcf is not None else None
    eq = known(I.get("equity"), t)
    f["bm"] = eq[1] / mcap if eq else None
    op = at_end(T.get("opinc"), re, t, 5)
    da = at_end(T.get("da"), re, t, 5)
    ebitda = (op + (da or 0)) if op is not None else None
    op1 = at_end(T.get("opinc"), _yago(re), t)
    da1 = at_end(T.get("da"), _yago(re), t)
    ebitda1 = (op1 + (da1 or 0)) if op1 is not None else None
    a1 = at_end(I.get("assets"), _yago(assets[0]), t) if assets else None
    f["ebitda_g"] = (ebitda / ebitda1 - 1) if ebitda is not None and ebitda1 and ebitda1 > 0 else None
    f["asset_g"] = (assets[1] / a1 - 1) if assets and a1 and a1 > 0 else None
    f["ebitda"] = ebitda
    rev1 = r1
    f["ebitda_margin_chg"] = (ebitda / rev[1] - ebitda1 / rev1) if ebitda is not None and ebitda1 is not None and rev[1] > 0 and rev1 and rev1 > 0 else None
    f["opmargin_chg"] = (op / rev[1] - op1 / rev1) if op is not None and op1 is not None and rev[1] > 0 and rev1 and rev1 > 0 else None
    sh = known(I.get("shares"), t, 400)
    sh1 = at_end(I.get("shares"), _yago(sh[0]), t, 60) if sh else None
    f["dilution"] = (sh[1] / sh1 - 1) if sh and sh1 and sh1 > 0 else None
    rnd = at_end(T.get("rnd"), re, t, 5)
    f["rnd_int"] = rnd / rev[1] if rnd is not None and rev[1] > 0 else None
    sbc = at_end(T.get("sbc"), re, t, 5)
    f["sbc_rev"] = sbc / rev[1] if sbc is not None and rev[1] > 0 else None
    # Finansinė sveikata
    cash = known(I.get("cash"), t)
    sti = known(I.get("sti"), t)
    cash_v = (cash[1] if cash else 0) + (sti[1] if sti else 0) if cash else None
    debt_lt = known(I.get("debt"), t)
    debt_c = known(I.get("debt_cur"), t)
    stb = known(I.get("st_borrow"), t)
    debt_v = sum(x[1] for x in (debt_lt, debt_c, stb) if x) if (debt_lt or debt_c or stb) else None
    if debt_lt:
        prov["debt"] = (debt_lt[3], debt_lt[0], debt_lt[2])
    if cash:
        prov["cash"] = (cash[3], cash[0], cash[2])
    burn = -fcf if fcf is not None and fcf < 0 else None
    f["cash_runway_y"] = (min(10.0, cash_v / burn) if burn else (10.0 if fcf is not None and fcf >= 0 else None)) if cash_v is not None and (burn or fcf is not None) else None
    f["netdebt_ebitda"] = _div((debt_v or 0) - (cash_v or 0), ebitda) if ebitda and ebitda > 0 and (debt_v is not None or cash_v is not None) else None
    f["fcf_conv"] = _div(fcf, ebitda) if ebitda and ebitda > 0 else None
    intr = at_end(T.get("interest"), re, t, 5)
    f["int_cov"] = _div(op, intr) if op is not None and intr and intr > 0 else None
    d1 = at_end(I.get("debt"), _yago(debt_lt[0]), t, 60) if debt_lt else None
    f["debt_g"] = (debt_lt[1] / d1 - 1) if debt_lt and d1 and d1 > 0 else None
    ac, lc = known(I.get("assets_cur"), t), known(I.get("liab_cur"), t)
    f["current_ratio"] = _div(ac[1], lc[1]) if ac and lc else None
    f["debt"] = debt_v
    f["cash"] = cash_v
    # Vertinimas
    ev = mcap + (debt_v or 0) - (cash_v or 0)
    f["ev"] = ev
    f["ev_sales"] = ev / rev[1] if rev[1] > 0 and ev > 0 else None
    f["ebitda_ev"] = ebitda / ev if ebitda is not None and ev > 0 else None
    f["ps"] = mcap / rev[1] if rev[1] > 0 else None
    # Kokybė
    nopat = op * (1 - 0.21) if op is not None else None
    ic = ((eq[1] if eq else 0) + (debt_v or 0) - (cash_v or 0)) if (eq or debt_v) else None
    f["roic"] = nopat / ic if nopat is not None and ic and ic > 0 else None
    f["asset_turn"] = rev[1] / assets[1] if assets and assets[1] > 0 else None
    cq = [x for x in (Q.get("cfo") or []) if x[2] <= ts and x[0] <= ts][-8:]
    f["cfo_pos_share"] = (sum(1 for x in cq if x[1] > 0) / len(cq)) if len(cq) >= 4 else None
    # Ketvirčių augimas ir akceleracija (kaip mb_score)
    qs = sorted(x for x in (Q.get("rev") or []) if x[2] <= ts and x[0] <= ts)
    growth = []
    for x in reversed(qs[-6:]):
        prev = at_end(Q.get("rev"), _yago(x[0]), t)
        growth.append((x[1] / prev - 1) if prev and prev > 0 and x[1] is not None else None)
    f["q_growth"] = growth[:4]
    f["g0"] = growth[0] if growth else None
    f["g1"] = growth[1] if len(growth) > 1 else None
    acc = 0
    for a, b in zip(growth, growth[1:]):
        if a is None or b is None or a <= b + 0.01:
            break
        acc += 1
    f["accel"] = acc
    gq = sorted(x for x in (Q.get("gp") or []) if x[2] <= ts and x[0] <= ts)
    gms = []
    for x in gq[-8:]:
        rv = at_end(Q.get("rev"), x[0], t, 5)
        if rv and rv > 0:
            gms.append(x[1] / rv)
    f["gm_up"] = 1.0 if len(gms) >= 3 and gms[-1] > gms[-2] > gms[-3] else 0.0
    f["gm_stab"] = float(np.std(gms)) if len(gms) >= 4 else None
    f["log_mcap"] = float(np.log10(max(mcap, 1e6)))
    for k in ("ret12", "mom3", "mom6", "vol12", "mdd12", "liq", "rs12", "rs_sector12", "dist_low"):
        f.setdefault(k, None)
    return f, prov


def price_features(f, px, t, i, close, spy=None, sector_px=None):
    """Kainos požymiai – tik iš mėnesių ≤ t."""
    cl = px["close"].iloc[: i + 1]
    tr = px["adjclose"].iloc[: i + 1] if "adjclose" in px else cl
    last12 = cl.iloc[-12:]
    f["low12"] = float(last12.min())
    f["dist_low"] = close / f["low12"] - 1 if f["low12"] > 0 else None
    f["ret12"] = _ret(tr, len(tr) - 1, 12)
    f["mom3"] = _ret(tr, len(tr) - 1, 3)
    f["mom6"] = _ret(tr, len(tr) - 1, 6)
    lr = np.log(tr.iloc[-13:].astype(float)).diff().dropna()
    f["vol12"] = float(lr.std() * math.sqrt(12)) if len(lr) >= 6 else None
    w = cl.iloc[-12:]
    f["mdd12"] = float((w / w.cummax() - 1).min()) if len(w) >= 6 else None
    if "volume" in px:
        dv = (px["close"] * px["volume"]).iloc[max(0, i - 2): i + 1].mean() / 21.0
        f["liq"] = float(np.log10(dv)) if dv and dv > 0 else None
        f["dollar_vol_d"] = float(dv) if dv == dv else None
    else:
        f["liq"] = None
    def rel(bpx):
        if bpx is None or f["ret12"] is None:
            return None
        j = bpx.index.searchsorted(pd.Timestamp(t), side="right") - 1
        col = bpx["adjclose"] if "adjclose" in bpx else bpx["close"]
        b = _ret(col, j, 12) if j >= 12 else None
        return f["ret12"] - b if b is not None else None
    f["rs12"] = rel(spy)
    f["rs_sector12"] = rel(sector_px)
    return f


def row(f):
    return {k: (None if f.get(k) is None else float(f[k])) for k in ALL}


def matrix(df, feats, med=None):
    X = df[feats].astype(float).copy()
    for c in feats:
        if c in CLIP:
            X[c] = X[c].clip(*CLIP[c])
    flags = [c for c in NA_FLAGS if c in feats]
    miss = X[flags].isna().astype(float).add_suffix("_na")
    med = X.median() if med is None else med
    X = X.fillna(med).fillna(0.0)
    return pd.concat([X, miss], axis=1), med
