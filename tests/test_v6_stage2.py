"""V6.2 testai: formulės ↔ DM, PIT, PSI, klasteriai, zondai, užšaldymo taisyklės, Form 4, FRED, NT, H1 auditas, registras."""
import datetime as dt
import io
import json
import os
import zipfile

import numpy as np
import pandas as pd
import pytest

from v6 import dm_check as DMC
from v6 import features_v6 as FV
from v6 import form4 as F4
from v6 import formulas as F
from v6 import fred as FR
from v6 import h1_audit as H1
from v6 import nt_filings as NT
from v6 import profile as P
from v6 import registry as RG


def _rec(end, val, filed, tag="x"):
    return (end, val, filed, tag)


def _company(extra_late=False):
    """Sintetinė įmonė: metinės TTM reikšmės 2019-12-31 ir 2020-12-31, pateiktos 2020-02-20 / 2021-02-20."""
    ttm = {k: [_rec("2019-12-31", v0, "2020-02-20"), _rec("2020-12-31", v1, "2021-02-20")] for k, v0, v1 in (
        ("rev", 100.0, 150.0), ("gp", 40.0, 66.0), ("cogs", 60.0, 84.0), ("opinc", 10.0, 20.0), ("ni", 8.0, 15.0), ("cfo", 12.0, 25.0),
        ("capex", 4.0, 6.0), ("sbc", 1.0, 2.0), ("da", 3.0, 4.0), ("acq", 0.0, 5.0), ("buybacks", 1.0, 2.0), ("dividends", 0.5, 1.0))}
    inst = {k: [_rec("2019-12-31", v0, "2020-02-20"), _rec("2020-12-31", v1, "2021-02-20")] for k, v0, v1 in (
        ("assets", 200.0, 260.0), ("equity", 100.0, 120.0), ("debt", 50.0, 60.0), ("debt_cur", 5.0, 5.0), ("cash", 30.0, 40.0),
        ("receivables", 20.0, 33.0), ("inventory", 10.0, 12.0), ("deferred_rev", 8.0, 10.0))}
    inst["shares"] = [_rec("2020-02-01", 10.0, "2020-02-20"), _rec("2021-02-01", 11.0, "2021-02-20")]
    inst["public_float"] = [_rec("2020-06-30", 500.0, "2021-02-20")]
    q = {"rev": [_rec(f"2020-{m:02d}-{d}", 30.0 + i, "2020-12-01") for i, (m, d) in enumerate(((3, 31), (6, 30), (9, 30)))]}
    if extra_late:      # vėliau pateiktas pataisymas ir ateities laikotarpis – PIT turi jų nematyti
        ttm["rev"].append(_rec("2021-12-31", 999.0, "2022-02-20"))
        ttm["opinc"].append(_rec("2020-12-31", -50.0, "2022-03-01"))
        inst["cash"].append(_rec("2021-12-31", 1e6, "2022-02-20"))
    return {"ttm": ttm, "inst": inst, "q": q}


# ---------------------------------------------------------------- formulės ↔ DM
def test_formulas_edge_cases_match_dm_rules():
    assert F.ratio(1.0, 0) is None and F.ratio(1.0, -2.0) is None and F.ratio(None, 2.0) is None and F.ratio(float("nan"), 2) is None
    assert F.fcf(None, 1.0) is None and F.fcf(5.0, 2.0) == 3.0
    assert F.roic_proxy(10.0, (10.0, 0.0, 0.0, 20.0), (50.0, 0.0, 0.0, 0.0)) is None          # IC ≤ 0
    assert F.roic_proxy(10.0, (100.0, 0.0, 0.0, 0.0), None) is None                              # be ankstesnio balanso
    assert F.cash_conversion(5.0, -1.0) is None


def test_v6_formulas_equal_dm_engine_on_identical_inputs():
    A = FV.annual_inputs(_company(), dt.date(2021, 6, 30))
    assert A and A["end"] == "2020-12-31"
    res = DMC.compare(A)
    bad = {m: x for m, x in res.items() if x[0] != "match"}
    assert not bad, bad
    assert res["roic_proxy"][1] == pytest.approx(20.0 / ((145.0 + 125.0) / 2))


def test_dm_consistency_detects_missing_input_as_unavailable_in_both():
    s = _company()
    del s["inst"]["debt_cur"]
    A = FV.annual_inputs(s, dt.date(2021, 6, 30))
    res = DMC.compare(A)
    assert res["roic_proxy"][0] == "match" and res["roic_proxy"][1] is None


# ---------------------------------------------------------------- nauji požymiai ir PIT
def test_fund_features_values_and_missing_never_zero():
    f, prov = FV.fund_features(_company(), dt.date(2021, 6, 30))
    assert f["gp_assets"] == pytest.approx(66.0 / 230.0)
    assert f["accruals"] == pytest.approx((15.0 - 25.0) / 230.0)
    assert f["fcf_positive"] == 1.0 and f["runway_burn_y"] is None
    assert f["rpo_to_rev"] is None and f["margin_stab_5y"] is None          # nėra duomenų → None, ne 0
    assert f["rev_per_share_g"] == pytest.approx((150 / 11) / (100 / 10) - 1)
    assert "gp_assets" in prov and prov["gp_assets"][0][0] == "gp"


def test_fund_features_ignore_later_filings():
    t = dt.date(2021, 6, 30)
    a, _ = FV.fund_features(_company(False), t)
    b, _ = FV.fund_features(_company(True), t)
    assert a == b


def test_market_features_use_only_months_le_t():
    idx = pd.date_range("2015-01-31", periods=96, freq="ME")
    rng = np.random.default_rng(0)
    px = pd.DataFrame({"close": 10 * np.exp(np.cumsum(rng.normal(0, .05, 96))), "split": 0.0, "volume": 1e5}, index=idx)
    px["adjclose"] = px.close
    spy = px.copy()
    spy["adjclose"] = spy.close = 100 * np.exp(np.cumsum(rng.normal(0, .03, 96)))
    t = "2019-12-31"
    a = FV.market_features(None, px, t, 1e9, spy, {})
    b = FV.market_features(None, px[px.index <= t], t, 1e9, spy[spy.index <= t], {})
    assert a == b and a["beta36"] is not None and a["mom_12_1"] is not None
    px2 = px.copy()
    px2.loc[px2.index > t, "adjclose"] *= 5                                  # ateities kainos keičiasi → požymiai ne
    assert FV.market_features(None, px2, t, 1e9, spy, {}) == a


def test_interactions_nan_when_input_missing():
    df = pd.DataFrame({"rev_g": [0.2, np.nan], "fcf_margin": [0.1, 0.1], "ev_sales": [3.0, 3.0], "burn_to_cash": [0.0, 0.0],
                       "runway_burn_y": [np.nan, np.nan], "fcf_positive": [1.0, np.nan], "accruals": [0.01, 0.01]})
    o = FV.interactions(df)
    assert o.growth_x_profitable.iloc[0] == pytest.approx(0.2) and np.isnan(o.growth_x_profitable.iloc[1])
    assert o.burn_x_low_runway.iloc[0] == 0.0 and np.isnan(o.burn_x_low_runway.iloc[1])


def test_sic_at_uses_only_headers_le_t():
    h = {"5": {"current_sic": "1000", "history": [["2012-02-01", "3000"], ["2015-02-01", "2000"]]}}
    assert FV.sic_at(h, 5, "2014-12-31") == ("3000", "10k_header_le_t")
    assert FV.sic_at(h, 5, "2011-12-31") == ("1000", "current_sic_fallback")


# ---------------------------------------------------------------- profiliavimas
def test_psi_identical_near_zero_and_shift_large():
    rng = np.random.default_rng(1)
    a = rng.normal(size=5000)
    assert P.psi(a, rng.normal(size=5000))[0] < 0.02
    assert P.psi(a, rng.normal(2, 1, 5000))[0] > P.PSI_MAJOR
    b = rng.normal(size=5000).astype(float)
    b[:2500] = np.nan                                                          # aprėpties pokytis matomas tik su trūkumo intervalu
    full, vals = P.psi(a, b)
    assert full > P.PSI_MAJOR and vals < 0.05


def test_psi_profile_detects_post_break_only_feature():
    rows = []
    for y in range(2012, 2022):
        for i in range(200):
            rows.append({"year": y, "lease": (np.nan if y < 2019 else float(i)), "x": float(i)})
    d = pd.DataFrame(rows)
    p = P.psi_profile(d, ["lease", "x"])
    assert p["lease"]["post_break_only"] and p["lease"]["coverage_jumps_pp"][0][0] == 2019
    assert not p["x"]["post_break_only"] and p["x"]["drift"] == "stable"


def test_spearman_clusters_and_representative():
    rng = np.random.default_rng(2)
    x = rng.normal(size=2000)
    d = pd.DataFrame({"a": x, "b": 2 * x + 1, "c": x + rng.normal(0, .1, 2000), "z": rng.normal(size=2000)})
    d.loc[:300, "a"] = np.nan
    cl = P.spearman_clusters(d, ["a", "b", "c", "z"], ["a", "b", "c", "z"], {"a": 0.85, "b": 1.0, "c": 1.0, "z": 1.0})
    assert len(cl["clusters"]) == 1
    c = cl["clusters"][0]
    assert set(c["members"]) == {"a", "b", "c"} and c["representative"] == "b" and "a" in c["duplicates_of_representative"]


def test_within_year_auc_direction_free():
    d = pd.DataFrame({"year": [1] * 40 + [2] * 40, "y": ([0] * 20 + [1] * 20) * 2, "s": list(range(40)) + list(range(40, 0, -1))})
    a, raw = P.within_year_auc(d, "y", "s")
    assert a == 1.0 and raw == 0.5                                             # viena kryptimi 1, kita 0 → max(|·|) per metus


def test_freeze_rules_order_and_sets():
    reg = {"f_ok": {"kind": "fund"}, "f_pit": {"kind": "fund"}, "f_low": {"kind": "fund"}, "f_mkt": {"kind": "market"},
           "f_ins": {"kind": "insider", "source_status": "profiling_only"}, "acq_int": {"kind": "fund", "prior_exclusion": "x"},
           "f_mid": {"kind": "fund"}, "f_brk": {"kind": "fund"}}
    cov = {"f_ok": 0.9, "f_pit": 0.9, "f_low": 0.05, "f_mkt": 0.9, "f_ins": 0.5, "acq_int": 0.9, "f_mid": 0.4, "f_brk": 0.3}
    psi = {"f_brk": {"post_break_only": True, "coverage_jumps_pp": [(2019, 30.0)]}, "f_mid": {"coverage_jumps_pp": [(2018, 25.0)]}}
    st, sets = P.freeze(reg, {"f_pit"}, set(), cov, psi, {"clusters": []}, {"f_ok": {"flags": ["priced_vs_unpriced:missing"]}})
    assert st["f_pit"]["status"] == "excluded" and "E1" in st["f_pit"]["rules"]
    assert st["f_low"]["rules"] == ["E4"] and st["acq_int"]["rules"] == ["E3"] and st["f_brk"]["rules"] == ["E5"]
    assert st["f_ins"]["status"] == "profiling_only"
    assert st["f_mid"]["status"] == "candidate" and not st["f_mid"]["logit_eligible"] and {"R1", "R3"} <= set(st["f_mid"]["flags"])
    assert st["f_ok"]["logit_eligible"] and not st["f_ok"]["missing_indicator_allowed"] and "F1" in st["f_ok"]["flags"]
    assert "f_mkt" not in sets["fund_v6_tree"] and "f_mkt" in sets["all_v6_tree"]
    assert "f_ins" not in sets["all_v6_tree"] and sets["profiling_only"] == ["f_ins"]


def test_canonical_sha_stable_to_key_order():
    assert P.canonical_sha({"a": 1, "b": [1, 2]}) == P.canonical_sha({"b": [1, 2], "a": 1})


# ---------------------------------------------------------------- Form 4
def _form4_zip(path):
    sub = "ACCESSION_NUMBER\tFILING_DATE\tPERIOD_OF_REPORT\tISSUERCIK\tDOCUMENT_TYPE\n" \
          "A1\t15-JAN-2020\t\t7\t4\nA2\t20-MAR-2020\t\t7\t4/A\nA3\t01-FEB-2020\t\t8\t3\n"
    own = "ACCESSION_NUMBER\tRPTOWNERCIK\tRPTOWNER_RELATIONSHIP\nA1\t101\tDirector\nA2\t101\tDirector\nA3\t102\tTenPercentOwner\n"
    tr = "ACCESSION_NUMBER\tTRANS_CODE\tTRANS_SHARES\tTRANS_PRICEPERSHARE\tTRANS_DATE\n" \
         "A1\tP\t100\t10\t10-JAN-2020\nA2\tP\t100\t10\t10-JAN-2020\nA3\tS\t50\t5\t20-JAN-2020\n"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("SUBMISSION.tsv", sub)
        z.writestr("REPORTINGOWNER.tsv", own)
        z.writestr("NONDERIV_TRANS.tsv", tr)


def test_form4_parse_excludes_amendment_transactions_and_non_insiders(tmp_path):
    p = tmp_path / "q.zip"
    _form4_zip(p)
    f, t = F4.parse_quarter(str(p))
    assert len(f) == 3
    assert list(t.accession) == ["A1"] and t.value.iloc[0] == 1000


def test_form4_features_pit_and_missing():
    filings = pd.DataFrame({"accession": ["A1", "A2", "A9"], "filing_date": pd.to_datetime(["2020-01-15", "2020-03-20", "2021-03-01"]),
                            "cik": [7, 7, 9], "doc": ["4", "4/A", "4"]})
    tx = pd.DataFrame({"accession": ["A1", "AF"], "filing_date": pd.to_datetime(["2020-01-15", "2021-01-10"]), "cik": [7, 7],
                       "owner": ["101", "101"], "kind": ["buy", "sell"], "value": [1000.0, 5e6]})
    keys = pd.DataFrame({"cik": [7, 9, 11], "t": ["2020-12-31"] * 3, "public_float": [1e6, 1e6, 1e6]})
    o = F4.features(filings, tx, keys, dt.date(2010, 1, 1))
    assert o.loc[0, "f4_buy_n_12m"] == 1 and o.loc[0, "f4_sell_n_12m"] == 0           # 2021 pardavimas nematomas
    assert o.loc[0, "f4_net_value_pf_12m"] == pytest.approx(1000 / 1e6)
    assert o.loc[1].isna().all() and o.loc[2].isna().all()                            # pranešimų iki t nėra → NaN


# ---------------------------------------------------------------- FRED
def test_fred_value_at_respects_vintages_and_lag():
    obs = pd.DataFrame({"series_id": ["UNRATE"] * 3, "date": ["2015-11-01", "2015-11-01", "2015-12-01"], "value": [5.0, 5.1, 5.0],
                        "realtime_start": ["2015-12-04", "2016-01-08", "2016-01-08"], "realtime_end": ["2016-01-07", "9999-12-31", "9999-12-31"]})
    assert FR.value_at(obs, "UNRATE", "2015-12-31")[0] == 5.0                    # tik tuo metu galiojęs vintažas
    assert FR.value_at(obs, "UNRATE", "2016-02-01")[0] == 5.0 and FR.value_at(obs, "UNRATE", "2016-02-01")[1] == "2015-12-01"
    assert FR.value_at(obs, "UNRATE", "2015-12-01")[0] is None


def test_fred_rights_tags_and_usable():
    assert FR.rights_from_tags([{"name": "public domain: citation requested"}]) == "Public Domain: Citation Requested"
    assert FR.rights_from_tags([{"name": "copyrighted: pre-approval required"}]).startswith("Copyrighted")
    assert not FR.usable({"rights_verified": True, "rights_tag": "Copyrighted: Citation Required"})
    assert not FR.usable({"rights_verified": False, "rights_tag": "Public Domain: Citation Requested"})
    assert FR.usable({"rights_verified": True, "rights_tag": "Public Domain: Citation Requested"})


def test_fred_features_only_for_usable_series():
    obs = pd.DataFrame({"series_id": ["DGS10", "DGS3MO"], "date": ["2015-12-30", "2015-12-30"], "value": [2.3, 0.2],
                        "realtime_start": ["2015-12-31", "2015-12-31"], "realtime_end": ["9999-12-31"] * 2})
    meta = {"DGS10": {"rights_verified": True, "rights_tag": "Public Domain: Citation Requested"},
            "DGS3MO": {"rights_verified": True, "rights_tag": "Copyrighted: Citation Required"}}
    f = FR.features_for_dates(obs, meta, ["2015-12-31"])["2015-12-31"]["features"]
    assert f["macro_rate10"] == 2.3 and f["macro_rate3m"] is None and f["macro_term_spread"] is None


# ---------------------------------------------------------------- NT
def test_nt_features():
    nt = pd.DataFrame({"cik": [1, 1], "form": ["NT 10-K", "NT 10-Q"], "filing_date": pd.to_datetime(["2020-03-30", "2021-05-01"])})
    o = NT.features(nt, {1, 2}, pd.DataFrame({"cik": [1, 2, 3], "t": ["2020-12-31"] * 3}))
    assert list(o.iloc[0]) == [1.0, 1.0] and list(o.iloc[1]) == [0.0, 0.0] and o.iloc[2].isna().all()


# ---------------------------------------------------------------- H1 auditas
def test_h1_never_clean_and_windows():
    pt = H1.per_target()
    assert all(v["status"] in ("candidate_not_certified", "ineligible_window_incomplete") for t in pt.values() for v in t.values())
    assert H1.window_end("2023-12-31", 12, "business") == dt.date(2024, 12, 31) + dt.timedelta(days=120)
    assert H1.window_end("2024-12-31", 36, "price") == dt.date(2027, 12, 31)


def test_h1_audit_reads_only_headers(tmp_path, monkeypatch):
    d = tmp_path / "prediction_snapshots"
    d.mkdir()
    (d / "2023-12-31_future_cohort.csv").write_text("cik,p_x,r36\n1,0.5,SECRET\n")
    import hashlib
    sha = hashlib.sha256((d / "2023-12-31_future_cohort.csv").read_bytes()).hexdigest()
    (d / "manifest.json").write_text(json.dumps({"2023-12-31_future_cohort.csv": {"sha256": sha, "snapshot_date": "2023-12-31", "kind": "f"}}))
    s = H1.snapshots(str(d))
    assert s[0]["outcome_like_columns"] == ["r36"] and s[0]["sha256_ok"]
    assert "SECRET" not in json.dumps(s)


# ---------------------------------------------------------------- registras ir šaltiniai
def test_registry_complete_and_restrictions():
    reg = RG.build()
    need = ("origin", "group", "kind", "definition", "formula", "rationale", "source", "source_id", "pit_rule", "missing_policy", "history",
            "source_status")
    assert all(all(k in r for k in need) for r in reg.values())
    assert not [f for f in reg if "13f" in f.lower() or f.startswith(("inst_", "f13"))]
    assert reg["acq_int"]["prior_exclusion"]
    assert all(reg[f]["source_status"] == "profiling_only" for f in F4.FEATURES + FR.FEATURES)
    assert len([f for f, r in reg.items() if r["origin"] == "v5"]) == 107
    for f in RG.ALL_NEW_COMPUTED:
        assert f in reg, f


def test_v6_source_registry_valid():
    from v5 import data_sources as D
    reg = D.load(os.path.join(os.path.dirname(FV.__file__), "data_sources_v6.json"))
    assert D.problems(reg) == []
    for s in reg["sources"]:
        assert not D.public_output_allowed(reg, s["id"])
        assert s["rights"]["public_display"] == "NOT_APPROVED"


def test_frozen_feature_set_not_overwritten(tmp_path, monkeypatch):
    from v6 import run_v62 as R
    p = tmp_path / "feature_set_v6.json"
    p.write_text("{}")
    monkeypatch.setattr(R, "FROZEN", str(p))
    monkeypatch.setattr(R, "OUT", str(tmp_path))
    assert R.main() == 2 and p.read_text() == "{}"


def test_fred_vintage_csv_rejects_latest_version():
    ok, why = FR.parse_vintage_csv("observation_date,UNRATE\n2015-10-01,5.0\n2015-11-01,5.0\n", "2015-12-31")
    assert why == "ok" and len(ok) == 2
    bad, why = FR.parse_vintage_csv("observation_date,UNRATE\n2015-11-01,5.0\n2026-10-01,4.4\n", "2015-12-31")
    assert bad is None and "ne vintažas" in why
    assert FR.parse_vintage_csv("<html>", "2015-12-31")[0] is None
    v = ok.assign(series_id="UNRATE", realtime_start="2015-12-31", realtime_end="2015-12-31")
    meta = {"UNRATE": {"rights_verified": True, "rights_tag": "public domain: citation requested"}}
    f = FR.features_for_dates(v, meta, ["2015-12-31", "2016-12-31"])
    assert f["2015-12-31"]["features"]["macro_unrate"] == 5.0 and f["2016-12-31"]["features"]["macro_unrate"] is None
