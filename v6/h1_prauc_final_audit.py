"""GALUTINIS (vienkartinis) ΔPR-AUC sąlygų metodikos auditas – tik sintetiniai duomenys, BE H1, `SealedReadGuard` viduje.

Savininko nurodymas 2026-12-10: vienas galutinis etapas; dalinės nulinės hipotezės ir priklausomos sąlygos; jei metodas nepatikimas –
konservatyvesnis, gerai pagrįstas metodas. TAISYKLĖ UŽFIKSUOTA PRIEŠ PALEIDIMĄ (šis failas įrašomas į git prieš rezultatus):

  Kandidatai (eilės tvarka):
    M1 „percentile_bonf“ – porinio bootstrap procentilių PI, vienpusis lygis 0,05 / 16 = 0,003125 (dabartinė atsarginė schema);
    M2 „bca_bonf“        – BCa (Efron 1987; z0 ir pagreitis iš įmonių jackknife) tuo pačiu lygiu;
    M3 „percentile_ultra“ – procentilių PI, vienpusis lygis 0,05 / 80 = 0,000625 (ypač konservatyvi; paskutinė išeitis).
  Metodas tinkamas, jei VISUOSE H0 / daliniuose H0 scenarijuose:
    (a) kiekvienos sąlygos, kurios H0 tiesa, faktinė vienpusė klaida ≤ VALID_MAX = 0,00625 (2 × 0,003125);
    (b) C1 ΔPR-AUC sankirtos (visos 4 sąlygos įvykdytos, nors bent viena H0 tiesa) klaidingo patvirtinimo dažnis ≤ VALID_MAX.
  Pasirenkamas pirmas tinkamas iš M1, M2; jei nė vienas – M3 (nepriklausomai nuo jo rezultatų; dokumentuojama).

Struktūra kiekvienoje simuliacijoje: 2 kohortos po n įmonių; 70 % įmonių bendros (bendras įmonės latentinis efektas → priklausomybė tarp
kohortų); modelis ir 2 etalonai tose pačiose įmonėse (koreliuoti balai → priklausomybė tarp sąlygų). 4 sąlygos = 2 etalonai × 2 kohortos.
  python -m v6.h1_prauc_final_audit   # → out_v6/h1_readiness/h1_prauc_final_audit.json
"""
import datetime as dt
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np
from scipy.stats import norm

from . import h1_stats as S
from .h1_guard import REPO, SealedReadGuard, is_sealed
from .h1_stats_audit import wilson

VALID_MAX = 0.00625
LEVELS = {"percentile_bonf": 0.003125, "bca_bonf": 0.003125, "percentile_ultra": 0.000625}
ORDER = ["percentile_bonf", "bca_bonf"]
LAST_RESORT = "percentile_ultra"
SIMS_NULL, SIMS_POWER, BOOT, N, OVERLAP = 4000, 1000, 2000, 600, 0.7


def bca_lower(d_star, d_hat, jack, alpha):
    """Vienpusė BCa apatinė riba lygiu alpha. jack – leave-one-company-out Δ įverčiai."""
    p0 = np.clip((d_star < d_hat).mean(), 1e-6, 1 - 1e-6)
    z0 = norm.ppf(p0)
    m = jack.mean()
    num, den = ((m - jack) ** 3).sum(), 6.0 * (((m - jack) ** 2).sum()) ** 1.5
    a = num / den if den > 0 else 0.0
    za = norm.ppf(alpha)
    adj = norm.cdf(z0 + (z0 + za) / (1 - a * (z0 + za)))
    return float(np.quantile(d_star, adj))


def jackknife_ap_delta(y, s1, s2):
    n = len(y)
    W = 1.0 - np.eye(n)
    a1 = S._Sorted(s1).batch(y, W)[1]
    a2 = S._Sorted(s2).batch(y, W)[1]
    return a1 - a2


def make(rng, sc):
    """Dvi kohortos su persidengiančiomis įmonėmis. Balai: modelis a_m, etalonai a_b1, a_b2; bendras įmonės efektas u."""
    n, ov = sc["n"], sc["overlap"]
    n_common = int(round(ov * n))
    u = rng.standard_normal(2 * n - n_common)
    ids = [np.arange(n), np.r_[np.arange(n_common), n + np.arange(n - n_common)]]
    out = []
    for k in range(2):
        uk = u[ids[k]]
        y = (rng.random(n) < 1 / (1 + np.exp(-(sc["logit0"] + 0.8 * uk)))).astype(int)
        c = rng.standard_normal(n)
        sig = y + 0.3 * uk
        e = lambda kind: (rng.standard_normal(n) if kind == "normal" else rng.standard_t(3, n) / math.sqrt(3))
        sm = sc["a_m"] * sig + math.sqrt(sc["rho"]) * c + math.sqrt(1 - sc["rho"]) * e("normal")
        b1 = sc["a_b1"] * sig + math.sqrt(sc["rho"]) * c + math.sqrt(1 - sc["rho"]) * e(sc["noise_b1"])
        b2 = sc["a_b2"] * sig + math.sqrt(sc["rho"]) * c + math.sqrt(1 - sc["rho"]) * e("normal")
        out.append((y, sm, b1, b2))
    return out


def calibrate_b1(sc, seed=77, reps=3):
    """a_b1 tokia, kad populiacinis AP(b1) = AP(modelio) (dideli imtys, fiksuotos sėklos)."""
    big = dict(sc, n=400_000, overlap=0.0)
    lo, hi = 0.3 * sc["a_m"], 3.0 * sc["a_m"]
    for _ in range(30):
        mid = (lo + hi) / 2
        diffs = []
        for r in range(reps):
            rng = np.random.default_rng(seed + r)
            y, sm, b1, _ = make(rng, dict(big, a_b1=mid))[0]
            diffs.append(S.weighted_auc_ap(y, b1)[1] - S.weighted_auc_ap(y, sm)[1])
        lo, hi = (mid, hi) if np.mean(diffs) < 0 else (lo, mid)
    return (lo + hi) / 2


def run(args):
    sc, sims = args
    rng = np.random.default_rng(sc["seed"])
    methods = list(LEVELS)
    single = {m: {"b1": 0, "b2": 0} for m in methods}
    conj = {m: 0 for m in methods}
    t0 = time.time()
    for i in range(sims):
        passed = {m: [] for m in methods}
        for k, (y, sm, b1, b2) in enumerate(make(rng, sc)):
            D, deg = S.paired_bootstrap(y, {"m": sm, "b1": b1, "b2": b2}, np.arange(len(y)), [("m", "b1"), ("m", "b2")], b=BOOT,
                                        seed=sc["seed"] * 1_000_000 + 2 * i + k)
            for bn, bs in (("b1", b1), ("b2", b2)):
                ds = D[("m", bn, "prauc")]
                dh = S.weighted_auc_ap(y, sm)[1] - S.weighted_auc_ap(y, bs)[1]
                jack = jackknife_ap_delta(y, sm, bs)
                lb = {"percentile_bonf": float(np.quantile(ds, LEVELS["percentile_bonf"])),
                      "bca_bonf": bca_lower(ds, dh, jack, LEVELS["bca_bonf"]),
                      "percentile_ultra": float(np.quantile(ds, LEVELS["percentile_ultra"]))}
                for m in methods:
                    ok = lb[m] > 0
                    passed[m].append(ok)
                    if ok and sc["null_" + bn]:
                        single[m][bn] += 1
        for m in methods:
            if all(passed[m]) and (sc["null_b1"] or sc["null_b2"]):
                conj[m] += 1
            elif all(passed[m]) and sc["kind"] == "power":
                conj[m] += 1
    per = {m: {bn: {"rate_per_condition": round(single[m][bn] / (2 * sims), 5), "wilson95": wilson(single[m][bn], 2 * sims)}
               for bn in ("b1", "b2") if sc["null_" + bn]} for m in methods}
    res = {m: {"single": per[m], "conjunction_rate": round(conj[m] / sims, 5), "conjunction_wilson95": wilson(conj[m], sims)} for m in methods}
    return {**sc, "sims": sims, "B": BOOT, "results": res, "seconds": round(time.time() - t0, 1)}


def scenarios():
    base = dict(n=N, overlap=OVERLAP, logit0=-1.6, rho=0.5, a_m=1.0, a_b2=1.0, noise_b1="normal", kind="H0")
    full = dict(base, name="Pilna H0: abu etalonai = modelis (sukeičiami), priklausomos kohortos", a_b1=1.0, null_b1=True, null_b2=True, seed=51)
    part_ne = dict(base, name="Dalinė H0: b1 = modelis (nesukeičiamas, t3, kalibruotas AP), b2 silpnesnis", noise_b1="t3", a_b2=0.6,
                   null_b1=True, null_b2=False, seed=52)
    part_ne["a_b1"] = calibrate_b1(part_ne)
    small = dict(base, name="Pilna H0: n = 300, 10 % dažnis", n=300, logit0=-2.4, a_b1=1.0, null_b1=True, null_b2=True, seed=53)
    power = dict(base, name="Galia: modelis stipresnis už abu etalonus", a_m=1.5, a_b1=1.0, a_b2=0.8, null_b1=False, null_b2=False,
                 kind="power", seed=54)
    return [(full, SIMS_NULL), (part_ne, SIMS_NULL), (small, SIMS_NULL), (power, SIMS_POWER)]


def choose(rows):
    """Iš anksto užfiksuota pasirinkimo taisyklė."""
    valid = {}
    for m in LEVELS:
        ok = True
        for r in rows:
            if r["kind"] != "H0":
                continue
            rr = r["results"][m]
            ok &= all(v["rate_per_condition"] <= VALID_MAX for v in rr["single"].values())
            ok &= rr["conjunction_rate"] <= VALID_MAX
        valid[m] = bool(ok)
    chosen = next((m for m in ORDER if valid[m]), LAST_RESORT)
    return valid, chosen


def main():
    t0 = time.time()
    with SealedReadGuard() as G:
        scs = scenarios()
        with Pool(2) as pool:
            rows = pool.map(run, scs)
        opened = sorted(set(G.opened))
    valid, chosen = choose(rows)
    res = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "purpose": "Galutinis ΔPR-AUC sąlygų auditas – tik sintetiniai duomenys; H1 nenaudotas",
           "rule": {"valid_max": VALID_MAX, "levels": LEVELS, "order": ORDER, "last_resort": LAST_RESORT},
           "settings": {"sims_null": SIMS_NULL, "sims_power": SIMS_POWER, "B": BOOT, "n": N, "overlap": OVERLAP},
           "scenarios": rows, "valid": valid, "chosen": chosen,
           "sealed_files_opened": [p for p in opened if is_sealed(p if os.path.isabs(p) else os.path.join(REPO, p))],
           "repo_files_opened": [p for p in opened if not os.path.isabs(p)], "seconds": round(time.time() - t0, 1)}
    p = os.path.join(os.getenv("V6_OUT", "out_v6"), "h1_readiness", "h1_prauc_final_audit.json")
    json.dump(res, open(p, "w"), ensure_ascii=False, indent=1)
    print(json.dumps({"valid": valid, "chosen": chosen, "rows": [{r["name"]: r["results"]} for r in rows]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
