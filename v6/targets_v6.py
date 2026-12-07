"""V6.3 tikslai (tyrimo etiketės, ne prognozės ir ne rekomendacijos). Specifikacija: INVESTAI_V6_TARGET_SPECIFICATION.md.

Savininko patvirtinta 2026-12-06 / 2026-12-07: ribos ROIC ≥ 8 %, akcijų prieaugis ≤ 5 % KIEKVIENAIS metais, Hidden Gems maržos
blogėjimas ≤ 5 p. p., kokybės blogėjimas > 10 p. p. BET KURIUO metiniu tašku (t+12, t+24, t+36). Ribos – konstantos šiame faile.

Bendros taisyklės:
  * bazė – naujausias TTM pajamų laikotarpis, žinomas datai t (`rev_end` ≤ t, pateiktas ≤ t);
  * ateities metiniai taškai e_k = rev_end + k metų (± 25 d.), TIK faktai, pateikti ≤ t + horizontas + 120 d. (anksčiausia versija);
  * ateities taškai turi baigtis PO t; jei e1 = bazė + 1 m. ≤ t (pasenusi bazė) → `base_stale` (V5 tokius naudojo);
  * etiketė tik būsenai `complete`; kitaip NaN ir būsena; trūksta → NaN (niekada 0; V5 quality_next pildė trūkstamą capex 0 – V6 ne);
  * trireikšmė logika: IR = 0, jei bent viena sąlyga klaidinga; 1, jei visos teisingos; kitaip nežinoma (data_missing);
  * bankai ir draudikai (įskaitant SIC 6324) – `excluded_financial` (A ir B);
  * A: bazinės TTM pajamos ≤ 5 mln. $ → `base_too_small`;
  * B 36/60 mėn. ir blogėjimas: PIT kapitalizacija ≥ 300 mln. $ (D4); įmonėms be kainų kapitalizacija nežinoma (D4: public float
    nenaudojamas) → `size_unknown`.
Jautrumo scenarijus (ne pagrindinis): išėjimas lange dėl bankroto → teigiamiems tikslams 0, rizikos tikslui 1; įsigijimas – nežinoma.
"""
import datetime as dt

import numpy as np

from . import formulas as F

BASE_MIN_REV = 5e6
QV_MCAP_MIN = 300e6
ROIC_MIN = 0.08
SHARE_GROWTH_MAX = 0.05
HG_MARGIN_TOL = 0.05
QV_DETERIORATION = 0.10
FILING_LAG_DAYS = 120
END_TOL_DAYS = 25
FIN_EXCLUDED = {"bank", "insurer"}

TARGETS = {
    # id: (šeima, horizontas mėn., tipas, visata)
    "hg_biz_g12_v1": ("A", 12, "good", "all"),
    "hg_biz_g36_v1": ("A", 36, "good", "all"),
    "hg_biz_g60_v1": ("A", 60, "good", "all"),
    "qv_q12_v1": ("B", 12, "good", "all"),
    "qv_q36_v1": ("B", 36, "good", "qv_size"),
    "qv_q60_v1": ("B", 60, "good", "qv_size"),
    "qv_deterioration36_v1": ("B", 36, "risk", "qv_size"),
}
NOT_COMPUTED = {"hg_biz_ps_g36_v1": "nėra savininko V6.3 sąraše (specifikacijoje – aprašomasis antrinis)"}


def _d(x):
    return x if isinstance(x, dt.date) else dt.date.fromisoformat(str(x)[:10])


def add_years(d, k):
    d = _d(d)
    try:
        return d.replace(year=d.year + k)
    except ValueError:
        return d.replace(year=d.year + k, day=28)


def add_months(d, m):
    d = _d(d)
    y, mo = divmod(d.month - 1 + m, 12)
    import calendar
    return dt.date(d.year + y, mo + 1, min(d.day, calendar.monthrange(d.year + y, mo + 1)[1]))


def filed_by(t, months):
    return add_months(t, months) + dt.timedelta(days=FILING_LAG_DAYS)


def find(series, end, filed_limit, tol=END_TOL_DAYS, after=None):
    """Įrašas (pabaiga, reikšmė, pateikta, žyma) su pabaiga ≈ end ir pateikta ≤ filed_limit; artimiausia pabaiga, anksčiausia versija.
    after – ateities taškams: tik laikotarpiai, pasibaigę PO šios datos (t)."""
    if not series:
        return None
    e, fl = _d(end), _d(filed_limit).isoformat()
    a = _d(after).isoformat() if after is not None else None
    c = [x for x in series if x[2] <= fl and abs((_d(x[0]) - e).days) <= tol and (a is None or x[0] > a)]
    return min(c, key=lambda x: (abs((_d(x[0]) - e).days), x[2])) if c else None


def base(s, t):
    """Bazinis TTM pajamų įrašas, žinomas datai t (pabaiga ≤ t, pateikta ≤ t; naujausia pabaiga, ≤ 500 d. senumo)."""
    ts = _d(t).isoformat()
    c = [x for x in (s.get("ttm", {}).get("rev") or []) if x[0] <= ts and x[2] <= ts]
    if not c:
        return None
    end = max(x[0] for x in c)
    if (_d(t) - _d(end)).days > 500:
        return None
    return min((x for x in c if x[0] == end), key=lambda x: x[2])


def AND(*xs):
    if any(x is False for x in xs):
        return False
    if all(x is True for x in xs):
        return True
    return None


def OR(*xs):
    if any(x is True for x in xs):
        return True
    if all(x is False for x in xs):
        return False
    return None


def _cmp(v, fn):
    return None if v is None else bool(fn(v))


def _shares_after(series, end, limit, max_days=150):
    """Akcijų skaičius (dei, viršelio data) – pirmas stebėjimas (end, end + max_days], pateiktas ≤ limit."""
    if not series:
        return None
    e, fl = _d(end), _d(limit).isoformat()
    c = [x for x in series if x[2] <= fl and 0 < (_d(x[0]) - e).days <= max_days]
    return min(c, key=lambda x: (x[0], x[2])) if c else None


def split_factor(px, d1, d2):
    """Skaidymų koeficientas mėnesiams (d1, d2]; None, jei kainų nėra."""
    if px is None or "split" not in px:
        return None
    import pandas as pd
    s = px["split"][(px.index > pd.Timestamp(d1)) & (px.index <= pd.Timestamp(d2))]
    f = 1.0
    for v in s:
        if v > 0:
            f *= v
    return f


def compute(s, t, months_ids, today, ctx):
    """Visi tikslai vienai (įmonė, t) eilutei. ctx: fin_class, sic, priced, mcap, px, exit (bool, tipas) pagal horizontą.
    → {id: {"label", "status", "prov"}}."""
    t = _d(t)
    out = {}
    for tid in months_ids:
        fam, m, kind, uni = TARGETS[tid]
        out[tid] = _one(s, t, tid, fam, m, kind, uni, today, ctx)
    return out


def _state_missing(t, m, today, ctx):
    ex, typ = ctx.get("exit", {}).get(m, (False, None))
    if filed_by(t, m) > _d(today):
        return "incomplete_window", typ
    if ex:
        return "exit_in_window", typ
    return "data_missing", typ


def _one(s, t, tid, fam, m, kind, uni, today, ctx):
    r = {"label": np.nan, "status": None, "prov": {}, "exit_type": None, "scen_bankrupt": np.nan}
    if ctx.get("fin_class") in FIN_EXCLUDED or str(ctx.get("sic") or "") == "6324":
        r["status"] = "excluded_financial"
        return r
    if uni == "qv_size":
        if not ctx.get("priced"):
            r["status"] = "size_unknown"
            return r
        mc = ctx.get("mcap")
        if mc is None or mc != mc:
            r["status"] = "size_unknown"
            return r
        if mc < QV_MCAP_MIN:
            r["status"] = "below_size_threshold"
            return r
    if filed_by(t, m) > _d(today):                       # langas nepasibaigęs – jokių ateities duomenų neskaitome
        r["status"] = "incomplete_window"
        return r
    if not s:
        r["status"] = "data_missing"
        return r
    b = base(s, t)
    if b is None or b[1] is None:
        r["status"] = "data_missing_base"
        return r
    if fam == "A" and b[1] <= BASE_MIN_REV:
        r["status"] = "base_too_small"
        return r
    if tid not in ("hg_biz_g36_v1", "hg_biz_g60_v1") and add_years(b[0], 1) <= t:
        # bazė pasenusi: pirmasis metinis taškas e1 = bazė + 1 m. ≤ t – tai ne ateities duomenys (V5 juos naudojo)
        r["status"] = "base_stale"
        r["prov"] = {"base_rev": list(b)}
        return r
    T, I = s.get("ttm", {}), s.get("inst", {})
    lim = filed_by(t, m)
    n = m // 12
    ends = [add_years(b[0], k) for k in range(0, n + 1)]
    prov = {"base_rev": list(b), "filed_limit": lim.isoformat()}

    def dur(key, k):
        if k == 0:
            x = find(T.get(key), ends[0], t, 0) if key != "rev" else b
        else:
            x = find(T.get(key), ends[k], lim, after=t)
        if x is not None:
            prov[f"{key}_{k}"] = list(x)
        return None if x is None else x[1]

    def bal(key, k):
        x = find(I.get(key), ends[k], t if k == 0 else lim, 5 if k == 0 else END_TOL_DAYS, after=None if k == 0 else t)
        if x is not None:
            prov[f"{key}_{k}"] = list(x)
        return None if x is None else x[1]

    res = None
    if tid in ("hg_biz_g12_v1", "hg_biz_g36_v1", "hg_biz_g60_v1"):
        rev0, revn = b[1], dur("rev", n)
        ratio = revn / rev0 if revn is not None else None
        prov["ratio"] = ratio
        mult = {1: 1.25, 3: 1.75, 5: 2.5}[n]
        g = _cmp(ratio, lambda x: x >= mult)
        if n == 1:
            res = g
        elif n == 3:
            m0 = F.operating_margin(dur("opinc", 0), rev0)
            mn = F.operating_margin(dur("opinc", 3), revn) if revn is not None else None
            prov["margin_0"], prov["margin_3"] = m0, mn
            res = AND(g, None if (m0 is None or mn is None) else mn >= m0 - HG_MARGIN_TOL)
        else:
            res = AND(g, _cmp(dur("opinc", 5), lambda x: x > 0))
    elif tid == "qv_q12_v1":
        op, cfo, capex = dur("opinc", 1), dur("cfo", 1), dur("capex", 1)
        res = AND(_cmp(op, lambda x: x > 0), _cmp(F.fcf(cfo, capex), lambda x: x > 0))
    elif tid in ("qv_q36_v1", "qv_q60_v1"):
        conds, roics = [], []
        for k in range(1, n + 1):
            op, cfo, capex = dur("opinc", k), dur("cfo", k), dur("capex", k)
            conds += [_cmp(op, lambda x: x > 0), _cmp(F.fcf(cfo, capex), lambda x: x > 0)]
            cur = tuple(bal(x, k) for x in ("equity", "debt", "debt_cur", "cash"))
            prv = tuple(bal(x, k - 1) for x in ("equity", "debt", "debt_cur", "cash"))
            roics.append(F.roic_proxy(op, cur, prv))
        prov["roic"] = roics
        avg_roic = float(np.mean(roics)) if all(x is not None for x in roics) else None
        prov["roic_avg"] = avg_roic
        conds.append(_cmp(avg_roic, lambda x: x >= ROIC_MIN))
        # akcijų prieaugis kiekvienais metais ≤ 5 % (dei viršelio skaičius po metų pabaigos; pakoreguota skaidymams pagal kainų duomenis)
        sh = [_shares_after(I.get("shares"), ends[k], t if k == 0 else lim) for k in range(0, n + 1)]
        if sh[0] is not None and sh[0][0] > t.isoformat():
            sh[0] = None                                   # bazinis akcijų skaičius turi būti žinomas datai t
        growth = []
        for k in range(1, n + 1):
            if sh[k] is None or sh[k - 1] is None or sh[k - 1][1] <= 0:
                growth.append(None)
                continue
            f = split_factor(ctx.get("px"), sh[k - 1][0], sh[k][0])
            growth.append(None if f is None or f <= 0 else sh[k][1] / (sh[k - 1][1] * f) - 1)
        prov["shares"] = [list(x) if x else None for x in sh]
        prov["share_growth"] = growth
        conds += [_cmp(x, lambda v: v <= SHARE_GROWTH_MAX) for x in growth]
        res = AND(*conds)
    elif tid == "qv_deterioration36_v1":
        rev0 = b[1]
        m0 = F.operating_margin(dur("opinc", 0), rev0)
        prov["margin_0"] = m0
        hits = []
        for k in range(1, 4):
            op, rv = dur("opinc", k), dur("rev", k)
            mk = F.operating_margin(op, rv)
            prov[f"margin_{k}"] = mk
            hits.append(OR(_cmp(op, lambda x: x < 0), None if (m0 is None or mk is None) else mk < m0 - QV_DETERIORATION))
        res = OR(*hits)
    r["prov"] = prov
    if res is None:
        st, typ = _state_missing(t, m, today, ctx)
        r["status"], r["exit_type"] = st, typ
        if st == "exit_in_window" and typ == "bankrupt":
            r["scen_bankrupt"] = 1.0 if kind == "risk" else 0.0
        return r
    r["status"] = "complete"
    r["label"] = float(res)
    r["scen_bankrupt"] = r["label"]
    return r


def used_periods_after_t(prov, t):
    """Visi ateities įrašai (raktai *_k, k ≥ 1) turi pabaigą > t; bazė (k = 0) – ≤ t ir pateikta ≤ t."""
    t = _d(t).isoformat()
    bad = []
    for k, v in prov.items():
        if not isinstance(v, list) or len(v) != 4 or not isinstance(v[0], str):
            continue
        idx = k.rsplit("_", 1)[-1]
        if k == "base_rev" or idx == "0":
            if v[0] > t or v[2] > t:
                bad.append(k)
        elif idx.isdigit() and v[0] <= t:
            bad.append(k)
    return bad


def availability_date(prov):
    """Vėliausia naudoto fakto pateikimo data – kada etiketė tapo žinoma."""
    ds = [v[2] for v in prov.values() if isinstance(v, list) and len(v) == 4 and isinstance(v[2], str)]
    for v in (prov.get("shares") or []):
        if v:
            ds.append(v[2])
    return max(ds) if ds else None
