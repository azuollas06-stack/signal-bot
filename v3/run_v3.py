"""InvestAI V3 – pilnas paleidimas.

  python -m v3.run_v3

Etapai: šaltiniai → visata (V2) → XBRL V3 (PIT) → kainos ir ETF → eilutės (2012–2021 su tikslais; 2022 tik ateities modeliams) →
apsaugos testai → duomenų kokybė → walk-forward visiems tikslams / modeliams / baseline'ams → požymių analizė →
jautrumas → išbrauktų įmonių auditas → ateities snapshot'ai → svetainės / Telegram duomenys → ataskaitos ir žurnalas.
"""
import datetime as dt
import json
import os
import sys
import time
import traceback
import zipfile

import numpy as np
import pandas as pd

from v2 import prices as PR
from v2 import registry as RG2
from v2 import sources as SRC
from v2 import universe as UV
from v2 import settings as S2
from v2 import guards as G2

from . import data_freshness_report as DFR
from . import dataset as DS
from . import delisted_data_audit as DA
from . import delisted_sensitivity as SENS
from . import experiment_tracker as ET
from . import features as FT
from . import financial_data_audit as FDA
from . import future_cohort_2023 as FC
from . import leakage_tests as LT
from . import scores as SC
from . import settings as S
from . import validation_v3 as V
from . import xbrl_tag_validation as XTV

T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


def old_universe(path):
    j = json.load(open(path))
    f = j["fields"]
    return {int(dict(zip(f, r))["cik"]) for r in j["data"] if dict(zip(f, r)).get("exchange") in ("Nasdaq", "NYSE")}


def config():
    return {"seed": S.SEED, "targets": {k: {"months": m, "mult": x, "embargo_years": S.TARGET_EMBARGO[k]} for k, (m, x) in DS.TARGETS.items()},
            "eval_years": S.EVAL_YEARS, "wf_test": S.WF_TEST, "holdout_v2_excluded": S.HOLDOUT_YEAR_V2, "features": FT.GROUPS, "clip": FT.CLIP,
            "na_flags": FT.NA_FLAGS, "models": {n: V.model_params(n) for n in V.MODELS}, "baselines": list(V.BASELINES),
            "production_model": S.PRODUCTION_MODEL, "advantage_rule": S.ADVANTAGE_RULE, "costs": S.COSTS, "liq_min": S.LIQ_MIN_DOLLAR_VOL}


def main():
    os.makedirs(S.WORK, exist_ok=True)
    os.makedirs(S.OUT, exist_ok=True)
    g = G2.Guards()
    env = RG2.environment()
    cfg = config()
    import hashlib
    res = {"started": RG2.now(), "env": env, "config": cfg,
           "config_hash": hashlib.sha256(json.dumps(cfg, sort_keys=True, default=str).encode()).hexdigest()[:16], "status": "running"}
    tracker = None
    today = dt.date.today()
    try:
        man = {"companyfacts": SRC.download(S2.SEC_COMPANYFACTS, os.path.join(S.WORK, "companyfacts.zip")),
               "submissions": SRC.download(S2.SEC_SUBMISSIONS, os.path.join(S.WORK, "submissions.zip")),
               "company_tickers_exchange": SRC.download("https://www.sec.gov/files/company_tickers_exchange.json",
                                                        os.path.join(S.WORK, "company_tickers_exchange.json"))}
        old_ciks = old_universe(man["company_tickers_exchange"]["path"])
        with zipfile.ZipFile(man["companyfacts"]["path"]) as z:
            cf_ciks = [int(n[3:13]) for n in z.namelist() if n.startswith("CIK") and n.endswith(".json")]
        uni_all = UV.classify_all(man["submissions"]["path"], cf_ciks, today, S2.NATIONAL_EXCHANGES, log)
        lo = dt.date(min(S.EVAL_YEARS), 12, 31)
        uni = {c: i for c, i in uni_all.items() if i["ever_listed"] and any(
            iv["end"] is None or dt.date.fromisoformat(iv["end"]) > lo for iv in i["intervals"])}
        del uni_all
        log(f"visata: {len(uni)} CIK")
        facts, cmp, restat, facts_v2, extra = DS.build_facts(man["companyfacts"]["path"], list(uni), log, with_v2_compare=True)
        log(f"XBRL V3: {len(facts)}")
        tick_of = {c: PR.pick_ticker(uni[c], S2.NATIONAL_EXCHANGES)[0] for c in uni}
        tickers = sorted({t for c, t in tick_of.items() if t and c in facts})
        prices = PR.download_monthly(S.ETFS + tickers, log=log)
        bench = {e: prices.pop(e, None) for e in S.ETFS}
        spy = bench.get("SPY")
        price_hash = PR.panel_hash(prices)
        man["yahoo_prices"] = {"tickers_received": len(prices), "sha256": price_hash, "downloaded_at": RG2.now(), "etfs": [e for e, v in bench.items() if v is not None]}
        res["manifest"] = man
        res["data_version"] = "v3-" + SRC.data_version({k: v for k, v in man.items() if k != "yahoo_prices"}) + "-" + price_hash[:8]
        cutoff = PR.current_month_start(today) - pd.DateOffset(months=1)
        tracker = ET.Tracker(os.getenv("GITHUB_RUN_ID", "local"), res["data_version"], env.get("git_sha"))
        G2.data_version_known(g, man, price_hash)
        G2.monthly_alignment(g, {**prices, **{k: v for k, v in bench.items() if v is not None}})
        LT.splits_and_dividends(g, prices)
        # ---------------- eilutės
        years = [dt.date(y, 12, 31) for y in S.EVAL_YEARS]
        df, unp, diag = DS.build_rows(facts, prices, uni, tick_of, spy, bench, old_ciks, years, today, log)
        df22, _, _ = DS.build_rows(facts, prices, uni, tick_of, spy, bench, old_ciks, [dt.date(S.HOLDOUT_YEAR_V2, 12, 31)], today, log)
        LT.no_duplicates(g, df, "su kainomis")
        LT.no_duplicates(g, unp, "be kainų")
        LT.no_ticker_contamination(g, df)
        LT.delisting_and_missing(g, df)
        LT.target_horizon(g, df)
        LT.pit_universe(g, df, uni)
        LT.no_future_financials(g, facts, prices, spy, df)
        LT.no_future_prices(g, prices, df, cutoff)
        LT.deterministic(g, df, "y3x36", V.MODELS, FT.ALL)
        df.to_pickle(os.path.join(S.WORK, "rows.pkl"))
        unp.to_pickle(os.path.join(S.WORK, "unpriced.pkl"))
        # ---------------- duomenų kokybė
        dq = {"universe_ciks": len(uni), "xbrl_v3": len(facts), "prices": len(prices), "per_year": {int(k): v for k, v in diag.items()},
              "rows": int(len(df)), "unique_ciks": int(df.cik.nunique()), "unpriced_rows": int(len(unp)),
              "in_old_universe_share": V.r4(df.in_old_universe.mean()), "identity": df.identity.value_counts().to_dict(),
              "missing_pct": {c: V.r4(df[c].isna().mean() * 100, 2) for c in FT.ALL},
              "targets": {t: {"positive_rate_by_year": {int(y): V.r4(gg[t].mean()) for y, gg in df.groupby("year")},
                              "positives": int(df[t].sum()), "labeled": int(df[t].notna().sum()),
                              "status": df[f"{t}_status"].value_counts().to_dict()} for t in DS.TARGETS},
              "max_vs_end": {"m36_ge_3_but_r36_lt_3": int(((df.m36 >= 3) & (df.r36 < 3)).sum()), "r36_ge_3": int((df.r36 >= 3).sum()),
                             "m60_ge_10_but_r60_lt_10": int(((df.m60 >= 10) & (df.r60 < 10)).sum()), "r60_ge_10": int((df.r60 >= 10).sum())},
              "sectors": df.sector.value_counts().to_dict(),
              "xbrl_tags": XTV.summarize(cmp, extra), "financial_audit": FDA.summarize(df, restat, extra),
              "freshness_v2_vs_v3": DFR.compare(facts_v2, facts, uni)}
        res["data_quality"] = dq
        del facts_v2
        log("duomenų kokybė – baigta")
        # ---------------- walk-forward
        names = V.MODELS + V.BASELINES
        W, models_y3 = {}, {}
        for target in DS.TARGETS:
            horizon = DS.TARGETS[target][0]
            oos, models, skipped = V.walk_forward(df, target, names, FT.ALL, g)
            LT.no_holdout_leakage(g, oos)
            if target == "y3x36":
                models_y3 = models
                oos.to_pickle(os.path.join(S.WORK, "oos_y3x36.pkl"))
            if not len(oos):
                W[target] = {"skipped": skipped}
                continue
            mt = {n: V.metrics(oos, f"p_{n}", target) for n in names}
            comp = {}
            for n in V.MODELS:
                for b in ("size", "momentum", "quality"):
                    bs = V.bootstrap_vs(oos, f"p_{n}", f"p_{b}", target)
                    comp[f"{n}_vs_{b}"] = {**bs, **V.advantage(bs, target)}
            pf = {n: V.portfolio(oos, f"p_{n}", target, prices, bench, horizon) for n in names}
            pf_liq = {n: V.portfolio(oos, f"p_{n}", target, prices, bench, horizon, liq_filter=True) for n in ("hgb", "size", "logit")}
            W[target] = {"skipped": skipped, "metrics": mt, "random_draws": V.random_draws(oos, target), "comparisons": comp,
                         "portfolio": pf, "portfolio_liquid": pf_liq, "calibration": V.calibrate(oos, S.WF_TEST[target], f"p_{S.PRODUCTION_MODEL}", target),
                         "train_test": {int(y): {"train": gg.train_years.iloc[0], "n_train": int(gg.n_train.iloc[0]), "n_test": int(len(gg))}
                                        for y, gg in oos.groupby("year")}}
            from . import model_registry_v3 as MR
            last = max(y for (y, _) in models) if models else None
            for n in names:
                mh = MR.model_hash(models[(last, n)][0]) if (last, n) in models else None
                tracker.add(model_type=n, hyperparameters=V.model_params(n) if n in V.MODELS else {"rule": n}, target=target, model_hash=mh,
                            training_period=W[target]["train_test"], validation_period="kalibracija: ankstesnių kohortų OOS (c ≤ Y − embargo)",
                            test_period=sorted(W[target]["train_test"]), features=FT.ALL if n in V.MODELS else [n],
                            metrics={k: v for k, v in mt[n].items() if k != "per_year"})
            log(target, {n: (mt[n]["auc"], mt[n]["p_at_30"]) for n in names})
        res["walk_forward"] = W
        # V2 požymių rinkinys su V3 duomenimis (D5 pataisos poveikis)
        ob, _, _ = V.walk_forward(df, "y3x36", ("hgb", "logit"), FT.GROUPS["base"], g)
        res["base_features_v3_data"] = {n: {k: v for k, v in V.metrics(ob, f"p_{n}", "y3x36").items() if k != "per_year"} for n in ("hgb", "logit")}
        # ---------------- požymių analizė (tiriamoji)
        res["features"] = {"ablation": V.ablation(df, "y3x36"), "univariate": V.univariate(df, "y3x36", S.WF_TEST["y3x36"]),
                           "collinearity": V.collinearity(df[df.year <= 2016], FT.ALL),
                           "permutation_hgb": V.permutation_importance_oos(df, "y3x36", "hgb", FT.ALL, S.WF_TEST["y3x36"])}
        log("požymių analizė – baigta")
        # komponentų balai kaip atskiri reitingai (ar jie ką nors prognozuoja)
        comp_m = {}
        lab = df[df.y3x36.notna() & df.year.isin(S.WF_TEST["y3x36"])]
        parts = [pd.concat([gg, SC.component_scores(gg)], axis=1) for _, gg in lab.groupby("year")]
        if parts:
            cc = pd.concat(parts)
            for c in [c for c in cc.columns if c.startswith("score_")]:
                x = cc.assign(sc=cc[c].fillna(50) * (-1 if c == "score_risk" else 1))
                comp_m[c] = {k: v for k, v in V.metrics(x, "sc", "y3x36").items() if k in ("auc", "size_neutral_auc", "p_at_30", "top10pct_hit")}
        res["component_predictive"] = comp_m
        # ---------------- jautrumas ir išbrauktų įmonių auditas
        res["sensitivity"] = SENS.run(df, models_y3, unp, S.WF_TEST["y3x36"])
        log("jautrumas – baigtas")
        try:
            da = DA.run(uni, facts, unp, diag, log=log)
        except Exception as e:
            da = {"error": f"{type(e).__name__}: {e}"}
        res["delisted_audit"] = da
        with open("delisted_coverage_report.md" if os.getenv("GITHUB_EVENT_NAME") != "schedule" else os.path.join(S.OUT, "delisted_coverage_report.md"), "w") as fh:
            fh.write(DA.report_md(da) if "error" not in da else f"# Išbrauktų įmonių aprėptis\n\nKlaida: {da['error']}\n")
        # ---------------- ateities snapshot'ai (nekeičiami)
        labeled_all = pd.concat([df, df22])
        snaps = {}
        live_date = (PR.current_month_start(today) - pd.Timedelta(days=1)).date()
        for date, kind in [(d, "future_cohort") for d in S.FUTURE_COHORTS] + [(live_date.isoformat(), "live")]:
            t = dt.date.fromisoformat(date)
            rows_t, _, _ = DS.build_rows(facts, prices, uni, tick_of, spy, bench, old_ciks, [t], today, log, with_labels=False)
            if not len(rows_t):
                continue
            out_t, meta, wrote = FC.make_snapshot(rows_t, labeled_all, date, kind, res["data_version"], env.get("git_sha"), S.WORK, log)
            LT.scores_normalized(g, out_t)
            snaps[date] = {"kind": kind, "rows": int(len(out_t)), "written": wrote, "models": meta["models"]}
            if kind == "live":
                res["live"] = build_live(out_t, rows_t, prices, W)
        LT.snapshots_immutable(g)
        res["snapshots"] = snaps
        res["status"] = "ok"
    except G2.GuardError as e:
        res["status"], res["error"] = "guard_failed", str(e)
        log(str(e))
    except Exception as e:
        res["status"], res["error"] = "error", f"{type(e).__name__}: {e}"
        traceback.print_exc()
    res["guards"] = g.results
    res["finished"] = RG2.now()
    res["runtime_s"] = int(time.time() - T0)
    with open(os.path.join(S.OUT, "results.json"), "w") as fh:
        json.dump(res, fh, ensure_ascii=False, default=str)
    if tracker is None:
        tracker = ET.Tracker(os.getenv("GITHUB_RUN_ID", "local"), res.get("data_version"), env.get("git_sha"))
    tracker.save({"status": res["status"], "error": res.get("error"), "config_hash": res["config_hash"], "guards": g.results,
                  "env": env, "manifest": res.get("manifest")})
    if res["status"] == "ok":
        from . import report_v3
        report_v3.write_all(res)
        publish(res)
    log("BŪSENA:", res["status"])
    sys.exit(0 if res["status"] == "ok" else 1)


def model_status(W):
    out = {}
    for t, w in W.items():
        c = (w.get("comparisons") or {})
        m = w.get("metrics") or {}
        best = {k: v.get("proven") for k, v in c.items() if k.startswith(S.PRODUCTION_MODEL)}
        out[t] = {"auc_model": (m.get(S.PRODUCTION_MODEL) or {}).get("auc"), "auc_size": (m.get("size") or {}).get("auc"),
                  "p30_model": (m.get(S.PRODUCTION_MODEL) or {}).get("p_at_30"), "p30_size": (m.get("size") or {}).get("p_at_30"),
                  "advantage_proven_vs": best,
                  "prod_proven_vs_size": bool((c.get(f"{S.PRODUCTION_MODEL}_vs_size") or {}).get("proven")),
                  "any_model_proven_vs_size": any(v.get("proven") for k, v in c.items() if k.endswith("_vs_size"))}
    return out


def build_live(out_t, rows_t, prices, W):
    col = f"pct_y3x36_{S.PRODUCTION_MODEL}"
    if col not in out_t:
        return None
    d = out_t.copy()
    d["size_q"] = pd.qcut(d.log_mcap.rank(method="first"), 5, labels=False)
    d["peer_pct"] = d.groupby("size_q")[col].rank(pct=True) * 100
    top = d.sort_values(col, ascending=False).head(40)
    cands = []
    for _, r in top.iterrows():
        rd = {k: (None if (isinstance(v, float) and np.isnan(v)) else v) for k, v in r.to_dict().items()}
        ex = SC.explain(rd, rd, float(rd[col]), float(rd["pct_size"]), float(rd["peer_pct"]))
        px = prices.get(rd["tic"])
        hist = [float(f"{x:.5g}") for x in px["close"].iloc[-60:]] if px is not None else []
        cands.append({"ticker": rd["tic"], "cik": int(rd["cik"]), "name": rd.get("name"), "sector": rd.get("sector"), "mcap": rd.get("mcap"),
                      "price": rd.get("price"), "rev_g": rd.get("rev_g"), "accel": rd.get("accel"), "gm": rd.get("gm"),
                      "cash_runway_y": rd.get("cash_runway_y"), "netdebt_ebitda": rd.get("netdebt_ebitda"), "ev_sales": rd.get("ev_sales"),
                      "mom6": rd.get("mom6"), "rs12": rd.get("rs12"), "score": rd[col], "pct_size": rd["pct_size"],
                      "pct_5x": rd.get(f"pct_y5x36_{S.PRODUCTION_MODEL}"), "pct_10x": rd.get(f"pct_y10x60_{S.PRODUCTION_MODEL}"),
                      "components": {c.replace("score_", ""): rd.get(c) for c in rd if c.startswith("score_")},
                      "data_age_days": rd.get("data_age_days"), "stale": rd.get("stale"), "explain": ex, "hist": hist,
                      "data_end": rd.get("prov_rev_end")})
    return {"date": str(out_t.t.iloc[0]), "n_universe": int(len(out_t)), "candidates": cands, "model_status": model_status(W)}


def publish(res):
    """Svetainės santrauka (vieša, agreguota) + užšifruoti kandidatai + Telegram (tik jei leidžiama)."""
    W = res.get("walk_forward") or {}
    summary = {"generated_at": res.get("finished"), "data_version": res.get("data_version"), "config_hash": res.get("config_hash"),
               "model_status": model_status(W), "show_probabilities": False,
               "note": "Balas – vieta reitinge (procentilis), ne tikimybė. Pranašumas laikomas įrodytu tik pagal iš anksto užregistruotą taisyklę."}
    os.makedirs("public", exist_ok=True)
    with open("public/model_validation_v3.json", "w") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1, default=str)
    live = res.get("live")
    if not live:
        return
    import config as C
    payload = {"version": 3, "generated_at": res.get("finished"), "validation": summary, **live,
               "disclaimer": "Modelio reitingas nėra garantija ar investavimo rekomendacija. Istoriniai rezultatai negarantuoja ateities grąžos."}
    pw = "".join((C.SITE_PASSWORD or "").split())
    if pw:
        import export as X
        with open("public/radar_v3.enc.json", "w") as fh:
            json.dump(X.encrypt(json.loads(json.dumps(payload, default=str)), pw), fh)
    if os.getenv("V3_TELEGRAM") == "1" and C.TELEGRAM_TOKEN:
        import telegram as T
        T.send(telegram_text(payload))


def telegram_text(p):
    import html
    st = (p.get("validation") or {}).get("model_status", {}).get("y3x36", {})
    proven = st.get("prod_proven_vs_size")
    lines = ["🔭 <b>InvestAI V3 multibagger reitingas</b>",
             f"<i>Patikra (3 m. embargo): modelio AUC {st.get('auc_model')}, tik dydžio {st.get('auc_size')}. "
             + ("Pranašumas prieš dydžio taisyklę patvirtintas.</i>" if proven else "Pranašumas prieš dydžio taisyklę NEĮRODYTAS.</i>")]
    for c in p.get("candidates", [])[:5]:
        ex = c.get("explain") or {}
        rg = f"{c['rev_g'] * 100:+.0f} %" if c.get("rev_g") is not None else "–"
        lines.append(f"\n<b>{html.escape(c['ticker'] or '')}</b> {html.escape((c.get('name') or '')[:40])}\n"
                     f"Balas {c['score']:.0f}/100 (procentilis) · dydžio taisyklė {c['pct_size']:.0f} · kap. {c['mcap'] / 1e9:.2f} mlrd. $ · pajamos {rg}\n"
                     f"✓ {html.escape('; '.join(ex.get('positives', [])[:2]) or '–')}\n"
                     f"⚠️ {html.escape('; '.join(ex.get('risks', [])[:2]) or 'didelių rizikos signalų nėra')}\n"
                     f"Duomenų kokybė {c['components'].get('data_quality', 0):.0f}/100")
    lines.append("\n<i>Modelio reitingas nėra garantija ar investavimo rekomendacija. Istoriniai rezultatai negarantuoja ateities grąžos.</i>")
    return "\n".join(lines)


if __name__ == "__main__":
    main()
