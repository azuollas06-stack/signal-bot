"""InvestAI V5 – 4.3 etapas: duomenų paruošimas (be reitingų, be naujų AI tyrimų, be mokamų duomenų).

  python -m v5.run_stage4        # 13F rezultatai imami iš work_13f/ (atskiras workflow darbas)

Skyriai (kiekvienas – atskirai; vieno klaida nestabdo kitų):
  universe       – V5 visata (su kainomis ir be; 600 d. taisyklė), 2012–2021 kohortos (2022+ neliečiamos)
  fin_class      – bankų / draudikų klasifikacija (R5)
  eligibility    – D4 ribos kiekvienai strategijai (tik PIT kapitalizacija ir likvidumas)
  quarterly      – ketvirtiniai PIT požymiai, aprėptis, PIT apsauga (R2)
  f13            – institucinių turėtojų skaičius, susiejimas, aprėptis, PIT (R1)
  survival       – Financial Survival perskaičiavimas pilnoje visatoje (R4) – tik walk-forward vertinimas, modelis neišsaugomas
"""
import datetime as dt
import json
import os
import sys
import time
import traceback
import zipfile
from collections import Counter

import numpy as np
import pandas as pd

from v2 import guards as G2
from v2 import universe as UV
from v3 import dataset as DS
from v3 import features as FT3
from v4 import features_v4 as F4
from v4 import research as R4R
from v4 import run_v4 as R4
from v4 import size_groups as G4

from . import eligibility as EL
from . import f13 as F13
from . import fin_class as FC
from . import models_s2 as M
from . import quarterly as QF
from . import strategies as STR
from . import targets as TG
from .run_stage2 import YEARS, baselines, priced_status_probe, unpriced_rows

T0 = time.time()
WORK, OUT = os.getenv("V5_WORK", "work_v5"), os.getenv("V5_OUT", "out_v5")
W13 = os.getenv("V5_13F_DIR", "work_13f")
V4_REFERENCE = {"rows": 17386, "priced_share": 0.8832, "S2_rate": 0.038, "S1_rate": 0.0055, "fs_hgb_S2_auc": 0.695, "fs_logit_S2_auc": 0.665,
                "fs_hgb_S1_auc": 0.699, "source": "INVESTAI_V4_FEATURE_ANALYSIS.md (užšaldyta)"}


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


def r4(x):
    return None if x is None or (isinstance(x, float) and x != x) else round(float(x), 4)


def section(res, name, fn):
    t = time.time()
    try:
        res[name] = fn()
        res[name]["_status"] = "ok"
    except Exception as e:
        res[name] = {"_status": "error", "error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc()[-2500:]}
        log(name, "KLAIDA", res[name]["error"])
        print(res[name]["traceback"])
    res[name]["_seconds"] = round(time.time() - t)


def build_universe(D, today):
    years = [dt.date(y, 12, 31) for y in YEARS]
    df, _, _ = DS.build_rows(D["facts"], D["prices"], D["uni"], D["tick_of"], D["bench"].get("SPY"), D["bench"], D["old_ciks"],
                             years, today, log, with_labels=False)
    df = R4.enrich(df, D, None, True)
    dfu = unpriced_rows(D["facts"], D["uni"], D["prices"], D["tick_of"], YEARS, log)
    dfu = R4.enrich(dfu.drop(columns=["_iv"]), D, None, False).assign(_iv=dfu._iv.values)
    cut = pd.Timestamp(today.replace(day=1)) - pd.DateOffset(months=1)
    lab, sec = [], []
    for _, r in df.iterrows():
        info = D["uni"].get(int(r.cik)) or {}
        t = dt.date.fromisoformat(r.t)
        _, iv = UV.listing_at(info, t)
        lab.append(TG.return_labels(D["prices"].get(r.tic), t, iv, cut))
        sec.append(TG.sec_outcomes(iv, t, today))
    df = pd.concat([df, pd.DataFrame(lab, index=df.index), pd.DataFrame(sec, index=df.index)], axis=1)
    sec_u = [TG.sec_outcomes(iv, dt.date.fromisoformat(t), today) for iv, t in zip(dfu._iv, dfu.t)]
    dfu = pd.concat([dfu.drop(columns=["_iv"]), pd.DataFrame(sec_u, index=dfu.index)], axis=1)
    dfu["priced"], df["priced"] = 0, 1
    allu = G4.add_groups(pd.concat([df, dfu], ignore_index=True))
    return allu


def names_from_submissions(zip_path, ciks):
    want = {f"CIK{int(c):010d}.json": int(c) for c in ciks}
    out = {}
    with zipfile.ZipFile(zip_path) as z:
        for n in z.namelist():
            c = want.get(n)
            if c is None:
                continue
            try:
                j = json.loads(z.read(n))
            except Exception:
                continue
            out[c] = [j.get("name") or ""] + [x.get("name") or "" for x in (j.get("formerNames") or [])]
    return out


def main():
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    today = dt.date.today()
    g = G2.Guards()
    res = {"stage": "4.3", "started": dt.datetime.now(dt.timezone.utc).isoformat(), "years": YEARS,
           "strategies": STR.as_table(), "thresholds_meta": STR.THRESHOLDS_META}
    D = R4.load(today, g)
    res["data_version"] = "v5s4-" + D["data_version"]
    allu = build_universe(D, today)
    g.check("nėra 2022+ kohortų", int((allu.year > 2021).sum()) == 0)
    log(f"visata: {len(allu)} eilučių (su kainomis {int(allu.priced.sum())})")
    res["universe"] = {"rows": len(allu), "priced": int(allu.priced.sum()), "unpriced": int((allu.priced == 0).sum()),
                       "companies": int(allu.cik.nunique()), "by_year": {int(y): [int(len(x)), int(x.priced.sum())] for y, x in allu.groupby("year")}}

    # ---------------- R5: finansų institucijos
    def fin():
        cls = [FC.classify(s) for s in allu.sic]
        allu["fin_class"] = [c["class"] for c in cls]
        allu["fin_ambiguous"] = [c["ambiguous"] for c in cls]
        amb = Counter(int(c["sic"]) for c in cls if c["ambiguous"] and c["sic"])
        return {"rows_by_class": allu.fin_class.value_counts().to_dict(),
                "companies_by_class": allu.groupby("fin_class").cik.nunique().to_dict(),
                "by_year": {int(y): x.fin_class.value_counts().to_dict() for y, x in allu.groupby("year")},
                "ambiguous_sic_rows": {str(k): v for k, v in amb.most_common()},
                "missing_sic_rows": int(sum(1 for c in cls if c["class"] == "unknown")),
                "bank_insurer_by_priced": {int(p): int(x.fin_class.isin(FC.EXCLUDED_FROM_STRATEGIES).sum()) for p, x in allu.groupby("priced")},
                "examples": {k: allu[allu.fin_class == k].drop_duplicates("cik").head(8)[["cik", "tic", "name", "sic"]].astype(str).values.tolist()
                             for k in ("bank", "insurer", "other_financial", "unknown")}}
    section(res, "fin_class", fin)

    # ---------------- D4: tinkamumas
    def elig():
        out = {}
        mcap = np.where(allu.priced == 1, pd.to_numeric(allu.mcap, errors="coerce"), np.nan)     # be kainų – public float NĖRA kapitalizacija
        adv = np.where(allu.priced == 1, pd.to_numeric(allu.get("dollar_vol_d"), errors="coerce"), np.nan)
        for s in STR.STRATEGIES:
            st = [EL.evaluate(s, m, a, sic) for m, a, sic in zip(mcap, adv, allu.sic)]
            allu[f"elig_{s.key}"] = [x[0] for x in st]
            per = {}
            for y, idx in allu.groupby("year").groups.items():
                c = Counter(allu.loc[idx, f"elig_{s.key}"])
                per[int(y)] = dict(c)
            out[s.key] = {"thresholds": {"mcap_min": s.mcap_min_usd, "mcap_max": s.mcap_max_usd, "adv_min": s.adv_min_usd,
                                         "rebalancing": s.rebalancing, "excluded": list(s.excluded_fin_classes)},
                          "status_total": dict(Counter(x[0] for x in st)), "reasons_total": dict(Counter(r for x in st for r in x[1])),
                          "by_year": per,
                          "priced_only": dict(Counter(x[0] for x, p in zip(st, allu.priced) if p == 1))}
        out["missing_coverage"] = {"mcap_pit_available": r4(np.isfinite(mcap).mean()), "adv_pit_available": r4(np.isfinite(adv).mean()),
                                   "priced_rows_with_adv": r4(np.isfinite(adv[allu.priced.values == 1]).mean())}
        g.check("tinkamumui nenaudojama įmonių be kainų kapitalizacija (public float)", bool(np.isnan(mcap[allu.priced.values == 0]).all()))
        return out
    section(res, "eligibility", elig)

    # ---------------- R2: ketvirtiniai požymiai
    def quarterly():
        feats, provn = [], Counter()
        for c, t in zip(allu.cik, allu.t):
            f, prov = QF.features(D["facts"].get(int(c)), dt.date.fromisoformat(t))
            feats.append(f)
            provn.update(prov.keys())
        Q = pd.DataFrame(feats, index=allu.index)
        for k in Q:
            allu[k] = Q[k]
        smp = allu.sample(min(400, len(allu)), random_state=11)
        diff = 0
        for c, t in zip(smp.cik, smp.t):
            s = D["facts"].get(int(c))
            a, _ = QF.features(s, t)
            b, _ = QF.features(QF.truncate(s or {}, t), t)
            diff += sum(1 for k in a if not ((a[k] is None and b[k] is None) or (a[k] is not None and b[k] is not None and abs(a[k] - b[k]) <= 1e-9 * max(1, abs(a[k])))))
        g.check("ketvirtiniai požymiai nesikeičia pašalinus vėliau pateiktus faktus", diff == 0, {"sample": len(smp), "diffs": diff})
        zero_bad = int(sum(int((Q[k] == 0).sum()) for k in ("q_rev",)))
        nonfin = allu.fin_class.eq("non_financial") if "fin_class" in allu else pd.Series(True, index=allu.index)
        return {"features": {k: {"definition": QF.DEFS[k][0], "formula": QF.DEFS[k][1]} for k in QF.FEATURES},
                "coverage_all": QF.coverage(Q), "coverage_non_financial": QF.coverage(Q[nonfin.values]),
                "coverage_by_priced": {int(p): QF.coverage(Q[(allu.priced == p).values]) for p in (0, 1)},
                "coverage_by_year": {int(y): QF.coverage(Q[(allu.year == y).values]) for y in YEARS},
                "coverage_by_fin_class": {k: QF.coverage(Q[(allu.fin_class == k).values]) for k in allu.fin_class.unique()} if "fin_class" in allu else {},
                "distribution": {k: {"p10": r4(Q[k].quantile(.1)), "median": r4(Q[k].median()), "p90": r4(Q[k].quantile(.9))} for k in QF.FEATURES},
                "provenance_fields_recorded": dict(provn), "pit_sample": len(smp), "pit_diffs": diff, "zero_revenue_rows": zero_bad,
                "max_age_days": QF.MAX_AGE_DAYS, "match_days": QF.MATCH_DAYS}
    section(res, "quarterly", quarterly)

    # ---------------- R1: 13F
    def f13():
        diag = json.load(open(os.path.join(W13, "diag_13f.json")))
        grid = pd.read_csv(os.path.join(W13, "grid_13f.csv.gz"), dtype={"cusip6": str})
        names = pd.read_csv(os.path.join(W13, "names_13f.csv.gz"), dtype={"cusip6": str})
        cn = {c: dict(zip(x.name, x["count"])) for c, x in names.groupby("cusip6") if x["count"].sum() >= 2}
        cik_names = names_from_submissions(D["man"]["submissions"]["path"], sorted(set(allu.cik.astype(int))))
        mp = F13.build_mapping(cn, cik_names)
        cusips_of = {}
        for c6, (cik, st) in mp.items():
            if cik is not None:
                cusips_of.setdefault(cik, set()).add(c6)
        grid_by_t = {t: x for t, x in grid.groupby("t")}
        rows = []
        for c, t, mcap in zip(allu.cik, allu.t, allu.mcap):
            s = D["facts"].get(int(c)) or {}
            sh = FT3.known((s.get("inst") or {}).get("shares"), dt.date.fromisoformat(t), 600)
            rows.append(F13.company_features(int(c), dt.date.fromisoformat(t), grid_by_t, cusips_of, sh[1] if sh else None))
        I = pd.DataFrame(rows, index=allu.index)
        for k in I:
            allu[k] = I[k]
        ok = allu[allu.t >= F13.FIRST_RELIABLE_T.isoformat()]
        h = pd.DataFrame({"cik": allu.cik.astype(int), "year": allu.year.astype(int), "h": pd.to_numeric(allu.inst_holders, errors="coerce")})
        prev = h.assign(year=h.year + 1).rename(columns={"h": "h_prev"}).drop_duplicates(["cik", "year"])
        allu["inst_holders_chg_1y"] = h.merge(prev, on=["cik", "year"], how="left").eval("h - h_prev").values   # NaN, jei kurių nors nėra
        known = {"AAPL": "037833", "MSFT": "594918", "JPM": "46625H", "MO": "02209S", "PLUG": "72919P", "AXON": "05464C"}
        tick_cik = {t: c for c, t in D["tick_of"].items() if t}
        spot = {tk: {"cik": tick_cik.get(tk), "mapped_cusip6": sorted(cusips_of.get(tick_cik.get(tk), [])), "expected_cusip6_unverified": c6,
                     "names": sorted(cn.get(c6, []))[:3], "expected_status": list(mp.get(c6) or [None, "not_in_13f_names"]),
                     "expected_top_names": sorted((cn.get(c6) or {}).items(), key=lambda kv: -kv[1])[:5],
                     "expected_total_count": int(sum((cn.get(c6) or {}).values()))} for tk, c6 in known.items()}
        agg = lambda s: [int(s.notna().sum()), r4(s.median()), r4((s == 0).mean())]
        okp = ok[ok.priced == 1]
        szq = okp.groupby("szq").inst_holders.agg(agg).to_dict() if "szq" in ok else {}      # tik su kainomis: be kainų dydis = public float
        szq_u = ok[ok.priced == 0].groupby("szq").inst_holders.agg(agg).to_dict() if "szq" in ok else {}
        return {"diag": {k: diag[k] for k in ("delay_days", "first_reliable_t", "last_filed", "pit_delay_violations", "pit_truncation_checks",
                                              "filings_total", "kinds", "grid_rows", "client_stats")},
                "sources": [{k: s.get(k) for k in ("tag", "bytes", "sha256", "filings", "positions", "error")} for s in diag["sources"]],
                "grid_dates": diag["grid"], "mapping": dict(Counter(st for _, st in mp.values())), "cusip6_total": len(mp),
                "companies_mapped": len(cusips_of), "companies_multi_cusip6": sum(1 for v in cusips_of.values() if len(v) > 1),
                "status_rows": ok.inst_status.value_counts().to_dict(), "status_by_priced": {int(p): x.inst_status.value_counts().to_dict() for p, x in ok.groupby("priced")},
                "status_by_year": {int(y): x.inst_status.value_counts().to_dict() for y, x in allu.groupby("year")},
                "zero_holders_rows": int((ok.inst_holders == 0).sum()), "missing_rows": int(ok.inst_holders.isna().sum()),
                "holders_by_size_quintile": {str(k): v for k, v in szq.items()},
                "holders_by_size_quintile_unpriced_public_float": {str(k): v for k, v in szq_u.items()},
                "holders_by_priced": {int(p): agg(x.inst_holders) for p, x in ok.groupby("priced")},
                "szq_by_priced": {int(p): {str(k): int(v) for k, v in x.szq.value_counts().sort_index().items()} for p, x in allu.groupby("priced")},
                "own_pct_quantiles": {q: r4(ok.inst_own_pct.quantile(q)) for q in (.1, .5, .9, .99)},
                "suspicious_rows": int((ok.inst_status == "suspicious_ownership_gt_150pct").sum()), "spot_check": spot,
                "note": "Institucinių turėtojų skaičius NĖRA analitikų aprėptis; eksperimentinis, aprašomasis rodiklis."}
    section(res, "f13", f13)

    # ---------------- R4: Financial Survival perskaičiavimas
    def survival():
        d = allu.copy()
        d["S2"], d["S1"] = d.distress36, d.bk36
        d["S3"] = d.severe36 if "severe36" in d else np.nan
        feats = [f for f in F4.SURV_MODEL if f in d]
        out = {"features": feats, "v4_reference": V4_REFERENCE}
        lab = d[d.S2.notna()]
        out["labels"] = {"rows_with_label": int(len(lab)), "S2_pos": int(lab.S2.sum()), "S1_pos": int(lab.S1.sum()),
                         "by_priced": {int(p): {"n": int(len(x)), "S2_pos": int(x.S2.sum()), "S1_pos": int(x.S1.sum()),
                                               "S2_rate": r4(x.S2.mean())} for p, x in lab.groupby("priced")},
                         "label_missing_by_priced": {int(p): int(x.S2.isna().sum()) for p, x in d.groupby("priced")},
                         "exit_types_by_priced": {int(p): x.exit36_type.fillna("incomplete_window").value_counts().to_dict() for p, x in d.groupby("priced")
                                                  if "exit36_type" in x},
                         "return_exit_types_by_priced": {int(p): x.exit_type_36m.fillna("n/a").value_counts().to_dict() for p, x in d.groupby("priced") if "exit_type_36m" in x}}
        out["feature_missing_by_priced"] = {f: [r4(d.loc[d.priced == 1, f].isna().mean()), r4(d.loc[d.priced == 0, f].isna().mean())] for f in feats}
        # A. V4 specifikacija (fs_hgb, fs_logit, atsitiktinis) – tie patys kodas ir parametrai, pataisyta visata
        try:
            v4res, _ = R4R.survival(d, d[d.priced == 1], g, log)
            out["v4_spec_on_v5_universe"] = json.loads(json.dumps(v4res, default=str))
        except Exception as e:
            out["v4_spec_on_v5_universe"] = {"error": f"{type(e).__name__}: {e}"}
        # B. V5 vertinimo karkasas su tuo pačiu V4 požymių rinkiniu: baseline'ai, bootstrap PI, grupės
        for target in ("distress36", "bk36"):
            b = {k: v for k, v in baselines(target).items() if k in ("runway_rule", "size", "random")}
            oos, info = M.walk_forward(d, target, feats, list(range(2015, 2022)), 3, b)
            r = {"folds": info}
            if len(oos):
                cols = [c for c in oos if c.startswith("p_")]
                r["metrics"] = {c[2:]: M.metrics(oos, c, target) for c in cols}
                r["comparisons"] = {f"{m}_vs_{bl}": M.bootstrap_diff(oos, f"p_{m}", f"p_{bl}", target)
                                    for m in ("hgb", "l1", "logit") for bl in ("runway_rule", "size", "random")}
                r["by_priced"] = {("su kainomis" if p else "be kainų"): {c[2:]: M.metrics(x, c, target) for c in cols}
                                  for p, x in oos.groupby("priced") if x[target].sum() >= 10}
                r["by_priced_pos"] = {int(p): int(x[target].sum()) for p, x in oos.groupby("priced")}
            out[target] = json.loads(json.dumps(r, default=str))
        out["selection_probe"] = priced_status_probe(d, feats)
        return out
    section(res, "survival", survival)

    res["guards"] = g.results
    res["finished"] = dt.datetime.now(dt.timezone.utc).isoformat()
    res["status"] = "ok" if all(x["ok"] for x in g.results) and all(res.get(k, {}).get("_status") == "ok"
                                                                    for k in ("fin_class", "eligibility", "quarterly", "f13", "survival")) else "partial"
    json.dump(res, open(os.path.join(OUT, "stage4_results.json"), "w"), ensure_ascii=False, indent=1, default=str)
    log("baigta:", res["status"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
