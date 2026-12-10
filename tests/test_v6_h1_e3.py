"""H1 E3: V6.2 kodas vykdomas nepakeistas (bloko tekstas iš šaltinio), kodo grandinės SHA, užantspauduotas rašymas (tik į
užantspauduotus kelius, be perrašymo, neskaitomas), 2021 palyginimo logika, datų / unikalumo patikros, prieinamumo ir poslinkio
suvestinės be etikečių, workflow. Tik sintetiniai duomenys."""
import json
import os
import subprocess

import numpy as np
import pandas as pd
import pytest

from v6 import h1_e3 as E
from v6.h1_guard import SealedPathError, SealedReadGuard, is_sealed


def test_constants_and_pipeline_code_unchanged():
    assert (E.YEARS_E3, E.H1_YEARS, E.REPRO_YEAR, E.TID) == ([2021, 2023, 2024], [2023, 2024], 2021, "hg_biz_g12_v1")
    assert 2022 not in E.YEARS_E3 and E.REPRO_TOL == 1e-9 and E.MIN_AVAIL == 0.70
    for p, s in E.PIPELINE_CODE.items():
        assert E.V.sha256(p) == s, p
    assert E.V.sha256(E.E2_MANIFEST) == E.E2_MANIFEST_SHA
    rep = E.sha_report()
    assert all(v["expected"] == v["actual"] for k in ("registered_e1", "frozen_code", "pipeline_code") for v in rep[k].values())


def test_v62_block_is_verbatim_source_and_uses_no_form4_fred():
    code, sha = E.v62_block()
    src = open("v6/run_v62.py").read()
    import textwrap
    i, j = src.index("    " + E.BLOCK_START), src.index(E.BLOCK_END)
    j = src.index("\n", j)
    assert code == textwrap.dedent(src[i:j])
    assert len(code.splitlines()) > 80 and "FV.fund_features" in code and "NT.features" in code and "RG.build()" in code
    assert "F4_DIR" in code and "FRED_DIR" in code
    assert len(sha) == 64


def test_e3_guards_only_replace_dev_only_check():
    from v2 import guards as G2
    g = E._E3Guards(G2.Guards())
    assert g.check(E._E3Guards.DEV_ONLY, False) is True and g.replaced == [E._E3Guards.DEV_ONLY]
    with pytest.raises(G2.GuardError):
        g.check("kita patikra", False)


def test_sealed_write_only_sealed_paths_no_overwrite_not_readable(tmp_path, monkeypatch):
    monkeypatch.chdir(E.os.path.dirname(E.os.path.dirname(os.path.abspath(E.__file__))))
    with pytest.raises(PermissionError):
        E.sealed_write("out_v6/h1_e3/x.csv.gz", b"x")
    p = "work_h1/_e3_test_sealed.bin"
    try:
        info = E.sealed_write(p, b"abc")
        assert info["sha256"] == E.sha_bytes(b"abc") and info["bytes"] == 3
        out = subprocess.run(["git", "hash-object", "--no-filters", p], capture_output=True, text=True).stdout.strip()
        assert info["git_blob_sha1"] == out
        with pytest.raises(FileExistsError):
            E.sealed_write(p, b"zzz")
        with SealedReadGuard():
            with pytest.raises(SealedPathError):
                open(p, "rb")
    finally:
        if os.path.exists(p):
            os.remove(p)
        if os.path.isdir("work_h1") and not os.listdir("work_h1"):
            os.rmdir("work_h1")


def _frame(n=6, y=2021):
    return pd.DataFrame({"cik": range(n), "t": f"{y}-12-31", "year": y, "a": np.arange(n, dtype=float), "b": ["x"] * n,
                         "c": [np.nan] + [1.0] * (n - 1)})


def test_compare_frames_detects_value_nan_and_rowset_differences():
    a, b = _frame(), _frame()
    assert E.compare_frames(a, b, ["a", "b", "c"])["all_ok"]
    r = E.compare_frames(a, b.assign(a=b.a + 1e-12), ["a"])
    assert r["all_ok"]                                                   # ≤ 1e-9
    r = E.compare_frames(a, b.assign(a=b.a + 1e-6), ["a"])
    assert not r["all_ok"] and r["columns"]["a"]["mismatch"] == 6
    r = E.compare_frames(a, b.assign(c=1.0), ["c"])
    assert r["columns"]["c"]["nan_pattern_diff"] == 1 and not r["all_ok"]
    r = E.compare_frames(a, b.assign(b="y"), ["b"])
    assert r["columns"]["b"]["mismatch"] == 6
    r = E.compare_frames(a, b.iloc[:5], ["a"])
    assert not r["rowset_ok"] and r["only_a"] == 1
    assert not E.compare_frames(a, b, ["zz"])["all_ok"]


def _states(y):
    st = ["complete"] * 8 + ["exit_in_window", "excluded_financial", "data_missing"]
    ex = [None] * 8 + ["acquired", None, None]
    n = len(st)
    return pd.DataFrame({"cik": range(n), "t": f"{y}-12-31", "year": y, "fin_class_hist": "non_financial",
                         f"{E.TID}__status": st, f"{E.TID}__exit_type": ex,
                         f"{E.TID}__available": [f"{y + 2}-03-01"] * 8 + [None] * 3,
                         f"{E.TID}__window_end": f"{y + 1}-12-31",
                         f"{E.TID}__status_v64": [s if s != "exit_in_window" else "acquired_unknown" for s in st]})


def test_availability_dates_uniqueness_without_labels():
    S = pd.concat([_states(2023), _states(2024)], ignore_index=True)
    panel = S[["cik", "t", "year"]].assign(pfq=1.0, sector_hist="Gamyba", priced=1)
    a = E.availability(S, panel)
    assert a[2023]["eligible"] == 10 and a[2023]["complete"] == 8 and a[2023]["availability"] == 0.8 and a[2023]["s5_availability_ge_70pct"]
    assert a[2023]["exit_types_among_eligible"] == {"acquired_unknown": 1, "data_missing": 1}
    txt = json.dumps(a)
    assert "label" not in txt and "positive" not in txt and '"pos"' not in txt
    d = E.date_checks(S, pd.Timestamp("2026-12-10").date())
    assert d["all_ok"] and d["incomplete_window_rows"] == 0
    bad = S.copy()
    bad.loc[0, f"{E.TID}__available"] = "2027-05-01"
    assert not E.date_checks(bad, pd.Timestamp("2026-12-10").date())["all_ok"]
    u = E.uniqueness(panel, S)
    assert u["all_ok"]
    assert not E.uniqueness(pd.concat([panel, panel.iloc[:1]]), S)["all_ok"]


def test_drift_and_collapse_flags():
    rng = np.random.default_rng(0)
    dev = pd.DataFrame({"year": np.repeat(range(2012, 2022), 200), "f": rng.normal(size=2000), "g": rng.normal(size=2000)})
    h1 = pd.DataFrame({"year": np.repeat([2023, 2024], 200), "f": rng.normal(size=400) + 3, "g": np.where(rng.random(400) < 0.9, np.nan, 1.0)})
    r = E.drift(dev, h1, ["f", "g"])
    assert "f" in r["flags_vs_dev"]["major"]["2023"] and "g" in r["coverage_collapse"]["2024"]
    assert r["features"]["f"]["coverage"]["2023"] == 1.0


def test_summary_guard_against_label_information():
    E.assert_no_label_info({"availability": {"2023": {"complete": 3}}, "R3_targets_2021": {"columns": {"hg_biz_g12_v1": {}}}})
    for bad in ({"x": {"positive_rate": 0.1}}, {"x": {"pos": 3}}, {"x": {"label": 1}}):
        with pytest.raises(AssertionError):
            E.assert_no_label_info(bad)


def test_workflow_commits_sealed_only_after_success_and_no_e4():
    wf = open(".github/workflows/h1_e3.yml").read()
    assert "steps.build.outcome == 'success'" in wf and "out_v6/h1_e3" in wf
    assert "47643988739" in wf and "v62-fsn-*" in wf and "2022, 2023, 2024" in wf
    assert "h1_stats" not in wf and "predict" not in wf.lower()
    assert "retention-days: 3" in wf


def test_e2_and_e1_artifacts_still_unchanged():
    rep = E.sha_report()
    assert rep["e2_manifest"]["expected"] == rep["e2_manifest"]["actual"]
    assert all(v["expected"] == v["actual"] for v in rep["e2_model_files"].values())
