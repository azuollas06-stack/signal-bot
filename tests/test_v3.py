"""V3 automatiniai testai: tikrina realius skaičiavimus su kontroliuojamais (sintetiniais) duomenimis."""
import datetime as dt
import json
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import mb_data as MD  # noqa: E402
from v2 import universe as UV  # noqa: E402
from v2.guards import GuardError, Guards  # noqa: E402
from v3 import dataset as DS  # noqa: E402
from v3 import features as FT  # noqa: E402
from v3 import future_cohort_2023 as FC  # noqa: E402
from v3 import leakage_tests as LT  # noqa: E402
from v3 import scores as SC  # noqa: E402
from v3 import settings as S  # noqa: E402
from v3 import validation_v3 as V  # noqa: E402
from v3 import xbrl as XB  # noqa: E402


def fact(start, end, val, filed, form="10-K"):
    d = {"end": end, "val": val, "filed": filed, "form": form}
    if start:
        d["start"] = start
    return d


def company(rev_facts, tag="Revenues", extra=None):
    g = {tag: {"units": {"USD": rev_facts}}}
    g["Assets"] = {"units": {"USD": [fact(None, f"{y}-12-31", 1e9, f"{y + 1}-02-15") for y in range(2010, 2024)]}}
    g["StockholdersEquity"] = {"units": {"USD": [fact(None, f"{y}-12-31", 5e8, f"{y + 1}-02-15") for y in range(2010, 2024)]}}
    if extra:
        g.update(extra)
    dei = {"EntityCommonStockSharesOutstanding": {"units": {"shares": [fact(None, f"{y}-02-01", 1e8, f"{y}-02-15") for y in range(2010, 2025)]}},
           "EntityPublicFloat": {"units": {"USD": [fact(None, f"{y}-06-30", 9e8, f"{y + 1}-02-15") for y in range(2010, 2024)]}}}
    return {"facts": {"us-gaap": g, "dei": dei}}


def annual_rev(years=range(2010, 2024), base=1e8, growth=0.3):
    return [fact(f"{y}-01-01", f"{y}-12-31", base * (1 + growth) ** (y - 2010), f"{y + 1}-02-20") for y in years]


def px_frame(start="2008-01-01", end="2026-11-01", split_at=None, div=0.0, trend=0.01):
    idx = pd.date_range(start, end, freq="MS")
    close = pd.Series(10 * (1 + trend) ** np.arange(len(idx)), index=idx)
    split = pd.Series(0.0, index=idx)
    if split_at:
        split.loc[pd.Timestamp(split_at)] = 4.0
    adj = close * (1 + div) ** (np.arange(len(idx)) - len(idx) + 1)       # dividendai → istorinės adj kainos mažesnės
    return pd.DataFrame({"close": close, "adjclose": adj, "div": div, "split": split, "volume": 1e6})


# ------------------------------------------------------------------ 1. D5 ir ateities finansiniai duomenys
def test_pit_collector_prefers_original_filing():
    facts = {"RevenueFromContractWithCustomerExcludingAssessedTax": {"units": {"USD": [fact("2017-01-01", "2017-12-31", 120.0, "2019-02-20")]}},
             "Revenues": {"units": {"USD": [fact("2017-01-01", "2017-12-31", 100.0, "2018-02-20")]}}}
    tags = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues"]
    v2 = MD._collect(facts, tags, True)
    v3 = XB.collect_pit(facts, tags, True)
    key = (dt.date(2017, 1, 1), dt.date(2017, 12, 31))
    assert v2[key][0] == 120.0 and v2[key][1] == dt.date(2019, 2, 20)          # V2 klaida: vėlesnė reikšmė
    assert v3[key][0] == 100.0 and v3[key][1] == dt.date(2018, 2, 20)          # V3: originali
    assert v3[key][3] == "Revenues"


def test_no_future_financial_data():
    cf = company(annual_rev())
    s = XB.company_series(cf)
    t = dt.date(2016, 12, 31)
    f1, _ = FT.features(s, px_frame(), t)
    later = company(annual_rev() + [fact("2016-01-01", "2016-12-31", 9e12, "2017-03-01")])   # pateikta po t
    f2, _ = FT.features(XB.company_series(later), px_frame(), t)
    assert f1["rev"] == f2["rev"] and f1["rev_end"] == "2015-12-31"
    assert f1["data_age_days"] == 366 and f1["stale"]                           # pasenę duomenys pažymėti


# ------------------------------------------------------------------ 2. Kainos
def test_no_future_price_data():
    s = XB.company_series(company(annual_rev()))
    t = dt.date(2016, 12, 31)
    a = px_frame()
    b = a.copy()
    b.loc[b.index > pd.Timestamp(t), ["close", "adjclose"]] *= 50              # ateities kainos pakeistos
    fa, _ = FT.features(s, a, t)
    fb, _ = FT.features(s, b, t)
    for k in ("ret12", "mom3", "mom6", "vol12", "mdd12", "dist_low", "liq"):
        assert fa[k] == fb[k]


def test_split_adjustment_restores_traded_price():
    px = px_frame(split_at="2020-06-01")
    close, raw, i = FT.price_at(px, dt.date(2016, 12, 31))
    assert raw == pytest.approx(close * 4)
    close2, raw2, _ = FT.price_at(px, dt.date(2021, 12, 31))
    assert raw2 == pytest.approx(close2)


def test_dividends_only_in_returns():
    px = px_frame(div=0.003)
    t = dt.date(2016, 12, 31)
    lab = DS.labels(px, t, pd.Timestamp("2026-11-01"), False)
    from v2 import prices as PR
    price_only = PR.forward(px, t, 36, "close")[0]
    assert lab["r36"] > price_only                                              # bendra grąža su dividendais didesnė
    s = XB.company_series(company(annual_rev()))
    f, _ = FT.features(s, px, t)
    assert f["mcap"] == pytest.approx(1e8 * float(px.close.loc["2016-12-01"]))  # kapitalizacija – iš close, ne adjclose


# ------------------------------------------------------------------ 3. Tikslai, išbraukimas, trūkstami
def test_target_horizon_and_missing_never_success():
    px = px_frame(end="2018-06-01", trend=0.08)                                 # kaina auga, bet istorija nutrūksta
    lab = DS.labels(px, dt.date(2016, 12, 31), pd.Timestamp("2026-11-01"), True)
    assert lab["y3x36_status"] == "exit_in_window" and np.isnan(lab["y3x36"])  # NE sėkmė
    assert lab["y3x36_end"] == "2019-12-01" and lab["y10x60_end"] == "2021-12-01"
    full = DS.labels(px_frame(trend=0.05), dt.date(2016, 12, 31), pd.Timestamp("2026-11-01"), False)
    assert full["y3x36"] == 1.0 and full["r36"] >= 3
    inc = DS.labels(px_frame(), dt.date(2024, 12, 31), pd.Timestamp("2026-11-01"), False)
    assert inc["y3x36_status"] == "incomplete_window" and np.isnan(inc["y3x36"])


def test_guard_catches_missing_as_success():
    df = pd.DataFrame([{"t": "2016-12-31", "r36": np.nan, "y3x36": 1.0, "y3x36_status": "exit_in_window", "y3x36_end": "2019-12-01",
                        "r60": np.nan, "y10x60": np.nan, "y10x60_status": "incomplete_window", "y10x60_end": "2021-12-01",
                        "y5x36": np.nan, "y5x36_status": "exit_in_window", "y5x36_end": "2019-12-01"}])
    with pytest.raises(GuardError):
        LT.delisting_and_missing(Guards(), df)


def test_ticker_reuse_contamination_detected():
    s = XB.company_series(company(annual_rev()))
    px = px_frame()                                                             # 2015-06 kaina ~ 10·1.01^89 ≈ 24 → kap. ≈ 2,4 mlrd., viešoji dalis 0,9 mlrd.
    assert DS.identity_check(s, px, dt.date(2016, 12, 31))[1] == "ok"
    other = px.assign(close=px.close * 1000, adjclose=px.adjclose * 1000)        # kitos įmonės kainos (tickeris perimtas)
    assert DS.identity_check(s, other, dt.date(2016, 12, 31))[1] == "mismatch"


# ------------------------------------------------------------------ 4. Visata, embargo, holdout
def _sub(filings, tickers=(), exch=()):
    f = sorted(filings)
    return {"name": "X", "sic": "7372", "tickers": list(tickers), "exchanges": list(exch),
            "filings": {"recent": {"filingDate": [a for a, _, _ in f], "form": [b for _, b, _ in f], "items": [c for _, _, c in f]}}}


def test_point_in_time_universe_in_rows():
    uni = {1: UV.classify(_sub([("2010-01-01", "10-K", ""), ("2010-02-01", "8-A12G", ""), ("2015-06-01", "8-A12B", ""), ("2020-01-01", "10-K", "")],
                               ["AAA"], ["Nasdaq"]),
                          [], dt.date(2026, 12, 4), S.S2.NATIONAL_EXCHANGES)}
    facts = {1: XB.company_series(company(annual_rev()))}
    prices = {"AAA": px_frame()}
    df, _, _ = DS.build_rows(facts, prices, uni, {1: "AAA"}, None, {}, set(), [dt.date(2014, 12, 31), dt.date(2016, 12, 31)],
                             dt.date(2026, 12, 4), log=lambda *a: None)
    assert list(df.year) == [2016]                                              # 2014 m. dar nebuvo biržoje


def _panel(years=range(2012, 2023), n=500, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for y in years:
        for i in range(n):
            f = {c: rng.normal() for c in FT.ALL}
            f["log_mcap"] = rng.uniform(7.5, 10.5)
            p = 1 / (1 + np.exp(-(-2.6 + 0.9 * f["rev_g"] - 0.5 * (f["log_mcap"] - 9))))
            y3 = float(rng.random() < p)
            rows.append({"cik": i, "tic": f"T{i}", "name": f"Co {i}", "year": y, "t": f"{y}-12-31", "mcap": 10 ** f["log_mcap"], "sector": "Gamyba",
                         "etf": "XLI", "in_old_universe": True, "dollar_vol_d": 2e6, "r36": 3.5 if y3 else 1.0, "m36": 4.0, "r60": 2.0, "m60": 3.0,
                         "y3x36": y3, "y3x36_end": f"{y + 3}-12-01", "y5x36": float(y3 and rng.random() < 0.3), "y5x36_end": f"{y + 3}-12-01",
                         "y10x60": float(rng.random() < 0.05), "y10x60_end": f"{y + 5}-12-01", **f})
    return pd.DataFrame(rows)


def test_embargo_by_target_horizon():
    df = _panel()
    assert V.train_rows(df, "y3x36", 2017).year.max() == 2014
    assert V.train_rows(df, "y10x60", 2019).year.max() == 2014
    g = Guards()
    with pytest.raises(GuardError):
        LT.split_clean(g, df[df.year <= 2016], df[df.year == 2017], "y3x36", 2017)


def test_no_accidental_2022_holdout_leakage():
    df = _panel()
    g = Guards()
    oos, _, _ = V.walk_forward(df, "y3x36", ("logit", "size"), FT.ALL, g, years=[2017, 2021])
    assert S.HOLDOUT_YEAR_V2 not in set(oos.year)
    assert S.HOLDOUT_YEAR_V2 not in set(V.train_rows(df, "y3x36", 2026).year)  # net vėlyvam testui 2022 į mokymą nepatenka
    with pytest.raises(GuardError):
        LT.no_holdout_leakage(Guards(), df[df.year == 2022])


def test_deterministic_training_all_models():
    df = _panel(years=range(2012, 2015), n=400)
    tr, te = df[df.year <= 2013], df[df.year == 2014]
    for n in V.MODELS:
        a, _, _ = V.fit_predict(tr, te, n, FT.ALL, "y3x36")
        b, _, _ = V.fit_predict(tr, te, n, FT.ALL, "y3x36")
        assert np.array_equal(a, b), n


# ------------------------------------------------------------------ 5. Balai ir snapshot'ai
def test_score_normalization_and_direction():
    df = _panel(years=[2020], n=300)
    sc = SC.component_scores(df)
    cols = [c for c in sc if c.startswith("score_")]
    assert all(((sc[c].dropna() >= 0) & (sc[c].dropna() <= 100)).all() for c in cols)
    a = df.iloc[[0]].copy()
    hi = pd.concat([df, a.assign(cik=-1, **{k: 9.0 for k in SC.COMPONENTS["growth"]})], ignore_index=True)
    lo = pd.concat([df, a.assign(cik=-1, **{k: -9.0 for k in SC.COMPONENTS["growth"]})], ignore_index=True)
    assert SC.component_scores(hi).score_growth.iloc[-1] > SC.component_scores(lo).score_growth.iloc[-1]
    assert SC.component_scores(lo).score_risk.iloc[-1] == SC.component_scores(hi).score_risk.iloc[-1]   # rizika nepriklauso nuo augimo


def test_immutable_prediction_snapshots(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "SNAP_DIR", str(tmp_path))
    monkeypatch.setattr(FC.S, "SNAP_DIR", str(tmp_path))
    lab = _panel(years=range(2012, 2021), n=300)
    rows = _panel(years=[2023], n=50).drop(columns=["y3x36"])
    out1, _, w1 = FC.make_snapshot(rows, lab, "2023-12-31", "future_cohort", "test", "abc", str(tmp_path / "w"), log=lambda *a: None)
    p = tmp_path / "2023-12-31_future_cohort.csv"
    before = p.read_bytes()
    out2, _, w2 = FC.make_snapshot(rows.assign(rev_g=99.0), lab, "2023-12-31", "future_cohort", "test", "abc", str(tmp_path / "w"), log=lambda *a: None)
    assert w1 and not w2 and p.read_bytes() == before                          # antras kartas NEPERRAŠO
    LT.snapshots_immutable(Guards(), str(tmp_path))
    p.write_bytes(before + b"x")
    with pytest.raises(GuardError):
        LT.snapshots_immutable(Guards(), str(tmp_path))
    m = json.load(open(tmp_path / "manifest.json"))
    assert "2023-12-31_future_cohort.csv" in m


def test_explain_and_audit_never_invent():
    """15. Paaiškinimai remiasi tik skaičiais; nepavykusi patikra nerašo „0 %“ išvados."""
    from v3 import scores as SC, delisted_data_audit as DA
    row = {"rev_g": 0.4, "accel": 3, "gm": float("nan"), "fcf_yield": None}
    ex = SC.explain(row, {"score_growth": 91.0}, 80.0, 60.0, 70.0)
    assert any("Pajamos +40 %" in x for x in ex["positives"])
    assert "bendroji marža" in ex["missing"] and "laisvasis pinigų srautas" in ex["missing"]
    assert not any("marža" in x for x in ex["positives"])
    assert "AUKŠČIAU" in ex["vs_size_baseline"]
    c = DA.conclusion({"wayback_snapshots": [], "probe": {"sampled": 0}})
    assert "NEĮVYKDYTA" in c and "0 %" not in c
