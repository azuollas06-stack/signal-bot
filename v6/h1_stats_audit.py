"""S3 statistinės metodikos auditas v2 – tik sintetiniai duomenys (BE H1), vykdoma `SealedReadGuard` viduje.

Tikrinama:
  1. DeLong = tiesioginis O(m·n) skaičiavimas (AUC, dispersija ir kovariacija); DeLong Var(Δ) ≈ didelio bootstrap Var(Δ);
  2. I rūšies klaida (vienpusė, α = 0,05) ≥ 5 000 simuliacijų kiekviename H0 scenarijuje, B = 2 000:
     DeLong (ΔAUC), porinio bootstrap Wald (ΔAUC, ΔPR-AUC); necentruota uodega – tik palyginimui;
     scenarijai: normalus, sunkios uodegos (t3), mažas dažnis (8 %), maža imtis (n = 300), didelė (n = 2 000),
     H1 artimas (n = 2 000, 15 %, AUC ≈ 0,84), du NESUKEIČIAMI H0 (skirtingi balų pasiskirstymai, kalibruota vienodam AP / AUC);
  3. galia; 4. Monte Carlo 95 % Wilson intervalai.
  python -m v6.h1_stats_audit [--sims 5000 --boot 2000 --procs 2]   # → out_v6/h1_readiness/h1_stats_audit_v2.json
"""
import argparse
import datetime as dt
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np
from sklearn.metrics import roc_auc_score

from . import h1_stats as S
from .h1_guard import REPO, SealedReadGuard, is_sealed

OUT = os.path.join(os.getenv("V6_OUT", "out_v6"), "h1_readiness")


def slow_delong(y, s1, s2):
    """Tiesioginis DeLong: ψ matrica, struktūriniai komponentai, pilna 2 × 2 kovariacija."""
    y = np.asarray(y)
    res = []
    for s in (s1, s2):
        X, Y = s[y == 1], s[y == 0]
        psi = (X[:, None] > Y[None, :]).astype(float) + 0.5 * (X[:, None] == Y[None, :])
        res.append((psi.mean(), psi.mean(1), psi.mean(0)))
    m, n = len(res[0][1]), len(res[0][2])
    cv = lambda a, b: float(np.cov(a, b)[0, 1])
    S10 = [[cv(res[i][1], res[j][1]) for j in range(2)] for i in range(2)]
    S01 = [[cv(res[i][2], res[j][2]) for j in range(2)] for i in range(2)]
    cov = [[S10[i][j] / m + S01[i][j] / n for j in range(2)] for i in range(2)]
    v = cov[0][0] + cov[1][1] - 2 * cov[0][1]
    return res[0][0], res[1][0], float(np.sqrt(v)), cov


def noise(rng, kind, n):
    if kind == "normal":
        return rng.standard_normal(n)
    return rng.standard_t(3, n) / math.sqrt(3.0)                  # t3, vieneto dispersija


def gen(rng, sc):
    """Sukeičiama konstrukcija: e1, e2 = √ρ·c + √(1−ρ)·z (vienodi pasiskirstymai); nesukeičiama: e2 individualus komponentas – t3."""
    n, prev, rho = sc["n"], sc["prev"], sc["rho"]
    y = (rng.random(n) < prev).astype(int)
    c = noise(rng, sc["noise1"], n)
    e1 = math.sqrt(rho) * c + math.sqrt(1 - rho) * noise(rng, sc["noise1"], n)
    e2 = math.sqrt(rho) * c + math.sqrt(1 - rho) * noise(rng, sc["noise2"], n)
    return y, sc["a1"] * y + e1, sc["a2"] * y + e2


def calibrate(sc, metric, seed=99, n=1_000_000):
    """a2 tokia, kad populiacinis AP (arba AUC) sutaptų (bisekcija dideliame imtyje; fiksuota sėkla)."""
    lo, hi = 0.3 * sc["a1"], 3.0 * sc["a1"]
    for _ in range(40):
        mid = (lo + hi) / 2
        rng = np.random.default_rng(seed)
        y, s1, s2 = gen(rng, dict(sc, n=n, a2=mid))
        m1, m2 = (S.weighted_auc_ap(y, s1)[1], S.weighted_auc_ap(y, s2)[1]) if metric == "ap" else (roc_auc_score(y, s1), roc_auc_score(y, s2))
        lo, hi = (mid, hi) if m2 < m1 else (lo, mid)
    return (lo + hi) / 2


def wilson(k, n, z=1.959963984540054):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 4), round(c + h, 4)]


def run_scenario(args):
    sc, sims, b = args
    rng = np.random.default_rng(sc["seed"])
    keys = ["delong_auc", "boot_wald_auc", "boot_wald_prauc", "uncentered_auc", "uncentered_prauc"]
    rej = dict.fromkeys(keys, 0)
    ratio, skew_ap = [], []
    t0 = time.time()
    for i in range(sims):
        y, s1, s2 = gen(rng, sc)
        dl = S.delong_paired(y, s1, s2)
        D, deg = S.paired_bootstrap(y, {"m": s1, "b": s2}, np.arange(sc["n"]), [("m", "b")], b=b, seed=sc["seed"] * 100_000 + i)
        da, dp = D[("m", "b", "auc")], D[("m", "b", "prauc")]
        dp_hat = S.weighted_auc_ap(y, s1)[1] - S.weighted_auc_ap(y, s2)[1]
        rej["delong_auc"] += dl["p_one_sided"] <= 0.05
        rej["boot_wald_auc"] += S.boot_wald(dl["delta"], da)["p_one_sided"] <= 0.05
        rej["boot_wald_prauc"] += S.boot_wald(dp_hat, dp)["p_one_sided"] <= 0.05
        rej["uncentered_auc"] += S.uncentered_tail(da) <= 0.05
        rej["uncentered_prauc"] += S.uncentered_tail(dp) <= 0.05
        ratio.append(dl["se"] / np.std(da, ddof=1))
        if i < 500:
            z = (dp - dp.mean()) / dp.std()
            skew_ap.append(float((z ** 3).mean()))
    return {**{k: v for k, v in sc.items()}, "sims": sims, "B": b,
            "rejection_rate": {k: round(v / sims, 4) for k, v in rej.items()},
            "mc_wilson95": {k: wilson(v, sims) for k, v in rej.items()},
            "delong_se_over_boot_se_median": round(float(np.median(ratio)), 4),
            "boot_prauc_skewness_median": round(float(np.median(skew_ap)), 4), "seconds": round(time.time() - t0, 1)}


def scenarios(sims, power_sims):
    base = dict(prev=0.2, rho=0.5, a1=1.0, a2=1.0, noise1="normal", noise2="normal", n=800, kind="H0")
    L = [dict(base, name="H0 normalus, n=800", seed=21),
         dict(base, name="H0 sunkios uodegos t3, n=800", noise1="t3", noise2="t3", seed=22),
         dict(base, name="H0 mažas dažnis 8 %, n=800", prev=0.08, seed=23),
         dict(base, name="H0 maža imtis n=300", n=300, seed=24),
         dict(base, name="H0 didelė imtis n=2000", n=2000, seed=25),
         dict(base, name="H0 H1 artimas: n=2000, 15 %, AUC≈0,84", n=2000, prev=0.15, a1=1.4, a2=1.4, rho=0.6, seed=26)]
    ne = dict(base, noise2="t3", rho=0.5)
    a_ap = calibrate(ne, "ap")
    a_auc = calibrate(ne, "auc")
    L += [dict(ne, name="H0 nesukeičiamas (normalus vs t3), vienodas AP, n=800", a2=a_ap, seed=27, calibrated_for="ap"),
          dict(ne, name="H0 nesukeičiamas (normalus vs t3), vienodas AUC, n=800", a2=a_auc, seed=28, calibrated_for="auc")]
    P = [dict(base, name="Galia: n=800, a 1,3 vs 1,0", a1=1.3, seed=31, kind="power"),
         dict(base, name="Galia: H1 artimas n=2000, 15 %, a 1,5 vs 1,4", n=2000, prev=0.15, a1=1.5, a2=1.4, rho=0.6, seed=32, kind="power")]
    return [(s, sims) for s in L] + [(s, power_sims) for s in P]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sims", type=int, default=5000)
    ap.add_argument("--power-sims", type=int, default=1000)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--procs", type=int, default=2)
    ap.add_argument("--out", default=os.path.join(OUT, "h1_stats_audit_v2.json"))
    a = ap.parse_args(argv)
    t0 = time.time()
    with SealedReadGuard() as G:
        rng = np.random.default_rng(7)
        chk = []
        for k in range(5):
            y = (rng.random(400) < 0.2).astype(int)
            s1 = np.round(y + rng.standard_normal(400), 1)
            s2 = np.round(0.7 * y + 0.5 * s1 + rng.standard_normal(400), 1)            # koreliuoti, su lygybėmis
            d = S.delong_paired(y, s1, s2)
            a1, a2, se, cov = slow_delong(y, s1, s2)
            chk.append(max(abs(d["auc_model"] - a1), abs(d["auc_base"] - a2), abs(d["se"] - se),
                           float(np.max(np.abs(np.array(d["cov_matrix"]) - np.array(cov))))))
        y = (rng.random(1500) < 0.2).astype(int)
        s1 = y + rng.standard_normal(1500)
        s2 = 0.8 * y + 0.6 * s1 + rng.standard_normal(1500)
        D, _ = S.paired_bootstrap(y, {"m": s1, "b": s2}, np.arange(1500), [("m", "b")], b=20_000, seed=5)
        var_ratio = S.delong_paired(y, s1, s2)["se"] ** 2 / np.var(D[("m", "b", "auc")], ddof=1)
        scs = scenarios(a.sims, a.power_sims)
        with Pool(a.procs) as pool:
            rows = pool.map(run_scenario, [(s, n, a.boot) for s, n in scs])
        opened = sorted(set(G.opened))
    res = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "purpose": "S3 metodikos auditas v2 – tik sintetiniai duomenys; H1 nenaudotas",
           "delong_vs_direct_max_abs_diff": float(max(chk)), "delong_var_over_boot20000_var": round(float(var_ratio), 4),
           "settings": {"sims_null": a.sims, "sims_power": a.power_sims, "B": a.boot, "alpha_one_sided": 0.05}, "scenarios": rows,
           "sealed_files_opened": [p for p in opened if is_sealed(p if os.path.isabs(p) else os.path.join(REPO, p))],
           "repo_files_opened": [p for p in opened if not os.path.isabs(p)],
           "external_library_files_opened": sum(os.path.isabs(p) for p in opened), "seconds": round(time.time() - t0, 1)}
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(res, open(a.out, "w"), ensure_ascii=False, indent=1)
    for r in rows:
        print(r["name"], r["rejection_rate"], r["mc_wilson95"]["boot_wald_prauc"], r["seconds"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
