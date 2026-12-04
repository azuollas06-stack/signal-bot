"""InvestAI V4 – dydžiui neutralus multibagger tyrimas.

  python -m v4.run_v4            # tiriamasis paleidimas (be snapshot'ų)
  V4_FREEZE=1 python -m v4.run_v4  # + nekeičiami V4 snapshot'ai (2023-12-31 patvirtinamajam testui ir live)

Etapai: duomenys (V3 grandinė + V4 žymos + SEC insider) → V4 požymiai → dydžio grupės → apsaugos →
2: dydžiui neutralus → 3: augimas, išgyvenimas → 4: vertinimas, nuosavybė → 5: kombinuotas, rizikos koreguotas →
6: portfeliai → kriterijai → (užšaldymas) → patvirtinamasis vertinimas (nuo 2027-01-05) → ataskaitos ir žurnalas.
Telegram ir svetainė nekeičiami.
"""
import datetime as dt
import hashlib
import json
import os
import sys
import time
import traceback
import zipfile

import numpy as np
import pandas as pd

import config as C
from v2 import guards as G2
from v2 import prices as PR
from v2 import registry as RG2
from v2 import settings as S2
from v2 import sources as SRC
from v2 import universe as UV
from v3 import dataset as DS
from v3 import experiment_tracker as ET
from v3 import features as FT3
from v3 import leakage_tests as LT3
from v3 import settings as S3

from . import features_v4 as F
from . import insider as INS
from . import leakage_v4 as LT
from . import portfolio_v4 as PF
from . import research as R
from . import settings as S
from . import size_groups as G
from . import snapshots_v4 as SN

T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


def old_universe(path):
    j = json.load(open(path))
    f = j["fields"]
    return {int(dict(zip(f, r))["cik"]) for r in j["data"] if dict(zip(f, r)).get("exchange") in ("Nasdaq", "NYSE")}


def load(today, g):
    """V3 duomenų grandinė + V4 XBRL žymos. Grąžina viską, ko reikia tolesniems etapams."""
    os.makedirs(S.WORK, exist_ok=True)
    F.extend_xbrl()
    man = {"companyfacts": SRC.download(S2.SEC_COMPANYFACTS, os.path.join(S.WORK, "companyfacts.zip")),
           "submissions": SRC.download(S2.SEC_SUBMISSIONS, os.path.join(S.WORK, "submissions.zip")),
           "company_tickers_exchange": SRC.download("https://www.sec.gov/files/company_tickers_exchange.json",
                                                    os.path.join(S.WORK, "company_tickers_exchange.json"))}
    old_ciks = old_universe(man["company_tickers_exchange"]["path"])
    with zipfile.ZipFile(man["companyfacts"]["path"]) as z:
        cf_ciks = [int(n[3:13]) for n in z.namelist() if n.startswith("CIK") and n.endswith(".json")]
    uni_all = UV.classify_all(man["submissions"]["path"], cf_ciks, today, S2.NATIONAL_EXCHANGES, log)
    lo = dt.date(min(S3.EVAL_YEARS), 12, 31)
    uni = {c: i for c, i in uni_all.items() if i["ever_listed"] and any(
        iv["end"] is None or dt.date.fromisoformat(iv["end"]) > lo for iv in i["intervals"])}
    del uni_all
    facts, _, _, _, _ = DS.build_facts(man["companyfacts"]["path"], list(uni), log, with_v2_compare=False)
    tick_of = {c: PR.pick_ticker(uni[c], S2.NATIONAL_EXCHANGES)[0] for c in uni}
    tickers = sorted({t for c, t in tick_of.items() if t and c in facts})
    prices = PR.download_monthly(S3.ETFS + tickers, log=log)
    bench = {e: prices.pop(e, None) for e in S3.ETFS}
    price_hash = PR.panel_hash(prices)
    man["yahoo_prices"] = {"tickers_received": len(prices), "sha256": price_hash, "downloaded_at": RG2.now()}
    data_version = "v4-" + SRC.data_version({k: v for k, v in man.items() if k != "yahoo_prices"}) + "-" + price_hash[:8]
    G2.data_version_known(g, man, price_hash)
    LT3.splits_and_dividends(g, prices)
    return {"man": man, "uni": uni, "facts": facts, "tick_of": tick_of, "prices": prices, "bench": bench, "old_ciks": old_ciks,
            "data_version": data_version}


def enrich(rows, D, ins, priced=True):
    """V4 požymiai + tikslai eilutėms (V3 build_rows rezultatas)."""
    ext, biz = [], []
    for _, r in rows.iterrows():
        s = D["facts"].get(int(r.cik))
        t = dt.date.fromisoformat(r.t)
        px = D["prices"].get(r.tic) if priced and isinstance(r.tic, str) else None
        e = F.extra(s, t, r.mcap, px, r.to_dict()) if s else {}
        ext.append(e)
        biz.append(F.biz_label(s, t, r.prov_rev_end) if priced and s and isinstance(r.get("prov_rev_end"), str) else None)
    E = pd.DataFrame(ext, index=rows.index)
    out = pd.concat([rows, E[[c for c in E.columns if c not in rows.columns]]], axis=1)
    if priced:
        out["biz_g4"] = biz
        out = F.cross_sectional(out)
        I = INS.features(ins, out)
        for c in I.columns:
            out[c] = I[c]
    for c in F.ALL:
        if c not in out:
            out[c] = np.nan
    return out


def survival_labels(d, today):
    done = np.array([dt.date(int(y) + 3, 12, 31) <= today for y in d.year])
    typ = d.exit_type_36m.where(d.exit_in_36m, None)
    d["S1"] = np.where(done, (typ == "bankrupt").astype(float), np.nan)
    d["S2"] = np.where(done, typ.isin(["bankrupt", "delisted_other"]).astype(float), np.nan)
    d.loc[done & (typ == "unknown").values, ["S1", "S2"]] = np.nan
    return d


def confirm_only(today):
    """Suplanuotas (mėnesinis) paleidimas: tik vienkartinis 2023 kohortos vertinimas. Tyrimas nekartojamas,
    ataskaitos ir v4_results.json neperrašomi."""
    if os.path.exists("INVESTAI_V4_CONFIRMATORY_RESULT.json"):
        log("patvirtinamasis testas jau įvertintas – nieko nedaroma")
        return 0
    if today < dt.date.fromisoformat(S.CONFIRM_EVAL_AFTER):
        log(f"patvirtinamasis testas – laukiama iki {S.CONFIRM_EVAL_AFTER}; nieko nedaroma")
        return 0
    g = G2.Guards()
    LT.v4_snapshots_unchanged(g)
    D = load(today, g)
    r = SN.evaluate_confirmatory(D["prices"], D["uni"], D["bench"], today, log)
    log("patvirtinamasis testas:", r.get("confirmed", r.get("status")))
    return 0


def main():
    if os.getenv("GITHUB_EVENT_NAME") == "schedule":
        return confirm_only(dt.date.today())
    os.makedirs(S.OUT, exist_ok=True)
    g = G2.Guards()
    env = RG2.environment()
    today = dt.date.today()
    freeze = os.getenv("V4_FREEZE") == "1"
    pre = S.prereg()
    prereg_sha = hashlib.sha256(open(S.PREREG, "rb").read()).hexdigest()
    res = {"started": RG2.now(), "env": env, "freeze": freeze, "preregistration_sha256": prereg_sha, "status": "running",
           "start_state": json.load(open(os.path.join(os.path.dirname(__file__), "START.json")))}
    tracker = None
    try:
        LT.prereg_unchanged(g)
        LT.v3_snapshots_unchanged(g)
        LT.v4_snapshots_unchanged(g)
        LT.no_size_in_primary(g)
        LT.labels_not_features(g)
        D = load(today, g)
        res["data_version"] = D["data_version"]
        tracker = ET.Tracker(os.getenv("GITHUB_RUN_ID", "local"), D["data_version"], env.get("git_sha"))
        ins, ins_audit = INS.download(range(2011, today.year + 1), S.WORK, C.SEC_USER_AGENT, log)
        log(f"insider: {ins_audit.get('rows', 0)} įrašų")
        years = [dt.date(y, 12, 31) for y in S3.EVAL_YEARS]
        df, unp, diag = DS.build_rows(D["facts"], D["prices"], D["uni"], D["tick_of"], D["bench"].get("SPY"), D["bench"], D["old_ciks"],
                                      years, today, log)
        LT3.no_duplicates(g, df, "su kainomis")
        LT3.no_ticker_contamination(g, df)
        LT3.delisting_and_missing(g, df)
        LT3.target_horizon(g, df)
        LT3.pit_universe(g, df, D["uni"])
        LT3.no_future_financials(g, D["facts"], D["prices"], D["bench"].get("SPY"), df)
        df = enrich(df, D, ins, True)
        unp = enrich(unp, D, ins, False)
        df["biz25"] = np.where(df.biz_g4.notna(), (df.biz_g4 >= S.BIZ_GROWTH).astype(float), np.nan)
        df["S3"] = np.where(df.r36.notna(), (df.r36 <= S.SEVERE_LOSS).astype(float), np.nan)
        df = G.add_groups(df)
        res["dropped_no_mcap_priced"] = df.attrs.get("dropped_no_mcap")
        res["dropped_absurd_mcap_priced"] = {"n": df.attrs.get("dropped_absurd_mcap"), "examples": df.attrs.get("absurd_examples")}
        log(f"be kapitalizacijos pašalinta: {df.attrs.get('dropped_no_mcap')}; neįtikėtina kapitalizacija (> 6 trln. $): {res['dropped_absurd_mcap_priced']}")
        df = R.M.add_within_q(df, F.NON_SIZE)
        df["priced"] = 1
        unp["priced"] = 0
        dfS = pd.concat([survival_labels(df.copy(), today), survival_labels(unp.copy(), today)], ignore_index=True)
        dfS = dfS[dfS.mcap.notna()]
        dfS = G.add_groups(dfS)
        df = df.merge(dfS[dfS.priced == 1][["cik", "year", "S1", "S2"]], on=["cik", "year"], how="left")
        LT.size_groups_pit(g, df)
        LT.within_q_uses_same_date(g, df)
        LT.survival_label_complete(g, dfS, today)
        LT.no_holdout(g, df, dfS)
        df.to_pickle(os.path.join(S.WORK, "rows_v4.pkl"))
        dfS.to_pickle(os.path.join(S.WORK, "rows_survival.pkl"))
        # ---------------- duomenų kokybė
        res["data_quality"] = data_quality(df, unp, dfS, diag, ins_audit, D)
        log("duomenų kokybė – baigta")
        # ---------------- 2 etapas
        sn, oos = R.size_neutral(df, g, log)
        res["size_neutral"] = sn
        res["size_reconstruction"] = R.M.size_reconstruction(df, S.WF_TEST["y3x36"])
        for t_, o in oos.items():
            LT.no_holdout(g, o)
        track_sn(tracker, sn, df)
        log("2 etapas – baigta")
        # ---------------- 3–4 etapai
        res["growth"], _ = R.growth_detector(df, g, log)
        res["survival"], oos_fs = R.survival(dfS, df, g, log)
        res["valuation"], _ = R.valuation(df, log)
        res["ownership"] = R.ownership(df, ins_audit, log)
        res["features"] = R.feature_analysis(df, log)
        # ---------------- 5 etapas
        res["stack"], oos_stack = R.stack(df, dfS, log)
        res["risk_adjusted"], oos_ra = R.risk_adjusted(df, dfS, oos["y3x36"], oos_fs, log)
        # ---------------- 6 etapas: portfeliai
        res["portfolio"] = portfolios(oos["y3x36"], oos_fs, oos_stack, oos_ra, D)
        log("portfeliai – baigta")
        # ---------------- kriterijai
        res["criteria"] = criteria(sn, res["portfolio"])
        log("KRITERIJAI:", res["criteria"]["decision"])
        for k in ("growth", "survival", "valuation", "stack", "risk_adjusted"):
            if res.get(k):
                tracker.add(model_type=k, hyperparameters={"algo": "hgb"}, training_period="kohortos ≤ Y − embargo", validation_period="nėra",
                            test_period=str(S.WF_TEST["y3x36"]), target={"growth": "biz25 / y3x36", "survival": "S2"}.get(k, "y3x36"),
                            features={"growth": F.GROWTH, "survival": F.SURV_MODEL, "valuation": F.VALUATION}.get(k, F.NON_SIZE),
                            metrics=_short(res[k]))
        # ---------------- užšaldymas ir snapshot'ai
        res["snapshots"] = {}
        if freeze:
            df_lab = df
            for date, kind in ((S.CONFIRM_DATE, "confirmatory"), (live_date(today).isoformat(), "live")):
                t = dt.date.fromisoformat(date)
                rows_t, unp_t, _ = DS.build_rows(D["facts"], D["prices"], D["uni"], D["tick_of"], D["bench"].get("SPY"), D["bench"],
                                                 D["old_ciks"], [t], today, log, with_labels=False)
                rows_t = enrich(rows_t, D, ins, True)
                rows_t["year"] = t.year
                rows_t = G.add_groups(rows_t)
                rows_t = R.M.add_within_q(rows_t, F.NON_SIZE)
                out_t, meta, wrote = SN.make_snapshot(rows_t, df_lab, dfS, date, kind, D["data_version"], env.get("git_sha"), prereg_sha,
                                                      len(unp_t), log)
                res["snapshots"][date] = {"kind": kind, "written": wrote, "rows": int(len(rows_t)), "models": (meta or {}).get("models")}
            LT.v4_snapshots_unchanged(g)
        res["confirmatory"] = SN.evaluate_confirmatory(D["prices"], D["uni"], D["bench"], today, log)
        res["status"] = "ok"
    except Exception as e:
        res["status"] = "error"
        res["error"] = f"{type(e).__name__}: {e}"
        res["traceback"] = traceback.format_exc()[-4000:]
        log("KLAIDA:", res["error"])
        print(res["traceback"])
    res["guards"] = g.results
    res["finished"] = RG2.now()
    with open(os.path.join(S.OUT, "v4_results.json"), "w") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1, default=str)
    if tracker is not None:
        tracker.save({"status": res["status"], "error": res.get("error"), "freeze": freeze, "preregistration_sha256": prereg_sha,
                      "criteria": (res.get("criteria") or {}).get("decision")}, path=S.LOG)
    from . import report_v4
    report_v4.write_all(res)
    log("baigta:", res["status"])
    return 0 if res["status"] == "ok" else 1


def live_date(today):
    return (PR.current_month_start(today) - pd.Timedelta(days=1)).date()


def _short(x, depth=0):
    if isinstance(x, dict):
        return {k: _short(v, depth + 1) for k, v in x.items() if depth < 3 and k not in ("per_bin", "per_quintile", "curve")}
    return x


def track_sn(tracker, sn, df):
    for target, r in sn.items():
        for label, m in (r.get("metrics") or {}).items():
            spec = next((s for s in R.sn_specs() if s[0] == label), None)
            tracker.add(model_type=label, hyperparameters=(R.M.V3.model_params(spec[1]) if spec and spec[2] else {"baseline": label}),
                        training_period="kohortos ≤ Y − embargo (be 2022)", validation_period="nėra (parametrai nederinami)",
                        test_period=str(sorted(r["train_test"])), target=target,
                        features=(spec[3] if spec and spec[3] else []), feature_mode=(spec[2] if spec else None),
                        metrics={k: v for k, v in m.items() if k not in ("per_bin", "per_quintile")},
                        model_hashes={k: v for k, v in r.get("model_hashes", {}).items() if k.endswith(":" + label)})


def portfolios(o, oos_fs, oos_stack, oos_ra, D):
    o = o.copy()
    if oos_fs is not None:
        m = oos_fs.set_index(["cik", "year"]).p_fs_hgb
        o["p_survival_safe"] = [-m.get((c, y), np.nan) for c, y in zip(o.cik, o.year)]
        o["p_survival_safe"] = o.p_survival_safe.fillna(o.p_survival_safe.median())
    for name, frame, col in (("stack", oos_stack, "p_stack"), ("riskadj", oos_ra, "p_riskadj")):
        if frame is not None:
            mm = frame.set_index(["cik", "year"])[col]
            o[f"p_{name}"] = [mm.get((c, y), np.nan) for c, y in zip(o.cik, o.year)]
    strategies = {"Size-Neutral Ranker (pirminis)": "p_sn_hgb_B", "A: be log_mcap": "p_A_hgb", "V3 HGB": "p_v3_hgb",
                  "Growth Detector": None, "Financial Survival (saugiausi)": "p_survival_safe", "Valuation": None,
                  "Kombinuotas": "p_stack", "Rizikos koreguotas": "p_riskadj", "Dydžio taisyklė": "p_size", "Momentum": "p_momentum",
                  "Kokybė": "p_quality", "Atsitiktinė": "p_random"}
    res = {"cohort_36m": {}, "annual": {}, "annual_liquid": {}, "notes": []}
    for name, col in strategies.items():
        if col is None or col not in o or o[col].isna().all():
            res["notes"].append(f"{name}: portfelis neskaičiuotas (submodelio balas atskirame walk-forward – žr. FEATURE_ANALYSIS)")
            continue
        oo = o if not o[col].isna().any() else o[o[col].notna()]
        res["cohort_36m"][name] = {f"{mode}_top{k}": PF.cohort_buy_hold(oo, col, "y3x36", D["prices"], k, mode)
                                   for k in S.TOP_K for mode in ("wg", "all")}
        res["annual"][name] = {f"{mode}_top{k}": {kk: vv for kk, vv in PF.annual_rebalance(oo, col, D["prices"], k, mode).items()}
                               for k in S.TOP_K for mode in ("wg", "all")}
        res["annual_liquid"][name] = {f"wg_top30": PF.annual_rebalance(oo, col, D["prices"], 30, "wg", liq=True),
                                      "wg_p30_hit": G.r4(G.wg_top(oo[oo.dollar_vol_d.fillna(0) >= S.LIQ_MIN], col, S.WG_PER_Q).y3x36.mean())}
    yrs = sorted(o.year.unique())
    res["benchmarks"] = {e: {"annual": PF.benchmark_rebalance(D["bench"][e], yrs), "cohort_36m": PF.benchmark_36(D["bench"][e], yrs)}
                         for e in ("SPY", "IWM") if D["bench"].get(e) is not None}
    res["survivorship"] = {"note": "Visata – įmonės su Yahoo kainomis (beveik vien išlikusios). Įmonės be kainų nevertinamos portfeliuose.",
                           "test_years": [int(y) for y in yrs]}
    return res


def criteria(sn, pf):
    t = sn.get(S.PRIMARY_TARGET) or {}
    comp = (t.get("comparisons") or {}).get(f"{S.PRIMARY_LABEL}_vs_size") or {}
    per_year = ((t.get("metrics") or {}).get(S.PRIMARY_LABEL) or {}).get("per_year", {})
    size_py = ((t.get("metrics") or {}).get("size") or {}).get("per_year", {})
    lo = lambda k: (comp.get(k) or {}).get("ci95", [None])[0]
    c = {}
    c["C1"] = {"ok": bool(lo("sn_auc_diff") is not None and lo("sn_auc_diff") > 0), "value": comp.get("sn_auc_diff")}
    c["C2"] = {"ok": bool(lo("wg_p30_diff") is not None and lo("wg_p30_diff") > 0), "value": comp.get("wg_p30_diff")}
    c["C3"] = {"ok": bool(comp.get("years_wg_p30_better", 0) >= 4 and all((v.get("sn_auc") or 0) > 0.5 for v in per_year.values())),
               "years_wg_p30_better": comp.get("years_wg_p30_better"), "sn_auc_by_year": {y: v.get("sn_auc") for y, v in per_year.items()}}
    A = pf.get("annual", {})
    prim = (A.get("Size-Neutral Ranker (pirminis)") or {}).get("wg_top30") or {}
    size = (A.get("Dydžio taisyklė") or {}).get("wg_top30") or {}
    iwm = (pf.get("benchmarks", {}).get("IWM") or {}).get("annual") or {}
    ok4 = None not in (prim.get("mdd"), size.get("mdd"), iwm.get("mdd")) and prim["mdd"] >= size["mdd"] - 0.10 and prim["mdd"] >= iwm["mdd"] - 0.15
    c["C4"] = {"ok": bool(ok4), "mdd_model": prim.get("mdd"), "mdd_size": size.get("mdd"), "mdd_iwm": iwm.get("mdd")}
    ok5 = None not in (prim.get("cagr_net"), size.get("cagr_net"), iwm.get("cagr_net")) and prim["cagr_net"] > size["cagr_net"] and prim["cagr_net"] > iwm["cagr_net"]
    c["C5"] = {"ok": bool(ok5), "cagr_model": prim.get("cagr_net"), "cagr_size": size.get("cagr_net"), "cagr_iwm": iwm.get("cagr_net")}
    L = pf.get("annual_liquid", {})
    lp, ls = L.get("Size-Neutral Ranker (pirminis)") or {}, L.get("Dydžio taisyklė") or {}
    ok6 = None not in (lp.get("wg_p30_hit"), ls.get("wg_p30_hit"), (lp.get("wg_top30") or {}).get("cagr_net"), (ls.get("wg_top30") or {}).get("cagr_net")) \
        and lp["wg_p30_hit"] > ls["wg_p30_hit"] and lp["wg_top30"]["cagr_net"] > ls["wg_top30"]["cagr_net"]
    c["C6"] = {"ok": bool(ok6), "wg_p30_model": lp.get("wg_p30_hit"), "wg_p30_size": ls.get("wg_p30_hit"),
               "cagr_model": (lp.get("wg_top30") or {}).get("cagr_net"), "cagr_size": (ls.get("wg_top30") or {}).get("cagr_net")}
    all_ok = all(v["ok"] for v in c.values())
    c["decision"] = ("Tiriamasis dydžiui neutralus signalas YRA (C1–C6). Galutinis įrodymas – 2023 kohortos testas 2027-01."
                     if all_ok else "Dydžiui neutralus pranašumas NEĮRODYTAS: neįvykdyti " + ", ".join(k for k, v in c.items() if not v["ok"]) + ".")
    # antriniai palyginimai su Holm korekcija
    pv = {}
    for target, r in sn.items():
        for k, v in (r.get("comparisons") or {}).items():
            primary = target == S.PRIMARY_TARGET and k == f"{S.PRIMARY_LABEL}_vs_size"
            if k.endswith("_vs_size") and not primary:
                pv[f"{target}:{k}:sn_auc"] = (v.get("sn_auc_diff") or {}).get("p_one_sided")
    c["secondary_holm"] = G.holm(pv)
    return c


def data_quality(df, unp, dfS, diag, ins_audit, D):
    q = {"rows_priced": int(len(df)), "rows_unpriced": int(len(unp)), "per_year": {int(k): v for k, v in diag.items()},
         "priced_rows_exit_in_36m_share": G.r4(df.exit_in_36m.mean()),
         "all_rows_exit_in_36m_share": G.r4(dfS.exit_in_36m.astype(float).mean()),
         "missing_pct_v4": {c: G.r4(df[c].isna().mean() * 100) for c in F.ALL},
         "size_quintile_bounds_musd": {int(y): [G.r4(gg[gg.szq == k].mcap.min() / 1e6) for k in range(S.N_Q)] for y, gg in df.groupby("year")},
         "abs_bins_rows": {S.ABS_LABELS[int(b)]: int(n) for b, n in df.szbin.value_counts().sort_index().items()},
         "targets": {t: {"positives": int(df[t].sum()), "labeled": int(df[t].notna().sum()),
                         "rate_by_quintile": {int(k): G.r4(gg[t].mean()) for k, gg in df.groupby("szq")}} for t in ("y3x36", "y5x36", "y10x60", "biz25", "S3")},
         "survival": {"rows": int(dfS.S2.notna().sum()), "priced_share": G.r4(dfS[dfS.S2.notna()].priced.mean()),
                      "S1_by_priced": {int(k): G.r4(gg.S1.mean()) for k, gg in dfS.groupby("priced")},
                      "S2_by_priced": {int(k): G.r4(gg.S2.mean()) for k, gg in dfS.groupby("priced")},
                      "exit_types": dfS.exit_type_36m.value_counts().to_dict()},
         "insider": {k: v for k, v in ins_audit.items() if k != "quarters_ok"} | {"quarters_ok": len(ins_audit.get("quarters_ok", []))},
         "insider_coverage_rows": G.r4(df.ins_has_filings.mean()) if "ins_has_filings" in df else None,
         "employees_coverage": G.r4(df.emp_g.notna().mean()), "acq_coverage": G.r4(df.acq_int.notna().mean()),
         "identity": df.identity.value_counts().to_dict(), "stale_share": G.r4(df.stale.mean())}
    return q


if __name__ == "__main__":
    sys.exit(main())
