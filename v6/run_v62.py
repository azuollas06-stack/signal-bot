"""InvestAI V6.2 – požymių profiliavimas (savininko patvirtinta 2026-12-06). BE modelių mokymo, BE tikslų, BE hiperparametrų.

  python -m v6.run_v62        # Form 4 – work_f4/ (v6.form4), FRED – work_fred/ (v6.fred), FS&Notes – work_fsn/

Kohortos – tik kūrimo 2012–2021 (H1 2023/2024 ir 2022 neliečiamos). Tikslai neskaičiuojami (V4 biz_label šiame procese išjungtas).
Rezultatai: out_v6/stage2/ (results.json, feature_registry_v6.json, feature_set_v6.json + .sha256). Užšaldytas rinkinys neperrašomas.
"""
import datetime as dt
import json
import os
import sys
import time
import traceback

import numpy as np
import pandas as pd

from v2 import guards as G2
from v2 import registry as RG2
from v2 import universe as UV
from v3 import dataset as DS
from v3 import features as FT3
from v3 import settings as S3
from v4 import features_v4 as F4M
from v4 import run_v4 as R4
from v4 import size_groups as G4
from v5 import data_sources as DSR
from v5 import event_features as EF
from v5 import events_8k as E8
from v5 import features_v5 as F5
from v5 import fin_class as FC
from v5 import fsn_concentration as FSN
from v5 import quarterly as QF
from v5.run_stage2 import YEARS, truncate_facts, unpriced_rows

from . import dm_check as DMC
from . import features_v6 as FV
from . import form4 as F4
from . import fred as FR
from . import nt_filings as NT
from . import profile as P
from . import registry as RG

T0 = time.time()
OUT = os.path.join(os.getenv("V6_OUT", "out_v6"), "stage2")
FSN_DIR = os.getenv("V5_FSN_DIR", "work_fsn")
F4_DIR = os.getenv("V6_F4_DIR", "work_f4")
FRED_DIR = os.getenv("V6_FRED_DIR", "work_fred")
SIC_HIST = "out_v5/stage44/sic_hist.json"
FROZEN = os.path.join(OUT, "feature_set_v6.json")
LABEL_LIKE = {"biz_g4", "biz_ratio", "y3x36", "y5x36", "y10x60", "r36", "r60", "r84", "exit36_type", "exit_in_36m", "exit_in_60m",
              "exit_type_36m", "exit_type_60m", "status_now", "distress36", "bk36", "severe36", "r2x36", "r5x60", "r10x84", "biz25", "quality_next"}


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


r4 = P.r4


def section(res, name, fn):
    t = time.time()
    try:
        res[name] = fn()
        res[name]["_status"] = "ok"
    except Exception as e:
        res[name] = {"_status": "error", "error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc()[-2500:]}
        log(name, "KLAIDA", res[name]["error"])
        print(res[name]["traceback"], flush=True)
    res[name]["_seconds"] = round(time.time() - t)
    log(name, res[name]["_status"])


def build_panel(D, today, g):
    """Kūrimo kohortų požymių lentelė (su kainomis ir be) – kaip V5 2 etapas, bet BE tikslų."""
    years = [dt.date(y, 12, 31) for y in YEARS]
    df, _, _ = DS.build_rows(D["facts"], D["prices"], D["uni"], D["tick_of"], D["bench"].get("SPY"), D["bench"], D["old_ciks"],
                             years, today, log, with_labels=False)
    df = R4.enrich(df, D, None, True)
    dfu = unpriced_rows(D["facts"], D["uni"], D["prices"], D["tick_of"], YEARS, log)
    dfu = R4.enrich(dfu.drop(columns=["_iv"]), D, None, False)
    for frame in (df, dfu):
        ext = [F5.extra5(D["facts"][int(c)], dt.date.fromisoformat(t), r) for c, t, r in zip(frame.cik, frame.t, frame.to_dict("records"))]
        for k, v in pd.DataFrame(ext, index=frame.index).items():
            frame[k] = v
        frame["accel"] = frame.accel.where(frame.g0.notna() & frame.g1.notna())
        frame["gm_up"] = frame.gm_up.where(frame.gm_stab.notna())
    log(f"eilučių: su kainomis {len(df)}, be kainų {len(dfu)}")
    ev = E8.parse_zip(D["man"]["submissions"]["path"], sorted(set(df.cik) | set(dfu.cik)), log)
    for frame in (df, dfu):
        E = EF.compute(ev, frame[["cik", "t"]])
        for k in E.columns:
            frame[k] = E[k].values
    import glob
    fsn_files = sorted(glob.glob(os.path.join(FSN_DIR, "**", "fsn_conc_*.csv.gz"), recursive=True))
    if fsn_files:
        filings = pd.concat([pd.read_csv(p, parse_dates=["filed", "period"]) for p in fsn_files], ignore_index=True).drop_duplicates("adsh")
    else:
        filings = pd.DataFrame(columns=["cik", "adsh", "form", "filed", "period", "rev_top1_pct", "rev_n_ge10", "rev_named_sum",
                                        "rev_unnamed_max", "ar_top1_pct", "disclosure", "any_conc_item"])
    for frame in (df, dfu):
        C = FSN.features(filings, frame[["cik", "t"]])
        for k in C.columns:
            frame[k] = C[k].values
        frame["conc_disclosed"] = (frame.conc_status == "disclosed").astype(float)
        frame["conc_no_disclosure"] = (frame.conc_status == "filed_no_disclosure").astype(float)
    dfu["priced"], df["priced"] = 0, 1
    allu = G4.add_groups(pd.concat([df, dfu], ignore_index=True))
    drop = sorted(LABEL_LIKE & set(allu.columns))
    allu = allu.drop(columns=drop)
    g.check("tikslai neskaičiuoti / nepalikti lentelėje", not (LABEL_LIKE & set(allu.columns)), {"dropped": drop})
    g.check("tik kūrimo kohortos 2012–2021 (H1 ir 2022 neliečiamos)", int((allu.year > 2021).sum()) == 0 and int((allu.year < 2012).sum()) == 0)
    G2.no_duplicates(g, allu, ("cik", "year"), "V6.2 lentelė")
    return allu, ev, filings, {"fsn_files": len(fsn_files), "fsn_filings": int(len(filings)), "8k_filings": int(len(ev)),
                               "dropped_no_mcap": allu.attrs.get("dropped_no_mcap"), "dropped_absurd": allu.attrs.get("dropped_absurd_mcap")}


def main():
    os.makedirs(OUT, exist_ok=True)
    if os.path.exists(FROZEN):
        print(f"{FROZEN} jau egzistuoja – užšaldytas rinkinys neperrašomas", flush=True)
        return 2
    today = dt.date.today()
    env = RG2.environment()
    g = G2.Guards()
    res = {"stage": "V6.2", "started": dt.datetime.now(dt.timezone.utc).isoformat(), "code_commit": env.get("git_sha"), "years": YEARS,
           "no_training": True, "no_targets": True, "thresholds": {k: getattr(P, k) for k in (
               "PSI_BINS", "PSI_MODERATE", "PSI_MAJOR", "COVERAGE_JUMP_PP", "POST_BREAK_PRE_COVERAGE", "RHO_CLUSTER", "RHO_DUPLICATE",
               "MIN_PAIRS", "PROBE_FLAG", "MIN_COVERAGE", "LOGIT_COVERAGE")}, "rules": P.RULES}
    # tikslų skaičiavimas šiame procese išjungtas (V4 enrich kviečia biz_label – tai būsimų pajamų etiketė)
    F4M.biz_label = lambda *a, **k: None
    F5.extend_xbrl()
    FV.extend_xbrl()
    D = R4.load(today, g)
    res["data_version"] = "v6s2-" + D["data_version"]
    res["sources_v6_registry_problems"] = DSR.problems(DSR.load(os.path.join(os.path.dirname(__file__), "data_sources_v6.json")))
    g.check("V6 šaltinių registras nuoseklus", not res["sources_v6_registry_problems"], res["sources_v6_registry_problems"], fatal=False)
    allu, ev, filings, info = build_panel(D, today, g)
    res["panel"] = info | {"rows": int(len(allu)), "priced": int(allu.priced.sum()), "companies": int(allu.cik.nunique()),
                           "by_year": {int(y): [int(len(x)), int(x.priced.sum())] for y, x in allu.groupby("year")}}
    log("lentelė:", res["panel"])

    # ---------------- papildomi stulpeliai: ketvirtiniai, finansų klasė, istorinis SIC, listingas šiandien
    Q = pd.DataFrame([QF.features(D["facts"].get(int(c)), dt.date.fromisoformat(t))[0] for c, t in zip(allu.cik, allu.t)], index=allu.index)
    for k in Q:
        allu[k] = Q[k]
    allu["fin_class"] = [FC.classify(s)["class"] for s in allu.sic]
    hist = json.load(open(SIC_HIST))["companies"] if os.path.exists(SIC_HIST) else {}
    sh = [FV.sic_at(hist, c, t, s) for c, t, s in zip(allu.cik, allu.t, allu.sic)]
    allu["sic_hist"], allu["sic_hist_source"] = [x[0] for x in sh], [x[1] for x in sh]
    allu["sector_hist"] = [S3.sector_of_sic(x) for x in allu.sic_hist]
    allu["listed_now"] = [float(UV.listing_at(D["uni"].get(int(c)) or {}, today)[0]) for c in allu.cik]
    pf = []
    for c, t in zip(allu.cik, allu.t):
        x = FT3.known(((D["facts"].get(int(c)) or {}).get("inst") or {}).get("public_float"), dt.date.fromisoformat(t), 600)
        pf.append(x[1] if x and x[1] > 0 else np.nan)
    allu["public_float"] = pf
    allu["pfq"] = allu.groupby("year").public_float.transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False))
    res["sic_hist_source"] = allu.sic_hist_source.value_counts().to_dict()

    # ---------------- V6 nauji požymiai
    t1 = time.time()
    fund, prov_smp = [], {}
    for i, (c, t) in enumerate(zip(allu.cik, allu.t)):
        f, prov = FV.fund_features(D["facts"].get(int(c)), dt.date.fromisoformat(t))
        fund.append(f)
        if i % 97 == 0 and len(prov_smp) < 200:
            prov_smp[f"{int(c)}|{t}"] = prov
    for k, v in pd.DataFrame(fund, index=allu.index).items():
        allu[k] = v
    log("nauji finansiniai", round(time.time() - t1))
    spy = D["bench"].get("SPY")
    mk = []
    for _, r in allu.iterrows():
        if r.priced == 1 and isinstance(r.tic, str):
            mk.append(FV.market_features(D["facts"].get(int(r.cik)), D["prices"].get(r.tic), r.t, r.mcap, spy, r.to_dict()))
        else:
            mk.append({k: None for k in FV.MARKET_NEW})
    for k, v in pd.DataFrame(mk, index=allu.index).items():
        allu[k] = pd.to_numeric(v, errors="coerce")
    pr = allu.priced == 1
    X = FV.cross_sectional(allu[pr])
    for k in X:
        allu[k] = np.nan
        allu.loc[pr, k] = X[k]
    I = FV.interactions(allu)
    for k in I:
        allu[k] = I[k]
    nt, seen = NT.parse_zip(D["man"]["submissions"]["path"], sorted(set(allu.cik.astype(int))))
    N = NT.features(nt, seen, allu[["cik", "t"]])
    for k in N:
        allu[k] = N[k]
    log("rinka, sąveikos, NT – baigta")

    # ---------------- Form 4
    f4 = {"available": False}
    if os.path.exists(os.path.join(F4_DIR, "form345_provenance.json")):
        f4f, f4t, f4p = F4.load(F4_DIR)
        ok_q = [q["quarter"] for q in f4p["quarters"] if q.get("status") == "ok"]
        start = min(ok_q) if ok_q else "2010q1"
        data_start = dt.date(int(start[:4]), 3 * int(start[-1]) - 2, 1)
        Fx = F4.features(f4f, f4t, allu[["cik", "t", "public_float"]], data_start)
        for k in Fx:
            allu[k] = Fx[k]
        f4 = {"available": True, "data_start": data_start.isoformat(), "quarters_ok": len(ok_q), "quarters_total": len(f4p["quarters"]),
              "quarters_failed": {q["quarter"]: q.get("status") for q in f4p["quarters"] if q.get("status") != "ok"},
              "filings": int(len(f4f)), "transactions": int(len(f4t)), "buys": int((f4t.kind == "buy").sum()), "sells": int((f4t.kind == "sell").sum()),
              "provenance": f4p}
    else:
        for k in F4.FEATURES:
            allu[k] = np.nan
    # ---------------- FRED
    fr = {"available": False}
    if os.path.exists(os.path.join(FRED_DIR, "fred_meta.json")):
        meta = json.load(open(os.path.join(FRED_DIR, "fred_meta.json")))
        obs = pd.read_csv(os.path.join(FRED_DIR, "fred_obs.csv.gz"), dtype={"realtime_start": str, "realtime_end": str, "date": str})
        per = FR.features_for_dates(obs, meta["series"], sorted(set(allu.t)))
        for k in FR.FEATURES:
            allu[k] = [per[t]["features"][k] for t in allu.t]
        fr = {"available": True, "meta": meta, "by_date": per}
    else:
        for k in FR.FEATURES:
            allu[k] = np.nan
    log("Form 4, FRED – baigta")

    reg = RG.build()
    missing_cols = [f for f in reg if f not in allu]
    for f in missing_cols:
        allu[f] = np.nan
    feats = list(reg)
    for f in feats:
        allu[f] = pd.to_numeric(allu[f], errors="coerce")
    allu = allu.copy()                                   # be fragmentacijos
    res["missing_columns_in_panel"] = missing_cols
    res["registry_size"] = len(reg)
    res["registry_by_origin"] = pd.Series([r["origin"] for r in reg.values()]).value_counts().to_dict()
    os.makedirs("work_v6", exist_ok=True)
    panel_path = os.path.join("work_v6", "v62_panel.csv.gz")
    allu.drop(columns=[c for c in allu.columns if c.startswith("_")], errors="ignore").to_csv(panel_path, index=False)
    res["panel"]["panel_sha256"] = __import__("hashlib").sha256(open(panel_path, "rb").read()).hexdigest()
    priced = allu[allu.priced == 1]
    market_kinds = {f for f, r in reg.items() if r["kind"] == "market"}

    # ================= 1. Aprėptis
    def cov():
        nonfin = allu[allu.fin_class == "non_financial"]
        out = {"overall": P.coverage(allu, feats), "non_financial": P.coverage(nonfin, feats),
               "priced_rows_only": P.coverage(priced, feats),
               "by_year": P.coverage_by(allu, feats, "year"), "by_priced": P.coverage_by(allu, feats, "priced"),
               "by_size_quintile_mixed": P.coverage_by(allu, feats, "szq"), "by_public_float_quintile": P.coverage_by(allu, feats, "pfq"),
               "by_sector_hist": P.coverage_by(allu, feats, "sector_hist"), "by_fin_class": P.coverage_by(allu, feats, "fin_class"),
               "row_counts": {"by_year": allu.year.value_counts().sort_index().to_dict(), "by_sector_hist": allu.sector_hist.value_counts().to_dict(),
                              "by_pfq_missing": int(allu.pfq.isna().sum())}}
        # rinkos požymiams aprėptis – tarp kainuotų eilučių (be kainų – pagal apibrėžimą nėra)
        out["dev_coverage_for_rules"] = {f: (out["priced_rows_only"][f] if f in market_kinds else out["overall"][f]) for f in feats}
        return out
    section(res, "coverage", cov)
    cov_dev = (res["coverage"] or {}).get("dev_coverage_for_rules") or {}

    # ================= 2. PSI ir struktūriniai lūžiai
    def psi():
        nm = [f for f in feats if f not in market_kinds and not reg[f].get("cross_sectional_constant")]
        out = P.psi_profile(allu, nm)
        out.update(P.psi_profile(priced, sorted(market_kinds)))
        out_c = {f: {"coverage_by_year": {int(y): r4(x[f].notna().mean()) for y, x in allu.groupby("year")},
                     "note": "konstanta skerspjūvyje – PSI neprasmingas; žr. reikšmes pagal datą"} for f in feats if reg[f].get("cross_sectional_constant")}
        return {"features": out, "constant_cross_section": out_c}
    section(res, "psi", psi)
    psi_prof = (res["psi"] or {}).get("features") or {}

    # ================= 3. Spearman klasteriai
    def corr():
        order = feats
        nc = [f for f in feats if not reg[f].get("cross_sectional_constant")]
        primary = P.spearman_clusters(priced, nc, order, cov_dev)
        unp = P.spearman_clusters(allu[allu.priced == 0], [f for f in nc if f not in market_kinds], order, cov_dev)
        return {"primary_priced_all_features": primary, "unpriced_non_market": unp}
    section(res, "correlation", corr)

    # ================= 4. Atrankos zondai
    def probes():
        labels = {"priced_vs_unpriced": ("priced", pd.Series(True, index=allu.index)),
                  "listed_now_all": ("listed_now", pd.Series(True, index=allu.index)),
                  "listed_now_priced": ("listed_now", allu.priced == 1)}
        fs = [f for f in feats if not reg[f].get("cross_sectional_constant")]
        out = P.selection_probes(allu, fs, labels)
        return {"features": out, "base_rates": {"priced": r4(allu.priced.mean()), "listed_now_all": r4(allu.listed_now.mean()),
                                                 "listed_now_priced": r4(priced.listed_now.mean()),
                                                 "listed_now_unpriced": r4(allu[allu.priced == 0].listed_now.mean())},
                "note": "Vienmačiai, metų viduje (svertinis); kryptis nesvarbi. Daugiamatis zondas reikalautų modelio mokymo – V6.2 nedaromas."}
    section(res, "selection", probes)

    # ================= 5. PIT testai
    pit_fail = set()

    def pit():
        out = {}
        smp = allu.sample(min(400, len(allu)), random_state=62)
        diffs = {}
        for c, t in zip(smp.cik, smp.t):
            s = D["facts"].get(int(c))
            a, _ = FV.fund_features(s, t)
            b, _ = FV.fund_features(truncate_facts(s, dt.date.fromisoformat(t)) if s else s, t)
            for k in a:
                x, y = a[k], b[k]
                if (x is None) != (y is None) or (x is not None and abs(x - y) > 1e-9 * max(1, abs(x))):
                    diffs[k] = diffs.get(k, 0) + 1
        out["fund_new_truncated_facts"] = {"sample": len(smp), "diffs": diffs}
        pit_fail.update(diffs)
        smp = priced.sample(min(300, len(priced)), random_state=63)
        diffs = {}
        for _, r in smp.iterrows():
            px = D["prices"].get(r.tic)
            if px is None:
                continue
            cut = pd.Timestamp(r.t)
            s = D["facts"].get(int(r.cik))
            a = FV.market_features(s, px, r.t, r.mcap, spy, r.to_dict())
            b = FV.market_features(truncate_facts(s, dt.date.fromisoformat(r.t)), px[px.index <= cut], r.t, r.mcap,
                                   spy[spy.index <= cut] if spy is not None else None, r.to_dict())
            for k in a:
                x, y = a[k], b[k]
                if (x is None) != (y is None) or (x is not None and abs(x - y) > 1e-9 * max(1, abs(x))):
                    diffs[k] = diffs.get(k, 0) + 1
        out["market_new_truncated_prices_and_facts"] = {"sample": len(smp), "diffs": diffs}
        pit_fail.update(diffs)
        # skerspjūvis: vėlesnių metų eilutės nekeičia ankstesnių procentilių
        base = FV.cross_sectional(priced)
        fake = priced.copy()
        fake["t"] = "2099-12-31"
        fake["ev_ebit"] = fake.ev_ebit.sample(frac=1, random_state=1).values
        both = FV.cross_sectional(pd.concat([priced, fake], ignore_index=False).reset_index(drop=True))
        same = all(np.allclose(base[k].fillna(-9).values, both[k].iloc[:len(priced)].fillna(-9).values) for k in base)
        out["cross_sectional_future_rows_invariance"] = {"ok": bool(same)}
        if not same:
            pit_fail.update(FV.CROSS_NEW)
        # NT
        smp = allu.sample(min(400, len(allu)), random_state=64)
        a = NT.features(nt, seen, smp[["cik", "t"]])
        b = pd.concat([NT.features(nt[nt.filing_date <= pd.Timestamp(t)], seen, smp.loc[[i], ["cik", "t"]]) for i, t in zip(smp.index, smp.t)])
        d_nt = {k: int((~np.isclose(a[k].fillna(-1), b.loc[a.index, k].fillna(-1))).sum()) for k in NT.FEATURES}
        out["nt_truncated"] = {"sample": len(smp), "diffs": d_nt}
        pit_fail.update(k for k, v in d_nt.items() if v)
        # Form 4
        if f4["available"]:
            smp = allu.sample(min(300, len(allu)), random_state=65)
            a = F4.features(f4f, f4t, smp[["cik", "t", "public_float"]], dt.date.fromisoformat(f4["data_start"]))
            b = pd.concat([F4.features(f4f[f4f.filing_date <= pd.Timestamp(t)], f4t[f4t.filing_date <= pd.Timestamp(t)],
                                       smp.loc[[i], ["cik", "t", "public_float"]], dt.date.fromisoformat(f4["data_start"])) for i, t in zip(smp.index, smp.t)])
            d4 = {k: int((~np.isclose(a[k].fillna(-1), b.loc[a.index, k].fillna(-1))).sum()) for k in F4.FEATURES}
            out["form4_truncated"] = {"sample": len(smp), "diffs": d4,
                                      "transactions_after_t_used": 0}
            pit_fail.update(k for k, v in d4.items() if v)
        # FRED
        if fr["available"]:
            bad = 0
            for t, x in fr["by_date"].items():
                for sid, p in (x.get("provenance") or {}).items():
                    if p.get("obs_date") and (p["obs_date"] > t or (p.get("vintage_start") or "") > t):
                        bad += 1
            out["fred_vintage_le_t"] = {"dates": len(fr["by_date"]), "violations": bad}
            if bad:
                pit_fail.update(FR.FEATURES)
        # istorinis SIC
        out["sic_hist"] = {"10k_header_le_t": int((allu.sic_hist_source == "10k_header_le_t").sum()),
                           "current_sic_fallback": int((allu.sic_hist_source == "current_sic_fallback").sum()),
                           "differs_from_current": int((allu.sic_hist.astype(str) != allu.sic.astype(str)).sum())}
        # esami V5 požymiai – pakartotinė patikra šiame duomenų variante
        smp = allu.sample(min(150, len(allu)), random_state=66)
        dq, dx = 0, 0
        for _, r in smp.iterrows():
            s = D["facts"].get(int(r.cik))
            t = dt.date.fromisoformat(r.t)
            a, _ = QF.features(s, t)
            b, _ = QF.features(QF.truncate(s or {}, t), t)
            dq += sum(1 for k in a if (a[k] is None) != (b[k] is None) or (a[k] is not None and abs(a[k] - b[k]) > 1e-9 * max(1, abs(a[k]))))
            if s:
                ea, eb = F5.extra5(s, t, r.to_dict()), F5.extra5(truncate_facts(s, t), t, r.to_dict())
                dx += sum(1 for k in ea if not (ea[k] == eb[k] or (ea[k] != ea[k] and eb[k] != eb[k])))
        out["existing_v5_recheck"] = {"sample": len(smp), "quarterly_diffs": dq, "extra5_diffs": dx}
        out["failed_features"] = sorted(pit_fail)
        g.check("V6 nauji požymiai nesikeičia pašalinus vėliau pateiktus duomenis", not pit_fail, sorted(pit_fail), fatal=False)
        return out
    section(res, "pit", pit)

    # ================= 6. DM ↔ formulės
    dm_fail = set()

    def dm():
        smp = allu[allu.fin_class != "bank"].sample(min(2000, len(allu)), random_state=67)
        cnt = {m: {} for m in DMC.METRICS}
        examples = []
        legacy = {"fcf_margin": [], "gm": [], "cash_conv": [], "sbc_rev": [], "roic": []}
        n_inputs = 0
        for _, r in smp.iterrows():
            A = FV.annual_inputs(D["facts"].get(int(r.cik)) or {}, dt.date.fromisoformat(r.t))
            if not A:
                continue
            n_inputs += 1
            cmp_ = DMC.compare(A)
            for m, x in cmp_.items():
                cnt[m][x[0]] = cnt[m].get(x[0], 0) + 1
                if x[0] != "match" and len(examples) < 25:
                    examples.append({"cik": int(r.cik), "t": r.t, "metric": m, "result": [str(v) for v in x]})
            for leg, m in (("fcf_margin", "fcf_margin"), ("gm", "gross_margin"), ("cash_conv", "cash_conversion"), ("sbc_rev", "sbc_to_revenue"),
                           ("roic", "roic_proxy")):
                a, b = r.get(leg), cmp_[m][2]
                legacy[leg].append((None if a != a else a, b))
        leg_out = {}
        for k, pairs in legacy.items():
            both = [(a, b) for a, b in pairs if a is not None and b is not None]
            only_v5 = sum(1 for a, b in pairs if a is not None and b is None)
            only_dm = sum(1 for a, b in pairs if a is None and b is not None)
            ad = [abs(a - b) for a, b in both]
            leg_out[k] = {"both": len(both), "only_legacy": only_v5, "only_dm": only_dm,
                          "agree_1e6": r4(np.mean([x <= 1e-6 * max(1, abs(b)) for x, (a, b) in zip(ad, both)])) if both else None,
                          "median_abs_diff": r4(np.median(ad)) if ad else None}
        shared_feats = {"roic_proxy": "roic_proxy", "op_margin": "operating_margin", "fcf_minus_sbc_margin": "fcf_minus_sbc",
                        "rule_of_40": "fcf_margin", "sh_return_yield": "shareholder_returns"}
        for f, m in shared_feats.items():
            if any(k != "match" for k in cnt[m]):
                dm_fail.add(f)
        return {"sample_rows": len(smp), "rows_with_inputs": n_inputs, "v6_vs_dm": cnt, "mismatch_examples": examples,
                "legacy_v5_vs_dm": leg_out, "shared_feature_map": shared_feats, "failed_features": sorted(dm_fail),
                "note": "Bankai neįtraukti (DM jiems sąmoningai nepateikia bendrų rodiklių – D5)."}
    section(res, "dm_consistency", dm)
    g.check("V6 bendros formulės sutampa su DM varikliu", not dm_fail, sorted(dm_fail), fatal=False)

    # ================= 7. Form 4 ir FRED šaltiniai
    def f4_sec():
        if not f4["available"]:
            return {"available": False}
        cols = F4.FEATURES
        return {**{k: v for k, v in f4.items() if k != "provenance"},
                "coverage_by_year": {int(y): P.coverage(x, cols) for y, x in allu.groupby("year")},
                "coverage_by_priced": {int(p): P.coverage(x, cols) for p, x in allu.groupby("priced")},
                "coverage_by_pfq": {str(q): P.coverage(x, cols) for q, x in allu.groupby("pfq")},
                "coverage_by_sector_hist": {str(s): P.coverage(x, cols) for s, x in allu.groupby("sector_hist")},
                "share_rows_with_any_buy_12m": r4((allu.f4_buy_n_12m > 0).mean()), "share_rows_with_any_sell_12m": r4((allu.f4_sell_n_12m > 0).mean()),
                "provenance_quarters": [{k: q.get(k) for k in ("quarter", "status", "bytes", "sha256", "http_last_modified", "downloaded_at", "filings",
                                                                 "transactions")} for q in f4["provenance"]["quarters"]]}
    section(res, "form4", f4_sec)

    def fred_sec():
        if not fr["available"]:
            return {"available": False}
        m = fr["meta"]
        return {"api_key_present": m.get("api_key_present"), "series": m["series"], "not_used": m.get("not_used"),
                "values_by_date": {t: x["features"] for t, x in fr["by_date"].items()},
                "provenance_by_date": {t: x["provenance"] for t, x in fr["by_date"].items()}}
    section(res, "fred", fred_sec)

    # ================= 8. Užšaldymas
    def freeze():
        probes_ = (res.get("selection") or {}).get("features") or {}
        clusters = (res.get("correlation") or {}).get("primary_priced_all_features") or {"clusters": []}
        st, sets = P.freeze(reg, pit_fail, dm_fail, cov_dev, psi_prof, clusters, probes_)
        full = {}
        for f, r in reg.items():
            pp = psi_prof.get(f) or {}
            full[f] = {**r, "coverage_dev": cov_dev.get(f), "missing_dev": r4(1 - cov_dev[f]) if cov_dev.get(f) is not None else None,
                       "max_adjacent_psi": pp.get("max_adjacent_psi"), "max_adjacent_year": pp.get("max_adjacent_year"),
                       "coverage_jumps_pp": pp.get("coverage_jumps_pp"), "post_break_only": pp.get("post_break_only"),
                       "probe": (probes_.get(f) or {}).get("probes"), **st[f]}
        reg_doc = {"version": "feature_registry_v6.2", "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                   "data_version": res["data_version"], "code_commit": res["code_commit"], "features": full}
        reg_sha = P.canonical_sha(reg_doc["features"])
        reg_doc["features_sha256"] = reg_sha
        json.dump(reg_doc, open(os.path.join(OUT, "feature_registry_v6.json"), "w"), ensure_ascii=False, indent=1, default=str)
        fs = {"version": "feature_set_v6", "frozen_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
              "stage": "V6.2", "data_version": res["data_version"], "code_commit": res["code_commit"], "dev_cohorts": YEARS,
              "rules": P.RULES, "thresholds": res["thresholds"], "registry_features_sha256": reg_sha, "sets": sets,
              "counts": {k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in sets.items()},
              "status_counts": pd.Series([x["status"] for x in st.values()]).value_counts().to_dict(),
              "policy": ("Rinkiniai – kandidatai V6.3+ eksperimentams (po atskiro patvirtinimo). profiling_only (Form 4, FRED) – ne modelio "
                         "požymiai. Pakeitimai – tik nauja versija ir nauji eksperimentai daugkartinių testų šeimoje.")}
        sha = P.canonical_sha(fs)
        fs["sha256"] = sha
        fs["sha256_method"] = "SHA-256 kanoninio JSON (sort_keys, separators=(',',':'), ensure_ascii=False) be lauko sha256"
        if os.path.exists(FROZEN):
            raise RuntimeError("užšaldytas rinkinys jau egzistuoja")
        json.dump(fs, open(FROZEN, "w"), ensure_ascii=False, indent=1, default=str)
        open(FROZEN + ".sha256", "w").write(f"{sha}  feature_set_v6.json (canonical, be sha256 lauko)\n")
        return {"sha256": sha, "registry_sha256": reg_sha, "counts": fs["counts"], "status_counts": fs["status_counts"]}
    section(res, "freeze", freeze)

    res["provenance_sample"] = {k: {f: [list(map(str, x)) for x in v] for f, v in p.items()} for k, p in list(prov_smp.items())[:60]}
    res["guards"] = g.results
    res["finished"] = dt.datetime.now(dt.timezone.utc).isoformat()
    res["status"] = "ok" if all(v.get("_status") == "ok" for v in res.values() if isinstance(v, dict) and "_status" in v) else "partial"
    json.dump(res, open(os.path.join(OUT, "results.json"), "w"), ensure_ascii=False, indent=1, default=str)
    log("baigta", res["status"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
