"""S2 VARIANTAS B (savininko pasirinkta PAGRINDINĖ semantika, 2026-12-11) šešiems sudėtiniams požymiams:
`roic`, `netdebt_ebitda`, `debt_equity`, `no_debt`, `debt_due12_to_cash`, `cash_runway_y`.

Trys semantikos versijos (atskiriamos kode, registre ir dokumentacijoje):
  * B (pagrindinė)  – `<požymis>`;
  * A (griežta, jautrumo) – `<požymis>__strictA` (= `strict.py` rezultatas, nepakeistas);
  * V6.2 (jautrumo) – `<požymis>__v62sem`.
Kiti požymiai (capex, D&A, atsargos ir kt.) – NEKEIČIAMI (lieka griežti A).

Taisyklės (savininko 1–5):
  1. Privalomi komponentai turi būti žinomi t metu (užšaldyta `known()`: `filed ≤ t`, `end ≤ t`, ≤ 500 d.). Trūksta → NaN.
  2. Neprivalomas komponentas = 0 TIK jei: įmonė iki t niekada nepateikė nė vieno registruoto ar patvirtinto alternatyvaus
     konceptų fakto (bet kuris vienetas, bet kuris galiojimas, `filed ≤ t` ir `end ≤ t`); yra balanso inkaras t metu (įrodymas, kad
     šaltinis to laikotarpio balansą turi); skolai, kai VISOS trys dalys būtų nulinės – iki t nėra jokio nenulinio skolos įrodymo
     (palūkanų sąnaudos, skolos išleidimas / grąžinimas ir kt.).
  3. Anksčiau pateiktas, bet dabar nežinomas → NaN (`reported_le_t_not_current`).
  4. Neaišku (alternatyvus konceptas, kitas vienetas, negaliojantis / nepatvirtintas faktas, skolos įrodymas kitur, nėra inkaro) → NaN.
  5. Aiškiai pateiktas 0 → 0 (`explicit_zero`), atskirai nuo išvesto 0 (`never_reported_zero`).
Būsenos: explicit_zero, never_reported_zero, missing_unknown, reported_value (not_applicable – nė viena iš šešių formulių jo nenumato,
todėl neišvedamas).

PIT: įrodymų rinkinys sudaromas tik iš faktų su `filed ≤ t` ir `end ≤ t`; faktai be datos neįskaitomi (negalima nustatyti, ar jie
žinomi t metu). Dvi nepriklausomos įrodymų realizacijos: `evidence_a` (gryna Python) ir `evidence_b` (pandas) – lyginamos patikroje.
"""
import bisect
import datetime as dt
import json
import math

import numpy as np

FEATURES = ("roic", "netdebt_ebitda", "debt_equity", "no_debt", "debt_due12_to_cash", "cash_runway_y")
STRICT_A = "__strictA"
V62 = "__v62sem"
STATUSES = ("reported_value", "explicit_zero", "never_reported_zero", "missing_unknown", "not_applicable")
MONEY_UNIT = "USD"

# Neprivalomi komponentai: registruoti konceptai (= užšaldyti `v3.xbrl.INSTANT`) ir patvirtinti alternatyvūs konceptai (bet kokia
# jų žyma iki t – įrodymas, kad elementas pateiktas kitaip, todėl 0 neišvedamas).
OPTIONAL = {
    "sti": {"registered": ["ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent"],
            "alternatives": ["AvailableForSaleSecuritiesCurrent", "HeldToMaturitySecuritiesCurrent", "TradingSecuritiesCurrent",
                             "MarketableSecurities", "OtherShortTermInvestments", "CertificatesOfDepositAtCarryingValue",
                             "AvailableForSaleSecuritiesDebtSecurities", "ShortTermInvestmentsFairValueDisclosure"]},
    "debt": {"registered": ["LongTermDebt", "LongTermDebtNoncurrent"],
             "alternatives": ["LongTermNotesPayable", "NotesPayable", "SeniorNotes", "ConvertibleNotesPayable", "ConvertibleDebtNoncurrent",
                              "ConvertibleLongTermNotesPayable", "SecuredDebt", "UnsecuredDebt", "LongTermLoansPayable", "LoansPayable",
                              "OtherLongTermDebtNoncurrent", "OtherLongTermDebt", "LongTermDebtAndCapitalLeaseObligations",
                              "LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities", "DebtLongtermAndShorttermCombinedAmount",
                              "LongTermLineOfCredit", "SubordinatedDebt", "NotesPayableRelatedPartiesClassifiedNoncurrent",
                              "LongTermDebtFairValue"]},
    "debt_cur": {"registered": ["LongTermDebtCurrent", "DebtCurrent"],
                 "alternatives": ["LongTermDebtAndCapitalLeaseObligationsCurrent", "ConvertibleNotesPayableCurrent", "NotesPayableCurrent",
                                  "LoansPayableCurrent", "OtherLongTermDebtCurrent", "SecuredDebtCurrent", "UnsecuredDebtCurrent",
                                  "ConvertibleDebtCurrent", "NotesPayableRelatedPartiesClassifiedCurrent"]},
    "st_borrow": {"registered": ["ShortTermBorrowings"],
                  "alternatives": ["CommercialPaper", "LinesOfCreditCurrent", "LineOfCredit", "ShortTermBankLoansAndNotesPayable",
                                   "BankOverdrafts", "ShortTermNonBankLoansAndNotesPayable", "OtherShortTermBorrowings",
                                   "ShortTermDebtWeightedAverageInterestRate"]},
}
DEBT_PARTS = ("debt", "debt_cur", "st_borrow")
# skolos egzistavimo įrodymai (tik NENULINĖS reikšmės; taikoma tik kai visos trys skolos dalys būtų išvestos kaip 0)
DEBT_EVIDENCE = ["InterestExpense", "InterestExpenseDebt", "InterestExpenseNonoperating", "InterestPaid", "InterestPaidNet",
                 "ProceedsFromIssuanceOfLongTermDebt", "RepaymentsOfLongTermDebt", "ProceedsFromIssuanceOfDebt", "RepaymentsOfDebt",
                 "ProceedsFromShortTermDebt", "RepaymentsOfShortTermDebt", "ProceedsFromLinesOfCredit", "RepaymentsOfLinesOfCredit",
                 "ProceedsFromConvertibleDebt", "DebtInstrumentFaceAmount", "LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths",
                 "ProceedsFromRepaymentsOfShortTermDebt", "ProceedsFromRepaymentsOfDebt"]
RELEVANT = sorted({c for v in OPTIONAL.values() for c in v["registered"] + v["alternatives"]} | set(DEBT_EVIDENCE))

# kiekvieno požymio komponentai (registrui ir ataskaitai)
RULES = {
    "cash_runway_y": {"mandatory": ["cfo", "capex (griežtas, nekeistas)", "cash"], "optional": ["sti"],
                      "formula": "FCF < 0: min(10, (cash + sti) / −FCF); FCF ≥ 0: 10 (užšaldyta)"},
    "netdebt_ebitda": {"mandatory": ["opinc", "da (griežtas, nekeistas)", "cash", "EBITDA > 0"], "optional": ["debt", "debt_cur", "st_borrow", "sti"],
                       "formula": "(debt + debt_cur + st_borrow − cash − sti) / EBITDA (užšaldyta `_div`)"},
    "roic": {"mandatory": ["opinc", "equity", "cash", "investuotas kapitalas > 0"], "optional": ["debt", "debt_cur", "st_borrow", "sti"],
             "formula": "opinc × 0,79 / (equity + debt + debt_cur + st_borrow − cash − sti)"},
    "debt_equity": {"mandatory": ["equity > 0"], "optional": ["debt", "debt_cur", "st_borrow"],
                    "formula": "(debt + debt_cur + st_borrow) / equity"},
    "no_debt": {"mandatory": ["balanso inkaras (cash, equity arba assets žinomi t metu)"], "optional": ["debt", "debt_cur", "st_borrow"],
                "formula": "1, jei debt + debt_cur + st_borrow ≤ 0, kitaip 0"},
    "debt_due12_to_cash": {"mandatory": ["debt_due_12m", "cash"], "optional": ["sti"],
                           "formula": "cash + sti > 0: min(50, due / (cash + sti)); ≤ 0: 50 (užšaldyta riba)"},
}


# ---------------------------------------------------------------- įrodymai (du nepriklausomi keliai)
def _d(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except Exception:
        return None


def _valid(f):
    if not f.get("accn") or not f.get("form"):
        return False
    e, s = _d(f.get("end")), f.get("start")
    if e is None or (s is not None and (_d(s) is None or _d(s) > e)):
        return False
    return True


def evidence_a(cf, t, cache=None):
    """Kelias A (gryna Python). → {"n_facts_le_t": n, "concepts": {konceptas: [usd_galiojantys, kitas_vienetas, negaliojantys, nenuliniai]}}."""
    td = _d(t)
    key = id(cf)
    if cache is not None and cache.get("key") == key:
        known_dates = cache["dates"]
    else:
        known_dates = []
        for tax in cf.get("facts", {}).values():
            for c in tax.values():
                for fs in c.get("units", {}).values():
                    for f in fs:
                        fd, ed = _d(f.get("filed")), _d(f.get("end"))
                        if fd and ed:
                            known_dates.append(max(fd, ed))
        known_dates.sort()
        if cache is not None:
            cache.update({"key": key, "dates": known_dates})
    n = bisect.bisect_right(known_dates, td)
    out = {}
    g = cf.get("facts", {}).get("us-gaap", {})
    for c in RELEVANT:
        if c not in g:
            continue
        cnt = [0, 0, 0, 0]
        for u, fs in g[c].get("units", {}).items():
            for f in fs:
                fd, ed = _d(f.get("filed")), _d(f.get("end"))
                if not fd or not ed or fd > td or ed > td:
                    continue
                if u != MONEY_UNIT:
                    cnt[1] += 1
                elif _valid(f):
                    cnt[0] += 1
                else:
                    cnt[2] += 1
                v = f.get("val")
                if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and v != 0:
                    cnt[3] += 1
        if any(cnt):
            out[c] = cnt
    return {"n_facts_le_t": n, "concepts": out}


def _frame_b(cf):
    import pandas as pd
    rows = []
    for tax, tv in cf.get("facts", {}).items():
        for c, cv in tv.items():
            for u, fs in cv.get("units", {}).items():
                for f in fs:
                    rows.append((tax, c, u, f.get("filed"), f.get("end"), f.get("start"), f.get("accn"), f.get("form"), f.get("val")))
    F = pd.DataFrame(rows, columns=["tax", "concept", "unit", "filed", "end", "start", "accn", "form", "val"])
    F["filed_d"] = pd.to_datetime(F["filed"].astype(str).str[:10], errors="coerce", format="%Y-%m-%d")
    F["end_d"] = pd.to_datetime(F["end"].astype(str).str[:10], errors="coerce", format="%Y-%m-%d")
    st = pd.to_datetime(F["start"].astype(str).str[:10], errors="coerce", format="%Y-%m-%d")
    bad_start = F["start"].notna() & (st.isna() | (st > F["end_d"]))
    F["valid"] = F["accn"].fillna("").astype(str).ne("") & F["form"].fillna("").astype(str).ne("") & F["end_d"].notna() & ~bad_start
    F["known_d"] = F[["filed_d", "end_d"]].max(axis=1).where(F.filed_d.notna() & F.end_d.notna())
    num = F["val"].map(lambda v: isinstance(v, (int, float)) and not isinstance(v, bool))
    F["nonzero"] = num & pd.to_numeric(F["val"].where(num), errors="coerce").fillna(0).ne(0)
    return F


def evidence_b(cf, t, cache=None):
    """Kelias B (pandas, vektorizuota). Tas pats rezultatas kaip `evidence_a`."""
    import pandas as pd
    key = id(cf)
    if cache is not None and cache.get("key") == key:
        F, kd = cache["F"], cache["kd"]
    else:
        F = _frame_b(cf)
        kd = np.sort(F["known_d"].dropna().values.astype("datetime64[D]"))
        if cache is not None:
            cache.update({"key": key, "F": F, "kd": kd})
    tt = pd.Timestamp(str(t)[:10])
    n = int(np.searchsorted(kd, np.datetime64(tt.date(), "D"), side="right"))
    R = F[(F.tax == "us-gaap") & F.concept.isin(RELEVANT) & F.filed_d.notna() & F.end_d.notna() & (F.filed_d <= tt) & (F.end_d <= tt)]
    out = {}
    for c, G in R.groupby("concept", sort=True):
        usd = G.unit == MONEY_UNIT
        cnt = [int((usd & G.valid).sum()), int((~usd).sum()), int((usd & ~G.valid).sum()), int(G.nonzero.sum())]
        if any(cnt):
            out[c] = cnt
    return {"n_facts_le_t": n, "concepts": out}


# ---------------------------------------------------------------- komponentų būsenos
def component(key, I, td, ev, anchor):
    """→ (būsena, priežastis, reikšmė|None). `I` – PIT momentinės serijos (C4 sluoksnis)."""
    from v3 import features as FT
    k = FT.known(I.get(key), td)
    if k:
        return ("explicit_zero", "reported_zero_le_t", 0.0) if k[1] == 0 else ("reported_value", "reported_le_t", float(k[1]))
    C = ev["concepts"]
    reg, alt = OPTIONAL[key]["registered"], OPTIONAL[key]["alternatives"]
    if any(C.get(c, [0])[0] for c in reg):
        return "missing_unknown", "reported_le_t_not_current", None           # 3 taisyklė
    if any(C.get(c, [0, 0])[1] for c in reg):
        return "missing_unknown", "unit_mismatch", None                        # 4 taisyklė
    if any(C.get(c, [0, 0, 0])[2] for c in reg):
        return "missing_unknown", "invalid_or_unverified_fact", None
    if any(sum(C.get(c, [0, 0, 0])[:3]) for c in alt):
        return "missing_unknown", "alternative_concept_reported", None
    if not anchor or ev["n_facts_le_t"] <= 0:
        return "missing_unknown", "no_balance_sheet_anchor", None              # nepilnas šaltinis
    return "never_reported_zero", "no_fact_le_t", 0.0                          # 2 taisyklė


def _anchor(I, td):
    from v3 import features as FT
    for k in ("cash", "equity", "assets"):
        v = FT.known(I.get(k), td)
        if v:
            return f"{k}@{v[0]}"
    return None


def compute(s, t, ev):
    """→ (reikšmės {požymis: B}, būsenos {stulpelis: tekstas}). `s` – PIT serijos, `ev` – įrodymai iki t."""
    from v3 import features as FT
    td = dt.date.fromisoformat(str(t)[:10])
    T, I = s.get("ttm", {}), s.get("inst", {})
    vals = {f: np.nan for f in FEATURES}
    st = {f"__b_status_{f}": "nan_no_revenue" for f in FEATURES}
    rev = FT.known(T.get("rev"), td)
    anchor = _anchor(I, td)
    comps = {k: component(k, I, td, ev, anchor) for k in ("sti",) + DEBT_PARTS}
    # skolos grupės apsauga: jei VISOS trys dalys būtų išvestos kaip 0, reikia, kad iki t nebūtų nenulinio skolos įrodymo
    debt_ev = sorted(c for c in DEBT_EVIDENCE if ev["concepts"].get(c, [0, 0, 0, 0])[3])
    if all(comps[k][0] == "never_reported_zero" for k in DEBT_PARTS) and debt_ev:
        comps.update({k: ("missing_unknown", "debt_evidence_elsewhere", None) for k in DEBT_PARTS})
    for k, (a, r, _) in comps.items():
        st[f"__b_comp_{k}"] = a
        st[f"__b_reason_{k}"] = r
    inferred = [k for k, v in comps.items() if v[0] == "never_reported_zero"]
    st["__b_evidence"] = json.dumps({"anchor": anchor, "n_facts_le_t": ev["n_facts_le_t"], "inferred_zero": inferred,
                                     "concepts_checked": {k: len(OPTIONAL[k]["registered"]) + len(OPTIONAL[k]["alternatives"]) for k in inferred},
                                     "debt_evidence_checked": len(DEBT_EVIDENCE) if all(k in inferred for k in DEBT_PARTS) else 0,
                                     "debt_evidence_nonzero": debt_ev}, sort_keys=True) if inferred else ""

    def opt(keys):
        bad = [k for k in keys if comps[k][2] is None]
        return (None, bad) if bad else (sum(comps[k][2] for k in keys), [])

    cash = FT.known(I.get("cash"), td)
    eq = FT.known(I.get("equity"), td)
    sti_v, sti_bad = opt(["sti"])
    cash_v = (cash[1] + sti_v) if cash and sti_v is not None else None
    debt_v, debt_bad = opt(list(DEBT_PARTS))

    def setv(f, v, why):
        vals[f] = np.nan if v is None else float(v)
        st[f"__b_status_{f}"] = "value" if v is not None else why

    def why_cash():
        return "nan_mandatory_missing:cash" if not cash else ("nan_optional_unknown:" + ",".join(sti_bad))

    # no_debt – nereikia pajamų
    if debt_v is not None:
        setv("no_debt", float(debt_v <= 0), None)
    else:
        setv("no_debt", None, "nan_optional_unknown:" + ",".join(debt_bad))
    if eq and eq[1] > 0:
        setv("debt_equity", debt_v / eq[1] if debt_v is not None else None, "nan_optional_unknown:" + ",".join(debt_bad))
    else:
        setv("debt_equity", None, "nan_mandatory_missing:equity" if not eq else "nan_formula:equity<=0")
    due = FT.known(I.get("debt_due_12m"), td, 500)
    if not due:
        setv("debt_due12_to_cash", None, "nan_mandatory_missing:debt_due_12m")
    elif cash_v is None:
        setv("debt_due12_to_cash", None, why_cash())
    else:
        setv("debt_due12_to_cash", min(50.0, due[1] / cash_v) if cash_v > 0 else 50.0, None)
    if not rev:
        for f in ("cash_runway_y", "netdebt_ebitda", "roic"):
            setv(f, None, "nan_mandatory_missing:rev")
        return vals, st
    re = rev[0]
    cfo, capex = FT.at_end(T.get("cfo"), re, td, 5), FT.at_end(T.get("capex"), re, td, 5)
    fcf = (cfo - capex) if cfo is not None and capex is not None else None
    op, da = FT.at_end(T.get("opinc"), re, td, 5), FT.at_end(T.get("da"), re, td, 5)
    ebitda = (op + da) if op is not None and da is not None else None
    # cash_runway_y (užšaldyta formulė; cash_v – B)
    burn = -fcf if fcf is not None and fcf < 0 else None
    if fcf is None:
        setv("cash_runway_y", None, "nan_mandatory_missing:" + ("cfo" if cfo is None else "capex"))
    elif cash_v is None:
        setv("cash_runway_y", None, why_cash())
    else:
        setv("cash_runway_y", min(10.0, cash_v / burn) if burn else 10.0, None)
    # netdebt_ebitda
    if not (ebitda and ebitda > 0):
        setv("netdebt_ebitda", None, "nan_mandatory_missing:" + ("opinc" if op is None else "da") if ebitda is None else "nan_formula:ebitda<=0")
    elif cash_v is None:
        setv("netdebt_ebitda", None, why_cash())
    elif debt_v is None:
        setv("netdebt_ebitda", None, "nan_optional_unknown:" + ",".join(debt_bad))
    else:
        v = FT._div(debt_v - cash_v, ebitda)
        setv("netdebt_ebitda", v, "nan_formula:div")
    # roic
    nopat = op * (1 - 0.21) if op is not None else None
    if nopat is None:
        setv("roic", None, "nan_mandatory_missing:opinc")
    elif not eq:
        setv("roic", None, "nan_mandatory_missing:equity")
    elif cash_v is None:
        setv("roic", None, why_cash())
    elif debt_v is None:
        setv("roic", None, "nan_optional_unknown:" + ",".join(debt_bad))
    else:
        ic = eq[1] + debt_v - cash_v
        setv("roic", nopat / ic if ic > 0 else None, "nan_formula:ic<=0")
    return vals, st


def apply(res, s, t, ev):
    """Pagrindinė ← B; ankstesnė griežta (A) → `__strictA`. `__v62sem` jau įrašytas `strict.apply_fact`. Keičia `res` vietoje."""
    vals, st = compute(s, t, ev)
    for f in FEATURES:
        res[f + STRICT_A] = res.get(f, np.nan)
        res[f] = vals[f]
    res.update(st)
    return res


def nan_apply(res):
    """Be įrodymų (pvz., kvietimas be žaliųjų faktų) – B negali būti nustatytas → NaN (4 taisyklė)."""
    for f in FEATURES:
        res[f + STRICT_A] = res.get(f, np.nan)
        res[f] = np.nan
        res[f"__b_status_{f}"] = "nan_no_evidence"
    return res


def isnan(x):
    return x is None or (isinstance(x, float) and math.isnan(x))
