"""C4 `pit_clean_v1` kelio testai (sintetiniai companyfacts duomenys). Sintetiniai testai NEĮRODO istorinių duomenų vientisumo –
jie tikrina taisykles; istorinis įrodymas – `out_c4/pit_verification_summary.json`.
Teigiami ir neigiami atvejai: prieš / lygiai / po t, nėra fakto, tikras 0, pataisymas, kelios sąvokos, vienetai, laikotarpiai,
YTD ir metiniai, ketvirtinės pajamos, tuščia ateities serija, įsigijimai, dublikatai, trūkstamas accession, nepilnas šaltinis,
8-K šaltinio spraga, FS&Notes be dokumentų, NT formos, sąveikų trūkumai, nepriklausomas apkarpymas (A = B), SHA atkuriamumas."""
import copy
import json
import math
import random

import numpy as np
import pandas as pd
import pytest

from v7_pit_clean import asof as A
from v7_pit_clean import build as B

T = "2023-12-31"


def fact(start, end, val, filed, accn=None, form="10-Q"):
    d = {"end": end, "val": val, "filed": filed, "accn": accn or f"{filed}-{end}-{val}", "form": form}
    if start:
        d["start"] = start
    return d


def company(extra=None, rev_filed_shift=0):
    """Įmonė su 2021–2023 m. ketvirtinėmis ir metinėmis pajamomis, CFO, capex, turtu (visi pateikti ≤ t)."""
    g = {"Revenues": {"units": {"USD": []}}, "NetCashProvidedByUsedInOperatingActivities": {"units": {"USD": []}},
         "PaymentsToAcquirePropertyPlantAndEquipment": {"units": {"USD": []}}, "Assets": {"units": {"USD": []}},
         "NetIncomeLoss": {"units": {"USD": []}}}
    q = [("01-01", "03-31", "05-10"), ("04-01", "06-30", "08-10"), ("07-01", "09-30", "11-10")]
    for y, base in ((2021, 100.0), (2022, 120.0), (2023, 150.0)):
        for i, (s, e, f) in enumerate(q):
            g["Revenues"]["units"]["USD"].append(fact(f"{y}-{s}", f"{y}-{e}", base + i, f"{y}-{f}"))
            if i:                                                                         # YTD (6 ir 9 mėn.), kaip 10-Q
                g["Revenues"]["units"]["USD"].append(fact(f"{y}-01-01", f"{y}-{e}", sum(base + j for j in range(i + 1)), f"{y}-{f}"))
        if y < 2023:
            g["Revenues"]["units"]["USD"].append(fact(f"{y}-01-01", f"{y}-12-31", 4 * base + 6, f"{y + 1}-02-20", form="10-K"))
            g["NetCashProvidedByUsedInOperatingActivities"]["units"]["USD"].append(fact(f"{y}-01-01", f"{y}-12-31", 50.0, f"{y + 1}-02-20", form="10-K"))
            g["PaymentsToAcquirePropertyPlantAndEquipment"]["units"]["USD"].append(fact(f"{y}-01-01", f"{y}-12-31", 10.0, f"{y + 1}-02-20", form="10-K"))
            g["NetIncomeLoss"]["units"]["USD"].append(fact(f"{y}-01-01", f"{y}-12-31", 20.0, f"{y + 1}-02-20", form="10-K"))
        g["Assets"]["units"]["USD"].append(fact(None, f"{y}-09-30", 1000.0, f"{y}-11-10"))
    cf = {"facts": {"us-gaap": g, "dei": {}}}
    if extra:
        for tag, arr in extra.items():
            cf["facts"]["us-gaap"].setdefault(tag, {"units": {"USD": []}})["units"]["USD"].extend(arr)
    return cf


def feats(cf, t=T):
    cfa, _ = A.asof_cf(cf, t)
    return B.fact_features(B.series_t(cfa), t)


# ---------------------------------------------------------------- PIT sluoksnis
def test_eligibility_before_at_after_t_and_reasons():
    cf = {"facts": {"us-gaap": {"Assets": {"units": {"USD": [
        fact(None, "2023-09-30", 1.0, "2023-11-10", "a"), fact(None, "2023-09-30", 2.0, "2023-12-31", "b"),
        fact(None, "2023-09-30", 3.0, "2024-01-02", "c"), fact(None, "2024-03-31", 4.0, "2023-12-30", "d")]}}}}}
    lin = []
    out, cnt = A.asof_cf(cf, T, lineage=lin)
    arr = out["facts"]["us-gaap"]["Assets"]["units"]["USD"]
    assert [f["accn"] for f in arr] == ["b"]                                         # lygiai t – tinkamas; latest ≤ t
    dec = {x[6]: x[8] for x in lin}
    assert dec == {"a": "superseded", "b": "selected", "c": "rejected:filed_after_t", "d": "rejected:period_after_t"}
    assert cnt["selected"] == 1 and cnt["rejected:filed_after_t"] == 1


def test_restatement_after_t_never_used_latest_before_t_used():
    base = [fact("2022-01-01", "2022-12-31", 100.0, "2023-02-20", "orig", "10-K")]
    before = fact("2022-01-01", "2022-12-31", 110.0, "2023-06-01", "rest1", "10-K/A")
    after = fact("2022-01-01", "2022-12-31", 999.0, "2024-03-01", "rest2", "10-K/A")
    cf = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": base + [before, after]}}}}}
    out, _ = A.asof_cf(cf, T)
    assert [f["accn"] for f in out["facts"]["us-gaap"]["Revenues"]["units"]["USD"]] == ["rest1"]
    out0, _ = A.asof_cf(cf, "2023-03-31")
    assert [f["accn"] for f in out0["facts"]["us-gaap"]["Revenues"]["units"]["USD"]] == ["orig"]


@pytest.mark.parametrize("bad,reason", [
    ({"end": None}, "rejected:invalid_period"), ({"filed": "2023-xx"}, "rejected:invalid_period"),
    ({"start": "2023-12-01", "end": "2023-01-01"}, "rejected:invalid_period"), ({"accn": ""}, "rejected:unverified_source"),
    ({"form": None}, "rejected:unverified_source")])
def test_invalid_and_unverified_rejected(bad, reason):
    f = {**fact("2023-01-01", "2023-03-31", 1.0, "2023-05-01", "x"), **bad}
    cf = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": [f]}}}}}
    lin = []
    out, cnt = A.asof_cf(cf, T, lineage=lin)
    assert cnt[reason] == 1 and not out["facts"] and lin[0][8] == reason
    assert A.truncate_independent(cf, T) == {"facts": {}}


def test_units_eur_and_pure_rejected_for_us_gaap_shares_kept():
    cf = {"facts": {"us-gaap": {"Revenues": {"units": {"EUR": [fact("2023-01-01", "2023-03-31", 5.0, "2023-05-01")],
                                                       "USD": [fact("2023-01-01", "2023-03-31", 6.0, "2023-05-01")]}},
                                "CommonStockSharesOutstanding": {"units": {"shares": [fact(None, "2023-09-30", 7.0, "2023-11-01")]}}},
                    "dei": {"EntityNumberOfEmployees": {"units": {"pure": [fact(None, "2023-06-30", 8.0, "2023-08-01")]}}}}}
    out, cnt = A.asof_cf(cf, T)
    assert cnt["rejected:unit"] == 1 and "EUR" not in out["facts"]["us-gaap"]["Revenues"]["units"]
    assert "shares" in out["facts"]["us-gaap"]["CommonStockSharesOutstanding"]["units"] and "pure" in out["facts"]["dei"]["EntityNumberOfEmployees"]["units"]


def test_duplicates_and_independent_truncation_equal_on_random_cases():
    rng = random.Random(7)
    for _ in range(60):
        arr = []
        for _ in range(rng.randint(0, 25)):
            e = f"20{rng.randint(21, 24)}-{rng.choice(['03-31', '06-30', '09-30', '12-31'])}"
            fl = f"20{rng.randint(21, 25)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
            arr.append(fact(e[:4] + "-01-01" if rng.random() < .5 else None, e, float(rng.randint(-5, 5)), fl,
                            rng.choice(["a1", "a2", "a3", "", "a4"]), rng.choice(["10-Q", "10-K", None])))
        cf = {"facts": {"us-gaap": {"Revenues": {"units": {rng.choice(["USD", "EUR"]): arr}}, "Assets": {"units": {"USD": copy.deepcopy(arr)}}}}}
        a, _ = A.asof_cf(cf, T)
        b = A.truncate_independent(cf, T)
        assert A.canonical(a) == A.canonical(b)
        assert A.max_filed(a) is None or A.max_filed(a) <= T


def test_sha_digest_reproducible_and_order_invariant():
    cf = company()
    d1 = A.digest(A.asof_cf(cf, T)[0])
    cf2 = copy.deepcopy(cf)
    for node in cf2["facts"]["us-gaap"].values():
        for arr in node["units"].values():
            arr.reverse()
    assert d1 == A.digest(A.asof_cf(cf2, T)[0]) == A.digest(A.truncate_independent(cf, T))


# ---------------------------------------------------------------- serijos ir požymiai
def test_series_ytd_annual_quarterly_and_provenance():
    cfa, _ = A.asof_cf(company(), T)
    s = B.series_t(cfa)
    assert B.series_provenance_ok(s, T)
    ends = [x[0] for x in s["q"]["rev"]]
    assert "2023-09-30" in ends and "2022-12-31" in ends                                # 4 ketv. išvestas iš metinio − 3 ketv.
    assert any(x[0] == "2023-09-30" for x in s["ttm"]["rev"])                           # TTM iš metinio + YTD − ankstesnis YTD / 4 ketv.
    f = B.fact_features(s, T)
    assert f["__status"] == "ok" and f["n_quarters_hist"] == len(set(ends))


def test_empty_future_only_series_removed_eq_issue_nan_not_zero():
    future = [fact("2024-01-01", "2024-12-31", 50.0, "2025-02-20", form="10-K")]
    f = feats(company({"ProceedsFromIssuanceOfCommonStock": future}))
    assert math.isnan(f["eq_issue_assets"]) and f["__status_eq_issue_assets"] == "missing_no_facts"
    assert math.isnan(f["eq_issue_assets__prior0"])                                    # ateities faktas niekada nevirsta 0
    s = B.series_t(A.asof_cf(company({"ProceedsFromIssuanceOfCommonStock": future}), T)[0])
    assert "eq_issue" not in s["ttm"]


def test_frozen_builder_empty_series_is_cleaned():
    only_ytd = [fact("2023-01-01", "2023-06-30", 5.0, "2023-08-10")]                   # yra faktas, bet TTM neišvedamas
    cfa, _ = A.asof_cf(company({"ProceedsFromIssuanceOfCommonStock": only_ytd}), T)
    from v3 import xbrl as XB
    raw = XB.company_series(cfa)
    assert raw["ttm"].get("eq_issue") == []                                             # užšaldytas kūrėjas sukuria tuščią seriją
    f = B.fact_features(B.strict_cleanup(raw), T)
    assert math.isnan(f["eq_issue_assets"])
    frozen = B.fact_features(raw, T, clean=False)
    assert frozen["eq_issue_assets"] == 0.0                                             # V6.2 defekto atkūrimas (992 eilučių tipas)


def test_eq_issue_genuine_zero_value_and_prior_variant():
    zero = [fact("2022-01-01", "2022-12-31", 0.0, "2023-02-20", form="10-K")]
    f = feats(company({"ProceedsFromIssuanceOfCommonStock": zero}), "2023-03-31")
    assert f["eq_issue_assets"] == 0.0 and f["__status_eq_issue_assets"] == "value_zero"
    val = [fact("2022-01-01", "2022-12-31", 100.0, "2023-02-20", form="10-K")]
    assert feats(company({"ProceedsFromIssuanceOfCommonStock": val}), "2023-03-31")["eq_issue_assets"] == pytest.approx(0.1)
    prior = [fact("2021-01-01", "2021-12-31", 30.0, "2022-02-20", form="10-K")]
    g = feats(company({"ProceedsFromIssuanceOfCommonStock": prior}), "2023-03-31")
    assert math.isnan(g["eq_issue_assets"]) and g["__status_eq_issue_assets"] == "missing_no_period" and g["eq_issue_assets__prior0"] == 0.0


def test_acq_int_historical_acquisition_and_future_ignored():
    past = [fact("2022-01-01", "2022-12-31", 40.0, "2023-02-20", form="10-K")]
    f = feats(company({"PaymentsToAcquireBusinessesNetOfCashAcquired": past}), "2023-03-31")
    assert f["acq_int"] > 0
    fut = [fact("2023-01-01", "2023-12-31", 40.0, "2024-02-20", form="10-K")]
    assert math.isnan(feats(company({"PaymentsToAcquireBusinessesNetOfCashAcquired": fut}), "2023-03-31")["acq_int"])


def test_n_quarters_hist_nan_when_all_revenue_filed_after_t():
    cf = company()
    f_early = feats(cf, "2021-03-31")                                                    # nė vienas pajamų faktas dar nepateiktas
    assert f_early.get("__status") in ("no_ttm_series", "no_revenue_at_t") or math.isnan(f_early["n_quarters_hist"])
    f_frozen = B.fact_features(B.series_t(A.asof_cf(cf, T)[0]), T)
    assert f_frozen["n_quarters_hist"] >= 1


def test_incomplete_source_no_us_gaap():
    assert B.series_t({"facts": {"dei": {}}}) is None
    assert B.fact_features(None, T)["__status"] == "no_ttm_series"


def test_model_fact_features_independent_of_mcap_sentinel():
    cfa, _ = A.asof_cf(company(), T)
    s = B.series_t(cfa)
    a, b = B.fact_features(s, T, mcap=B.MCAP_SENTINEL), B.fact_features(s, T, mcap=B.MCAP_SENTINEL_2)
    fl = json.load(open("out_v6/h1_models/feature_lists.json"))
    M = {f for v in fl.values() for f in v["features"]}
    diff = {k for k in a if k in M and not ((isinstance(a[k], float) and math.isnan(a[k]) and math.isnan(b[k])) or a[k] == b[k])}
    assert not diff


# ---------------------------------------------------------------- 8-K, NT, FS&Notes, sąveikos
def test_k8_cik_missing_in_source_is_nan_not_zero():
    ev = pd.DataFrame({"cik": [1, 1], "filing_date": pd.to_datetime(["2023-03-01", "2024-02-01"]), "items": [["1.01"], ["5.02"]],
                       "amendment": [False, False]})
    keys = pd.DataFrame({"cik": [1, 2], "t": [T, T]})
    E = B.k8_clean(ev, keys, seen_ciks={1})
    assert E.loc[0, "k8_total_365d"] == 1.0 and E.loc[0, "k8_agreement_365d"] == 1.0  # 2024 m. pranešimas nematomas
    assert E.loc[1].isna().all()                                                       # CIK 2 šaltinyje nėra → NaN
    E2 = B.k8_clean(ev, keys, seen_ciks={1, 2})
    assert E2.loc[1, "k8_total_365d"] == 0.0                                           # šaltinyje yra, įvykių nėra → 0


def test_nt_form_classification_and_future_ignored():
    nt = pd.DataFrame({"cik": [1, 1, 1], "form": ["NT 10-K", "NT 10-Q", "NT 10-K"],
                       "filing_date": pd.to_datetime(["2023-03-31", "2023-08-14", "2024-03-30"])})
    keys = pd.DataFrame({"cik": [1, 2], "t": [T, T]})
    N = B.nt_clean(nt, {1}, keys)
    assert list(N.loc[0]) == [1.0, 2.0] and N.loc[1].isna().all()


def test_fsn_missing_documents_nan_variant():
    filings = pd.DataFrame({"cik": [1], "adsh": ["x"], "form": ["10-K"], "filed": pd.to_datetime(["2023-03-01"]), "period": pd.to_datetime(["2022-12-31"]),
                            "rev_top1_pct": [0.3], "rev_n_ge10": [1], "rev_named_sum": [0.3], "rev_unnamed_max": [np.nan], "ar_top1_pct": [np.nan],
                            "disclosure": [True], "any_conc_item": [True]})
    keys = pd.DataFrame({"cik": [1, 2], "t": [T, T]})
    C = B.fsn_clean(filings, keys)
    assert C.loc[0, "conc_disclosed"] == 1.0 and C.loc[1, "conc_status"] == "no_data"
    # S2 (savininkas, 2026-12-11): pagrindinė no_data → NaN; užšaldyta semantika (no_data → 0) – `__v62sem`
    assert math.isnan(C.loc[1, "conc_disclosed"]) and math.isnan(C.loc[1, "conc_disclosed__nan_nodata"])
    assert C.loc[1, "conc_disclosed__v62sem"] == 0.0 and C.loc[0, "conc_disclosed__v62sem"] == 1.0
    assert math.isnan(C.loc[1, "conc_rev_top1"])


def test_interactions_missingness_propagates():
    df = pd.DataFrame({"rev_g": [0.2, np.nan, 0.2], "fcf_margin": [0.1, 0.1, np.nan], "accruals": [0.05, 0.05, np.nan],
                       "burn_to_cash": [np.nan, 1.0, 0.0], "runway_burn_y": [np.nan, 1.0, np.nan], "fcf_positive": [np.nan, 0.0, 1.0]})
    I = B.interactions(df)
    assert I.loc[0, "growth_x_profitable"] == pytest.approx(0.2) and math.isnan(I.loc[1, "growth_x_profitable"])
    assert math.isnan(I.loc[2, "growth_x_profitable"]) and math.isnan(I.loc[2, "accruals_x_growth"])
    assert math.isnan(I.loc[0, "burn_x_low_runway"])                                   # trūksta įvesčių → NaN, ne 0


def test_registry_covers_all_115_model_features():
    reg = json.load(open("v7_pit_clean/feature_registry.json"))
    fl = json.load(open("out_v6/h1_models/feature_lists.json"))
    M = {f for v in fl.values() for f in v["features"]}
    assert set(reg["features"]) == M and len(M) == 115
    req = {"formula", "source", "module", "xbrl_concepts", "unit", "period", "filing_rule", "period_end_rule", "restatement", "missing", "zero",
           "not_applicable", "dependencies", "provenance", "tests", "status"}
    for f, r in reg["features"].items():
        assert req <= set(r), f
        assert r["status"] in {"IMPLEMENTED", "IMPLEMENTED_DECISION_REQUIRED", "BLOCKED"}
