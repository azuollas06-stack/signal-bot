"""V6.3 tikslų testai: apibrėžimai, būsenos, PIT (tik duomenys po t, pateikimo riba), trūkumas ≠ 0, nepriklausomas perskaičiavimas."""
import datetime as dt

import numpy as np
import pandas as pd
import pytest

from v6 import run_v63 as R
from v6 import targets_v6 as TV

TODAY = dt.date(2026, 12, 7)


def _ann(vals, filed_lag=60, start=2011, extra=None):
    """Metinės TTM reikšmės gruodžio 31 d. (start, start+1, ...), pateiktos po filed_lag d."""
    out = []
    for i, v in enumerate(vals):
        if v is None:
            continue
        e = dt.date(start + i, 12, 31)
        out.append((e.isoformat(), float(v), (e + dt.timedelta(days=filed_lag)).isoformat(), "t"))
    return out + (extra or [])


def company(rev, op=None, cfo=None, capex=None, equity=None, debt=None, debt_cur=None, cash=None, shares=None):
    n = len(rev)
    z = lambda x, d: x if x is not None else [d] * n
    s = {"ttm": {"rev": _ann(rev), "opinc": _ann(z(op, 10.0)), "cfo": _ann(z(cfo, 20.0)), "capex": _ann(z(capex, 5.0))},
         "inst": {"equity": _ann(z(equity, 100.0)), "debt": _ann(z(debt, 20.0)), "debt_cur": _ann(z(debt_cur, 5.0)), "cash": _ann(z(cash, 10.0))}}
    if shares is not None:   # viršelio data – vasario 15 d. po metų pabaigos
        s["inst"]["shares"] = [(dt.date(2012 + i, 2, 15).isoformat(), float(v), dt.date(2012 + i, 2, 28).isoformat(), "dei") for i, v in enumerate(shares)]
    return s


CTX = {"fin_class": "non_financial", "sic": "3674", "priced": True, "mcap": 1e9, "px": None, "exit": {12: (False, None), 36: (False, None), 60: (False, None)}}
T = "2012-03-31"                     # bazė 2011-12-31 pateikta 2012-03-01 ≤ t


def lab(s, tid, t=T, ctx=None, today=TODAY):
    return TV.compute(s, t, [tid], today, ctx or CTX)[tid]


def test_g12_threshold_and_base_rule():
    assert lab(company([100e6, 125e6]), "hg_biz_g12_v1")["label"] == 1.0
    assert lab(company([100e6, 124e6]), "hg_biz_g12_v1")["label"] == 0.0
    r = lab(company([4e6, 40e6]), "hg_biz_g12_v1")
    assert r["status"] == "base_too_small" and np.isnan(r["label"])


def test_financials_excluded_including_6324():
    assert lab(company([100e6, 130e6]), "hg_biz_g12_v1", ctx={**CTX, "fin_class": "bank"})["status"] == "excluded_financial"
    assert lab(company([100e6, 130e6]), "qv_q12_v1", ctx={**CTX, "fin_class": "other_financial", "sic": "6324"})["status"] == "excluded_financial"


def test_incomplete_window_reads_no_future_data():
    r = lab(company([100e6, 130e6]), "hg_biz_g12_v1", t="2021-12-31", today=dt.date(2022, 6, 1))
    assert r["status"] == "incomplete_window" and r["prov"] == {}


def test_exit_state_and_bankruptcy_scenario():
    ctx = {**CTX, "exit": {12: (True, "bankrupt"), 36: (True, "bankrupt"), 60: (True, "bankrupt")}}
    r = lab(company([100e6]), "hg_biz_g12_v1", ctx=ctx)
    assert r["status"] == "exit_in_window" and np.isnan(r["label"]) and r["scen_bankrupt"] == 0.0
    s = company([100e6], op=[10.0])
    ctx_q = {**ctx}
    r2 = lab(s, "qv_deterioration36_v1", ctx=ctx_q)
    assert r2["status"] == "exit_in_window" and r2["scen_bankrupt"] == 1.0          # rizikos tikslui bankrotas = 1


def test_missing_capex_is_not_zero():
    s = company([100e6, 110e6])
    s["ttm"]["capex"] = [x for x in s["ttm"]["capex"] if x[0] < "2012-06-30"]
    r = lab(s, "qv_q12_v1")
    assert r["status"] == "data_missing" and np.isnan(r["label"])
    s2 = company([100e6, 110e6], op=[10.0, -1.0])
    s2["ttm"]["capex"] = [x for x in s2["ttm"]["capex"] if x[0] < "2012-06-30"]
    assert lab(s2, "qv_q12_v1")["label"] == 0.0                                       # trireikšmė IR: klaidinga sąlyga lemia 0


def test_filing_limit_ignores_late_reports():
    s = company([100e6])
    s["ttm"]["rev"].append(("2012-12-31", 200e6, "2013-12-01", "late"))               # pateikta po t + 12 mėn. + 120 d.
    assert lab(s, "hg_biz_g12_v1")["status"] == "data_missing"


def test_future_points_must_end_after_t():
    s = company([100e6, 130e6])                                                      # bazė 2011-12-31; t = 2012-11-30 → e1 = 2012-12-31 > t
    assert lab(s, "hg_biz_g12_v1", t="2012-11-30")["label"] == 1.0
    stale = {"ttm": {"rev": [("2011-06-30", 100e6, "2011-08-01", "t"), ("2012-06-30", 130e6, "2012-08-01", "t")]}, "inst": {}}
    # t = 2012-12-31 → bazė 2012-06-30; ankstesnis 2011-06-30 + 1 m. ≤ t niekada nenaudojamas kaip ateitis
    r = lab(stale, "hg_biz_g12_v1", t="2012-12-31")
    assert r["prov"]["base_rev"][0] == "2012-06-30" and r["status"] == "data_missing"
    dec = company([100e6, 130e6])                                                    # t = 2012-12-31, bazė 2011-12-31 → e1 = t
    assert lab(dec, "hg_biz_g12_v1", t="2012-12-31")["status"] == "base_stale"


def test_g36_margin_condition_and_g60():
    ok = company([100e6, 120e6, 150e6, 180e6], op=[10e6, 12e6, 14e6, 9e6])          # marža 10 % → 5 %: −5 p. p. (riba imtinai)
    assert lab(ok, "hg_biz_g36_v1")["label"] == 1.0
    bad = company([100e6, 120e6, 150e6, 180e6], op=[10e6, 12e6, 14e6, 8e6])
    assert lab(bad, "hg_biz_g36_v1")["label"] == 0.0
    g60 = company([100e6, 1, 1, 1, 1, 260e6], op=[1, 1, 1, 1, 1, 1e6])
    assert lab(g60, "hg_biz_g60_v1")["label"] == 1.0


def _px_with_split(month, ratio):
    idx = pd.date_range("2011-01-31", "2018-12-31", freq="ME")
    p = pd.DataFrame({"close": 10.0, "adjclose": 10.0, "split": 0.0, "volume": 1.0}, index=idx)
    p.loc[pd.Timestamp(month), "split"] = ratio
    return p


def test_q36_each_year_share_growth_with_split_adjustment_and_roic():
    s = company([100e6] * 4, op=[30.0] * 4, cfo=[40.0] * 4, capex=[5.0] * 4, equity=[100.0] * 4, debt=[20.0] * 4, debt_cur=[5.0] * 4,
                cash=[10.0] * 4, shares=[100, 104, 208, 212])                        # 2:1 skaidymas 2013 m. → realiai +0 %
    ctx = {**CTX, "px": _px_with_split("2013-06-30", 2.0)}
    r = lab(s, "qv_q36_v1", ctx=ctx)
    assert r["status"] == "complete" and r["label"] == 1.0
    assert r["prov"]["share_growth"][1] == pytest.approx(0.0) and r["prov"]["roic_avg"] == pytest.approx(30 / 115)
    s2 = company([100e6] * 4, op=[30.0] * 4, cfo=[40.0] * 4, capex=[5.0] * 4, shares=[100, 104, 110, 112])   # 2 metai: +5,8 %
    assert lab(s2, "qv_q36_v1", ctx={**CTX, "px": _px_with_split("2017-06-30", 2.0)})["label"] == 0.0
    assert lab(s2, "qv_q36_v1", ctx={**CTX, "priced": False})["status"] == "size_unknown"
    assert lab(s2, "qv_q36_v1", ctx={**CTX, "mcap": 2e8})["status"] == "below_size_threshold"


def test_deterioration_any_annual_point():
    s = company([100.0, 100.0, 100.0, 100.0], op=[20.0, 19.0, 5.0, 20.0])           # t+24: marža 5 % < 20 % − 10 p. p.
    assert lab(s, "qv_deterioration36_v1")["label"] == 1.0
    s2 = company([100.0] * 4, op=[20.0, 15.0, 11.0, 12.0])
    assert lab(s2, "qv_deterioration36_v1")["label"] == 0.0
    s3 = company([100.0] * 4, op=[20.0, 15.0, -1.0, 15.0])
    assert lab(s3, "qv_deterioration36_v1")["label"] == 1.0


def test_three_valued_logic():
    assert TV.AND(True, None) is None and TV.AND(False, None) is False and TV.AND(True, True) is True
    assert TV.OR(False, None) is None and TV.OR(True, None) is True and TV.OR(False, False) is False


def test_recompute_from_provenance_matches_all_targets():
    s = company([100e6, 130e6, 160e6, 190e6, 220e6, 260e6], op=[10e6] * 6, cfo=[20e6] * 6, capex=[5e6] * 6, equity=[1e8] * 6,
                debt=[2e7] * 6, debt_cur=[5e6] * 6, cash=[1e7] * 6, shares=[100, 101, 102, 103, 104, 105])
    ctx = {**CTX, "px": _px_with_split("2011-01-31", 0.0)}
    for tid in TV.TARGETS:
        r = lab(s, tid, ctx=ctx)
        assert r["status"] == "complete", (tid, r["status"])
        assert float(R.recompute_from_prov(tid, r["prov"])) == r["label"], tid
        assert TV.used_periods_after_t(r["prov"], T) == []


def test_used_periods_after_t_detects_violation():
    assert TV.used_periods_after_t({"rev_1": ["2012-01-31", 1.0, "2011-08-01", "x"]}, T) == ["rev_1"]
    assert TV.used_periods_after_t({"base_rev": ["2011-12-31", 1.0, "2012-04-15", "x"]}, T) == ["base_rev"]


def test_targets_not_in_frozen_feature_set():
    import json
    fs = json.load(open("out_v6/stage2/feature_set_v6.json"))
    feats = set(sum((v for v in fs["sets"].values() if isinstance(v, list)), []))
    assert not (feats & (set(TV.TARGETS) | set(R.C_TARGETS)))


def test_run_refuses_overwrite(tmp_path, monkeypatch):
    (tmp_path / "manifest.json").write_text("{}")
    monkeypatch.setattr(R, "OUT", str(tmp_path))
    assert R.main() == 2


def test_c_price_state_current_month_is_incomplete():
    idx = pd.date_range("2020-01-31", "2026-11-30", freq="ME")
    px = pd.DataFrame({"close": 1.0}, index=idx)
    cut = pd.Timestamp("2026-12-01")
    assert R.price_state(True, pd.Timestamp("2026-12-01"), cut, px, False) == "incomplete_window"   # 2021 kohorta, 60 mėn.
    assert R.price_state(True, pd.Timestamp("2025-12-01"), cut, px, False) == "price_available_at_end"
    assert R.price_state(True, pd.Timestamp("2025-12-01"), cut, px[px.index < "2024-01-01"], True) == "exit_in_window"
    assert R.price_state(False, pd.Timestamp("2025-12-01"), cut, None, False) == "not_priced_at_t"
