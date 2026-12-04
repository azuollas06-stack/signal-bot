"""V3 XBRL sluoksnis: tikras point-in-time pasirinkimas ir kilmės (provenance) saugojimas.

V2 klaida (D5): mb_data._collect aukštesnio prioriteto žymai leisdavo pakeisti reikšmę, net jei ji pateikta VĖLIAU
(pvz., 2018 m. ASC 606 žyma „RevenueFromContractWithCustomer...“ perrašydavo 2017 m. „Revenues“ su 2018 m. data).
Tada 2017-12-31 ta reikšmė atrodydavo „dar nepaskelbta“ ir modelis naudodavo pasenusius duomenis.

V3: kiekvienam laikotarpiui imama ANKSČIAUSIAI pateikta reikšmė iš visų sąvokos žymų (originali, ne pataisyta);
jei pateikta tą pačią dieną – pirmenybė pagal žymos prioritetą. Kiekvienai reikšmei saugoma: žyma, forma, pateikimo data.
Eilutės formatas: (laikotarpio pabaiga, reikšmė, pateikimo data, žyma).
"""
import datetime as dt

import mb_data as MD

DURATION = dict(MD.DURATION)
DURATION.update({
    "sbc": ["ShareBasedCompensation", "AllocatedShareBasedCompensationExpense"],
    "interest": ["InterestExpense", "InterestExpenseDebt", "InterestExpenseNonoperating"],
})
INSTANT = dict(MD.INSTANT)
INSTANT.update({
    "debt_cur": ["LongTermDebtCurrent", "DebtCurrent"],
    "st_borrow": ["ShortTermBorrowings"],
    "sti": ["ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent"],
    "assets_cur": ["AssetsCurrent"],
    "liab_cur": ["LiabilitiesCurrent"],
})
FORMS = MD.FORMS


def _d(s):
    return dt.date.fromisoformat(s)


def collect_pit(facts, tags, duration, unit=None):
    """{raktas: (reikšmė, pateikimo data, prioritetas, žyma, forma)} – anksčiausiai pateikta reikšmė iš visų žymų."""
    out = {}
    for prio, tag in enumerate(tags):
        node = facts.get(tag)
        if not node:
            continue
        units = node.get("units", {})
        arr = units.get(unit) if unit else (units.get("USD") or units.get("shares") or next(iter(units.values()), []))
        for f in arr or []:
            if f.get("form") not in FORMS or "end" not in f or "filed" not in f:
                continue
            try:
                end, filed, val = _d(f["end"]), _d(f["filed"]), float(f["val"])
            except Exception:
                continue
            if duration:
                if "start" not in f:
                    continue
                key = (_d(f["start"]), end)
            else:
                key = end
            cur = out.get(key)
            if cur is None or filed < cur[1] or (filed == cur[1] and prio < cur[2]):
                out[key] = (val, filed, prio, tag, f.get("form"))
    return out


def restatements(facts, tags, duration):
    """Kiek laikotarpių turi kelias skirtingas reikšmes skirtinguose pateikimuose (pataisymai / perklasifikavimai)."""
    seen = {}
    for tag in tags:
        node = facts.get(tag) or {}
        for arr in (node.get("units") or {}).values():
            for f in arr:
                if f.get("form") not in FORMS or "end" not in f or "filed" not in f or (duration and "start" not in f):
                    continue
                key = (f.get("start"), f["end"]) if duration else f["end"]
                try:
                    seen.setdefault(key, set()).add(round(float(f["val"]), 0))
                except Exception:
                    pass
    multi = sum(1 for v in seen.values() if len(v) > 1)
    return len(seen), multi


def _as3(d):
    return {k: (v[0], v[1], v[2]) for k, v in d.items()}


def _tag_by_end(d):
    out = {}
    for k, v in d.items():
        e = k[1] if isinstance(k, tuple) else k
        out.setdefault(e, v[3])
    return out


def company_series(cf):
    """V3 eilutės: {"ttm":{k:[(end,val,filed,tag)]}, "q":{...}, "inst":{...}}. Naudoja V2 TTM/ketvirčių logiką (mb_data)."""
    facts = cf.get("facts", {})
    g, dei = facts.get("us-gaap", {}), facts.get("dei", {})
    if not g:
        return None
    s = {"ttm": {}, "q": {}, "inst": {}}
    for k, tags in DURATION.items():
        dur = collect_pit(g, tags, True)
        if not dur:
            continue
        d3 = _as3(dur)
        tg = _tag_by_end(dur)
        qq = MD.quarters(d3)
        s["q"][k] = sorted((e.isoformat(), v, f.isoformat(), tg.get(e, "derived")) for e, (v, f) in qq.items())
        s["ttm"][k] = sorted((e.isoformat(), v, f.isoformat(), tg.get(e, "derived")) for e, (v, f) in MD.ttm(d3, qq).items())
    for k, tags in INSTANT.items():
        ins = collect_pit(g, tags, False)
        if ins:
            s["inst"][k] = sorted((e.isoformat(), v[0], v[1].isoformat(), v[3]) for e, v in ins.items())
    sh = collect_pit(dei, ["EntityCommonStockSharesOutstanding"], False, "shares") or collect_pit(g, ["CommonStockSharesOutstanding"], False, "shares")
    if sh:
        s["inst"]["shares"] = sorted((e.isoformat(), v[0], v[1].isoformat(), v[3]) for e, v in sh.items())
    pf = collect_pit(dei, ["EntityPublicFloat"], False, "USD")
    if pf:
        s["inst"]["public_float"] = sorted((e.isoformat(), v[0], v[1].isoformat(), v[3]) for e, v in pf.items())
    if "gp" not in s["ttm"] and "rev" in s["ttm"] and "cogs" in s["ttm"]:
        cg = {e: v for e, v, _, _ in s["ttm"]["cogs"]}
        s["ttm"]["gp"] = [(e, v - cg[e], f, "rev−cogs") for e, v, f, _ in s["ttm"]["rev"] if e in cg]
        cq = {e: v for e, v, _, _ in s["q"].get("cogs", [])}
        s["q"]["gp"] = [(e, v - cq[e], f, "rev−cogs") for e, v, f, _ in s["q"].get("rev", []) if e in cq]
    return s


def compare_v2_v3(cf, concepts=("rev", "ni", "cfo", "gp", "opinc")):
    """D5 matavimas: kiek laikotarpių V2 pasirinko vėliau pateiktą reikšmę nei V3 (ir kokių metų)."""
    g = (cf.get("facts") or {}).get("us-gaap") or {}
    out = {}
    for k in concepts:
        tags = DURATION[k]
        v2 = MD._collect(g, tags, True)
        v3 = collect_pit(g, tags, True)
        later = val_diff = 0
        years = {}
        for key, a in v2.items():
            b = v3.get(key)
            if not b:
                continue
            if a[1] > b[1]:
                later += 1
                years[key[1].year] = years.get(key[1].year, 0) + 1
                if abs(a[0] - b[0]) > 0.01 * max(1.0, abs(b[0])):
                    val_diff += 1
        out[k] = {"periods": len(v2), "v2_later_filed": later, "v2_later_and_value_differs": val_diff, "by_period_year": years}
    return out


def revenue_tag_conflicts(cf):
    """Kiek laikotarpių turi ir „Revenues“, ir ASC 606 žymą, ir kiek jų reikšmės skiriasi > 1 % (bendros vs veiklos pajamos)."""
    g = (cf.get("facts") or {}).get("us-gaap") or {}
    a = collect_pit(g, ["Revenues"], True)
    b = collect_pit(g, ["RevenueFromContractWithCustomerExcludingAssessedTax"], True)
    both = [k for k in a if k in b]
    diff = sum(1 for k in both if abs(a[k][0] - b[k][0]) > 0.01 * max(1.0, abs(b[k][0])))
    return len(both), diff


def fiscal_year_end_month(cf):
    g = (cf.get("facts") or {}).get("us-gaap") or {}
    d = collect_pit(g, DURATION["rev"], True)
    months = [k[1].month for k in d if 350 <= (k[1] - k[0]).days <= 380]
    return max(set(months), key=months.count) if months else None


def filing_lags(cf):
    """Dienos nuo laikotarpio pabaigos iki pirmo pateikimo (pajamos)."""
    g = (cf.get("facts") or {}).get("us-gaap") or {}
    d = collect_pit(g, DURATION["rev"], True)
    return [((k[1].year), (v[1] - k[1]).days) for k, v in d.items()]
