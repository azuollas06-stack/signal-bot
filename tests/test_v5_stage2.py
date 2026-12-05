"""V5 2 etapo testai: FS&Notes koncentracija, 8-K požymiai, V5 XBRL požymiai, tikslai, walk-forward embargo, metrikos, strategijos."""
import datetime as dt
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from v5 import event_features as EF  # noqa: E402
from v5 import features_v5 as F5  # noqa: E402
from v5 import fsn_concentration as FC  # noqa: E402
from v5 import models_s2 as M  # noqa: E402
from v5 import strategies as STR  # noqa: E402
from v5 import targets as TG  # noqa: E402

CUST = "ConcentrationRiskByBenchmark=RevenueFromContractWithCustomerBenchmarkMember;ConcentrationRiskByType=CustomerConcentrationRiskMember;MajorCustomersAxis={}"
AR = "ConcentrationRiskByBenchmark=AccountsReceivableBenchmarkMember;ConcentrationRiskByType=CreditConcentrationRiskMember;MajorCustomersAxis=CustomerAMember"


def _sub(*adsh, form="10-K"):
    return pd.DataFrame([{"adsh": a, "cik": "1", "form": form, "sic": "3674", "filed": "20200301", "period": "20191231", "accepted": None}
                         for a in adsh])


def _num(rows):
    df = pd.DataFrame(rows, columns=["adsh", "tag", "segments", "value", "qtrs_i", "n_dim"])
    return df


# ---------------------------------------------------------------- FS&Notes
def test_fsn_revenue_and_receivable_concentration_are_separate():
    num = _num([("a", "ConcentrationRiskPercentage1", CUST.format("CustomerAMember"), "0.35", 4, 3),
                ("a", "ConcentrationRiskPercentage1", AR, "0.60", 0, 3)])
    r = FC.summarize_filings(_sub("a"), num).iloc[0]
    assert r.rev_top1_pct == pytest.approx(0.35) and r.ar_top1_pct == pytest.approx(0.60)
    assert r.disclosure


def test_fsn_multiple_customers_and_no_double_counting():
    num = _num([("a", "ConcentrationRiskPercentage1", CUST.format("CustomerAMember"), "0.30", 4, 3),
                ("a", "ConcentrationRiskPercentage2", CUST.format("CustomerAMember"), "0.30", 4, 3),   # tas pats klientas, kita žyma
                ("a", "ConcentrationRiskPercentage1", CUST.format("CustomerAMember"), "0.28", 1, 3),   # ketvirčio reikšmė – mažiau ketv.
                ("a", "ConcentrationRiskPercentage1", CUST.format("CustomerBMember"), "0.12", 4, 3),
                ("a", "ConcentrationRiskPercentage1", CUST.format("CustomerCMember"), "0.05", 4, 3)])
    r = FC.summarize_filings(_sub("a"), num).iloc[0]
    assert r.rev_top1_pct == pytest.approx(0.30)
    assert r.rev_n_ge10 == 2
    assert r.rev_named_sum == pytest.approx(0.47)


def test_fsn_amount_converted_and_percentage_takes_precedence():
    num = _num([("a", "Revenues", None, "1000", 4, 0),
                ("a", "Revenues", "MajorCustomersAxis=CustomerAMember", "400", 4, 1),
                ("b", "Revenues", None, "1000", 4, 0),
                ("b", "Revenues", "MajorCustomersAxis=CustomerAMember", "400", 4, 1),
                ("b", "ConcentrationRiskPercentage1", CUST.format("CustomerAMember"), "0.41", 4, 3)])
    r = FC.summarize_filings(_sub("a", "b"), num).set_index("adsh")
    assert r.loc["a", "rev_top1_pct"] == pytest.approx(0.40) and r.loc["a", "n_amount_items"] == 1
    assert r.loc["b", "rev_top1_pct"] == pytest.approx(0.41) and r.loc["b", "n_amount_items"] == 0


def test_fsn_percentage_scaling_and_invalid():
    assert FC.scale_pct("0.2") == (0.2, False)
    assert FC.scale_pct("35") == (0.35, True)
    assert FC.scale_pct("250")[0] is None and FC.scale_pct("x")[0] is None


def test_fsn_missing_is_never_zero():
    r = FC.summarize_filings(_sub("a"), _num([])).iloc[0]
    assert np.isnan(r.rev_top1_pct) and np.isnan(r.rev_n_ge10) and not r.disclosure


def _filings():
    return pd.DataFrame([
        {"cik": 1, "adsh": "k1", "form": "10-K", "filed": pd.Timestamp("2019-03-01"), "disclosure": True, "rev_top1_pct": 0.3, "rev_n_ge10": 1,
         "rev_named_sum": 0.3, "rev_unnamed_max": np.nan, "ar_top1_pct": np.nan},
        {"cik": 1, "adsh": "k2", "form": "10-K", "filed": pd.Timestamp("2020-03-01"), "disclosure": True, "rev_top1_pct": 0.5, "rev_n_ge10": 2,
         "rev_named_sum": 0.6, "rev_unnamed_max": np.nan, "ar_top1_pct": 0.4},
        {"cik": 2, "adsh": "k3", "form": "10-K", "filed": pd.Timestamp("2019-03-01"), "disclosure": False, "rev_top1_pct": np.nan, "rev_n_ge10": np.nan,
         "rev_named_sum": np.nan, "rev_unnamed_max": np.nan, "ar_top1_pct": np.nan}])


def test_fsn_features_point_in_time_and_status():
    keys = pd.DataFrame({"cik": [1, 1, 2, 3, 1], "t": ["2019-12-31", "2020-02-28", "2019-12-31", "2019-12-31", "2023-12-31"]})
    f = FC.features(_filings(), keys)
    assert f.conc_rev_top1.iloc[0] == pytest.approx(0.3)       # 2020 m. ataskaita dar nepateikta
    assert f.conc_rev_top1.iloc[1] == pytest.approx(0.3)
    assert list(f.conc_status) == ["disclosed", "disclosed", "filed_no_disclosure", "no_data", "no_data"]   # paskutinis – per senas
    assert f.loc[f.conc_status != "disclosed", "conc_rev_top1"].isna().all()


# ---------------------------------------------------------------- 8-K
def _ev():
    return pd.DataFrame({"cik": [1, 1, 1, 1], "filing_date": pd.to_datetime(["2019-01-10", "2019-11-01", "2020-01-05", "2019-12-01"]),
                         "items": [("1.01",), ("1.03", "5.02"), ("1.01",), ("4.02",)], "amendment": [False, False, False, True]})


def test_event_features_pit_windows_and_amendments():
    E = EF.compute(_ev(), pd.DataFrame({"cik": [1, 2], "t": ["2019-12-31", "2019-12-31"]}))
    r = E.iloc[0]
    assert r.k8_bankruptcy_90d == 1 and r.k8_agreement_365d == 1 and r.k8_agreement_90d == 0
    assert r.k8_non_reliance_365d == 0                           # 8-K/A neskaičiuojamas
    assert r.k8_total_365d == 2 and r.k8_any_3y == 1
    assert r.k8_officer_change_365d == 1 and r.k8_neutral_365d == 1 and r.k8_negative_severe_365d == 1
    assert r.k8_days_since_bankruptcy == (pd.Timestamp("2019-12-31") - pd.Timestamp("2019-11-01")).days
    assert np.isnan(E.iloc[1].k8_days_since_bankruptcy) and E.iloc[1].k8_any_3y == 0    # niekada ≠ 0 dienų


def test_event_features_ignore_future_filings():
    ev = _ev()
    keys = pd.DataFrame({"cik": [1], "t": ["2019-12-31"]})
    a = EF.compute(ev, keys)
    b = EF.compute(ev[ev.filing_date <= "2019-12-31"], keys)
    pd.testing.assert_frame_equal(a, b)


def test_officer_change_is_neutral_not_signed():
    assert "5.02" in EF.TONE["neutral"]
    assert all("5.02" not in v for k, v in EF.TONE.items() if k != "neutral")


# ---------------------------------------------------------------- V5 XBRL požymiai
def _facts():
    return {"ttm": {"rev": [("2018-12-31", 100.0, "2019-02-15", "Revenues"), ("2019-12-31", 120.0, "2020-02-15", "Revenues")],
                    "ni": [("2017-12-31", 8.0, "2018-02-15", "x"), ("2018-12-31", 10.0, "2019-02-15", "x"), ("2019-12-31", 15.0, "2020-02-15", "x")],
                    "cfo": [("2018-12-31", 12.0, "2019-02-15", "x"), ("2019-12-31", 30.0, "2020-02-15", "x")]},
            "q": {"opinc": [(f"2018-{m:02d}-28", v, f"2018-{m + 1:02d}-20", "x") for m, v in ((3, 1.0), (6, -1.0), (9, 2.0))] +
                  [("2018-12-31", 3.0, "2019-02-15", "x")]},
            "inst": {"assets": [("2018-12-31", 200.0, "2019-02-15", "x")], "lease_liab": [("2018-12-31", 20.0, "2019-02-15", "x")],
                     "debt_due_12m": [("2018-12-31", 5.0, "2019-02-15", "x")]}}


def test_extra5_values_and_pit():
    t = dt.date(2019, 12, 31)
    e = F5.extra5(_facts(), t, {"cash": 10.0, "debt": 0.0})
    assert e["ni_g"] == pytest.approx(10 / 8 - 1) and e["cash_conv"] == pytest.approx(1.2)
    assert e["op_consistency"] == pytest.approx(0.75) and e["lease_to_assets"] == pytest.approx(0.1)
    assert e["debt_due12_to_cash"] == pytest.approx(0.5) and e["no_debt"] == 1.0
    e2 = F5.extra5(_facts(), dt.date(2020, 12, 31), {"cash": None, "debt": None})
    assert e2["ni_g"] == pytest.approx(0.5)                     # 2019 duomenys žinomi tik nuo 2020-02
    assert np.isnan(e2["no_debt"]) and np.isnan(e2["debt_due12_to_cash"])   # trūksta ≠ 0


def test_extra5_negative_income_gives_nan():
    f = _facts()
    f["ttm"]["ni"][1] = ("2018-12-31", -3.0, "2019-02-15", "x")
    e = F5.extra5(f, dt.date(2019, 12, 31), {"cash": 1.0, "debt": 1.0})
    assert np.isnan(e["ni_g"]) and np.isnan(e["cash_conv"])


def test_feature_registry_complete_and_no_labels():
    for n, r in F5.REG.items():
        assert all(r.get(k) for k in ("definition", "formula", "source", "availability", "missing_policy")), n
    labels = set(TG.HORIZON_YEARS) | set(TG.RETURN) | {"r36", "r60", "r84", "biz_ratio", "biz_g4", "exit36_type"}
    assert not set(F5.SETS["all"]) & labels
    assert not set(F5.SETS["fund"]) & set(F5.MARKET)          # be kainų – tinka įmonėms be kainų
    assert "acq_int" not in F5.SETS["all"]


# ---------------------------------------------------------------- tikslai
def _px(start="2014-01-01", end="2020-12-01", f=lambda i: 10.0):
    idx = pd.date_range(start, end, freq="MS")
    v = [f(i) for i in range(len(idx))]
    return pd.DataFrame({"adjclose": v, "close": v}, index=idx)


def test_return_labels_statuses():
    cut = pd.Timestamp("2020-11-01")
    iv = {"start": "2000-01-01", "end": None, "exit": None}
    lab = TG.return_labels(_px(f=lambda i: 10.0 * (1.03 ** i)), dt.date(2015, 12, 31), iv, cut)
    assert lab["r2x36_status"] == "complete" and lab["r2x36"] == 1.0 and lab["severe36"] == 0.0
    assert lab["r10x84_status"] == "incomplete_window" and np.isnan(lab["r10x84"])
    iv2 = {"start": "2000-01-01", "end": "2017-06-30", "exit": "bankrupt"}
    lab2 = TG.return_labels(_px(end="2017-05-01"), dt.date(2015, 12, 31), iv2, cut)
    assert lab2["r2x36_status"] == "exit_in_window" and np.isnan(lab2["r2x36"]) and np.isnan(lab2["severe36"])
    lab3 = TG.return_labels(_px(end="2017-05-01"), dt.date(2015, 12, 31), iv, cut)
    assert lab3["r2x36_status"] == "price_gap"


def test_return_label_never_uses_unfinished_month():
    px = _px(end="2020-12-01", f=lambda i: 10.0 * (1.05 ** i))
    lab = TG.return_labels(px, dt.date(2017, 12, 31), {"start": "2000-01-01", "end": None}, pd.Timestamp("2020-11-01"))
    assert lab["r2x36_status"] == "incomplete_window" and np.isnan(lab["r2x36"])


def test_sec_outcomes_keep_exit_types_separate():
    today = dt.date(2026, 12, 5)
    t = dt.date(2018, 12, 31)
    acq = TG.sec_outcomes({"end": "2020-05-01", "exit": "acquired"}, t, today)
    assert acq["exit36_type"] == "acquired" and acq["distress36"] == 0.0 and acq["bk36"] == 0.0 and acq["acquired36"] == 1.0
    oth = TG.sec_outcomes({"end": "2020-05-01", "exit": "delisted_other"}, t, today)
    assert oth["distress36"] == 1.0 and oth["bk36"] == 0.0
    unk = TG.sec_outcomes({"end": "2020-05-01", "exit": "unknown"}, t, today)
    assert np.isnan(unk["distress36"]) and np.isnan(unk["bk36"])            # nežinoma ≠ 0
    late = TG.sec_outcomes({"end": None, "exit": None}, dt.date(2024, 12, 31), today)
    assert late["sec36_status"] == "incomplete_window" and np.isnan(late["bk36"])
    ok = TG.sec_outcomes({"end": None, "exit": None}, t, today)
    assert ok["exit36_type"] == "none" and ok["bk36"] == 0.0


# ---------------------------------------------------------------- walk-forward
def _panel(n=120, years=range(2012, 2022), seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for y in years:
        x = rng.normal(size=n)
        rows.append(pd.DataFrame({"cik": np.arange(n), "year": y, "x": x, "z": np.where(rng.random(n) < 0.2, np.nan, rng.normal(size=n)),
                                  "y": (x + rng.normal(scale=1.0, size=n) > 0.8).astype(float), "mcap": rng.lognormal(20, 1, n),
                                  "szq": rng.integers(0, 5, n), "sector": "Tech"}))
    return pd.concat(rows, ignore_index=True)


def test_walk_forward_embargo_no_overlap_and_no_holdout():
    df = _panel(years=range(2012, 2024))
    for emb in (2, 3, 5):
        for Y in range(2015, 2022):
            tr = M.train_rows(df, "y", Y, emb)
            assert len(tr) == 0 or (tr.year.max() <= Y - emb and (tr.year <= 2021).all())
    o, info = M.walk_forward(df, "y", ["x", "z"], [2016, 2017, 2022], 3, {"random": lambda te: np.zeros(len(te))}, min_pos=5)
    assert set(o.year) == {2016, 2017}                         # 2022 – niekada
    assert info[2017]["train_years"] == "2012–2014"


def test_missing_values_not_zero_in_linear_prep():
    df = _panel()
    p = M.Prep(["x", "z"], "logit").fit(df)
    assert "z" in p.flags and p.med["z"] == pytest.approx(df.z.median())
    te = pd.DataFrame({"x": [0.0], "z": [np.nan]})
    Z = p._fill(M._clip(te))
    assert Z["z"].iloc[0] == pytest.approx(df.z.median()) and Z["z_na"].iloc[0] == 1.0


def test_models_deterministic_and_metrics():
    df = _panel()
    o1, _ = M.walk_forward(df, "y", ["x", "z"], [2017, 2018], 3, {"random": lambda te: np.random.default_rng(1).random(len(te))}, min_pos=5)
    o2, _ = M.walk_forward(df, "y", ["x", "z"], [2017, 2018], 3, {"random": lambda te: np.random.default_rng(1).random(len(te))}, min_pos=5)
    np.testing.assert_allclose(o1.p_hgb, o2.p_hgb)
    np.testing.assert_allclose(o1.p_l1, o2.p_l1)
    m = M.metrics(o1, "p_logit", "y", prob=True)
    assert m["auc"] > 0.6 and 0 <= m["pr_auc"] <= 1 and len(m["calibration"]["bins"]) == 10
    c = m["top10"]["confusion"]
    assert c["tp"] + c["fp"] + c["fn"] + c["tn"] == m["n"]
    b = M.bootstrap_diff(o1, "p_logit", "p_random", "y", n=100)
    assert b["auc_diff"]["ci95"][0] > 0


def test_auc_known_values_and_holm():
    assert M.auc([0, 0, 1, 1], [0.1, 0.2, 0.3, 0.4]) == 1.0
    assert M.auc([0, 1, 0, 1], [0.1, 0.1, 0.1, 0.1]) == 0.5
    assert M.auc([1, 1], [0.1, 0.2]) is None
    h = M.holm({"a": 0.001, "b": 0.03, "c": 0.04})
    assert h["a"]["significant"] and not h["b"]["significant"] and not h["c"]["significant"]


def test_no_duplicate_keys_in_panel_construction():
    df = _panel()
    assert not df.duplicated(["cik", "year"]).any()


# ---------------------------------------------------------------- strategijos
def test_strategies_framework_only_and_no_action_allowed():
    t = STR.as_table()
    assert {s["key"] for s in t} == {"hg_short", "hg_long", "qv_short", "qv_long"}
    for s in t:
        assert s["min_candidates"] == 0 and "nenustatyta" in s["weights"]
        assert set(s["primary_targets"]) <= set(TG.HORIZON_YEARS)
