"""S3 papildomas auditas: I rūšies klaida MAŽIEMS α (Holm slenksčių srityje) – tik sintetiniai duomenys, BE H1, `SealedReadGuard` viduje.

Holm pirmas žingsnis naudoja α / m (m = 26 arba 30 → ≈ 0,0017–0,0019), todėl tikrinami α ∈ {0,05; 0,01; 0,003125; 0,0017}:
DeLong ΔAUC, bootstrap Wald ΔAUC / ΔPR-AUC ir ΔPR-AUC atsarginė schema (porinio bootstrap 0,3125 % kvantilis > 0 =
Bonferroni 99,375 % PI apatinė riba > 0). Sukeičiami H0 (vienodi balų pasiskirstymai).
  python -m v6.h1_stats_tail_audit   # → out_v6/h1_readiness/h1_stats_tail_audit.json
"""
import datetime as dt
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

from . import h1_stats as S
from .h1_guard import REPO, SealedReadGuard, is_sealed
from .h1_stats_audit import gen, wilson

ALPHAS = [0.05, 0.01, 0.003125, 0.0017]
FALLBACK_Q = (1 - S.PRAUC_FALLBACK_CI_LEVEL) / 2                  # 0,003125


def run(args):
    sc, sims, b = args
    rng = np.random.default_rng(sc["seed"])
    keys = ["delong_auc", "boot_wald_auc", "boot_wald_prauc"]
    rej = {k: {a: 0 for a in ALPHAS} for k in keys}
    fb = 0
    t0 = time.time()
    for i in range(sims):
        y, s1, s2 = gen(rng, sc)
        dl = S.delong_paired(y, s1, s2)
        D, _ = S.paired_bootstrap(y, {"m": s1, "b": s2}, np.arange(sc["n"]), [("m", "b")], b=b, seed=sc["seed"] * 1_000_000 + i)
        dp_hat = S.weighted_auc_ap(y, s1)[1] - S.weighted_auc_ap(y, s2)[1]
        p = {"delong_auc": dl["p_one_sided"], "boot_wald_auc": S.boot_wald(dl["delta"], D[("m", "b", "auc")])["p_one_sided"],
             "boot_wald_prauc": S.boot_wald(dp_hat, D[("m", "b", "prauc")])["p_one_sided"]}
        for k in keys:
            for a in ALPHAS:
                rej[k][a] += p[k] <= a
        fb += float(np.quantile(D[("m", "b", "prauc")], FALLBACK_Q)) > 0
    out = {k: {str(a): {"rate": round(v / sims, 5), "wilson95": wilson(v, sims), "ratio_to_alpha": round(v / sims / a, 3)}
               for a, v in d.items()} for k, d in rej.items()}
    out["prauc_fallback_bonferroni_ci"] = {"nominal_one_sided": FALLBACK_Q, "rate": round(fb / sims, 5), "wilson95": wilson(fb, sims),
                                           "ratio_to_alpha": round(fb / sims / FALLBACK_Q, 3)}
    return {**sc, "sims": sims, "B": b, "results": out, "seconds": round(time.time() - t0, 1)}


def main():
    t0 = time.time()
    base = dict(prev=0.2, rho=0.5, a1=1.0, a2=1.0, noise1="normal", noise2="normal", kind="H0")
    scs = [(dict(base, name="H0 n=300 normalus", n=300, seed=41), 20000, 2000),
           (dict(base, name="H0 n=800 normalus", n=800, seed=42), 10000, 2000)]
    with SealedReadGuard() as G:
        with Pool(2) as pool:
            rows = pool.map(run, scs)
        opened = sorted(set(G.opened))
    res = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "purpose": "Maži α (Holm slenksčiai) – tik sintetiniai duomenys; H1 nenaudotas", "alphas": ALPHAS, "scenarios": rows,
           "sealed_files_opened": [p for p in opened if is_sealed(p if os.path.isabs(p) else os.path.join(REPO, p))],
           "repo_files_opened": [p for p in opened if not os.path.isabs(p)], "seconds": round(time.time() - t0, 1)}
    p = os.path.join(os.getenv("V6_OUT", "out_v6"), "h1_readiness", "h1_stats_tail_audit.json")
    json.dump(res, open(p, "w"), ensure_ascii=False, indent=1)
    print(json.dumps([{r["name"]: r["results"]} for r in rows], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
