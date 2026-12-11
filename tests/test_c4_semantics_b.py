"""S2 variantas B (savininko pasirinkta pagrindinė semantika, 2026-12-11) – šeši sudėtiniai požymiai.

Kiekvienas testas eina per `run()`, kuris PAPILDOMAI įrodo, kad ateities informacija nenaudojama:
  * pridėjus ateities triukšmą (vėliau pateiktus ir ateities laikotarpių faktus VISIEMS susijusiems konceptams su nenulinėmis
    reikšmėmis) rezultatai t metu nepakinta;
  * įrodymų keliai A ir B sutampa; požymių keliai A (`asof_cf`) ir B (`truncate_independent`) sutampa;
  * invariantai: A ≠ NaN ⇒ B = A; B ≠ NaN ir V6.2 ≠ NaN ⇒ B = V6.2;
  * `semantics="A"` (v2) visiems kitiems požymiams duoda tą patį, o šešiems – tą patį kaip `__strictA`.
"""
import copy
import json
import math

import pytest

from v7_pit_clean import asof as A
from v7_pit_clean import build as B
from v7_pit_clean import registry as R
from v7_pit_clean import semantics_b as SB

T = R.T
STI_FEATS = ("cash_runway_y", "netdebt_ebitda", "roic", "debt_due12_to_cash")
DEBT_FEATS = ("netdebt_ebitda", "roic", "debt_equity", "no_debt")
CASES = [(f, "sti") for f in STI_FEATS] + [(f, "st_borrow") for f in DEBT_FEATS] + [("no_debt", "debt"), ("debt_equity", "debt_cur")]


def nan(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


def same(a, b):
    return (nan(a) and nan(b)) or (not nan(a) and not nan(b) and abs(a - b) <= 1e-12 * max(1.0, abs(b)))


def base():
    return R.burning(R.rich_company())


def g(cf):
    return cf["facts"]["us-gaap"]


def strip(cf, comp):
    for c in SB.OPTIONAL[comp]["registered"] + SB.OPTIONAL[comp]["alternatives"]:
        g(cf).pop(c, None)
    return cf


def add(cf, concept, end, val, filed, unit="USD", accn=None, form="10-Q", start=None):
    f = {"end": end, "val": val, "filed": filed, "accn": accn if accn is not None else f"x{concept[:6]}{end}{filed}", "form": form}
    if start:
        f["start"] = start
    g(cf).setdefault(concept, {"units": {}})["units"].setdefault(unit, []).append(f)
    return cf


def future_noise(cf):
    c = copy.deepcopy(cf)
    for con in SB.RELEVANT + ["CashAndCashEquivalentsAtCarryingValue", "StockholdersEquity", "Assets"]:
        add(c, con, "2023-09-30", 999.0, "2024-03-15", accn=f"late{con[:8]}")          # pateikta po t
        add(c, con, "2024-03-31", 777.0, "2024-05-10", accn=f"fut{con[:8]}")           # ateities laikotarpis
        add(c, con, "2024-03-31", 555.0, "2023-11-20", accn=f"futp{con[:8]}")          # laikotarpis po t (anksti pateikta)
    return c


def _feats(cf):
    cfa, _ = A.asof_cf(cf, T)
    cfb = A.truncate_independent(cf, T)
    ea, eb = SB.evidence_a(cf, T), SB.evidence_b(cf, T)
    assert ea == eb, "įrodymų keliai A ir B nesutampa"
    fa = B.fact_features(B.series_t(cfa), T, evidence=ea)
    fb = B.fact_features(B.series_t(cfb), T, evidence=eb)
    for k in set(fa) | set(fb):
        assert (fa.get(k) == fb.get(k)) or same(fa.get(k), fb.get(k)), ("A≠B", k, fa.get(k), fb.get(k))
    return fa, cfa


def run(cf):
    f, cfa = _feats(cf)
    # ateities triukšmas nekeičia nieko
    f2, _ = _feats(future_noise(cf))
    for k in [*SB.FEATURES, *[x + SB.STRICT_A for x in SB.FEATURES]] + [x for x in f if x.startswith("__b_")]:
        assert (f[k] == f2[k]) or same(f[k], f2[k]), ("ateities informacija pakeitė", k, f[k], f2[k])
    # invariantai
    for k in SB.FEATURES:
        a, b, z = f[k + SB.STRICT_A], f[k], f[k + SB.V62]
        if not nan(a):
            assert same(b, a), ("A≠NaN ⇒ B=A", k, a, b)
        if not nan(b) and not nan(z):
            assert same(b, z), ("B,V62≠NaN ⇒ B=V62", k, b, z)
    # regresija: v2 (A) režimas
    fv2 = B.fact_features(B.series_t(cfa), T, semantics="A")
    for k, v in fv2.items():
        if k in SB.FEATURES:
            assert same(v, f[k + SB.STRICT_A]), ("A regresija", k)
        elif not k.startswith("__b_"):
            assert (v == f.get(k)) or same(v, f.get(k)), ("nesusijęs požymis pasikeitė", k)
    return f


# ---------------------------------------------------------------- 1–2: aiškus 0 ir teigiama reikšmė
@pytest.mark.parametrize("feat,comp", CASES)
def test_explicit_zero_stays_zero_and_equals_strict_A(feat, comp):
    cf = base()
    for c in SB.OPTIONAL[comp]["registered"]:
        for fs in g(cf).get(c, {"units": {}})["units"].values():
            for x in fs:
                x["val"] = 0.0
    f = run(cf)
    assert f[f"__b_comp_{comp}"] == "explicit_zero"
    assert not nan(f[feat]) and same(f[feat], f[feat + SB.STRICT_A])
    assert comp not in (json.loads(f["__b_evidence"])["inferred_zero"] if f["__b_evidence"] else [])


@pytest.mark.parametrize("feat,comp", CASES)
def test_positive_reported_value(feat, comp):
    f = run(base())
    assert f[f"__b_comp_{comp}"] == "reported_value" and f[f"__b_status_{feat}"] == "value"
    assert same(f[feat], f[feat + SB.STRICT_A]) and same(f[feat], f[feat + SB.V62])


# ---------------------------------------------------------------- 3: niekada nepateiktas
@pytest.mark.parametrize("feat,comp", CASES)
def test_never_reported_optional_is_inferred_zero_with_evidence(feat, comp):
    f = run(strip(base(), comp))
    assert f[f"__b_comp_{comp}"] == "never_reported_zero" and f[f"__b_reason_{comp}"] == "no_fact_le_t"
    assert not nan(f[feat]) and nan(f[feat + SB.STRICT_A])
    assert same(f[feat], f[feat + SB.V62])
    ev = json.loads(f["__b_evidence"])
    assert comp in ev["inferred_zero"] and ev["anchor"] and ev["n_facts_le_t"] > 0
    assert ev["concepts_checked"][comp] == len(SB.OPTIONAL[comp]["registered"]) + len(SB.OPTIONAL[comp]["alternatives"])


# ---------------------------------------------------------------- 4: anksčiau pateiktas, dabar trūksta
@pytest.mark.parametrize("feat,comp", CASES)
def test_previously_reported_now_missing_is_nan(feat, comp):
    cf = strip(base(), comp)
    add(cf, SB.OPTIONAL[comp]["registered"][0], "2020-09-30", 25.0, "2020-11-10")   # > 500 d. iki t
    f = run(cf)
    assert f[f"__b_comp_{comp}"] == "missing_unknown" and f[f"__b_reason_{comp}"] == "reported_le_t_not_current"
    assert nan(f[feat]) and f[f"__b_status_{feat}"].startswith("nan_optional_unknown")


# ---------------------------------------------------------------- 5: trūksta privalomo
MANDATORY = {"cash_runway_y": ["capex"], "netdebt_ebitda": ["da"], "roic": ["equity"], "debt_due12_to_cash": ["debt_due_12m"],
             "debt_equity": ["equity"], "no_debt": ["cash", "equity", "assets"]}


@pytest.mark.parametrize("feat", SB.FEATURES)
def test_missing_mandatory_component_is_nan(feat):
    from v3 import xbrl as XB
    B.ensure_extensions()
    cf = base()
    if feat == "no_debt":
        for p in SB.DEBT_PARTS:
            strip(cf, p)
    for k in MANDATORY[feat]:
        for c in {**XB.DURATION, **XB.INSTANT}[k]:
            g(cf).pop(c, None)
    f = run(cf)
    assert nan(f[feat]), (feat, f[feat])
    st = f[f"__b_status_{feat}"]
    assert st.startswith("nan_mandatory_missing") or (feat == "no_debt" and st.startswith("nan_optional_unknown")), st
    if feat == "no_debt":
        assert f["__b_reason_debt"] == "no_balance_sheet_anchor"


@pytest.mark.parametrize("feat", ("cash_runway_y", "netdebt_ebitda", "roic", "debt_due12_to_cash"))
def test_missing_cash_is_nan_even_if_sti_never_reported(feat):
    from v3 import xbrl as XB
    cf = strip(base(), "sti")
    for c in XB.INSTANT["cash"]:
        g(cf).pop(c, None)
    f = run(cf)
    assert nan(f[feat]) and f[f"__b_status_{feat}"] == "nan_mandatory_missing:cash"


# ---------------------------------------------------------------- 6: dviprasmis konceptas (alternatyvus konceptas pateiktas)
@pytest.mark.parametrize("feat,comp", CASES)
def test_ambiguous_mapping_alternative_concept_is_nan(feat, comp):
    cf = strip(base(), comp)
    add(cf, SB.OPTIONAL[comp]["alternatives"][0], "2023-09-30", 33.0, "2023-11-10")
    f = run(cf)
    assert f[f"__b_comp_{comp}"] == "missing_unknown" and f[f"__b_reason_{comp}"] == "alternative_concept_reported"
    assert nan(f[feat])


# ---------------------------------------------------------------- 7: registruotas alternatyvus konceptas
@pytest.mark.parametrize("feat,comp", [c for c in CASES if len(SB.OPTIONAL[c[1]]["registered"]) > 1])
def test_registered_alternative_concept_maps_to_component(feat, comp):
    cf = base()
    first, second = SB.OPTIONAL[comp]["registered"][:2]
    g(cf)[second] = g(cf).pop(first)
    f = run(cf)
    assert f[f"__b_comp_{comp}"] == "reported_value" and same(f[feat], f[feat + SB.STRICT_A]) and not nan(f[feat])


# ---------------------------------------------------------------- 8: vieneto neatitikimas
@pytest.mark.parametrize("feat,comp", CASES)
def test_unit_mismatch_is_nan(feat, comp):
    cf = strip(base(), comp)
    add(cf, SB.OPTIONAL[comp]["registered"][0], "2023-09-30", 33.0, "2023-11-10", unit="EUR")
    f = run(cf)
    assert f[f"__b_comp_{comp}"] == "missing_unknown" and f[f"__b_reason_{comp}"] == "unit_mismatch" and nan(f[feat])


# ---------------------------------------------------------------- 9–10: vėlai pateikti ir ateities laikotarpio faktai
@pytest.mark.parametrize("feat,comp", CASES)
def test_late_filed_fact_invisible(feat, comp):
    cf0 = strip(base(), comp)
    cf = add(copy.deepcopy(cf0), SB.OPTIONAL[comp]["registered"][0], "2023-09-30", 33.0, "2024-02-01")
    f, f0 = run(cf), run(cf0)
    assert f[f"__b_comp_{comp}"] == "never_reported_zero" and same(f[feat], f0[feat])


@pytest.mark.parametrize("feat,comp", CASES)
def test_future_period_fact_invisible(feat, comp):
    cf0 = strip(base(), comp)
    cf = add(copy.deepcopy(cf0), SB.OPTIONAL[comp]["registered"][0], "2024-03-31", 33.0, "2023-12-20")
    f, f0 = run(cf), run(cf0)
    assert f[f"__b_comp_{comp}"] == "never_reported_zero" and same(f[feat], f0[feat])


# ---------------------------------------------------------------- 11–12: pataisymai iki t ir po t
def _restated(comp, filed):
    cf = strip(base(), comp)
    c = SB.OPTIONAL[comp]["registered"][0]
    add(cf, c, "2023-09-30", 40.0, "2023-11-10", accn="orig")
    add(cf, c, "2023-09-30", 55.0, filed, accn="rest")
    return cf


@pytest.mark.parametrize("feat,comp", CASES)
def test_restated_before_t_uses_latest(feat, comp):
    f = run(_restated(comp, "2023-12-15"))
    ref = run(add(strip(base(), comp), SB.OPTIONAL[comp]["registered"][0], "2023-09-30", 55.0, "2023-11-10"))
    assert f[f"__b_comp_{comp}"] == "reported_value" and same(f[feat], ref[feat]) and same(f[feat], f[feat + SB.STRICT_A])


@pytest.mark.parametrize("feat,comp", CASES)
def test_restated_after_t_ignored(feat, comp):
    f = run(_restated(comp, "2024-02-15"))
    ref = run(add(strip(base(), comp), SB.OPTIONAL[comp]["registered"][0], "2023-09-30", 40.0, "2023-11-10"))
    assert same(f[feat], ref[feat])


# ---------------------------------------------------------------- 13: dubliuoti konceptai
@pytest.mark.parametrize("feat,comp", [c for c in CASES if len(SB.OPTIONAL[c[1]]["registered"]) > 1])
def test_duplicate_registered_concepts_not_double_counted(feat, comp):
    cf = base()
    first, second = SB.OPTIONAL[comp]["registered"][:2]
    g(cf)[second] = copy.deepcopy(g(cf)[first])
    for fs in g(cf)[second]["units"].values():
        for x in fs:
            x["val"] *= 3
    f, f1 = run(cf), run(base())
    assert same(f[feat], f[feat + SB.STRICT_A]) and same(f[feat], f1[feat])     # užšaldyta žymų pirmenybė, be sumavimo


# ---------------------------------------------------------------- 14: nepilnas šaltinis
@pytest.mark.parametrize("feat,comp", CASES)
def test_unverified_fact_for_component_is_nan(feat, comp):
    cf = strip(base(), comp)
    add(cf, SB.OPTIONAL[comp]["registered"][0], "2023-09-30", 33.0, "2023-11-10", accn="")
    f = run(cf)
    assert f[f"__b_comp_{comp}"] == "missing_unknown" and f[f"__b_reason_{comp}"] == "invalid_or_unverified_fact" and nan(f[feat])


def test_no_balance_sheet_anchor_no_inferred_zero():
    from v3 import xbrl as XB
    cf = base()
    for p in SB.DEBT_PARTS:
        strip(cf, p)
    for k in ("cash", "equity", "assets"):
        for c in XB.INSTANT[k]:
            g(cf).pop(c, None)
    f = run(cf)
    assert all(f[f"__b_comp_{p}"] == "missing_unknown" and f[f"__b_reason_{p}"] == "no_balance_sheet_anchor" for p in SB.DEBT_PARTS)
    assert nan(f["no_debt"]) and not f["__b_evidence"]


# ---------------------------------------------------------------- skolos grupės apsauga
@pytest.mark.parametrize("feat", ("no_debt", "debt_equity", "netdebt_ebitda", "roic"))
def test_all_debt_never_reported_without_debt_evidence_is_zero_debt(feat):
    cf = base()
    for p in SB.DEBT_PARTS:
        strip(cf, p)
    for c in SB.DEBT_EVIDENCE:
        g(cf).pop(c, None)
    f = run(cf)
    assert all(f[f"__b_comp_{p}"] == "never_reported_zero" for p in SB.DEBT_PARTS)
    assert not nan(f[feat])
    if feat == "no_debt":
        assert f[feat] == 1.0
    ev = json.loads(f["__b_evidence"])
    assert ev["debt_evidence_checked"] == len(SB.DEBT_EVIDENCE) and ev["debt_evidence_nonzero"] == []


@pytest.mark.parametrize("feat", ("no_debt", "debt_equity", "netdebt_ebitda", "roic"))
def test_all_debt_never_reported_but_interest_expense_is_nan(feat):
    cf = base()
    for p in SB.DEBT_PARTS:
        strip(cf, p)
    for c in SB.DEBT_EVIDENCE:
        g(cf).pop(c, None)
    add(cf, "InterestExpense", "2023-09-30", 5.0, "2023-11-10", start="2023-07-01")
    f = run(cf)
    assert all(f[f"__b_reason_{p}"] == "debt_evidence_elsewhere" for p in SB.DEBT_PARTS) and nan(f[feat])


def test_explicit_zero_interest_is_not_debt_evidence():
    cf = base()
    for p in SB.DEBT_PARTS:
        strip(cf, p)
    for c in SB.DEBT_EVIDENCE:
        g(cf).pop(c, None)
    add(cf, "InterestExpense", "2023-09-30", 0.0, "2023-11-10", start="2023-07-01")
    assert run(cf)["no_debt"] == 1.0


# ---------------------------------------------------------------- integracija
def test_evidence_paths_identical_on_messy_company():
    cf = base()
    add(cf, "ShortTermInvestments", "2023-09-30", 1.0, "2023-11-10", unit="EUR")
    add(cf, "ShortTermInvestments", "2023-06-30", 2.0, "2023-08-10", accn="")
    add(cf, "NotesPayable", "2022-12-31", float("nan"), "2023-02-20")
    add(cf, "CommercialPaper", "2023-09-30", 3.0, "2023-11-10", start="2023-10-01")          # negaliojantis laikotarpis
    add(cf, "LineOfCredit", "2023-09-30", 4.0, None)                                          # be pateikimo datos – neįskaitoma
    for t in ("2016-12-31", "2019-06-30", T):
        assert SB.evidence_a(cf, t) == SB.evidence_b(cf, t)


def test_pipeline_columns_and_three_semantics_distinguishable():
    f = run(strip(base(), "sti"))
    for k in SB.FEATURES:
        assert k in f and k + SB.STRICT_A in f and k + SB.V62 in f and f"__b_status_{k}" in f
    for c in ("sti",) + SB.DEBT_PARTS:
        assert f[f"__b_comp_{c}"] in SB.STATUSES and f[f"__b_reason_{c}"]
    reg = json.load(open(R.OUT if hasattr(R, "OUT") else "v7_pit_clean/feature_registry.json"))
    for k in SB.FEATURES:
        assert reg["features"][k]["semantics"]["primary"] == "S2-B"
        assert set(reg["features"][k]["semantics"]["sensitivity"]) == {k + SB.STRICT_A, k + SB.V62}


def test_without_evidence_b_features_are_nan_not_zero():
    cfa, _ = A.asof_cf(base(), T)
    f = B.fact_features(B.series_t(cfa), T)
    assert all(nan(f[k]) and f[f"__b_status_{k}"] == "nan_no_evidence" for k in SB.FEATURES)


def test_dataset_and_interactions_unaffected_by_b():
    from v7_pit_clean import strict as ST
    assert not set(SB.FEATURES) & set(ST.INTER_STRICT)
    assert set(SB.FEATURES) <= set(ST.FACT_STRICT)


# ---------------------------------------------------------------- patikros (verify) invariantų logika
def test_verify_strict_invariant_reads_strictA_for_b_features():
    """B = 0 skola (visos dalys niekada nepateiktos, be skolos įrodymų), V6.2 = NaN – tai ne S2-A pažeidimas (A = `__strictA`)."""
    from v7_pit_clean import verify as VF
    cf = base()
    for p in SB.DEBT_PARTS:
        strip(cf, p)
    for c in SB.DEBT_EVIDENCE:
        g(cf).pop(c, None)
    f = run(cf)
    assert f["no_debt"] == 1.0 and nan(f["no_debt" + SB.V62]) and nan(f["no_debt" + SB.STRICT_A])
    res = {"strict_coverage": {}, "strict_invariant_fail": 0, "strict_examples": []}
    VF.strict_checks(res, f, 1, T)
    assert res["strict_invariant_fail"] == 0 and res["b_value_where_v62_nan"]["no_debt"] == 1
    # tikras A pažeidimas vis dar aptinkamas
    bad = dict(f, **{"no_debt" + SB.STRICT_A: 0.0})
    res2 = {"strict_coverage": {}, "strict_invariant_fail": 0, "strict_examples": []}
    VF.strict_checks(res2, bad, 1, T)
    assert res2["strict_invariant_fail"] == 1 and res2["strict_invariant_fail_by_feature"] == {"no_debt": 1}
