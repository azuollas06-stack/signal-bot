"""V6.5b: tik du tikslai, tinkleliai pagal planą, statistika (bootstrap, t, Holm, BH), deterministiškumas, embargo ir derinimas be
testo metų, ablacijų grupės, etalonai, SHA patikra."""
import json

import numpy as np
import pandas as pd
import pytest

from v6 import experiments_v65b as X
from v6 import validation_v64 as V

META = X.feature_meta()


def test_only_two_targets_and_forbidden_features():
    assert set(X.TARGETS) == {"hg_biz_g12_v1", "qv_q12_v1"}
    with pytest.raises(AssertionError):
        X.main(["job", "--target", "hg_biz_g36_v1", "--algo", "hgb"])
    for k in ("tree", "logit", "all_tree", "all_logit", "fund_v5_tree", "fund_v5_logit"):
        assert not set(META[k]) & X.FORBIDDEN_FEATURES
    assert not {"lease_to_assets", "conc_rev_unnamed", "k8_days_since_bankruptcy"} & set(META["fund_v5_tree"])  # V6 pašalinti


def test_grids_match_preregistered_plan():
    assert {a: len(g) for a, g in X.GRIDS.items()} == {"logit": 6, "rf": 6, "hgb": 8, "xgb": 8, "lgbm": 8, "cat": 8}
    assert sum(len(g) for g in X.GRIDS.values()) == 44 and all(len(g) <= 12 for g in X.GRIDS.values())
    assert (X.ES_MAX, X.ES_PATIENCE, X.N_BOOT, X.ALPHA_HOLM, X.Q_BH) == (2000, 100, 2000, 0.05, 0.10)
    assert (X.PREC_MARGIN, X.MIN_DELTA_AUC, X.YEAR_WIN_SHARE, X.TOP_FRAC, X.TOP_N) == (0.03, 0.02, 0.70, 0.10, 25)
    assert all(X.DEFAULTS[a] in X.GRIDS[a] for a in X.ALGOS)
    assert 5 <= min(map(len, X.PARS_LOGIT.values())) and max(map(len, X.PARS_LOGIT.values())) <= 8
    assert all(f in META["logit"] for v in X.PARS_LOGIT.values() for f in v)


def test_holm_and_bh_match_manual():
    p = [0.01, 0.04, 0.03, 0.005]
    assert np.allclose(X.holm(p), [0.03, 0.06, 0.06, 0.02])
    assert np.allclose(X.bh(p), [0.02, 0.04, 0.04, 0.02])


def test_compare_ci_t_and_wins():
    ma = {y: {"auc": 0.70 + 0.01 * (y % 2)} for y in range(2015, 2022)}
    mb = {y: {"auc": 0.65} for y in range(2015, 2022)}
    c = X.compare(ma, mb, "auc")
    assert c["n_years"] == 7 and c["wins"] == 7 and c["ci95"][0] > 0 and c["p_one_sided"] < 1e-4
    c2 = X.compare(mb, ma, "auc", years=[2020, 2021])
    assert c2["n_years"] == 2 and c2["delta"] < 0 and c2["ci95"][1] < 0
    assert X.compare(ma, {2030: {"auc": 0.5}}, "auc") == {"n_years": 0}


def test_metrics_precision_at_k_deterministic():
    y = np.r_[np.ones(10), np.zeros(90)]
    s = np.r_[np.linspace(1, 0.9, 10), np.linspace(0.5, 0, 90)]
    m = X.metrics(y, s)
    assert m["auc"] == 1.0 and m["p10"] == 1.0 and m["p25"] == 0.4
    assert X.metrics(y, np.zeros(100)) == X.metrics(y, np.zeros(100))
    assert X.metrics(np.ones(5), np.ones(5)) is None


@pytest.mark.parametrize("algo", X.ALGOS)
def test_determinism_same_experiment_twice(algo, monkeypatch):
    monkeypatch.setattr(X, "ES_MAX", 40)
    monkeypatch.setattr(X, "ES_PATIENCE", 5)
    rng = np.random.default_rng(0)
    Xd = pd.DataFrame(rng.normal(size=(400, 6)), columns=list("abcdef"))
    Xd.iloc[::5, 1] = np.nan
    y = (Xd.a.fillna(0) + rng.normal(size=400) > 0).astype(int)
    cfg = X.GRIDS[algo][0]
    r = [X.fit_es(algo, cfg, Xd[:300], y[:300], Xd[300:], y[300:], ["b"]) for _ in range(2)]
    assert r[0] == r[1]
    p = [X.fit_final(algo, cfg, r[0][1], Xd[:300], y[:300], ["b"]).predict_proba(Xd[300:])[:, 1] for _ in range(2)]
    assert np.max(np.abs(p[0] - p[1])) < 1e-9


def test_tune_falls_back_when_inner_too_small():
    tid = "hg_biz_g12_v1"
    small = pd.DataFrame({tid: [1, 0] * 5, "year": 2012, "a": np.arange(10.0)})
    t = X.tune("hgb", ["a"], small, small, tid)
    assert not t["tuned"] and t["cfg"] == X.DEFAULTS["hgb"] and t["n_iter"] == X.DEFAULT_ITER


def test_ablation_variants_remove_exactly_their_group():
    reg = META["reg"]
    for algo in ("hgb", "logit"):
        v = X.variants(META, "A", algo)
        base = v["main"][0]
        for g in X.AB1_GROUPS:
            assert set(v[f"ab1_{g}"][0]) == {f for f in base if reg[f]["group"] != g}
        assert not any("F1" in reg[f]["flags"] for f in v["abf1_no_f1"][0])
        assert all(reg[f]["origin"] != "v6" for f in v["ab1_new_v6"][0])
        assert all(reg[f]["coverage_dev"] >= 0.4 for f in v["ab5_cov40"][0])
        assert all(f.endswith("__sn") for f in v["ab4_size_neutral"][0]) and "log_public_float__sn" not in v["ab4_size_neutral"][0]
        assert 8 <= len(v["ab6_parsimonious"][0]) <= 12


def _synthetic(tid="hg_biz_g12_v1", n=220, seed=0):
    rng = np.random.default_rng(seed)
    feats = sorted(set(META["tree"]) | set(META["all_tree"]) | set(META["fund_v5_tree"]))
    rows = []
    for y in range(2012, 2022):
        for c in range(n):
            t = pd.Timestamp(f"{y}-12-31")
            cik = c if c < n // 2 else 100000 * y + c                  # pusė įmonių kasmet naujos (įmonių atskyrimui)
            rows.append({"cik": cik, "t": str(t.date()), "year": y, "priced": c % 2, "fin_class": "non_financial"})
    T = pd.DataFrame(rows)
    lab = (rng.random(len(T)) < 0.3).astype(float)
    for tt in X.TARGETS:
        T[tt] = lab
        T[f"{tt}__status"] = "complete"
        T[f"{tt}__available"] = (pd.to_datetime(T.t) + pd.Timedelta(days=400)).dt.date.astype(str)
        T[f"{tt}__window_end"] = (pd.to_datetime(T.t) + pd.DateOffset(years=1)).dt.date.astype(str)
    T.loc[T.cik % 17 == 0, [f"{tid}__status"]] = "exit_in_window"
    T.loc[T.cik % 17 == 0, [tid]] = np.nan
    St = T[["cik", "t", "year"]].copy()
    for tt in X.TARGETS:
        St[f"{tt}__status_v64"] = np.where(T[f"{tt}__status"] == "complete", "complete", "acquired_unknown")
    Pn = pd.DataFrame({"cik": T.cik, "t": T.t, "pfq": (T.cik % 5).astype(float), "sector_hist": np.where(T.cik % 3, "Gamyba", "Paslaugos")})
    F = pd.DataFrame(rng.normal(size=(len(T), len(feats))), columns=feats)
    F["rev_g"] = F["rev_g"] + lab
    return X.prepare(T, St, pd.concat([Pn, F], axis=1), META)


def test_run_job_embargo_tuning_and_company_disjoint(tmp_path, monkeypatch):
    monkeypatch.setattr(X, "GRIDS", {k: v[:2] for k, v in X.GRIDS.items()})
    d = _synthetic()
    tid = "hg_biz_g12_v1"
    info = X.run_job(tid, "logit", d, META, years=range(2014, 2022), out_dir=str(tmp_path))
    E = V.embargo_years(tid)
    assert E == 2
    tun = info["variants"]["main"]["tuning"]
    for Y, t in tun.items():
        if t["tuned"]:
            assert max(t["inner_train_cohorts"]) <= Y - 2 * E and t["inner_val_cohort"] == Y - E < Y
    assert not tun[2015]["tuned"]                                    # vidinis mokymas ≤ 2011 – tuščias → atsarginė
    for Y, f in info["variants"]["cd"]["fits"].items():
        assert f["train_rows"] < info["variants"]["main"]["fits"][Y]["train_rows"]
    assert info["years"][2014]["usable"] is False                     # tik viena mokymo kohorta
    p = pd.read_csv(tmp_path / f"pred_{tid}_logit.csv.gz")
    assert set(p.year) == set(range(2015, 2022))
    assert set(p[p.variant == "ab8_no_2020_21"].year) == set()        # E = 2: 2020–2021 kohortų mokyme niekada nėra
    assert set(p[p.variant == "ab8b_no_covid_label_windows"].year) == {2021}


def test_baselines_sign_chosen_on_training_only():
    d = _synthetic()
    tid = "hg_biz_g12_v1"
    tr, te = V.split(d, tid, 2018)
    rows = d[d.year == 2018]
    b = X.baseline_scores(d, tid, "A", META, 2018, tr, rows)
    assert set(b) == {"last_growth", "accel", "size", "pars_logit"} and b["last_growth"][1] == 1
    flipped = tr.assign(rev_g=-tr.rev_g)
    assert X.baseline_scores(d, tid, "A", META, 2018, flipped, rows)["last_growth"][1] == -1
    bq = X.baseline_scores(d, tid, "B", META, 2018, tr, rows)
    assert set(bq) == {"quality_rule", "fcf_margin_rule", "piotroski", "pars_logit"}


def test_piotroski_approximation():
    x = pd.DataFrame({"roa": [0.1, -0.1, np.nan], "ttm_cfo": [1, -1, np.nan], "accruals": [-0.1, 0.1, np.nan], "debt_g": [-0.1, 0.1, np.nan],
                      "current_ratio_chg": [0.1, -0.1, np.nan], "dilution": [0.0, 0.1, np.nan], "q_gm_chg_pp_yoy": [1, -1, np.nan]})
    s = X.piotroski(x)
    assert s[0] == 1.0 and s[1] == 0.0 and np.isnan(s[2])


def test_sha_report_matches_frozen():
    r = X.sha_report()
    assert r["feature_set"]["recomputed"] == V.FEATURE_SET_SHA and r["targets_v63"]["actual"] == V.TARGETS_V63_SHA
    assert r["states_v64"]["actual"] == X.STATES_SHA


def test_workflow_never_commits_company_predictions():
    wf = open(".github/workflows/v6_stage5b.yml").read()
    assert "git add -f out_v6/stage5b out_v6/experiment_log_v6.jsonl" in wf and "work_v65b" not in wf.split("git add")[1].split("\n")[0]
    assert "retention-days: 3" in wf


def test_aggregate_end_to_end_no_company_level_output(tmp_path, monkeypatch):
    monkeypatch.setattr(X, "GRIDS", {k: v[:1] for k, v in X.GRIDS.items()})
    for k, v in (("ES_MAX", 30), ("ES_PATIENCE", 5), ("DEFAULT_ITER", 20), ("N_BOOT", 100), ("N_BOOT_COMPANY", 10), ("N_RANDOM", 10)):
        monkeypatch.setattr(X, k, v)
    d = _synthetic()
    for tid in X.TARGETS:
        X.run_job(tid, "logit", d, META, out_dir=str(tmp_path / "w"))
    res = X.aggregate(str(tmp_path / "w"), d, META, "test", str(tmp_path / "o"), str(tmp_path / "log.jsonl"))
    for tid, r in res["targets"].items():
        assert "verdict" in r, r.get("traceback")
        crit = r["algorithms"]["logit"]["acceptance"]["criteria"]
        assert set(crit) == {"C1_ranking", "C2_precision", "C3_stability", "C4_subgroups", "C5_bounds", "C6_ablation", "C7_calibration",
                             "F_min_delta"}
        assert r["holm_family_size"] == len(r["hypotheses"]) > 0 and r["algorithms"]["rf"] == {"status": "missing"}
        assert r["primary_baseline"] in r["baselines"] and "company_disjoint" in r["algorithms"]["logit"]
        assert set(r["ipw_sensitivity"]["clips"]) == set(X.IPW_CLIPS)
    txt = open(tmp_path / "o" / "results_v65b.json").read()
    assert '"cik"' not in txt and '"score"' not in txt                    # jokių įmonių lygio balų
    log = [json.loads(x) for x in open(tmp_path / "log.jsonl")]
    assert any(x["task"] == "decision" for x in log) and all("exp_id" in x for x in log)
