"""InvestAI v2: pilnas duomenų atkūrimas + validavimas.

  python -m v2.run_v2                 – walk-forward 2017–2021 (holdout išjungtas)
  V2_HOLDOUT=1 python -m v2.run_v2    – + vienkartinis 2022 holdout pagal v2/holdout_protocol.json

Bet kuris apsaugos testas (v2/guards.py) sustabdo paleidimą. Kiekvienas paleidimas (ir nesėkmingas)
įrašomas į INVESTAI_V2_EXPERIMENT_LOG.json.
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

import mb_model as MM

from . import dataset as DS
from . import guards as G
from . import prices as PR
from . import registry as RG
from . import settings as S
from . import sources as SRC
from . import universe as UV
from . import validate as VA

T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


def old_universe(path):
    """Senosios versijos visata (šiandien Nasdaq/NYSE) – tik palyginimui."""
    j = json.load(open(path))
    f = j["fields"]
    ciks = set()
    for row in j["data"]:
        r = dict(zip(f, row))
        if r.get("exchange") in ("Nasdaq", "NYSE"):
            ciks.add(int(r["cik"]))
    return ciks


def data_quality(uni, facts, tick_of, prices, df, unp, diag, quarterly):
    q = {}
    st = pd.Series([i["status"] for i in uni.values()]).value_counts().to_dict()
    ivs = [iv for i in uni.values() for iv in i["intervals"]]
    q["universe"] = {
        "ever_exchange_listed_ciks": len(uni), "status_now": st,
        "intervals": len(ivs), "exit_types_closed_intervals": pd.Series([iv["exit"] for iv in ivs if iv["end"]]).value_counts().to_dict(),
        "start_confidence": pd.Series([iv["start_conf"] for iv in ivs]).value_counts().to_dict(),
        "end_confidence": pd.Series([iv["end_conf"] for iv in ivs]).value_counts().to_dict(),
        "with_sic": sum(1 for i in uni.values() if i.get("sic")), "with_xbrl_facts": len(facts),
        "with_ticker": sum(1 for v in tick_of.values() if v), "with_prices": sum(1 for c, t in tick_of.items() if t in prices),
        "multi_class_ciks": sum(1 for i in uni.values() if len([e for e in (i.get("exchanges") or []) if e in S.NATIONAL_EXCHANGES]) > 1),
    }
    q["per_year_pipeline"] = {int(k): v for k, v in diag.items()}
    lab = df[df.y3.notna()]
    q["rows"] = {"priced_rows": int(len(df)), "labeled_rows": int(len(lab)), "unique_ciks": int(df.cik.nunique()) if len(df) else 0,
                 "positives_3x": int(lab.y3.sum()), "negatives": int((lab.y3 == 0).sum()), "unpriced_rows": int(len(unp)),
                 "duplicates_cik_t": int(df.duplicated(["cik", "t"]).sum()) if len(df) else 0,
                 "label_status": df.label_status.value_counts().to_dict() if len(df) else {}}
    q["per_year_rows"] = {int(y): {"n": int(len(g)), "labeled": int(g.y3.notna().sum()), "pos": int(g.y3.sum()), "base": VA.r(g.y3.mean()),
                                   "in_old_universe": VA.r(g.in_old_universe.mean()), "median_mcap_m": VA.r(g.mcap.median() / 1e6, 1),
                                   "status_now": g.status_now.value_counts().to_dict(),
                                   "exit_in_window": g.exit_in_window.sum().item(), "share_r3_below_0_1": VA.r((g.r3 < 0.1).mean())}
                          for y, g in df.groupby("year")}
    q["missing_pct"] = {c: VA.r(df[c].isna().mean() * 100, 2) for c in MM.FEATS}
    q["missing_pct_by_year"] = {c: {int(y): VA.r(g[c].isna().mean() * 100, 1) for y, g in df.groupby("year")} for c in MM.FEATS}
    cut = pd.cut(lab.mcap, [0, 100e6, 300e6, 1e9, 2e9, 10e9, 1e16], labels=["<100M", "100-300M", "300M-1B", "1-2B", "2-10B", ">10B"])
    q["mcap_buckets"] = {str(k): {"n": int(len(g)), "rate_3x": VA.r(g.y3.mean())} for k, g in lab.groupby(cut, observed=False)}
    q["sectors"] = {s: {"n": int(len(g)), "rate_3x": VA.r(g.y3.mean())} for s, g in lab.groupby("sector")}
    q["sectors_by_year"] = {int(y): g.sector.value_counts().to_dict() for y, g in df.groupby("year")}
    # Kiek senoji kapitalizacija (iš dividendais pakoreguotų kainų) skyrėsi nuo faktinės
    ratios = {}
    for y in (2012, 2016, 2021):
        vals = []
        for _, rr in df[df.year == y].sample(min(400, int((df.year == y).sum())), random_state=S.SEED).iterrows():
            px = prices.get(rr.tic)
            if px is None:
                continue
            i = px.index.searchsorted(pd.Timestamp(rr.t), side="right") - 1
            a, c = px["adjclose"].iloc[i], px["close"].iloc[i]
            if a == a and c:
                vals.append(a / c)
        if vals:
            ratios[y] = {"median": VA.r(np.median(vals)), "p10": VA.r(np.percentile(vals, 10)), "n": len(vals)}
    q["old_mcap_understatement_adj_over_close"] = ratios
    # Listingo pradžios patikra: 8-A12B data vs pirmasis kainos mėnuo (IPO po 2012)
    chk = []
    for cik, info in uni.items():
        t = tick_of.get(cik)
        if t not in prices:
            continue
        iv = info["intervals"][0]
        if iv["start_conf"] == "8-A12B" and iv["start"] >= "2013-01-01":
            d = (prices[t].index[0].date() - dt.date.fromisoformat(iv["start"])).days
            chk.append(d)
    if chk:
        a = np.abs(np.array(chk))
        q["listing_start_vs_first_price"] = {"n": len(chk), "within_92d": VA.r((a <= 92).mean()), "within_365d": VA.r((a <= 365).mean()),
                                             "median_abs_days": float(np.median(a))}
    # Kainų istorija prasideda gerokai po listingo (galimas tickerio pasikeitimas / trūkstama istorija)
    late = 0
    for cik, info in uni.items():
        t = tick_of.get(cik)
        if t in prices and info["intervals"]:
            s0 = dt.date.fromisoformat(info["intervals"][0]["start"])
            if prices[t].index[0].date() > max(s0, dt.date(2010, 1, 1)) + dt.timedelta(days=730):
                late += 1
    q["price_history_starts_2y_after_listing"] = late
    q["quarterly_feasibility"] = quarterly
    return q


def holdout_decision(H, W):
    """Iš anksto užregistruotos sprendimo taisyklės (v2/holdout_protocol.json → decision_rules)."""
    p = H.get("primary") or {}
    m = (p.get("metrics") or {}).get("gbm") or {}
    b = p.get("bootstrap_gbm_vs_size") or {}
    rb = p.get("random_baseline") or {}
    c1 = (b.get("auc_diff_mean") or 0) > 0 and ((b.get("auc_diff_ci95") or [-1])[0] or -1) > 0
    c2 = (m.get("size_neutral_auc") or 0) >= 0.55
    c3 = (m.get("p_at_30") or 0) > (rb.get("p_at_30_p97_5") or 1)
    cal = ((p.get("calibration") or {}).get("per_year") or {}).get(S.HOLDOUT_YEAR) or {}
    wf_ok = bool((W.get("calibration") or {}).get("show_probabilities"))
    return {"auc_beats_size_with_ci": c1, "size_neutral_auc_ge_055": c2, "p30_beats_random_97_5": c3,
            "model_adds_value_beyond_size": bool(c1 and c2 and c3),
            "show_probabilities": bool(wf_ok and (cal.get("bss") or -1) > 0), "holdout_bss": cal.get("bss"), "walk_forward_calibration_ok": wf_ok}


def summarize_for_site(res):
    """Trumpa santrauka svetainei (public/model_validation.json) – tik agreguoti skaičiai."""
    wf = res.get("walk_forward", {})
    m = wf.get("metrics", {})
    pick = lambda k: {x: m.get(k, {}).get(x) for x in ("auc", "pr_auc", "size_neutral_auc", "p_at_30", "p_at_30_ci95", "base", "n")}
    out = {"generated_at": res.get("finished"), "data_version": res.get("data_version"), "config_hash": res.get("config_hash"),
           "method": "3 m. embargo walk-forward, testas 2017–2021, istorinė SEC visata (su vėliau išbrauktomis įmonėmis, kurios turi kainas)",
           "gbm": pick("gbm"), "logit": pick("logit"), "size_only": pick("size"), "random": wf.get("random_baseline"),
           "gbm_minus_size": wf.get("bootstrap_gbm_vs_size"), "show_probabilities": (wf.get("calibration") or {}).get("show_probabilities", False),
           "unpriced_share": (wf.get("sensitivity") or {}).get("rows_unpriced_eligible"),
           "old_version": {"auc": "0.643–0.654", "p_at_30": "17.3–21.3 %", "note": "be embargo, tik šiandien listinguojamos įmonės"},
           "limitations": ["Išbrauktų įmonių be kainų istorijos grąžos nežinomos (jautrumo analizė atskirai)",
                           "Biržos pavadinimas istoriškai nežinomas: visata = JAV nacionalinės biržos",
                           "Modelio architektūra sukurta matant 2017–2021 m. rezultatus"]}
    if res.get("holdout"):
        h = res["holdout"]["primary"]["metrics"]
        out["holdout_2022"] = {k: {x: h.get(k, {}).get(x) for x in ("auc", "size_neutral_auc", "p_at_30", "p_at_30_ci95", "base", "n")} for k in ("gbm", "logit", "size", "random")}
        out["holdout_2022"]["decision"] = res["holdout"].get("decision")
        out["show_probabilities"] = bool((res["holdout"].get("decision") or {}).get("show_probabilities"))
    return out


def main():
    os.makedirs(S.WORK, exist_ok=True)
    os.makedirs(S.OUT, exist_ok=True)
    g = G.Guards()
    cfg = RG.config()
    res = {"started": RG.now(), "config_hash": RG.config_hash(cfg), "config": cfg, "env": RG.environment(),
           "holdout_enabled": S.HOLDOUT_ENABLED, "status": "running"}
    today = dt.date.today()
    try:
        # 1. Šaltiniai ir versijos
        man = {"companyfacts": SRC.download(S.SEC_COMPANYFACTS, os.path.join(S.WORK, "companyfacts.zip")),
               "submissions": SRC.download(S.SEC_SUBMISSIONS, os.path.join(S.WORK, "submissions.zip")),
               "company_tickers_exchange": SRC.download("https://www.sec.gov/files/company_tickers_exchange.json",
                                                        os.path.join(S.WORK, "company_tickers_exchange.json"))}
        log("šaltiniai:", {k: (v["bytes"], v["sha256"][:12]) for k, v in man.items()})
        old_ciks = old_universe(man["company_tickers_exchange"]["path"])
        # 2. Istorinė visata
        with zipfile.ZipFile(man["companyfacts"]["path"]) as z:
            cf_ciks = [int(n[3:13]) for n in z.namelist() if n.startswith("CIK") and n.endswith(".json")]
        uni_all = UV.classify_all(man["submissions"]["path"], cf_ciks, today, S.NATIONAL_EXCHANGES, log)
        log(f"companyfacts CIK: {len(cf_ciks)}, su submissions: {len(uni_all)}")
        lo, hi = dt.date(min(S.SNAPSHOT_YEARS), 12, 31), dt.date(max(S.SNAPSHOT_YEARS), 12, 31)
        uni = {c: i for c, i in uni_all.items() if i["ever_listed"] and any(
            dt.date.fromisoformat(iv["start"]) <= hi and (iv["end"] is None or dt.date.fromisoformat(iv["end"]) > lo) for iv in i["intervals"])}
        log(f"kada nors biržoje: {sum(1 for i in uni_all.values() if i['ever_listed'])}, aktualu 2012–2022: {len(uni)}")
        # 3. Finansinės ataskaitos
        facts = DS.build_facts(man["companyfacts"]["path"], list(uni), log)
        log(f"XBRL eilutės: {len(facts)}")
        # 4. Kainos
        tick_of = {}
        for c in uni:
            t, _ = PR.pick_ticker(uni[c], S.NATIONAL_EXCHANGES)
            tick_of[c] = t
        tickers = sorted({t for c, t in tick_of.items() if t and c in facts})
        prices = PR.download_monthly(["SPY", "IWM"] + tickers, log=log)
        bench = {"IWM": prices.pop("IWM", None), "SPY": prices.get("SPY")}
        spy = prices.pop("SPY", None)
        price_hash = PR.panel_hash(prices)
        man["yahoo_prices"] = {"source": "yfinance monthly, auto_adjust=False, actions=True", "tickers_requested": len(tickers) + 2,
                               "tickers_received": len(prices), "sha256": price_hash, "downloaded_at": RG.now(),
                               "yfinance": res["env"]["packages"].get("yfinance")}
        res["manifest"] = man
        res["data_version"] = SRC.data_version({k: v for k, v in man.items() if k != "yahoo_prices"}) + "-" + price_hash[:8]
        cutoff = DS.data_cutoff(today)
        log(f"kainos: {len(prices)}; duomenų versija {res['data_version']}; paskutinis pilnas mėnuo {cutoff.date()}")
        G.data_version_known(g, man, price_hash)
        G.price_not_future(g, prices, cutoff)
        G.price_reference(g, prices)
        G.monthly_alignment(g, prices)
        # 5. Duomenų rinkinys
        df, unp, diag = DS.build_rows(facts, prices, uni, tick_of, spy, old_ciks, today, log)
        G.no_duplicates(g, df, name="su kainomis")
        G.no_duplicates(g, unp, name="be kainų")
        G.label_windows_closed(g, df, cutoff)
        G.point_in_time(g, facts, prices, spy, df)
        G.price_index_before_t(g, prices, df)
        G.missing_critical(g, df)
        lab16 = df[df.y3.notna() & (df.year <= 2016)]
        X16, _ = MM.matrix(lab16)
        G.reproducible(g, MM._models()["gbm"], X16, lab16.y3.astype(int))
        df.to_pickle(os.path.join(S.WORK, "rows.pkl"))
        unp.to_pickle(os.path.join(S.WORK, "unpriced.pkl"))
        quarterly = DS.quarterly_feasibility(facts, uni)
        res["data_quality"] = data_quality(uni, facts, tick_of, prices, df, unp, diag, quarterly)
        log("duomenų kokybė – baigta")
        # 6. Walk-forward su embargo
        years = S.CAL_ONLY_YEARS + S.WF_TEST_YEARS
        oos_all, models = VA.walk_forward(df, years, g)
        wf = oos_all[oos_all.year.isin(S.WF_TEST_YEARS)]
        W = {"metrics": {k: VA.metrics(wf, f"p_{k}") for k in VA.KINDS}, "random_baseline": VA.random_baseline(wf),
             "bootstrap_gbm_vs_size": VA.bootstrap_diff(wf, "p_gbm", "p_size"), "bootstrap_logit_vs_size": VA.bootstrap_diff(wf, "p_logit", "p_size"),
             "benchmarks": VA.benchmarks(wf, bench), "company_overlap": VA.company_overlap(df, S.WF_TEST_YEARS),
             "train_test": {int(y): {"train_years": g_.train_years.iloc[0], "n_train": int(g_.n_train.iloc[0]), "n_test": int(len(g_))} for y, g_ in oos_all.groupby("year")}}
        gp = VA.group_purged(df, S.WF_TEST_YEARS, g)
        W["group_purged_gbm"] = VA.metrics(gp, "p_gbm") if len(gp) else None
        old = VA.walk_forward_old_splits(df, g)
        W["old_splits_on_v2_data_gbm"] = {"auc": VA.r(VA._auc(old.y3, old.p_gbm)), "p_at_30": VA.r(VA.topk(old, "p_gbm", 30).y3.mean()), "n": int(len(old))} if len(old) else None
        wo = wf[wf.in_old_universe]
        W["embargo_on_old_universe_subset_gbm"] = {"auc": VA.r(VA._auc(wo.y3, wo.p_gbm)), "p_at_30": VA.r(VA.topk(wo, "p_gbm", 30).y3.mean()), "n": int(len(wo))}
        W["calibration"] = VA.calibrate(oos_all, S.WF_TEST_YEARS, "p_gbm")
        W["calibration_logit"] = VA.calibrate(oos_all, S.WF_TEST_YEARS, "p_logit")
        W["sensitivity"] = VA.sensitivity(wf, models, unp, S.WF_TEST_YEARS)
        res["walk_forward"] = W
        oos_all.to_pickle(os.path.join(S.WORK, "oos.pkl"))
        log("walk-forward:", {k: (W["metrics"][k]["auc"], W["metrics"][k]["p_at_30"]) for k in VA.KINDS})
        # 7. 2022 holdout (vienkartinis, pagal protokolą)
        if S.HOLDOUT_ENABLED:
            ph = G.holdout_protocol(g, S.HOLDOUT_PROTOCOL, RG.load_log(), res["config_hash"])
            H = {"protocol_sha": ph}
            for name, tmax in (("primary", S.HOLDOUT_TRAIN_MAX), ("strict", S.HOLDOUT_STRICT_TRAIN_MAX)):
                ho, hm = VA.holdout(df, tmax, g, f"holdout-{name}")
                if not len(ho):
                    H[name] = {"available": False}
                    continue
                part = {"train_years": ho.train_years.iloc[0], "metrics": {k: VA.metrics(ho, f"p_{k}") for k in VA.KINDS},
                        "random_baseline": VA.random_baseline(ho), "benchmarks": VA.benchmarks(ho, bench),
                        "by_mcap": {k: VA.by_group(ho, f"p_{k}", "mcap_b", VA.MCAP_BUCKETS) for k in ("gbm", "size")},
                        "by_sector": {k: VA.by_group(ho, f"p_{k}", "sector") for k in ("gbm", "size")}}
                if name == "primary":
                    cal_src = pd.concat([oos_all[oos_all.year <= S.HOLDOUT_TRAIN_MAX], ho.assign(year=S.HOLDOUT_YEAR)])
                    part["calibration"] = VA.calibrate(cal_src, [S.HOLDOUT_YEAR], "p_gbm")
                    part["sensitivity"] = VA.sensitivity(ho, hm, unp, [S.HOLDOUT_YEAR])
                    part["bootstrap_gbm_vs_size"] = VA.bootstrap_diff(ho, "p_gbm", "p_size")
                H[name] = part
                ho.to_pickle(os.path.join(S.WORK, f"holdout_{name}.pkl"))
            H["decision"] = holdout_decision(H, W)
            res["holdout"] = H
            log("holdout:", {k: (H["primary"]["metrics"][k]["auc"], H["primary"]["metrics"][k]["p_at_30"]) for k in VA.KINDS})
        res["status"] = "ok"
    except G.GuardError as e:
        res["status"] = "guard_failed"
        res["error"] = str(e)
        log(str(e))
    except Exception as e:
        res["status"] = "error"
        res["error"] = f"{type(e).__name__}: {e}"
        traceback.print_exc()
    res["guards"] = g.results
    res["finished"] = RG.now()
    res["runtime_s"] = int(time.time() - T0)
    with open(os.path.join(S.OUT, "results.json"), "w") as fh:
        json.dump(res, fh, ensure_ascii=False, default=str)
    entry = {k: res.get(k) for k in ("started", "finished", "status", "error", "config_hash", "data_version", "holdout_enabled", "runtime_s", "env", "config", "guards")}
    entry["manifest"] = res.get("manifest")
    entry["metrics_walk_forward"] = {k: {x: v.get(x) for x in ("auc", "pr_auc", "size_neutral_auc", "p_at_10", "p_at_30", "p_at_30_ci95", "top10pct_precision", "base", "n")}
                                     for k, v in ((res.get("walk_forward") or {}).get("metrics") or {}).items()}
    entry["train_test"] = (res.get("walk_forward") or {}).get("train_test")
    if res.get("holdout"):
        entry["holdout"] = {"protocol_sha": res["holdout"].get("protocol_sha"),
                            "primary": {k: {x: v.get(x) for x in ("auc", "pr_auc", "p_at_10", "p_at_30", "base", "n")}
                                        for k, v in res["holdout"]["primary"].get("metrics", {}).items()}}
    RG.append(entry)
    if res["status"] == "ok":
        os.makedirs("public", exist_ok=True)
        with open("public/model_validation.json", "w") as fh:
            json.dump(summarize_for_site(res), fh, ensure_ascii=False, indent=1, default=str)
        from . import report
        report.write_all(res)
    log("BŪSENA:", res["status"])
    s = json.dumps({k: res.get(k) for k in ("status", "data_version", "config_hash")}, default=str)
    print("V2_RESULT", s, flush=True)
    sys.exit(0 if res["status"] == "ok" else 1)


if __name__ == "__main__":
    main()
