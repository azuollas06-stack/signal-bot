"""C4 mokymo adapteris – tik sintetiniai duomenys (tikras mokymas – 5 etapas, atskiras leidimas)."""
import importlib.util
import json
import os

import numpy as np
import pandas as pd
import pytest

from v6 import experiments_v65b as X
from v7_pit_clean import train as TR

_spec = importlib.util.spec_from_file_location("t65b", os.path.join(os.path.dirname(__file__), "test_v6_stage5b.py"))
_t65b = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_t65b)
META = _t65b.META
TID = "hg_biz_g12_v1"
YEARS = range(2016, 2019)


@pytest.fixture()
def small(monkeypatch):
    monkeypatch.setattr(X, "GRIDS", {k: v[:2] for k, v in X.GRIDS.items()})
    return _t65b._synthetic(n=120)


@pytest.mark.parametrize("algo", ["logit", "hgb"])
def test_every_model_saved_and_reproduces_run_job_predictions(small, tmp_path, algo):
    out, models = tmp_path / "pred", tmp_path / "models"
    info, man = TR.run(TID, algo, small, META, str(out), str(models), "sha-test", years=YEARS)
    n_fits = sum(len(v.get("fits", {})) for v in info["variants"].values())
    assert man["n_models"] == n_fits > 0 and man["unmatched_fits"] == 0
    pred = pd.read_csv(out / f"pred_{TID}_{algo}.csv.gz")
    el = X.eligible(small, TID)
    checked = 0
    for rec in man["models"]:
        assert os.path.exists(models / rec["file"]) and rec["train_keys_sha256"] and rec["features"]
        if rec["variant"] not in ("main", "cd"):
            continue
        m = TR.load_model(str(models), rec)
        pr = el[el.year == rec["test_year"]]
        s = m.predict_proba(pr[rec["features"]])[:, 1]
        ref = pred[(pred.variant == rec["variant"]) & (pred.year == rec["test_year"])].score.values
        assert np.max(np.abs(s - ref)) < TR.TOL
        checked += 1
    assert checked >= 2 * len([y for y in YEARS if info["years"][y]["usable"]])
    js = json.load(open(models / f"models_manifest_{TID}_{algo}.json"))
    assert js["dataset_sha256"] == "sha-test" and js["predictions_sha256"]


def test_model_sha_checked_on_load(small, tmp_path):
    info, man = TR.run(TID, "logit", small, META, str(tmp_path / "p"), str(tmp_path / "m"), "x", years=YEARS)
    rec = dict(man["models"][0], sha256="0" * 64)
    with pytest.raises(RuntimeError, match="SHA"):
        TR.load_model(str(tmp_path / "m"), rec)


@pytest.mark.parametrize("algo", ["logit", "hgb"])
def test_s9_refit_with_saved_configs_reproduces_original_exactly(small, tmp_path, algo):
    out = tmp_path / "pred"
    X.run_job(TID, algo, d=small, meta=META, years=YEARS, out_dir=str(out))
    info = json.loads(json.dumps(json.load(open(out / f"pred_{TID}_{algo}.json")), default=str))   # kaip išsaugota (JSON)
    ref = pd.read_csv(out / f"pred_{TID}_{algo}.csv.gz")
    pred, notes = TR.refit_main(TID, algo, small, META, info)
    r = TR.compare_preds(pred, ref[ref.variant == "main"])
    assert r["passed"] and r["key_mismatch"] == 0 and r["max_abs_diff"] < 1e-9


def test_compare_preds_detects_value_and_key_differences():
    a = pd.DataFrame({"variant": "main", "year": 2016, "cik": [1, 2], "t": ["2016-12-31"] * 2, "score": [0.1, 0.2]})
    b = a.copy()
    b.loc[1, "score"] += 1e-6
    assert not TR.compare_preds(a, b)["passed"]
    c = a.iloc[:1]
    r = TR.compare_preds(a, c)
    assert not r["passed"] and r["key_mismatch"] == 1
    assert TR.compare_preds(a, a.copy())["passed"]


def test_s9_c4_mode_refused_without_passed_original(tmp_path):
    rep = tmp_path / "rep.json"
    rep.write_text(json.dumps({"target": TID, "algo": "xgb", "mode": "original", "passed": False}))
    (tmp_path / f"pred_{TID}_xgb.json").write_text(json.dumps({"variants": {"main": {"fits": {}}}}))
    with pytest.raises(RuntimeError, match="tik po sėkmingo"):
        TR.s9(TID, "xgb", "c4", str(tmp_path), str(tmp_path / "o"), str(rep), str(tmp_path))


def test_replicas_compare(tmp_path):
    for d in ("a", "b"):
        (tmp_path / d).mkdir()
        pd.DataFrame({"variant": "main", "year": 2016, "cik": [1], "t": ["2016-12-31"], "score": [0.5]}).to_csv(
            tmp_path / d / "pred_x_logit.csv.gz", index=False)
    assert TR.compare_replicas(str(tmp_path / "a"), str(tmp_path / "b"))["passed"]
    pd.DataFrame({"variant": "main", "year": 2016, "cik": [1], "t": ["2016-12-31"], "score": [0.6]}).to_csv(
        tmp_path / "b" / "pred_x_logit.csv.gz", index=False)
    assert not TR.compare_replicas(str(tmp_path / "a"), str(tmp_path / "b"))["passed"]
