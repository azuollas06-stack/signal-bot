"""V6.4: embargo = horizontas + 1, žinojimo datos, persidengimas, grupavimas; užšaldytų artefaktų hash'ai; D1 vartų skaičiuoklė."""
import json

import numpy as np
import pandas as pd
import pytest

from v6 import d1_gate as DG
from v6 import validation_v64 as V

TID = "hg_biz_g12_v1"


def frame(rows):
    d = pd.DataFrame(rows, columns=["cik", "year", TID, f"{TID}__status", f"{TID}__available", f"{TID}__window_end"])
    d["t"] = d.year.astype(str) + "-12-31"
    return d


def test_config_rule_and_values():
    c = V.load_config()
    assert {k: v["embargo_years"] for k, v in c["targets"].items()} == {
        "hg_biz_g12_v1": 2, "hg_biz_g36_v1": 4, "hg_biz_g60_v1": 6, "qv_q12_v1": 2, "qv_q36_v1": 4, "qv_q60_v1": 6, "qv_deterioration36_v1": 4}


def test_config_refuses_weakened_embargo(tmp_path):
    c = json.load(open(V.CONFIG))
    c["targets"]["hg_biz_g36_v1"]["embargo_years"] = 3
    p = tmp_path / "c.json"
    p.write_text(json.dumps(c))
    with pytest.raises(V.EmbargoViolation):
        V.load_config(str(p))


def test_split_uses_embargo_and_purges_late_filing():
    d = frame([
        (1, 2015, 1.0, "complete", "2016-10-01", "2016-12-31"),
        (2, 2016, 0.0, "complete", "2017-11-30", "2017-12-31"),    # 2018 testui E=2 → 2016 kohorta leidžiama
        (3, 2016, 1.0, "complete", "2019-01-15", "2017-12-31"),    # pavėluota ataskaita: žinoma po 2018-12-31 → purge
        (4, 2017, 1.0, "complete", "2018-10-01", "2018-12-31"),    # 2017 > 2018 − 2 → ne mokyme
        (5, 2016, np.nan, "exit_in_window", None, "2017-12-31"),   # nežinoma etiketė niekada nenaudojama
        (6, 2018, 0.0, "complete", "2019-10-01", "2019-12-31"),
    ])
    tr, te = V.split(d, TID, 2018)
    assert sorted(tr.cik) == [1, 2] and tr.attrs["purged"] == 1 and list(te.cik) == [6]
    V.validate_split(tr, te, TID)


def test_validate_detects_violations():
    d = frame([(1, 2015, 1.0, "complete", "2019-02-01", "2016-12-31"), (6, 2018, 0.0, "complete", "2019-10-01", "2019-12-31")])
    tr, te = d[d.year == 2015], d[d.year == 2018]
    with pytest.raises(V.EmbargoViolation):
        V.validate_split(tr, te, TID)
    d2 = frame([(1, 2017, 1.0, "complete", "2018-10-01", "2018-12-31"), (6, 2018, 0.0, "complete", "2019-10-01", "2019-12-31")])
    with pytest.raises(V.EmbargoViolation):
        V.validate_split(d2[d2.year == 2017], d2[d2.year == 2018], TID)                 # embargo 1 < 2
    d3 = frame([(1, 2015, np.nan, "complete", "2016-10-01", "2016-12-31"), (6, 2018, 0.0, "complete", "2019-10-01", "2019-12-31")])
    with pytest.raises(V.EmbargoViolation):
        V.validate_split(d3[d3.year == 2015], d3[d3.year == 2018], TID)


def test_group_bootstrap_keeps_groups_whole():
    keys = ["a", "a", "b", "c", "c", "c"]
    for idx in V.group_bootstrap(keys, n=50, seed=1):
        picked = pd.Series(keys).iloc[idx]
        for k, cnt in picked.value_counts().items():
            assert cnt % keys.count(k) == 0                                              # grupės imamos tik ištisai


def test_frozen_artifacts_unchanged():
    assert V.sha256(V.TARGETS_V63) == V.TARGETS_V63_SHA
    from v6 import profile as P
    fs = json.load(open("out_v6/stage2/feature_set_v6.json"))
    x = dict(fs)
    s = x.pop("sha256")
    x.pop("sha256_method")
    assert s == P.canonical_sha(x) == V.FEATURE_SET_SHA


def test_walk_forward_on_frozen_targets_has_no_violations():
    d = V.load_targets()
    for tid in V.load_config()["targets"]:
        wf = V.walk_forward(d, tid)                                                     # validate_split kviečiamas viduje
        for y, r in wf.items():
            assert all(c <= y - V.embargo_years(tid) for c in r["train_cohorts"])


def test_load_targets_refuses_wrong_hash(tmp_path):
    p = tmp_path / "t.csv.gz"
    p.write_bytes(b"x")
    with pytest.raises(ValueError):
        V.load_targets(str(p))


def test_d1_gate_coverage_by_type_and_thresholds():
    ex = pd.DataFrame({"cik": range(10), "exit_type": ["bankrupt"] * 5 + ["acquired"] * 3 + ["delisted_other"] * 2,
                       "exit_date": ["2015-06-30"] * 10, "cohort_year": [2014] * 10, "size_group": [0] * 10})
    prices = {i: pd.Series([1.0, 1.0], index=pd.to_datetime(["2014-12-31", "2015-06-15"])) for i in range(9)}
    g = DG.evaluate(ex, prices)
    assert g["overall"]["coverage"] == 0.9 and g["by_exit_type"]["bankrupt"]["coverage"] == 1.0
    assert g["by_exit_type"]["delisted_other"]["coverage"] == 0.5 and g["gate_pass"] is True
    prices.pop(0)
    g2 = DG.evaluate(ex, prices)
    assert g2["gate_pass"] is False                                                    # 80 % bendra < 90 %
    short = {i: pd.Series([1.0], index=pd.to_datetime(["2014-12-31"])) for i in range(10)}
    assert DG.evaluate(ex, short)["overall"]["coverage"] == 0.0                          # kainos baigiasi gerokai prieš išėjimą


def test_status_v64_and_bounds_keep_primary_labels():
    from v6 import survivorship_v64 as S
    assert S.status_v64("exit_in_window", "acquired") == "acquired_unknown"
    assert S.status_v64("exit_in_window", None) == "unknown_exit" and S.status_v64("complete", "acquired") == "complete"
    x = pd.DataFrame({TID: [1.0, 0.0, np.nan, np.nan], f"{TID}__status_v64": ["complete", "complete", "acquired_unknown", "bankrupt_exit"]})
    b = S.bounds(x, TID)
    assert b["complete_only"] == 0.5 and b["acquired_unknown_as_0"] == pytest.approx(1 / 3, abs=1e-4) and b["acquired_unknown_as_1"] == pytest.approx(2 / 3, abs=1e-4)
    assert b["bankrupt_scenario"] == pytest.approx(1 / 3, abs=1e-4)
    assert x[TID].isna().sum() == 2                                                        # pirminės etiketės nepakeistos
