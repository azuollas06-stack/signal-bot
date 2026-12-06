"""V6 nauji požymiai (V6.2 profiliavimui). Esami V3/V4/V5 požymiai ir jų kodas nekeičiami.

PIT: SEC companyfacts – tik faktai su filed ≤ t ir laikotarpio pabaiga ≤ t (anksčiausiai pateikta versija, `v3.xbrl`);
kainos – tik mėnesiai ≤ t. Trūksta → None (niekada 0). Kiekvienam požymiui grąžinama kilmė: [(sąvoka, pabaiga, pateikta, žyma)].

Metinė bazė: naujausias TTM pajamų laikotarpis, žinomas datai t (`re`). Kitos trukmės sąvokos – tiksliai ta pati pabaiga (kaip DM);
balanso sąvokos – tiksliai data `re` ir prieš metus (± 25 d.).
"""
import datetime as dt
import math

import numpy as np
import pandas as pd

from v3 import features as FT
from v3 import xbrl as XB

from . import formulas as F

# V6 papildomos XBRL žymos (tik V6 procese; V3–V5 sąrašai ir rezultatai nekeičiami)
V6_DURATION = {"buybacks": ["PaymentsForRepurchaseOfCommonStock"],
               "dividends": ["PaymentsOfDividends", "PaymentsOfDividendsCommonStock"]}
V6_INSTANT = {"receivables": ["AccountsReceivableNetCurrent"],
              "deferred_rev": ["ContractWithCustomerLiability", "DeferredRevenue", "DeferredRevenueCurrent"],
              "rpo": ["RevenueRemainingPerformanceObligation"]}

FUND_NEW = ["gp_assets", "accruals", "roic_proxy", "roe", "margin_stab_5y", "incremental_margin", "capex_to_dep", "fcf_minus_sbc_margin",
            "dso_chg", "dio_chg", "deferred_rev_g", "rpo_to_rev", "rev_per_share_g", "rule_of_40", "organic_g_proxy", "rev_cagr5",
            "gp_per_share_g", "fcf_positive", "runway_burn_y", "log_public_float", "n_quarters_hist", "op_margin"]
MARKET_NEW = ["ev_ebit", "fcf_yield_3y", "sh_return_yield", "ps_own_hist20", "idio_vol36", "beta36", "downside_beta36", "mdd36",
              "mom_12_1", "mom_3_6", "mom_6_12", "amihud12"]
CROSS_NEW = ["ev_ebit_sector_pct", "fcf_yield_sector_pct"]
INTERACTIONS = ["growth_x_profitable", "ev_sales_growth_adj", "burn_x_low_runway", "accruals_x_growth"]
EXCLUDED_IN_DEF = {"10-K going concern": "nereikalauta V6.2; ~25 000 10-K atsisiuntimų, skaidytuvo tikslumas 93 % – atidėta"}


def extend_xbrl():
    XB.DURATION.update(V6_DURATION)
    XB.INSTANT.update(V6_INSTANT)


def _d(x):
    return x if isinstance(x, dt.date) else dt.date.fromisoformat(str(x)[:10])


def _at(series, end, t, tol):
    """(pabaiga, reikšmė, pateikta, žyma) laikotarpiui ≈ end, žinoma datai t; arba None."""
    if not series:
        return None
    ts, e = FT._iso(t), _d(end)
    c = [x for x in series if x[2] <= ts and x[0] <= ts and abs((_d(x[0]) - e).days) <= tol]
    return min(c, key=lambda x: (abs((_d(x[0]) - e).days), x[2])) if c else None


def _v(x):
    return None if x is None else x[1]


def _yago(end, years=1):
    e = _d(end)
    try:
        return e.replace(year=e.year - years)
    except ValueError:
        return e.replace(year=e.year - years, day=28)


def annual_inputs(s, t):
    """Metinės (TTM) įvestys datai t: {sąvoka: įrašas} dabartiniam ir praėjusiam laikotarpiui + bazinė pabaiga."""
    T, I = s.get("ttm", {}), s.get("inst", {})
    rev = FT.known(T.get("rev"), t)
    if not rev:
        return None
    re = rev[0]
    re1 = _yago(re)
    cur = {"rev": rev}
    prev = {"rev": _at(T.get("rev"), re1, t, 25)}
    for k in ("gp", "cogs", "opinc", "ni", "cfo", "capex", "sbc", "da", "acq", "buybacks", "dividends"):
        cur[k] = _at(T.get(k), re, t, 0)          # tiksliai ta pati pabaiga (kaip DM variklis)
        prev[k] = _at(T.get(k), re1, t, 25)
    for k in ("assets", "equity", "debt", "debt_cur", "cash", "receivables", "inventory", "deferred_rev", "rpo"):
        cur[k] = _at(I.get(k), re, t, 0)
        prev[k] = _at(I.get(k), re1, t, 25)
    return {"end": re, "cur": cur, "prev": prev}


def fund_features(s, t):
    """(požymiai, kilmė) – tik finansiniai (tinka ir įmonėms be kainų)."""
    t = _d(t)
    out = {k: None for k in FUND_NEW}
    prov = {}
    if not s:
        return out, prov
    A = annual_inputs(s, t)
    T, Q, I = s.get("ttm", {}), s.get("q", {}), s.get("inst", {})
    ts = t.isoformat()
    out["n_quarters_hist"] = float(len({x[0] for x in (Q.get("rev") or []) if x[2] <= ts and x[0] <= ts})) if Q.get("rev") else None
    pf = FT.known(I.get("public_float"), t, 600)
    if pf and pf[1] > 0:
        out["log_public_float"] = math.log(pf[1])
        prov["log_public_float"] = [("public_float", pf[0], pf[2], pf[3])]
    if A is None:
        return out, prov
    c, p = A["cur"], A["prev"]
    v = {k: _v(x) for k, x in c.items()}
    w = {k: _v(x) for k, x in p.items()}

    def src(name, *keys, prev_keys=()):
        prov[name] = [(k,) + tuple(c[k][i] for i in (0, 2, 3)) for k in keys if c.get(k)] + \
                     [(k + "_prev",) + tuple(p[k][i] for i in (0, 2, 3)) for k in prev_keys if p.get(k)]

    avg_assets = F.avg_pos(v["assets"], w["assets"])
    out["gp_assets"] = F.ratio(v["gp"], avg_assets)
    src("gp_assets", "gp", "assets", prev_keys=("assets",))
    if F._ok(v["ni"]) and F._ok(v["cfo"]) and avg_assets:
        out["accruals"] = (v["ni"] - v["cfo"]) / avg_assets
        src("accruals", "ni", "cfo", "assets", prev_keys=("assets",))
    out["roic_proxy"] = F.roic_proxy(v["opinc"], (v["equity"], v["debt"], v["debt_cur"], v["cash"]),
                                     (w["equity"], w["debt"], w["debt_cur"], w["cash"]))
    src("roic_proxy", "opinc", "equity", "debt", "debt_cur", "cash", prev_keys=("equity", "debt", "debt_cur", "cash"))
    out["roe"] = F.ratio(v["ni"], F.avg_pos(v["equity"], w["equity"]))
    src("roe", "ni", "equity", prev_keys=("equity",))
    out["op_margin"] = F.operating_margin(v["opinc"], v["rev"])
    src("op_margin", "opinc", "rev")
    # 5 metinių veiklos maržų SD (reikia visų 5)
    ms = []
    for k in range(5):
        e = _yago(A["end"], k)
        r_, o_ = _at(T.get("rev"), e, t, 25 if k else 5), _at(T.get("opinc"), e, t, 25 if k else 5)
        m = F.operating_margin(_v(o_), _v(r_))
        if m is None:
            break
        ms.append(m)
    if len(ms) == 5:
        out["margin_stab_5y"] = float(np.std(ms, ddof=1))
        prov["margin_stab_5y"] = [("opinc/rev", "5 metai iki", A["end"], "")]
    g = F.growth(v["rev"], w["rev"])
    if g is not None and g > 0.05 and F._ok(v["opinc"]) and F._ok(w["opinc"]):
        out["incremental_margin"] = (v["opinc"] - w["opinc"]) / (v["rev"] - w["rev"])
        src("incremental_margin", "opinc", "rev", prev_keys=("opinc", "rev"))
    out["capex_to_dep"] = F.ratio(v["capex"], v["da"]) if F._ok(v["da"]) and v["da"] > 0 else None
    src("capex_to_dep", "capex", "da")
    out["fcf_minus_sbc_margin"] = F.ratio(F.fcf_minus_sbc(v["cfo"], v["capex"], v["sbc"]), v["rev"])
    src("fcf_minus_sbc_margin", "cfo", "capex", "sbc", "rev")
    if all(F._ok(x) for x in (v["receivables"], w["receivables"])) and v["rev"] and w["rev"] and v["rev"] > 0 and w["rev"] > 0:
        out["dso_chg"] = (v["receivables"] / v["rev"] - w["receivables"] / w["rev"]) * 365
        src("dso_chg", "receivables", "rev", prev_keys=("receivables", "rev"))
    if all(F._ok(x) for x in (v["inventory"], w["inventory"], v["cogs"], w["cogs"])) and v["cogs"] > 0 and w["cogs"] > 0:
        out["dio_chg"] = (v["inventory"] / v["cogs"] - w["inventory"] / w["cogs"]) * 365
        src("dio_chg", "inventory", "cogs", prev_keys=("inventory", "cogs"))
    out["deferred_rev_g"] = F.growth(v["deferred_rev"], w["deferred_rev"])
    src("deferred_rev_g", "deferred_rev", prev_keys=("deferred_rev",))
    rpo = FT.known(I.get("rpo"), t, 200)
    if rpo and v["rev"] and v["rev"] > 0:
        out["rpo_to_rev"] = rpo[1] / v["rev"]
        prov["rpo_to_rev"] = [("rpo", rpo[0], rpo[2], rpo[3])]
    sh0, sh1 = FT.known(I.get("shares"), t, 400), FT.known(I.get("shares"), t - dt.timedelta(days=365), 400)
    if sh0 and sh1 and sh0[1] > 0 and sh1[1] > 0:
        out["rev_per_share_g"] = F.growth(v["rev"] / sh0[1] if F._ok(v["rev"]) else None, w["rev"] / sh1[1] if F._ok(w["rev"]) else None)
        out["gp_per_share_g"] = F.growth(v["gp"] / sh0[1] if F._ok(v["gp"]) else None, w["gp"] / sh1[1] if F._ok(w["gp"]) else None)
        prov["rev_per_share_g"] = [("shares", sh0[0], sh0[2], sh0[3]), ("shares_1y", sh1[0], sh1[2], sh1[3])]
    fm = F.fcf_margin(v["cfo"], v["capex"], v["rev"])
    if g is not None and fm is not None:
        out["rule_of_40"] = g + fm
    if g is not None and F._ok(v["acq"]) and w["rev"] and w["rev"] > 0:
        out["organic_g_proxy"] = g - v["acq"] / w["rev"]
        src("organic_g_proxy", "rev", "acq", prev_keys=("rev",))
    r5 = _at(T.get("rev"), _yago(A["end"], 5), t, 40)
    out["rev_cagr5"] = F.cagr(v["rev"], _v(r5), 5)
    f_ = F.fcf(v["cfo"], v["capex"])
    if f_ is not None:
        out["fcf_positive"] = float(f_ >= 0)
        cash = FT.known(I.get("cash"), t, 200)
        if f_ < 0 and cash:
            sti = FT.known(I.get("sti"), t, 200)
            liquid = cash[1] + (sti[1] if sti and sti[0] == cash[0] else 0.0)   # trump. investicijos – tik tos pačios datos
            out["runway_burn_y"] = liquid / -f_
            src("runway_burn_y", "cfo", "capex")
    return out, prov


def _monthly_returns(px, t, n):
    if px is None or px.empty:
        return None, None
    close, raw, i = FT.price_at(px, t)
    if close is None or i < 0:
        return None, None
    col = px["adjclose"] if "adjclose" in px else px["close"]
    s = col.iloc[max(0, i - n): i + 1].astype(float)
    return s, i


def market_features(s, px, t, mcap, spy, row):
    """Rinkos požymiai (tik su kainomis). row – V3/V4 eilutė (ev_sales, debt, cash ...)."""
    t = _d(t)
    out = {k: None for k in MARKET_NEW}
    if px is None or px.empty or not mcap or mcap <= 0:
        return out
    I = s.get("inst", {}) if s else {}
    A = annual_inputs(s, t) if s else None
    if A:
        v = {k: _v(x) for k, x in A["cur"].items()}
        debt = FT.known(I.get("debt"), t, 200)
        dcur = FT.known(I.get("debt_cur"), t, 200)
        cash = FT.known(I.get("cash"), t, 200)
        if debt and dcur and cash and F._ok(v["opinc"]) and v["opinc"] > 0:
            out["ev_ebit"] = (mcap + debt[1] + dcur[1] - cash[1]) / v["opinc"]
        fc = []
        for k in range(3):
            e = _yago(A["end"], k)
            T = s.get("ttm", {})
            fc.append(F.fcf(_v(_at(T.get("cfo"), e, t, 25 if k else 5)), _v(_at(T.get("capex"), e, t, 25 if k else 5))))
        if all(x is not None for x in fc):
            out["fcf_yield_3y"] = float(np.mean(fc)) / mcap
        sr = F.shareholder_returns(v["dividends"], v["buybacks"])
        out["sh_return_yield"] = sr / mcap if sr is not None else None
    ps_now = row.get("ps")
    if ps_now is not None and ps_now == ps_now and s:
        from v4 import features_v4 as F4
        out["ps_own_hist20"] = F4.ps_history_pct(s, px, t, ps_now, n=20)
    ser, i = _monthly_returns(px, t, 36)
    if ser is not None:
        r = ser.pct_change().dropna()
        if len(ser) >= 13:
            a = ser.values
            out["mom_12_1"] = float(a[-2] / a[-13] - 1) if a[-13] > 0 else None
            out["mom_6_12"] = float(a[-7] / a[-13] - 1) if a[-13] > 0 else None
            out["mom_3_6"] = float(a[-4] / a[-7] - 1) if a[-7] > 0 else None
        if len(ser) >= 25:
            w = ser.iloc[-37:]
            out["mdd36"] = float((w / w.cummax() - 1).min())
        if spy is not None and len(r) >= 24:
            b, _ = _monthly_returns(spy, t, 36)
            if b is not None:
                rb = b.pct_change().dropna()
                j = pd.concat([r.rename("a"), rb.rename("b")], axis=1, join="inner").dropna()
                if len(j) >= 24 and j.b.var() > 0:
                    beta = float(np.cov(j.a, j.b, ddof=1)[0, 1] / j.b.var(ddof=1))
                    out["beta36"] = beta
                    out["idio_vol36"] = float((j.a - beta * j.b).std(ddof=1) * math.sqrt(12))
                    dn = j[j.b < 0]
                    if len(dn) >= 8 and dn.b.var() > 0:
                        out["downside_beta36"] = float(np.cov(dn.a, dn.b, ddof=1)[0, 1] / dn.b.var(ddof=1))
        if "volume" in px and i is not None:
            seg = px.iloc[max(0, i - 12): i + 1]
            rr = seg["adjclose" if "adjclose" in seg else "close"].astype(float).pct_change().abs()
            dv = (seg["close"].astype(float) * seg["volume"].astype(float))
            z = (rr / dv.where(dv > 0)).dropna()
            out["amihud12"] = float(z.mean() * 1e6) if len(z) >= 6 else None
    return out


def cross_sectional(df, sector_col="sector_hist"):
    """Procentiliai tos pačios datos ir sektoriaus viduje (tik kainuotos eilutės; tik to paties skerspjūvio informacija)."""
    key = [df.t, df[sector_col].fillna("?")]
    out = pd.DataFrame(index=df.index)
    out["ev_ebit_sector_pct"] = df.groupby(key).ev_ebit.rank(pct=True)
    out["fcf_yield_sector_pct"] = df.groupby(key).fcf_yield_3y.rank(pct=True)
    return out


def interactions(df):
    """Sąveikos iš jau apskaičiuotų stulpelių. Bet kuri įvestis trūksta → NaN."""
    o = pd.DataFrame(index=df.index)
    fcfm = pd.to_numeric(df.get("fcf_margin"), errors="coerce")
    rg = pd.to_numeric(df.get("rev_g"), errors="coerce")
    o["growth_x_profitable"] = (rg * (fcfm > 0).astype(float)).where(rg.notna() & fcfm.notna())
    evs = pd.to_numeric(df.get("ev_sales"), errors="coerce") if "ev_sales" in df else pd.Series(np.nan, index=df.index)
    o["ev_sales_growth_adj"] = (evs / (1 + rg)).where(rg > -0.9)
    btc = pd.to_numeric(df.get("burn_to_cash"), errors="coerce")
    run = pd.to_numeric(df.get("runway_burn_y"), errors="coerce")
    fp = pd.to_numeric(df.get("fcf_positive"), errors="coerce")
    low = np.where(fp == 1, 0.0, np.where(run.notna(), (run < 1.5).astype(float), np.nan))
    o["burn_x_low_runway"] = btc * low
    o["accruals_x_growth"] = pd.to_numeric(df.get("accruals"), errors="coerce") * rg
    return o


def sic_at(hist, cik, t, current=None):
    """Istorinis SIC datai t (4.4 duomenys): paskutinė 10-K antraštė su data ≤ t. → (SIC, šaltinis)."""
    h = (hist.get(str(int(cik))) or {}) if hist else {}
    ts = _d(t).isoformat()
    rows = [x for x in (h.get("history") or []) if x and x[0] != "error" and x[1] and x[0] <= ts]
    if rows:
        return rows[-1][1], "10k_header_le_t"
    return (h.get("current_sic") or current), "current_sic_fallback"
