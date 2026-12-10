"""H1 S3 metodika: 30 Holm hipotezių be dublikatų, DeLong teisingumas, porinis įmonių bootstrap (poros ir klasteriai išsaugomi,
deterministinis), centruotas Wald, sprendimo taisyklės. Tik sintetiniai duomenys – jokių H1 failų."""
import copy
import json
import os

import numpy as np
import pytest
from sklearn.metrics import average_precision_score, roc_auc_score

from v6 import experiments_v65b as X
from v6 import h1_stats as S
from v6.h1_guard import REPO
from v6.h1_stats_audit import slow_delong


def test_family_has_exactly_30_unique_hypotheses():
    F = S.family()
    ids = [h["id"] for h in F]
    assert len(ids) == 30 and len(set(ids)) == 30
    for c in S.COHORTS:
        assert sum(h["cohort"] == c and h["criterion"] == "C1" for h in F) == 4
        assert sum(h["cohort"] == c and h["criterion"] == "C6" for h in F) == 11
    assert {(h["metric"], h["test"]) for h in F} == {("auc", "delong"), ("prauc", "boot_wald")}


def test_ab1_ablations_for_primary_are_distinct_and_not_noop():
    meta = X.feature_meta()
    v = X.variants(meta, "A", "xgb")
    base = set(v["main"][0])
    sets = {g: frozenset(v[f"ab1_{g}"][0]) for g in S.AB1_GROUPS}
    assert all(s < base for s in sets.values())                        # kiekviena pašalina bent vieną požymį
    assert len(set(sets.values())) == len(sets)                        # jokių dubliuotų hipotezių
    assert set(X.AB1_GROUPS) | {"new_v6"} == set(S.AB1_GROUPS)


def test_fast_weighted_metrics_equal_sklearn():
    rng = np.random.default_rng(3)
    y = (rng.random(500) < 0.25).astype(int)
    s = np.round(y + rng.standard_normal(500), 1)
    w = rng.integers(0, 4, 500)
    a, p = S.weighted_auc_ap(y, s, w)
    assert abs(a - roc_auc_score(y, s, sample_weight=w)) < 1e-12 and abs(p - average_precision_score(y, s, sample_weight=w)) < 1e-12


def test_delong_matches_direct_computation():
    rng = np.random.default_rng(5)
    y = (rng.random(300) < 0.2).astype(int)
    s1, s2 = np.round(y + rng.standard_normal(300), 1), np.round(0.5 * y + rng.standard_normal(300), 1)
    d = S.delong_paired(y, s1, s2)
    a1, a2, se = slow_delong(y, s1, s2)
    assert abs(d["auc_model"] - a1) < 1e-12 and abs(d["auc_base"] - a2) < 1e-12 and abs(d["se"] - se) < 1e-12
    assert S.delong_paired(y, s1, s1)["p_one_sided"] == 0.5


def test_bootstrap_preserves_pairs_and_clusters_and_is_deterministic():
    rng = np.random.default_rng(1)
    n = 200
    y = (rng.random(n) < 0.3).astype(int)
    s = y + rng.standard_normal(n)
    D, deg = S.paired_bootstrap(y, {"m": s, "b": s.copy()}, np.arange(n), [("m", "b")], b=200, seed=9)
    assert deg == 0 and np.all(D[("m", "b", "auc")] == 0) and np.all(D[("m", "b", "prauc")] == 0)   # poros išsaugotos
    cl = np.repeat(np.arange(50), 4)                                    # 4 eilutės vienai įmonei
    for w in S.cluster_weights(cl, 50, 3):
        assert np.all(w.reshape(50, 4) == w.reshape(50, 4)[:, :1])      # visos įmonės eilutės imamos kartu
    s2 = 0.5 * y + rng.standard_normal(n)
    a, _ = S.paired_bootstrap(y, {"m": s, "b": s2}, np.arange(n), [("m", "b")], b=100, seed=4)
    b, _ = S.paired_bootstrap(y, {"m": s, "b": s2}, np.arange(n), [("m", "b")], b=100, seed=4)
    c, _ = S.paired_bootstrap(y, {"m": s, "b": s2}, np.arange(n), [("m", "b")], b=100, seed=5)
    assert all(np.array_equal(a[k], b[k]) for k in a) and not np.array_equal(a[("m", "b", "auc")], c[("m", "b", "auc")])
    assert S.SEEDS == {"2023-12-31": 20231231, "2024-12-31": 20241231} and S.B == 10_000


def test_wald_is_centred_and_uncentred_tail_not_used_in_decisions():
    assert S.boot_wald(0.0, np.array([-0.1, 0.1, 0.05, -0.05]))["p_one_sided"] == 0.5
    src = open(os.path.join(REPO, "v6", "h1_stats.py")).read()
    assert "uncentered_tail(" not in src.split("def decide")[1]


def _passing():
    tests = {}
    for h in S.family():
        tests[h["id"]] = {"delta": 0.08, "ci95": [0.05, 0.11], "p": 1e-6}
    coh = {"gates": {"repro_ok": True, "pit_ok": True, "models_frozen_before_materialization": True, "cik_unique": True, "bootstrap_ok": True},
           "counts": {"pos": 300, "neg": 1700, "availability": 0.9},
           "metrics": {"xgb": {"p10": 0.6, "p25": 0.8}, "pars_logit": {"p10": 0.5, "p25": 0.7}},
           "subgroups": [{"name": "pfq=0", "pos": 50, "neg": 300, "ci95": [-0.02, 0.1]}],
           "bounds": {k: {"delta": 0.08, "ci95": [0.05, 0.11]} for k in ("base", "L", "U")}}
    R = {"cohorts": {c: copy.deepcopy(coh) for c in S.COHORTS}}
    for c in S.COHORTS:
        R["cohorts"][c]["tests"] = {k: v for k, v in tests.items() if f"|{c}|" in k}
    return R


def test_decision_rules():
    assert S.decide(_passing())["label"].startswith("ACCEPTED")
    c = S.COHORTS[1]
    for mutate in (lambda R: R["cohorts"][c]["tests"].__setitem__(f"C1|{c}|xgb|last_growth|prauc", {"delta": 0.01, "ci95": [-0.01, 0.03], "p": 0.2}),
                   lambda R: R["cohorts"][c]["metrics"]["xgb"].__setitem__("p25", 0.72),                       # C2
                   lambda R: R["cohorts"][c]["subgroups"].append({"name": "sector=X", "pos": 40, "neg": 100, "ci95": [-0.2, -0.01]}),  # C4
                   lambda R: R["cohorts"][c]["tests"].__setitem__(f"C6|{c}|xgb_ab1_augimas|pars_logit|auc", {"delta": 0.02, "ci95": [0.0, 0.04], "p": 0.04}),
                   lambda R: [R["cohorts"][c]["tests"][k].__setitem__("delta", 0.015) for k in R["cohorts"][c]["tests"]]):  # F
        R = _passing()
        mutate(R)
        assert S.decide(R)["label"] == "NOT PROVEN"
    for mutate in (lambda R: R["cohorts"][c]["counts"].__setitem__("pos", 29),
                   lambda R: R["cohorts"][c]["counts"].__setitem__("availability", 0.69),
                   lambda R: R["cohorts"][c]["gates"].__setitem__("repro_ok", False),
                   lambda R: R["cohorts"][c]["bounds"].__setitem__("U", {"delta": 0.02, "ci95": [-0.01, 0.05]}),           # C5 nestabilu
                   lambda R: R["cohorts"][c]["tests"].pop(f"C6|{c}|xgb_ab1_dydis|pars_logit|auc")):
        R = _passing()
        mutate(R)
        assert S.decide(R)["label"] == "INSUFFICIENT EVIDENCE"
    small = _passing()
    small["cohorts"][c]["subgroups"].append({"name": "sector=Y", "pos": 20, "neg": 100, "ci95": [-0.3, -0.1]})            # nepakankamas
    assert S.decide(small)["label"].startswith("ACCEPTED")


def test_holm_matches_manual_and_v65b():
    p = [0.01, 0.04, 0.03, 0.005]
    assert np.allclose(S.holm(p), [0.03, 0.06, 0.06, 0.02]) and np.allclose(S.holm(p), X.holm(p))


def test_stats_audit_record():
    r = json.load(open(os.path.join(REPO, "out_v6", "h1_readiness", "h1_stats_audit.json")))
    assert r["sealed_files_opened"] == [] and r["delong_vs_direct_max_abs_diff"] < 1e-10
    for s in r["scenarios"]:
        if s["name"].startswith("H0"):
            for k in ("delong_auc", "boot_wald_auc", "boot_wald_prauc"):
                assert abs(s["rejection_rate"][k] - 0.05) <= 3 * s["mc_se_at_0.05"]
