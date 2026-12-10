"""H1 E2: mokymas tik ≤ 2021 (S2 A), registruota XGBoost procedūra (V6.5b tune), ablacijos su pirminio konfigūracija,
fiksuotas parsimoninis logit, deterministiškumas, serializacijos atkuriamumas, V6.5b kodo kelio atitikimas, užšaldymo manifestas,
užantspauduoti keliai ir E1 failų nekeičiamumas. Tik sintetiniai duomenys."""
import json
import os

import numpy as np
import pandas as pd
import pytest

from tests.test_v6_stage5b import META, _synthetic
from v6 import experiments_v65b as X
from v6 import h1_e2 as E
from v6 import h1_stats as S
from v6.h1_guard import SealedReadGuard, is_sealed


@pytest.fixture
def fast(monkeypatch):
    monkeypatch.setattr(X, "GRIDS", {k: v[:2] for k, v in X.GRIDS.items()})
    monkeypatch.setattr(X, "ES_MAX", 30)
    monkeypatch.setattr(X, "ES_PATIENCE", 5)


@pytest.fixture(scope="module")
def data():
    return _synthetic()


def test_constants_match_registration():
    man = json.load(open("out_v6/h1_registration/e1_manifest.json"))
    txt = json.dumps(man)
    for p, s in E.REGISTERED.items():
        assert s in txt and E.V.sha256(p) == s
    assert E.AB1_KEYS == S.AB1_GROUPS and len(E.AB1_KEYS) == 11
    assert E.SECONDARY == S.SECONDARY and S.PRIMARY == "xgb" and S.STRONGEST == "pars_logit"
    assert (E.ANCHOR, E.TRAIN_MAX_YEAR, E.INNER_VAL_YEAR, E.INNER_TRAIN_MAX_YEAR, E.TID) == (2023, 2021, 2021, 2019, "hg_biz_g12_v1")
    assert len(X.GRIDS["xgb"]) == 8 and (X.ES_MAX, X.ES_PATIENCE, X.SEED, X.THREADS) == (2000, 100, 0, 4)
    for p, s in E.FROZEN_CODE.items():
        assert E.V.sha256(p) == s, p


def test_xgb_part_training_scope_and_ablations(fast, data):
    recs, blobs, preds, extra = E.fit_part(data, META, "xgb")
    assert set(recs) == {"xgb"} | {S.ab(g) for g in S.AB1_GROUPS}
    pit = extra["pit"]
    assert pit["all_ok"] and max(pit["train_cohorts"]) == 2021 and pit["inner_val_cohort"] == [2021]
    assert max(pit["inner_train_cohorts"]) <= 2019 and pit["no_rows_after_2021"]
    main = recs["xgb"]
    assert main["tuned"] and main["cfg"] in X.GRIDS["xgb"] and main["tuning"]["inner_val_cohort"] == 2021
    reg = META["reg"]
    for g in S.AB1_GROUPS:
        r = recs[S.ab(g)]
        assert (r["cfg"], r["n_iter"]) == (main["cfg"], main["n_iter"])          # pirminio konfigūracija ir iteracijos
        if g == "new_v6":
            assert all(reg[f]["origin"] != "v6" for f in r["features"])
        else:
            assert all(reg[f]["group"] != g for f in r["features"])
        assert set(r["features"]) != set(main["features"])                     # ne no-op
    assert all(len(p) == recs["xgb"]["check_rows"] for p in preds.values())


def test_training_is_deterministic_bytes_and_predictions(fast, data):
    a = E.fit_part(data, META, "xgb")
    b = E.fit_part(data, META, "xgb")
    for n in a[0]:
        assert a[0][n]["model_sha256"] == b[0][n]["model_sha256"]
        assert np.array_equal(a[2][n], b[2][n])


@pytest.mark.parametrize("part", ["hgb", "lgbm", "cat", "base"])
def test_other_parts_and_serialization_roundtrip(fast, data, part):
    recs, blobs, preds, extra = E.fit_part(data, META, part)
    chk = X.eligible(data, E.TID)
    chk = chk[chk.year == E.CHECK_YEAR]
    for n, (fmt, b) in blobs.items():
        m = E.deserialize(fmt, b)
        p = m.predict_proba(chk[recs[n]["features"]])[:, 1]
        assert np.max(np.abs(p - preds[n])) <= E.REPRO_TOL
    if part == "base":
        pl = recs["pars_logit"]
        assert pl["cfg"] == {"C": 0.1, "penalty": "l2"} and pl["n_features_spec"] == 7 and not pl["tuned"]
        assert set(extra["rule_signs"]) == {"last_growth", "accel", "size"} and extra["rule_signs"]["last_growth"]["sign"] == 1
        assert max(recs["ipw_availability"]["train_cohorts"]) == 2021
        assert extra["train_ciks"]["n"] == len(extra["train_ciks"]["list"]) > 0
    else:
        assert recs[part]["tuned"] and recs[part]["cfg"] in X.GRIDS[part]


def test_e2_code_path_reproduces_v65b_run_job(fast, data, tmp_path):
    X.run_job(E.TID, "xgb", data, META, years=[2021], out_dir=str(tmp_path))
    res = E.v65b_check(data, META, str(tmp_path))
    assert res["all_ok"], res
    assert set(res["models"]) == {"xgb"} | {S.ab(g) for g in S.AB1_GROUPS}


def test_freeze_end_to_end_manifest(fast, data, tmp_path):
    ref = tmp_path / "ref"
    X.run_job(E.TID, "xgb", data, META, years=[2021], out_dir=str(ref))
    chk = tmp_path / "chk"
    chk.mkdir()
    json.dump(E.v65b_check(data, META, str(ref)), open(chk / "v65b_check.json", "w"))
    for rep in ("a", "b"):
        for part in E.PARTS:
            E.write_part(str(tmp_path / rep), part, *E.fit_part(data, META, part))
    out = tmp_path / "h1_models"
    with SealedReadGuard() as g:
        man = E.freeze(data, META, str(tmp_path / "a"), str(tmp_path / "b"), str(chk), out_dir=str(out), guard=g, commit="test")
    c = man["checks"]
    assert c["all_ok"] and c["replicates_all_ok"] and c["reload_all_ok"] and c["v65b_reproduction_all_ok"] and c["e2_scope"]["anchor_2023"]
    # CatBoost CBM įrašo atsitiktinį modelio GUID → baitai skiriasi, prognozės tapačios; kiti formatai – baitų tapatumas
    assert all(v["bytes_identical"] for n, v in c["replicates"].items() if n != "cat")
    assert c["replicates"]["cat"]["max_abs_pred_diff"] == 0.0
    assert c["guard"]["sealed_opened"] == []
    assert set(man["models"]) == {"xgb", "hgb", "lgbm", "cat", "pars_logit", "ipw_availability"} | {S.ab(g) for g in S.AB1_GROUPS}
    for n, m in man["models"].items():
        f = out / os.path.basename(m["file"])
        assert E.V.sha256(str(f)) == m["file_sha256"]
        import gzip
        assert E.sha_bytes(gzip.decompress(f.read_bytes())) == m["model_sha256"]
    txt = (out / "e2_manifest.json").read_text()
    assert '"score"' not in txt and '"pred"' not in txt                       # jokių įmonių lygio prognozių
    assert "E3" in json.dumps(man["not_done"], ensure_ascii=False)
    assert not any(is_sealed(str(p)) for p in out.iterdir())


def test_rejects_post_2021_rows(data):
    T = data[["cik", "t", "year"]].head(3).copy()
    T["year"] = 2022
    with pytest.raises(AssertionError):
        X.prepare(T.assign(**{E.TID: 1}), T.copy(), T.assign(pfq=1.0, sector_hist="x"), META)


def test_output_paths_not_sealed_and_sealed_still_blocked():
    for p in ("out_v6/h1_models/e2_manifest.json", "out_v6/h1_models/xgb.ubj.gz", "out_v6/h1_models/train_ciks.txt"):
        assert not is_sealed(p)
    for p in ("out_v6/h1/x.csv", "work_h1/y", "out_v6/h1_models/h1_predictions.csv"):
        assert is_sealed(p)


def test_workflow_commits_only_frozen_models():
    wf = open(".github/workflows/h1_e2.yml").read()
    add = [l for l in wf.splitlines() if "git add" in l]
    assert add and all("out_v6/h1_models" in l and "work_" not in l for l in add)
    assert "retention-days: 3" in wf and "48500743738" in wf and "47643988739" in wf


# ---------------------------------------------------------------- užšaldyti E2 artefaktai (run 48589238601) – nekeičiami
E2_MANIFEST_SHA = "dc6eee5fa90ff1b67629305f30500f21e285bd0d38baf6df72ba753a744a7c08"


def test_frozen_e2_artifacts_unchanged():
    import gzip
    p = "out_v6/h1_models/e2_manifest.json"
    assert E.V.sha256(p) == E2_MANIFEST_SHA
    man = json.load(open(p))
    assert man["code_commit"].startswith("c04fbb0") and man["training"]["train_cohorts"][-1] == 2021
    assert man["checks"]["v65b_reproduction_all_ok"] and man["checks"]["reload_all_ok"] and man["checks"]["e2_scope"]["anchor_2023"]
    assert man["checks"]["guard"]["sealed_opened"] == []
    for n, m in man["models"].items():
        f = os.path.join("out_v6", m["file"])
        assert E.V.sha256(f) == m["file_sha256"], n
        assert E.sha_bytes(gzip.decompress(open(f, "rb").read())) == m["model_sha256"], n
    fl = json.load(open("out_v6/h1_models/feature_lists.json"))
    assert E.V.sha256("out_v6/h1_models/feature_lists.json") == man["feature_lists_file_sha256"]
    assert all(E.P.canonical_sha(v["features"]) == v["sha256"] == man["models"][n]["features_sha256"] for n, v in fl.items())
    assert E.V.sha256("out_v6/h1_models/train_ciks.txt") == man["train_ciks"]["file_sha256"]
    # Iki E3 – užantspauduotų katalogų nėra. Po E3 (savininko leidimas 2026-12-10 18:49) `out_v6/h1` gali turėti TIK E3 suvestinėje
    # užregistruotus failus; vientisumas tikrinamas be atvėrimo (dydis ir git objekto ID).
    assert not os.path.exists("work_h1")
    if os.path.exists("out_v6/h1"):
        s = json.load(open("out_v6/h1_e3/e3_summary.json"))
        files = {k: v for k, v in s["sealed_files"].items() if k != "counts"}
        assert s["critical_all_ok"] and sorted(os.listdir("out_v6/h1")) == sorted(os.path.basename(v["path"]) for v in files.values())
        for v in files.values():
            assert os.stat(v["path"]).st_size == v["bytes"]
            idx = __import__("subprocess").run(["git", "ls-files", "-s", v["path"]], capture_output=True, text=True).stdout.split()
            assert idx and idx[1] == v["git_blob_sha1"], v["path"]
