"""Ketvirtiniai PIT finansiniai požymiai (R2) iš SEC companyfacts.

Įvestis – `v3.xbrl.company_series` rezultatas: {"q": {k: [(pabaiga, reikšmė, pateikta, žyma)]}, "ttm": {...}, "inst": {...}}.
Ta grandinė jau:
  * ima tik USD vienetus ir 10-K / 10-Q (ir jų /A) formas;
  * tam pačiam laikotarpiui laiko ANKSČIAUSIAI pateiktą versiją (vėlesni pataisymai nenaudojami – kaip V3–V5);
  * ketvirčius gauna iš 3 mėn. faktų arba YTD skirtumų (Q2 = 6 mėn. − Q1, Q4 = 12 mėn. − 9 mėn.); išvestinio ketvirčio
    pateikimo data = vėliausia iš naudotų (PIT);
  * TTM: metinis faktas, arba metinis + YTD − praėjusių metų YTD, arba 4 ketvirčių suma.
Šis modulis tik skaito reikšmes, žinomas datai t (pateikta ≤ t ir laikotarpis baigėsi ≤ t), ir skaičiuoja požymius.
Trūkstama reikšmė – None (niekada 0). Ketvirtiniai ir metiniai laikotarpiai nemaišomi: santykiai – tik tos pačios pabaigos.
"""
import datetime as dt

MAX_AGE_DAYS = 200          # naujausias ketvirtis senesnis – požymis nežinomas (ne pasenęs skaičius)
MATCH_DAYS = 20             # „tas pats ketvirtis prieš metus“ – pabaiga ± 20 d. (skirtingi finansiniai metai, 52/53 sav.)
FEATURES = ("q_rev", "q_rev_yoy", "q_rev_yoy_prev", "q_rev_accel_pp", "q_gm", "q_om", "q_nm", "q_gm_chg_pp_yoy", "q_om_chg_pp_yoy",
            "ttm_rev", "ttm_cfo", "ttm_capex", "ttm_fcf", "ttm_fcf_margin", "ttm_sbc", "ttm_sbc_rev", "q_cash", "q_debt_lt",
            "q_debt_lt_chg_yoy", "q_current_ratio", "q_cash_runway_y")
DEFS = {
    "q_rev": ("Naujausio ketvirčio pajamos", "rev[q]"),
    "q_rev_yoy": ("Ketvirčio pajamų metinis augimas", "rev[q] / rev[q − 1 m.] − 1 (bazė > 0)"),
    "q_rev_yoy_prev": ("Ankstesnio ketvirčio metinis augimas", "rev[q−1] / rev[q−1 − 1 m.] − 1"),
    "q_rev_accel_pp": ("Pajamų augimo akceleracija (p. p.)", "(q_rev_yoy − q_rev_yoy_prev) × 100"),
    "q_gm": ("Ketvirčio bendroji marža", "gp[q] / rev[q] (rev > 0)"),
    "q_om": ("Ketvirčio veiklos marža", "opinc[q] / rev[q]"),
    "q_nm": ("Ketvirčio grynoji marža", "ni[q] / rev[q]"),
    "q_gm_chg_pp_yoy": ("Bendrosios maržos pokytis per metus (p. p.)", "(gm[q] − gm[q − 1 m.]) × 100"),
    "q_om_chg_pp_yoy": ("Veiklos maržos pokytis per metus (p. p.)", "(om[q] − om[q − 1 m.]) × 100"),
    "ttm_rev": ("TTM pajamos", "TTM rev"),
    "ttm_cfo": ("TTM pinigų srautai iš veiklos", "TTM cfo"),
    "ttm_capex": ("TTM kapitalo investicijos", "TTM capex"),
    "ttm_fcf": ("TTM laisvasis pinigų srautas", "TTM cfo − TTM capex (ta pati pabaiga)"),
    "ttm_fcf_margin": ("TTM FCF marža", "ttm_fcf / TTM rev (rev > 0, ta pati pabaiga)"),
    "ttm_sbc": ("TTM akcijomis atlyginta", "TTM sbc"),
    "ttm_sbc_rev": ("SBC / pajamos (TTM)", "ttm_sbc / TTM rev"),
    "q_cash": ("Pinigai (ketvirčio pabaiga)", "cash[q]"),
    "q_debt_lt": ("Ilgalaikė skola (ketvirčio pabaiga)", "debt[q] (LongTermDebt / LongTermDebtNoncurrent)"),
    "q_debt_lt_chg_yoy": ("Ilgalaikės skolos pokytis per metus (USD)", "debt[q] − debt[q − 1 m.]"),
    "q_current_ratio": ("Einamojo likvidumo koeficientas", "assets_cur[q] / liab_cur[q]"),
    "q_cash_runway_y": ("Pinigų rezervas metais (tik kai FCF < 0)", "cash / −ttm_fcf"),
}


def _d(x):
    return x if isinstance(x, dt.date) else dt.date.fromisoformat(str(x)[:10])


def _visible(series, t):
    ts = t.isoformat()
    return [x for x in (series or []) if x[2] <= ts and x[0] <= ts]


def latest(series, t, max_age=MAX_AGE_DAYS):
    v = _visible(series, t)
    if not v:
        return None
    best = max(v, key=lambda x: x[0])
    return best if (t - _d(best[0])).days <= max_age else None


def at(series, end, t, tol=MATCH_DAYS):
    """Reikšmė laikotarpiui, kurio pabaiga ≈ end (± tol d.), žinoma datai t."""
    e = _d(end)
    c = [x for x in _visible(series, t) if abs((_d(x[0]) - e).days) <= tol]
    return min(c, key=lambda x: abs((_d(x[0]) - e).days)) if c else None


def _yago(end, years=1):
    e = _d(end)
    try:
        return e.replace(year=e.year - years)
    except ValueError:                      # vasario 29
        return e.replace(year=e.year - years, day=28)


def _ratio(a, b, need_pos=True):
    if a is None or b is None:
        return None
    if b == 0 or (need_pos and b < 0):
        return None
    return a / b


def features(s, t):
    """(požymiai, kilmė). t – data. Kilmė: {požymis: [(eilutė, pabaiga, pateikta, žyma), ...]}."""
    t = _d(t)
    q, ttm, inst = (s or {}).get("q", {}), (s or {}).get("ttm", {}), (s or {}).get("inst", {})
    f = {k: None for k in FEATURES}
    prov = {}
    r0 = latest(q.get("rev"), t)
    if r0:
        e0 = r0[0]
        f["q_rev"], prov["q_rev"] = r0[1], [("rev",) + tuple(r0[i] for i in (0, 2, 3))]
        r1 = at(q.get("rev"), _yago(e0), t)
        if r1 and r1[1] > 0:
            f["q_rev_yoy"] = r0[1] / r1[1] - 1
            prov["q_rev_yoy"] = prov["q_rev"] + [("rev",) + tuple(r1[i] for i in (0, 2, 3))]
        prev_q = [x for x in _visible(q.get("rev"), t) if 60 <= (_d(e0) - _d(x[0])).days <= 120]
        if prev_q:
            p0 = max(prev_q, key=lambda x: x[0])
            p1 = at(q.get("rev"), _yago(p0[0]), t)
            if p1 and p1[1] > 0:
                f["q_rev_yoy_prev"] = p0[1] / p1[1] - 1
        if f["q_rev_yoy"] is not None and f["q_rev_yoy_prev"] is not None:
            f["q_rev_accel_pp"] = (f["q_rev_yoy"] - f["q_rev_yoy_prev"]) * 100
        for key, src in (("q_gm", "gp"), ("q_om", "opinc"), ("q_nm", "ni")):
            x = at(q.get(src), e0, t, tol=5)
            if x and r0[1] > 0:
                f[key] = x[1] / r0[1]
                prov[key] = [(src,) + tuple(x[i] for i in (0, 2, 3))] + prov["q_rev"]
        if r1 and r1[1] > 0:
            for key, src in (("q_gm_chg_pp_yoy", "gp"), ("q_om_chg_pp_yoy", "opinc")):
                a, b = at(q.get(src), e0, t, tol=5), at(q.get(src), r1[0], t, tol=5)
                if a and b and r0[1] > 0:
                    f[key] = (a[1] / r0[1] - b[1] / r1[1]) * 100
    tr = latest(ttm.get("rev"), t)
    if tr:
        f["ttm_rev"] = tr[1]
    for k, src in (("ttm_cfo", "cfo"), ("ttm_capex", "capex"), ("ttm_sbc", "sbc")):
        x = latest(ttm.get(src), t)
        if x:
            f[k], prov[k] = x[1], [(src,) + tuple(x[i] for i in (0, 2, 3))]
    c, k_ = latest(ttm.get("cfo"), t), latest(ttm.get("capex"), t)
    if c and k_ and c[0] == k_[0]:
        f["ttm_fcf"] = c[1] - k_[1]
        prov["ttm_fcf"] = prov["ttm_cfo"] + prov["ttm_capex"]
        rr = at(ttm.get("rev"), c[0], t, tol=5)
        if rr:
            f["ttm_fcf_margin"] = _ratio(f["ttm_fcf"], rr[1])
    sb = latest(ttm.get("sbc"), t)
    if sb:
        rr = at(ttm.get("rev"), sb[0], t, tol=5)
        if rr:
            f["ttm_sbc_rev"] = _ratio(sb[1], rr[1])
    ca = latest(inst.get("cash"), t)
    if ca:
        f["q_cash"] = ca[1]
    dl = latest(inst.get("debt"), t)
    if dl:
        f["q_debt_lt"] = dl[1]
        d1 = at(inst.get("debt"), _yago(dl[0]), t, tol=30)
        if d1:
            f["q_debt_lt_chg_yoy"] = dl[1] - d1[1]
    ac, lc = latest(inst.get("assets_cur"), t), latest(inst.get("liab_cur"), t)
    if ac and lc and ac[0] == lc[0]:
        f["q_current_ratio"] = _ratio(ac[1], lc[1])
    if f["ttm_fcf"] is not None and f["ttm_fcf"] < 0 and f["q_cash"] is not None:
        f["q_cash_runway_y"] = f["q_cash"] / -f["ttm_fcf"]
    return f, prov


def truncate(s, t):
    """Tik iki t pateikti faktai – PIT apsaugai (požymiai turi nesikeisti)."""
    ts = _d(t).isoformat()
    return {grp: {k: [x for x in v if x[2] <= ts] for k, v in (s.get(grp) or {}).items()} for grp in ("q", "ttm", "inst")}


def coverage(frame):
    """{požymis: dalis su reikšme} – kiekvienam požymiui atskirai."""
    n = len(frame)
    return {k: (round(float(frame[k].notna().mean()), 4) if n and k in frame else None) for k in FEATURES}
