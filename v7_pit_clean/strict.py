"""Savininko sprendimas S2 (2026-12-11): griežta trūkstamų reikšmių semantika – PAGRINDINĖ.

Užšaldytose formulėse kai kurios trūkstamos įvestys virsdavo 0 (capex, D&A, trumpalaikės investicijos, skolos dalys,
atsargos). Čia tos pačios formulės perrašomos taip, kad trūkstama įvestis → NaN. Visa kita (ribos, laiko tolerancijos,
`known` / `at_end` semantika, vardiklio sąlygos) – identiška užšaldytam kodui.

Invariantas (testuojamas ir tikrinamas patikroje): griežta reikšmė = užšaldyta reikšmė ARBA NaN. Griežta versija niekada
nesukuria naujos ar kitokios reikšmės – tik pašalina tas, kurios rėmėsi „trūksta → 0“.

Užšaldyta semantika lieka jautrumo variantu `<požymis>__v62sem` (savininko sprendimas S2).
Šaltiniai: `v3/features.py` 136–195, `v4/features_v4.py` 92–124, `v5/features_v5.py` 42–48, `v6/features_v6.py` 169–177.
"""
import datetime as dt

import numpy as np

# modelio požymiai, kurių pagrindinė reikšmė keičiama (13 faktų) + sąveikų įvestis `runway_burn_y` (ne modelio požymis)
FACT_STRICT = ("fcf_margin", "fcf_margin_chg", "burn_to_cash", "quick_ratio", "debt_equity", "no_debt", "debt_due12_to_cash",
               "cash_runway_y", "fcf_conv", "netdebt_ebitda", "ebitda_g", "ebitda_margin_chg", "roic")
AUX_STRICT = ("runway_burn_y",)
INTER_STRICT = ("growth_x_profitable", "burn_x_low_runway")
FSN_STRICT = ("conc_disclosed",)
SUFFIX = "__v62sem"

# kiekvieno griežto požymio būtinos įvestys (registrui ir ataskaitai)
REQUIRED_INPUTS = {
    "fcf_margin": ["cfo", "capex", "rev"],
    "fcf_margin_chg": ["cfo", "capex", "cfo (t−1 m.)", "capex (t−1 m.)", "rev", "rev (t−1 m.)"],
    "burn_to_cash": ["cfo", "capex", "cash", "sti (kai FCF < 0)"],
    "quick_ratio": ["assets_cur", "liab_cur", "inventory"],
    "debt_equity": ["debt", "debt_cur", "st_borrow", "equity"],
    "no_debt": ["debt", "debt_cur", "st_borrow"],
    "debt_due12_to_cash": ["debt_due_12m", "cash", "sti"],
    "cash_runway_y": ["cfo", "capex", "cash", "sti"],
    "fcf_conv": ["cfo", "capex", "opinc", "da"],
    "netdebt_ebitda": ["debt", "debt_cur", "st_borrow", "cash", "sti", "opinc", "da"],
    "ebitda_g": ["opinc", "da", "opinc (t−1 m.)", "da (t−1 m.)"],
    "ebitda_margin_chg": ["opinc", "da", "opinc (t−1 m.)", "da (t−1 m.)", "rev", "rev (t−1 m.)"],
    "roic": ["opinc", "equity", "debt", "debt_cur", "st_borrow", "cash", "sti"],
    "runway_burn_y": ["cfo", "capex", "cash", "sti (tos pačios datos kaip cash)"],
    "growth_x_profitable": ["rev_g", "fcf_margin (griežtas)"],
    "burn_x_low_runway": ["burn_to_cash (griežtas)", "runway_burn_y (griežtas)", "fcf_positive"],
    "conc_disclosed": ["FS&Notes ataskaita ≤ 550 d. (no_data → NaN)"],
}


def _nan(x):
    return np.nan if x is None else float(x)


def strict_fact(s, t):
    """→ {požymis: griežta reikšmė} FACT_STRICT + AUX_STRICT. `s` – jau PIT serijos (C4 sluoksnis)."""
    from v3 import features as FT
    td = dt.date.fromisoformat(str(t)[:10])
    out = {k: np.nan for k in FACT_STRICT}
    out["_runway_sti_ok"] = False
    T, I = s.get("ttm", {}), s.get("inst", {})
    rev = FT.known(T.get("rev"), td)
    if not rev:
        return out
    re = rev[0]
    r1 = FT.at_end(T.get("rev"), FT._yago(re), td)
    # FCF (capex privalomas)
    cfo, capex = FT.at_end(T.get("cfo"), re, td, 5), FT.at_end(T.get("capex"), re, td, 5)
    cfo1, capex1 = FT.at_end(T.get("cfo"), FT._yago(re), td), FT.at_end(T.get("capex"), FT._yago(re), td)
    fcf = (cfo - capex) if cfo is not None and capex is not None else None
    fcf1 = (cfo1 - capex1) if cfo1 is not None and capex1 is not None else None
    # EBITDA (D&A privalomas)
    op, da = FT.at_end(T.get("opinc"), re, td, 5), FT.at_end(T.get("da"), re, td, 5)
    op1, da1 = FT.at_end(T.get("opinc"), FT._yago(re), td), FT.at_end(T.get("da"), FT._yago(re), td)
    ebitda = (op + da) if op is not None and da is not None else None
    ebitda1 = (op1 + da1) if op1 is not None and da1 is not None else None
    # grynieji (trumpalaikės investicijos privalomos) ir skola (visos trys dalys privalomos)
    cash, sti = FT.known(I.get("cash"), td), FT.known(I.get("sti"), td)
    cash_v = (cash[1] + sti[1]) if cash and sti else None
    parts = [FT.known(I.get(k), td) for k in ("debt", "debt_cur", "st_borrow")]
    debt_v = sum(x[1] for x in parts) if all(parts) else None
    eq = FT.known(I.get("equity"), td)

    # V3 features_fin
    burn = -fcf if fcf is not None and fcf < 0 else None
    if cash_v is not None and (burn or fcf is not None):
        out["cash_runway_y"] = min(10.0, cash_v / burn) if burn else (10.0 if fcf is not None and fcf >= 0 else np.nan)
    if ebitda and ebitda > 0:
        if debt_v is not None and cash_v is not None:
            out["netdebt_ebitda"] = _nan(FT._div(debt_v - cash_v, ebitda))
        out["fcf_conv"] = _nan(FT._div(fcf, ebitda))
    if ebitda is not None and ebitda1 and ebitda1 > 0:
        out["ebitda_g"] = ebitda / ebitda1 - 1
    if ebitda is not None and ebitda1 is not None and rev[1] > 0 and r1 and r1 > 0:
        out["ebitda_margin_chg"] = ebitda / rev[1] - ebitda1 / r1
    nopat = op * (1 - 0.21) if op is not None else None
    ic = (eq[1] + debt_v - cash_v) if eq and debt_v is not None and cash_v is not None else None
    if nopat is not None and ic and ic > 0:
        out["roic"] = nopat / ic
    # V4 extra
    if fcf is not None and rev[1] > 0:
        out["fcf_margin"] = fcf / rev[1]
    if fcf is not None and fcf1 is not None and rev[1] > 0 and r1 and r1 > 0:
        out["fcf_margin_chg"] = fcf / rev[1] - fcf1 / r1
    ac, lc, inv = FT.known(I.get("assets_cur"), td), FT.known(I.get("liab_cur"), td), FT.known(I.get("inventory"), td)
    if ac and lc and inv and lc[1] > 0:
        out["quick_ratio"] = (ac[1] - inv[1]) / lc[1]
    if eq and eq[1] > 0 and debt_v is not None:
        out["debt_equity"] = debt_v / eq[1]
    if fcf is not None:
        if fcf < 0:
            if cash_v is not None:
                out["burn_to_cash"] = min(10.0, -fcf / cash_v) if cash_v > 0 else 10.0   # grynieji ≤ 0 → 10 (riba, ne imputacija)
        else:
            out["burn_to_cash"] = 0.0                                                    # deginimo nėra (apibrėžta)
    # V5 extra5
    if debt_v is not None:
        out["no_debt"] = float(debt_v <= 0)
    due = FT.known(I.get("debt_due_12m"), td, 500)
    if due and cash_v is not None:
        out["debt_due12_to_cash"] = min(50.0, due[1] / cash_v) if cash_v > 0 else 50.0   # riba, ne imputacija
    # V6 fund_features `runway_burn_y`: užšaldyta reikšmė paliekama tik jei trump. investicijos tos pačios datos kaip grynieji
    # (užšaldyta – kitaip 0). Pati reikšmė imama iš užšaldyto kodo (`apply_fact`), nes V6 FCF langas savas.
    c6, s6 = FT.known(I.get("cash"), td, 200), FT.known(I.get("sti"), td, 200)
    out["_runway_sti_ok"] = bool(c6 and s6 and s6[0] == c6[0])
    return out


def apply_fact(res, s, t):
    """Pagrindinė reikšmė ← griežta; užšaldyta → `__v62sem`. Keičia `res` vietoje ir grąžina jį."""
    st = strict_fact(s, t)
    for k in FACT_STRICT + AUX_STRICT:
        v = res.get(k)
        res[k + SUFFIX] = np.nan if v is None else v
        if k == "runway_burn_y":
            res[k] = res[k + SUFFIX] if st.get("_runway_sti_ok") else np.nan
        else:
            res[k] = st[k]
    return res


def apply_interactions(df, interactions_fn):
    """Sąveikos iš griežtų stulpelių (pagrindinės) ir iš `__v62sem` stulpelių (jautrumo)."""
    main = interactions_fn(df)
    alt = df.copy()
    for k in FACT_STRICT + AUX_STRICT:
        if k + SUFFIX in alt:
            alt[k] = alt[k + SUFFIX]
    sens = interactions_fn(alt)
    for k in INTER_STRICT:
        main[k + SUFFIX] = sens[k]
    return main
