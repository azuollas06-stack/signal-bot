"""H1 S3 metodika (galutinė): Holm šeima m = 48 (C1, C6 robustiškumas, D6 diagnostika), ΔPR-AUC apatinės ribos, DeLong,
vienas bendras CIK ėmimas visoms hipotezėms ir rinkiniams, deterministiškumas, centruotas Wald, sprendimo taisyklės (C6 = B),
simuliacinio audito įrašai. Tik sintetiniai duomenys – jokių H1 failų."""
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

AUDIT_V2 = os.path.join(REPO, "out_v6", "h1_readiness", "h1_stats_audit_v2.json")


# ---------------------------------------------------------------- šeima: C1, C6 (robustiškumas), D6 (diagnostika)
def test_family_final_b_has_48_unique_with_c6_robustness_and_d6_diagnostic():
    assert S.C6_RULE == "robustness_gate"
    F = S.family()
    ids = [h["id"] for h in F]
    assert len(ids) == 48 and len(set(ids)) == 48
    for c in S.COHORTS:
        c1 = [h for h in F if h["cohort"] == c and h["criterion"] == "C1"]
        c6 = [h for h in F if h["cohort"] == c and h["criterion"] == "C6"]
        d6 = [h for h in F if h["cohort"] == c and h["criterion"] == "D6"]
        assert len(c1) == 2 and len(c6) == 11 and len(d6) == 11
        assert {(h["baseline"], h["metric"]) for h in c1} == {(b, "auc") for b in ("pars_logit", "last_growth")}
        assert all(h["model"] == f"xgb_ab1_{h['group']}" and h["baseline"] == "pars_logit" and "robustiškumas" in h["role"] for h in c6)
        assert all(h["model"] == "xgb" and h["baseline"] == f"xgb_ab1_{h['group']}" and "ne kriterijus" in h["role"] for h in d6)
        assert {h["group"] for h in c6} == {h["group"] for h in d6} == set(S.AB1_GROUPS)
    assert {(h["metric"], h["test"]) for h in F} == {("auc", "delong")}


def test_prauc_conditions_outside_holm_and_lower_bounds():
    P = S.prauc_conditions()
    assert len(P) == 4 and len({p["id"] for p in P}) == 4 and S.PRAUC_MODE == "fallback_bonferroni_ci"
    assert not {p["id"] for p in P} & {h["id"] for h in S.family()} and S.PRAUC_METHOD in S.PRAUC_LEVELS
    d = np.random.default_rng(0).normal(0.01, 0.02, 20000)
    assert abs(S.prauc_lower_bound(d, method="percentile_bonf") - np.quantile(d, 0.003125)) < 1e-12
    assert abs(S.prauc_lower_bound(d, method="percentile_ultra") - np.quantile(d, 0.000625)) < 1e-12
    jack = np.random.default_rng(1).normal(0, 1, 500)                   # simetriškas → a ≈ 0
    assert abs(S.bca_lower(d, float(np.median(d)), jack, 0.003125) - np.quantile(d, 0.003125)) < 2e-3


def test_jackknife_ap_matches_direct():
    rng = np.random.default_rng(4)
    y = (rng.random(80) < 0.3).astype(int)
    s1, s2 = y + rng.standard_normal(80), 0.5 * y + rng.standard_normal(80)
    jk = S.jackknife_ap_delta(y, s1, s2)
    for i in (0, 17, 79):
        m = np.arange(80) != i
        assert abs(jk[i] - (average_precision_score(y[m], s1[m]) - average_precision_score(y[m], s2[m]))) < 1e-12


def test_ab1_ablations_for_primary_are_distinct_and_not_noop():
    meta = X.feature_meta()
    v = X.variants(meta, "A", "xgb")
    base = set(v["main"][0])
    sets = {g: frozenset(v[f"ab1_{g}"][0]) for g in S.AB1_GROUPS}
    assert all(s < base for s in sets.values())
    assert len(set(sets.values())) == len(sets)
    assert set(X.AB1_GROUPS) | {"new_v6"} == set(S.AB1_GROUPS)


# ---------------------------------------------------------------- metrikos ir DeLong
def test_fast_weighted_metrics_equal_sklearn():
    rng = np.random.default_rng(3)
    y = (rng.random(500) < 0.25).astype(int)
    s = np.round(y + rng.standard_normal(500), 1)
    w = rng.integers(0, 4, 500)
    a, p = S.weighted_auc_ap(y, s, w)
    assert abs(a - roc_auc_score(y, s, sample_weight=w)) < 1e-12 and abs(p - average_precision_score(y, s, sample_weight=w)) < 1e-12


def test_delong_matches_direct_including_covariance_and_is_antisymmetric():
    rng = np.random.default_rng(5)
    y = (rng.random(300) < 0.2).astype(int)
    s1 = np.round(y + rng.standard_normal(300), 1)
    s2 = np.round(0.5 * y + 0.6 * s1 + rng.standard_normal(300), 1)                  # koreliuoti balai
    d = S.delong_paired(y, s1, s2)
    a1, a2, se, cov = slow_delong(y, s1, s2)
    assert abs(d["auc_model"] - a1) < 1e-12 and abs(d["auc_base"] - a2) < 1e-12 and abs(d["se"] - se) < 1e-12
    assert np.allclose(d["cov_matrix"], cov, atol=1e-14) and d["cov_matrix"][0][1] > 0          # teigiama kovariacija sumažina Var(Δ)
    r = S.delong_paired(y, s2, s1)
    assert abs(r["delta"] + d["delta"]) < 1e-15 and abs(r["se"] - d["se"]) < 1e-15
    assert S.delong_paired(y, s1, s1)["p_one_sided"] == 0.5
    assert abs(S.delong_paired(y, s1, np.exp(s1))["delta"]) < 1e-15                        # monotoninė transformacija


# ---------------------------------------------------------------- bootstrap: poros, klasteriai, bendri indeksai, determinizmas
def test_block_draws_equal_sequential_draws():
    seq_rng = np.random.Generator(np.random.PCG64(11))
    seq = np.vstack([seq_rng.integers(0, 57, 57) for _ in range(1200)])
    blk = np.vstack([idx for _, idx in S.draw_counts(57, 1200, 11)])
    assert np.array_equal(seq, blk)


def test_bootstrap_preserves_pairs_and_clusters_and_is_deterministic():
    rng = np.random.default_rng(1)
    n = 200
    y = (rng.random(n) < 0.3).astype(int)
    s = y + rng.standard_normal(n)
    D, deg = S.paired_bootstrap(y, {"m": s, "b": s.copy()}, np.arange(n), [("m", "b")], b=200, seed=9)
    assert deg == 0 and np.all(D[("m", "b", "auc")] == 0) and np.all(D[("m", "b", "prauc")] == 0)
    cl = np.repeat(np.arange(50), 4)
    for C, idx in S.draw_counts(50, 50, 3):
        W = C[:, np.unique(cl, return_inverse=True)[1]]
        assert np.all(W.reshape(len(W), 50, 4) == W.reshape(len(W), 50, 4)[:, :, :1])        # visos įmonės eilutės kartu
    s2 = 0.5 * y + rng.standard_normal(n)
    a, _ = S.paired_bootstrap(y, {"m": s, "b": s2}, np.arange(n), [("m", "b")], b=100, seed=4)
    b, _ = S.paired_bootstrap(y, {"m": s, "b": s2}, np.arange(n), [("m", "b")], b=100, seed=4)
    c, _ = S.paired_bootstrap(y, {"m": s, "b": s2}, np.arange(n), [("m", "b")], b=100, seed=5)
    assert all(np.array_equal(a[k], b[k]) for k in a) and not np.array_equal(a[("m", "b", "auc")], c[("m", "b", "auc")])
    assert S.SEEDS == {"2023-12-31": 20231231, "2024-12-31": 20241231} and S.B == 10_000


def test_bootstrap_matches_sklearn_per_replicate():
    rng = np.random.default_rng(2)
    n = 150
    y = (rng.random(n) < 0.3).astype(int)
    s1, s2 = y + rng.standard_normal(n), 0.5 * y + rng.standard_normal(n)
    D, _ = S.paired_bootstrap(y, {"m": s1, "b": s2}, np.arange(n), [("m", "b")], b=25, seed=8)
    ref = np.random.Generator(np.random.PCG64(8))
    for i in range(25):
        w = np.bincount(ref.integers(0, n, n), minlength=n)
        assert abs(D[("m", "b", "auc")][i] - (roc_auc_score(y, s1, sample_weight=w) - roc_auc_score(y, s2, sample_weight=w))) < 1e-12
        assert abs(D[("m", "b", "prauc")][i] - (average_precision_score(y, s1, sample_weight=w)
                                                 - average_precision_score(y, s2, sample_weight=w))) < 1e-12


def _cohort_fixture():
    rng = np.random.default_rng(6)
    n = 300
    cik = np.arange(n)
    acq = rng.random(n) < 0.05                                       # acquired_unknown eilutės
    y = (rng.random(n) < 0.25).astype(int)
    sc = {k: y * a + rng.standard_normal(n) for k, a in (("xgb", 1.2), ("pars_logit", 0.8), ("last_growth", 0.5), ("xgb_ab1_augimas", 1.0))}
    base = ~acq
    sets = {"base": (base, y[base]), "L": (np.ones(n, bool), np.where(acq, 0, y)), "U": (np.ones(n, bool), np.where(acq, 1, y)),
            "sub_pfq0": (base & (cik % 5 == 0), y[base & (cik % 5 == 0)])}
    return cik, sets, sc


def test_all_hypotheses_sets_share_identical_cik_draws():
    cik, sets, sc = _cohort_fixture()
    p1 = {"base": [("xgb", "pars_logit")]}
    p2 = {"base": [("xgb", "pars_logit"), ("xgb", "last_growth"), ("xgb", "xgb_ab1_augimas")], "L": [("xgb", "pars_logit")],
          "U": [("xgb", "pars_logit")], "sub_pfq0": [("xgb", "pars_logit")]}
    D1, _, h1 = S.cohort_bootstrap(cik, sets, sc, p1, b=300, seed=20231231)
    D2, deg2, h2 = S.cohort_bootstrap(cik, sets, sc, p2, b=300, seed=20231231)
    assert h1 == h2                                                    # identiški CIK indeksai nepriklausomai nuo hipotezių sąrašo
    for mt in ("auc", "prauc"):
        assert np.array_equal(D1[("base", "xgb", "pars_logit", mt)], D2[("base", "xgb", "pars_logit", mt)])
    assert len(D2[("L", "xgb", "pars_logit", "auc")]) == 300 and deg2["base"] == 0
    _, _, h3 = S.cohort_bootstrap(cik, sets, sc, p2, b=300, seed=20241231)
    assert h3 != h1


def test_wald_is_centred_and_uncentred_tail_not_used_in_decisions():
    assert S.boot_wald(0.0, np.array([-0.1, 0.1, 0.05, -0.05]))["p_one_sided"] == 0.5
    src = open(os.path.join(REPO, "v6", "h1_stats.py")).read()
    assert "uncentered_tail(" not in src.split("def decide")[1]
    assert S.TYPE1_MAX == 0.06 and abs(S.PRAUC_FALLBACK_CI_LEVEL - 0.99375) < 1e-12


# ---------------------------------------------------------------- sprendimo taisyklės (C6 = B)
def _passing():
    tests = {h["id"]: {"delta": 0.08, "ci95": [0.05, 0.11], "p": 1e-6} for h in S.family()}
    tests.update({p["id"]: {"delta": 0.08, "lower_bound": 0.02} for p in S.prauc_conditions()})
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
    for mutate in (lambda R: R["cohorts"][c]["tests"].__setitem__(f"C1PR|{c}|xgb|last_growth|prauc", {"delta": 0.01, "lower_bound": -0.01}),
                   lambda R: R["cohorts"][c]["tests"].__setitem__(f"C1|{c}|xgb|last_growth|auc", {"delta": 0.03, "ci95": [0.01, 0.05], "p": 0.2}),
                   lambda R: R["cohorts"][c]["metrics"]["xgb"].__setitem__("p25", 0.72),
                   lambda R: R["cohorts"][c]["subgroups"].append({"name": "sector=X", "pos": 40, "neg": 100, "ci95": [-0.2, -0.01]}),
                   lambda R: R["cohorts"][c]["tests"].__setitem__(f"C6|{c}|xgb_ab1_augimas|pars_logit|auc", {"delta": 0.004, "ci95": [-0.01, 0.02], "p": 0.3}),
                   lambda R: R["cohorts"][c]["tests"].__setitem__(f"C1|{c}|xgb|pars_logit|auc", {"delta": 0.015, "ci95": [0.01, 0.02], "p": 1e-6})):
        R = _passing()
        mutate(R)
        assert S.decide(R)["label"] == "NOT PROVEN"
    for mutate in (lambda R: R["cohorts"][c]["counts"].__setitem__("pos", 29),
                   lambda R: R["cohorts"][c]["counts"].__setitem__("neg", 29),
                   lambda R: R["cohorts"][c]["counts"].__setitem__("availability", 0.69),
                   lambda R: R["cohorts"][c]["gates"].__setitem__("cik_unique", False),
                   lambda R: R["cohorts"][c]["bounds"].__setitem__("U", {"delta": 0.02, "ci95": [-0.01, 0.05]}),
                   lambda R: R["cohorts"][c]["tests"].pop(f"D6|{c}|xgb|xgb_ab1_dydis|auc"),
                   lambda R: R["cohorts"][c]["tests"].pop(f"C1PR|{c}|xgb|pars_logit|prauc")):
        R = _passing()
        mutate(R)
        assert S.decide(R)["label"] == "INSUFFICIENT EVIDENCE"


def test_d6_diagnostic_never_changes_decision_and_makes_no_value_claim():
    c = S.COHORTS[0]
    R = _passing()
    for g in S.AB1_GROUPS:                                                # joks grupės indėlis nereikšmingas
        R["cohorts"][c]["tests"][f"D6|{c}|xgb|xgb_ab1_{g}|auc"] = {"delta": 0.0, "ci95": [-0.01, 0.01], "p": 0.5}
    out = S.decide(R)
    assert out["label"].startswith("ACCEPTED") and out["cohorts"][c]["criteria"]["C6"]
    d = out["cohorts"][c]["d6_group_contribution_diagnostic"]
    assert "ne sprendimo kriterijus" in d["note"] and set(d["groups"]) == set(S.AB1_GROUPS)
    assert "proven" not in json.dumps(out) and "įrodyt" not in json.dumps(out, ensure_ascii=False).replace("neįrodo", "")


def test_holm_matches_manual_and_v65b():
    p = [0.01, 0.04, 0.03, 0.005]
    assert np.allclose(S.holm(p), [0.03, 0.06, 0.06, 0.02]) and np.allclose(S.holm(p), X.holm(p))


# ---------------------------------------------------------------- simuliacinio audito įrašai
@pytest.mark.skipif(not os.path.exists(AUDIT_V2), reason="audito v2 rezultatai dar neįrašyti")
def test_stats_audit_v2_record():
    r = json.load(open(AUDIT_V2))
    assert r["sealed_files_opened"] == [] and r["repo_files_opened"] == []
    assert r["delong_vs_direct_max_abs_diff"] < 1e-10 and 0.9 < r["delong_var_over_boot20000_var"] < 1.1
    assert r["settings"]["sims_null"] >= 5000 and r["settings"]["B"] >= 2000
    names = [s["name"] for s in r["scenarios"]]
    assert len(names) == len(set(names)) and sum(s["kind"] == "H0" for s in r["scenarios"]) == 8
    valid = {"delong_auc": True, "boot_wald_auc": True, "boot_wald_prauc": True}
    for s in r["scenarios"]:
        if s["kind"] != "H0":
            continue
        cal = s.get("calibrated_for")
        applicable = ["delong_auc", "boot_wald_auc"] if cal in (None, "auc") else []
        applicable += ["boot_wald_prauc"] if cal in (None, "ap") else []
        for k in applicable:
            valid[k] &= s["rejection_rate"][k] <= S.TYPE1_MAX
    # iš anksto užfiksuota taisyklė (commit 04266cc) taikoma nuosekliai:
    assert valid["delong_auc"] and valid["boot_wald_auc"]
    assert (not valid["boot_wald_prauc"]) == (S.PRAUC_MODE == "fallback_bonferroni_ci")


@pytest.mark.skipif(not os.path.exists(os.path.join(REPO, "out_v6", "h1_readiness", "h1_stats_tail_audit.json")), reason="nėra")
def test_stats_tail_audit_record():
    r = json.load(open(os.path.join(REPO, "out_v6", "h1_readiness", "h1_stats_tail_audit.json")))
    assert r["sealed_files_opened"] == [] and r["repo_files_opened"] == [] and r["alphas"] == [0.05, 0.01, 0.003125, 0.0017]
    assert all(s["sims"] >= 10000 and s["B"] >= 2000 and "prauc_fallback_bonferroni_ci" in s["results"] for s in r["scenarios"])


def test_prauc_final_audit_rule_reproduces_chosen_method():
    from v6 import h1_prauc_final_audit as FA
    r = json.load(open(os.path.join(REPO, "out_v6", "h1_readiness", "h1_prauc_final_audit.json")))
    assert r["sealed_files_opened"] == [] and r["repo_files_opened"] == []
    assert r["rule"]["valid_max"] == FA.VALID_MAX == 0.00625 and r["rule"]["order"] == FA.ORDER
    valid, chosen = FA.choose(r["scenarios"])
    assert valid == r["valid"] and chosen == r["chosen"] == S.PRAUC_METHOD
    assert S.PRAUC_LEVELS[S.PRAUC_METHOD] == FA.LEVELS[chosen]
    for sc in r["scenarios"]:
        if sc["kind"] == "H0":
            assert sc["results"][chosen]["conjunction_rate"] <= FA.VALID_MAX
