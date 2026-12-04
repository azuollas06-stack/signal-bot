"""V4 papildomi požymiai (PIT): augimo detektorius, finansinis išgyvenimas, vertinimas, nuosavybė.

Visi finansiniai dydžiai – tik pateikti iki t (filed ≤ t) ir su laikotarpio pabaiga ≤ t (v3.features.known / at_end).
Vertinimo istorija: P/S praeities ketvirčių pabaigose skaičiuojama iš TOS DIENOS kainos ir TĄ DIENĄ žinomų pajamų bei akcijų.
Verslo augimo etiketė (biz_g4) naudoja vėliau pateiktus duomenis – ji yra tik TIKSLAS, niekada ne požymis.
"""
import datetime as dt

import numpy as np
import pandas as pd

from v3 import features as FT
from v3 import xbrl as XB

EXTRA_DURATION = {
    "eq_issue": ["ProceedsFromIssuanceOfCommonStock", "ProceedsFromIssuanceOrSaleOfEquity"],
    "acq": ["PaymentsToAcquireBusinessesNetOfCashAcquired", "PaymentsToAcquireBusinessesGross"],
}
EXTRA_INSTANT = {"inventory": ["InventoryNet"], "liab": ["Liabilities"]}

GROWTH = ["rev_g", "rev_cagr2", "rev_cagr3", "accel", "g0", "g1", "rev_consistency", "rev_g_sector_pct", "gp_g", "gm_chg",
          "opmargin_chg", "ebitda_margin_chg", "fcf_margin_chg", "asset_g", "rnd_g", "acq_int", "emp_g"]
SURVIVAL = ["cash_runway_y", "current_ratio", "quick_ratio", "current_ratio_chg", "netdebt_ebitda", "debt_equity", "neg_equity",
            "liab_assets", "int_cov", "debt_g", "fcf_margin", "burn_to_cash", "cfo_pos_share", "fcf_conv", "dilution", "sbc_rev",
            "eq_issue_assets", "gm_chg", "opmargin_chg", "roa", "roic", "gm_stab", "asset_turn", "rev_g"]
VALUATION = ["ps", "ev_sales", "ebitda_ev", "fcf_yield", "earn_yield", "bm", "ps_hist_pct", "ps_sector_pct", "ev_sales_sector_pct",
             "ps_to_growth"]
MOMENTUM = ["ret12", "mom3", "mom6", "rs12", "rs_sector12", "vol12", "mdd12", "dist_low"]
OWNERSHIP = ["ins_buyers12", "ins_buy_val12_mcap", "ins_net_val12_mcap", "ins_any_buy6", "eq_issue_mcap"]
QUALITY = ["gm", "gm_up", "roa", "roic", "asset_turn", "cfo_pos_share", "gm_stab", "rnd_int", "ebitda_g"]
SIZE = ["log_mcap", "liq"]

GROUPS = {"growth": GROWTH, "survival": SURVIVAL, "valuation": VALUATION, "momentum": MOMENTUM, "ownership": OWNERSHIP,
          "quality": QUALITY, "size": SIZE}
ALL = list(dict.fromkeys(f for g in GROUPS.values() for f in g))
NON_SIZE = [f for f in ALL if f not in SIZE]
# Išgyvenimo modeliui – tik santykiai be kainos ir be kapitalizacijos (žr. preregistration.json)
SURV_MODEL = [f for f in SURVIVAL]
CLIP = dict(FT.CLIP)
CLIP.update({"rev_cagr2": (-0.6, 3), "rev_consistency": (0, 1), "gm_chg": (-0.5, 0.5), "fcf_margin_chg": (-2, 2), "rnd_g": (-1, 5),
             "acq_int": (0, 2), "emp_g": (-0.8, 3), "quick_ratio": (0, 10), "current_ratio_chg": (-5, 5), "debt_equity": (0, 20),
             "neg_equity": (0, 1), "liab_assets": (0, 3), "fcf_margin": (-5, 1), "burn_to_cash": (0, 10), "eq_issue_assets": (0, 2),
             "earn_yield": (-1, 0.5), "ps_hist_pct": (0, 1), "ps_to_growth": (0, 50), "ins_buyers12": (0, 20),
             "ins_buy_val12_mcap": (0, 0.2), "ins_net_val12_mcap": (-0.2, 0.2), "ins_any_buy6": (0, 1), "eq_issue_mcap": (0, 2),
             "rev_g_sector_pct": (0, 1), "ps_sector_pct": (0, 1), "ev_sales_sector_pct": (0, 1)})


def extend_xbrl():
    """V4 procese papildo V3 XBRL žymų sąrašus (V3 rezultatų failai neperskaičiuojami)."""
    XB.DURATION.update(EXTRA_DURATION)
    XB.INSTANT.update(EXTRA_INSTANT)
    if getattr(XB.company_series, "_v4", False):
        return
    base = XB.company_series

    def company_series_v4(cf):
        s = base(cf)
        if s:
            dei = (cf.get("facts") or {}).get("dei", {})
            emp = XB.collect_pit(dei, ["EntityNumberOfEmployees"], False, "pure") or XB.collect_pit(dei, ["EntityNumberOfEmployees"], False)
            if emp:
                s["inst"]["employees"] = sorted((e.isoformat(), v[0], v[1].isoformat(), v[3]) for e, v in emp.items())
        return s
    company_series_v4._v4 = True
    XB.company_series = company_series_v4


def _g(a, b):
    return (a / b - 1) if a is not None and b is not None and b > 0 else None


def extra(s, t, mcap, px=None, row=None):
    """V4 papildomi požymiai vienai (įmonė, data). row – V3 požymiai (jau apskaičiuoti)."""
    row = row or {}
    T, Q, I = s["ttm"], s["q"], s["inst"]
    ts = FT._iso(t)
    out = {}
    rev = FT.known(T.get("rev"), t)
    if not rev:
        return out
    re = rev[0]
    r2 = FT.at_end(T.get("rev"), FT._yago(re, 2), t, 40)
    out["rev_cagr2"] = ((rev[1] / r2) ** 0.5 - 1) if r2 and r2 > 0 and rev[1] > 0 else None
    # pajamų pastovumas: kiek iš paskutinių 8 ketvirčių metinis augimas > 0
    qs = sorted(x for x in (Q.get("rev") or []) if x[2] <= ts and x[0] <= ts)[-8:]
    yoy = [_g(x[1], FT.at_end(Q.get("rev"), FT._yago(x[0]), t)) for x in qs]
    yoy = [v for v in yoy if v is not None]
    out["rev_consistency"] = (sum(1 for v in yoy if v > 0) / len(yoy)) if len(yoy) >= 4 else None
    r1 = FT.at_end(T.get("rev"), FT._yago(re), t)
    gp, gp1 = FT.at_end(T.get("gp"), re, t, 5), FT.at_end(T.get("gp"), FT._yago(re), t)
    out["gm_chg"] = (gp / rev[1] - gp1 / r1) if gp is not None and gp1 is not None and rev[1] > 0 and r1 and r1 > 0 else None
    cfo, capex = FT.at_end(T.get("cfo"), re, t, 5), FT.at_end(T.get("capex"), re, t, 5)
    cfo1, capex1 = FT.at_end(T.get("cfo"), FT._yago(re), t), FT.at_end(T.get("capex"), FT._yago(re), t)
    fcf = (cfo - (capex or 0)) if cfo is not None else None
    fcf1 = (cfo1 - (capex1 or 0)) if cfo1 is not None else None
    out["fcf_margin"] = fcf / rev[1] if fcf is not None and rev[1] > 0 else None
    out["fcf_margin_chg"] = (fcf / rev[1] - fcf1 / r1) if fcf is not None and fcf1 is not None and rev[1] > 0 and r1 and r1 > 0 else None
    rnd, rnd1 = FT.at_end(T.get("rnd"), re, t, 5), FT.at_end(T.get("rnd"), FT._yago(re), t)
    out["rnd_g"] = _g(rnd, rnd1)
    acq = FT.at_end(T.get("acq"), re, t, 5)
    out["acq_int"] = (acq / rev[1]) if acq is not None and rev[1] > 0 else (0.0 if T.get("acq") else None)
    emp = FT.known(I.get("employees"), t, 500)
    emp1 = FT.at_end(I.get("employees"), FT._yago(emp[0]), t, 60) if emp else None
    out["emp_g"] = _g(emp[1] if emp else None, emp1)
    # išgyvenimas
    ac, lc, inv = FT.known(I.get("assets_cur"), t), FT.known(I.get("liab_cur"), t), FT.known(I.get("inventory"), t)
    out["quick_ratio"] = ((ac[1] - (inv[1] if inv else 0)) / lc[1]) if ac and lc and lc[1] > 0 else None
    cr = (ac[1] / lc[1]) if ac and lc and lc[1] > 0 else None
    ac1 = FT.at_end(I.get("assets_cur"), FT._yago(ac[0]), t, 60) if ac else None
    lc1 = FT.at_end(I.get("liab_cur"), FT._yago(lc[0]), t, 60) if lc else None
    out["current_ratio_chg"] = (cr - ac1 / lc1) if cr is not None and ac1 is not None and lc1 and lc1 > 0 else None
    eq = FT.known(I.get("equity"), t)
    if "debt" not in row or "cash" not in row:          # eilutės be kainų: tas pats apibrėžimas kaip v3.features_fin
        c0, st = FT.known(I.get("cash"), t), FT.known(I.get("sti"), t)
        parts = [FT.known(I.get(k), t) for k in ("debt", "debt_cur", "st_borrow")]
        row = {**row, "cash": ((c0[1] + (st[1] if st else 0)) if c0 else None),
               "debt": (sum(x[1] for x in parts if x) if any(parts) else None)}
    debt = row.get("debt")
    out["neg_equity"] = (1.0 if eq[1] <= 0 else 0.0) if eq else None
    out["debt_equity"] = (debt / eq[1]) if eq and eq[1] > 0 and debt is not None else None
    assets, liab = FT.known(I.get("assets"), t), FT.known(I.get("liab"), t)
    out["liab_assets"] = (liab[1] / assets[1]) if liab and assets and assets[1] > 0 else None
    cash = row.get("cash")
    out["burn_to_cash"] = (min(10.0, -fcf / cash) if cash and cash > 0 else 10.0) if fcf is not None and fcf < 0 else (0.0 if fcf is not None else None)
    eqi = FT.at_end(T.get("eq_issue"), re, t, 5)
    if eqi is None and T.get("eq_issue") is not None:
        eqi = 0.0
    out["eq_issue_assets"] = (eqi / assets[1]) if eqi is not None and assets and assets[1] > 0 else None
    out["eq_issue_mcap"] = (eqi / mcap) if eqi is not None and mcap else None
    # vertinimas
    ni = FT.at_end(T.get("ni"), re, t, 5)
    out["earn_yield"] = (ni / mcap) if ni is not None and mcap else None
    rg = row.get("rev_g")
    ps = row.get("ps")
    out["ps_to_growth"] = (ps / max(rg * 100, 1.0)) if ps is not None and rg is not None and rg > 0 else None
    out["ps_hist_pct"] = ps_history_pct(s, px, t, ps) if px is not None and ps is not None else None
    return out


def ps_history_pct(s, px, t, ps_now, n=12):
    """Dabartinio P/S procentilis tarp įmonės paskutinių n ketvirčių pabaigų P/S (kiekvienas – iš tą dieną žinomų duomenų)."""
    t0 = pd.Timestamp(t)
    hist = []
    for k in range(1, n + 1):
        d = (t0 - pd.DateOffset(months=3 * k)).date()
        close, raw, i = FT.price_at(px, d)
        if raw is None or i < 0:
            continue
        sh = FT.known(s["inst"].get("shares"), d, 400)
        rv = FT.known(s["ttm"].get("rev"), d)
        if sh and rv and rv[1] > 0:
            hist.append(sh[1] * raw / rv[1])
    if len(hist) < 6:
        return None
    return float(np.mean(np.array(hist) < ps_now))


def biz_label(s, t, rev_end):
    """Verslo tikslas: TTM pajamos po ~4 ketvirčių (pagal bet kada pateiktus duomenis) / dabartinės. Tik etiketė."""
    T = s["ttm"].get("rev") or []
    cur = [x for x in T if x[0] == rev_end]
    if not cur or cur[0][1] <= 0:
        return None
    target = dt.date.fromisoformat(rev_end) + dt.timedelta(days=365)
    nxt = [x for x in T if abs((dt.date.fromisoformat(x[0]) - target).days) <= 25]
    if not nxt:
        return None
    return float(nxt[0][1] / cur[0][1])


def cross_sectional(df):
    """Sektoriaus santykiniai procentiliai kiekvienos datos viduje (tik to paties skerspjūvio informacija)."""
    df = df.copy()
    key = [df.t, df.sector.fillna("?")]
    df["rev_g_sector_pct"] = df.groupby(key).rev_g.rank(pct=True)
    df["ps_sector_pct"] = df.groupby(key).ps.rank(pct=True)
    df["ev_sales_sector_pct"] = df.groupby(key).ev_sales.rank(pct=True)
    return df


def matrix(df, feats, med=None, flags=None, clip=True):
    """Požymių matrica: apkarpymas, trūkumo žymės (tik požymiams, kurių mokymo aibėje trūksta > 2 %), medianos."""
    X = df[feats].astype(float).copy()
    if clip:
        for c in feats:
            if c in CLIP:
                X[c] = X[c].clip(*CLIP[c])
    if flags is None:
        flags = [c for c in feats if X[c].isna().mean() > 0.02]
    miss = X[flags].isna().astype(float).add_suffix("_na")
    med = X.median() if med is None else med
    X = X.fillna(med).fillna(0.0)
    return pd.concat([X, miss], axis=1), med, flags
