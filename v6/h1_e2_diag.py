"""H1 E2 diagnostika (po užšaldymo): kodėl IPW prieinamumo modelio dvi nepriklausomos kopijos skyrėsi 8,7e-5 (> 1e-9 riba).

Hipotezė (užrašyta PRIEŠ diagnostiką): skirtingų GitHub runnerių CPU (SIMD) → paskutinių bitų skirtumai pandas / numpy statistikose
(kvantiliai, medianos, vidurkiai, std) → liblinear sustabdymo tolerancija (1e-4) juos padidina blogai sąlygotame 72 požymių modelyje.
Tikrinama: (1) dvi mokymo kopijos TAME PAČIAME runneryje sutampa bitų tikslumu; (2) skirtingų CPU modelių runneriai gali skirtis;
(3) užšaldytas failas perkraunamas ir duoda užšaldytas prognozes (manifesto SHA) bet kuriame runneryje.
Nieko neužšaldo ir nekeičia: užšaldyti modeliai ir `e2_manifest.json` lieka nepakeisti. H1 duomenys neatveriami.

  python -m v6.h1_e2_diag run --out work_diag/diag_<runner>.json
  python -m v6.h1_e2_diag collect --work work_diag --out out_v6/h1_e2_diag/ipw_repro_diag.json
"""
import argparse
import glob
import gzip
import json
import os
import sys

import numpy as np

from . import experiments_v65b as X
from . import h1_e2 as E
from .h1_guard import SealedReadGuard, is_sealed

MODELS = ("pars_logit", "ipw_availability")


def cpu_info():
    try:
        txt = open("/proc/cpuinfo").read()
    except OSError:
        return {}
    first = txt.split("\n\n")[0]
    kv = dict(l.split(":", 1) for l in first.splitlines() if ":" in l)
    flags = kv.get("flags", "").split()
    return {"model_name": kv.get("model name", "").strip(), "avx512f": "avx512f" in flags, "avx2": "avx2" in flags,
            "n_cpu": txt.count("processor\t:")}


def run(out):
    man = json.load(open(os.path.join(E.OUT, "e2_manifest.json")))
    with SealedReadGuard() as g:
        meta = X.feature_meta()
        d = X.load_data(meta=meta)
        el = X.eligible(d, E.TID)
        chk = el[el.year == E.CHECK_YEAR]
        fits = [E.fit_part(d, meta, "base") for _ in range(2)]
        res = {"cpu": cpu_info(), "models": {}}
        for n in MODELS:
            p1, p2 = fits[0][2][n], fits[1][2][n]
            fz = man["models"][n]
            m = E.deserialize(fz["format"], gzip.decompress(open(os.path.join(E.OUT, os.path.basename(fz["file"])), "rb").read()))
            pf = m.predict_proba(chk[fz["features"]])[:, 1]
            res["models"][n] = {"same_runner_two_fits_bytes_identical": fits[0][0][n]["model_sha256"] == fits[1][0][n]["model_sha256"],
                                "same_runner_two_fits_max_abs_diff": float(np.max(np.abs(p1 - p2))),
                                "fresh_fit_pred_sha256": E.pred_digest(p1),
                                "fresh_vs_frozen_max_abs_diff": float(np.max(np.abs(p1 - pf))),
                                "frozen_reload_pred_sha_matches_manifest": E.pred_digest(pf) == fz["check_pred_sha256"]}
        res["sealed_opened"] = [p for p in set(g.opened) if is_sealed(p)]
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    json.dump(res, open(out, "w"), indent=1)
    print(json.dumps(res, indent=1))


def collect(work, out):
    R = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(work, "*.json")))]
    s = {"hypothesis": __doc__.split("Tikrinama:")[0].strip(), "runners": R}
    by_cpu = {}
    for r in R:
        by_cpu.setdefault(r["cpu"].get("model_name"), set()).add(r["models"]["ipw_availability"]["fresh_fit_pred_sha256"])
    s["summary"] = {
        "same_runner_identical_all": all(r["models"][n]["same_runner_two_fits_bytes_identical"] for r in R for n in MODELS),
        "frozen_reload_ok_all": all(r["models"][n]["frozen_reload_pred_sha_matches_manifest"] for r in R for n in MODELS),
        "ipw_distinct_digests_per_cpu_model": {k: len(v) for k, v in by_cpu.items()},
        "ipw_distinct_digests_total": len({r["models"]["ipw_availability"]["fresh_fit_pred_sha256"] for r in R}),
        "ipw_max_fresh_vs_frozen": max(r["models"]["ipw_availability"]["fresh_vs_frozen_max_abs_diff"] for r in R),
        "pars_logit_max_fresh_vs_frozen": max(r["models"]["pars_logit"]["fresh_vs_frozen_max_abs_diff"] for r in R),
        "sealed_opened": sorted({p for r in R for p in r["sealed_opened"]}),
    }
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(s, open(out, "w"), indent=1, ensure_ascii=False)
    print(json.dumps(s["summary"], indent=1, ensure_ascii=False))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "collect"])
    ap.add_argument("--work")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    run(a.out) if a.cmd == "run" else collect(a.work, a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
