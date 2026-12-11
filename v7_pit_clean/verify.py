"""C4 dviguba PIT patikra visoms kūrimo eilutėms (2012–2021) ir V6.2 / V6.3 palyginimas. Jokio mokymo, prognozių ar H1.

  python -m v7_pit_clean.verify fetch --out out_c4                    # SEC bulk failai + šaltinių manifestas
  python -m v7_pit_clean.verify facts --year 2015 --out out_c4/parts   # faktų požymiai: kelias A vs B, V6.2 grandinė, etiketės
  python -m v7_pit_clean.verify events --out out_c4/parts              # 8-K, NT, FS&Notes: kelias A vs B, šaltinio spragos
  python -m v7_pit_clean.verify aggregate --out out_c4                 # suvestinė

Kelias A: visi faktai → `asof_cf` (filtras viduje) → serijos → formulės.
Kelias B: faktai apkarpomi nepriklausomu `truncate_independent` → tos pačios serijos ir formulės.
Reikalaujama: identiški PIT faktų rinkiniai, identiškos visų požymių reikšmės (NaN vietos, 0 / NaN), serijose nėra faktų su filed > t.
V6.2 grandinė (tik priskyrimui): F0 lentelė; F1 užšaldytas kelias su dabartiniais duomenimis; F2 + PIT apkarpymas;
F3 + latest ir vienetai; F4 = C4 (tuščios serijos pašalintos, pakeitimai).
"""
import argparse
import datetime as dt
import glob
import json
import math
import os
import time
import zipfile

import numpy as np
import pandas as pd

from . import asof as A
from . import build as B
from . import semantics_b as SB
from . import strict as ST

PANEL = os.getenv("V6_PANEL", "work_v6/v62_panel.csv.gz")
TARGETS = "out_v6/stage3/targets_v6.csv.gz"
TARGETS_SHA = "c78e7e56d0c4d25e977b794cc6bf7d267916a79dc8e802d6c77d7684954ddedd"
PANEL_SHA = "133511da044e7b8262fbb846337d692eedabc54b75d6860972078f18eb6eefe9"
WORK = os.getenv("C4_WORK", "work_c4")
FEATURE_LISTS = "out_v6/h1_models/feature_lists.json"
MCAP_DEPENDENT = {"fcf_yield", "bm", "ev", "ev_sales", "ebitda_ev", "ps", "log_mcap", "mcap", "eq_issue_mcap"}
EX = 20


def model_features():
    fl = json.load(open(FEATURE_LISTS))
    return sorted({f for v in fl.values() for f in v["features"]})


def same(a, b, tol=0.0):
    an = a is None or (isinstance(a, float) and math.isnan(a))
    bn = b is None or (isinstance(b, float) and math.isnan(b))
    if an or bn:
        return an and bn
    if isinstance(a, str) or isinstance(b, str):
        return a == b
    return a == b or abs(float(a) - float(b)) <= tol * max(1.0, abs(float(a)))


def raw_pit(cf, t):
    """F2: užšaldyta politika (visos versijos, visi vienetai), tik filed ≤ t ir end ≤ t."""
    ts = str(t)[:10]
    out = {"facts": {}}
    for tax, node in ((cf or {}).get("facts") or {}).items():
        for tag, tnode in node.items():
            units = {u: [f for f in arr if f.get("filed", "9") <= ts and f.get("end", "9") <= ts] for u, arr in (tnode.get("units") or {}).items()}
            units = {u: v for u, v in units.items() if v}
            if units:
                out["facts"].setdefault(tax, {})[tag] = {"units": units}
    return out


def frozen_series(cf):
    B.ensure_extensions()
    from v3 import xbrl as XB
    return XB.company_series(cf) if cf and (cf.get("facts") or {}).get("us-gaap") else None


# ---------------------------------------------------------------- šaltiniai
def fetch(out):
    from v2 import settings as S2
    from v2 import sources as SRC
    os.makedirs(WORK, exist_ok=True)
    man = {"created": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "provider": "U.S. SEC (EDGAR bulk)",
           "archive_id": "NOT_ARCHIVED – privati nekintama saugykla nepaskirta (savininko sprendimas); failai – tik laikinas workflow artefaktas",
           "files": {}}
    for name, url in (("companyfacts.zip", S2.SEC_COMPANYFACTS), ("submissions.zip", S2.SEC_SUBMISSIONS)):
        t0 = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        info = SRC.download(url, os.path.join(WORK, name))
        man["files"][name] = {"url": url, "retrieved_utc": t0, "sha256": info.get("sha256"), "bytes": os.path.getsize(os.path.join(WORK, name)),
                              "last_modified": info.get("last_modified") or info.get("Last-Modified")}
    man["data_version"] = "c4src-" + "-".join(v["sha256"][:12] for v in man["files"].values())
    os.makedirs(out, exist_ok=True)
    json.dump(man, open(os.path.join(out, "source_manifest.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(man, ensure_ascii=False))


def load_cf(ciks):
    """Grąžina vienetinę (vienos įmonės) talpyklą su .get(cik).

    Atminčiai taupyti: vienu metu laikomas tik vienos įmonės JSON (eilutės
    apdorojamos sugrupuotos pagal CIK). Rezultatai identiški pilnam įkėlimui."""
    return _LazyCF({int(c) for c in ciks})


class _LazyCF:
    def __init__(self, ciks):
        self.z = zipfile.ZipFile(os.path.join(WORK, "companyfacts.zip"))
        names = set(self.z.namelist())
        self.names = {c: f"CIK{c:010d}.json" for c in ciks if f"CIK{c:010d}.json" in names}
        self.cur = (None, None)

    def get(self, cik):
        import orjson
        cik = int(cik)
        if self.cur[0] != cik:
            n = self.names.get(cik)
            self.cur = (cik, None if n is None else orjson.loads(self.z.read(n)))
        return self.cur[1]


# ---------------------------------------------------------------- faktų požymiai
def strict_checks(res, f, cik, t):
    """S2-A invariantas: griežta (A) = V6.2 ARBA NaN. Šešiems S2-B požymiams A saugoma `__strictA` (pagrindinė – B), todėl
    tikrinamas `__strictA` stulpelis. Aprėptis skaičiuojama pagrindiniam stulpeliui (šešiems – B)."""
    for k in ST.FACT_STRICT + ST.AUX_STRICT:
        a = f.get(k + SB.STRICT_A) if k in SB.FEATURES else f.get(k)
        m, b = f.get(k), f.get(k + ST.SUFFIX)
        cv = res["strict_coverage"].setdefault(k, [0, 0])
        cv[0] += int(not same(m, None))
        cv[1] += int(not same(b, None))
        if not same(a, None) and not same(a, b, 1e-12):
            res["strict_invariant_fail"] += 1
            res.setdefault("strict_invariant_fail_by_feature", {})[k] = res.get("strict_invariant_fail_by_feature", {}).get(k, 0) + 1
            if len(res["strict_examples"]) < EX:
                res["strict_examples"].append([cik, t, k, a, b])
        if k in SB.FEATURES and not same(m, None) and same(b, None):   # B reikšmė, kai V6.2 – NaN (aprašomoji)
            d = res.setdefault("b_value_where_v62_nan", {})
            d[k] = d.get(k, 0) + 1


def b_checks(res, f, fv2, ev, cik, t):
    """S2-B: invariantai, regresija prieš v2 (A), išvestų nulių įrodymų patikra, aprėptis (bendra, pagal įmonę)."""
    for k, v in fv2.items():                                           # nesusiję požymiai nepasikeitė; A = __strictA
        if k in SB.FEATURES:
            if not same(v, f.get(k + SB.STRICT_A)):
                res["b_strictA_regression_fail"] += 1
        elif not k.startswith("__b_") and not same(v, f.get(k)):
            res["unaffected_changed"][k] = res["unaffected_changed"].get(k, 0) + 1
    comps = {c: (f.get(f"__b_comp_{c}"), f.get(f"__b_reason_{c}")) for c in ("sti",) + SB.DEBT_PARTS}
    inferred = [c for c, (a, _) in comps.items() if a == "never_reported_zero"]
    if inferred:                                                       # įrodymų įrašas kiekvienam išvestam 0
        e = json.loads(f.get("__b_evidence") or "{}")
        ok = bool(e.get("anchor")) and ev["n_facts_le_t"] > 0 and sorted(e.get("inferred_zero", [])) == sorted(inferred)
        for c in inferred:
            ok &= not any(sum(ev["concepts"].get(x, [0, 0, 0])[:3]) for x in SB.OPTIONAL[c]["registered"] + SB.OPTIONAL[c]["alternatives"])
        if all(c in inferred for c in SB.DEBT_PARTS):
            ok &= not any(ev["concepts"].get(x, [0, 0, 0, 0])[3] for x in SB.DEBT_EVIDENCE)
        if not ok:
            res["b_inferred_zero_evidence_fail"] += 1
            if len(res["b_examples"]) < EX:
                res["b_examples"].append(["evidence_trail", cik, t, f.get("__b_evidence")])
    year = int(str(t)[:4])
    for k in SB.FEATURES:
        a, b, z = f.get(k + SB.STRICT_A), f.get(k), f.get(k + SB.V62)
        if not same(a, None) and not same(b, a, 1e-12):
            res["b_vs_a_fail"] += 1
            if len(res["b_examples"]) < EX:
                res["b_examples"].append(["b_vs_a", cik, t, k, a, b])
        if not same(b, None) and not same(z, None) and not same(b, z, 1e-12):
            res["b_vs_v62_fail"] += 1
            if len(res["b_examples"]) < EX:
                res["b_examples"].append(["b_vs_v62", cik, t, k, b, z])
        opt = [c for c in SB.RULES[k]["optional"] if c in comps]
        c = res["b_coverage"].setdefault(k, {"eligible": 0, "a_nonmissing": 0, "b_nonmissing": 0, "v62_nonmissing": 0, "b_inferred_zero": 0,
                                               "b_explicit_zero": 0, "b_missing_unknown": 0, "b_previously_reported_missing": 0,
                                               "b_mandatory_missing": 0, "b_formula_nan": 0, "missing_unknown_reasons": {}})
        c["eligible"] += 1
        c["a_nonmissing"] += int(not same(a, None))
        c["b_nonmissing"] += int(not same(b, None))
        c["v62_nonmissing"] += int(not same(z, None))
        stt = f.get(f"__b_status_{k}") or ""
        if not same(b, None):
            c["b_inferred_zero"] += int(any(comps[x][0] == "never_reported_zero" for x in opt))
            c["b_explicit_zero"] += int(any(comps[x][0] == "explicit_zero" for x in opt))
        elif stt.startswith("nan_optional_unknown"):
            c["b_missing_unknown"] += 1
            rs = sorted({comps[x][1] for x in opt if comps[x][0] == "missing_unknown"})
            c["b_previously_reported_missing"] += int("reported_le_t_not_current" in rs)
            for x in rs:
                c["missing_unknown_reasons"][x] = c["missing_unknown_reasons"].get(x, 0) + 1
        elif stt.startswith("nan_mandatory"):
            c["b_mandatory_missing"] += 1
        else:
            c["b_formula_nan"] += 1
        bc = res["b_by_company"].setdefault(str(cik), {}).setdefault(k, [0, 0, 0, 0])
        bc[0] += 1
        bc[1] += int(not same(a, None))
        bc[2] += int(not same(b, None))
        bc[3] += int(not same(b, None) and any(comps[x][0] == "never_reported_zero" for x in opt))


def facts(year, out):
    from v3 import features as FT3
    from v3 import settings as S3
    from v6 import targets_v6 as TV
    M = set(model_features())
    panel = pd.read_csv(PANEL, low_memory=False)
    P = panel[panel.year == year].sort_values(["cik", "t"], kind="stable").reset_index(drop=True)
    T = pd.read_csv(TARGETS, low_memory=False)
    T = T[T.year == year].set_index(["cik", "t"])
    cfs = load_cf(P.cik.unique())
    today = dt.date.today()
    res = {"year": year, "rows": int(len(P)), "rows_with_companyfacts": 0, "ab_fact_set_diff": 0, "ab_feature_diff": {}, "ab_examples": [],
           "provenance_fail": 0, "reasons": {r: 0 for r in A.REASONS}, "row_status": {}, "mcap_dependence": {},
           "chain": {k: {} for k in ("F0_F1_source_or_harness", "F1_F2_pit", "F2_F3_latest_units", "F3_F4_semantics", "F0_F4_total")},
           "chain_examples": {}, "labels": {"compared": 0, "status_diff": 0, "label_diff": 0, "available_diff": 0, "examples": []},
           "interactions_ab_diff": 0, "eq_status": {}, "nqh_status": {}, "digest_repeat_ok": True, "seconds": 0,
           "strict_invariant_fail": 0, "strict_coverage": {}, "strict_examples": [], "yahoo": {}, "interactions_strict_invariant_fail": 0,
           "b_evidence_ab_diff": 0, "b_vs_a_fail": 0, "b_vs_v62_fail": 0, "b_inferred_zero_evidence_fail": 0, "b_strictA_regression_fail": 0,
           "unaffected_changed": {}, "b_examples": [], "b_coverage": {}, "b_by_company": {}, "cov_n": {}}
    cacheA, cacheB = {}, {}
    t0 = time.time()
    rowsA, rowsB, keys = [], [], []
    for i, r in P.iterrows():
        cf = cfs.get(int(r.cik))
        t = r.t
        if cf is None:
            res["row_status"]["no_companyfacts"] = res["row_status"].get("no_companyfacts", 0) + 1
            rowsA.append({}), rowsB.append({}), keys.append((int(r.cik), t))
            continue
        res["rows_with_companyfacts"] += 1
        cfA, cnt = A.asof_cf(cf, t)
        cfB = A.truncate_independent(cf, t)
        for k, v in cnt.items():
            res["reasons"][k] += v
        if A.canonical(cfA) != A.canonical(cfB):
            res["ab_fact_set_diff"] += 1
        if i < 3 and A.digest(A.asof_cf(cf, t)[0]) != A.digest(cfA):
            res["digest_repeat_ok"] = False
        rawA = frozen_series(cfA)
        sA, sB = B.strict_cleanup(rawA), B.series_t(cfB)
        if not (B.series_provenance_ok(sA, t) and B.series_provenance_ok(sB, t)):
            res["provenance_fail"] += 1
        evA, evB = SB.evidence_a(cf, t, cacheA), SB.evidence_b(cf, t, cacheB)     # S2-B įrodymai: du nepriklausomi keliai
        if evA != evB:
            res["b_evidence_ab_diff"] += 1
            if len(res["b_examples"]) < EX:
                res["b_examples"].append(["evidence_ab", int(r.cik), t])
        fA, fB = B.fact_features(sA, t, evidence=evA), B.fact_features(sB, t, evidence=evB)
        st = fA.get("__status")
        res["row_status"][st] = res["row_status"].get(st, 0) + 1
        for k in set(fA) | set(fB):
            if not same(fA.get(k), fB.get(k)):
                res["ab_feature_diff"][k] = res["ab_feature_diff"].get(k, 0) + 1
                if len(res["ab_examples"]) < EX:
                    res["ab_examples"].append([int(r.cik), t, k, str(fA.get(k)), str(fB.get(k))])
        if st == "ok":
            f2 = B.fact_features(sA, t, mcap=B.MCAP_SENTINEL_2, evidence=evA)
            for k in fA:
                if not same(fA.get(k), f2.get(k)):
                    res["mcap_dependence"][k] = res["mcap_dependence"].get(k, 0) + 1
            se = fA.get("__status_eq_issue_assets")
            res["eq_status"][se] = res["eq_status"].get(se, 0) + 1
            sn = fA.get("__status_n_quarters_hist")
            res["nqh_status"][sn] = res["nqh_status"].get(sn, 0) + 1
            # S2: griežta = užšaldyta ARBA NaN; aprėpties praradimas
            strict_checks(res, fA, int(r.cik), t)
            b_checks(res, fA, B.fact_features(sA, t, semantics="A"), evA, int(r.cik), t)
        # S6: eilutės įtraukimo priklausomybė nuo Yahoo (tik aprašomoji; jokių etikečių)
        yv = res["yahoo"]
        pf = FT3.known((sA or {}).get("inst", {}).get("public_float"), dt.date.fromisoformat(str(t)[:10]), 600) if sA else None
        sec_ok = bool(pf and pf[1] >= S3.MIN_MCAP)
        pr = int(r.priced) == 1 if "priced" in r and r.priced == r.priced else None
        key = "priced" if pr else "unpriced"
        yv[key] = yv.get(key, 0) + 1
        yv[key + "_sec_eligible"] = yv.get(key + "_sec_eligible", 0) + int(sec_ok)
        # V6.2 grandinė (tik modelio požymiai)
        sfull = frozen_series(cf)
        F1 = B.fact_features(sfull, t, clean=False) if sfull else {}
        s2 = frozen_series(raw_pit(cf, t))
        F2 = B.fact_features(s2, t, clean=False) if s2 else {}
        F3 = B.fact_features(rawA, t, clean=False) if rawA else {}
        F4 = fA
        for f in M:
            if f not in panel.columns:
                continue
            v0 = r[f]
            vals = {"F0": None if pd.isna(v0) else float(v0), "F1": F1.get(f), "F2": F2.get(f), "F3": F3.get(f), "F4": F4.get(f)}
            for step, (a, b) in (("F0_F1_source_or_harness", ("F0", "F1")), ("F1_F2_pit", ("F1", "F2")), ("F2_F3_latest_units", ("F2", "F3")),
                                 ("F3_F4_semantics", ("F3", "F4")), ("F0_F4_total", ("F0", "F4"))):
                if f in F4 or f in F1:
                    if not same(vals[a], vals[b], 1e-9):
                        res["chain"][step][f] = res["chain"][step].get(f, 0) + 1
                        ex = res["chain_examples"].setdefault(f"{step}|{f}", [])
                        if len(ex) < 3:
                            ex.append([int(r.cik), t, vals[a], vals[b]])
        # etiketės (kūrimo): užšaldyta V6.3 logika su dabartiniais duomenimis, tik V6.3 `complete` eilutės
        if sfull and (int(r.cik), t) in T.index:
            tr = T.loc[(int(r.cik), t)]
            for tid in ("hg_biz_g12_v1", "qv_q12_v1"):
                if tr[f"{tid}__status"] != "complete":
                    continue
                ctx = {"fin_class": tr.fin_class_hist, "sic": None if pd.isna(r.sic_hist) else str(r.sic_hist).split(".")[0],
                       "priced": int(r.priced) == 1, "mcap": r.mcap if int(r.priced) == 1 else None, "px": None,
                       "exit": {m: (False, None) for m in (12, 36, 60)}}
                x = TV.compute(sfull, t, [tid], today, ctx)[tid]
                lab = res["labels"]
                lab["compared"] += 1
                av = TV.availability_date(x["prov"]) if x["status"] == "complete" else None
                d_st = x["status"] != "complete"
                d_lab = not same(x["label"], float(tr[tid]))
                d_av = (av or "") != (tr[f"{tid}__available"] if isinstance(tr[f"{tid}__available"], str) else "")
                lab["status_diff"] += int(d_st)
                lab["label_diff"] += int(d_lab and not d_st)
                lab["available_diff"] += int(d_av and not d_st)
                if (d_st or d_lab or d_av) and len(lab["examples"]) < EX:
                    lab["examples"].append([int(r.cik), t, tid, x["status"], str(x["label"]), str(tr[tid]), av, tr[f"{tid}__available"]])
        rowsA.append(fA), rowsB.append(fB), keys.append((int(r.cik), t))
        for f in M:                                                      # U5: aprėptis (pagrindinė semantika, be etikečių)
            if f in fA and not same(fA.get(f), None):
                res["cov_n"][f] = res["cov_n"].get(f, 0) + 1
    IA, IB = B.interactions(pd.DataFrame(rowsA)), B.interactions(pd.DataFrame(rowsB))
    for c in IA.columns:
        if c in M:
            res["cov_n"][c] = res["cov_n"].get(c, 0) + int(IA[c].notna().sum())
    for c in IA.columns:
        d = ~((IA[c].isna() & IB[c].isna()) | (IA[c] == IB[c]))
        res["interactions_ab_diff"] += int(d.sum())
    res["interactions_nan_propagation"] = {c: {"nan": int(IA[c].isna().sum()), "zero": int((IA[c] == 0).sum())} for c in IA.columns}
    for k in ST.INTER_STRICT:
        a, b = IA[k], IA[k + ST.SUFFIX]
        res["interactions_strict_invariant_fail"] += int((a.notna() & ~((a - b).abs() <= 1e-12 * b.abs().clip(lower=1))).sum())
        res["strict_coverage"][k] = [int(a.notna().sum()), int(b.notna().sum())]
    res["seconds"] = round(time.time() - t0)
    os.makedirs(out, exist_ok=True)
    json.dump(res, open(os.path.join(out, f"facts_{year}.json"), "w"), indent=1, default=str)
    print(year, {k: res[k] for k in ("rows", "ab_fact_set_diff", "provenance_fail", "interactions_ab_diff", "seconds")}, len(res["ab_feature_diff"]))


# ---------------------------------------------------------------- 8-K, NT, FS&Notes
def events(out):
    from v5 import events_8k as E8
    from v6 import nt_filings as NT
    panel = pd.read_csv(PANEL, low_memory=False, usecols=["cik", "t", "year"] + [c for c in pd.read_csv(PANEL, nrows=0).columns
                                                                                      if c.startswith(("k8_", "nt_", "conc_"))])
    keys = panel[["cik", "t"]]
    zp = os.path.join(WORK, "submissions.zip")
    with zipfile.ZipFile(zp) as z:
        in_zip = {int(n[3:13]) for n in z.namelist() if n.startswith("CIK") and n.endswith(".json") and "-submissions-" not in n}
    ciks = sorted(set(panel.cik.astype(int)))
    ev = E8.parse_zip(zp, ciks, print)
    nt, seen = NT.parse_zip(zp, ciks)
    fsn_files = sorted(glob.glob(os.path.join(os.getenv("V5_FSN_DIR", "work_fsn"), "**", "fsn_conc_*.csv.gz"), recursive=True))
    filings = pd.concat([pd.read_csv(p, parse_dates=["filed", "period"]) for p in fsn_files], ignore_index=True).drop_duplicates("adsh") \
        if fsn_files else pd.DataFrame(columns=["cik", "adsh", "form", "filed"])
    res = {"rows": int(len(panel)), "ciks": len(ciks), "ciks_missing_in_submissions": int(len(set(ciks) - in_zip)),
           "rows_cik_missing_in_submissions": int((~panel.cik.astype(int).isin(in_zip)).sum()), "fsn_files": len(fsn_files),
           "fsn_filings": int(len(filings)), "groups": {}}
    for name, fn, frame, col in (("k8", lambda e: B.k8_clean(e, keys, in_zip), ev, "filing_date"),
                                 ("nt", lambda n: B.nt_clean(n, seen, keys), nt, "filing_date"),
                                 ("fsn", lambda f: B.fsn_clean(f, keys), filings, "filed")):
        full = fn(frame)
        parts = []
        for y in sorted(panel.year.unique()):
            idx = panel.index[panel.year == y]
            cut = pd.Timestamp(f"{y}-12-31")
            parts.append(fn(frame[pd.to_datetime(frame[col]) <= cut]).loc[idx])
        trunc = pd.concat(parts).loc[full.index]
        diff = {}
        for c in full.columns:
            a, b = full[c], trunc[c]
            if pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b):
                n = int((~((a.isna() & b.isna()) | (a == b))).sum())
            else:
                n = int((a.astype(str) != b.astype(str)).sum())
            if n:
                diff[c] = n
        g = {"ab_diff": diff, "columns": list(full.columns), "cov_n": {c: int(full[c].notna().sum()) for c in full.columns}}
        # palyginimas su V6.2 (kas pasikeitė C4 taisyklėmis / šaltinio versija)
        cmp = {}
        for c in full.columns:
            base = c.replace("__nan_nodata", "")
            if base in panel.columns and pd.api.types.is_numeric_dtype(full[c]):
                a, b = full[c].values.astype(float), panel[base].values.astype(float)
                cmp[c] = int((~((np.isnan(a) & np.isnan(b)) | (np.abs(a - b) <= 1e-9))).sum())
        g["vs_v62_rows_diff"] = cmp
        if name == "fsn":
            g["conc_status"] = full.conc_status.value_counts().to_dict()
        if name == "k8":
            g["rows_set_nan_cik_missing"] = int(full.iloc[:, 0].isna().sum())
        res["groups"][name] = g
    fi = "out_audit/k8_fullindex_dev_v2.json"
    if os.path.exists(fi):
        k = json.load(open(fi))
        res["k8_vs_edgar_full_index"] = {"source": fi, "total": k["total"], "index_complete": k["index_complete"],
                                         "bad_quarters": sorted(q for q, v in k["index_quality"].items() if not (v.get("n_8k", 0) > 0 and v.get("last_line_ok")))}
    os.makedirs(out, exist_ok=True)
    json.dump(res, open(os.path.join(out, "events.json"), "w"), indent=1, default=str)
    print(json.dumps({k: res[k] for k in ("rows", "ciks_missing_in_submissions", "rows_cik_missing_in_submissions")}),
          {k: v["ab_diff"] for k, v in res["groups"].items()})


# ---------------------------------------------------------------- suvestinė
def aggregate(out):
    from v6 import validation_v64 as V
    M = model_features()
    parts = sorted(glob.glob(os.path.join(out, "parts", "facts_*.json")))
    F = [json.load(open(p)) for p in parts]
    ev = json.load(open(os.path.join(out, "parts", "events.json"))) if os.path.exists(os.path.join(out, "parts", "events.json")) else None
    S = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "feature_version": B.FEATURE_VERSION,
         "years": [f["year"] for f in F], "rows": sum(f["rows"] for f in F), "rows_with_companyfacts": sum(f["rows_with_companyfacts"] for f in F),
         "ab_fact_set_diff_rows": sum(f["ab_fact_set_diff"] for f in F), "provenance_fail_rows": sum(f["provenance_fail"] for f in F),
         "interactions_ab_diff": sum(f["interactions_ab_diff"] for f in F), "digest_repeat_ok": all(f["digest_repeat_ok"] for f in F),
         "reasons": {}, "row_status": {}, "ab_feature_diff": {}, "mcap_dependence": {}, "eq_status": {}, "nqh_status": {}, "chain": {},
         "labels": {"compared": 0, "status_diff": 0, "label_diff": 0, "available_diff": 0, "examples": []}, "ab_examples": [], "chain_examples": {}}
    for f in F:
        for key in ("reasons", "row_status", "ab_feature_diff", "mcap_dependence", "eq_status", "nqh_status"):
            for k, v in f[key].items():
                S[key][k] = S[key].get(k, 0) + v
        for step, d in f["chain"].items():
            for k, v in d.items():
                S["chain"].setdefault(step, {})[k] = S["chain"].setdefault(step, {}).get(k, 0) + v
        for k in ("compared", "status_diff", "label_diff", "available_diff"):
            S["labels"][k] += f["labels"][k]
        S["labels"]["examples"] += f["labels"]["examples"][:5]
        S["ab_examples"] += f["ab_examples"][:5]
        for k, v in f["chain_examples"].items():
            S["chain_examples"].setdefault(k, []).extend(v[:1])
    # S2 invariantas ir aprėptis; S6 Yahoo priklausomybė (aprašomoji)
    S["strict_invariant_fail"] = sum(f.get("strict_invariant_fail", 0) for f in F)
    S["interactions_strict_invariant_fail"] = sum(f.get("interactions_strict_invariant_fail", 0) for f in F)
    S["strict_examples"] = [e for f in F for e in f.get("strict_examples", [])[:3]]
    for key in ("strict_invariant_fail_by_feature", "b_value_where_v62_nan"):
        d = {}
        for f in F:
            for k, v in f.get(key, {}).items():
                d[k] = d.get(k, 0) + v
        S[key] = d
    cov = {}
    for f in F:
        for k, (a, b) in f.get("strict_coverage", {}).items():
            c = cov.setdefault(k, [0, 0])
            c[0] += a
            c[1] += b
    S["strict_coverage"] = {k: {"strict_values": a, "v62sem_values": b, "lost": b - a, "lost_share": round((b - a) / b, 4) if b else None}
                            for k, (a, b) in sorted(cov.items())}
    # S2 variantas B
    for k in ("b_evidence_ab_diff", "b_vs_a_fail", "b_vs_v62_fail", "b_inferred_zero_evidence_fail", "b_strictA_regression_fail"):
        S[k] = sum(f.get(k, 0) for f in F)
    uc = {}
    for f in F:
        for k, v in f.get("unaffected_changed", {}).items():
            uc[k] = uc.get(k, 0) + v
    S["unaffected_changed"] = uc
    S["b_examples"] = [e for f in F for e in f.get("b_examples", [])[:5]]

    def _sum(dicts):
        tot = {}
        for d in dicts:
            for k, v in d.items():
                if isinstance(v, dict):
                    tot[k] = _sum([tot.get(k, {}), v])
                else:
                    tot[k] = tot.get(k, 0) + v
        return tot
    bt = {}
    for k in SB.FEATURES:
        c = _sum([f.get("b_coverage", {}).get(k, {}) for f in F])
        if c:
            c["coverage_a"] = round(c["a_nonmissing"] / c["eligible"], 4) if c["eligible"] else None
            c["coverage_b"] = round(c["b_nonmissing"] / c["eligible"], 4) if c["eligible"] else None
            c["coverage_change_pp"] = round(100 * (c["b_nonmissing"] - c["a_nonmissing"]) / c["eligible"], 2) if c["eligible"] else None
        bt[k] = c
    S["s2b_coverage"] = {"total": bt, "by_year": {f["year"]: f.get("b_coverage", {}) for f in F}}
    rows = []
    for f in F:
        for cik, d in f.get("b_by_company", {}).items():
            for k, (n, a, b, z) in d.items():
                rows.append((int(cik), f["year"], k, n, a, b, z))
    bc = pd.DataFrame(rows, columns=["cik", "year", "feature", "eligible", "a_nonmissing", "b_nonmissing", "b_inferred_zero"])
    if len(bc):
        comp = bc.groupby(["cik", "feature"], as_index=False)[["eligible", "a_nonmissing", "b_nonmissing", "b_inferred_zero"]].sum()
        comp.to_csv(os.path.join(out, "s2b_coverage_by_company.csv"), index=False)
        S["s2b_coverage"]["by_company_summary"] = {
            k: {"companies": int((G.eligible > 0).sum()), "companies_gaining_coverage": int((G.b_nonmissing > G.a_nonmissing).sum()),
                "companies_with_inferred_zero": int((G.b_inferred_zero > 0).sum()),
                "max_inferred_zero_rows_one_company": int(G.b_inferred_zero.max()),
                "top10_inferred_zero": G.nlargest(10, "b_inferred_zero")[["cik", "b_inferred_zero", "eligible"]].values.tolist()}
            for k, G in comp.groupby("feature")}
    # U5: C4 aprėptis visiems modelio požymiams (visos kūrimo eilutės; pagrindinė semantika; be etikečių)
    cn = {}
    for f in F:
        for k, v in f.get("cov_n", {}).items():
            cn[k] = cn.get(k, 0) + v
    for g in (ev or {}).get("groups", {}).values():
        for k, v in g.get("cov_n", {}).items():
            cn[k] = cn.get(k, 0) + v
    nrows = sum(f["rows"] for f in F)
    Mset = model_features()
    covj = {k: (round(cn.get(k, 0) / nrows, 4) if nrows else None) for k in sorted(Mset)}
    S["model_feature_coverage"] = {"rows": nrows, "features": len(covj), "coverage": covj,
                                   "note": "visos kūrimo eilutės (įskaitant be pajamų – NaN); `v6.profile.coverage` apibrėžimas"}
    json.dump(covj, open(os.path.join(out, "c4_feature_coverage.json"), "w"), indent=1, sort_keys=True)
    S["yahoo_dependence"] = {"by_year": {f["year"]: f.get("yahoo", {}) for f in F}}
    tot = {}
    for f in F:
        for k, v in f.get("yahoo", {}).items():
            tot[k] = tot.get(k, 0) + v
    tot["priced_yahoo_only"] = tot.get("priced", 0) - tot.get("priced_sec_eligible", 0)
    S["yahoo_dependence"]["total"] = tot
    S["yahoo_dependence"]["note"] = ("priced_yahoo_only – eilutės, kurios V6.2 įtrauktos per Yahoo kainas, bet SEC viešosios akcijų dalies "
                                     "taisyklė (≤ 600 d., ≥ MIN_MCAP, faktai ≤ t) jų neįtrauktų. Eilučių, kurias Yahoo filtrai IŠMETĖ, "
                                     "be pradinės kandidatų visatos įvertinti negalima.")
    S["events"] = ev
    S["model_mcap_dependence"] = {k: v for k, v in S["mcap_dependence"].items() if k in M}
    S["panel_sha_ok"] = V.sha256(PANEL) == PANEL_SHA if os.path.exists(PANEL) else None
    S["targets_sha_ok"] = V.sha256(TARGETS) == TARGETS_SHA
    S["years_complete"] = sorted(S["years"]) == list(range(2012, 2022))
    fact_model = [f for f in M if not f.startswith(("k8_", "nt_", "conc_")) and f not in ("growth_x_profitable", "accruals_x_growth", "burn_x_low_runway")]
    S["gate"] = {
        "all_years_present": S["years_complete"],
        "fact_sets_identical_A_B": S["ab_fact_set_diff_rows"] == 0,
        "fact_features_identical_A_B": not S["ab_feature_diff"],
        "provenance_no_filed_after_t": S["provenance_fail_rows"] == 0,
        "interactions_identical_A_B": S["interactions_ab_diff"] == 0,
        "events_identical_A_B": bool(ev) and all(not g["ab_diff"] for g in ev["groups"].values()),
        "model_features_independent_of_mcap": not S["model_mcap_dependence"],
        "strict_invariant_ok": S["strict_invariant_fail"] == 0 and S["interactions_strict_invariant_fail"] == 0,
        "s2b_evidence_identical_A_B": S["b_evidence_ab_diff"] == 0,
        "s2b_invariants_ok": S["b_vs_a_fail"] == 0 and S["b_vs_v62_fail"] == 0,
        "s2b_inferred_zero_evidence_ok": S["b_inferred_zero_evidence_fail"] == 0,
        "s2b_strictA_regression_ok": S["b_strictA_regression_fail"] == 0,
        "unaffected_features_unchanged": not S["unaffected_changed"],
        "labels_unchanged": S.get("labels", {}).get("status_diff", 1) == 0 and S.get("labels", {}).get("label_diff", 1) == 0
                            and S.get("labels", {}).get("available_diff", 1) == 0,
        "fact_model_features_count": len(fact_model),
    }
    S["gate"]["pit_double_verification_pass"] = all(v for k, v in S["gate"].items() if isinstance(v, bool))
    os.makedirs(out, exist_ok=True)
    json.dump(S, open(os.path.join(out, "pit_verification_summary.json"), "w"), indent=1, ensure_ascii=False, default=str)
    print(json.dumps(S["gate"]))


def main(argv=None):
    from v6.h1_guard import SealedReadGuard, is_sealed
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["fetch", "facts", "events", "aggregate"])
    ap.add_argument("--year", type=int)
    ap.add_argument("--out", default="out_c4")
    a = ap.parse_args(argv)
    assert a.year is None or 2012 <= a.year <= 2021, "tik kūrimo kohortos"
    with SealedReadGuard() as g:
        {"fetch": lambda: fetch(a.out), "facts": lambda: facts(a.year, a.out), "events": lambda: events(a.out),
         "aggregate": lambda: aggregate(a.out)}[a.cmd]()
        sealed = sorted(p for p in set(g.opened) if is_sealed(p))
    assert not sealed, sealed
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
