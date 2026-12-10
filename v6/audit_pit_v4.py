"""AUDITAS (PIT, tik kūrimo 2012–2021 eilutės; H1 neliečiama): ar V4 `extra()`, V6 `fund_features()` ir V3 `features_fin()`
požymiai keičiasi, kai faktai apribojami `filed ≤ t`. E3 PIT patikros V4 `extra()` neapėmė (spraga).

Statinės analizės kandidatai: `eq_issue_assets` (modelio požymis; `v4/features_v4.py` 126–127: 0,0, jei serija egzistuoja
bet kada, įskaitant ateities faktus), `acq_int` (101 eil.; ne modelio), `n_quarters_hist` (`v6/features_v6.py` 96).

  python -m v6.audit_pit_v4 --out out_audit/pit_v4_dev.json
"""
import argparse
import datetime as dt
import json
import os

import numpy as np
import pandas as pd

from .h1_guard import SealedReadGuard, is_sealed

PANEL = os.getenv("V6_PANEL", "work_v6/v62_panel.csv.gz")


def _none(x):
    return x is None or (isinstance(x, float) and x != x)


def classify(a, b, tol=1e-9):
    """a – su visais faktais, b – tik filed ≤ t."""
    if _none(a) and _none(b):
        return None
    if _none(b) and not _none(a):
        return "full_value_trunc_nan" + ("_zero" if float(a) == 0.0 else "")
    if _none(a) and not _none(b):
        return "full_nan_trunc_value"
    return "value_diff" if abs(float(a) - float(b)) > tol * max(1.0, abs(float(a))) else None


def truncate_strict(s, t):
    """Kaip `truncate_facts`, bet serijos be nė vieno fakto (filed ≤ t) PAŠALINAMOS. `truncate_facts` palieka tuščius sąrašus,
    todėl patikros „ar serija egzistuoja“ (`is not None`) lieka aklos ateities faktams (pvz., `eq_issue_assets`)."""
    ts = t.isoformat()
    out = {}
    for k, v in s.items():
        if isinstance(v, dict):
            out[k] = {kk: [x for x in (vv or []) if x[2] <= ts] for kk, vv in v.items()}
            out[k] = {kk: vv for kk, vv in out[k].items() if vv}
        else:
            out[k] = v
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out_audit/pit_v4_dev.json")
    ap.add_argument("--strict", action="store_true", help="tuščios serijos pašalinamos (truncate_strict)")
    a = ap.parse_args(argv)
    from v2 import settings as S2
    from v2 import sources as SRC
    from v3 import dataset as DS
    from v3 import features as FT3
    from v4 import features_v4 as F4M
    from v5 import features_v5 as F5
    from v5.run_stage2 import truncate_facts
    from . import features_v6 as FV
    feats = set()
    for v in json.load(open("out_v6/h1_models/feature_lists.json")).values():
        feats |= set(v["features"])
    res = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "scope": "kūrimo 2012–2021 eilutės (V6.2 lentelė)",
           "truncation": "strict (tuščios serijos pašalintos)" if a.strict else "truncate_facts (kaip V6.2 / E3)"}
    with SealedReadGuard() as g:
        F5.extend_xbrl()
        FV.extend_xbrl()
        F4M.extend_xbrl()
        os.makedirs("work_audit", exist_ok=True)
        man = SRC.download(S2.SEC_COMPANYFACTS, "work_audit/companyfacts.zip")
        res["companyfacts_sha256"] = man.get("sha256")
        panel = pd.read_csv(PANEL, low_memory=False)
        facts, *_ = DS.build_facts("work_audit/companyfacts.zip", sorted(set(panel.cik.astype(int))), print, with_v2_compare=False)
        cnt = {}
        ex = {}
        n = 0
        for r in panel.itertuples(index=False):
            s = facts.get(int(r.cik))
            if not s:
                continue
            n += 1
            td = dt.date.fromisoformat(r.t)
            st = truncate_strict(s, td) if a.strict else truncate_facts(s, td)
            row = r._asdict()
            for src, fn in (("v4_extra", lambda q: F4M.extra(q, td, r.mcap, None, row)),
                            ("v6_fund", lambda q: FV.fund_features(q, r.t)[0]),
                            ("v3_fin", lambda q: FT3.row(FT3.features_fin(q, td, r.mcap)[0] or {}))):
                try:
                    A, B = fn(s), fn(st)
                except Exception as e:                        # griežtas apkarpymas gali išmesti KeyError – registruojama
                    errs = res.setdefault("errors", {})
                    errs[f"{src}|{type(e).__name__}"] = errs.get(f"{src}|{type(e).__name__}", 0) + 1
                    continue
                for k in set(A) | set(B):
                    c = classify(A.get(k), B.get(k))
                    if c:
                        key = f"{src}|{k}"
                        cnt.setdefault(key, {}).setdefault(c, {}).setdefault(int(r.year), 0)
                        cnt[key][c][int(r.year)] += 1
                        if len(ex.setdefault(key, [])) < 3:
                            ex[key].append({"cik": int(r.cik), "t": r.t, "full": A.get(k), "trunc": B.get(k)})
        res["rows_checked"] = n
        res["diffs"] = {k: {"model_feature": k.split("|")[1] in feats, "by_type": {c: {"total": sum(y.values()), "by_year": y}
                                                                                  for c, y in v.items()}, "examples": ex.get(k)}
                        for k, v in sorted(cnt.items())}
        res["model_features_affected"] = sorted({k.split("|")[1] for k in cnt if k.split("|")[1] in feats})
        res["sealed_opened"] = sorted(p for p in set(g.opened) if is_sealed(p))
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(res, open(a.out, "w"), ensure_ascii=False, indent=1, default=str)
    print(json.dumps({k: {c: v2["total"] for c, v2 in v["by_type"].items()} for k, v in res["diffs"].items()}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
