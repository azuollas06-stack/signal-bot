"""V6.5a / D1: imties stratifikacija, mechanizmų etiketės, embargo zonde, etalonų atranka tik mokyme, papildomas žurnalas."""
import json

import numpy as np
import pandas as pd
import pytest

from v6 import d1_sample as DS
from v6 import probe_v65a as PZ


def _pop(n=400, seed=0):
    rng = np.random.default_rng(seed)
    return pd.DataFrame({"cik": range(n), "exit_type": rng.choice(["bankrupt", "acquired", "delisted_other", "went_private", "unknown"], n),
                         "exit_year_group": rng.choice(["2013-2015", "2016-2018", "2019-2021", "2022-2026"], n),
                         "size_group": rng.choice(["small", "mid", "large", "unknown"], n)})


def test_d1_sample_cap_allocation_and_determinism():
    p = _pop()
    a, b = DS.stratified(p), DS.stratified(p)
    assert len(a) <= DS.TOTAL and a.cik.tolist() == b.cik.tolist() and a.cik.is_unique
    for et, n in DS.ALLOC.items():
        assert (a.exit_type == et).sum() == min(n, (p.exit_type == et).sum())
    cnt = a[a.exit_type == "bankrupt"].groupby(["exit_year_group", "size_group"]).size()
    avail = p[p.exit_type == "bankrupt"].groupby(["exit_year_group", "size_group"]).size()
    assert ((cnt.max() - cnt.min()) <= 1) or (cnt < avail.reindex(cnt.index)).sum() == 0                  # lygios kvotos, kol leidžia langeliai
    assert DS.stratified(p, seed="kita").cik.tolist() != a.cik.tolist()


def test_d1_year_groups():
    assert DS.year_group(2013) == "2013-2015" and DS.year_group(2026) == "2022-2026" and DS.year_group(2012) is None


def _frame():
    st = ["complete", "acquired_unknown", "data_missing", "bankrupt_exit", "excluded_financial", "base_stale"]
    return pd.DataFrame({"x__status": ["complete", "exit_in_window", "data_missing", "exit_in_window", "excluded_financial", "base_stale"],
                         "x__status_v64": st, "year": [2015] * 6, "cik": range(6)})


def test_mechanism_frames():
    d = _frame()
    assert PZ.mech_frame(d, "x", "avail")._y.tolist() == [1, 0, 0, 0, 0]               # finansinė neįtraukta
    assert PZ.mech_frame(d, "x", "exit")._y.tolist() == [0, 1, 1]
    assert PZ.mech_frame(d, "x", "acq")._y.tolist() == [0, 1]
    assert PZ.mech_frame(d, "x", "data")._y.tolist() == [0, 1, 1]


def test_within_year_auc_removes_year_offsets():
    y = np.array([0, 1, 0, 1])
    s = np.array([0.1, 0.2, 0.8, 0.9])                                                  # metų lygio poslinkis
    yrs = np.array([1, 1, 2, 2])
    assert PZ.wy_auc(y, s, yrs) == 1.0


def test_baselines_choose_feature_on_training_only():
    rng = np.random.default_rng(1)
    tr = pd.DataFrame({"a": rng.normal(size=400), "b": rng.normal(size=400), "log_public_float": rng.normal(size=400), "year": [2014] * 200 + [2015] * 200})
    tr["_y"] = (tr.a > 0).astype(int)
    te = tr.copy()
    te["a"] = rng.normal(size=400)                                                       # teste „a“ nebeinformatyvus
    te["b"] = te._y * 5.0                                                                # teste „b“ tobulas – bet atrinkti jo negalima
    _, best = PZ.baselines(tr, te, ["a", "b"])
    assert best == "a"


def test_probe_refuses_embargo_violation(monkeypatch):
    d = pd.DataFrame({"cik": range(80), "t": ["2015-12-31"] * 40 + ["2017-12-31"] * 40, "year": [2015] * 40 + [2017] * 40,
                      "hg_biz_g12_v1__status": "complete", "hg_biz_g12_v1__status_v64": ["complete", "data_missing"] * 40, "f": 1.0})
    monkeypatch.setattr(PZ.V, "embargo_years", lambda tid, cfg=None: 0)                   # dirbtinai sumažintas embargo
    with pytest.raises(PZ.V.EmbargoViolation):
        PZ.walk_forward_probe(d, "hg_biz_g12_v1", "avail", ["f"], "x", "y")


def test_forbidden_features_not_in_frozen_set():
    fs = json.load(open("out_v6/stage2/feature_set_v6.json"))
    assert not (set(fs["sets"]["fund_v6_tree"]) & (PZ.FORBIDDEN_FEATURES | set(PZ.TIDS)))


def test_experiment_log_is_append_only(tmp_path, monkeypatch):
    p = tmp_path / "log.jsonl"
    monkeypatch.setattr(PZ, "LOG", str(p))
    PZ.log_exp({"a": 1})
    PZ.log_exp({"a": 2, "status": "failed"})
    rows = [json.loads(x) for x in p.read_text().splitlines()]
    assert [r["a"] for r in rows] == [1, 2]


def test_hgb_guard_drops_only_all_nan_training_columns():
    from sklearn.ensemble import HistGradientBoostingClassifier as H
    rng = np.random.default_rng(0)
    tr = pd.DataFrame({"a": rng.normal(size=200), "b": np.nan, "c": np.r_[rng.normal(size=5), [np.nan] * 195]})
    y = np.r_[np.zeros(100), np.ones(100)]
    with pytest.raises(ValueError):                      # v1 gedimo atkūrimas (sklearn 1.9)
        H(**PZ.HGB).fit(tr, y)
    hf = PZ.hgb_features(tr, ["a", "b", "c"])
    assert hf == ["a", "c"]
    H(**PZ.HGB).fit(tr[hf], y)
    assert PZ.hgb_features(tr.drop(columns="b"), ["a", "c"]) == ["a", "c"]   # be visų-NaN stulpelių – nekeičiama
