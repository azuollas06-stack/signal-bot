"""INVESTAI V5 – 4.4 etapas: duomenų vientisumo ir validacijos auditas (tik SEC + esama Yahoo grandinė; jokio AI).

  python -m v5.run_stage44            → out_v5/stage44/results.json, work_44/ (darbiniai sąrašai kitiems darbams)

Skyriai: suderinimas (1.1), S2 semantika (1.2), pogrupiai (1.3), atranka ir ablacijos (1.4), 13F susiejimo auditas (3.x),
SIC 6324 ir bankų pajamų aprėptis (4.2–4.3), sąrašai istoriniam SIC ir 13F sąjungai. Jokių reitingų, signalų ar grąžos modelių.
Užšaldyti V1–V4 ir 4.3 rezultatai neperrašomi (visi išvesties failai – naujame aplanke out_v5/stage44/).
"""
import datetime as dt
import json
import os
import random
import re
import sys
import time
import traceback
import zipfile
from collections import Counter, defaultdict

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from v2 import guards as G2
from v2 import universe as UV
from v3 import features as FT3
from v4 import features_v4 as F4
from v4 import run_v4 as R4

from . import eligibility as EL
from . import exit_semantics as XS
from . import f13 as F13
from . import fin_class as FC
from . import models_s2 as M
from . import strategies as STR
from .run_stage2 import YEARS, baselines
from .run_stage4 import build_universe, names_from_submissions

T0 = time.time()
OUT = os.path.join(os.getenv("V5_OUT", "out_v5"), "stage44")
W44 = os.getenv("V5_44_WORK", "work_44")
W13 = os.getenv("V5_13F_DIR", "work_13f")
TEST_YEARS = list(range(2015, 2022))
EMB = 3
SEED = 4404
BANK_REV_TAGS = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "RevenuesNetOfInterestExpense", "SalesRevenueNet",
                 "InterestAndDividendIncomeOperating", "InterestIncomeOperating", "InterestAndFeeIncomeLoansAndLeases", "NoninterestIncome",
                 "InterestIncomeExpenseNet", "InterestIncomeExpenseAfterProvisionForLoanLoss"]


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


def r4(x):
    return None if x is None or (isinstance(x, float) and x != x) else round(float(x), 4)


def section(res, name, fn):
    t = time.time()
    log(name, "…")
    try:
        res[name] = fn()
        res[name]["_status"] = "ok"
    except Exception as e:
        res[name] = {"_status": "error", "error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc()[-3000:]}
        log(name, "KLAIDA", res[name]["error"])
        print(res[name]["traceback"])
    res[name]["_seconds"] = round(time.time() - t)


# ------------------------------------------------------------------ metrikos su patikimumo žyma
def reliability(pos, n):
    if pos < 10 or n - pos < 10:
        return "too_small"
    if pos < 30:
        return "limited"
    return "ok"


def auc_ci(y, s, n_boot=500, seed=SEED):
    y, s = np.asarray(y, float), np.asarray(s, float)
    if y.sum() < 20 or (len(y) - y.sum()) < 20:
        return None
    rng = np.random.default_rng(seed)
    pos, neg = np.where(y == 1)[0], np.where(y == 0)[0]
    out = []
    for _ in range(n_boot):
        idx = np.concatenate([rng.choice(pos, len(pos)), rng.choice(neg, len(neg))])
        a = M.auc(y[idx], s[idx])
        if a is not None:
            out.append(a)
    return [r4(np.percentile(out, 2.5)), r4(np.percentile(out, 97.5))] if out else None


def sub_metrics(o, col, target):
    """AUC, PR-AUC, sprendimo taisyklė (kasmet viršutinis 10 % pažymimas): tikslumas, atgaminimas, F1, painiavos matrica."""
    o = o[o[target].notna() & o[col].notna()]
    y = o[target].astype(int).values
    s = o[col].astype(float).values
    n, pos = len(y), int(y.sum())
    m = {"n": n, "pos": pos, "prevalence": r4(pos / n) if n else None, "reliability": reliability(pos, n)}
    if n == 0 or pos == 0 or pos == n:
        return m
    m["auc"] = r4(M.auc(y, s))
    m["pr_auc"] = r4(average_precision_score(y, s))
    m["auc_ci95"] = auc_ci(y, s)
    flag = o.groupby("year")[col].transform(lambda v: v >= v.quantile(0.9)).astype(bool).values
    tp, fp = int((flag & (y == 1)).sum()), int((flag & (y == 0)).sum())
    fn, tn = int((~flag & (y == 1)).sum()), int((~flag & (y == 0)).sum())
    p, r = tp / max(1, tp + fp), tp / max(1, tp + fn)
    m.update(precision=r4(p), recall=r4(r), f1=r4(2 * p * r / (p + r)) if p + r else 0.0, confusion={"tp": tp, "fp": fp, "fn": fn, "tn": tn})
    return m


def by_dim(o, col, target, key):
    return {str(k): sub_metrics(x, col, target) for k, x in o.groupby(key, dropna=False)}


# ------------------------------------------------------------------ 1.2 išėjimų semantika
def exit_details(sub_zip, uni, ciks):
    import orjson
    want = {f"CIK{int(c):010d}" for c in ciks}
    out = {}
    with zipfile.ZipFile(sub_zip) as z:
        names = z.namelist()
        extras = defaultdict(list)
        for n in names:
            if "-submissions-" in n and n[:13] in want:
                extras[n[:13]].append(n)
        for n in names:
            if n.endswith(".json") and "-submissions-" not in n and n[:13] in want:
                c = int(n[3:13])
                try:
                    m = orjson.loads(z.read(n))
                    ex = [orjson.loads(z.read(e)) for e in sorted(extras.get(n[:13], []))]
                    out[c] = XS.for_company(m, ex, uni[c])
                except Exception as e:
                    out[c] = {"_error": str(e)}
    return out


# ------------------------------------------------------------------ pagrindinis
def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(W44, exist_ok=True)
    today = dt.date.today()
    g = G2.Guards()
    res = {"stage": "4.4", "started": dt.datetime.now(dt.timezone.utc).isoformat(), "years": YEARS, "test_years": TEST_YEARS, "embargo": EMB}
    D = R4.load(today, g)
    res["data_version"] = "v5s44-" + D["data_version"]
    allu = build_universe(D, today)
    allu["fin_class"] = [FC.classify(s)["class"] for s in allu.sic]
    sub_zip = D["man"]["submissions"]["path"]
    feats = [f for f in F4.SURV_MODEL if f in allu]
    log(f"visata: {len(allu)}")

    # išėjimo pabaiga kiekvienai eilutei (ta pati logika kaip TG.sec_outcomes)
    ends = []
    for c, t in zip(allu.cik, allu.t):
        ok, iv = UV.listing_at(D["uni"].get(int(c)) or {}, dt.date.fromisoformat(t))
        ex, typ = UV.exit_within(iv, dt.date.fromisoformat(t), 36) if iv else (False, None)
        ends.append(iv["end"] if ex else None)
    allu["exit_end"] = ends

    # ---------------- 1.1 suderinimas
    def reconcile():
        d = allu
        lab = d.distress36.notna()
        dup = int(d.duplicated(["cik", "year"]).sum())
        wf = lab & d.year.isin(TEST_YEARS)
        v4t = lab & d.year.between(2017, 2021)
        unl = d[~lab]
        return {"total_rows": len(d), "companies": int(d.cik.nunique()), "duplicate_cik_year": dup,
                "priced": int((d.priced == 1).sum()), "unpriced": int((d.priced == 0).sum()),
                "labeled_S2": int(lab.sum()), "unlabeled_S2": int((~lab).sum()),
                "unlabeled_by_reason": unl.sec36_status.fillna("n/a").value_counts().to_dict(),
                "unlabeled_by_priced": {int(p): int(len(x)) for p, x in unl.groupby("priced")},
                "unlabeled_examples": unl[["cik", "name", "year", "priced", "exit36_type", "sec36_status"]].head(20).to_dict("records"),
                "labeled_by_priced": {int(p): int(x.distress36.notna().sum()) for p, x in d.groupby("priced")},
                "labeled_S1": int(d.bk36.notna().sum()),
                "walk_forward_test_rows": int(wf.sum()), "walk_forward_test_by_priced": {int(p): int((wf & (d.priced == p)).sum()) for p in (0, 1)},
                "walk_forward_train_only_rows (2012–2014)": int((lab & (d.year < min(TEST_YEARS))).sum()),
                "v4_spec_test_rows (2017–2021)": int(v4t.sum()),
                "by_year": {int(y): {"rows": int(len(x)), "priced": int(x.priced.sum()), "labeled": int(x.distress36.notna().sum())}
                            for y, x in d.groupby("year")}}
    section(res, "reconciliation", reconcile)

    # ---------------- 1.2 S2 semantika
    def semantics():
        ciks = sorted({int(c) for c, e in zip(allu.cik, allu.exit_end) if e})
        det = exit_details(sub_zip, D["uni"], ciks)
        cats, flags = [], []
        for c, e in zip(allu.cik, allu.exit_end):
            if not e:
                cats.append(None)
                flags.append({})
                continue
            x = (det.get(int(c)) or {}).get(e)
            cats.append(x[0] if x else "unknown")
            flags.append(x[1] if x else {})
        allu["exit_detail_v1"] = cats
        fl = pd.DataFrame(flags, index=allu.index)
        # aprašomasis griežtesnis tikslas: bankrotas ar 8-K 3.01; neaiškūs S2 = 1 atvejai – neįtraukiami (ne 0)
        v2 = np.where(allu.distress36.isna(), np.nan,
                      np.where(allu.exit_detail_v1.isin(XS.DISTRESS_V2), 1.0, np.where(allu.distress36 == 1, np.nan, 0.0)))
        allu["distress36_v2_desc"] = v2
        pos = allu[allu.distress36 == 1]
        x = pd.crosstab(pos.exit36_type.fillna("?"), pos.exit_detail_v1.fillna("?"))
        flag_rates = {k: {int(p): r4(fl.loc[pos.index][k].fillna(False).astype(bool)[pos.priced == p].mean()) for p in (0, 1)}
                      for k in fl.columns} if len(fl.columns) else {}
        ex_all = allu[allu.exit_end.notna()]
        fp = fl.loc[pos.index]
        still = {int(p): {"n": int((pos.priced == p).sum()),
                          "listed_today": int(fp.get("listed_today", pd.Series(False, index=fp.index)).fillna(False).astype(bool)[pos.priced == p].sum()),
                          "relisted_later": int(fp.get("relisted_later", pd.Series(False, index=fp.index)).fillna(False).astype(bool)[pos.priced == p].sum()),
                          "by_detail_listed_today": {str(k): int(v) for k, v in pos[(pos.priced == p) & fp.get("listed_today", pd.Series(False, index=fp.index))
                                                                                    .fillna(False).astype(bool)].exit_detail_v1.value_counts().items()}}
                 for p in (0, 1)}
        szp = allu[(allu.priced == 1)].groupby("year").mcap.transform(lambda m: pd.qcut(m.rank(method="first"), 5, labels=False))
        pos_sz = pd.crosstab(szp.loc[pos[pos.priced == 1].index], pos[pos.priced == 1].exit_detail_v1)
        return {"version": XS.VERSION, "categories": list(XS.CATEGORIES),
                "S2_positive_by_v2_type_and_detail": {r: {c: int(v) for c, v in row.items() if v} for r, row in x.iterrows()},
                "S2_positive_detail_by_priced": {int(p): z.exit_detail_v1.value_counts().to_dict() for p, z in pos.groupby("priced")},
                "all_exits_detail_by_priced": {int(p): z.exit_detail_v1.value_counts().to_dict() for p, z in ex_all.groupby("priced")},
                "S2_positive_flag_rates_by_priced": flag_rates,
                "distress36_v2_desc": {"definition": "1 – bankrotas arba 8-K 3.01 prieš išbraukimą per 36 mėn.; 0 – S2 = 0; "
                                                     "S2 = 1 su kita / nežinoma priežastimi – neįtraukiama",
                                       "pos": int((allu.distress36_v2_desc == 1).sum()), "neg": int((allu.distress36_v2_desc == 0).sum()),
                                       "excluded_ambiguous": int(((allu.distress36 == 1) & allu.distress36_v2_desc.isna()).sum()),
                                       "pos_by_priced": {int(p): int((z.distress36_v2_desc == 1).sum()) for p, z in allu.groupby("priced")}},
                "S2_positive_company_status_today": still,
                "S2_positive_priced_detail_by_mcap_quintile": {int(q): {c: int(v) for c, v in row.items() if v} for q, row in pos_sz.iterrows()},
                "companies_checked": len(det), "errors": sum(1 for v in det.values() if "_error" in v)}
    section(res, "s2_semantics", semantics)

    # ---------------- 1.3 + 1.4 survival
    d = allu.copy()
    d["sector"] = d.sector.fillna("?")
    pq = d[d.priced == 1].groupby("year").mcap.transform(lambda m: pd.qcut(m.rank(method="first"), 5, labels=False))
    uq = d[d.priced == 0].groupby("year").mcap.transform(lambda m: pd.qcut(m.rank(method="first"), 5, labels=False))
    d["size_grp"] = pd.concat([("mcap_q" + pq.astype(int).astype(str)), ("float_q" + uq.astype(int).astype(str))]).reindex(d.index)
    miss = {f: (d.loc[d.priced == 1, f].isna().mean(), d.loc[d.priced == 0, f].isna().mean()) for f in feats}
    fs_both = [f for f in feats if max(miss[f]) < 0.10]
    fs_gap = [f for f in feats if abs(miss[f][0] - miss[f][1]) < 0.05]
    oos_store = {}

    def subgroups():
        out = {"features": feats}
        for target in ("distress36", "bk36"):
            b = {k: v for k, v in baselines(target).items() if k in ("runway_rule", "size", "random")}
            oos, info = M.walk_forward(d, target, feats, TEST_YEARS, EMB, b)
            oos_store[target] = oos
            r = {"folds": info, "overall": {c[2:]: sub_metrics(oos, c, target) for c in ("p_hgb", "p_l1", "p_logit", "p_runway_rule", "p_size", "p_random")}}
            for dim in ("priced", "year", "size_grp", "sector"):
                r[f"by_{dim}"] = {"hgb": by_dim(oos, "p_hgb", target, dim)}
            r["by_priced_baselines"] = {bl: by_dim(oos, f"p_{bl}", target, "priced") for bl in ("runway_rule", "size", "random", "l1")}
            if target == "distress36" and "exit_detail_v1" in oos:
                neg = oos[oos.distress36 == 0]
                r["by_label_category"] = {}
                for cat, x in oos[oos.distress36 == 1].groupby("exit_detail_v1"):
                    z = pd.concat([neg, x]).assign(_y=lambda q: (q.distress36 == 1).astype(float))
                    r["by_label_category"][cat] = {"all": sub_metrics(z, "p_hgb", "_y"),
                                                   "priced": sub_metrics(z[z.priced == 1], "p_hgb", "_y"),
                                                   "unpriced": sub_metrics(z[z.priced == 0], "p_hgb", "_y")}
                r["v2_desc_with_existing_scores"] = {"all": sub_metrics(oos, "p_hgb", "distress36_v2_desc"),
                                                     **{("priced" if p else "unpriced"): sub_metrics(x, "p_hgb", "distress36_v2_desc")
                                                        for p, x in oos.groupby("priced")}}
            out[target] = json.loads(json.dumps(r, default=str))
        return out
    section(res, "survival_subgroups", subgroups)

    def probe(feat_list, label="_pr"):
        z = d.assign(_pr=d.priced.astype(float))
        tr, te = z[z.year <= 2016], z[z.year >= 2017]
        if not feat_list:
            return None
        p, _ = M.fit_predict(tr, te, feat_list, "hgb", "_pr")
        return r4(M.auc(te._pr, p))

    def ablation():
        sets = {"F1_full": feats, "F2_available_both_groups (<10 % trūksta abiejose)": fs_both,
                "F3_no_missingness_gap (skirtumas < 5 p. p.)": fs_gap}
        out = {"feature_sets": sets, "missing_by_priced": {f: [r4(a), r4(b)] for f, (a, b) in miss.items()}}
        rows = {}
        for name, fl in sets.items():
            if not fl:
                rows[name] = {"skipped": "nėra požymių"}
                continue
            oos, info = M.walk_forward(d, "distress36", fl, TEST_YEARS, EMB, {})
            rows[name] = {"n_features": len(fl), "all": sub_metrics(oos, "p_hgb", "distress36"),
                          "priced": sub_metrics(oos[oos.priced == 1], "p_hgb", "distress36"),
                          "unpriced": sub_metrics(oos[oos.priced == 0], "p_hgb", "distress36"),
                          "l1_all": sub_metrics(oos, "p_l1", "distress36"),
                          "price_availability_probe_auc": probe(fl)}
        base = oos_store.get("distress36")
        if base is not None and len(base):
            for bl in ("size", "runway_rule", "random"):
                rows[f"baseline_{bl}"] = {"all": sub_metrics(base, f"p_{bl}", "distress36"),
                                          "priced": sub_metrics(base[base.priced == 1], f"p_{bl}", "distress36"),
                                          "unpriced": sub_metrics(base[base.priced == 0], f"p_{bl}", "distress36")}
        if base is not None and len(base):
            rs = []
            for sd in range(20):
                rr = base.assign(_r=np.random.default_rng(1000 + sd).random(len(base)))
                rs.append(M.auc(rr.distress36.astype(int), rr._r))
            rows["baseline_random_20_seeds"] = {"mean": r4(np.mean(rs)), "min": r4(min(rs)), "max": r4(max(rs)),
                                                "note": "atsitiktinio balo AUC pasiskirstymas (20 sėklų); vienos sėklos 0,47 – atsitiktinis nuokrypis"}
        # F7: mokoma ir vertinama tik įmonėse su kainomis (ta pati walk-forward schema)
        dp = d[d.priced == 1]
        oos7, info7 = M.walk_forward(dp, "distress36", feats, TEST_YEARS, EMB, {})
        rows["F7_full_trained_priced_only"] = {"priced": sub_metrics(oos7, "p_hgb", "distress36") if len(oos7) else None,
                                               "folds_skipped": [y for y, v in info7.items() if v.get("skipped")]}
        out["results"] = rows
        return out
    section(res, "survival_ablation", ablation)

    def selection():
        """Kas „žino“ apie kainų buvimą: vieno kintamojo AUC (kainų buvimui), lyginant su kainų buvimo zondu."""
        z = d.copy()
        # pagalbiniai kintamieji (ne modelio požymiai)
        info = D["uni"]
        z["history_years"] = [((dt.date.fromisoformat(t) - (info.get(int(c)) or {}).get("first_filing", dt.date.fromisoformat(t))).days / 365.25)
                              if (info.get(int(c)) or {}).get("first_filing") else np.nan for c, t in zip(z.cik, z.t)]
        z["start_inferred"] = [float(((UV.listing_at(info.get(int(c)) or {}, dt.date.fromisoformat(t))[1] or {}).get("start_conf")) == "inferred")
                               for c, t in zip(z.cik, z.t)]
        z["n_features_present"] = z[feats].notna().sum(axis=1).astype(float)
        qcount = []
        for c, t in zip(z.cik, z.t):
            s = D["facts"].get(int(c)) or {}
            lo = (dt.date.fromisoformat(t) - dt.timedelta(days=400)).isoformat()
            qcount.append(float(sum(1 for x in (s.get("q") or {}).get("rev", []) if lo <= x[2] <= t)))
        z["q_reports_400d"] = qcount
        z["log_size"] = np.log(z.mcap.astype(float).clip(lower=1))
        z["listed_now"] = [float(bool((info.get(int(c)) or {}).get("listed_now"))) for c in z.cik]
        z["exit_by_today"] = [float((info.get(int(c)) or {}).get("status") not in ("active_listed",)) for c in z.cik]
        z["any_exit_36m"] = z.exit36_type.isin(["bankrupt", "acquired", "went_private", "delisted_other", "unknown"]).astype(float)
        y = z.priced.astype(float).values
        uni_auc = {}
        for f in feats + ["n_features_present", "q_reports_400d", "history_years", "start_inferred", "log_size"]:
            v = z[f].astype(float)
            uni_auc[f] = {"value_auc": r4(M.auc(y[v.notna().values], v[v.notna()].values)) if v.notna().sum() > 100 else None,
                          "missing_auc": r4(M.auc(y, v.isna().astype(float).values))}
        future = {k: r4(M.auc(y, z[k].values)) for k in ("listed_now", "exit_by_today", "any_exit_36m")}
        sec = {s: [int(len(x)), r4(x.priced.mean())] for s, x in z.groupby("sector")}
        return {"univariate_auc_for_price_availability": uni_auc,
                "future_status_auc_for_price_availability (paaiškinimui, ne požymis)": future,
                "priced_share_by_listed_now": {int(k): [int(len(x)), r4(x.priced.mean())] for k, x in z.groupby("listed_now")},
                "priced_share_by_any_exit_36m": {int(k): [int(len(x)), r4(x.priced.mean())] for k, x in z.groupby("any_exit_36m")},
                "priced_share_by_sector": sec,
                "size_measure_note": "su kainomis – rinkos kapitalizacija; be kainų – public float (sistemingai mažesnis matas)",
                "probe_full_features": probe(feats)}
    section(res, "selection_bias", selection)

    # ---------------- 3. 13F susiejimo auditas
    def f13_audit():
        grid = pd.read_csv(os.path.join(W13, "grid_13f.csv.gz"), dtype={"cusip6": str})
        diag13 = json.load(open(os.path.join(W13, "diag_13f.json")))
        names = pd.read_csv(os.path.join(W13, "names_13f.csv.gz"), dtype={"cusip6": str, "name": str}, keep_default_na=False)
        cn = {c: dict(zip(x.name, x["count"])) for c, x in names.groupby("cusip6") if x["count"].sum() >= 2}
        ciks = sorted(set(allu.cik.astype(int)))
        cik_names = names_from_submissions(sub_zip, ciks)
        mp = F13.build_mapping(cn, cik_names)
        cusips_of = defaultdict(set, F13.cusips_by_company(mp))
        # vardų indeksas: norm / core → cusip6
        by_norm, by_core = defaultdict(set), defaultdict(set)
        for c6, nm in cn.items():
            for n in nm:
                by_norm[F13.norm(n)].add(c6)
                c = F13.core(n)
                if len(c) >= 4:
                    by_core[c].add(c6)
        empty_names = int((names.name.str.strip() == "").sum())
        # įmonės-metų eilutės ir jų būsenos
        grid_by_t = {t: x for t, x in grid.groupby("t")}
        ok = allu[allu.t >= F13.FIRST_RELIABLE_T.isoformat()].copy()
        rows = []
        for c, t in zip(ok.cik, ok.t):
            s = D["facts"].get(int(c)) or {}
            sh = FT3.known((s.get("inst") or {}).get("shares"), dt.date.fromisoformat(t), 600)
            f = F13.company_features(int(c), dt.date.fromisoformat(t), grid_by_t, cusips_of, sh[1] if sh else None)
            f["shares_out"], f["shares_out_date"] = (sh[1], sh[0]) if sh else (None, None)
            rows.append(f)
        I = pd.DataFrame(rows, index=ok.index)
        ok = pd.concat([ok, I], axis=1)
        # 3.4 nulis ≠ trūksta: invariantai
        inv = {"zero_only_when_mapped": bool(((ok.inst_holders == 0) & (ok.inst_status == "unmapped")).sum() == 0),
               "unmapped_is_missing": bool(ok.loc[ok.inst_status == "unmapped", "inst_holders"].isna().all()),
               "before_data_is_missing": True,
               "status_counts": ok.inst_status.value_counts().to_dict(),
               "zero_rows": int((ok.inst_holders == 0).sum()), "missing_rows": int(ok.inst_holders.isna().sum())}
        g.check("13F: nesusieta niekada nelaikoma 0", inv["zero_only_when_mapped"] and inv["unmapped_is_missing"])
        # 3.1 nesusietų priežastys (įmonių lygiu)
        reason = {}
        for c in sorted(set(ok.loc[ok.inst_status == "unmapped", "cik"].astype(int))):
            nms = cik_names.get(c) or []
            cand_exact = set().union(*[by_norm.get(F13.norm(n), set()) for n in nms]) if nms else set()
            cand_core = set().union(*[by_core.get(F13.core(n), set()) for n in nms if len(F13.core(n)) >= 4]) if nms else set()
            cand = cand_exact | cand_core
            sts = Counter(mp.get(x, (None, "none"))[1] for x in cand)
            first_tok = (F13.core(nms[0]).split() or [""])[0] if nms else ""
            if not nms:
                r = "no_sec_name"
            elif sts.get("ambiguous"):
                r = "multiple_possible_ciks"
            elif sts.get("minority"):
                r = "name_only_minority_in_cusip"
            elif cand:
                r = "other"
            elif len(first_tok) >= 4 and any(k.startswith(first_tok + " ") or k == first_tok for k in by_core):
                r = "name_mismatch_partial"
            else:
                r = "no_13f_name_match (galimai nelaikoma 13F valdytojų arba kitas pavadinimas)"
            reason[c] = {"reason": r, "names": nms[:3], "candidates": sorted(cand)[:5], "candidate_status": dict(sts)}
        rc = Counter(v["reason"] for v in reason.values())
        rows_by_reason = Counter(reason[int(c)]["reason"] for c in ok.loc[ok.inst_status == "unmapped", "cik"])
        # susieta tik per buvusį pavadinimą (informacinė statistika)
        hist_only = 0
        for cik, c6s in cusips_of.items():
            nm = cik_names.get(cik) or []
            if len(nm) > 1:
                cur = {F13.norm(nm[0]), F13.core(nm[0])}
                if not any((F13.norm(n) in cur or F13.core(n) in cur) for c6 in c6s for n in cn.get(c6, {})):
                    hist_only += 1
        # 3.1 stratifikuota rankinės peržiūros imtis
        rnd = random.Random(SEED)
        by_st = defaultdict(list)
        for c6, (cik, st) in mp.items():
            by_st[st].append(c6)

        def info_c6(c6):
            cik, st = mp[c6]
            top = sorted(cn.get(c6, {}).items(), key=lambda kv: -kv[1])[:4]
            return {"cusip6": c6, "status": st, "cik": cik, "sec_names": (cik_names.get(cik) or [])[:3] if cik else None,
                    "top_13f_names": top, "total": int(sum(cn.get(c6, {}).values()))}
        sample = {}
        for st, k in (("exact", 30), ("core", 30), ("ambiguous", 20), ("minority", 15)):
            pool = sorted(by_st.get(st, []))
            # tik reikšmingi CUSIP6 (≥ 20 įrašų), kad peržiūra būtų prasminga
            pool = [x for x in pool if sum(cn.get(x, {}).values()) >= 20] or pool
            sample[st] = [info_c6(x) for x in rnd.sample(pool, min(k, len(pool)))]
        um = sorted(reason)
        sample["unmapped_companies"] = [{"cik": c, **reason[c]} for c in rnd.sample(um, min(20, len(um)))]
        # 3.2 > 150 %
        sus = ok[ok.inst_status == "suspicious_ownership_gt_150pct"]
        sus_rows = []
        for _, r in sus.iterrows():
            gt = grid_by_t.get(r.t)
            c6s = sorted(cusips_of.get(int(r.cik), []))
            per = gt[gt.cusip6.isin(c6s)][["cusip6", "holders", "shares"]].to_dict("records") if gt is not None else []
            for p in per:
                p["top_names"] = sorted(cn.get(p["cusip6"], {}).items(), key=lambda kv: -kv[1])[:2]
                p["status"] = mp.get(p["cusip6"], (None, "?"))[1]
            ratio = r.inst_own_pct
            nxt = FT3.known(((D["facts"].get(int(r.cik)) or {}).get("inst") or {}).get("shares"),
                            dt.date.fromisoformat(r.t) + dt.timedelta(days=400), 600)
            age = (dt.date.fromisoformat(r.t) - dt.date.fromisoformat(r.shares_out_date)).days if r.shares_out_date else None
            jump = (nxt[1] / r.shares_out) if nxt and r.shares_out else None
            top_c6 = max(per, key=lambda p: p["shares"]) if per else None
            if top_c6 and top_c6["status"] not in ("exact", "core"):
                cls = "mapping_suspect"
            elif jump and (jump > 3 or jump < 1 / 3):
                cls = "denominator_change (skaidymas / akcijų skaičiaus šuolis)"
            elif age is not None and age > 400:
                cls = "denominator_stale"
            elif ratio > 3:
                cls = "denominator_or_units"
            elif len(per) > 1 and sorted(p["shares"] for p in per)[-2] > 0.3 * top_c6["shares"]:
                cls = "multiple_share_classes_or_cusips"
            else:
                cls = "unexplained (galimi dublikatai / duomenų anomalija)"
            sus_rows.append({"cik": int(r.cik), "name": r["name"], "t": r.t, "ratio": r4(ratio), "inst_shares": r.inst_shares,
                             "shares_out": r.shares_out, "shares_out_date": r.shares_out_date, "next_year_shares_ratio": r4(jump),
                             "per_cusip6": per, "class": cls})
        # 3.3 keli CUSIP6: max vs suma (viršutinė riba); tikslią sąjungą skaičiuoja atskiras darbas
        multi, groups = [], []
        for _, r in ok[ok.inst_holders.notna()].iterrows():
            c6s = cusips_of.get(int(r.cik), set())
            if len(c6s) < 2:
                continue
            gt = grid_by_t.get(r.t)
            h = gt[gt.cusip6.isin(c6s)] if gt is not None else None
            if h is None or len(h) < 2:
                continue
            mx, sm = int(h.holders.max()), int(h.holders.sum())
            multi.append({"cik": int(r.cik), "t": r.t, "max": mx, "sum": sm, "n_c6_held": int(len(h)), "ratio": sm / mx if mx else None})
            if r.t[5:] == "12-31":
                groups.append({"cik": int(r.cik), "t": r.t, "cusip6": sorted(h.cusip6)})
        mdf = pd.DataFrame(multi)
        json.dump(groups, open(os.path.join(W44, "f13_multi_groups.json"), "w"))
        rsum = {}
        if len(mdf):
            rsum = {"rows_with_2plus_held_cusip6": int(len(mdf)), "share_of_rows_with_holders": r4(len(mdf) / max(1, ok.inst_holders.notna().sum())),
                    "sum_over_max_quantiles": {q: r4(mdf.ratio.quantile(q)) for q in (.5, .75, .9, .99)},
                    "share_ratio_le_1_05": r4((mdf.ratio <= 1.05).mean()), "share_ratio_gt_1_5": r4((mdf.ratio > 1.5).mean()),
                    "top_examples": mdf.sort_values("ratio", ascending=False).head(10).to_dict("records")}
        return {"mapping_version": F13.MAPPING_VERSION, "dropped_non_equity_issue_code": diag13.get("dropped_non_equity_issue_code"),
                "mapping_status": dict(Counter(st for _, st in mp.values())), "companies_mapped": len(cusips_of),
                "empty_issuer_name_rows": empty_names, "invariants": inv,
                "unmapped_rows": int((ok.inst_status == "unmapped").sum()), "unmapped_companies": len(reason),
                "unmapped_reasons_companies": dict(rc), "unmapped_reasons_rows": dict(rows_by_reason),
                "mapped_via_former_name_only_companies": hist_only,
                "cusip_reuse": "netestuojama: 13F pavadinimai agreguoti be datų; CUSIP pakartotinis naudojimas aptinkamas tik kaip „ambiguous“",
                "review_sample": sample, "suspicious_rows": sus_rows,
                "suspicious_classes": dict(Counter(x["class"] for x in sus_rows)), "multi_cusip6": rsum}
    section(res, "f13_audit", f13_audit)

    # ---------------- 4.2 SIC 6324 ir 4.3 bankų pajamos; sąrašas istoriniam SIC
    def sic_audit():
        out = {}
        z = allu[pd.to_numeric(allu.sic, errors="coerce") == 6324]
        out["sic6324"] = {"rows": int(len(z)), "companies": int(z.cik.nunique()), "names": sorted(set(z.name.dropna()))[:30],
                          "priced_rows": int(z.priced.sum())}
        if "dollar_vol_d" in allu:
            adv = pd.Series(np.where(allu.priced == 1, pd.to_numeric(allu.dollar_vol_d, errors="coerce"), np.nan), index=allu.index)
            mcap = pd.Series(np.where(allu.priced == 1, pd.to_numeric(allu.mcap, errors="coerce"), np.nan), index=allu.index)
            eff = {}
            for s in STR.STRATEGIES:
                st_ex = [EL.evaluate(s, m, a, sic)[0] for m, a, sic in zip(mcap[z.index], adv[z.index], z.sic)]
                st_in = [EL.evaluate(s, m, a, "9999")[0] for m, a in zip(mcap[z.index], adv[z.index])]
                eff[s.key] = {"as_insurer_excluded": dict(Counter(st_ex)), "if_included_as_non_financial": dict(Counter(st_in))}
            out["sic6324"]["eligibility_effect"] = eff
        # bankų pajamų žymos pagal finansinius metus (žaliuose companyfacts)
        bank_ciks = sorted({c for c, i in D["uni"].items() if FC.classify(i.get("sic"))["class"] == "bank"})
        cnt = defaultdict(Counter)
        in_univ = Counter(allu[allu.fin_class == "bank"].year)
        with zipfile.ZipFile(D["man"]["companyfacts"]["path"]) as zf:
            for c in bank_ciks:
                nm = f"CIK{c:010d}.json"
                try:
                    j = json.loads(zf.read(nm))
                except KeyError:
                    continue
                g_ = (j.get("facts") or {}).get("us-gaap") or {}
                yrs_any = set()
                for tag in BANK_REV_TAGS + ["Assets"]:
                    yrs = set()
                    for arr in ((g_.get(tag) or {}).get("units") or {}).values():
                        for x in arr:
                            if x.get("form") in ("10-K", "10-K/A") and x.get("fp") == "FY" and x.get("fy"):
                                yrs.add(int(x["fy"]))
                    for y in yrs:
                        if 2012 <= y <= 2021:
                            cnt[y][tag] += 1
                    yrs_any |= yrs if tag == "Assets" else set()
        tags_v3 = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet",
                   "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueGoodsNet", "RevenuesNetOfInterestExpense"]
        out["bank_revenue_tags"] = {"bank_ciks_in_listing_universe": len(bank_ciks), "v3_revenue_tags": tags_v3,
                                    "by_fiscal_year": {y: dict(cnt[y]) for y in sorted(cnt)},
                                    "bank_rows_in_v5_universe": {int(y): int(v) for y, v in sorted(in_univ.items())},
                                    "note": "fy – pateikimo finansiniai metai (companyfacts), skaičius – bankų su ≥ 1 10-K faktu šia žyma"}
        # istoriniam SIC: kiekvienai visatos įmonei 10-K accession sąrašas 2012–2022
        import orjson
        want = {f"CIK{int(c):010d}" for c in set(allu.cik.astype(int))}
        lst = {}
        with zipfile.ZipFile(sub_zip) as zs:
            names_ = zs.namelist()
            extras = defaultdict(list)
            for n in names_:
                if "-submissions-" in n and n[:13] in want:
                    extras[n[:13]].append(n)
            for n in names_:
                if n.endswith(".json") and "-submissions-" not in n and n[:13] in want:
                    m = orjson.loads(zs.read(n))
                    blocks = [(m.get("filings") or {}).get("recent") or {}] + [orjson.loads(zs.read(e)) for e in sorted(extras.get(n[:13], []))]
                    acc = []
                    for b in blocks:
                        for f, a, fd in zip(b.get("form") or [], b.get("accessionNumber") or [], b.get("filingDate") or []):
                            if f in ("10-K", "10-K405", "10-KSB") and "2012-01-01" <= fd <= "2022-12-31":
                                acc.append((fd, a))
                    lst[int(n[3:13])] = {"current_sic": m.get("sic"), "tenk": sorted(acc)}
        json.dump(lst, open(os.path.join(W44, "sic_tenk_list.json"), "w"))
        out["sic_list_companies"] = len(lst)
        return out
    section(res, "sic_audit", sic_audit)

    res["guards"] = g.results
    res["finished"] = dt.datetime.now(dt.timezone.utc).isoformat()
    res["status"] = "ok" if all(x["ok"] for x in g.results) and all(v.get("_status") == "ok" for v in res.values() if isinstance(v, dict) and "_status" in v) else "partial"
    json.dump(res, open(os.path.join(OUT, "results.json"), "w"), ensure_ascii=False, indent=1, default=str)
    log("baigta:", res["status"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
