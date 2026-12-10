"""H1 statistinė metodika (S3 pataisa, 2026-12-10) – grynos funkcijos, BE H1 duomenų.

Įgyvendina iš anksto registruojamą (juodraštis, laukia E1) H1 vertinimo statistiką:
  * porinis įmonių (CIK) klasterinis bootstrap: imamos įmonės su grąžinimu, visos tos įmonės eilutės kartu, modelio ir visų
    etalonų balai lieka toje pačioje eilutėje (poros išsaugomos); B = 10 000; deterministinė PCG64 sėkla kiekvienai kohortai;
  * ΔAUC p reikšmė – DeLong (1988) porinis testas (Sun & Xu 2014 greitas algoritmas, vidutiniai rangai lygybėms), vienpusis;
  * ΔPR-AUC p reikšmė – Wald testas su porinio bootstrap standartine paklaida: z = Δ̂ / SE*, p = 1 − Φ(z) (centruotas pagal H0,
    ne necentruoto bootstrap pasiskirstymo uodega);
  * 95 % PI – porinio bootstrap procentilių intervalas (numpy „linear“ kvantiliai);
  * Holm (α = 0,05) šeima – tiksliai 30 hipotezių (žr. `family()`);
  * sprendimo taisyklės C1, C2, C4, C5, C6, F ir INSUFFICIENT EVIDENCE (`decide()`).
Necentruoto bootstrap pasiskirstymo uodegos tikimybė (#{Δ* ≤ 0}) NENAUDOJAMA kaip p reikšmė (tik informacijai auditui).
"""
import math

import numpy as np
from scipy.stats import norm

COHORTS = ("2023-12-31", "2024-12-31")
SEEDS = {"2023-12-31": 20231231, "2024-12-31": 20241231}
B = 10_000
ALPHA = 0.05
PRIMARY = "xgb"
SECONDARY = ("hgb", "lgbm", "cat")
STRONGEST = "pars_logit"                     # fiksuotas iš kūrimo (V6.5b) – H1 neparenkamas
PRIMARY_BASELINE = "last_growth"
AB1_GROUPS = ["augimas", "kokybė", "sveikata", "praskiedimas", "koncentracija", "8-K", "ketvirtiniai", "sąveika", "dydis", "istorija",
              "new_v6"]
MIN_POS, MIN_NEG, MIN_AVAIL = 30, 30, 0.70  # S5
SUB_MIN_POS, SUB_MIN_NEG = 30, 5            # C4 (kaip V6.5b: ≥ 30 teig.; metų/kohortos įvertinimui ≥ 5 neig.)
PREC_MARGIN, MIN_DELTA_AUC = 0.03, 0.02     # C2, F (nekeista nuo V6.5b)
MAX_DEGENERATE_SHARE = 0.01                 # bootstrap pakartojimai be vienos klasės


# ---------------------------------------------------------------- hipotezių šeima
def family():
    """Tiksliai 30 Holm hipotezių: 2 kohortos × (C1: 2 etalonai × {ΔAUC, ΔPR-AUC} = 4 + C6: 11 AB-1 ablacijų ΔAUC = 11)."""
    H = []
    for c in COHORTS:
        for b in (STRONGEST, PRIMARY_BASELINE):
            H.append({"id": f"C1|{c}|{PRIMARY}|{b}|auc", "criterion": "C1", "cohort": c, "model": PRIMARY, "baseline": b, "metric": "auc",
                      "test": "delong"})
            H.append({"id": f"C1|{c}|{PRIMARY}|{b}|prauc", "criterion": "C1", "cohort": c, "model": PRIMARY, "baseline": b, "metric": "prauc",
                      "test": "boot_wald"})
        for g in AB1_GROUPS:
            H.append({"id": f"C6|{c}|{PRIMARY}_ab1_{g}|{STRONGEST}|auc", "criterion": "C6", "cohort": c, "model": f"{PRIMARY}_ab1_{g}",
                      "baseline": STRONGEST, "metric": "auc", "test": "delong"})
    return H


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
    v_pos = (tz[:m] - tx) / n            # teigiamų vietos reikšmės
    v_neg = 1 - (tz[m:] - ty) / m        # neigiamų vietos reikšmės
    return auc, v_pos, v_neg


def delong_paired(y, s_model, s_base):
    """Porinis DeLong testas H0: AUC_model − AUC_base ≤ 0 (vienpusis). → dict."""
    a1, p1, n1 = delong_components(y, s_model)
    a2, p2, n2 = delong_components(y, s_base)
    m, n = len(p1), len(n1)
    sx = np.cov(np.vstack([p1, p2]))
    sy = np.cov(np.vstack([n1, n2]))
    S = sx / m + sy / n
    var = S[0, 0] + S[1, 1] - 2 * S[0, 1]
    d = a1 - a2
    se = math.sqrt(max(var, 0.0))
    z = d / se if se > 0 else (math.inf if d > 0 else (-math.inf if d < 0 else 0.0))
    return {"auc_model": a1, "auc_base": a2, "delta": d, "se": se, "z": z, "p_one_sided": float(norm.sf(z)),
            "ci95_delong": [d - 1.959963984540054 * se, d + 1.959963984540054 * se]}


# ---------------------------------------------------------------- porinis įmonių bootstrap
def cluster_weights(clusters, b, seed):
    """Deterministiniai porinio klasterinio bootstrap svoriai: (b × n) generatorius. Įmonė imama su grąžinimu; visos jos eilutės kartu."""
    uc, inv = np.unique(np.asarray(clusters), return_inverse=True)
    rng = np.random.Generator(np.random.PCG64(seed))
    k = len(uc)
    for _ in range(b):
        yield np.bincount(rng.integers(0, k, k), minlength=k)[inv]


class _Sorted:
    """Balų tvarka ir lygybių grupės paskaičiuojamos vieną kartą; svertinis AUC ir PR-AUC – O(n) kiekvienam pakartojimui.
    Rezultatai sutampa su sklearn roc_auc_score / average_precision_score su sample_weight (testas)."""

    def __init__(self, s):
        s = np.asarray(s, float)
        self.order = np.argsort(-s, kind="mergesort")
        ss = s[self.order]
        self.starts = np.r_[0, np.flatnonzero(ss[1:] != ss[:-1]) + 1]

    def metrics(self, y, w):
        wp = (w * y)[self.order].astype(float)
        wn = (w * (1 - y))[self.order].astype(float)
        Pg, Ng = np.add.reduceat(wp, self.starts), np.add.reduceat(wn, self.starts)
        P, N = Pg.sum(), Ng.sum()
        cn = np.cumsum(Ng)
        auc = float((Pg * (N - cn) + 0.5 * Pg * Ng).sum() / (P * N))
        ctp, cfp = np.cumsum(Pg), np.cumsum(Ng)
        den = ctp + cfp
        prec = np.divide(ctp, den, out=np.zeros_like(ctp), where=den > 0)
        ap = float((Pg / P * prec).sum())
        return auc, ap


def weighted_auc_ap(y, s, w=None):
    y = np.asarray(y).astype(int)
    w = np.ones(len(y)) if w is None else np.asarray(w, float)
    return _Sorted(s).metrics(y, w)


def paired_bootstrap(y, scores, clusters, pairs, b=B, seed=0, metrics=("auc", "prauc")):
    """pairs: [(modelis, etalonas)]. Tie patys pakartojimai (tie patys įmonių svoriai) visiems balams ir poroms – poros išsaugomos.
    → ({(m, e, metrika): masyvas Δ*}, pakartojimų be vienos klasės skaičius)."""
    y = np.asarray(y).astype(int)
    need = sorted({k for p in pairs for k in p})
    srt = {k: _Sorted(scores[k]) for k in need}
    out = {(a, e, mt): [] for a, e in pairs for mt in metrics}
    degenerate = 0
    for w in cluster_weights(clusters, b, seed):
        pos = (w * y).sum()
        if pos == 0 or pos == w.sum():
            degenerate += 1
            continue
        val = {}
        for k in need:
            val[(k, "auc")], val[(k, "prauc")] = srt[k].metrics(y, w)
        for a, e in pairs:
            for mt in metrics:
                out[(a, e, mt)].append(val[(a, mt)] - val[(e, mt)])
    return {k: np.asarray(v) for k, v in out.items()}, degenerate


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
    """R – iš anksto apibrėžta struktūra (žr. testus): R['cohorts'][c] su gates, counts, metrics, tests (hipotezės ID → delta, ci95, p),
    subgroups, bounds. Grąžina etiketę ir kiekvieno kriterijaus rezultatą kiekvienai kohortai. Holm taikomas visoms 30 hipotezių kartu."""
    fam = family()
    ids = [h["id"] for h in fam]
    tests = {}
    for c in COHORTS:
        tests.update(R["cohorts"][c]["tests"])
    missing = [i for i in ids if i not in tests]
    adj = holm([tests[i]["p"] for i in ids]) if not missing else None
    padj = dict(zip(ids, adj)) if adj is not None else {}
    out = {"holm_m": len(ids), "missing_hypotheses": missing, "p_holm": padj, "cohorts": {}}
    insufficient = bool(missing)
    reasons = ["trūksta hipotezių"] if missing else []
    all_pass = not missing
    for c in COHORTS:
        r = R["cohorts"][c]
        g = r["gates"]
        ok_gates = all(g.get(k) for k in ("repro_ok", "pit_ok", "models_frozen_before_materialization", "cik_unique", "bootstrap_ok"))
        n_ok = r["counts"]["pos"] >= MIN_POS and r["counts"]["neg"] >= MIN_NEG and r["counts"]["availability"] >= MIN_AVAIL
        bnd = r["bounds"]
        concl = {s: bool(bnd[s]["ci95"][0] > 0) for s in ("base", "L", "U")}
        signs = {np.sign(bnd[s]["delta"]) for s in ("base", "L", "U")}
        c5 = len(set(concl.values())) == 1 and len(signs) == 1
        if not (ok_gates and n_ok and c5):
            insufficient = True
            reasons.append(f"{c}: vartai={ok_gates}, imtis={n_ok}, ribos stabilios={c5}")
        rej = lambda i: bool(padj.get(i, 1.0) <= ALPHA and tests[i]["ci95"][0] > 0)
        c1 = all(rej(f"C1|{c}|{PRIMARY}|{b}|{mt}") for b in (STRONGEST, PRIMARY_BASELINE) for mt in ("auc", "prauc")) if not missing else False
        mm, bm = r["metrics"][PRIMARY], r["metrics"][STRONGEST]
        c2 = mm["p10"] >= bm["p10"] + PREC_MARGIN and mm["p25"] >= bm["p25"] + PREC_MARGIN
        worse = [s["name"] for s in r["subgroups"] if s["pos"] >= SUB_MIN_POS and s["neg"] >= SUB_MIN_NEG and s["ci95"][1] < 0]
        c4 = not worse
        c6 = all(rej(f"C6|{c}|{PRIMARY}_ab1_{g}|{STRONGEST}|auc") for g in AB1_GROUPS) if not missing else False
        f = tests.get(f"C1|{c}|{PRIMARY}|{STRONGEST}|auc", {}).get("delta", -1) >= MIN_DELTA_AUC
        crit = {"C1": c1, "C2": c2, "C4": c4, "C5": c5, "C6": c6, "F": f}
        out["cohorts"][c] = {"criteria": crit, "subgroups_significantly_worse": worse, "gates_ok": ok_gates, "sample_ok": n_ok}
        all_pass &= all(crit.values())
    if insufficient:
        label = "INSUFFICIENT EVIDENCE"
    elif all_pass:
        label = "ACCEPTED (ribota išorinė laiko validacija)"
    else:
        label = "NOT PROVEN"
    out["label"], out["reasons"] = label, reasons
    return out
