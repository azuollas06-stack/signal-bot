"""V6.2 – H1 holdout kandidatų (2023-12-31, 2024-12-31) auditas BE rezultatų.

Šis modulis NESKAIČIUOJA ir NESKAITO jokių H1 tikslų ar realizuotų rezultatų. Tikrinama tik:
  * snapshot'ų manifestai, metaduomenys (sukūrimo data, kodas, mokymo metai), SHA-256 ir stulpelių ANTRAŠTĖS (ar yra rezultatų stulpelių);
  * ar kode, žurnaluose, rezultatų failuose ir git istorijoje yra rezultatų vertinimo įrašų;
  * kiekvienam V6 tikslui – ar stebėjimo langas pilnas šiandien ir nuo kada galėtų būti sertifikuojamas.
Joks kohortos statusas niekada nėra „clean“ automatiškai – tik „candidate_not_certified“ arba „ineligible“.

  python -m v6.h1_audit --out out_v6/stage2/h1_audit.json
"""
import argparse
import csv
import datetime as dt
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

COHORTS = ["2023-12-31", "2024-12-31"]
TODAY = dt.date.today()
BUSINESS_LAG_DAYS = 120          # verslo tikslams – ataskaitos, pateiktos iki horizonto + 120 d. (tikslų specifikacija)
# V6 tikslų specifikacija: ID → (horizontas mėn., tipas)
TARGETS = {
    "hg_biz_g12_v1": (12, "business"), "hg_biz_g36_v1": (36, "business"), "hg_biz_g60_v1": (60, "business"),
    "hg_biz_ps_g36_v1": (36, "business"), "qv_q12_v1": (12, "business"), "qv_q36_v1": (36, "business"), "qv_q60_v1": (60, "business"),
    "qv_deterioration36_v1": (36, "business"),
    "ret_rel_spy_12_v1": (12, "price"), "ret_rel_spy_36_v1": (36, "price"), "ret_rel_spy_60_v1": (60, "price"),
    "top_q_rel_spy_12_v1": (12, "price"), "top_q_rel_spy_36_v1": (36, "price"),
    "ret_rel_sector_12_v1": (12, "price"), "ret_rel_sector_36_v1": (36, "price"),
    "ret_rel_iwm_36_v1": (36, "price"), "ret_rel_iwm_60_v1": (60, "price"),
    "r2x36": (36, "price"), "r5x60": (60, "price"), "severe36": (36, "price"),
    "mdd50_12_v1": (12, "price"), "underperf_severe_36_v1": (36, "price"),
}
OUTCOME_COL = re.compile(r"^(y\d+x\d+|r\d+|ret_fwd|fwd_|outcome|label|realized|biz_g4|biz_ratio|exit|status_now|s1$|s2$|distress|bk36|severe|r2x|r5x)",
                         re.I)


def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _add_months(d, m):
    y, mo = divmod(d.month - 1 + m, 12)
    return dt.date(d.year + y, mo + 1, min(d.day, 28 if mo + 1 == 2 else 30 if mo + 1 in (4, 6, 9, 11) else 31))


def window_end(cohort, months, kind):
    e = _add_months(dt.date.fromisoformat(cohort), months)
    return e + dt.timedelta(days=BUSINESS_LAG_DAYS) if kind == "business" else e


def snapshots(root="prediction_snapshots"):
    out = []
    for man in sorted(glob.glob(os.path.join(root, "**", "manifest.json"), recursive=True)):
        d = os.path.dirname(man)
        m = json.load(open(man))
        for name, rec in m.items():
            if not name.endswith(".csv"):
                continue
            p = os.path.join(d, name)
            meta_p = p.replace(".csv", ".meta.json")
            meta = json.load(open(meta_p)) if os.path.exists(meta_p) else {}
            with open(p, newline="") as fh:
                header = next(csv.reader(fh))                   # TIK antraštė – reikšmės neskaitomos
            outcome_cols = [c for c in header if OUTCOME_COL.match(c) and not c.startswith(("p_", "pct_"))]
            sd = rec.get("snapshot_date") or meta.get("snapshot_date")
            created = (meta.get("created_at") or "")[:10] or None
            out.append({"file": p, "kind": rec.get("kind"), "snapshot_date": sd, "rows": rec.get("rows"),
                        "sha256_manifest": rec.get("sha256"), "sha256_ok": _sha(p) == rec.get("sha256"),
                        "created_at": meta.get("created_at"), "code_commit": meta.get("code_commit"), "data_version": meta.get("data_version"),
                        "training_years": re.findall(r"'train_years': '([^']+)'", str(meta.get("models"))) or None,
                        "outcome_like_columns": outcome_cols, "n_columns": len(header),
                        "retrospective": bool(created and sd and created > sd),
                        "created_after_12m_window": bool(created and sd and dt.date.fromisoformat(created) > window_end(sd, 12, "price")),
                        "h1_cohort": sd in COHORTS})
    return out


def _paths(o, path=""):
    """JSON keliai, kuriuose yra H1 data (tik keliai, ne reikšmės)."""
    if isinstance(o, dict):
        for k, v in o.items():
            if any(c in str(k) for c in COHORTS):
                yield f"{path}/{k}"
            yield from _paths(v, f"{path}/{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from _paths(v, f"{path}[{i}]")
    elif isinstance(o, str) and any(c in o for c in COHORTS):
        yield path


def evaluation_evidence():
    ev = {}
    ev["v4_confirmatory_result_file_exists"] = os.path.exists("INVESTAI_V4_CONFIRMATORY_RESULT.json")
    try:
        c = json.load(open("out_v4/v4_results.json")).get("confirmatory")
        ev["v4_results_confirmatory_status"] = (c or {}).get("status") if isinstance(c, dict) else c
        ev["v4_results_confirmatory_keys"] = sorted((c or {}).keys()) if isinstance(c, dict) else None
    except Exception as e:
        ev["v4_results_confirmatory_status"] = f"neperskaityta: {type(e).__name__}"
    calls = []
    for p in glob.glob("**/*.py", recursive=True):
        if p.startswith(("v6/", "tests/")):
            continue
        for i, line in enumerate(open(p, encoding="utf-8", errors="ignore"), 1):
            if re.search(r"evaluate_snapshot\(|evaluate_confirmatory\(", line) and "def " not in line:
                calls.append(f"{p}:{i}")
    ev["evaluation_call_sites"] = calls
    logs = {}
    for p in sorted(glob.glob("INVESTAI_V*_EXPERIMENT_LOG.json")):
        s = open(p, encoding="utf-8").read()
        logs[p] = {c: s.count(c) for c in COHORTS}
    ev["experiment_logs_mentions"] = logs
    res_hits = {}
    for p in [x for x in glob.glob("out_v*/**/*.json", recursive=True) + glob.glob("public/*.json") if not x.startswith("out_v6")]:
        try:
            s = open(p, encoding="utf-8", errors="ignore").read()
        except Exception:
            continue
        n = {c: s.count(c) for c in COHORTS}
        if any(n.values()):
            try:
                paths = sorted({re.sub(r"\[\d+\]", "[]", x) for x in _paths(json.loads(s))})
            except Exception:
                paths = []
            res_hits[p] = {"counts": n, "json_paths": paths[:12]}
    ev["result_files_mentioning_h1_dates"] = res_hits
    try:
        g = subprocess.run(["git", "log", "--all", "--format=%h %ad %s", "--date=short", "--", "prediction_snapshots"], capture_output=True, text=True,
                           timeout=60).stdout.strip().splitlines()
        ev["git_commits_touching_snapshots_all_branches"] = g
        g2 = subprocess.run(["git", "log", "--all", "--format=%h %ad %s", "--date=short", "-i", "--grep=confirmatory", "--grep=future cohort",
                             "--grep=2023-12-31", "--grep=2024-12-31"], capture_output=True, text=True, timeout=60).stdout.strip().splitlines()
        ev["git_commit_messages_mentioning_h1"] = g2
    except Exception as e:
        ev["git"] = f"nepavyko: {type(e).__name__}"
    return ev


def other_exposures():
    rr = []
    for p in sorted(glob.glob("research_registry/*/*")):
        if os.path.isdir(p):
            rr.append(p)
    return {
        "dev_label_windows_overlap_h1_calendar": (
            "Kūrimo kohortų (2012–2021) tikslai su 36–60 mėn. langais naudoja kainas ir ataskaitas iki 2026 m. (pvz., 2021 kohortos 60 mėn. "
            "langas baigiasi 2026-12-31). Tai ne H1 kohortų rezultatai, bet 2023–2026 rinkos režimas jau matytas per kūrimo etiketes."),
        "research_registry_reports": rr,
        "research_registry_note": ("3 etapo AI tyrimų ataskaitos (MO, SNOW, JPM, PLUG, AXON; tyrimo data 2026-12-05) rodė 2024–2025 m. finansinius "
                                   "faktus – tai 5 įmonių verslo rezultatai po 2023-12-31. Modelių sprendimams nenaudota."),
        "production_bot": "V1 produkcinis botas (main) kasdien naudoja einamąsias kainas – 2023–2026 rinkos rezultatai savininkui matomi bendrai.",
        "author_knowledge": ("Šio tyrimo autorius (Claude) turi bendrų žinių apie 2023 – 2026 m. vidurio rinkos įvykius ir atskirų įmonių "
                             "rezultatus. Todėl joks retrospektyvus 2023–2024 m. holdout nėra „aklas“ projektavimo prasme."),
    }


def per_target():
    out = {}
    for tid, (m, kind) in TARGETS.items():
        rec = {}
        for c in COHORTS:
            we = window_end(c, m, kind)
            complete = we <= TODAY
            rec[c] = {"horizon_months": m, "kind": kind, "observation_window_complete_on": we.isoformat(), "complete_today": complete,
                      "status": "candidate_not_certified" if complete else "ineligible_window_incomplete",
                      "reason": ("Langas pilnas; rezultatų vertinimo įrašų nerasta; snapshot'ai retrospektyvūs; žr. kitas ekspozicijas"
                                 if complete else f"Stebėjimo langas baigsis {we.isoformat()}")}
        out[tid] = rec
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out_v6/stage2/h1_audit.json")
    a = ap.parse_args(argv)
    res = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "today": TODAY.isoformat(), "cohorts": COHORTS,
           "policy": "H1 tikslai neskaičiuoti, rezultatai neskaityti; snapshot'ų CSV – tik antraštės. Statusas niekada nėra „clean“ automatiškai.",
           "snapshots": snapshots(), "evaluation_evidence": evaluation_evidence(), "other_exposures": other_exposures(),
           "per_target": per_target()}
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(res, open(a.out, "w"), ensure_ascii=False, indent=1)
    print("H1 auditas:", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
