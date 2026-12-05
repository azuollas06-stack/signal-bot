"""Perspektyvinis tyrimų registras: kiekviena ataskaita užšaldoma (rašoma vieną kartą), nauja analizė – nauja versija.

research_registry/<TICKER>_<CIK>/<research_date>/v<N>/{report.json, report.md, sources.json, manifest.json}
research_registry/index.json – visų versijų sąrašas (tik papildomas).
Vertinimai (3/6/12/24 mėn.) – atskiri failai šalia, nurodantys užšaldytos ataskaitos SHA-256; ataskaita nekeičiama.
Jokio automatinio modelių ar užklausų keitimo pagal „laimėtojus“.
"""
import datetime as dt
import hashlib
import json
import os

from . import schema as SC

ROOT = os.getenv("V5_RESEARCH_REGISTRY", "research_registry")


class OverwriteError(RuntimeError):
    pass


def _write_once(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)     # jei failas yra – klaida, niekada neperrašoma
    with os.fdopen(fd, "wb") as fh:
        fh.write(data)
    return hashlib.sha256(data).hexdigest()


def freeze(report, markdown, root=ROOT):
    errs = SC.validate_report(report)
    if errs:
        raise SC.SchemaError("neužšaldoma – schema: " + "; ".join(errs[:5]))
    m = report["meta"]
    base = os.path.join(root, f"{m['ticker']}_{m['cik']}", m["research_date"])
    os.makedirs(base, exist_ok=True)
    n = 1
    while os.path.exists(os.path.join(base, f"v{n}")):
        n += 1
    d = os.path.join(base, f"v{n}")
    os.makedirs(d)                                                        # FileExistsError, jei lygiagrečiai sukurta
    rep = json.dumps(report, ensure_ascii=False, indent=1, sort_keys=True, default=str).encode()
    files = {"report.json": rep, "report.md": markdown.encode(),
             "sources.json": json.dumps({"sources": report["sources"], "evidence": report["evidence"]}, ensure_ascii=False, indent=1, sort_keys=True).encode()}
    man = {k: _write_once(os.path.join(d, k), v) for k, v in files.items()}
    man_rec = {"report_id": m["report_id"], "version": n, "frozen_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "sha256": man,
               "previous_versions": [f"v{i}" for i in range(1, n)]}
    _write_once(os.path.join(d, "manifest.json"), json.dumps(man_rec, indent=1, sort_keys=True).encode())
    idx_p = os.path.join(root, "index.json")
    idx = json.load(open(idx_p)) if os.path.exists(idx_p) else []
    idx.append({"path": os.path.relpath(d, root), "report_id": m["report_id"], "ticker": m["ticker"], "cik": m["cik"], "research_date": m["research_date"],
                "version": n, "report_sha256": man["report.json"], "ai_provider": m["ai_provider"], "model_id": m["model_id"],
                "prompt_version": m["prompt_version"], "confidence": report["confidence"]["level"]})
    with open(idx_p, "w") as fh:
        json.dump(idx, fh, ensure_ascii=False, indent=1)
    return d, man_rec


def verify(d):
    """Patikrina, ar užšaldyti failai nepakeisti. Grąžina pakeistų failų sąrašą."""
    man = json.load(open(os.path.join(d, "manifest.json")))
    return [k for k, h in man["sha256"].items() if hashlib.sha256(open(os.path.join(d, k), "rb").read()).hexdigest() != h]


def create_evaluation(d, months, evaluated_on, findings, evaluator):
    """Būsimas vertinimas (3/6/12/24 mėn.). Leidžiamas tik nuo termino; ataskaita nekeičiama; vertinimas rašomas vieną kartą.
    findings: {claims_correct, risks_materialized, growth_assumptions_supported, thesis_still_valid, missed_developments, notes, sources}."""
    if months not in SC.EVAL_HORIZONS_MONTHS:
        raise ValueError("horizontas – tik 3/6/12/24 mėn.")
    rep = json.load(open(os.path.join(d, "report.json")))
    due = next(h["due"] for h in rep["evaluation_schedule"] if h["months"] == months)
    if evaluated_on < due:
        raise ValueError(f"per anksti: {months} mėn. vertinimas galimas nuo {due}")
    if verify(d):
        raise RuntimeError("užšaldyta ataskaita pakeista – vertinti negalima")
    req = ("claims_correct", "risks_materialized", "growth_assumptions_supported", "thesis_still_valid", "missed_developments")
    miss = [k for k in req if k not in findings]
    if miss:
        raise ValueError(f"trūksta vertinimo laukų: {miss}")
    man = json.load(open(os.path.join(d, "manifest.json")))
    rec = {"report_id": rep["meta"]["report_id"], "report_sha256": man["sha256"]["report.json"], "months": months, "due": due,
           "evaluated_on": evaluated_on, "evaluator": evaluator, "findings": findings,
           "policy": "Vertinimas skirtas matavimui. Modeliai ir užklausos automatiškai nekeičiami pagal rezultatus."}
    _write_once(os.path.join(d, f"evaluation_{months}m.json"), json.dumps(rec, ensure_ascii=False, indent=1, sort_keys=True).encode())
    return rec
