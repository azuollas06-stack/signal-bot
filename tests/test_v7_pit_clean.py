"""C4 švaraus PIT prototipo testai (sintetiniai duomenys). Tikrinamos ir reikšmės, ir kilmės laiko žymos.
1 iki t; 2 lygiai t; 3 po t; 4 nėra faktų iki t; 5 pataisymas po t; 6 kelios versijos / sąvokos; 7 skirtingi vienetai;
8 skirtingi laikotarpiai; 9 tuščia serija po PIT; 10 tikras 0; 11 NaN lieka NaN; 12 trūkstama ≠ 0; + nepriklausomumas nuo V3–V6."""
import ast
import datetime as dt
import math
import pathlib

import pytest

from v7_pit_clean import core as C

T = dt.date(2023, 12, 31)
D = dt.date.fromisoformat


def rev(end, filed, val=100.0, start=None, unit="USD", concept="Revenues", accn=None):
    e = D(end)
    return C.Fact(concept, e, val, unit, D(filed), accn or f"a-{end}-{filed}", "10-Q", D(start) if start else e - dt.timedelta(days=90))


def iss(end, filed, val, days=365, unit="USD", concept="ProceedsFromIssuanceOfCommonStock", accn=None):
    e = D(end)
    return C.Fact(concept, e, val, unit, D(filed), accn or f"i-{end}-{filed}-{val}", "10-K", e - dt.timedelta(days=days - 1))


def assets(end, filed, val=1000.0):
    return C.Fact("Assets", D(end), val, "USD", D(filed), f"s-{end}", "10-K", None)


A = [assets("2023-09-30", "2023-11-05", 1000.0)]


def lin_decisions(r):
    return {(x["accn"], x["filed"]): x["decision"] for x in r.lineage}


def test_01_published_before_t():
    r = C.n_quarters_hist([rev("2023-06-30", "2023-08-05"), rev("2023-09-30", "2023-11-05")], T)
    assert (r.value, r.status) == (2.0, "value")
    assert all(x["decision"] == "eligible" and x["filed"] <= "2023-12-31" for x in r.lineage)


def test_02_published_exactly_at_t():
    r = C.n_quarters_hist([rev("2023-09-30", "2023-12-31")], T)
    assert r.value == 1.0 and r.lineage[0]["filed"] == "2023-12-31" and r.lineage[0]["decision"] == "eligible"


def test_03_published_after_t_and_09_empty_series_is_nan_not_zero():
    r = C.n_quarters_hist([rev("2023-09-30", "2024-01-01"), rev("2024-03-31", "2024-05-10")], T)
    assert math.isnan(r.value) and r.status == "missing_no_facts"
    assert {x["decision"] for x in r.lineage} == {"rejected:filed_after_t"}
    e = C.eq_issue_assets([iss("2024-12-31", "2025-02-20", 50.0)], A, "2022-12-31", T)
    assert math.isnan(e.value) and e.status == "missing_no_facts"           # frozen V4: 0.0 (ateities serija) – čia NaN


def test_04_no_facts_by_t():
    assert math.isnan(C.n_quarters_hist([], T).value)
    e = C.eq_issue_assets([], A, "2022-12-31", T)
    assert math.isnan(e.value) and e.status == "missing_no_facts"


def test_05_restatement_after_t_not_used_and_before_t_latest_used():
    f0 = iss("2022-12-31", "2023-02-20", 100.0, accn="orig")
    late = iss("2022-12-31", "2024-03-01", 300.0, accn="restated_after")
    early = iss("2022-12-31", "2023-06-01", 200.0, accn="restated_before")
    r = C.eq_issue_assets([f0, late], A, "2022-12-31", T)
    assert r.value == pytest.approx(0.1) and lin_decisions(r)[("restated_after", "2024-03-01")] == "rejected:filed_after_t"
    r2 = C.eq_issue_assets([f0, early, late], A, "2022-12-31", T)
    assert r2.value == pytest.approx(0.2)                                   # „kas žinoma t“ – vėliausia ≤ t versija


def test_06_multiple_facts_and_concept_priority():
    a = iss("2022-12-31", "2023-02-20", 100.0, concept="ProceedsFromIssuanceOrSaleOfEquity")
    b = iss("2022-12-31", "2023-02-20", 40.0, concept="ProceedsFromIssuanceOfCommonStock")
    issue = [a, b]                                                           # prioritetas – EQ_ISSUE_CONCEPTS, ne sąrašo tvarka
    r = C.eq_issue_assets(issue, A, "2022-12-31", T)
    assert r.value == pytest.approx(0.04)
    dup = [rev("2023-09-30", "2023-11-05", accn="x1"), rev("2023-09-30", "2023-11-05", accn="x2")]
    assert C.n_quarters_hist(dup, T).value == 1.0                            # dublikatai neskaičiuojami du kartus


def test_07_different_units_rejected():
    r = C.eq_issue_assets([iss("2022-12-31", "2023-02-20", 100.0, unit="EUR")], A, "2022-12-31", T)
    assert math.isnan(r.value) and "rejected:unit" in {x["decision"] for x in r.lineage}


def test_08_different_fiscal_periods():
    q = rev("2023-09-30", "2023-11-05")
    ytd = rev("2023-06-30", "2023-08-05", start="2023-01-01")                # 6 mėn. YTD – kita pabaiga, skaičiuojama
    weekly = rev("2023-03-31", "2023-05-05", start="2023-03-25")            # per trumpas – neskaičiuojamas
    assert C.n_quarters_hist([q, ytd, weekly], T).value == 2.0
    quarterly_issue = iss("2022-12-31", "2023-02-20", 10.0, days=91)        # ne metinis – netinka eq_issue_assets
    assert math.isnan(C.eq_issue_assets([quarterly_issue], A, "2022-12-31", T).value)


def test_10_genuine_zero_is_zero():
    r = C.eq_issue_assets([iss("2022-12-31", "2023-02-20", 0.0)], A, "2022-12-31", T)
    assert r.value == 0.0 and r.status == "value"


def test_11_nan_stays_nan_and_12_missing_not_zero():
    prior = iss("2021-12-31", "2022-02-20", 30.0)
    r = C.eq_issue_assets([prior], A, "2022-12-31", T)
    assert math.isnan(r.value) and r.status == "missing_no_period"
    s = C.eq_issue_assets([prior], A, "2022-12-31", T, impute_zero_if_reported_before=True)
    assert s.value == 0.0 and s.status == "imputed_zero_prior_reporting"   # tik jautrumui; pažymėta
    future_only = iss("2021-12-31", "2024-02-20", 30.0)                      # ankstesnis laikotarpis, bet pateiktas po t
    f = C.eq_issue_assets([future_only], A, "2022-12-31", T, impute_zero_if_reported_before=True)
    assert math.isnan(f.value) and f.status == "missing_no_facts"           # ateities faktas niekada nevirsta 0


def test_assets_nonpositive_not_applicable():
    r = C.eq_issue_assets([iss("2022-12-31", "2023-02-20", 5.0)], [assets("2023-09-30", "2023-11-05", 0.0)], "2022-12-31", T)
    assert math.isnan(r.value) and r.status == "not_applicable"


def test_from_companyfacts_keeps_all_versions():
    cf = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": [
        {"start": "2023-07-01", "end": "2023-09-30", "val": 5, "filed": "2023-11-05", "accn": "a1", "form": "10-Q"},
        {"start": "2023-07-01", "end": "2023-09-30", "val": 6, "filed": "2024-11-05", "accn": "a2", "form": "10-Q"}]}}}}}
    f = C.from_companyfacts(cf, ["Revenues"])
    assert len(f) == 2 and {x.accn for x in f} == {"a1", "a2"}
    assert C.n_quarters_hist(f, T).value == 1.0


def test_prototype_independent_of_frozen_code():
    src = pathlib.Path(C.__file__).read_text()
    mods = {n.module.split(".")[0] for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom) and n.module} | \
           {a.name.split(".")[0] for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import) for a in n.names}
    assert not mods & {"v2", "v3", "v4", "v5", "v6", "mb_data"}
