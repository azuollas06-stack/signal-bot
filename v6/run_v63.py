"""InvestAI V6.3 – tikslų skaičiavimas ir auditai (savininko patvirtinta 2026-12-07). BE mokymo, BE H1, BE 2022+ kohortų.

  python -m v6.run_v63      # work_v6/v62_panel.csv.gz – V6.2 lentelė (artefaktas, SHA tikrinamas)

A, B šeimos – etiketės (v6/targets_v6.py). C šeima – tik duomenų paruošimas: būsenų apskaita ir D1 duomenų vartai (išbrauktų
įmonių kainų aprėptis); grąžos ir etiketės NESKAIČIUOJAMOS (vartai neperžengiami).
Rezultatai: out_v6/stage3/ (neperrašoma, jei manifestas jau yra).
"""
import datetime as dt
import gzip
import hashlib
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
from v3 import features as FT3
from v4 import run_v4 as R4
from v5 import features_v5 as F5
from v5 import fin_class as FC
from v5 import targets as T5
from v5.run_stage2 import truncate_facts

from . import features_v6 as FV
from . import profile as P
from . import targets_v6 as TV

T0 = time.time()
OUT = os.path.join(os.getenv("V6_OUT", "out_v6"), "stage3")
PANEL = os.getenv("V6_PANEL", "work_v6/v62_panel.csv.gz")
V62 = "out_v6/stage2"
FS_SHA = "b7ece3bd206ec3fbadf46411f97cd7a399b7108da371327f28af9e6c6a9bc73c"
C_TARGETS = {"ret_rel_spy_12_v1": 12, "ret_rel_spy_36_v1": 36, "ret_rel_spy_60_v1": 60, "top_q_rel_spy_12_v1": 12, "top_q_rel_spy_36_v1": 36,
             "ret_rel_sector_12_v1": 12, "ret_rel_sector_36_v1": 36, "ret_rel_iwm_36_v1": 36, "ret_rel_iwm_60_v1": 60, "mdd50_12_v1": 12,
             "underperf_severe_36_v1": 36}
GATE_ALL, GATE_BK = 0.90, 0.80
r4 = P.r4


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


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


def frozen_sha():
    fs = json.load(open(os.path.join(V62, "feature_set_v6.json")))
    x = dict(fs)
    s = x.pop("sha256")
    x.pop("sha256_method", None)
    return s, P.canonical_sha(x), fs


def row_ctx(r, D):
    info = D["uni"].get(int(r.cik)) or {}
    t = dt.date.fromisoformat(r.t)
    _, iv = UV.listing_at(info, t)
    ex = {m: UV.exit_within(iv, t, m) if iv else (False, None) for m in (12, 36, 60)}
    sic_h = None if r.sic_hist != r.sic_hist else str(r.sic_hist).split(".")[0]
    return {"fin_class": FC.classify(sic_h)["class"] if sic_h else r.fin_class, "fin_class_current": r.fin_class, "sic": sic_h,
            "priced": int(r.priced) == 1, "mcap": r.mcap if int(r.priced) == 1 else None,
            "px": D["prices"].get(r.tic) if isinstance(r.tic, str) else None, "exit": ex, "iv_end": (iv or {}).get("end")}


def price_state(priced, end, cut, px, exited):
    """C šeimos kainų būsena be grąžų. end – lango pabaigos mėnuo; cut – einamasis (nebaigtas) mėnuo."""
    if not priced:
        return "not_priced_at_t"
    if end >= cut:                                       # lango pabaigos mėnuo dar nebaigtas
        return "incomplete_window"
    if px is not None and (px.index >= end).any():
        return "price_available_at_end"
    return "exit_in_window" if exited else "price_gap"


def recompute_from_prov(tid, p):
    """Nepriklausomas etiketės perskaičiavimas tik iš išsaugotos kilmės (be faktų paieškos)."""
    v = lambda k: (p.get(k) or [None, None])[1]
    if tid.startswith("hg_biz"):
        n = {"hg_biz_g12_v1": 1, "hg_biz_g36_v1": 3, "hg_biz_g60_v1": 5}[tid]
        ratio = v(f"rev_{n}") / p["base_rev"][1] if v(f"rev_{n}") is not None else None
        g = None if ratio is None else ratio >= {1: 1.25, 3: 1.75, 5: 2.5}[n]
        if n == 1:
            return g
        if n == 3:
            m0, m3 = p.get("margin_0"), p.get("margin_3")
            return TV.AND(g, None if m0 is None or m3 is None else m3 >= m0 - 0.05)
        return TV.AND(g, None if v("opinc_5") is None else v("opinc_5") > 0)
    if tid == "qv_q12_v1":
        op, cfo, cx = v("opinc_1"), v("cfo_1"), v("capex_1")
        return TV.AND(None if op is None else op > 0, None if cfo is None or cx is None else cfo - cx > 0)
    if tid in ("qv_q36_v1", "qv_q60_v1"):
        n = 3 if tid == "qv_q36_v1" else 5
        c = []
        for k in range(1, n + 1):
            op, cfo, cx = v(f"opinc_{k}"), v(f"cfo_{k}"), v(f"capex_{k}")
            c += [None if op is None else op > 0, None if cfo is None or cx is None else cfo - cx > 0]
        c.append(None if p.get("roic_avg") is None else p["roic_avg"] >= 0.08)
        c += [None if g is None else g <= 0.05 for g in p.get("share_growth") or []]
        return TV.AND(*c)
    if tid == "qv_deterioration36_v1":
        m0 = p.get("margin_0")
        h = []
        for k in range(1, 4):
            op, mk = v(f"opinc_{k}"), p.get(f"margin_{k}")
            h.append(TV.OR(None if op is None else op < 0, None if m0 is None or mk is None else mk < m0 - 0.10))
        return TV.OR(*h)
    return None


def main():
    os.makedirs(OUT, exist_ok=True)
    if os.path.exists(os.path.join(OUT, "manifest.json")):
        print("out_v6/stage3/manifest.json jau yra – neperrašoma", flush=True)
        return 2
    today = dt.date.today()
    g = G2.Guards()
    env = RG2.environment()
    res = {"stage": "V6.3", "started": dt.datetime.now(dt.timezone.utc).isoformat(), "code_commit": env.get("git_sha"), "today": today.isoformat(),
           "no_training": True, "h1_computed": False, "thresholds": {k: getattr(TV, k) for k in (
               "BASE_MIN_REV", "QV_MCAP_MIN", "ROIC_MIN", "SHARE_GROWTH_MAX", "HG_MARGIN_TOL", "QV_DETERIORATION", "FILING_LAG_DAYS", "END_TOL_DAYS")},
           "owner_interpretations": {"share_growth": "kiekvienais metais ≤ 5 % (2026-12-07)", "deterioration": "bet kuriuo metiniu tašku t+12/24/36 (2026-12-07)"},
           "not_computed": TV.NOT_COMPUTED}
    s0, s1, fs = frozen_sha()
    res["feature_set_v6"] = {"stored_sha": s0, "recomputed_sha": s1, "expected": FS_SHA}
    g.check("V6.2 užšaldytas rinkinys nepakeistas", s0 == s1 == FS_SHA, res["feature_set_v6"])
    tids = set(TV.TARGETS) | set(C_TARGETS)
    leaks = sorted(tids & set(sum((v for v in fs["sets"].values() if isinstance(v, list)), [])))
    g.check("tikslai nėra tarp V6.2 požymių", not leaks, leaks)
    v62 = json.load(open(os.path.join(V62, "results.json")))
    psha = sha_file(PANEL)
    res["panel"] = {"path": PANEL, "sha256": psha, "expected_sha256": v62["panel"]["panel_sha256"], "v62_data_version": v62["data_version"]}
    g.check("V6.2 lentelė – ta pati (SHA-256)", psha == v62["panel"]["panel_sha256"], res["panel"])
    df = pd.read_csv(PANEL, low_memory=False)
    g.check("tik kūrimo kohortos 2012–2021", int(df.year.min()) >= 2012 and int(df.year.max()) <= 2021, [int(df.year.min()), int(df.year.max())])
    df = df[["cik", "t", "year", "priced", "tic", "mcap", "sic", "sic_hist", "sector_hist", "fin_class", "szq", "pfq", "public_float", "listed_now"]].copy()
    res["panel"]["rows"] = int(len(df))
    F5.extend_xbrl()
    FV.extend_xbrl()
    D = R4.load(today, g)
    res["data_version_labels"] = "v6s3-" + D["data_version"]
    log("duomenys įkelti")

    # ================= A, B tikslai
    rows, provs, ctxs = [], [], {}
    for i, r in enumerate(df.itertuples(index=False)):
        ctx = row_ctx(r, D)
        ctxs[i] = ctx
        s = D["facts"].get(int(r.cik))
        out = TV.compute(s, r.t, list(TV.TARGETS), today, ctx)
        rec = {"cik": int(r.cik), "t": r.t, "year": int(r.year), "fin_class_hist": ctx["fin_class"]}
        for tid, x in out.items():
            rec[tid] = x["label"]
            rec[f"{tid}__status"] = x["status"]
            rec[f"{tid}__exit_type"] = x["exit_type"]
            rec[f"{tid}__scen_bankrupt"] = x["scen_bankrupt"]
            rec[f"{tid}__available"] = TV.availability_date(x["prov"]) if x["status"] == "complete" else None
            rec[f"{tid}__window_end"] = TV.add_months(r.t, TV.TARGETS[tid][1]).isoformat()
            if x["status"] == "complete":
                provs.append({"cik": int(r.cik), "t": r.t, "target": tid, "label": x["label"], "prov": x["prov"]})
        rows.append(rec)
        if i % 5000 == 0:
            log("eilutės", i)
    L = pd.DataFrame(rows)
    full = pd.concat([df.reset_index(drop=True), L.drop(columns=["cik", "t", "year"])], axis=1)
    tids = list(TV.TARGETS)

    # ================= nepriklausomi patikrinimai
    def checks():
        out = {}
        by = {}
        bad_rec, bad_t = {}, {}
        for p in provs:
            ok = recompute_from_prov(p["target"], p["prov"])
            if ok is None or float(ok) != p["label"]:
                bad_rec[p["target"]] = bad_rec.get(p["target"], 0) + 1
            if TV.used_periods_after_t(p["prov"], p["t"]):
                bad_t[p["target"]] = bad_t.get(p["target"], 0) + 1
            by[p["target"]] = by.get(p["target"], 0) + 1
        out["recompute_from_provenance"] = {"checked": by, "mismatches": bad_rec}
        out["periods_after_t"] = {"violations": bad_t}
        g.check("etiketės perskaičiuojamos iš kilmės", not bad_rec, bad_rec)
        g.check("ateities įrašai po t, bazė ≤ t", not bad_t, bad_t)
        smp = df.sample(min(500, len(df)), random_state=73).index
        diff, det = {}, 0
        for i in smp:
            r = df.loc[i]
            s = D["facts"].get(int(r.cik))
            if not s:
                continue
            for tid in tids:
                lim = TV.filed_by(r.t, TV.TARGETS[tid][1])
                a = TV.compute(s, r.t, [tid], today, ctxs[i])[tid]
                b = TV.compute(truncate_facts(s, lim), r.t, [tid], today, ctxs[i])[tid]
                c = TV.compute(s, r.t, [tid], today, ctxs[i])[tid]
                same = lambda x, y: (x["status"] == y["status"]) and ((x["label"] != x["label"] and y["label"] != y["label"]) or x["label"] == y["label"])
                if not same(a, b):
                    diff[tid] = diff.get(tid, 0) + 1
                if not same(a, c):
                    det += 1
        out["truncated_after_filing_limit"] = {"sample": len(smp), "diffs": diff}
        out["determinism"] = {"sample": len(smp), "diffs": det}
        g.check("etiketės nekinta pašalinus faktus po t + horizontas + 120 d.", not diff, diff)
        g.check("deterministiška", det == 0, det)
        # palyginimas su V5 biz25 / quality_next (nepriklausomas ankstesnis įgyvendinimas)
        cmp_ = {"hg_biz_g12_v1": {}, "qv_q12_v1": {}}
        for i, r in enumerate(df.itertuples(index=False)):
            s = D["facts"].get(int(r.cik))
            b = TV.base(s, r.t) if s else None
            v5 = T5.business_labels(s, dt.date.fromisoformat(r.t), b[0] if b else None)
            for tid, k in (("hg_biz_g12_v1", "biz25"), ("qv_q12_v1", "quality_next")):
                a, o = full.at[i, tid], v5[k]
                st = full.at[i, f"{tid}__status"]
                key = ("both" if a == a and o == o else "v6_only" if a == a else f"v5_only:{st}" if o == o else "neither")
                if key == "both":
                    key = "both_agree" if a == o else "both_disagree"
                cmp_[tid][key] = cmp_[tid].get(key, 0) + 1
        out["v5_comparison"] = cmp_
        return out

    section(res, "checks", checks)

    # ================= embargo ir persidengimai
    def embargo():
        out = {}
        for tid in tids:
            m = TV.TARGETS[tid][1]
            c = full[full[f"{tid}__status"] == "complete"]
            av = pd.to_datetime(c[f"{tid}__available"])
            wend = pd.to_datetime(c[f"{tid}__window_end"])
            years = list(range(2014, 2022))
            req = None
            tab = {}
            for E in range(1, 8):
                leak = win = 0
                for Y in years:
                    tr = c.year <= Y - E
                    ty = pd.Timestamp(f"{Y}-12-31")
                    leak += int((av[tr] > ty).sum())
                    win += int((wend[tr] > ty).sum())
                tab[E] = {"label_known_after_test_date": leak, "window_overlaps_test_date": win}
                if req is None and leak == 0 and win == 0:
                    req = E
            lag = (av - pd.to_datetime(c.t)).dt.days
            out[tid] = {"horizon_months": m, "protocol_min_embargo_years": m // 12, "required_embargo_years_observed": req, "by_embargo": tab,
                        "label_availability_lag_days": {"median": float(lag.median()) if len(lag) else None,
                                                        "p95": float(lag.quantile(.95)) if len(lag) else None, "max": float(lag.max()) if len(lag) else None}}
        return out

    section(res, "embargo", embargo)

    # ================= aprėptis ir kokybė
    def coverage():
        out = {}
        for tid in tids:
            st = full[f"{tid}__status"]
            lab = full[tid]
            c = full[st == "complete"]
            rec = {"status_counts": st.value_counts().to_dict(), "positives": int((lab == 1).sum()), "negatives": int((lab == 0).sum()),
                   "positive_rate": r4(lab[st == "complete"].mean()) if len(c) else None,
                   "exit_types": full.loc[st == "exit_in_window", f"{tid}__exit_type"].fillna("unknown").value_counts().to_dict(),
                   "scenario_bankrupt": {"labels": int(full[f"{tid}__scen_bankrupt"].notna().sum()), "positive_rate": r4(full[f"{tid}__scen_bankrupt"].mean())}}
            def grp(col):
                o = {}
                for k, x in full.groupby(col, dropna=False):
                    s_, l_ = x[f"{tid}__status"], x[tid]
                    o[str(k)] = {"n": int(len(x)), "complete": int((s_ == "complete").sum()), "pos": int((l_ == 1).sum()), "neg": int((l_ == 0).sum()),
                                 "labeled_share": r4((s_ == "complete").mean()), "positive_rate": r4(l_.mean()) if l_.notna().any() else None,
                                 "states": s_.value_counts().to_dict()}
                return o
            rec["by_year"] = grp("year")
            rec["by_priced"] = grp("priced")
            rec["by_size_mixed"] = grp("szq")
            rec["by_public_float_quintile"] = grp("pfq")
            rec["by_sector_hist"] = grp("sector_hist")
            rec["by_listed_now"] = grp("listed_now")
            per = c.groupby("cik")[tid]
            rec["by_company"] = {"companies_total": int(full.cik.nunique()), "companies_labeled": int(c.cik.nunique()),
                                 "labels_per_company_median": float(per.size().median()) if len(c) else None,
                                 "labels_per_company_max": int(per.size().max()) if len(c) else None,
                                 "companies_with_positive": int((per.max() == 1).sum()) if len(c) else 0,
                                 "top10_company_share_of_positives": r4(c[c[tid] == 1].cik.value_counts().head(10).sum() / max(1, (c[tid] == 1).sum()))}
            fin_diff = int(((full.fin_class_hist.isin(TV.FIN_EXCLUDED)) != (full.fin_class.isin(TV.FIN_EXCLUDED))).sum())
            rec["fin_class_hist_vs_current_disagree_rows"] = fin_diff
            out[tid] = rec
        return out

    section(res, "coverage", coverage)

    def selection():
        out = {}
        for tid in tids:
            st = full[f"{tid}__status"]
            elig = ~st.isin(["excluded_financial", "below_size_threshold", "size_unknown", "base_too_small", "incomplete_window"])
            x = full[elig]
            lab = (x[f"{tid}__status"] == "complete").astype(float)
            o = {"eligible_rows": int(len(x))}
            for col in ("priced", "listed_now"):
                o[f"labeled_share_by_{col}"] = {str(k): r4(v.mean()) for k, v in lab.groupby(x[col])}
                o[f"positive_rate_by_{col}"] = {str(k): r4(v[tid].mean()) for k, v in x.groupby(col)}
            a = P.auc(x.listed_now.values, lab.values) if x.listed_now.nunique() > 1 else None
            o["labeled_vs_listed_now_auc"] = r4(max(a, 1 - a)) if a is not None else None
            out[tid] = o
        return out

    section(res, "selection", selection)

    # ================= C šeima: būsenų apskaita ir D1 vartai (be grąžų)
    def c_family():
        cut = pd.Timestamp(today).to_period("M").to_timestamp()
        out = {"policy": "Grąžos ir etiketės NESKAIČIUOTOS. Tik kainų prieinamumo būsenos ir išbrauktų įmonių kainų aprėptis (D1 vartai)."}
        gate = {}
        for m in (12, 36, 60):
            st, ex_cov, ex_n, bk_cov, bk_n, by_type = [], 0, 0, 0, 0, {}
            for i, r in enumerate(df.itertuples(index=False)):
                ctx = ctxs[i]
                ex, typ = ctx["exit"][m]
                end = pd.Timestamp(TV.add_months(r.t, m)).to_period("M").to_timestamp()
                px = ctx["px"]
                has_t = px is not None and FT3.price_at(px, dt.date.fromisoformat(r.t))[2] >= 0 and \
                    px.index[FT3.price_at(px, dt.date.fromisoformat(r.t))[2]] >= pd.Timestamp(r.t) - pd.Timedelta(days=31)
                if ex:
                    ex_n += 1
                    e = pd.Timestamp(ctx["iv_end"])
                    covered = px is not None and has_t and px.index.max() >= e - pd.Timedelta(days=45)
                    ex_cov += int(covered)
                    by_type.setdefault(typ or "unknown", [0, 0])
                    by_type[typ or "unknown"][0] += 1
                    by_type[typ or "unknown"][1] += int(covered)
                    if typ == "bankrupt":
                        bk_n += 1
                        bk_cov += int(covered)
                st.append(price_state(int(r.priced) == 1, end, cut, px, ex))
            gate[m] = {"exits_in_window": ex_n, "exits_with_price_through_exit": ex_cov, "coverage": r4(ex_cov / ex_n) if ex_n else None,
                       "bankrupt_exits": bk_n, "bankrupt_with_price": bk_cov, "bankrupt_coverage": r4(bk_cov / bk_n) if bk_n else None,
                       "by_exit_type": {k: {"n": v[0], "with_price": v[1]} for k, v in by_type.items()},
                       "gate_pass": bool(ex_n and ex_cov / ex_n >= GATE_ALL and (bk_n == 0 or bk_cov / bk_n >= GATE_BK)),
                       "price_states": pd.Series(st).value_counts().to_dict()}
        out["d1_gate"] = gate
        out["targets"] = {tid: {"horizon_months": m, "status": "BLOCKED_BY_D1_GATE" if not gate[m]["gate_pass"] else "NOT_COMPUTED_PENDING_APPROVAL",
                                "price_states": gate[m]["price_states"]} for tid, m in C_TARGETS.items()}
        return out

    section(res, "c_family", c_family)

    # ================= rezultatų failai ir manifestas
    tcols = ["cik", "t", "year", "priced", "fin_class", "fin_class_hist"] + [c for c in full.columns if c.split("__")[0] in tids]
    tpath = os.path.join(OUT, "targets_v6.csv.gz")
    full[tcols].to_csv(tpath, index=False, compression={"method": "gzip", "mtime": 0})
    ppath = os.path.join(OUT, "target_provenance_v6.jsonl.gz")
    with gzip.GzipFile(ppath, "wb", mtime=0) as f:
        for p in provs:
            f.write((json.dumps(p, sort_keys=True, default=str) + "\n").encode())
    label_sha = hashlib.sha256(pd.util.hash_pandas_object(full[["cik", "t"] + tids].fillna(-1), index=False).values.tobytes()).hexdigest()
    res["guards"] = g.results
    res["finished"] = dt.datetime.now(dt.timezone.utc).isoformat()
    res["status"] = "ok" if all(v.get("_status") == "ok" for v in res.values() if isinstance(v, dict) and "_status" in v) and all(x["ok"] for x in g.results) else "partial"
    rpath = os.path.join(OUT, "results.json")
    json.dump(res, open(rpath, "w"), ensure_ascii=False, indent=1, default=str)
    man = {"stage": "V6.3", "created": res["finished"], "code_commit": res["code_commit"], "dev_cohorts": "2012–2021", "h1_computed": False,
           "data_version_labels": res["data_version_labels"], "v62_panel": res["panel"], "feature_set_v6_sha256": s0,
           "targets_computed": tids, "c_targets": {k: v["status"] for k, v in res["c_family"].get("targets", {}).items()},
           "not_computed": TV.NOT_COMPUTED, "label_values_sha256": label_sha, "thresholds": res["thresholds"],
           "files": {os.path.basename(p): {"sha256": sha_file(p), "bytes": os.path.getsize(p)} for p in (tpath, ppath, rpath)}}
    json.dump(man, open(os.path.join(OUT, "manifest.json"), "w"), ensure_ascii=False, indent=1)
    log("baigta", res["status"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
