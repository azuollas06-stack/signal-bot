"""v2 automatiniai testai (sintetiniai duomenys, be tinklo). Paleidžiami prieš kiekvieną v2 paleidimą."""
import datetime as dt
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import mb_model as MM  # noqa: E402
from v2 import guards as G  # noqa: E402
from v2 import prices as PR  # noqa: E402
from v2 import settings as S  # noqa: E402
from v2 import universe as UV  # noqa: E402
from v2 import validate as VA  # noqa: E402

TODAY = dt.date(2026, 12, 4)
NAT = S.NATIONAL_EXCHANGES


def sub(filings, tickers=(), exchanges=()):
    f = sorted(filings)
    return {"name": "X", "sic": "3674", "tickers": list(tickers), "exchanges": list(exchanges),
            "filings": {"recent": {"filingDate": [a for a, _, _ in f], "form": [b for _, b, _ in f], "items": [c for _, _, c in f]}}}


# ------------------------------------------------------------------ visata
def test_bankrupt_needs_evidence():
    m = sub([("2013-01-10", "S-1", ""), ("2013-03-01", "8-A12B", ""), ("2013-05-10", "10-Q", ""), ("2018-02-01", "8-K", "1.03,9.01"),
             ("2018-03-01", "25-NSE", ""), ("2018-04-01", "15-12B", "")])
    i = UV.classify(m, [], TODAY, NAT)
    assert i["intervals"][0]["start"] == "2013-03-01" and i["intervals"][0]["exit"] == "bankrupt"
    assert UV.listing_at(i, dt.date(2016, 12, 31))[0] and not UV.listing_at(i, dt.date(2018, 12, 31))[0]


def test_stopped_filing_is_not_bankrupt():
    m = sub([("2012-01-10", "10-K", ""), ("2012-03-01", "8-A12B", ""), ("2015-05-10", "10-Q", "")])
    i = UV.classify(m, [], TODAY, NAT)
    assert i["intervals"][0]["exit"] == "unknown" and i["intervals"][0]["end_conf"] == "approx"
    assert i["status"] == "unknown"


def test_acquired_and_private():
    a = UV.classify(sub([("2010-01-01", "10-K", ""), ("2010-02-01", "8-A12B", ""), ("2017-05-01", "DEFM14A", ""), ("2017-08-01", "8-K", "2.01,5.01"),
                         ("2017-08-02", "25-NSE", "")]), [], TODAY, NAT)
    assert a["intervals"][0]["exit"] == "acquired"
    p = UV.classify(sub([("2010-01-01", "10-K", ""), ("2010-02-01", "8-A12B", ""), ("2019-05-01", "SC 13E3", ""), ("2019-08-02", "15-12B", "")]), [], TODAY, NAT)
    assert p["intervals"][0]["exit"] == "went_private"


def test_warrant_delisting_does_not_end_equity_listing():
    m = sub([("2015-01-01", "8-A12B", ""), ("2015-02-01", "10-Q", ""), ("2016-06-01", "25-NSE", ""), ("2020-03-01", "25-NSE", ""), ("2020-05-01", "10-Q", "")])
    i = UV.classify(m, [], TODAY, NAT)
    assert len(i["intervals"]) == 1 and i["intervals"][0]["end"] == "2020-03-01"
    assert UV.listing_at(i, dt.date(2018, 12, 31))[0]


def test_currently_listed_open_and_otc_never_listed():
    m = sub([("2005-01-01", "10-K", ""), ("2020-01-01", "10-K", "")], ["ABC"], ["Nasdaq"])
    i = UV.classify(m, [], TODAY, NAT)
    assert i["status"] == "active_listed" and i["intervals"][-1]["end"] is None
    o = UV.classify(sub([("2005-01-01", "10-K", ""), ("2006-01-01", "8-A12G", "")], ["OTCX"], ["OTC"]), [], TODAY, NAT)
    assert not o["ever_listed"]


def test_uplisting_from_otc_starts_at_8a12b():
    m = sub([("2008-01-01", "10-K", ""), ("2008-02-01", "8-A12G", ""), ("2016-06-01", "8-A12B", ""), ("2020-01-01", "10-K", "")], ["UP"], ["NYSE"])
    i = UV.classify(m, [], TODAY, NAT)
    assert i["intervals"][0]["start"] == "2016-06-01"
    assert not UV.listing_at(i, dt.date(2015, 12, 31))[0]


def test_exit_within_window():
    iv = {"start": "2010-01-01", "end": "2019-06-01", "exit": "acquired"}
    assert UV.exit_within(iv, dt.date(2016, 12, 31)) == (True, "acquired")
    assert UV.exit_within(iv, dt.date(2015, 12, 31))[0] is False


# ------------------------------------------------------------------ kainos
def _px(n=80, split_at=None, start="2010-01-01"):
    idx = pd.date_range(start, periods=n, freq="MS")
    close = pd.Series(np.linspace(10, 50, n), index=idx)
    split = pd.Series(0.0, index=idx)
    if split_at is not None:
        split.iloc[split_at] = 4.0
    return pd.DataFrame({"close": close, "adjclose": close * 0.9, "div": 0.0, "split": split, "volume": 1e6})


def test_as_traded_restores_later_splits():
    px = _px(split_at=60)
    t = px.index[10].date()
    assert PR.as_traded(px, t) == pytest.approx(float(px.close.iloc[10]) * 4)


def test_forward_needs_full_window():
    px = _px(n=40)
    r3, m3, end = PR.forward(px, dt.date(2010, 12, 31), 36)
    assert r3 is None                                   # trūksta mėnesių
    px = _px(n=80)
    r3, m3, end = PR.forward(px, dt.date(2010, 12, 31), 36)
    assert end == pd.Timestamp("2013-12-01") and r3 > 1
    gap = px.drop(pd.Timestamp("2013-12-01"))
    assert PR.forward(gap, dt.date(2010, 12, 31), 36)[0] is None


# ------------------------------------------------------------------ apsaugos testai
def _rows(years=range(2012, 2023), n=300, seed=0):
    rng = np.random.default_rng(seed)
    out = []
    for y in years:
        for i in range(n):
            f = {c: rng.normal() for c in MM.FEATS}
            f["log_mcap"] = rng.uniform(7.5, 10.5)
            p = 1 / (1 + np.exp(-(-3 + 0.8 * f["rev_g"] - 0.6 * (f["log_mcap"] - 9))))
            y3 = float(rng.random() < p)
            out.append({"cik": i, "tic": f"T{i}", "year": y, "t": f"{y}-12-31", "label_end": f"{y + 3}-12-01", "y3": y3,
                        "r3": 3.5 if y3 else 1.0, "m3": 4.0 if y3 else 1.2, "r5": None, "m5": None, "mcap": 10 ** f["log_mcap"],
                        "sector": "Gamyba", "in_old_universe": True, **f})
    return pd.DataFrame(out)


def test_split_guard_blocks_overlap():
    g = G.Guards()
    df = _rows()
    with pytest.raises(G.GuardError):
        G.split_is_clean(g, df[df.year <= 2016], 2017, "be embargo")
    G.split_is_clean(g, df[df.year <= 2014], 2017, "embargo")


def test_open_window_guard():
    g = G.Guards()
    df = _rows()
    with pytest.raises(G.GuardError):
        G.label_windows_closed(g, df, pd.Timestamp("2024-11-01"))


def test_duplicate_guard():
    g = G.Guards()
    df = _rows(years=[2015], n=5)
    with pytest.raises(G.GuardError):
        G.no_duplicates(g, pd.concat([df, df.iloc[:1]]))


def test_model_reproducible():
    g = G.Guards()
    df = _rows(years=range(2012, 2016))
    X, _ = MM.matrix(df)
    G.reproducible(g, MM._models()["gbm"], X, df.y3.astype(int))
    assert g.results[-1]["ok"]


def test_walk_forward_respects_embargo():
    g = G.Guards()
    df = _rows()
    oos, models = VA.walk_forward(df, [2017, 2018], g)
    assert set(oos.year) == {2017, 2018}
    assert oos[oos.year == 2017].train_years.iloc[0] == "2012–2014"
    assert all(r["ok"] for r in g.results)


def test_calibration_uses_only_past():
    g = G.Guards()
    df = _rows(n=800)
    oos, _ = VA.walk_forward(df, [2015, 2016, 2017, 2018, 2019], g)
    assert {2015, 2016} <= set(oos.year)
    c = VA.calibrate(oos, [2018, 2019])
    assert c["per_year"][2018]["calibration_years"] == [2015]
    assert c["per_year"][2019]["calibration_years"] == [2015, 2016]
