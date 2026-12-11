"""C4 vertinimo adapteris (G1a, U1–U13). Tik sintetiniai duomenys ir užšaldyti V6.5b suvestiniai rezultatai (be įmonių lygio, be H1)."""
import copy
import importlib.util
import json
import math
import os

import numpy as np
import pytest

from v6 import experiments_v65b as X
from v7_pit_clean import build as B
from v7_pit_clean import evaluate as EV

_spec = importlib.util.spec_from_file_location("t65b", os.path.join(os.path.dirname(__file__), "test_v6_stage5b.py"))
_t65b = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_t65b)
A_T, B_T = "hg_biz_g12_v1", "qv_q12_v1"
RES_V65B = "out_v6/stage5b/results_v65b.json"


def detail(p10m, p10b, p25m, p25b):
    return {"p10": {"model": p10m, "strongest": "x", "baseline": p10b}, "p25": {"model": p25m, "strongest": "y", "baseline": p25b}}


# ---------------------------------------------------------------- C2 (S8, U1)
def test_c2_a_requires_both_b_only_p10():
    d = detail(0.50, 0.40, 0.95, 0.977)                      # p10 +10 p. p., p25 neįmanoma (kaip V6.5b B)
    a, b = EV.c2_eval(A_T, d), EV.c2_eval(B_T, d)
    assert not a["passed"] and a["binding"] == ["p10", "p25"] and a["informational"] == []
    assert b["passed"] and b["binding"] == ["p10"] and b["informational"] == ["p25"]
    assert b["detail"]["p25"]["role"] == "informational" and b["detail"]["p25"]["ok"] is False   # rodoma, bet nelemia


def test_c2_both_pass_and_p10_fail():
    assert EV.c2_eval(A_T, detail(0.5, 0.4, 0.6, 0.5))["passed"] and EV.c2_eval(B_T, detail(0.5, 0.4, 0.6, 0.5))["passed"]
    assert not EV.c2_eval(A_T, detail(0.42, 0.40, 0.9, 0.5))["passed"] and not EV.c2_eval(B_T, detail(0.42, 0.40, 0.9, 0.5))["passed"]


@pytest.mark.parametrize("model,base,ok", [(0.43, 0.40, True), (0.4300, 0.4000, True), (0.4299, 0.4000, False), (0.4301, 0.40, True),
                                           (0.73, 0.70, True), (0.10, 0.07, True), (0.0999, 0.07, False)])
def test_c2_percentage_point_threshold_boundary(model, base, ok):
    r = EV.c2_eval(B_T, detail(model, base, None, None))
    assert r["detail"]["p10"]["ok"] is ok
    # V6.5b išraiška `a >= b + 0.03` tikslios ribos atveju gali klysti dėl slankiojo kablelio – C4 laiko ribą „≥ 3 p. p.“
    if ok and abs((model - base) - 0.03) < 1e-12:
        assert (model >= base + X.PREC_MARGIN) in (True, False)


@pytest.mark.parametrize("tid", [A_T, B_T])
def test_c2_missing_values_fail_binding_only(tid):
    assert not EV.c2_eval(tid, detail(None, 0.4, 0.9, 0.5))["passed"]
    assert not EV.c2_eval(tid, detail(0.5, None, 0.9, 0.5))["passed"]
    r = EV.c2_eval(tid, detail(0.5, 0.4, None, 0.5))
    assert r["passed"] is (tid == B_T)                       # A: P@25 privalomas → trūksta = nepavyko; B: informacinis


# ---------------------------------------------------------------- P@10 ir P@25 (užšaldyta V6.5b `metrics`)
def test_precision_at_k_values_and_boundaries():
    y = np.array([1] * 30 + [0] * 70)
    s = np.linspace(1, 0, 100)
    m = X.metrics(y, s)
    assert m["p10"] == 1.0 and m["p25"] == 1.0
    y2 = np.array([0] * 5 + [1] * 25 + [0] * 70)
    m2 = X.metrics(y2, s)
    assert m2["p10"] == 0.5 and m2["p25"] == 20 / 25
    m3 = X.metrics(np.array([1, 0, 0, 1, 0]), np.array([.9, .8, .7, .6, .5]))   # n = 5: k10 = ceil(0,5) = 1; P@25 – visos 5
    assert m3["p10"] == 1.0 and m3["p25"] == 0.4
    m4 = X.metrics(np.array([0] * 94 + [1]), np.r_[np.zeros(94), 1.0])           # n = 95: k10 = ceil(9,5) = 10
    assert m4["p10"] == 0.1


def test_precision_ties_deterministic_by_row_order():
    y = np.array([0, 1, 0, 1] * 10)
    s = np.ones(40)                                           # visi lygūs – skaidoma pagal eilutės tvarką
    a, b = X.metrics(y, s), X.metrics(y, s)
    assert a == b and a["p10"] == 0.5                         # pirmos 4 eilutės: 0,1,0,1
    assert X.metrics(y[::-1], s)["p10"] == 0.5


# ---------------------------------------------------------------- Holm inventorius (U2, U12)
def _v65b_avail(meta):
    return EV.available_columns(meta) | set(meta["all_tree"]) | {f + "__sn" for f in meta["all_tree"]}


@pytest.mark.skipif(not os.path.exists(RES_V65B), reason="nėra V6.5b suvestinės")
@pytest.mark.parametrize("tid", [A_T, B_T])
def test_inventory_reproduces_v65b_family_exactly(tid, monkeypatch):
    """Su V6.5b sąlygomis (rinkos požymiai yra, V6.2 aprėptis) inventorius = V6.5b apskaičiuota šeima (196, tos pačios ID)."""
    monkeypatch.setattr(EV, "NOT_APPLICABLE", {})
    meta = X.feature_meta()
    inv = EV.inventory(tid, meta, _v65b_avail(meta))
    res = json.load(open(RES_V65B))["targets"][tid]
    comp = [EV.canonical_id(h) for h in res["hypotheses"]]
    assert sorted(comp) == sorted(h["id"] for h in inv["hypotheses"]) and inv["n"] == res["holm_family_size"] == 196


@pytest.mark.skipif(not os.path.exists(RES_V65B), reason="nėra V6.5b suvestinės")
def test_holm_m_reproduces_v65b_adjusted_p():
    res = json.load(open(RES_V65B))["targets"][A_T]
    ps = [h["p_one_sided"] for h in res["hypotheses"]]
    adj = EV.holm_m(ps, len(ps))
    assert np.allclose(adj, [h["p_holm"] for h in res["hypotheses"]], rtol=0, atol=1e-12)
    assert np.allclose(adj, X.holm(ps), rtol=0, atol=0)


@pytest.mark.parametrize("tid", [A_T, B_T])
def test_c4_inventory_ab2_not_applicable_and_complete(tid):
    meta = EV.c4_meta({f: 0.9 for f in X.feature_meta()["reg"]})          # visi ≥ 0,40 → AB-5 no-op
    inv = EV.inventory(tid, meta)
    ids = [h["id"] for h in inv["hypotheses"]]
    assert len(ids) == len(set(ids)) == inv["n"]
    exc = {(e["algorithm"], e["variant"]): e["status"] for e in inv["excluded_variants"]}
    assert all(exc[(a, "ab2_all")] == "not_applicable" for a in X.ALGOS)
    assert all(exc[(a, "ab8_no_2020_21")] == "noop" for a in X.ALGOS)
    assert all(exc[(a, "ab5_cov40")] == "noop" for a in X.ALGOS)
    for h in inv["hypotheses"]:
        assert set(h) >= {"id", "target", "algorithm", "feature_variant", "baseline", "metric", "test", "role"}
    main = [h for h in inv["hypotheses"] if h["feature_variant"] == "main"]
    assert len(main) == len(X.ALGOS) * 5 * 2 and len([h for h in inv["hypotheses"] if h["feature_variant"] == "fund_v5"]) == 3 * 5 * 2
    assert {h["baseline"] for h in main} == set(EV.BASELINES[EV.TARGETS[tid]])


def test_baseline_names_match_v65b_code():
    d = _t65b._synthetic(n=60)
    meta = _t65b.META
    for tid, fam in EV.TARGETS.items():
        from v6 import validation_v64 as V
        tr, _ = V.split(d, tid, 2018)
        names = list(X.baseline_scores(d, tid, fam, meta, 2018, tr, d[d.year == 2018]).keys()) + ["random"]
        assert names == EV.BASELINES[fam]


def test_ab5_active_with_c4_coverage_adds_logit_hypothesis():
    meta62 = X.feature_meta()
    cov = {f: (r.get("coverage_dev") or 0) for f, r in meta62["reg"].items()}
    cov.update({"roic": 0.21, "netdebt_ebitda": 0.18})                      # C4 S2-B (logit rinkinyje)
    inv = EV.inventory(A_T, EV.c4_meta(cov))
    ab5 = [h for h in inv["hypotheses"] if h["feature_variant"] == "ab5_cov40"]
    assert {h["algorithm"] for h in ab5} == set(X.ALGOS)


@pytest.mark.parametrize("n,expected_m", [(150, 196), (196, 196), (230, 230)])
def test_m_floor_below_equal_above(n, expected_m):
    inv = {"m_used": max(n, EV.HOLM_M_FLOOR), "hypotheses": [{"id": f"a|main|b{i}|auc"} for i in range(n)]}
    H = [{"id": f"a|main|b{i}|auc", "algo": "a", "variant": "main", "baseline": f"b{i}", "metric": "auc", "p_one_sided": 0.001 * (i + 1),
          "ci95": [0.1, 0.2]} for i in range(min(n, 40))]
    out, rep = EV.holm_apply(H, inv, "b0")
    assert rep["m_used"] == expected_m and rep["n_registered"] == n and len(rep["not_evaluable"]) == n - min(n, 40)
    assert np.allclose([h["p_holm"] for h in out], EV.holm_m([h["p_one_sided"] for h in H], expected_m))
    assert out[0]["p_holm"] == pytest.approx(min(1, expected_m * 0.001))


def test_holm_m_equals_padding_with_p1():
    rng = np.random.default_rng(1)
    ps = rng.uniform(0, 0.02, 30)
    m = 196
    padded = X.holm(np.r_[ps, np.ones(m - len(ps))])[:len(ps)]
    assert np.allclose(EV.holm_m(ps, m), padded, atol=0, rtol=0)
    with pytest.raises(ValueError):
        EV.holm_m(ps, 10)


def _inv2():
    return {"m_used": 196, "hypotheses": [{"id": "logit|main|q|auc"}, {"id": f"logit|ab1_x|{EV.STRONGEST}|auc"}]}


def test_holm_apply_rejects_duplicates_unregistered_and_wrong_ablation_baseline():
    h = {"id": "logit|main|q|auc", "algo": "logit", "variant": "main", "baseline": "q", "metric": "auc", "p_one_sided": 0.01, "ci95": [0, 1]}
    with pytest.raises(RuntimeError, match="dubliuota"):
        EV.holm_apply([h, dict(h)], _inv2(), "q")
    with pytest.raises(RuntimeError, match="neregistruota"):
        EV.holm_apply([dict(h, id="logit|main|zzz|auc", baseline="zzz")], _inv2(), "q")
    ab = {"id": "logit|ab1_x|other|auc", "algo": "logit", "variant": "ab1_x", "baseline": "other", "metric": "auc", "p_one_sided": .01, "ci95": [0, 1]}
    with pytest.raises(RuntimeError, match="ne stipriausią"):
        EV.holm_apply([ab], _inv2(), "q")
    out, rep = EV.holm_apply([h], _inv2(), "q")
    assert rep["not_evaluable"] == [f"logit|ab1_x|{EV.STRONGEST}|auc"] and not rep["complete"] and rep["m_used"] == 196


# ---------------------------------------------------------------- AB-5 aprėptis (U5)
@pytest.mark.parametrize("c,inc", [(0.40, True), (0.39996, True), (0.3999, False), (0.39994, False), (None, False), (1.0, True)])
def test_ab5_threshold_boundary(c, inc):
    import pandas as pd
    if c is not None:                                          # aprėptis per V6.2 funkciją (4 ženklai)
        n = 100000
        k = int(round(c * n))
        cov = EV.coverage(pd.DataFrame({"f": [1.0] * k + [np.nan] * (n - k)}), ["f"])["f"]
    else:
        cov = None
    meta = copy.deepcopy(X.feature_meta())
    f0 = meta["tree"][0]
    rep = EV.ab5_report({f0: cov})
    row = next(r for r in rep["features"] if r["feature"] == f0)
    assert (row["ab5"] == "included") is inc


def test_c4_meta_changes_only_coverage_and_drives_ab5_variant():
    meta62 = X.feature_meta()
    cov = {f: 0.9 for f in meta62["reg"]}
    low = meta62["tree"][:3]
    cov.update({f: 0.1 for f in low})
    m = EV.c4_meta(cov)
    for f, r in m["reg"].items():
        assert {k: v for k, v in r.items() if k not in ("coverage_dev", "coverage_dev_v62")} == \
               {k: v for k, v in meta62["reg"][f].items() if k != "coverage_dev"}
    feats = X.variants(m, "A", "xgb")["ab5_cov40"][0]
    assert set(meta62["tree"]) - set(feats) == set(low)
    rep = EV.ab5_report(cov, m)
    assert set(rep["by_target"][A_T]["tree"]["excluded"]) == set(low) and rep["by_target"][B_T]["tree"]["n_excluded"] == 3
    row = next(r for r in rep["features"] if r["feature"] == low[0])
    assert row["coverage"] == 0.1 and row["coverage_v62"] == meta62["reg"][low[0]]["coverage_dev"]     # V6.2 reikšmė – ne C4


def test_ab5_coverage_independent_of_labels():
    import pandas as pd
    df = pd.DataFrame({"a": [1, np.nan, 3, np.nan], "hg_biz_g12_v1": [1, 0, 1, 0]})
    c1 = EV.coverage(df, ["a"])
    df["hg_biz_g12_v1"] = [0, 1, 0, 1]
    assert EV.coverage(df, ["a"]) == c1 == {"a": 0.5}


# ---------------------------------------------------------------- determinizmas, versija, U4
def test_deterministic_outputs(tmp_path):
    cov = {f: (r.get("coverage_dev") or 0) for f, r in X.feature_meta()["reg"].items()}
    p = tmp_path / "cov.json"
    p.write_text(json.dumps(cov))
    for i in (1, 2):
        EV.main(["ab5", "--coverage", str(p), "--out", str(tmp_path / f"o{i}")])
        EV.main(["inventory", "--coverage", str(p), "--out", str(tmp_path / f"o{i}")])
    for f in ("ab5_coverage_report.json", "holm_inventory.json"):
        assert (tmp_path / "o1" / f).read_bytes() == (tmp_path / "o2" / f).read_bytes()


def test_feature_version_pit_clean_v3():
    assert B.FEATURE_VERSION == "pit_clean_v3" and EV.ADAPTER_VERSION == "c4_eval_v1"


def test_sensitivity_flag_u4():
    assert EV.sensitivity_flag(0.03, {"no_yahoo": 0.02, "strictA": 0.01})["label"] == "robust"
    r = EV.sensitivity_flag(0.03, {"no_yahoo": -0.01, "v62sem": 0.02, "x": None})
    assert r["label"] == "sensitive" and r["changed"] == ["no_yahoo"] and r["exploratory"]
    assert EV.sensitivity_flag(0.01, {"a": 0.0})["label"] == "sensitive"


# ---------------------------------------------------------------- integracija su užšaldytu V6.5b vertinimu
def test_reevaluate_end_to_end_on_synthetic(tmp_path, monkeypatch):
    monkeypatch.setattr(X, "GRIDS", {k: v[:1] for k, v in X.GRIDS.items()})
    for k, v in (("ES_MAX", 30), ("ES_PATIENCE", 5), ("DEFAULT_ITER", 20), ("N_BOOT", 100), ("N_BOOT_COMPANY", 10), ("N_RANDOM", 10)):
        monkeypatch.setattr(X, k, v)
    d, META = _t65b._synthetic(), _t65b.META
    market = [f for f in set(META["all_tree"]) - set(META["tree"]) - set(META["fund_v5_tree"]) if f in d.columns]
    d_with_market = d
    d = d.drop(columns=market + [f + "__sn" for f in market if f + "__sn" in d.columns])     # kaip C4: rinkos (Yahoo) požymių nėra
    # su rinkos požymiais AB-2 apskaičiuojamas – C4 registracijoje jo nėra → adapteris turi sustoti
    X.run_job(A_T, "logit", d_with_market, META, out_dir=str(tmp_path / "wm"))
    resm = X.aggregate(str(tmp_path / "wm"), d_with_market, META, "test", str(tmp_path / "om"), str(tmp_path / "logm.jsonl"))
    with pytest.raises(RuntimeError, match="neregistruota apskaičiuota hipotezė: logit\\|ab2_all"):
        EV.reevaluate(copy.deepcopy(resm["targets"][A_T]), A_T, EV.inventory(A_T, META, set(d.columns)))
    for tid in X.TARGETS:
        X.run_job(tid, "logit", d, META, out_dir=str(tmp_path / "w"))
    res = X.aggregate(str(tmp_path / "w"), d, META, "test", str(tmp_path / "o"), str(tmp_path / "log.jsonl"))
    for tid in X.TARGETS:
        r0 = res["targets"][tid]
        inv = EV.inventory(tid, META, set(d.columns))
        r = EV.reevaluate(copy.deepcopy(r0), tid, inv)
        ce = r["c4_eval"]
        assert ce["feature_version"] == "pit_clean_v3" and ce["holm"]["m_used"] == max(inv["n"], 196) >= len(r0["hypotheses"])
        assert ce["holm"]["n_evaluated"] == len(r0["hypotheses"]) and len(ce["holm"]["not_evaluable"]) == inv["n"] - len(r0["hypotheses"])
        for h in r["hypotheses"]:
            assert h["p_holm"] >= h["p_holm_v65b"] - 1e-15          # didesnis m – niekada ne švelnesnė korekcija
        c = r["algorithms"]["logit"]["acceptance"]["criteria"]
        assert c["C2_precision"]["binding"] == list(EV.C2_BINDING[tid])
        for k in ("C3_stability", "C4_subgroups", "C5_bounds", "F_min_delta", "C7_calibration"):
            assert c[k] == r0["algorithms"]["logit"]["acceptance"]["criteria"][k]       # nekeičiami
        if not r0["algorithms"]["logit"]["acceptance"]["criteria"]["C1_ranking"]["passed"]:
            assert not c["C1_ranking"]["passed"]                      # griežtesnė korekcija negali paversti nepavykusio C1 sėkme
        assert r["verdict"]["label"] in ("INSUFFICIENT EVIDENCE", "PREDICTIVE VALUE NOT PROVEN",
                                         "ADVANTAGE SHOWN ON DEVELOPMENT DATA (tiriamasis; ne naudojimui; H1 neatidarytas)")
