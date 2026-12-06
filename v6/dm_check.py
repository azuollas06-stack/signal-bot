"""DM variklio (v5.research.derived) ir V6 formulių (v6.formulas) suderinamumas.

Iš tų pačių metinių (TTM) įvesčių sukuriama minimali DM ataskaita (deterministiniai teiginiai su XBRL įrodymais), paleidžiamas
`derived.compute`, ir rezultatai lyginami su `v6.formulas` reikšmėmis: turi sutapti ir reikšmė, ir prieinamumas (ok / None).
TTM laikotarpio pradžia = pabaiga − 1 m. + 1 d. (DM reikalauja 330–400 d. trukmės).
"""
import datetime as dt

from v5.research import derived as DM

from . import formulas as F

# DM sąvoka → V6 annual_inputs raktas
MAP = {"revenue": "rev", "gross_profit": "gp", "operating_income": "opinc", "net_income": "ni", "cfo": "cfo", "capex": "capex", "sbc": "sbc",
       "buybacks": "buybacks", "dividends": "dividends", "cash": "cash", "lt_debt": "debt", "cur_debt": "debt_cur", "equity": "equity"}
DURATION = {"revenue", "gross_profit", "operating_income", "net_income", "cfo", "capex", "sbc", "buybacks", "dividends"}
METRICS = list(F.SHARED)


def _start(end):
    e = dt.date.fromisoformat(end)
    try:
        s = e.replace(year=e.year - 1)
    except ValueError:
        s = e.replace(year=e.year - 1, day=28)
    return (s + dt.timedelta(days=1)).isoformat()


def report_from_inputs(A, sic=None, research_date="2026-12-06"):
    """A – features_v6.annual_inputs rezultatas. Metinė bazė – A['end'] (dabartinis) ir praėjusių metų."""
    ev, claims = [], []
    k = 0
    for slot, recs, end in (("cur", A["cur"], A["end"]), ("prev", A["prev"], None)):
        for dm_key, v6_key in MAP.items():
            r = recs.get(v6_key)
            if r is None:
                continue
            k += 1
            e = r[0] if dm_key not in DURATION else r[0]
            data = {"unit": "USD", "end": e, "start": _start(e) if dm_key in DURATION else None}
            ev.append({"evidence_id": f"E{k:04d}", "excerpt_or_data": data})
            claims.append({"claim_id": f"C{k:04d}", "origin": "deterministic", "metric": dm_key + ("_prev" if slot == "prev" else ""),
                           "value": float(r[1]), "evidence_ids": [f"E{k:04d}"], "period": e})
    return {"meta": {"research_date": research_date, "sic": sic}, "evidence": ev, "claims": claims}


def v6_values(A):
    v = {k: (x[1] if x else None) for k, x in A["cur"].items()}
    w = {k: (x[1] if x else None) for k, x in A["prev"].items()}
    # DM reikalauja, kad visos įvestys būtų iš to paties laikotarpio (pabaigos); annual_inputs tai užtikrina (± 5 d.) –
    # bet DM tikrina tikslų sutapimą, todėl V6 lygina tik tada, kai pabaigos sutampa tiksliai (žr. same_end).
    return {
        "fcf": F.fcf(v["cfo"], v["capex"]), "fcf_minus_sbc": F.fcf_minus_sbc(v["cfo"], v["capex"], v["sbc"]),
        "shareholder_returns": F.shareholder_returns(v["dividends"], v["buybacks"]),
        "gross_margin": F.gross_margin(v["gp"], v["rev"]), "operating_margin": F.operating_margin(v["opinc"], v["rev"]),
        "net_margin": F.net_margin(v["ni"], v["rev"]), "fcf_margin": F.fcf_margin(v["cfo"], v["capex"], v["rev"]),
        "cash_conversion": F.cash_conversion(v["cfo"], v["ni"]), "fcf_conversion": F.fcf_conversion(v["cfo"], v["capex"], v["ni"]),
        "capex_to_cfo": F.capex_to_cfo(v["capex"], v["cfo"]), "sbc_to_revenue": F.sbc_to_revenue(v["sbc"], v["rev"]),
        "roic_proxy": F.roic_proxy(v["opinc"], (v["equity"], v["debt"], v["debt_cur"], v["cash"]), (w["equity"], w["debt"], w["debt_cur"], w["cash"])),
    }


def same_end(A):
    """Ar visos dabartinės įvestys turi tą pačią pabaigą (DM griežtas reikalavimas)."""
    ends = {x[0] for x in A["cur"].values() if x}
    pends = {x[0] for x in A["prev"].values() if x}
    return len(ends) == 1 and len(pends) <= 1


def compare(A, sic=None, tol=1e-9):
    """→ {rodiklis: (būsena, v6, dm)}; būsena: match | mismatch_value | mismatch_availability | not_produced."""
    rep = report_from_inputs(A, sic)
    dm = {}
    for d in DM.compute(rep):
        key = d["metric_id"].split("-")[1]
        end = d["periods"].get("end")
        if key in METRICS and (end == A["end"] or key == "roic_proxy"):
            dm[key] = d
    v6 = v6_values(A)
    out = {}
    for m in METRICS:
        d = dm.get(m)
        a = v6[m]
        b = d["value"] if d and d["status"] == "ok" else None
        if d is None and a is None:
            out[m] = ("match", None, None)
        elif d is None:
            out[m] = ("not_produced", a, None)
        elif (a is None) != (b is None):
            out[m] = ("mismatch_availability", a, b, d.get("reason"))
        elif a is None or abs(a - b) <= tol * max(1.0, abs(a)):
            out[m] = ("match", a, b)
        else:
            out[m] = ("mismatch_value", a, b)
    return out
