"""H1 pasirengimo auditas BE H1 rezultatų (savininko leidimas 2026-12-10).

Tikrinama tik metaduomenys ir struktūra. Visas auditas vykdomas `SealedReadGuard` viduje: H1 prognozių, etikečių ar rezultatų failai
neatveriami (bandymas → klaida); visi atverti failai registruojami. Jokio mokymo, jokių H1 tikslų skaičiavimo, jokio tinklo.

  python -m v6.h1_readiness   # → out_v6/h1_readiness/h1_readiness_audit.json; įrašas eksperimentų žurnale
"""
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys

import pandas as pd

from . import validation_v64 as V
from .h1_guard import REPO, SealedReadGuard, is_sealed, rel

OUT = os.path.join(os.getenv("V6_OUT", "out_v6"), "h1_readiness")
LOG = os.path.join(os.getenv("V6_OUT", "out_v6"), "experiment_log_v6.jsonl")
H1_COHORTS = ["2023-12-31", "2024-12-31"]
DEV_YEARS = (2012, 2021)
LABEL_LAG_DAYS = 120
FILES = {
    "feature_set": "out_v6/stage2/feature_set_v6.json",
    "feature_registry": "out_v6/stage2/feature_registry_v6.json",
    "targets_v63": "out_v6/stage3/targets_v6.csv.gz",
    "states_v64": "out_v6/stage4/targets_v6_states_v64.csv.gz",
    "embargo_cfg": "v6/embargo_v64.json",
    "v65b_results": "out_v6/stage5b/results_v65b.json",
    "v65b_pooled": "out_v6/stage5b/pooled_auc_v65b.json",
    "v65b_prereg": "INVESTAI_V65B_PREREGISTRATION.md",
    "v65b_code": "v6/experiments_v65b.py",
    "targets_code": "v6/targets_v6.py",
    "features_code": "v6/features_v6.py",
    "formulas_code": "v6/formulas.py",
    "v62_h1_audit": "out_v6/stage2/h1_audit.json",
    "data_sources_v5": "v5/data_sources.json",
}
ACCEPTED_G12 = ["hgb", "xgb", "lgbm", "cat"]


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def git(*args):
    try:
        return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception as e:
        return f"ERROR {e}"


def add_months(d, m):
    y, mo = divmod(d.month - 1 + m, 12)
    return d.replace(year=d.year + y, month=mo + 1)


def walk_years(o, acc, key=""):
    """Rekursyviai renka kohortų metus: raktai „20xx“ ir sveikieji skaičiai po raktais su „year“ / „cohort“."""
    if isinstance(o, dict):
        for k, v in o.items():
            ks = str(k)
            if len(ks) == 4 and ks.isdigit() and ks.startswith("20"):
                acc.add(int(ks))
            walk_years(v, acc, ks.lower())
    elif isinstance(o, list):
        for v in o:
            walk_years(v, acc, key)
    elif isinstance(o, int) and not isinstance(o, bool) and 2000 <= o <= 2100 and ("year" in key or "cohort" in key):
        acc.add(o)


def maturity(cfg, today):
    out = {}
    for tid, c in cfg["targets"].items():
        out[tid] = {}
        for c0 in H1_COHORTS:
            t = dt.date.fromisoformat(c0)
            we = add_months(t, c["horizon_months"])
            known = we + dt.timedelta(days=LABEL_LAG_DAYS)
            out[tid][c0] = {"window_end": str(we), "label_known_by": str(known), "mature_today": known <= today,
                            "status": "MATURE" if known <= today else "NOT_MATURE"}
    return out


def dev_overlap(targets, cfg):
    """Kūrimo kohortų tikslai, kurių stebėjimo langas apima H1 kohortų 12 mėn. rezultatų laikotarpį (2024–2025 m.).
    Skaičiuojamos TIK eilutės su būsena (be etikečių reikšmių)."""
    out = {}
    for tid, c in cfg["targets"].items():
        h = c["horizon_months"]
        rows = {}
        for y in range(DEV_YEARS[0], DEV_YEARS[1] + 1):
            we = add_months(dt.date(y, 12, 31), h)
            if we >= dt.date(2024, 12, 31):
                st = targets.loc[targets.year == y, f"{tid}__status"]
                rows[y] = {"window_end": str(we), "complete_rows": int((st == "complete").sum())}
        if rows:
            out[tid] = rows
    return out


def snapshot_metadata():
    """Užantspauduotų failų metaduomenys BE atvėrimo: git objekto ID ir dydis (git ls-tree -l), paskutinis commit'as."""
    lines = git("ls-tree", "-r", "-l", "HEAD", "--", "prediction_snapshots", "research_registry").splitlines()
    files = []
    for ln in lines:
        meta, path = ln.split("\t", 1)
        mode, typ, obj, size = meta.split()
        if is_sealed(os.path.join(REPO, path)):
            files.append({"path": path, "git_blob": obj, "bytes": int(size) if size.isdigit() else size,
                          "last_commit": git("log", "-1", "--format=%h %cI", "--", path)})
    return files


def audit(today=None):
    today = today or dt.date.today()
    with SealedReadGuard() as G:
        res = {"generated": now(), "today": str(today), "purpose": "H1 pasirengimo auditas – tik metaduomenys; H1 rezultatai neatverti",
               "h1_cohorts": H1_COHORTS, "git_head": git("rev-parse", "HEAD")}
        res["sha256"] = {k: sha(os.path.join(REPO, p)) for k, p in FILES.items()}
        fs = json.load(open(os.path.join(REPO, FILES["feature_set"])))
        res["frozen_checks"] = {"feature_set": fs["sha256"] == V.FEATURE_SET_SHA, "targets_v63": res["sha256"]["targets_v63"] == V.TARGETS_V63_SHA,
                                "states_v64": res["sha256"]["states_v64"] == "cd363aa6bf365abf15ce5925bb73f63e7d0cfc9b76862694751fc25ab227b8d9"}
        cfg = json.load(open(os.path.join(REPO, FILES["embargo_cfg"])))
        T = pd.read_csv(os.path.join(REPO, FILES["targets_v63"]), low_memory=False,
                        usecols=lambda c: c in ("cik", "t", "year") or c.endswith("__status"))
        R = json.load(open(os.path.join(REPO, FILES["v65b_results"])))
        # 1. nepriklausomumas (duomenų lygmuo)
        log_years, n_log, h1_date_hits = set(), 0, 0
        with open(os.path.join(REPO, LOG)) as f:
            for ln in f:
                n_log += 1
                h1_date_hits += sum(ln.count(c) for c in H1_COHORTS)
                walk_years(json.loads(ln), log_years)
        v65b_years = {t: [int(y) for y, v in r["years_info"].items()] for t, r in R["targets"].items()}
        code_guards = {p: ("2012–2021" in open(os.path.join(REPO, p)).read()) for p in ("v6/run_v62.py", "v6/run_v63.py")}
        res["independence"] = {
            "targets_v63_years": [int(T.year.min()), int(T.year.max())],
            "targets_v63_has_h1_or_2022": bool((T.year >= 2022).any()),
            "v65b_years_info": v65b_years, "v65b_max_test_year": max(max(v) for v in v65b_years.values()),
            "experiment_log_records": n_log, "experiment_log_cohort_years_max": max(log_years) if log_years else None,
            "experiment_log_h1_date_strings": h1_date_hits,
            "v62_v63_code_dev_only_guards": code_guards,
            "dev_labels_overlapping_h1_outcome_period": dev_overlap(T, cfg),
            "sealed_files_metadata": snapshot_metadata(),
            "v62_h1_audit_other_exposures": sorted(json.load(open(os.path.join(REPO, FILES["v62_h1_audit"]))).get("other_exposures", {})),
        }
        # 2. brandumas
        res["maturity"] = maturity(cfg, today)
        # 3. dydžiai: H1 nematerializuota → UNKNOWN; kūrimo projekcija iš V6.5b metaduomenų (ne H1 duomenys)
        proj = {}
        for t, r in R["targets"].items():
            yi = {int(y): v for y, v in r["years_info"].items() if v.get("usable")}
            proj[t] = {"dev_test_rows_complete_range": [min(v["test_rows"] for v in yi.values()), max(v["test_rows"] for v in yi.values())],
                       "dev_test_pos_range": [min(v["test_pos"] for v in yi.values()), max(v["test_pos"] for v in yi.values())],
                       "dev_prevalence_range": [round(min(v["test_pos"] / v["test_rows"] for v in yi.values()), 4),
                                                round(max(v["test_pos"] / v["test_rows"] for v in yi.values()), 4)],
                       "dev_label_available_share": r["algorithms"]["hgb"]["label_availability"]["available_share"]}
        res["h1_sample"] = {"status": "UNKNOWN – H1 požymiai ir tikslai nematerializuoti (V6.2/V6.3 kodas blokuoja 2022+ kohortas)",
                            "dev_projection_not_h1_data": proj}
        # 4. šaltiniai ir licencijos
        reg = json.load(open(os.path.join(REPO, FILES["feature_registry"])))["features"]
        srcs = sorted({reg[f]["source"] for f in fs["sets"]["fund_v6_tree"]})
        ds = json.load(open(os.path.join(REPO, FILES["data_sources_v5"])))
        lic = {s["id"]: {"category": s.get("category"), "internal_research": (s.get("rights") or {}).get("internal_research")}
               for s in ds["sources"] if s["id"] in ("sec_companyfacts", "sec_submissions", "sec_fsn", "sec_10k_html", "yahoo_yfinance")}
        res["sources"] = {"fund_v6_tree_sources": srcs, "uses_yahoo_in_features": any("yahoo" in s.lower() for s in srcs), "licences": lic}
        # 5. V6.5b užšaldytos specifikacijos
        res["frozen_specs"] = {"v65b_code_commit": R["code_commit"], "accepted_algorithms_g12": [a for a, v in R["targets"]["hg_biz_g12_v1"]["algorithms"].items()
                                                                                              if v.get("acceptance", {}).get("passed")],
                               "strongest_baseline_dev": R["targets"]["hg_biz_g12_v1"]["strongest_baseline"],
                               "primary_baseline": R["targets"]["hg_biz_g12_v1"]["primary_baseline"],
                               "delta_auc_vs_strongest_dev": {a: R["targets"]["hg_biz_g12_v1"]["algorithms"][a]["acceptance"]["criteria"]["F_min_delta"]["delta_auc"]
                                                              for a in ACCEPTED_G12}}
        res["files_opened_during_audit"] = sorted(set(G.opened))
    res["sealed_files_opened"] = [p for p in res["files_opened_during_audit"] if is_sealed(os.path.join(REPO, p))]
    return res


def main():
    res = audit()
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "h1_readiness_audit.json")
    json.dump(res, open(p, "w"), ensure_ascii=False, indent=1, default=str)
    rec = {"stage": "H1 readiness", "task": "h1_readiness_audit", "status": "ok", "ts": now(), "code_commit": res["git_head"],
           "h1_outcomes_opened": False, "sealed_files_opened": res["sealed_files_opened"], "audit_sha256": sha(p)}
    rec["exp_id"] = hashlib.sha256((json.dumps({"task": rec["task"]}) + rec["code_commit"]).encode()).hexdigest()[:12]
    with open(LOG, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
    print("H1 pasirengimo auditas:", p, "| atverta užantspauduotų failų:", len(res["sealed_files_opened"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
