"""InvestAI V5 – 2 etapas: kiekybinis variklis (požymiai, tikslai, atskiri modeliai, validacija).

  python -m v5.run_stage2      # FS&Notes rezultatai imami iš work_fsn/ (matrix job artefaktai)

Nekeičia V2–V4, V3 produkcijos, Telegram, svetainės. Nenaudoja EODHD dalinio rinkinio. Reitingų nekuria.
"""
import datetime as dt
import glob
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
from v3 import leakage_tests as LT3
from v3 import settings as S3
from v3 import validation_v3 as V3
from v4 import run_v4 as R4
from v4 import features_v4 as F4
from v4 import size_groups as G4

from . import event_features as EF
from . import events_8k as E8
from . import features_v5 as F5
from . import fsn_concentration as FC
from . import models_s2 as M
from . import store as ST
from . import strategies as STR
from . import targets as TG

T0 = time.time()
WORK, OUT = os.getenv("V5_WORK", "work_v5"), os.getenv("V5_OUT", "out_v5")
FSN_DIR = os.getenv("V5_FSN_DIR", "work_fsn")
YEARS = list(range(2012, 2022))           # 2022 (V2 holdout) ir vėlesnės kohortos – neliečiamos
LOG = "INVESTAI_V5_EXPERIMENT_LOG.json"
SPECS = {   # tikslas: (modelis, visata, požymių rinkinys, testo metai, embargo m., pirminis baseline)
    "biz25": ("augimo potencialas", "visos", "fund", range(2014, 2022), 2, "last_growth"),
    "quality_next": ("verslo kokybė", "visos", "fund", range(2014, 2022), 2, "current_fcf_margin"),
    "distress36": ("finansinis žlugimas", "visos", "fund", range(2015, 2022), 3, "runway_rule"),
    "bk36": ("bankrotas", "visos", "fund", range(2015, 2022), 3, "runway_rule"),
    "severe36": ("sunkus nuostolis", "su kainomis", "all", range(2015, 2022), 3, "volatility"),
    "r2x36": ("grąža 2× / 3 m.", "su kainomis", "all", range(2015, 2022), 3, "size"),
    "r5x60": ("grąža 5× / 5 m.", "su kainomis", "all", range(2017, 2021), 5, "size"),
    "r10x84": ("grąža 10× / 7 m.", "su kainomis", "all", range(2019, 2019), 7, "size"),
}


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


def baselines(target):
    rnd = lambda te: np.random.default_rng(42 + int(te.year.iloc[0])).random(len(te))
    med = lambda s: s.astype(float).fillna(s.astype(float).median())
    b = {"size": lambda te: -np.log(te.mcap.astype(float).clip(lower=1)), "random": rnd,
         "quality": lambda te: V3.baseline_score(te, "quality")}
    if target in ("severe36", "r2x36", "r5x60", "r10x84"):
        b["momentum"] = lambda te: med(te.ret12)
        b["volatility"] = lambda te: med(te.vol12)
        b["valuation"] = lambda te: -med(te.ps)
    b["last_growth"] = lambda te: med(te.rev_g)
    b["current_fcf_margin"] = lambda te: med(te.fcf_margin)
    b["runway_rule"] = lambda te: -med(te.cash_runway_y)
    return b


def truncate_facts(s, t):
    ts = t.isoformat()
    return {k: ({kk: [x for x in (vv or []) if x[2] <= ts] for kk, vv in v.items()} if isinstance(v, dict) else v) for k, v in s.items()}


def unpriced_rows(facts, uni, prices, tick_of, years, log):
    """Įmonės be kainų – ta pati atranka kaip V3 (nėra kainų istorijos arba ji prasideda po t), bet V5 taisyklė:
    viešoji akcijų dalis ≤ 600 d. (V3 – 500 d. atmesdavo ~81 % tinkamų), ≥ 30 mln. $. Tik finansiniai požymiai."""
    rows = []
    for y in years:
        t = dt.date(y, 12, 31)
        n = 0
        for cik, info in uni.items():
            ok, iv = UV.listing_at(info, t)
            s = facts.get(cik)
            if not ok or not s:
                continue
            tic = tick_of.get(cik)
            px = prices.get(tic) if tic else None
            if px is not None and px.index[0] <= pd.Timestamp(t):
                continue                                    # turi kainas → priklauso kainuotai visatai (arba atmesta jos filtrų)
            pf = FT3.known(s["inst"].get("public_float"), t, 600)
            if not pf or pf[1] < S3.MIN_MCAP:
                continue
            f, prov = FT3.features_fin(s, t, pf[1])
            if not f:
                continue
            rows.append({"cik": cik, "tic": tic, "t": t.isoformat(), "year": y, "sic": info.get("sic"), "sector": S3.sector_of_sic(info.get("sic")),
                         "name": info.get("name"), "mcap": pf[1], "mcap_proxy": "public_float", "pf_age_days": (t - dt.date.fromisoformat(pf[0])).days,
                         "prov_rev_end": prov["rev"][1] if prov and prov.get("rev") else None, "cash": f.get("cash"), "debt": f.get("debt"),
                         **FT3.row(f), "_iv": iv})
            n += 1
        log(f"  be kainų {y}: {n}")
    return pd.DataFrame(rows)


def main():
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    today = dt.date.today()
    env = RG2.environment()
    g = G2.Guards()
    raw, lin = ST.RawStore(os.path.join(WORK, "raw")), ST.Lineage()
    res = {"stage": 2, "started": ST.now(), "code_commit": env.get("git_sha"), "status": "running", "years": YEARS,
           "strategies": STR.as_table(), "specs": {k: {"model": v[0], "universe": v[1], "features": v[2], "test_years": list(v[3]), "embargo_years": v[4],
                                                       "primary_baseline": v[5]} for k, v in SPECS.items()}}
    tracker = None
    try:                                       # ankstesnis paleidimas (jei yra) – determinizmo palyginimui
        prev = json.load(open(os.path.join(OUT, "stage2_results.json")))
        res["previous_run"] = {"finished": prev.get("finished"), "code_commit": prev.get("code_commit"),
                               "auc": {t: {k: v["auc"] for k, v in (m.get("metrics") or {}).items()} for t, m in (prev.get("models") or {}).items()}}
    except Exception:
        res["previous_run"] = None
    try:
        F5.extend_xbrl()
        D = R4.load(today, g)                               # SEC + Yahoo (V3/V4 grandinė, nekeista); + V5 XBRL žymos
        res["data_version"] = "v5s2-" + D["data_version"]
        for k in ("companyfacts", "submissions"):
            m = D["man"][k]
            raw.register_file("sec_" + k, m["path"], url=m.get("url"), published_at=m.get("last_modified"), license="SEC EDGAR – vieši duomenys")
        from v3 import experiment_tracker as ET
        tracker = ET.Tracker(os.getenv("GITHUB_RUN_ID", "local"), res["data_version"], env.get("git_sha"))
        years = [dt.date(y, 12, 31) for y in YEARS]
        df, _unp_v3, diag = DS.build_rows(D["facts"], D["prices"], D["uni"], D["tick_of"], D["bench"].get("SPY"), D["bench"], D["old_ciks"],
                                          years, today, log, with_labels=False)
        df = R4.enrich(df, D, None, True)
        dfu = unpriced_rows(D["facts"], D["uni"], D["prices"], D["tick_of"], YEARS, log)
        dfu = R4.enrich(dfu.drop(columns=["_iv"]), D, None, False).assign(_iv=dfu._iv.values)
        log(f"eilučių: su kainomis {len(df)}, be kainų {len(dfu)}")
        # ---------------- V5 XBRL požymiai + V3 „0 vietoj trūkumo“ pataisos
        for frame in (df, dfu):
            ext = [F5.extra5(D["facts"][int(c)], dt.date.fromisoformat(t), r) for c, t, r in zip(frame.cik, frame.t, frame.to_dict("records"))]
            for k, v in pd.DataFrame(ext, index=frame.index).items():
                frame[k] = v
            frame["accel"] = frame.accel.where(frame.g0.notna() & frame.g1.notna())
            frame["gm_up"] = frame.gm_up.where(frame.gm_stab.notna())
        # ---------------- tikslai
        cut = pd.Timestamp(today.replace(day=1)) - pd.DateOffset(months=1)      # tik pilni mėnesiai (kaip V3)
        lab, sec, biz = [], [], []
        for _, r in df.iterrows():
            info = D["uni"].get(int(r.cik)) or {}
            t = dt.date.fromisoformat(r.t)
            _, iv = UV.listing_at(info, t)
            lab.append(TG.return_labels(D["prices"].get(r.tic), t, iv, cut))
            sec.append(TG.sec_outcomes(iv, t, today))
            biz.append(TG.business_labels(D["facts"].get(int(r.cik)), t, r.get("prov_rev_end")))
        df = pd.concat([df, pd.DataFrame(lab, index=df.index), pd.DataFrame(sec, index=df.index), pd.DataFrame(biz, index=df.index)], axis=1)
        sec_u = [TG.sec_outcomes(iv, dt.date.fromisoformat(t), today) for iv, t in zip(dfu._iv, dfu.t)]
        biz_u = [TG.business_labels(D["facts"].get(int(c)), dt.date.fromisoformat(t), e) for c, t, e in zip(dfu.cik, dfu.t, dfu.prov_rev_end)]
        dfu = pd.concat([dfu.drop(columns=["_iv"]), pd.DataFrame(sec_u, index=dfu.index), pd.DataFrame(biz_u, index=dfu.index)], axis=1)
        res["target_coverage"] = TG.coverage_table(df, dfu)
        log("tikslai – baigta")
        # ---------------- 8-K
        ev = E8.parse_zip(D["man"]["submissions"]["path"], sorted(set(df.cik) | set(dfu.cik)), log)
        for frame in (df, dfu):
            E = EF.compute(ev, frame[["cik", "t"]])
            for k in E.columns:
                frame[k] = E[k].values
        smp = df.sample(min(300, len(df)), random_state=1)
        full = EF.compute(ev, smp[["cik", "t"]])
        evc = {c: g for c, g in ev[ev.cik.isin(set(smp.cik))].groupby("cik")}
        trunc = pd.concat([EF.compute(evc.get(c, ev.iloc[:0])[lambda e: e.filing_date <= pd.Timestamp(t)], smp.loc[[i], ["cik", "t"]])
                           for i, c, t in zip(smp.index, smp.cik, smp.t)])
        g.check("8-K požymiai nenaudoja vėliau pateiktų pranešimų", np.allclose(full.fillna(-1).values, trunc.loc[full.index].fillna(-1).values),
                {"sample": len(smp)})
        log("8-K – baigta")
        # ---------------- FS&Notes koncentracija
        fsn_files = sorted(glob.glob(os.path.join(FSN_DIR, "**", "fsn_conc_*.csv.gz"), recursive=True))
        fsn_meta = [json.load(open(p)) for p in sorted(glob.glob(os.path.join(FSN_DIR, "**", "fsn_conc_*.json"), recursive=True))]
        res["fsn_inputs"] = [{"year": m["year"], "rows": m["rows"], "content_sha256": (m.get("content_sha256") or "")[:16],
                              "files_ok": len(m["raws"]), "errors": [s for s in m["stats"] if "error" in s]} for m in fsn_meta]
        raw_ids = [raw.add_record(r)["id"] for m in fsn_meta for r in m["raws"]]
        if fsn_files:
            filings = pd.concat([pd.read_csv(p, parse_dates=["filed", "period"]) for p in fsn_files], ignore_index=True)
            filings = filings.drop_duplicates("adsh")
            p_f = os.path.join(WORK, "processed", "fsn_concentration_filings.csv.gz")
            ST.write_csv_gz(filings, p_f, ("cik", "filed", "adsh"))
            lin.record("fsn_concentration_filings", p_f, raw_ids or ["sec_fsn/none"], "v5.fsn_concentration.process_zip",
                       {"years": sorted(m["year"] for m in fsn_meta), "deterministic_v1": True}, env.get("git_sha"), len(filings))
        else:
            filings = pd.DataFrame(columns=["cik", "adsh", "form", "filed", "period", "rev_top1_pct", "rev_n_ge10", "rev_named_sum",
                                            "rev_unnamed_max", "ar_top1_pct", "disclosure", "any_conc_item"])
        for frame in (df, dfu):
            C = FC.features(filings, frame[["cik", "t"]])
            for k in C.columns:
                frame[k] = C[k].values
            frame["conc_disclosed"] = (frame.conc_status == "disclosed").astype(float)
            frame["conc_no_disclosure"] = (frame.conc_status == "filed_no_disclosure").astype(float)
        if len(filings):
            smp = df[df.conc_status == "disclosed"].sample(min(200, int((df.conc_status == "disclosed").sum())), random_state=2)
            if len(smp):
                tr = pd.concat([FC.features(filings[filings.filed <= pd.Timestamp(t)], smp.loc[[i], ["cik", "t"]]) for i, t in zip(smp.index, smp.t)])
                g.check("koncentracijos požymiai nenaudoja vėliau pateiktų ataskaitų",
                        (tr.conc_status.values == smp.conc_status.values).all() and np.allclose(tr.conc_rev_top1.fillna(-1).values, smp.conc_rev_top1.fillna(-1).values))
        bad0 = int(((df.conc_status != "disclosed") & df.conc_rev_top1.notna()).sum() + ((dfu.conc_status != "disclosed") & dfu.conc_rev_top1.notna()).sum())
        g.check("trūkstama koncentracija niekada nėra 0 (reikšmės tik „disclosed“)", bad0 == 0, {"violations": bad0})
        log("koncentracija – baigta")
        # ---------------- PIT: V5 XBRL požymiai iš nupjautų faktų
        smp = df.sample(min(150, len(df)), random_state=3)
        diffs = 0
        for _, r in smp.iterrows():
            t = dt.date.fromisoformat(r.t)
            a = F5.extra5(D["facts"][int(r.cik)], t, r.to_dict())
            b = F5.extra5(truncate_facts(D["facts"][int(r.cik)], t), t, r.to_dict())
            diffs += sum(1 for k in a if not (a[k] == b[k] or (a[k] != a[k] and b[k] != b[k])))
        g.check("V5 XBRL požymiai nesikeičia pašalinus vėliau pateiktus faktus", diffs == 0, {"sample": len(smp), "diffs": diffs})
        label_cols = set(TG.HORIZON_YEARS) | set(TG.RETURN) | {"r36", "r60", "r84", "biz_ratio", "biz_g4", "exit36_type", "acquired36", "private36",
                                                                "exit_in_36m", "exit_in_60m", "exit_type_36m", "exit_type_60m", "status_now"}
        pit_all(g, D, df, dfu)
        LT3.pit_universe(g, df, D["uni"])
        LT3.pit_universe(g, dfu, D["uni"])
        g.check("tikslai nepatenka tarp požymių", not (set(F5.SETS["all"]) & label_cols), {"overlap": sorted(set(F5.SETS["all"]) & label_cols)})
        g.check("nėra 2022+ kohortų", int((df.year > 2021).sum() + (dfu.year > 2021).sum()) == 0)
        dup = int(df.duplicated(["cik", "year"]).sum() + dfu.duplicated(["cik", "year"]).sum() + len(set(zip(df.cik, df.year)) & set(zip(dfu.cik, dfu.year))))
        g.check("nėra pasikartojančių (CIK, metai) stebėjimų", dup == 0, {"duplicates": dup})
        # ---------------- visatos ir dydžio grupės
        dfu["priced"], df["priced"] = 0, 1
        allu = G4.add_groups(pd.concat([df, dfu], ignore_index=True))       # dydžio kvintiliai kiekvienai datai (V4 taisyklė)
        res["dropped_mcap"] = {"no_mcap": allu.attrs.get("dropped_no_mcap"), "absurd": allu.attrs.get("dropped_absurd_mcap"),
                               "examples": allu.attrs.get("absurd_examples")}
        df, dfu = allu[allu.priced == 1].copy(), allu[allu.priced == 0].copy()
        res["data_quality"] = data_quality(df, dfu, allu, ev, filings, diag)
        for name, frame in (("rows_priced", df), ("rows_all", allu)):
            p = os.path.join(WORK, "processed", f"stage2_{name}.pkl")
            frame.to_pickle(p)
        log("duomenų kokybė – baigta")
        # ---------------- modeliai
        res["models"], pvals = {}, {}
        for target, (model, univ, fs, tyears, emb, prim) in SPECS.items():
            data = allu if univ == "visos" else df
            feats = [f for f in F5.SETS[fs] if f in data]
            oos, info = M.walk_forward(data, target, feats, list(tyears), emb, baselines(target))
            r = {"model": model, "universe": univ, "features": len(feats), "folds": info}
            if not len(oos):
                r["status"] = "nevertinta – nepakanka mokymo duomenų (žr. folds)"
                res["models"][target] = r
                log(target, r["status"])
                continue
            cols = [c for c in oos if c.startswith("p_")]
            r["metrics"] = {c[2:]: M.metrics(oos, c, target, prob=(c == "p_logit")) for c in cols}
            # stipriausias baseline (be atsitiktinio) – pagal testo AUC; tai griežtesnis, ne lengvesnis palyginimas
            best = max((c[2:] for c in cols if c[2:] not in ("hgb", "l1", "logit", "random")), key=lambda b: r["metrics"][b]["auc"] or 0)
            r["primary_baseline"], r["strongest_baseline"] = prim, best
            r["comparisons"] = {}
            for mdl in ("hgb", "l1", "logit"):
                for b in dict.fromkeys((prim, best, "random")):
                    if f"p_{b}" in oos:
                        r["comparisons"][f"{mdl}_vs_{b}"] = M.bootstrap_diff(oos, f"p_{mdl}", f"p_{b}", target)
                for b in dict.fromkeys((prim, best)):
                    pvals[f"{target}:{mdl}_vs_{b}"] = ((r["comparisons"][f"{mdl}_vs_{b}"] or {}).get("auc_diff") or {}).get("p_one_sided")
            r["segments"] = {c[2:]: M.segments(oos, c, target) for c in dict.fromkeys(("p_hgb", "p_l1", "p_logit", f"p_{prim}", f"p_{best}"))}
            r["errors"] = M.errors(oos, "p_hgb", target)
            if univ == "visos":
                r["by_priced"] = {("su kainomis" if p else "be kainų"): {c: M.metrics(g_, f"p_{c}", target) for c in dict.fromkeys(("hgb", "l1", "logit", prim, best))}
                                  for p, g_ in oos.groupby("priced") if g_[target].sum() >= 10}
            r["status"] = "ok"
            if target == "r2x36":
                r["sensitivity_unpriced"] = sensitivity(df, dfu, feats=[f for f in F5.SETS["fund"] if f in df], years=list(tyears), emb=emb)
            res["models"][target] = r
            for c in ("hgb", "l1", "logit"):
                tracker.add(model_type=c, hyperparameters=(M.HGB if c == "hgb" else {"C": "1" if c == "logit" else "chronologinis parinkimas"}),
                            training_period="kohortos ≤ Y − embargo", validation_period="paskutiniai mokymo metai (tik L1 C)",
                            test_period=str(sorted(k for k, v in info.items() if not v.get("skipped"))), target=target, features=feats,
                            metrics={k: v for k, v in r["metrics"][c].items() if k != "calibration"})
            log(target, {c: (r["metrics"][c]["auc"], r["metrics"][c]["pr_auc"]) for c in ("hgb", "l1", "logit", prim)})
        res["holm"] = M.holm(pvals)
        res["priced_status_leakage"] = priced_status_probe(allu, [f for f in F5.SETS["fund"] if f in allu])
        res["guards"] = g.results
        res["status"] = "ok" if all(x["ok"] for x in g.results) else "guard_failed"
    except Exception as e:
        res["status"] = "error"
        res["error"] = f"{type(e).__name__}: {e}"
        res["traceback"] = traceback.format_exc()[-3000:]
        log("KLAIDA:", res["error"])
        print(res["traceback"])
    res["guards"] = g.results
    res["finished"] = ST.now()
    with open(os.path.join(OUT, "stage2_results.json"), "w") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1, default=str)
    if tracker is not None:
        tracker.save({"stage": 2, "status": res["status"], "error": res.get("error")}, path=LOG)
    from . import report_stage2
    report_stage2.write_all(res)
    log("baigta:", res["status"])
    return 0 if res["status"] == "ok" else 1


def pit_all(g, D, df, dfu, n=200):
    """Visi V3/V4 požymiai perskaičiuojami iš faktų, kuriuose palikta tik filed ≤ t – turi sutapti (su kainomis ir be).
    Lemianti (fatal) – tik V5 modeliuose naudojami požymiai; kiti (pvz., V4 acq_int) – užrašomi kaip radinys."""
    model = set(F5.SETS["all"])
    checked = 0
    bad_model, bad_other = {}, {}
    for frame, priced in ((df, True), (dfu, False)):
        for _, r in frame.sample(min(n, len(frame)), random_state=4).iterrows():
            s = D["facts"].get(int(r.cik))
            t = dt.date.fromisoformat(r.t)
            trn = truncate_facts(s, t)
            px = D["prices"].get(r.tic) if priced and isinstance(r.tic, str) else None
            if priced:
                a, _ = FT3.features(s, px, t, D["bench"].get("SPY"))
                b, _ = FT3.features(trn, px, t, D["bench"].get("SPY"))
            else:
                a, _ = FT3.features_fin(s, t, r.mcap)
                b, _ = FT3.features_fin(trn, t, r.mcap)
            if not a or not b:
                continue
            ea, eb = F4.extra(s, t, r.mcap, px, r.to_dict()), F4.extra(trn, t, r.mcap, px, r.to_dict())
            checked += 1
            for k in list(FT3.ALL) + list(ea):
                x, y = (a.get(k), b.get(k)) if k in FT3.ALL else (ea.get(k), eb.get(k))
                nx, ny = x is None or x != x, y is None or y != y
                if nx != ny or (not nx and abs(float(x) - float(y)) > 1e-9 * max(1.0, abs(float(x)))):
                    tgt = bad_model if k in model else bad_other
                    tgt[k] = tgt.get(k, 0) + 1
    g.check("visi V5 modelių V3/V4 požymiai nesikeičia pašalinus vėliau pateiktus faktus (su kainomis ir be)",
            checked >= 100 and not bad_model, {"checked": checked, "differences": bad_model})
    g.check("RADINYS: ne modelių požymiai, kurie NĖRA PIT (į V5 modelius neįtraukti)", True,
            {"checked": checked, "differences": bad_other}, fatal=False)


def priced_status_probe(allu, feats):
    """Diagnostika: ar finansiniai požymiai „žino“, kad įmonė dabar neturi kainų (dažniausiai – nes vėliau išbraukta)?
    HGB mokomas atskirti su kainomis / be kainų (mokymas ≤ 2016, testas 2017–2021). Aukštas AUC = rizika, kad
    žlugimo modeliai iš dalies mokosi atrankos, ne finansinės būklės – todėl rezultatai pateikiami ir atskirai pagal grupę."""
    d = allu.assign(_pr=allu.priced.astype(float))
    tr, te = d[d.year <= 2016], d[d.year >= 2017]
    p, _ = M.fit_predict(tr, te, feats, "hgb", "_pr")
    miss = {f: [M._r(allu.loc[allu.priced == 1, f].isna().mean()), M._r(allu.loc[allu.priced == 0, f].isna().mean())] for f in feats}
    gap = sorted(miss.items(), key=lambda kv: -abs((kv[1][0] or 0) - (kv[1][1] or 0)))[:8]
    return {"auc_priced_vs_unpriced": M._r(M.auc(te._pr, p)), "n_test": int(len(te)), "missing_gap_top": dict(gap)}


def sensitivity(df, dfu, feats, years, emb):
    """r2x36 jautrumas: modelis tik su finansiniais požymiais vertinamas su kainuotomis + išėjusiomis įmonėmis be kainų,
    kurioms etiketė priskiriama pagal scenarijų (NE pagrindiniai rezultatai)."""
    out = {}
    ex = dfu[dfu.exit36_type.isin(["acquired", "went_private", "bankrupt", "delisted_other", "unknown"])].copy()
    for scen, rule in TG.SCENARIOS.items():
        parts = []
        for Y in years:
            tr = M.train_rows(df, "r2x36", Y, emb)
            if tr.r2x36.sum() < 20:
                continue
            te = pd.concat([df[(df.year == Y) & df.r2x36.notna()], ex[ex.year == Y].assign(r2x36=lambda d: d.exit36_type.map(rule))])
            te = te[te.r2x36.notna()]
            te["p"], _ = M.fit_predict(tr, te, feats, "hgb", "r2x36")
            parts.append(te)
        if parts:
            o = pd.concat(parts)
            o["p_size"] = -np.log(o.mcap.astype(float).clip(lower=1))
            out[scen] = {"n": int(len(o)), "added_unpriced": int((o.priced == 0).sum()), "base_rate": M._r(o.r2x36.mean()),
                         "hgb_fund": M.metrics(o, "p", "r2x36"), "size": M.metrics(o, "p_size", "r2x36")}
    return out


def data_quality(df, dfu, allu, ev, filings, diag):
    q = {"rows_priced": int(len(df)), "rows_unpriced": int(len(dfu)), "diag_v3": {str(k): v for k, v in diag.items()}}
    allu = allu.copy()
    allu["size_bucket"] = pd.cut(allu.mcap.astype(float), [0, 3e8, 2e9, np.inf], labels=["< 300 mln.", "0,3–2 mlrd.", "> 2 mlrd."]).astype(str)
    q["concentration"] = FC.coverage(filings, allu[["year", "size_bucket", "sector", "conc_status"]]) if len(filings) else {"status": "nėra FS&Notes duomenų"}
    groups = {}
    for n, r in F5.REG.items():
        groups.setdefault(r["group"], []).append(n)
    miss = {}
    for gname, fs in groups.items():
        fs = [f for f in fs if f in allu]
        if not fs:
            continue
        miss[gname] = {"overall": M._r(allu[fs].isna().mean().mean()),
                       "by_year": {int(y): M._r(g[fs].isna().mean().mean()) for y, g in allu.groupby("year")},
                       "by_size": {s: M._r(g[fs].isna().mean().mean()) for s, g in allu.groupby("size_bucket")},
                       "worst": {f: M._r(allu[f].isna().mean()) for f in sorted(fs, key=lambda f: -allu[f].isna().mean())[:5]}}
    q["missingness"] = miss
    q["by_sector_rows"] = {str(k): int(v) for k, v in allu.sector.fillna("?").value_counts().items()}
    q["events_8k_rows"] = int(len(ev))
    q["unpriced_pf_age_over_500"] = M._r((dfu.pf_age_days > 500).mean()) if "pf_age_days" in dfu else None
    q["label_rates"] = {t: {"labeled": int(allu[t].notna().sum()), "positives": int(allu[t].sum()), "rate": M._r(allu[t].mean())}
                        for t in ("biz25", "quality_next", "distress36", "bk36", "severe36", "r2x36", "r5x60", "r10x84") if t in allu}
    q["exit36_by_priced"] = {int(p): {str(k): int(v) for k, v in g.exit36_type.fillna("n/a").value_counts().items()} for p, g in allu.groupby("priced")}
    return q


if __name__ == "__main__":
    sys.exit(main())
