"""S3 statistinės metodikos auditas sintetiniuose duomenyse (BE H1). Vykdoma `SealedReadGuard` viduje.

Tikrinama:
  1. DeLong įgyvendinimas = tiesioginis O(m·n) skaičiavimas (AUC, dispersija, kovariacija);
  2. I rūšies klaida (H0 tiesa: modelio ir etalono balai keičiami vietomis – vienodas pasiskirstymas), α = 0,05 vienpusis:
     DeLong, porinio bootstrap Wald (AUC, PR-AUC) ir – palyginimui – necentruota bootstrap uodega;
  3. galia, kai Δ > 0;
  4. DeLong ir bootstrap standartinių paklaidų suderinamumas.
  python -m v6.h1_stats_audit   # → out_v6/h1_readiness/h1_stats_audit.json
"""
import datetime as dt
import hashlib
import json
import os
import sys
import time

import numpy as np
from sklearn.metrics import roc_auc_score

from . import h1_stats as S
from .h1_guard import REPO, SealedReadGuard, is_sealed

OUT = os.path.join(os.getenv("V6_OUT", "out_v6"), "h1_readiness")


def slow_delong(y, s1, s2):
    y = np.asarray(y)
    res = []
    for s in (s1, s2):
        X, Y = s[y == 1], s[y == 0]
        psi = (X[:, None] > Y[None, :]).astype(float) + 0.5 * (X[:, None] == Y[None, :])
        res.append((psi.mean(), psi.mean(1), psi.mean(0)))
    m, n = len(res[0][1]), len(res[0][2])
    var = lambda a, b: np.cov(a, b)[0, 1]
    v = (var(res[0][1], res[0][1]) + var(res[1][1], res[1][1]) - 2 * var(res[0][1], res[1][1])) / m \
        + (var(res[0][2], res[0][2]) + var(res[1][2], res[1][2]) - 2 * var(res[0][2], res[1][2])) / n
    return res[0][0], res[1][0], float(np.sqrt(v))


def simulate(rng, n, prev, a1, a2, rho, noise):
    y = (rng.random(n) < prev).astype(int)
    draw = (lambda: rng.standard_normal(n)) if noise == "normal" else (lambda: rng.standard_t(3, n))
    c, z1, z2 = draw(), draw(), draw()                     # sukeičiama konstrukcija: e1, e2 vienodai pasiskirstę, koreliacija rho
    e1 = np.sqrt(rho) * c + np.sqrt(1 - rho) * z1
    e2 = np.sqrt(rho) * c + np.sqrt(1 - rho) * z2
    return y, a1 * y + e1, a2 * y + e2


def scenario(name, sims, n, prev, a1, a2, rho, noise, b, seed):
    rng = np.random.default_rng(seed)
    rej = {"delong_auc": 0, "boot_wald_auc": 0, "boot_wald_prauc": 0, "uncentered_auc": 0, "uncentered_prauc": 0}
    se_ratio = []
    for i in range(sims):
        y, s1, s2 = simulate(rng, n, prev, a1, a2, rho, noise)
        dl = S.delong_paired(y, s1, s2)
        D, _ = S.paired_bootstrap(y, {"m": s1, "b": s2}, np.arange(n), [("m", "b")], b=b, seed=seed * 1000 + i)
        da, dp = D[("m", "b", "auc")], D[("m", "b", "prauc")]
        from sklearn.metrics import average_precision_score as ap
        dp_hat = ap(y, s1) - ap(y, s2)
        rej["delong_auc"] += dl["p_one_sided"] <= 0.05
        rej["boot_wald_auc"] += S.boot_wald(dl["delta"], da)["p_one_sided"] <= 0.05
        rej["boot_wald_prauc"] += S.boot_wald(dp_hat, dp)["p_one_sided"] <= 0.05
        rej["uncentered_auc"] += S.uncentered_tail(da) <= 0.05
        rej["uncentered_prauc"] += S.uncentered_tail(dp) <= 0.05
        se_ratio.append(dl["se"] / np.std(da, ddof=1))
    rate = {k: round(v / sims, 4) for k, v in rej.items()}
    return {"name": name, "sims": sims, "n": n, "prevalence": prev, "a_model": a1, "a_base": a2, "rho": rho, "noise": noise, "B": b,
            "rejection_rate": rate, "mc_se_at_0.05": round(float(np.sqrt(0.05 * 0.95 / sims)), 4),
            "delong_se_over_boot_se_median": round(float(np.median(se_ratio)), 4)}


def main():
    t0 = time.time()
    with SealedReadGuard() as G:
        rng = np.random.default_rng(7)
        chk = []
        for k in range(5):
            y = (rng.random(400) < 0.2).astype(int)
            s1 = np.round(y + rng.standard_normal(400), 1)            # su lygybėmis
            s2 = np.round(0.7 * y + rng.standard_normal(400), 1)
            d = S.delong_paired(y, s1, s2)
            a1, a2, se = slow_delong(y, s1, s2)
            chk.append(max(abs(d["auc_model"] - a1), abs(d["auc_base"] - a2), abs(d["se"] - se), abs(d["auc_model"] - roc_auc_score(y, s1))))
        res = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "purpose": "S3 metodikos auditas – tik sintetiniai duomenys",
               "delong_vs_direct_max_abs_diff": float(max(chk)),
               "scenarios": [scenario("H0 normalus triukšmas", 400, 800, 0.2, 1.0, 1.0, 0.5, "normal", 400, 11),
                             scenario("H0 sunkios uodegos (t3)", 400, 800, 0.2, 1.0, 1.0, 0.5, "t3", 400, 12),
                             scenario("H0 mažas dažnis (8 %)", 400, 800, 0.08, 1.0, 1.0, 0.5, "normal", 400, 13),
                             scenario("H1 Δ > 0 (galia)", 150, 800, 0.2, 1.3, 1.0, 0.5, "normal", 400, 14)]}
        opened = sorted(set(G.opened))
    res["sealed_files_opened"] = [p for p in opened if is_sealed(p if os.path.isabs(p) else os.path.join(REPO, p))]
    res["repo_files_opened"] = [p for p in opened if not os.path.isabs(p)]
    res["external_library_files_opened"] = sum(os.path.isabs(p) for p in opened)   # Python bibliotekų metaduomenys (importai)
    res["seconds"] = round(time.time() - t0, 1)
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "h1_stats_audit.json")
    json.dump(res, open(p, "w"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
