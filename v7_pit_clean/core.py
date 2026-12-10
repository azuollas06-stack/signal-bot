"""Griežto PIT faktų sluoksnis ir du rizikingų požymių nepriklausomi įgyvendinimai (C4 prototipas).

Kontraktas (`INVESTAI_CLEAN_PIT_PIPELINE_SPEC.md` 2–3 sk.):
  * faktas tinkamas datai t tik jei `filed ≤ t` ir laikotarpio pabaiga `end ≤ t`;
  * pataisymai: laikotarpiui imama VĖLIAUSIA versija, pateikta ≤ t („kas buvo žinoma t datai“; politika `restatement`);
  * vienetai: piniginiams dydžiams – tik „USD“; kiti vienetai atmetami (kilmėje – priežastis);
  * tuščia serija po PIT filtro → NaN („missing“), niekada 0; 0 – tik jei 0 iš tikrųjų pateiktas;
  * kiekvienas rezultatas turi kilmę: CIK, t, accession, sąvoka, pateikimo data, laikotarpis, vienetas, vertė, sprendimas.
"""
import dataclasses
import datetime as dt
import math
from typing import Optional

NAN = float("nan")
QUARTER_DAYS = (80, 100)
ANNUAL_DAYS = (350, 380)
END_TOL_DAYS = 25
ASSETS_MAX_AGE_DAYS = 400
EQ_ISSUE_CONCEPTS = ("ProceedsFromIssuanceOfCommonStock", "ProceedsFromIssuanceOrSaleOfEquity")   # prioriteto tvarka
REVENUE_CONCEPTS = ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet")
ASSETS_CONCEPTS = ("Assets",)


def _d(x):
    return x if isinstance(x, dt.date) else dt.date.fromisoformat(str(x)[:10])


@dataclasses.dataclass(frozen=True)
class Fact:
    concept: str
    end: dt.date
    value: float
    unit: str
    filed: dt.date
    accn: str
    form: str = ""
    start: Optional[dt.date] = None

    @property
    def days(self):
        return None if self.start is None else (self.end - self.start).days + 1


@dataclasses.dataclass
class Result:
    value: float
    status: str                       # value | missing_no_facts | missing_no_period | not_applicable | imputed_zero_prior_reporting
    lineage: list

    @property
    def is_missing(self):
        return self.value != self.value


def from_companyfacts(cf, concepts, taxonomy="us-gaap"):
    """SEC companyfacts JSON → visos faktų versijos (be atrankos)."""
    out = []
    node = ((cf or {}).get("facts") or {}).get(taxonomy) or {}
    for c in concepts:
        for unit, arr in ((node.get(c) or {}).get("units") or {}).items():
            for f in arr:
                try:
                    out.append(Fact(c, _d(f["end"]), float(f["val"]), unit, _d(f["filed"]), f.get("accn", ""), f.get("form", ""),
                                    _d(f["start"]) if f.get("start") else None))
                except (KeyError, ValueError, TypeError):
                    continue
    return out


def lineage_rec(cik, t, f, decision):
    return {"cik": cik, "t": str(t), "accn": f.accn, "concept": f.concept, "filed": str(f.filed), "start": str(f.start) if f.start else None,
            "end": str(f.end), "unit": f.unit, "value": f.value, "decision": decision}


def asof(facts, t, cik=None, unit="USD", restatement="latest", lineage=None, priority=()):
    """Faktai, žinomi datai t. Grąžina {(start, end): Fact} – po vieną laikotarpiui. Sąvokų prioritetas – `priority` tvarka
    (kitos sąvokos – po jų, pirmo pasirodymo tvarka)."""
    t = _d(t)
    order = {c: i for i, c in enumerate(priority)}
    best = {}
    for f in facts:
        if unit is not None and f.unit != unit:
            dec = "rejected:unit"
        elif f.filed > t:
            dec = "rejected:filed_after_t"
        elif f.end > t:
            dec = "rejected:period_after_t"
        else:
            dec = "eligible"
            key = (f.start, f.end)
            pr = order.setdefault(f.concept, len(order))
            cur = best.get(key)
            if cur is None:
                best[key] = f
            else:
                cp = order[cur.concept]
                if pr < cp:
                    best[key] = f
                elif pr == cp:
                    newer = f.filed > cur.filed if restatement == "latest" else f.filed < cur.filed
                    if newer or (f.filed == cur.filed and f.accn > cur.accn):
                        best[key] = f
        if lineage is not None:
            lineage.append(lineage_rec(cik, t, f, dec))
    return best


def n_quarters_hist(rev_facts, t, cik=None):
    """Skirtingų ataskaitinių laikotarpių pabaigų (pajamų faktai, trukmė 80–380 d.), žinomų datai t, skaičius.
    Nėra nė vieno tinkamo fakto → NaN (missing_no_facts). 0 neįmanomas pagal konstrukciją."""
    lin = []
    b = asof(rev_facts, t, cik, lineage=lin)
    ends = {f.end for f in b.values() if f.days is not None and QUARTER_DAYS[0] <= f.days <= ANNUAL_DAYS[1]}
    if not ends:
        return Result(NAN, "missing_no_facts", lin)
    return Result(float(len(ends)), "value", lin)


def _assets_at(assets_facts, t, cik, lin):
    b = asof(assets_facts, t, cik, lineage=lin)
    inst = [f for f in b.values() if f.start is None and (_d(t) - f.end).days <= ASSETS_MAX_AGE_DAYS]
    return max(inst, key=lambda f: f.end) if inst else None


def eq_issue_assets(issue_facts, assets_facts, ref_end, t, cik=None, impute_zero_if_reported_before=False):
    """Metinės (≈ 12 mėn.) akcijų išleidimo įplaukos, besibaigiančios ref_end (± 25 d.), / turtas, žinomi datai t.
    * pateikta reikšmė (taip pat ir tikras 0) → value;
    * laikotarpio reikšmės nėra → NaN (missing_no_period); jei sąvoka iki t niekada nepateikta → NaN (missing_no_facts);
    * `impute_zero_if_reported_before=True` (tik jautrumui): 0, jei sąvoka buvo pateikta ANKSTESNIAME laikotarpyje ir tas faktas
      pateiktas ≤ t (status imputed_zero_prior_reporting). Ateities faktai niekada nenaudojami.
    * turtas ≤ 0 arba nežinomas → NaN (not_applicable / missing)."""
    lin = []
    ref = _d(ref_end)
    a = _assets_at(assets_facts, t, cik, lin)
    b = asof(issue_facts, t, cik, lineage=lin, priority=EQ_ISSUE_CONCEPTS)
    annual = [f for f in b.values() if f.days is not None and ANNUAL_DAYS[0] <= f.days <= ANNUAL_DAYS[1]]
    hit = [f for f in annual if abs((f.end - ref).days) <= END_TOL_DAYS]
    if a is None:
        return Result(NAN, "missing_no_facts", lin)
    if a.value <= 0:
        return Result(NAN, "not_applicable", lin)
    if hit:
        f = max(hit, key=lambda x: x.filed)
        return Result(f.value / a.value, "value", lin)
    if not b:
        return Result(NAN, "missing_no_facts", lin)
    if impute_zero_if_reported_before and any(f.end < ref for f in b.values()):
        return Result(0.0, "imputed_zero_prior_reporting", lin)
    return Result(NAN, "missing_no_period", lin)
