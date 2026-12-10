"""H1 statistinė metodika (S3 pataisa v2, 2026-12-10) – grynos funkcijos, BE H1 duomenų.

Iš anksto registruojama (E1 kandidatas, laukia savininko) H1 vertinimo statistika:
  * porinis įmonių (CIK) klasterinis bootstrap: kiekvienai kohortai VIENAS įmonių ėmimas (B = 10 000, PCG64 sėkla), bendras
    visoms hipotezėms, pogrupiams ir ribų (acquired_unknown 0/1) rinkiniams – identiški CIK indeksai; visos įmonės eilutės kartu;
    modelio, ablacijų ir etalonų balai lieka toje pačioje eilutėje (poros);
  * ΔAUC p – porinis DeLong (1988) testas (Sun & Xu 2014; vidutiniai rangai), vienpusis;
  * ΔPR-AUC p – centruotas Wald testas su porinio bootstrap SE: z = Δ̂ / SE*, p = 1 − Φ(z);
  * 95 % PI – porinio bootstrap procentilių intervalas;
  * C1: XGBoost prieš etalonus (ΔAUC – Holm; ΔPR-AUC – PI sąlygos, PRAUC_METHOD);
  * C6 (S7 = B, savininko sprendimas 2026-12-10): MODELIO ROBUSTIŠKUMO kriterijus – pašalinus bet kurią AB-1 grupę, abliuotas
    XGBoost vis dar lenkia parsimoninį logit; D6 – grupių indėlio (pilnas − abliuotas) DIAGNOSTIKA, ne sprendimo kriterijus ir ne
    įrodymas, kad grupė prideda vertės;
  * Holm (α = 0,05) šeima `family()` (m = 48); sprendimo taisyklės `decide(R)`.
Necentruoto bootstrap pasiskirstymo uodega (#{Δ* ≤ 0}) NENAUDOJAMA kaip p reikšmė.
"""
import hashlib
import math

import numpy as np
from scipy.stats import norm

COHORTS = ("2023-12-31", "2024-12-31")
SEEDS = {"2023-12-31": 20231231, "2024-12-31": 20241231}
B = 10_000
CHUNK = 500
ALPHA = 0.05
PRIMARY = "xgb"
SECONDARY = ("hgb", "lgbm", "cat")
STRONGEST = "pars_logit"                     # fiksuotas iš kūrimo (V6.5b) – H1 neparenkamas
PRIMARY_BASELINE = "last_growth"
AB1_GROUPS = ["augimas", "kokybė", "sveikata", "praskiedimas", "koncentracija", "8-K", "ketvirtiniai", "sąveika", "dydis", "istorija",
              "new_v6"]
C6_RULE = "robustness_gate"                 # S7 = B (savininko sprendimas 2026-12-10)
MIN_POS, MIN_NEG, MIN_AVAIL = 30, 30, 0.70  # S5
SUB_MIN_POS, SUB_MIN_NEG = 30, 5            # C4
PREC_MARGIN, MIN_DELTA_AUC = 0.03, 0.02     # C2, F
MAX_DEGENERATE_SHARE = 0.01
# Testo validumo taisyklė (užfiksuota 2026-12-10 PRIEŠ v2 simuliacijų rezultatus): testas laikomas patikimu, jei kiekviename jam
# taikytiname H0 scenarijuje (≥ 5 000 simuliacijų) I rūšies klaida ≤ 0,06. Jei ΔPR-AUC bootstrap Wald šios taisyklės neatitinka,
# taikoma atsarginė schema: 4 ΔPR-AUC hipotezės išimamos iš Holm šeimos, o C1 ΔPR-AUC sąlyga = porinio bootstrap Bonferroni PI
# (lygis 1 − 0,05 / 8 = 99,375 %) apatinė riba > 0 (be p reikšmės).
TYPE1_MAX = 0.06
PRAUC_FALLBACK_CI_LEVEL = 1 - 0.05 / 8
# Taisyklės taikymo rezultatas (`h1_stats_audit_v2.json`, 2026-12-10): ΔPR-AUC bootstrap Wald I rūšies klaida n = 300 – 0,0632 > 0,06
# (n = 2 000 – 0,0578, Wilson [0,0517; 0,0646]) → taikoma atsarginė schema. DeLong (maks. 0,0504) ir Wald ΔAUC (0,0508) – patikimi.
PRAUC_MODE = "fallback_bonferroni_ci"
# GALUTINIS ΔPR-AUC metodas (`h1_prauc_final_audit.json`; taisyklė užfiksuota prieš paleidimą, commit 28b219c): M1 procentilių PI,
# vienpusis lygis 0,003125 – tinkamas (atskiros sąlygos klaida 0,0029–0,0053 ≤ 0,00625; sankirtos klaidingas patvirtinimas 0 / 4 000,
# Wilson ≤ 0,001; galia 0,79). M2 BCa – netinkamas (iki 0,0098). M3 – tinkamas, bet nereikalingas (galia 0,64).
PRAUC_METHOD = "percentile_bonf"


def ab(g):
    return f"{PRIMARY}_ab1_{g}"


# ---------------------------------------------------------------- hipotezių šeima
def family():
    """Holm šeima (α = 0,05; m = 48), tik DeLong ΔAUC hipotezės:
    C1 (4): XGBoost − {parsimoninis logit, last_growth} × 2 kohortos;
    C6 (22) – robustiškumas (sprendimo kriterijus): abliuotas XGBoost − parsimoninis logit × 11 grupių × 2 kohortos;
    D6 (22) – grupių indėlio diagnostika (ne kriterijus): pilnas XGBoost − abliuotas XGBoost × 11 × 2.
    D6 įtraukta į Holm šeimą (konservatyvu: didesnis m griežtina C1 ir C6)."""
    H = []
    for c in COHORTS:
        for b in (STRONGEST, PRIMARY_BASELINE):
            H.append({"id": f"C1|{c}|{PRIMARY}|{b}|auc", "criterion": "C1", "cohort": c, "model": PRIMARY, "baseline": b, "metric": "auc",
                      "test": "delong"})
        for g in AB1_GROUPS:
            H.append({"id": f"C6|{c}|{ab(g)}|{STRONGEST}|auc", "criterion": "C6", "cohort": c, "model": ab(g), "baseline": STRONGEST,
                      "metric": "auc", "test": "delong", "group": g, "role": "robustiškumas (kriterijus)"})
        for g in AB1_GROUPS:
            H.append({"id": f"D6|{c}|{PRIMARY}|{ab(g)}|auc", "criterion": "D6", "cohort": c, "model": PRIMARY, "baseline": ab(g),
                      "metric": "auc", "test": "delong", "group": g, "role": "grupės indėlio diagnostika (ne kriterijus)"})
    return H


PRAUC_LEVELS = {"percentile_bonf": 0.003125, "bca_bonf": 0.003125, "percentile_ultra": 0.000625}


def prauc_conditions():
    """C1 ΔPR-AUC sąlygos (4, ne Holm): XGBoost − {parsimoninis logit, last_growth} × 2 kohortos; vienpusė apatinė riba > 0."""
    return [{"id": f"C1PR|{c}|{PRIMARY}|{b}|prauc", "criterion": "C1", "cohort": c, "model": PRIMARY, "baseline": b, "metric": "prauc",
             "method": PRAUC_METHOD, "one_sided_level": PRAUC_LEVELS[PRAUC_METHOD]} for c in COHORTS for b in (STRONGEST, PRIMARY_BASELINE)]


def bonferroni_ci(d, level=PRAUC_FALLBACK_CI_LEVEL):
    q = (1 - level) / 2
    return [float(np.quantile(d, q)), float(np.quantile(d, 1 - q))]


def jackknife_ap_delta(y, s1, s2):
    """Leave-one-company-out ΔAP (kohortoje įmonė = 1 eilutė)."""
    y = np.asarray(y).astype(int)
    W = 1.0 - np.eye(len(y))
    return _Sorted(s1).batch(y, W)[1] - _Sorted(s2).batch(y, W)[1]


def bca_lower(d_star, d_hat, jack, alpha):
    """Vienpusė BCa (Efron 1987) apatinė riba: z0 iš bootstrap, pagreitis iš jackknife."""
    p0 = np.clip((np.asarray(d_star) < d_hat).mean(), 1e-6, 1 - 1e-6)
    z0 = norm.ppf(p0)
    m = np.mean(jack)
    num, den = ((m - jack) ** 3).sum(), 6.0 * (((m - jack) ** 2).sum()) ** 1.5
    a = num / den if den > 0 else 0.0
    za = norm.ppf(alpha)
    return float(np.quantile(d_star, norm.cdf(z0 + (z0 + za) / (1 - a * (z0 + za)))))


def prauc_lower_bound(d_star, d_hat=None, jack=None, method=None):
    method = method or PRAUC_METHOD
    lvl = PRAUC_LEVELS[method]
    if method == "bca_bonf":
        return bca_lower(d_star, d_hat, jack, lvl)
    return float(np.quantile(d_star, lvl))


# ---------------------------------------------------------------- DeLong
def _midrank(x):
    order = np.argsort(x, kind="mergesort")
    z = x[order]
    n = len(x)
    t = np.zeros(n)
    i = 0
    while i < n:
        j = i
        while j < n and z[j] == z[i]:
            j += 1
        t[i:j] = 0.5 * (i + j - 1) + 1
        i = j
    out = np.empty(n)
    out[order] = t
    return out


def delong_components(y, s):
    y = np.asarray(y).astype(int)
    s = np.asarray(s, float)
    X, Y = s[y == 1], s[y == 0]
    m, n = len(X), len(Y)
    tx, ty, tz = _midrank(X), _midrank(Y), _midrank(np.r_[X, Y])
    auc = (tz[:m].sum() - m * (m + 1) / 2) / (m * n)
    v_pos = (tz[:m] - tx) / n            # teigiamų vietos reikšmės (V10)
    v_neg = 1 - (tz[m:] - ty) / m        # neigiamų vietos reikšmės (V01)
    return auc, v_pos, v_neg


def delong_paired(y, s_model, s_base):
    """Porinis DeLong testas H0: AUC_model − AUC_base ≤ 0 (vienpusis). Var(Δ) = S11 + S22 − 2·S12, S = Cov(V10)/m + Cov(V01)/n."""
    a1, p1, n1 = delong_components(y, s_model)
    a2, p2, n2 = delong_components(y, s_base)
    m, n = len(p1), len(n1)
    S = np.cov(np.vstack([p1, p2])) / m + np.cov(np.vstack([n1, n2])) / n
    var = S[0, 0] + S[1, 1] - 2 * S[0, 1]
    d = a1 - a2
    se = math.sqrt(max(var, 0.0))
    z = d / se if se > 0 else (math.inf if d > 0 else (-math.inf if d < 0 else 0.0))
    return {"auc_model": a1, "auc_base": a2, "delta": d, "se": se, "z": z, "p_one_sided": float(norm.sf(z)),
            "cov_matrix": S.tolist(), "ci95_delong": [d - 1.959963984540054 * se, d + 1.959963984540054 * se]}


# ---------------------------------------------------------------- porinis įmonių bootstrap
def draw_counts(k, b, seed, chunk=CHUNK):
    """Deterministiniai įmonių ėmimai: kiekvienas pakartojimas = rng.integers(0, k, k) (k įmonių su grąžinimu).
    Blokais generuojama ta pati seka kaip nuosekliai (testas). → (blokas m × k skaičių, blokas m × k indeksų)."""
    rng = np.random.Generator(np.random.PCG64(seed))
    done = 0
    while done < b:
        m = min(chunk, b - done)
        idx = rng.integers(0, k, (m, k))
        C = np.bincount((idx + np.arange(m)[:, None] * k).ravel(), minlength=m * k).reshape(m, k)
        yield C, idx
        done += m


class _Sorted:
    """Balų tvarka ir lygybių grupės – vieną kartą; svertinis AUC ir PR-AUC (sklearn ekvivalentai) visiems pakartojimams iškart."""

    def __init__(self, s):
        s = np.asarray(s, float)
        self.order = np.argsort(-s, kind="mergesort")
        ss = s[self.order]
        self.starts = np.r_[0, np.flatnonzero(ss[1:] != ss[:-1]) + 1]

    def batch(self, y, W):
        Ws = np.atleast_2d(np.asarray(W, float))[:, self.order]
        Wp = Ws * np.asarray(y, float)[self.order]
        Wn = Ws - Wp
        Pg, Ng = np.add.reduceat(Wp, self.starts, axis=1), np.add.reduceat(Wn, self.starts, axis=1)
        P, N = Pg.sum(1), Ng.sum(1)
        ok = (P > 0) & (N > 0)
        Ps, Ns = np.where(ok, P, 1.0), np.where(ok, N, 1.0)
        cn = np.cumsum(Ng, 1)
        auc = (Pg * (N[:, None] - cn) + 0.5 * Pg * Ng).sum(1) / (Ps * Ns)
        ctp, cfp = np.cumsum(Pg, 1), np.cumsum(Ng, 1)
        den = ctp + cfp
        prec = np.divide(ctp, den, out=np.zeros_like(ctp), where=den > 0)
        ap = (Pg / Ps[:, None] * prec).sum(1)
        return auc, ap, ok


def weighted_auc_ap(y, s, w=None):
    y = np.asarray(y).astype(int)
    w = np.ones(len(y)) if w is None else np.asarray(w, float)
    a, p, _ = _Sorted(s).batch(y, w[None, :])
    return float(a[0]), float(p[0])


def cohort_bootstrap(clusters, sets, scores, pairs, b=B, seed=0):
    """Vienas įmonių ėmimas visai kohortai.
    clusters – CIK visoms sąjungos eilutėms; sets – {vardas: (bool kaukė, y)}; scores – {balas: masyvas sąjungos eilutėms};
    pairs – {rinkinys: [(modelis, etalonas)]}. → (Δ* {(rinkinys, m, e, metrika): masyvas}, išsigimusių {rinkinys: n}, ėmimų SHA-256)."""
    uc, inv = np.unique(np.asarray(clusters), return_inverse=True)
    prep = {}
    for sname, (mask, y) in sets.items():
        mask = np.asarray(mask, bool)
        y = np.asarray(y).astype(int)
        need = sorted({k for p in pairs.get(sname, []) for k in p})
        prep[sname] = (mask, y, {k: _Sorted(np.asarray(scores[k], float)[mask]) for k in need})
    out = {(s, a, e, mt): [] for s, pl in pairs.items() for a, e in pl for mt in ("auc", "prauc")}
    degenerate = {s: 0 for s in sets}
    h = hashlib.sha256()
    for C, idx in draw_counts(len(uc), b, seed):
        h.update(idx.astype(np.int64).tobytes())
        Wrows = C[:, inv]
        for sname, (mask, y, srt) in prep.items():
            W = Wrows[:, mask]
            val = {k: srt[k].batch(y, W) for k in srt}
            okall = np.ones(len(W), bool)
            for k in val:
                okall &= val[k][2]
            degenerate[sname] += int((~okall).sum())
            for a, e in pairs.get(sname, []):
                out[(sname, a, e, "auc")].append((val[a][0] - val[e][0])[okall])
                out[(sname, a, e, "prauc")].append((val[a][1] - val[e][1])[okall])
    return {k: np.concatenate(v) if v else np.array([]) for k, v in out.items()}, degenerate, h.hexdigest()


def paired_bootstrap(y, scores, clusters, pairs, b=B, seed=0):
    """Suderinamumui: vienas rinkinys „all“. → ({(m, e, metrika): Δ*}, išsigimusių skaičius)."""
    n = len(y)
    D, deg, _ = cohort_bootstrap(clusters, {"all": (np.ones(n, bool), y)}, scores, {"all": pairs}, b=b, seed=seed)
    return {(a, e, mt): v for (s, a, e, mt), v in D.items()}, deg["all"]


def percentile_ci(d):
    return [float(np.quantile(d, 0.025)), float(np.quantile(d, 0.975))]


def boot_wald(delta_hat, d):
    se = float(np.std(d, ddof=1))
    z = delta_hat / se if se > 0 else (math.inf if delta_hat > 0 else 0.0)
    return {"se_boot": se, "z": z, "p_one_sided": float(norm.sf(z))}


def uncentered_tail(d):
    """TIK informacijai: necentruoto pasiskirstymo uodega (nenaudojama kaip p)."""
    return float((1 + (np.asarray(d) <= 0).sum()) / (len(d) + 1))


def holm(ps):
    ps = np.asarray(ps, float)
    o = np.argsort(ps, kind="stable")
    adj = np.empty(len(ps))
    run = 0.0
    for i, j in enumerate(o):
        run = max(run, min(1.0, (len(ps) - i) * ps[j]))
        adj[j] = run
    return adj


# ---------------------------------------------------------------- sprendimo taisyklės
def decide(R):
    """R['cohorts'][c]: gates, counts, metrics, tests (hipotezės ID → delta, ci95, p; ΔPR-AUC sąlygos ID → delta, ci_bonferroni),
    subgroups, bounds. Holm taikomas visai `family()` šeimai kartu (m = 48). C1 ir C6 vertinami atskirai; D6 – tik diagnostika."""
    fam = family()
    ids = [h["id"] for h in fam]
    tests = {}
    for c in COHORTS:
        tests.update(R["cohorts"][c]["tests"])
    missing = [i for i in ids if i not in tests]
    padj = dict(zip(ids, holm([tests[i]["p"] for i in ids]))) if not missing else {}
    out = {"c6_rule": C6_RULE, "prauc_method": PRAUC_METHOD, "holm_m": len(ids), "missing_hypotheses": missing, "p_holm": padj, "cohorts": {}}
    insufficient, reasons, all_pass = bool(missing), (["trūksta hipotezių"] if missing else []), not missing
    rej = lambda i: bool(i in padj and padj[i] <= ALPHA and tests[i]["ci95"][0] > 0)
    for c in COHORTS:
        r = R["cohorts"][c]
        g = r["gates"]
        ok_gates = all(g.get(k) for k in ("repro_ok", "pit_ok", "models_frozen_before_materialization", "cik_unique", "bootstrap_ok"))
        n_ok = r["counts"]["pos"] >= MIN_POS and r["counts"]["neg"] >= MIN_NEG and r["counts"]["availability"] >= MIN_AVAIL
        bnd = r["bounds"]
        c5 = len({bool(bnd[s]["ci95"][0] > 0) for s in ("base", "L", "U")}) == 1 and len({np.sign(bnd[s]["delta"]) for s in ("base", "L", "U")}) == 1
        if not (ok_gates and n_ok and c5):
            insufficient = True
            reasons.append(f"{c}: vartai={ok_gates}, imtis={n_ok}, ribos stabilios={c5}")
        c1_auc = all(rej(f"C1|{c}|{PRIMARY}|{b}|auc") for b in (STRONGEST, PRIMARY_BASELINE))
        prc = [tests.get(f"C1PR|{c}|{PRIMARY}|{b}|prauc") for b in (STRONGEST, PRIMARY_BASELINE)]
        if any(x is None for x in prc):
            insufficient = True
            reasons.append(f"{c}: trūksta ΔPR-AUC sąlygų")
        c1_pr = all(x is not None and x["lower_bound"] > 0 for x in prc)
        c1 = c1_auc and c1_pr
        mm, bm = r["metrics"][PRIMARY], r["metrics"][STRONGEST]
        c2 = mm["p10"] >= bm["p10"] + PREC_MARGIN and mm["p25"] >= bm["p25"] + PREC_MARGIN
        worse = [s["name"] for s in r["subgroups"] if s["pos"] >= SUB_MIN_POS and s["neg"] >= SUB_MIN_NEG and s["ci95"][1] < 0]
        c6 = all(rej(f"C6|{c}|{ab(gname)}|{STRONGEST}|auc") for gname in AB1_GROUPS)
        diag = {gname: {"delta": tests.get(f"D6|{c}|{PRIMARY}|{ab(gname)}|auc", {}).get("delta"),
                        "ci95": tests.get(f"D6|{c}|{PRIMARY}|{ab(gname)}|auc", {}).get("ci95"),
                        "p_holm": padj.get(f"D6|{c}|{PRIMARY}|{ab(gname)}|auc")} for gname in AB1_GROUPS}
        f = tests.get(f"C1|{c}|{PRIMARY}|{STRONGEST}|auc", {}).get("delta", -1) >= MIN_DELTA_AUC
        crit = {"C1": c1, "C2": c2, "C4": not worse, "C5": c5, "C6": c6, "F": f}
        out["cohorts"][c] = {"criteria": crit,
                             "d6_group_contribution_diagnostic": {"note": "Diagnostika, ne sprendimo kriterijus; neįrodo, kad grupė prideda vertės.",
                                                                  "groups": diag},
                             "subgroups_significantly_worse": worse, "gates_ok": ok_gates, "sample_ok": n_ok}
        all_pass &= all(crit.values())
    out["label"] = "INSUFFICIENT EVIDENCE" if insufficient else ("ACCEPTED (ribota išorinė laiko validacija)" if all_pass else "NOT PROVEN")
    out["reasons"] = reasons
    return out
