"""4.4.1: švarus žlugimo tikslas, atsitiktinio baseline'o tyrimas, nepriklausoma 10-K imtis."""
import datetime as dt
import hashlib
import json
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from v5 import exit_semantics as XS  # noqa: E402
from v5 import run_stage441 as R  # noqa: E402
from v5 import tenk_indep as TI  # noqa: E402

D = dt.date


def test_clean_target_definition_never_turns_unknown_into_negative():
    nan = float("nan")
    assert R.clean_target(1.0, "2017-03-01", "bankruptcy") == (1.0, "bankruptcy")
    assert R.clean_target(1.0, "2017-03-01", "distress_delisting") == (1.0, "distress_delisting")
    for cat in ("exchange_transfer", "exchange_removal", "voluntary_delisting", "acquisition", "going_private", "unknown", None):
        y, why = R.clean_target(1.0 if cat not in ("acquisition", "going_private") else 0.0, "2017-03-01", cat)
        assert y != y and why == (cat or "unknown")                               # nepriskirta, ne 0
    assert R.clean_target(0.0, None, None) == (0.0, "no_exit_36m")
    y, why = R.clean_target(nan, None, None)
    assert y != y and why.startswith("s2_unlabeled")                              # nepilnas langas / nežinomas tipas
    y, why = R.clean_target(1.0, None, None)
    assert y != y                                                                  # S2 = 1 be išėjimo įrašo – ne 0


def test_exit_evidence_provenance_recorded():
    cat, fl = XS.detail([(D(2016, 3, 1), "8-K", "1.03,9.01"), (D(2016, 6, 1), "8-K", "3.01")], D(2016, 6, 30))
    assert cat == "bankruptcy" and fl["evidence"] == ["2016-03-01|8-K|1.03,9.01"]
    cat, fl = XS.detail([(D(2016, 1, 10), "8-K", "3.01"), (D(2016, 6, 28), "25-NSE", "")], D(2016, 6, 30))
    assert cat == "distress_delisting" and fl["evidence"] == ["2016-01-10|8-K|3.01"]
    assert XS.detail([], D(2016, 6, 30))[1]["evidence"] == []


def _oos(seed=0, n=3000):
    rng = np.random.default_rng(seed)
    years = np.repeat(np.arange(2015, 2022), n // 7)
    pr = (rng.random(len(years)) < 0.6).astype(int)
    df = pd.DataFrame({"year": years, "priced": pr, "distress36": (rng.random(len(years)) < np.where(pr == 1, 0.03, 0.1)).astype(float)})
    df = df.sort_values(["year", "priced"], ascending=[True, False], kind="stable").reset_index(drop=True)   # kaip visatoje: su kainomis pirmos
    rnd = R.baselines("distress36")["random"]
    df["p_random"] = np.concatenate([rnd(df[df.year == y]) for y in sorted(df.year.unique())])
    return df


def test_random_baseline_study_reproduces_and_reports_distribution():
    o = _oos()
    st = R.random_baseline_study(o, "distress36", n_rep=30)
    assert st["stored_equals_recomputed_scores"] and st["rows_identical_to_walk_forward"] and st["reproducible"]
    assert st["fixed_seed_auc_recomputed"] == st["fixed_seed_auc_stored_column"]
    assert st["ties_in_scores"] == 0 and st["missing_scores"] == 0
    r = st["reps"]
    assert r["n"] == 30 and r["min"] <= r["mean"] <= r["max"] and 0.4 < r["mean"] < 0.6 and len(r["values"]) == 30
    assert st["null_sd_analytic"] > 0 and abs(st["fixed_seed_z"]) < 6


def test_tenk_indep_strata_and_exclusions():
    assert TI.stratum("0001193125-26-000001", 123) == "Donnelley" and TI.stratum("0001628280-25-1", 1) == "Workiva"
    assert TI.stratum("0000012345-24-000001", 12345) == "Self-filed" and TI.stratum("0009999999-24-1", 5) == "Other"
    ex = TI.excluded_ciks()
    a = json.load(open("out_v5/stage4_parser_audit.json"))
    assert {int(d["cik"]) for d in a["documents"]} <= ex and len(ex) >= 80
    assert sum(TI.QUOTA.values()) == 100 and TI.SEED != "investai-v5-stage4-parser-audit-1"


class _FakeClient:
    stats = {}

    def __init__(self):
        self.calls = []

    def get(self, url, **k):
        self.calls.append(url)
        if url.endswith("company_tickers_exchange.json"):
            return json.dumps({"fields": ["cik", "name", "ticker", "exchange"],
                               "data": [[1000 + i, f"Co{i}", f"T{i}", "Nasdaq"] for i in range(40)]}).encode()
        if "/submissions/" in url:
            cik = int(url.split("CIK")[1][:10])
            agents = ["0001193125", "0001628280", "0001104659", "0001140361", "0001493152", "0001213900", f"{cik:010d}", "0009999999"]
            acc = f"{agents[cik % 8]}-2{cik % 6}-000001"
            return json.dumps({"sic": "3571", "filings": {"recent": {"form": ["10-K", "8-K"], "filingDate": [f"202{cik % 6}-03-01", "2024-01-01"],
                                                                     "accessionNumber": [acc, "x"], "primaryDocument": ["a.htm", "b.htm"]}}}).encode()
        if "frames" in url:
            return json.dumps({"data": [{"cik": 1003, "val": 5e8}]}).encode()
        raise RuntimeError(url)


def test_tenk_indep_selection_deterministic_and_frozen(monkeypatch):
    monkeypatch.setattr(TI, "excluded_ciks", lambda: {1000})
    p1, m1 = TI.select(_FakeClient(), D(2026, 12, 6))
    p2, m2 = TI.select(_FakeClient(), D(2026, 12, 6))
    assert p1 == p2 and all(p["cik"] != 1000 for p in p1)                         # deterministiška; išskirtos įmonės neįtrauktos
    assert all(m1["by_stratum"][s] <= TI.QUOTA[s] for s in m1["by_stratum"])
    assert any(p.get("manual_subset") for p in p1)
    body = json.dumps(p1, sort_keys=True, ensure_ascii=False)
    assert hashlib.sha256(body.encode()).hexdigest() == hashlib.sha256(json.dumps(p2, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def test_sic_6324_remains_insurer_and_excluded_owner_decision():
    from v5 import fin_class as FC
    assert FC.classify("6324")["class"] == "insurer" and FC.is_excluded("6324")


def test_clean_target_nan_exit_end_is_no_exit():
    # 4.4.1 pirmojo paleidimo klaida: pandas None → NaN, o NaN laikytas „išėjimu“ → visos eilutės be išėjimo tapo „unknown“
    assert R.clean_target(0.0, float("nan"), None) == (0.0, "no_exit_36m")
    assert R.clean_target(0.0, "", None) == (0.0, "no_exit_36m")
    s = pd.Series([None, "2017-01-01"], dtype=object)
    s2 = pd.DataFrame({"e": [None, "2017-01-01"]}).e.reindex([0, 1, 2])
    assert R._missing(s2[2]) and not R._missing(s[1])


def test_tenk_indep_refuses_to_overwrite_frozen_manifest(tmp_path):
    m = tmp_path / "m.json"
    m.write_text("{}")
    with pytest.raises(SystemExit):
        TI.main(["select", "--manifest", str(m)])
