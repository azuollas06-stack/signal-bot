"""V4 automatiniai testai: dydžio grupės, dydžiui neutralūs metodai, PIT požymiai, tikslai, snapshot'ai, statistika."""
import datetime as dt
import json
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from v2.guards import GuardError, Guards  # noqa: E402
from v4 import features_v4 as F  # noqa: E402
from v4 import insider as INS  # noqa: E402
from v4 import leakage_v4 as LT  # noqa: E402
from v4 import models_v4 as M  # noqa: E402
from v4 import portfolio_v4 as PF  # noqa: E402
from v4 import report_v4 as RP  # noqa: E402
from v4 import research as R  # noqa: E402
from v4 import settings as S  # noqa: E402
from v4 import size_groups as G  # noqa: E402
from v4 import snapshots_v4 as SN  # noqa: E402


def panel(n=400, years=range(2012, 2022), seed=0, size_effect=True, signal=0.0):
    """Sintetinis skydelis: y priklauso nuo dydžio (tarp grupių) ir nuo „signal“ požymio (grupių viduje)."""
    rng = np.random.default_rng(seed)
    rows = []
    for y in years:
        lm = rng.normal(20, 1.5, n)
        x = rng.normal(0, 1, n)
        z = -0.8 * (lm - 20) * size_effect + signal * x - 2.5
        p = 1 / (1 + np.exp(-z))
        yy = (rng.random(n) < p).astype(float)
        for i in range(n):
            rows.append({"cik": i + 1, "tic": f"T{i}", "year": y, "t": f"{y}-12-31", "log_mcap": lm[i], "mcap": float(np.exp(lm[i])),
                         "sig": x[i], "noise": rng.normal(), "y3x36": yy[i], "r36": 3.5 if yy[i] else 1.0, "ret12": rng.normal(),
                         "gm": 0.4, "asset_turn": 1.0, "roa": rng.normal(), "cfo_pos_share": 0.5, "dollar_vol_d": 2e6, "vol12": abs(rng.normal())})
    return G.add_groups(pd.DataFrame(rows))


def test_size_groups_per_date_only():
    """1. Kvintiliai skaičiuojami kiekvienai datai atskirai; kitos datos reikšmės įtakos neturi."""
    d = panel(200, years=[2015, 2016])
    d2 = d.copy()
    d2.loc[d2.year == 2016, "mcap"] *= 1000
    q1 = G.add_groups(d2)
    assert (q1[q1.year == 2015].szq.values == d[d.year == 2015].szq.values).all()
    assert d.groupby(["year", "szq"]).size().min() == 40
    g = Guards()
    LT.size_groups_pit(g, d)
    assert g.results[-1]["ok"]


def test_sn_auc_removes_pure_size_effect():
    """2. Kai rezultatas priklauso tik nuo dydžio, dydžio taisyklės bendras AUC aukštas, bet SN_AUC ≈ 0,5 nebūtų tikslu –
    todėl tikriname, kad SN_AUC daug mažesnis už bendrą AUC, o tikras signalas grupių viduje išlieka."""
    d = panel(600, size_effect=True, signal=0.0, seed=1)
    d["p_size"] = -d.log_mcap
    assert G.auc(d.y3x36, d.p_size) > 0.7
    assert G.sn_auc(d, "p_size", "y3x36") < G.auc(d.y3x36, d.p_size) - 0.1
    d2 = panel(600, size_effect=True, signal=1.5, seed=2)
    assert G.sn_auc(d2, "sig", "y3x36") > 0.7


def test_within_q_transform_removes_size():
    """3. B režimas: požymis = dydis + triukšmas → procentilis grupės viduje beveik nebekoreliuoja su dydžiu."""
    d = panel(500, seed=3)
    d["proxy"] = d.log_mcap + np.random.default_rng(0).normal(0, 0.3, len(d))
    d = M.add_within_q(d, ["proxy"])
    raw = abs(d[["proxy", "log_mcap"]].corr(method="spearman").iloc[0, 1])
    b = abs(d[["proxy__b", "log_mcap"]].corr(method="spearman").iloc[0, 1])
    assert raw > 0.9 and b < 0.25


def test_residualization_fit_on_train_only():
    """4. Rezidualizavimo koeficientai priklauso tik nuo mokymo eilučių."""
    d = panel(300, seed=4)
    d["f"] = 2 * d.log_mcap + np.random.default_rng(1).normal(0, 1, len(d))
    tr, te = d[d.year <= 2015], d[d.year == 2018].copy()
    c1 = M._resid_fit(tr, ["f"])
    te2 = te.copy()
    te2["f"] = te2.f * 100
    c2 = M._resid_fit(tr, ["f"])
    assert np.allclose(c1["f"], c2["f"])
    r = M._resid_apply(te, ["f"], c1)
    assert abs(r["f__r"].corr(te.log_mcap)) < 0.2


def test_walk_forward_embargo_and_holdout():
    """5. Mokymas tik iš kohortų ≤ Y − embargo, 2022 niekada."""
    d = panel(120, years=range(2012, 2023), seed=5, signal=1.0)
    for y in (2017, 2019, 2021):
        tr = M.train_rows(d, "y3x36", y, 3)
        assert tr.year.max() <= y - 3 and 2022 not in set(tr.year)
    oos, _, _ = M.walk_forward(d, "y3x36", [("lg", "logit", "raw", ["sig", "noise"]), ("size", "size", None, None)], [2017, 2018], 3)
    assert set(oos.year) == {2017, 2018}
    assert oos.train_years.iloc[0] == "2012–2014"


def test_bootstrap_detects_real_signal_and_is_deterministic():
    """6. Stiprus signalas grupių viduje → SN_AUC skirtumo PI > 0; tas pats seed → tie patys skaičiai."""
    d = panel(400, years=range(2017, 2022), seed=6, signal=2.0)
    d["p_m"], d["p_size"] = d.sig, -d.log_mcap
    a = G.bootstrap_vs(d, "p_m", "p_size", "y3x36", n=200)
    b = G.bootstrap_vs(d, "p_m", "p_size", "y3x36", n=200)
    assert a == b
    assert a["sn_auc_diff"]["ci95"][0] > 0


def test_holm_correction():
    """7. Holm-Bonferroni: nuoseklūs slenksčiai ir sustojimas po pirmo neatmesto."""
    h = G.holm({"a": 0.001, "b": 0.02, "c": 0.03, "d": 0.5})
    assert h["a"]["significant"] and not h["b"]["significant"] and not h["c"]["significant"]
    assert h["a"]["threshold"] == 0.0125


def series(vals):
    return sorted(vals)


def comp_s():
    """Sintetinė įmonė V3 formatu: (end, val, filed, tag)."""
    rev = [(f"{y}-12-31", 100.0 * 1.3 ** (y - 2010), f"{y + 1}-02-20", "Revenues") for y in range(2010, 2024)]
    q = [(f"{y}-{m:02d}-{d}", 25.0 * 1.3 ** (y - 2010), f"{y}-{m + 1 if m < 12 else 12:02d}-28", "Revenues")
         for y in range(2010, 2024) for m, d in ((3, 31), (6, 30), (9, 30), (12, 31))]
    inst = {"shares": [(f"{y}-12-31", 1e6, f"{y + 1}-02-20", "s") for y in range(2010, 2024)],
            "assets_cur": [(f"{y}-12-31", 50.0, f"{y + 1}-02-20", "a") for y in range(2010, 2024)],
            "liab_cur": [(f"{y}-12-31", 25.0, f"{y + 1}-02-20", "l") for y in range(2010, 2024)],
            "inventory": [(f"{y}-12-31", 10.0, f"{y + 1}-02-20", "i") for y in range(2010, 2024)],
            "equity": [(f"{y}-12-31", 80.0, f"{y + 1}-02-20", "e") for y in range(2010, 2024)],
            "assets": [(f"{y}-12-31", 200.0, f"{y + 1}-02-20", "a") for y in range(2010, 2024)]}
    return {"ttm": {"rev": rev, "eq_issue": [(f"{y}-12-31", 5.0, f"{y + 1}-02-20", "x") for y in range(2010, 2024)]}, "q": {"rev": q}, "inst": inst}


def test_extra_features_point_in_time():
    """8. V4 požymiai naudoja tik iki t pateiktus duomenis: vėliau pateiktos (pvz., 2016-02) reikšmės ignoruojamos."""
    s = comp_s()
    e = F.extra(s, dt.date(2015, 12, 31), 1000.0, None, {"debt": 0.0, "cash": 10.0, "rev_g": 0.3, "ps": 2.0})
    assert e["rev_cagr2"] == pytest.approx(0.3, abs=1e-6)          # 2014 vs 2012 (2015 m. 10-K dar nepateiktas)
    assert e["quick_ratio"] == pytest.approx((50 - 10) / 25)
    assert e["eq_issue_assets"] == pytest.approx(5 / 200)
    s["ttm"]["rev"].append(("2015-12-31", 1e9, "2016-02-20", "Revenues"))
    e2 = F.extra(s, dt.date(2015, 12, 31), 1000.0, None, {"debt": 0.0, "cash": 10.0, "rev_g": 0.3, "ps": 2.0})
    assert e2["rev_cagr2"] == e["rev_cagr2"]


def test_business_label_is_future_and_not_feature():
    """9. Verslo tikslas = TTM pajamos po metų / dabartinės; tikslai niekada nepatenka tarp požymių."""
    s = comp_s()
    assert F.biz_label(s, dt.date(2015, 12, 31), "2014-12-31") == pytest.approx(1.3)
    g = Guards()
    LT.labels_not_features(g)
    assert g.results[-1]["ok"]


def test_insider_features_point_in_time():
    """10. Insider požymiai: tik pranešimai, pateikti per 12 mėn. iki t; vėlesni ignoruojami."""
    ins = pd.DataFrame({"date": pd.to_datetime(["2015-03-01", "2015-11-01", "2016-01-15", "2014-01-01"]), "cik": [1, 1, 1, 1],
                        "owner": ["a", "b", "c", "d"], "value": [1e5, 2e5, 9e9, 5e5], "kind": ["buy", "buy", "buy", "sell"]})
    rows = pd.DataFrame({"cik": [1, 2], "t": ["2015-12-31", "2015-12-31"], "mcap": [1e7, 1e7]})
    f = INS.features(ins, rows)
    assert f.loc[0, "ins_buyers12"] == 2 and f.loc[0, "ins_buy_val12_mcap"] == pytest.approx(0.03)
    assert f.loc[0, "ins_any_buy6"] == 1 and f.loc[1, "ins_has_filings"] == 0


def test_survival_labels():
    """11. S1/S2: bankrotas = 1, įsigijimas = 0, nežinoma ir nepasibaigęs langas = NaN."""
    from v4.run_v4 import survival_labels
    d = pd.DataFrame({"year": [2015, 2015, 2015, 2015, 2024], "exit_in_36m": [True, True, True, False, True],
                      "exit_type_36m": ["bankrupt", "acquired", "unknown", None, "bankrupt"]})
    o = survival_labels(d, dt.date(2026, 12, 4))
    assert list(o.S1.iloc[:2]) == [1.0, 0.0] and np.isnan(o.S2.iloc[2]) and o.S2.iloc[3] == 0.0 and np.isnan(o.S1.iloc[4])
    d2 = pd.DataFrame({"year": [2015], "exit_in_36m": [True], "exit_type_36m": ["delisted_other"]})
    o2 = survival_labels(d2, dt.date(2026, 12, 4))
    assert o2.S1.iloc[0] == 0.0 and o2.S2.iloc[0] == 1.0


def test_snapshot_write_once_and_tamper_detection(tmp_path, monkeypatch):
    """12. V4 snapshot'as rašomas vieną kartą; pakeitus failą patikra tai aptinka."""
    monkeypatch.setattr(S, "SNAP_DIR", str(tmp_path))
    monkeypatch.setattr(SN, "MAN", str(tmp_path / "manifest.json"))
    man = {}
    p = str(tmp_path / "x.csv")
    assert SN._write_once(p, b"a,b\n1,2\n", {"k": 1}, man)
    assert not SN._write_once(p, b"changed", {"k": 1}, man)
    json.dump(man, open(SN.MAN, "w"))
    assert SN.verify_manifest()["changed_or_missing"] == []
    open(p, "w").write("tampered")
    assert SN.verify_manifest()["changed_or_missing"] == ["x.csv"]


def test_portfolio_costs_and_truncation():
    """13. Metinis perbalansavimas: kaštai nuo apyvartos; nutrūkusi kainų eilutė laikoma grynaisiais."""
    idx = pd.date_range("2016-12-01", periods=40, freq="MS")
    px_up = pd.DataFrame({"adjclose": np.linspace(1, 2, 40)}, index=idx)
    px_dead = pd.DataFrame({"adjclose": [1.0] * 5}, index=idx[:5])
    o = pd.DataFrame({"year": [2016, 2016], "tic": ["U", "D"], "cik": [1, 2], "szq": [0, 0], "mcap": [1e9, 1e9], "p": [2.0, 1.0],
                      "dollar_vol_d": [1e7, 1e7]})
    r = PF.annual_rebalance(o, "p", {"U": px_up, "D": px_dead}, k=2, mode="all")
    assert r["positions_truncated"] == 1
    assert r["annual_net"][2017] < (px_up.adjclose.iloc[12] / px_up.adjclose.iloc[0] + 1) / 2 - 1 + 1e-9


def test_risk_lambda_uses_training_years_only():
    """14. λ parinkimas naudoja tik kohortas ≤ paskutinė mokymo kohorta (testo metai nematomi)."""
    d = panel(150, years=range(2012, 2022), seed=7, signal=1.0)
    for f in F.NON_SIZE:
        d[f] = d.sig if f == "rev_g" else d.noise
    d = M.add_within_q(d, F.NON_SIZE)
    d["S2"] = (np.random.default_rng(0).random(len(d)) < 0.1).astype(float)
    seen = []
    orig = M.fit_predict

    def spy_fit(tr, te, *a, **k):
        seen.append((int(tr.year.max()), int(te.year.max())))
        return orig(tr, te, *a, **k)
    M.fit_predict = spy_fit
    try:
        best, info = R.choose_lambda(d, d, 2017)
    finally:
        M.fit_predict = orig
    assert all(trmax <= 2017 - 3 and temax <= 2017 for trmax, temax in seen)
    assert best is not None and info["inner_years"] == [2017, 2016]


def test_confirmatory_waits_and_reports_render(monkeypatch, tmp_path):
    """15. Patvirtinamasis testas nevykdomas iki 2027-01-05; ataskaitos generuojamos net su dalinais rezultatais."""
    monkeypatch.chdir(tmp_path)
    r = SN.evaluate_confirmatory({}, {}, {}, dt.date(2026, 12, 4))
    assert "laukiama" in r["status"]
    RP.write_all({"status": "error", "error": "x", "guards": []})
    assert "nepavyko" in open("INVESTAI_V4_VALIDATION_RESULTS.md").read()


def test_prereg_and_v3_snapshots_guard():
    """16. Registracija nepakeista ir V3 snapshot'ai sutampa su V4 pradžios būsena."""
    g = Guards()
    LT.prereg_unchanged(g)
    LT.v3_snapshots_unchanged(g)
    assert all(x["ok"] for x in g.results)


def test_scheduled_run_does_not_rerun_research(monkeypatch, tmp_path):
    """17. Suplanuotas paleidimas iki 2027-01-05 nieko nedaro (nekartoja tyrimo, neperrašo rezultatų)."""
    from v4 import run_v4
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GITHUB_EVENT_NAME", "schedule")
    called = []
    monkeypatch.setattr(run_v4, "load", lambda *a, **k: called.append(1))
    assert run_v4.confirm_only(dt.date(2026, 12, 6)) == 0 and not called
    assert not os.path.exists("out_v4")
