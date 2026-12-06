"""V6.2 profiliavimo funkcijos (be mokymo, be tikslų): aprėptis, PSI ir struktūriniai lūžiai, Spearman klasteriai,
vienmačiai atrankos zondai, iš anksto užregistruotos požymių rinkinio užšaldymo taisyklės.

Visos ribos – konstantos šiame faile; jos užfiksuotos commit'u PRIEŠ V6.2 paleidimą ir pagal rezultatus nekeičiamos.
"""
import hashlib
import json

import numpy as np
import pandas as pd
from scipy.stats import rankdata

# ---------------------------------------------------------------- iš anksto užregistruotos ribos (V6.2)
PSI_BINS = 10
PSI_MODERATE, PSI_MAJOR = 0.10, 0.25
COVERAGE_JUMP_PP = 20.0            # aprėpties šuolis tarp gretimų metų (p. p.) → nestabili aprėptis
POST_BREAK_PRE_COVERAGE = 0.10     # aprėptis iki šuolio < 10 % → požymis egzistuoja tik po lūžio
RHO_CLUSTER = 0.90                 # |Spearman ρ| > 0,9 → tas pats klasteris
RHO_DUPLICATE = 0.99               # |ρ| > 0,99 → dublikatas (ne atstovas pašalinamas iš visų rinkinių)
MIN_PAIRS = 500                    # mažiausiai bendrų stebėjimų koreliacijai
PROBE_FLAG = 0.65                  # vienmatis atrankos zondas (kryptis nesvarbi) > 0,65 → atrankos rizika
MIN_COVERAGE = 0.10                # kūrimo aprėptis < 10 % → nepakankama istorija (pašalinama)
LOGIT_COVERAGE = 0.60              # logit / parsimoniniams – tik ≥ 60 % aprėptis
PROBE_MIN_CLASS = 10
KNOWN_BREAKS = {2018: "ASC 606 (pajamų pripažinimas)", 2019: "ASC 842 (nuoma)", 2020: "COVID-19 šokas"}


def auc(y, s):
    y = np.asarray(y, dtype=float)
    s = np.asarray(s, dtype=float)
    n1 = y.sum()
    n0 = len(y) - n1
    if n1 < 1 or n0 < 1:
        return None
    r = rankdata(s)
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def r4(x):
    return None if x is None or (isinstance(x, float) and x != x) else round(float(x), 4)


# ---------------------------------------------------------------- aprėptis
def coverage(frame, feats):
    n = len(frame)
    return {f: (r4(frame[f].notna().mean()) if n and f in frame else None) for f in feats}


def coverage_by(frame, feats, col):
    return {str(k): {"n": int(len(g)), "coverage": coverage(g, feats)} for k, g in frame.groupby(col, dropna=False)}


# ---------------------------------------------------------------- PSI
def psi(ref, cur, bins=PSI_BINS, eps=1e-4):
    """PSI su kvantiliniais intervalais iš ref (be trūkstamų) ir atskiru „trūksta“ intervalu.
    → (psi_su_trūkumu, psi_tik_reikšmių) arba (None, None), jei per mažai duomenų."""
    ref = pd.to_numeric(pd.Series(ref), errors="coerce")
    cur = pd.to_numeric(pd.Series(cur), errors="coerce")
    rv, cv = ref.dropna(), cur.dropna()
    if len(ref) < 50 or len(cur) < 50:
        return None, None
    if len(rv) >= 50 and rv.nunique() > 1:
        qs = np.unique(np.quantile(rv, np.linspace(0, 1, bins + 1)[1:-1]))
        def hist(v):
            idx = np.searchsorted(qs, v.values, side="right")
            return np.bincount(idx, minlength=len(qs) + 1).astype(float)
        hr, hc = hist(rv), hist(cv)
    else:
        hr, hc = np.array([float(len(rv))]), np.array([float(len(cv))])
    full_r = np.append(hr, ref.isna().sum()) / len(ref)
    full_c = np.append(hc, cur.isna().sum()) / len(cur)
    p_full = float(np.sum((full_c - full_r) * np.log((full_c + eps) / (full_r + eps))))
    p_val = None
    if len(rv) >= 50 and len(cv) >= 50:
        a, b = hr / hr.sum(), hc / hc.sum()
        p_val = float(np.sum((b - a) * np.log((b + eps) / (a + eps))))
    return p_full, p_val


def psi_profile(frame, feats, year_col="year", ref_years=(2012, 2013, 2014)):
    out = {}
    years = sorted(frame[year_col].unique())
    by = {y: g for y, g in frame.groupby(year_col)}
    ref = frame[frame[year_col].isin(ref_years)]
    for f in feats:
        adj, base, cov = {}, {}, {}
        for y in years:
            cov[int(y)] = r4(by[y][f].notna().mean())
        for a, b in zip(years[:-1], years[1:]):
            pf, pv = psi(by[a][f], by[b][f])
            adj[int(b)] = {"psi": r4(pf), "psi_values": r4(pv)}
        for y in years:
            if y in ref_years:
                continue
            pf, pv = psi(ref[f], by[y][f])
            base[int(y)] = {"psi": r4(pf), "psi_values": r4(pv)}
        vals = [(y, v["psi"]) for y, v in adj.items() if v["psi"] is not None]
        vv = [(y, v["psi_values"]) for y, v in adj.items() if v["psi_values"] is not None]
        mx = max(vals, key=lambda x: x[1]) if vals else (None, None)
        mxv = max(vv, key=lambda x: x[1]) if vv else (None, None)
        cov_y = [(int(y), cov[int(y)]) for y in years]
        jumps = [(b, round(((cb or 0) - (ca or 0)) * 100, 1)) for (a, ca), (b, cb) in zip(cov_y[:-1], cov_y[1:])
                 if abs(((cb or 0) - (ca or 0)) * 100) >= COVERAGE_JUMP_PP]
        first_jump = jumps[0][0] if jumps else None
        pre = [c for y, c in cov_y if first_jump and y < first_jump]
        out[f] = {"adjacent": adj, "vs_2012_2014": base, "coverage_by_year": cov,
                  "max_adjacent_psi": r4(mx[1]), "max_adjacent_year": mx[0],
                  "max_adjacent_psi_values": r4(mxv[1]), "max_adjacent_values_year": mxv[0],
                  "coverage_jumps_pp": jumps,
                  "post_break_only": bool(first_jump is not None and pre and max(c or 0 for c in pre) < POST_BREAK_PRE_COVERAGE),
                  "drift": "major" if (mx[1] or 0) > PSI_MAJOR else "moderate" if (mx[1] or 0) > PSI_MODERATE else "stable",
                  "known_break_years_hit": [KNOWN_BREAKS[y] for y in {mx[0], mxv[0], first_jump} if y in KNOWN_BREAKS]}
    return out


# ---------------------------------------------------------------- Spearman klasteriai
def spearman_clusters(frame, feats, order, cov, thr=RHO_CLUSTER, dup=RHO_DUPLICATE, min_pairs=MIN_PAIRS):
    """Poros su |ρ| > thr (porinis pilnas stebėjimų rinkinys ≥ min_pairs) → jungiosios komponentės (vieno ryšio).
    Atstovas – didžiausia aprėptis; lygybės atveju – ankstesnis registre (order)."""
    X = frame[feats].apply(pd.to_numeric, errors="coerce")
    keep = [f for f in feats if X[f].notna().sum() >= min_pairs and X[f].nunique() > 1]
    C = X[keep].corr(method="spearman", min_periods=min_pairs)
    pairs = []
    for i, a in enumerate(keep):
        for b in keep[i + 1:]:
            r = C.loc[a, b]
            if r == r and abs(r) > thr:
                pairs.append((a, b, round(float(r), 4)))
    parent = {f: f for f in keep}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b, _ in pairs:
        parent[find(a)] = find(b)
    comp = {}
    for f in keep:
        comp.setdefault(find(f), []).append(f)
    clusters = []
    rank = {f: i for i, f in enumerate(order)}
    for members in comp.values():
        if len(members) < 2:
            continue
        rep = sorted(members, key=lambda f: (-(cov.get(f) or 0), rank.get(f, 10 ** 6)))[0]
        dups = sorted({m for a, b, r in pairs if abs(r) > dup for m in (a, b) if m != rep and rep in (a, b)})
        clusters.append({"representative": rep, "members": sorted(members, key=lambda f: rank.get(f, 10 ** 6)),
                         "duplicates_of_representative": dups,
                         "pairs": [p for p in pairs if p[0] in members]})
    return {"pairs_above_threshold": pairs, "clusters": sorted(clusters, key=lambda c: c["representative"]),
            "not_tested_too_few_obs": sorted(set(feats) - set(keep))}


# ---------------------------------------------------------------- vienmačiai atrankos zondai
def within_year_auc(frame, y_col, s, year_col="year", min_class=PROBE_MIN_CLASS):
    """Metų viduje AUC, svertinis pagal n. → (kryptis nesvarbi: vid. max(AUC, 1 − AUC) kiekvienais metais; ženklinis vid. AUC).
    Pirmasis – konservatyvus (žymi ir požymius, kurių ryšys su atranka keičia kryptį tarp metų)."""
    num = num_s = den = 0.0
    for _, g in frame.groupby(year_col):
        sc = pd.to_numeric(g[s], errors="coerce")
        m = sc.notna()
        y = g.loc[m, y_col].astype(float)
        if y.sum() < min_class or (len(y) - y.sum()) < min_class:
            continue
        a = auc(y.values, sc[m].values)
        if a is None:
            continue
        num += max(a, 1 - a) * len(y)
        num_s += a * len(y)
        den += len(y)
    if not den:
        return None, None
    return r4(num / den), r4(num_s / den)


def selection_probes(frame, feats, labels):
    """labels: {pavadinimas: (stulpelis, eilučių kaukė)}. Kiekvienam požymiui – reikšmės ir trūkumo indikatoriaus zondai."""
    out = {}
    for f in feats:
        rec = {}
        for name, (col, mask) in labels.items():
            g = frame[mask]
            if f not in g or g[f].notna().sum() < 2 * PROBE_MIN_CLASS:
                rec[name] = {"value": None, "missing": None}
                continue
            v, v_raw = within_year_auc(g[["year", col, f]], col, f)
            mi = pd.DataFrame({"year": g["year"], col: g[col], "_m": g[f].isna().astype(float)})
            m, m_raw = within_year_auc(mi, col, "_m") if 0 < mi._m.mean() < 1 else (None, None)
            rec[name] = {"value": v, "value_signed": v_raw, "missing": m, "missing_signed": m_raw,
                         "missing_rate_pos": r4(g.loc[g[col] == 1, f].isna().mean()), "missing_rate_neg": r4(g.loc[g[col] == 0, f].isna().mean())}
        flags = [f"{n}:{k}" for n, r in rec.items() for k in ("value", "missing") if (r.get(k) or 0) > PROBE_FLAG]
        out[f] = {"probes": rec, "flags": flags}
    return out


# ---------------------------------------------------------------- užšaldymo taisyklės (iš anksto užregistruotos)
RULES = [
    ("E1", "PIT testas nepavyko (bet koks skirtumas) → pašalinama"),
    ("E2", "Formulė nesutampa su DM varikliu (bendros formulės) → pašalinama"),
    ("E3", "Ankstesni sprendimai: acq_int (V4 pildė 0), V5 nenaudoti 8-K požymiai (ne EVENT_MODEL), 13F, Financial Survival išvestys, "
           "tikslai → pašalinama"),
    ("E4", f"Kūrimo (2012–2021) aprėptis < {int(MIN_COVERAGE * 100)} % → pašalinama (nepakankama istorija)"),
    ("E5", f"Požymis egzistuoja tik po struktūrinio lūžio (aprėptis iki šuolio < {int(POST_BREAK_PRE_COVERAGE * 100)} %) → pašalinama"),
    ("E6", "Šaltinis patvirtintas tik profiliavimui (Form 4, FRED) → profiling_only, ne modelio požymis be atskiro patvirtinimo"),
    ("E7", f"Dublikatas (|ρ| > {RHO_DUPLICATE}) ne atstovas → pašalinama"),
    ("R1", f"Aprėptis < {int(LOGIT_COVERAGE * 100)} % → ne logit / parsimoniniams (medžiams – su trūkumo indikatoriumi)"),
    ("R2", f"Klasterio (|ρ| > {RHO_CLUSTER}) ne atstovas → ne logit / parsimoniniams"),
    ("R3", f"Aprėpties šuolis ≥ {COVERAGE_JUMP_PP:.0f} p. p. tarp gretimų metų → ne logit; žymima „nestabili aprėptis“"),
    ("F1", f"Vienmatis atrankos zondas (kainų buvimas arba listingas šiandien, metų viduje) > {PROBE_FLAG} → žymima „atrankos rizika“; "
           "jei viršija trūkumo indikatorius – indikatorius neleidžiamas"),
    ("F2", f"Didžiausias gretimų metų PSI > {PSI_MAJOR} → žymima „dreifas“ (informacija; neišmetama)"),
    ("S1", "Rinkos požymiai – tik `all_v6` rinkiniuose (C šeima), niekada `fund_v6` (A, B šeimos)"),
]


def freeze(registry, pit_fail, dm_fail, cov_dev, psi_prof, clusters, probes):
    """→ (statusai {požymis: {...}}, rinkiniai). Taisyklės – RULES; tvarka fiksuota."""
    rep_of, dup = {}, set()
    for c in clusters["clusters"]:
        for m in c["members"]:
            if m != c["representative"]:
                rep_of[m] = c["representative"]
        dup |= set(c["duplicates_of_representative"])
    st = {}
    for f, r in registry.items():
        reasons, flags = [], []
        status = "candidate"
        cov = cov_dev.get(f)
        p = psi_prof.get(f) or {}
        if f in pit_fail:
            reasons.append("E1")
        if f in dm_fail:
            reasons.append("E2")
        if r.get("prior_exclusion"):
            reasons.append("E3")
        if r.get("cross_sectional_constant"):
            pass
        elif cov is None or cov < MIN_COVERAGE:
            reasons.append("E4")
        if p.get("post_break_only"):
            reasons.append("E5")
        if f in dup:
            reasons.append("E7")
        if reasons:
            status = "excluded"
        elif r.get("source_status") == "profiling_only":
            status, reasons = "profiling_only", ["E6"]
        logit = status == "candidate"
        if status == "candidate":
            if not r.get("cross_sectional_constant") and (cov or 0) < LOGIT_COVERAGE:
                logit = False
                flags.append("R1")
            if f in rep_of:
                logit = False
                flags.append("R2")
            if p.get("coverage_jumps_pp"):
                logit = False
                flags.append("R3")
        pr = (probes.get(f) or {}).get("flags") or []
        if pr:
            flags.append("F1")
        if p.get("drift") == "major":
            flags.append("F2")
        st[f] = {"status": status, "rules": reasons, "flags": flags, "logit_eligible": bool(logit),
                 "missing_indicator_allowed": not any(x.endswith(":missing") for x in pr),
                 "cluster_representative": rep_of.get(f), "probe_flags": pr}
    sets = {}
    for fam, kinds in (("fund_v6", ("fund", "event", "quarterly")), ("all_v6", ("fund", "event", "quarterly", "market"))):
        tree = [f for f, r in registry.items() if st[f]["status"] == "candidate" and r["kind"] in kinds]
        sets[f"{fam}_tree"] = tree
        sets[f"{fam}_logit"] = [f for f in tree if st[f]["logit_eligible"]]
    sets["profiling_only"] = [f for f in registry if st[f]["status"] == "profiling_only"]
    sets["excluded"] = {f: st[f]["rules"] for f in registry if st[f]["status"] == "excluded"}
    return st, sets


def canonical_sha(obj):
    b = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(b).hexdigest()
