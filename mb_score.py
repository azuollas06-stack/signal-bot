"""Multibagger radaras: rodikliai ir balai.

Dvi šakos (pagal tyrimus):
  1) „Vertės kompaunderis“ – Yartseva (2025), Mayer „100 Baggers“: maža, pelninga, pigi pagal FCF ir B/M,
     investicijos atsiperka (EBITDA auga greičiau už turtą), kaina arti 12 mėn. žemumų, bet trendas apsisuka.
  2) „Hiperaugimo akceleratorius“ – Nvidia 2016 profilis: pajamų augimas greitėja kelis ketvirčius iš eilės,
     bendroji marža kyla, akcija stipresnė už rinką.
Viskas skaičiuojama tik iš duomenų, kurie data t jau buvo paskelbti (point-in-time).
"""
import bisect
import datetime as dt

import pandas as pd


def _iso(t):
    return t.isoformat() if isinstance(t, dt.date) else str(t)[:10]


def known(series, t, max_age_days=500):
    """Naujausia reikšmė, paskelbta iki t: (end, val) arba None."""
    if not series:
        return None
    ts = _iso(t)
    best = None
    for e, v, f in series:
        if f <= ts and e <= ts and (best is None or e > best[0]):
            best = (e, v)
    if best and (dt.date.fromisoformat(ts) - dt.date.fromisoformat(best[0])).days > max_age_days:
        return None
    return best


def at_end(series, end, t, tol=25):
    """Reikšmė laikotarpiui, besibaigiančiam ~end, jei paskelbta iki t."""
    if not series:
        return None
    ts = _iso(t)
    ed = dt.date.fromisoformat(end) if isinstance(end, str) else end
    for e, v, f in series:
        if f <= ts and abs((dt.date.fromisoformat(e) - ed).days) <= tol:
            return v
    return None


def _yago(e):
    return dt.date.fromisoformat(e) - dt.timedelta(days=365)


def price_at(px, t):
    """(pakoreguota kaina, nepakoreguota kaina) mėnesio uždarymu iki t."""
    if px is None or px.empty:
        return None, None
    idx = px.index
    i = idx.searchsorted(pd.Timestamp(t), side="right") - 1
    if i < 0:
        return None, None
    adj = float(px["close"].iloc[i])
    after = px["split"].iloc[i + 1:]
    factor = 1.0
    for s in after[after > 0]:
        factor *= s
    return adj, adj * factor


def features(s, px, t, spy=None):
    """Rodikliai įmonei data t. Grąžina dict arba None."""
    T, Q, I = s["ttm"], s["q"], s["inst"]
    adj, raw = price_at(px, t)
    sh = known(I.get("shares"), t, 400)
    rev = known(T.get("rev"), t)
    if not adj or not sh or not rev or raw is None:
        return None
    mcap = sh[1] * raw
    if mcap <= 0:
        return None
    f = {"price": raw, "mcap": mcap, "rev": rev[1], "rev_end": rev[0]}
    r1 = at_end(T.get("rev"), _yago(rev[0]), t)
    f["rev_g"] = (rev[1] / r1 - 1) if r1 and r1 > 0 else None
    gp = at_end(T.get("gp"), rev[0], t, 5)
    f["gm"] = gp / rev[1] if gp is not None and rev[1] > 0 else None
    ni = at_end(T.get("ni"), rev[0], t, 5)
    assets = known(I.get("assets"), t)
    f["roa"] = ni / assets[1] if ni is not None and assets and assets[1] > 0 else None
    f["ni"] = ni
    cfo = at_end(T.get("cfo"), rev[0], t, 5)
    capex = at_end(T.get("capex"), rev[0], t, 5)
    f["fcf"] = (cfo - (capex or 0)) if cfo is not None else None
    f["fcf_yield"] = f["fcf"] / mcap if f["fcf"] is not None else None
    eq = known(I.get("equity"), t)
    f["bm"] = eq[1] / mcap if eq else None
    op = at_end(T.get("opinc"), rev[0], t, 5)
    da = at_end(T.get("da"), rev[0], t, 5)
    ebitda = (op + (da or 0)) if op is not None else None
    op1 = at_end(T.get("opinc"), _yago(rev[0]), t)
    da1 = at_end(T.get("da"), _yago(rev[0]), t)
    ebitda1 = (op1 + (da1 or 0)) if op1 is not None else None
    a1 = at_end(I.get("assets"), _yago(assets[0]), t) if assets else None
    f["ebitda_g"] = (ebitda / ebitda1 - 1) if ebitda is not None and ebitda1 and ebitda1 > 0 else None
    f["asset_g"] = (assets[1] / a1 - 1) if assets and a1 and a1 > 0 else None
    f["ebitda"] = ebitda
    sh1 = at_end(I.get("shares"), _yago(sh[0]), t, 60)
    f["dilution"] = (sh[1] / sh1 - 1) if sh1 and sh1 > 0 else None
    rnd = at_end(T.get("rnd"), rev[0], t, 5)
    f["rnd_int"] = rnd / rev[1] if rnd is not None and rev[1] > 0 else None
    # Ketvirčių pajamų YoY augimas ir akceleracija
    qs = [x for x in (Q.get("rev") or []) if x[2] <= _iso(t) and x[0] <= _iso(t)]
    qs.sort()
    growth = []
    for e, v, _ in reversed(qs[-6:]):
        prev = at_end(Q.get("rev"), _yago(e), t)
        growth.append((v / prev - 1) if prev and prev > 0 and v is not None else None)
    growth = [g for g in growth[:5]]
    f["q_growth"] = growth[:4]
    acc = 0
    for a, b in zip(growth, growth[1:]):
        if a is None or b is None or a <= b + 0.01:     # bent 1 p. p. greičiau, kitaip ne akceleracija
            break
        acc += 1
    f["accel"] = acc
    gq = [x for x in (Q.get("gp") or []) if x[2] <= _iso(t) and x[0] <= _iso(t)]
    gq.sort()
    gms = []
    for e, v, _ in gq[-3:]:
        rv = at_end(Q.get("rev"), e, t, 5)
        if rv and rv > 0:
            gms.append(v / rv)
    f["gm_q"] = gms
    f["gm_up"] = len(gms) == 3 and gms[2] > gms[1] > gms[0]
    # Kaina
    hist = px.loc[:pd.Timestamp(t), "close"]
    last12 = hist.iloc[-12:]
    f["low12"] = float(last12.min())
    f["dist_low"] = adj / f["low12"] - 1 if f["low12"] > 0 else None
    f["above_ma3"] = adj > float(hist.iloc[-3:].mean())
    f["ret12"] = adj / float(hist.iloc[-13]) - 1 if len(hist) >= 13 else None
    if spy is not None and f["ret12"] is not None:
        sh_ = spy.loc[:pd.Timestamp(t), "close"]
        if len(sh_) >= 13:
            f["rs12"] = f["ret12"] - (float(sh_.iloc[-1]) / float(sh_.iloc[-13]) - 1)
    return f


def _pct(x):
    return f"{x * 100:+.0f} %"


def score_value(f):
    """Šaka 1: vertės kompaunderis. (balas 0–100, priežastys, ar tinka)"""
    if f["mcap"] < 30e6 or f["mcap"] > 5e9 or f["price"] < 1:
        return 0, [], False
    if f["roa"] is None or f["roa"] <= 0 or f["fcf"] is None or f["fcf"] <= 0:
        return 0, [], False
    sc, why = 0, []
    fy = f["fcf_yield"]
    if fy is not None:
        if fy > 0.10:
            sc += 30; why.append(f"Labai pigi pagal pinigų srautą: FCF pajamingumas {fy * 100:.0f} %")
        elif fy > 0.05:
            sc += 20; why.append(f"Pigi pagal pinigų srautą: FCF pajamingumas {fy * 100:.1f} %")
        else:
            sc += 8
    bm = f["bm"]
    if bm is not None and bm > 0.8:
        sc += 20; why.append(f"Kaina mažesnė už nuosavą kapitalą (B/M {bm:.2f})")
    elif bm is not None and bm > 0.4:
        sc += 14; why.append(f"Pigi pagal nuosavą kapitalą (B/M {bm:.2f})")
    if f["mcap"] < 500e6:
        sc += 15; why.append(f"Maža įmonė ({f['mcap'] / 1e6:.0f} mln. $) – multibaggeriai dažniausiai prasideda nuo tokio dydžio")
    elif f["mcap"] < 2e9:
        sc += 8
    if f["ebitda_g"] is not None and f["asset_g"] is not None and f["ebitda_g"] > 0 and f["ebitda_g"] > f["asset_g"]:
        sc += 15; why.append(f"Investicijos atsiperka: EBITDA {_pct(f['ebitda_g'])}, turtas {_pct(f['asset_g'])} per metus")
    if f["dist_low"] is not None and f["dist_low"] <= 0.30 and f["above_ma3"]:
        sc += 15; why.append(f"Kaina tik {f['dist_low'] * 100:.0f} % virš 12 mėn. žemumos, bet jau kyla")
    if f["rev_g"] is not None and f["rev_g"] > 0.10:
        sc += 5; why.append(f"Pajamos auga {_pct(f['rev_g'])} per metus")
    if f["dilution"] is not None and f["dilution"] > 0.10:
        sc -= 20; why.append(f"⚠️ Leidžia naujų akcijų: +{f['dilution'] * 100:.0f} % per metus")
    return max(0, min(100, sc)), why, True


def score_growth(f):
    """Šaka 2: hiperaugimo akceleratorius (Nvidia 2016 profilis)."""
    g = f["q_growth"]
    if f["price"] < 1 or f["mcap"] < 50e6 or not g or g[0] is None or f["rev"] < 10e6:
        return 0, [], False
    sustained = g[0] >= 0.40 and len(g) > 1 and g[1] is not None and g[1] >= 0.30
    if not ((g[0] >= 0.20 and f["accel"] >= 1) or sustained):
        return 0, [], False
    sc, why = 0, []
    gtxt = " → ".join(f"{x * 100:+.0f}%" for x in reversed([x for x in g if x is not None]))
    if f["accel"] == 0:
        sc += 15; why.append(f"Hiperaugimas tęsiasi ({gtxt})")
    elif f["accel"] >= 3:
        sc += 30; why.append(f"Pajamų augimas greitėja 3+ ketvirčius iš eilės ({gtxt})")
    elif f["accel"] == 2:
        sc += 20; why.append(f"Pajamų augimas greitėja 2 ketvirčius ({gtxt})")
    else:
        sc += 8; why.append(f"Pajamų augimas paspartėjo ({gtxt})")
    if g[0] > 0.50:
        sc += 20; why.append(f"Pajamos auga {g[0] * 100:.0f} % per metus (paskutinis ketvirtis)")
    elif g[0] > 0.30:
        sc += 12
    if f["gm_up"]:
        sc += 15; why.append("Bendroji marža kyla 2 ketvirčius – auga kainodaros galia")
    rs = f.get("rs12")
    if rs is not None and rs > 0.20:
        sc += 20; why.append(f"Akcija lenkia rinką {rs * 100:+.0f} % per 12 mėn.")
    elif rs is not None and rs > 0:
        sc += 8
    if f["mcap"] < 10e9:
        sc += 10; why.append(f"Dar nedidelė: {f['mcap'] / 1e9:.1f} mlrd. $")
    if f["fcf"] is not None and f["fcf"] > 0:
        sc += 5; why.append("Generuoja laisvą pinigų srautą")
    if f["dilution"] is not None and f["dilution"] > 0.10:
        sc -= 15; why.append(f"⚠️ Leidžia naujų akcijų: +{f['dilution'] * 100:.0f} % per metus")
    return max(0, min(100, sc)), why, True
