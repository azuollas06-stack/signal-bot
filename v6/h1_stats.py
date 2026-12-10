"""H1 statistinė metodika (S3 pataisa v2, 2026-12-10) – grynos funkcijos, BE H1 duomenų.

Iš anksto registruojama (E1 kandidatas, laukia savininko) H1 vertinimo statistika:
  * porinis įmonių (CIK) klasterinis bootstrap: kiekvienai kohortai VIENAS įmonių ėmimas (B = 10 000, PCG64 sėkla), bendras
    visoms hipotezėms, pogrupiams ir ribų (acquired_unknown 0/1) rinkiniams – identiški CIK indeksai; visos įmonės eilutės kartu;
    modelio, ablacijų ir etalonų balai lieka toje pačioje eilutėje (poros);
  * ΔAUC p – porinis DeLong (1988) testas (Sun & Xu 2014; vidutiniai rangai), vienpusis;
  * ΔPR-AUC p – centruotas Wald testas su porinio bootstrap SE: z = Δ̂ / SE*, p = 1 − Φ(z);
  * 95 % PI – porinio bootstrap procentilių intervalas;
  * C1: XGBoost prieš etalonus; C6: pilnas XGBoost − abliuotas XGBoost (grupės indėlis) – ir/ar robustiškumas (S7 sprendimas);
  * Holm (α = 0,05) šeima `family(c6_rule)`; sprendimo taisyklės `decide(R, c6_rule)`.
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
# S7 (savininko sprendimas, dar neužfiksuotas): C6 taisyklė
#   "contribution_all" – C6 = visų 11 grupių indėlis (pilnas − abliuotas) reikšmingas; Holm m = 30
#   "robustness_gate"  – C6 vartai = V6.5b robustiškumas (abliuotas − parsimoninis logit, 11 grupių); grupių indėlis
#                        (pilnas − abliuotas, 11 grupių) – testuojamas ir pateikiamas, bet ne vartai; Holm m = 52
C6_RULES = ("contribution_all", "robustness_gate")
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


def ab(g):
    return f"{PRIMARY}_ab1_{g}"


# ---------------------------------------------------------------- hipotezių šeima
def family(c6_rule):
    """Holm šeima (tik p reikšmės turinčios hipotezės).
    C1 (4): XGBoost − {parsimoninis logit, last_growth}, ΔAUC (DeLong) × 2 kohortos. ΔPR-AUC – ne Holm šeimoje (PRAUC_MODE):
            C1 ΔPR-AUC sąlyga = porinio bootstrap Bonferroni 99,375 % PI apatinė riba > 0 (`prauc_conditions()`).
    C6 indėlis (22): pilnas XGBoost − abliuotas XGBoost (ΔAUC = AUC_pilnas − AUC_abliuotas) × 11 grupių × 2 kohortos.
    C6R robustiškumas (22, tik „robustness_gate“): abliuotas XGBoost − parsimoninis logit × 11 × 2.
    m = 26 („contribution_all“) arba 48 („robustness_gate“)."""
    if c6_rule not in C6_RULES:
        raise ValueError(f"C6 taisyklė turi būti viena iš {C6_RULES} (savininko sprendimas S7)")
    H = []
    for c in COHORTS:
        for b in (STRONGEST, PRIMARY_BASELINE):
            H.append({"id": f"C1|{c}|{PRIMARY}|{b}|auc", "criterion": "C1", "cohort": c, "model": PRIMARY, "baseline": b, "metric": "auc",
                      "test": "delong"})
        for g in AB1_GROUPS:
            H.append({"id": f"C6|{c}|{PRIMARY}|{ab(g)}|auc", "criterion": "C6", "cohort": c, "model": PRIMARY, "baseline": ab(g),
                      "metric": "auc", "test": "delong", "group": g})
        if c6_rule == "robustness_gate":
            for g in AB1_GROUPS:
                H.append({"id": f"C6R|{c}|{ab(g)}|{STRONGEST}|auc", "criterion": "C6R", "cohort": c, "model": ab(g), "baseline": STRONGEST,
                          "metric": "auc", "test": "delong", "group": g})
    return H


def prauc_conditions():
    """C1 ΔPR-AUC sąlygos (4, ne Holm): XGBoost − {parsimoninis logit, last_growth} × 2 kohortos; Bonferroni PI apatinė riba > 0."""
    return [{"id": f"C1PR|{c}|{PRIMARY}|{b}|prauc", "criterion": "C1", "cohort": c, "model": PRIMARY, "baseline": b, "metric": "prauc",
             "test": "bootstrap_bonferroni_ci", "ci_level": PRAUC_FALLBACK_CI_LEVEL} for c in COHORTS for b in (STRONGEST, PRIMARY_BASELINE)]


def bonferroni_ci(d, level=PRAUC_FALLBACK_CI_LEVEL):
    q = (1 - level) / 2
    return [float(np.quantile(d, q)), float(np.quantile(d, 1 - q))]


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
def decide(R, c6_rule):
    """R['cohorts'][c]: gates, counts, metrics, tests (hipotezės ID → delta, ci95, p; ΔPR-AUC sąlygos ID → delta, ci_bonferroni),
    subgroups, bounds. Holm taikomas visai `family(c6_rule)` šeimai kartu. C1 ir C6 vertinami atskirai."""
    fam = family(c6_rule)
    ids = [h["id"] for h in fam]
    tests = {}
    for c in COHORTS:
        tests.update(R["cohorts"][c]["tests"])
    missing = [i for i in ids if i not in tests]
    padj = dict(zip(ids, holm([tests[i]["p"] for i in ids]))) if not missing else {}
    out = {"c6_rule": c6_rule, "holm_m": len(ids), "missing_hypotheses": missing, "p_holm": padj, "cohorts": {}}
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
        c1_pr = all(x is not None and x["ci_bonferroni"][0] > 0 for x in prc)
        c1 = c1_auc and c1_pr
        mm, bm = r["metrics"][PRIMARY], r["metrics"][STRONGEST]
        c2 = mm["p10"] >= bm["p10"] + PREC_MARGIN and mm["p25"] >= bm["p25"] + PREC_MARGIN
        worse = [s["name"] for s in r["subgroups"] if s["pos"] >= SUB_MIN_POS and s["neg"] >= SUB_MIN_NEG and s["ci95"][1] < 0]
        contrib = {gname: rej(f"C6|{c}|{PRIMARY}|{ab(gname)}|auc") for gname in AB1_GROUPS}
        robust = {gname: rej(f"C6R|{c}|{ab(gname)}|{STRONGEST}|auc") for gname in AB1_GROUPS} if c6_rule == "robustness_gate" else None
        c6 = all(contrib.values()) if c6_rule == "contribution_all" else all(robust.values())
        f = tests.get(f"C1|{c}|{PRIMARY}|{STRONGEST}|auc", {}).get("delta", -1) >= MIN_DELTA_AUC
        crit = {"C1": c1, "C2": c2, "C4": not worse, "C5": c5, "C6": c6, "F": f}
        out["cohorts"][c] = {"criteria": crit, "group_contribution_proven": contrib, "robustness": robust,
                             "subgroups_significantly_worse": worse, "gates_ok": ok_gates, "sample_ok": n_ok}
        all_pass &= all(crit.values())
    out["label"] = "INSUFFICIENT EVIDENCE" if insufficient else ("ACCEPTED (ribota išorinė laiko validacija)" if all_pass else "NOT PROVEN")
    out["reasons"] = reasons
    return out
