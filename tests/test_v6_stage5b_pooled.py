"""V6.5b aprašomasis bendras AUC: tik skaito išsaugotas prognozes, kontroliuoja metų vidurkį, jokių H1 kohortų."""
import json

import numpy as np
import pandas as pd
import pytest

from v6 import experiments_v65b as X
from v6 import pooled_v65b as PO
from tests.test_v6_stage5b import META, _synthetic


def test_describe_pooled_vs_annual_and_ranked():
    f = pd.DataFrame({"year": [1] * 4 + [2] * 4, "_y": [0, 0, 1, 1] * 2, "score": [0.1, 0.2, 0.3, 0.4, 0.6, 0.7, 0.8, 0.9]})
    r = PO.describe(f)
    assert r["annual_mean_auc"] == 1.0 and r["pooled_auc_year_ranked"] == 1.0 and r["pooled_auc"] < 1.0   # skalės poslinkis tarp metų


def test_compute_reads_stored_predictions_and_checks_consistency(tmp_path, monkeypatch):
    monkeypatch.setattr(X, "GRIDS", {k: v[:1] for k, v in X.GRIDS.items()})
    for k, v in (("N_BOOT", 50), ("N_BOOT_COMPANY", 5), ("N_RANDOM", 5)):
        monkeypatch.setattr(X, k, v)
    d = _synthetic()
    for tid in X.TARGETS:
        X.run_job(tid, "logit", d, META, out_dir=str(tmp_path / "w"))
    X.aggregate(str(tmp_path / "w"), d, META, "test", str(tmp_path / "o"), str(tmp_path / "log.jsonl"))
    before = {p.name: p.read_bytes() for p in (tmp_path / "w").iterdir()}
    res = PO.compute(str(tmp_path / "w"), d, META, str(tmp_path / "o" / "results_v65b.json"))
    after = {p.name: p.read_bytes() for p in (tmp_path / "w").iterdir()}
    assert before == after                                            # prognozės nepakeistos
    for tid, T in res["targets"].items():
        assert T["models"]["logit"]["consistency_ok"] and T["models"]["rf"] == {"status": "missing_predictions"}
        assert all(v["consistency_ok"] for k, v in T["baselines"].items() if k != "random")
    R = json.load(open(tmp_path / "o" / "results_v65b.json"))
    R["targets"]["hg_biz_g12_v1"]["algorithms"]["logit"]["summary"]["auc"] += 0.01
    json.dump(R, open(tmp_path / "o" / "bad.json", "w"))
    with pytest.raises(ValueError):
        PO.compute(str(tmp_path / "w"), d, META, str(tmp_path / "o" / "bad.json"))
