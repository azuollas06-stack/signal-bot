"""C4 vertinimo adapteris (G1a; savininko sprendimai U1–U13, 2026-12-11). VERTINIMO KODAS – vykdomas tik G6 etape.

Užšaldytas `v6/experiments_v65b.py` NEKEIČIAMAS. Adapteris:
  * AB-5 aprėptis (U5) – iš C4 rinkinio pagrindinės semantikos (`pit_clean_v3`), visos kūrimo eilutės, ta pati V6.2 funkcija
    (`v6.profile.coverage`: ne NaN dalis, 4 ženklai); slenkstis – užšaldytas V6.5b (`coverage ≥ 0,40` – įtraukiama). Be etikečių;
  * registruota Holm hipotezių inventorius (U2) – sudaromas PRIEŠ vykdymą pagal registraciją: algoritmai × variantai (`main`,
    `fund_v5` – E2 algoritmams) × visi etalonai × {AUC, PR-AUC} + visos registruotos ablacijos (AUC prieš stipriausią). Variantų
    no-op ir „netaikoma“ taisyklės – tos pačios kaip `run_job` (AB-2 – netaikoma, U12). m = max(inventoriaus dydis, 196);
  * Holm su m: suskaičiuotos hipotezės sutapatinamos su inventoriumi pagal ID. Neregistruota ar dubliuota apskaičiuota hipotezė →
    klaida (sustojama). Registruota, bet neapskaičiuota → `not_evaluable` (įskaičiuojama į m, niekada neatmetama). p reikšmės
    neišgalvojamos: papildomos iki 196 vietos tik didina daugiklį (lygu pridėtoms p = 1, kurios niekada neatmetamos);
  * C2 (S8, U1): A – P@10 % IR P@25 ≥ stipriausias (pagal tą K) + 3 p. p.; B – tik P@10 %, P@25 – informacija.
    Riba „≥“ tikrinama su 1e-9 tolerancija (V6.5b `a >= b + 0.03` slankiojo kablelio paklaida ties tikslia riba);
  * C1 ir C6 perskaičiuojami su nauja Holm korekcija; C3, C4, C5, F – nekeičiami (V6.5b reikšmės);
  * U4: jautrumo analizės – tiriamosios; jei ΔAUC ženklas keičiasi – žyma „sensitive“.
"""
import argparse
import copy
import hashlib
import json
import os

import numpy as np

from v6 import experiments_v65b as X

from . import build as B

ADAPTER_VERSION = "c4_eval_v1"
HOLM_M_FLOOR = 196                       # U2: V6.5b šeimos dydis kiekvienam tikslui
PREC_TOL = 1e-9
AB5_MIN = 0.40                           # V6.5b `variants`: coverage_dev ≥ 0,40 – įtraukiama
STRONGEST = "@strongest_auc"             # ablacijų etalonas – stipriausias pagal AUC (nustatomas vertinant, U8)
TARGETS = {"hg_biz_g12_v1": "A", "qv_q12_v1": "B"}
BASELINES = {"A": ["last_growth", "accel", "size", "pars_logit", "random"],
             "B": ["quality_rule", "fcf_margin_rule", "piotroski", "pars_logit", "random"]}
METRICS = ("auc", "prauc")
C2_BINDING = {"hg_biz_g12_v1": ("p10", "p25"), "qv_q12_v1": ("p10",)}          # U1 / S8
C2_INFORMATIONAL = {"hg_biz_g12_v1": (), "qv_q12_v1": ("p25",)}
NOT_APPLICABLE = {"ab2_all": "U12: AB-2 reikalauja Yahoo rinkos požymių – C4 draudžiami"}
TEST = "vienpusis porinis t testas per testo metus (df = metai − 1), `experiments_v65b.compare`; PI – metų blokinis bootstrap 2 000"


# ---------------------------------------------------------------- AB-5 aprėptis (U5)
def coverage(df, feats):
    """V6.2 apibrėžimas (`v6.profile.coverage`): ne NaN dalis visose eilutėse, 4 ženklai."""
    from v6 import profile as P
    return P.coverage(df, feats)


def c4_meta(cov, meta=None):
    """V6.5b `feature_meta()` kopija, kurioje `coverage_dev` – C4 aprėptis (U5). Kiti laukai nekeičiami."""
    meta = copy.deepcopy(meta or X.feature_meta())
    for f, r in meta["reg"].items():
        r["coverage_dev_v62"] = r.get("coverage_dev")
        r["coverage_dev"] = cov.get(f)
    meta["coverage_source"] = f"C4 {B.FEATURE_VERSION} (pagrindinė semantika), visos kūrimo eilutės"
    return meta


def ab5_report(cov, meta=None):
    """Deterministinė AB-5 įtraukimo / pašalinimo ataskaita pagal požymį, rinkinį ir tikslą (be etikečių)."""
    meta = meta or X.feature_meta()
    rows = []
    for f in sorted(set(meta["tree"]) | set(meta["logit"])):
        c = cov.get(f)
        r62 = meta["reg"][f]
        rows.append({"feature": f, "coverage": c, "coverage_v62": r62["coverage_dev_v62"] if "coverage_dev_v62" in r62 else r62.get("coverage_dev"),
                     "in_tree": f in meta["tree"], "in_logit": f in meta["logit"],
                     "ab5": "included" if c is not None and c >= AB5_MIN else "excluded"})
    by_target = {}
    for tid, fam in TARGETS.items():
        by_target[tid] = {}
        for key in ("tree", "logit"):
            base = meta[key]
            exc = sorted(f for f in base if not (cov.get(f) is not None and cov[f] >= AB5_MIN))
            by_target[tid][key] = {"base": len(base), "excluded": exc, "n_excluded": len(exc), "n_included": len(base) - len(exc),
                                   "noop": not exc}
    rep = {"threshold": AB5_MIN, "rule": "coverage ≥ 0,40 – įtraukiama; < 0,40 arba nėra – pašalinama (AB-5)",
           "coverage_source": meta.get("coverage_source", "nenurodyta"), "features": rows, "by_target": by_target}
    rep["sha256"] = hashlib.sha256(json.dumps(rep, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return rep


# ---------------------------------------------------------------- registruotas Holm inventorius (U2)
def available_columns(meta):
    """Stulpeliai, kuriuos C4 `prepare()` pateiks: C4 registro modelio požymiai + jų `__sn` (AB-4) – be Yahoo rinkos požymių."""
    reg = json.load(open(os.path.join(os.path.dirname(__file__), "feature_registry.json")))
    c4 = set(reg["features"])
    prep = sorted((set(meta["tree"]) | set(meta["all_tree"]) | set(meta["fund_v5_tree"])) & c4)
    return c4 | {f + "__sn" for f in prep if f != "log_public_float"}


def variant_status(meta, fam, algo, avail, tid=None):
    """{variantas: (būsena, požymių sk., priežastis)} – tos pačios taisyklės kaip `run_job`: statinis no-op (požymiai ir parinktys =
    main), trūkstami stulpeliai ir `drop_train_years` no-op – jei nė vienuose testo metuose Y mokymo kohortose (≤ Y − E) nėra
    išmetamų metų (`run_job` tada praleidžia visus metus ir hipotezė neatsiranda)."""
    from v6 import validation_v64 as V
    var = X.variants(meta, fam, algo)
    E = V.embargo_years(tid) if tid else None
    base = var["main"][0]
    out = {}
    for name, (feats, opts) in var.items():
        if name == "main":
            continue
        miss = [f for f in feats if f not in avail]
        noop = not opts.get("no_missing") and not opts.get("drop_train_years") and list(feats) == list(base)
        if name in NOT_APPLICABLE:
            out[name] = ("not_applicable", len(feats), NOT_APPLICABLE[name])
        elif miss:
            out[name] = ("missing_columns", len(feats), f"{len(miss)} stulpelių nėra: {miss[:5]}")
        elif noop:
            out[name] = ("noop", len(feats), "požymiai ir parinktys = main")
        elif opts.get("drop_train_years") and E is not None and min(opts["drop_train_years"]) > max(X.TEST_YEARS) - E:
            out[name] = ("noop", len(feats), f"išmetami metai {sorted(opts['drop_train_years'])} niekada nepatenka į mokymą (E = {E})")
        else:
            out[name] = ("active", len(feats), "")
    return out


def inventory(tid, meta, avail=None):
    """Registruota hipotezių šeima tikslui (deterministinė tvarka) + neįtraukti variantai su priežastimis."""
    fam = TARGETS[tid]
    avail = available_columns(meta) if avail is None else avail
    H, excluded = [], []

    def add(algo, var, b, m, role):
        H.append({"id": f"{algo}|{var}|{b}|{m}", "target": tid, "family": fam, "algorithm": algo, "feature_variant": var,
                  "baseline": b, "metric": m, "test": TEST, "role": role})

    for algo in X.ALGOS:
        for var in ["main"] + (["fund_v5"] if algo in X.E2_ALGOS else []):
            if var == "fund_v5":
                fs = meta["fund_v5_logit" if algo == "logit" else "fund_v5_tree"]
                if any(f not in avail for f in fs):
                    excluded.append({"algorithm": algo, "variant": var, "status": "missing_columns"})
                    continue
            for b in BASELINES[fam]:
                for m in METRICS:
                    add(algo, var, b, m, "C1" if var == "main" else "family")
        for name, (st, nf, why) in variant_status(meta, fam, algo, avail, tid).items():
            if st == "active":
                add(algo, name, STRONGEST, "auc", "C6" if name.startswith("ab1_") else "family")
            else:
                excluded.append({"algorithm": algo, "variant": name, "status": st, "reason": why})
    ids = [h["id"] for h in H]
    assert len(ids) == len(set(ids)), "dubliuotos hipotezės inventoriuje"
    return {"target": tid, "family": fam, "n": len(H), "m_used": max(len(H), HOLM_M_FLOOR), "m_floor": HOLM_M_FLOOR,
            "hypotheses": H, "excluded_variants": excluded,
            "rule": "algoritmai × {main, fund_v5 (E2)} × visi etalonai × {AUC, PR-AUC} + aktyvios ablacijos (AUC prieš stipriausią)"}


def holm_m(ps, m):
    """Holm su šeimos dydžiu m ≥ len(ps): daugiklis (m − i) i-ajai mažiausiai p. Lygu Holm su papildomomis p = 1 hipotezėmis."""
    ps = np.asarray(ps, float)
    if m < len(ps):
        raise ValueError("m negali būti mažesnis už apskaičiuotų hipotezių skaičių")
    o = np.argsort(ps, kind="stable")
    adj = np.empty(len(ps))
    run = 0.0
    for i, j in enumerate(o):
        run = max(run, min(1.0, (m - i) * ps[j]))
        adj[j] = run
    return adj


def bh_m(ps, m):
    ps = np.asarray(ps, float)
    n = len(ps)
    o = np.argsort(ps, kind="stable")
    adj = np.empty(n)
    run = 1.0
    for i in range(n - 1, -1, -1):
        j = o[i]
        run = min(run, ps[j] * m / (i + 1))
        adj[j] = run
    return adj


def canonical_id(h):
    v = h["variant"]
    return f"{h['algo']}|{v}|{STRONGEST}|auc" if v.startswith("ab") else h["id"]


def holm_apply(H, inv, strongest_auc):
    """Apskaičiuotos hipotezės (V6.5b `out["hypotheses"]`) ↔ registruotas inventorius. → (H su C4 Holm, ataskaita)."""
    reg = {h["id"]: h for h in inv["hypotheses"]}
    seen, rows = set(), []
    for h in H:
        if h["variant"].startswith("ab") and h["baseline"] != strongest_auc:
            raise RuntimeError(f"ablacija prieš ne stipriausią etaloną: {h['id']}")
        cid = canonical_id(h)
        if cid in seen:
            raise RuntimeError(f"dubliuota apskaičiuota hipotezė: {cid}")
        if cid not in reg:
            raise RuntimeError(f"neregistruota apskaičiuota hipotezė: {cid}")
        seen.add(cid)
        rows.append((cid, h))
    m = inv["m_used"]
    assert m >= len(reg) >= len(rows)
    ps = [h["p_one_sided"] for _, h in rows]
    adj, q = (holm_m(ps, m), bh_m(ps, m)) if rows else ([], [])
    out = []
    for (cid, h), a, b in zip(rows, adj, q):
        out.append({**h, "c4_id": cid, "p_holm_v65b": h.get("p_holm"), "p_holm": float(a), "p_bh": float(b),
                    "holm_reject": bool(a <= X.ALPHA_HOLM), "bh_reject": bool(b <= X.Q_BH)})
    missing = sorted(set(reg) - seen)
    rep = {"n_registered": len(reg), "n_evaluated": len(rows), "not_evaluable": missing, "m_used": m, "m_floor": HOLM_M_FLOOR,
           "alpha": X.ALPHA_HOLM, "complete": not missing}
    return out, rep


# ---------------------------------------------------------------- C2 (S8) ir kriterijų perskaičiavimas
def c2_eval(tid, detail):
    """`detail` = V6.5b C2 detalė {K: {model, strongest, baseline, ...}}. → C4 C2 pagal U1 / S8."""
    out = {}
    for k in ("p10", "p25"):
        d = dict(detail.get(k, {}))
        a, b = d.get("model"), d.get("baseline")
        ok = a is not None and b is not None and (a - b) >= X.PREC_MARGIN - PREC_TOL
        d["ok"] = bool(ok)
        d["role"] = "binding" if k in C2_BINDING[tid] else "informational"
        out[k] = d
    return {"detail": out, "binding": list(C2_BINDING[tid]), "informational": list(C2_INFORMATIONAL[tid]),
            "passed": all(out[k]["ok"] for k in C2_BINDING[tid])}


def reevaluate(out, tid, inv):
    """V6.5b `aggregate_target` rezultatas → C4 vertinimas: Holm su inventoriumi, C2 pagal S8, C1 / C6 iš naujo, išvada."""
    strongest = out["strongest_baseline"]
    H, hrep = holm_apply(out.get("hypotheses", []), inv, strongest["auc"])
    Hd = {h["id"]: h for h in H}
    for algo, a in out["algorithms"].items():
        if "acceptance" not in a:
            continue
        C = a["acceptance"]["criteria"]
        for k, v in C["C1_ranking"]["detail"].items():
            m = k.split("_")[0]
            h = Hd.get(f"{algo}|main|{v['baseline']}|{m}")
            v.update({"p_holm": h and h["p_holm"], "ok": bool(h and h["ci95"][0] > 0 and h["holm_reject"])})
        C["C1_ranking"]["passed"] = all(v["ok"] for v in C["C1_ranking"]["detail"].values())
        for g, v in C["C6_ablation"]["ab1"].items():
            h = Hd.get(f"{algo}|ab1_{g}|{strongest['auc']}|auc")
            if h is not None:
                v.update({"p_holm": h["p_holm"], "ok": bool(h["ci95"][0] > 0 and h["holm_reject"])})
        for var, v in C["C6_ablation"]["other"].items():
            h = Hd.get(f"{algo}|{var}|{strongest['auc']}|auc")
            if h is not None:
                v["p_holm"] = h["p_holm"]
        ab = C["C6_ablation"]["ab1"]
        C["C6_ablation"]["passed"] = all(v["ok"] for v in ab.values()) and any("delta" in v for v in ab.values())
        C["C2_precision"] = c2_eval(tid, C["C2_precision"]["detail"])
        a["acceptance"]["passed"] = all(v["passed"] for v in C.values())
    passed = [k for k, v in out["algorithms"].items() if v.get("acceptance", {}).get("passed")]
    if not out.get("sample_sufficient"):
        label = "INSUFFICIENT EVIDENCE"
    elif passed:
        label = "ADVANTAGE SHOWN ON DEVELOPMENT DATA (tiriamasis; ne naudojimui; H1 neatidarytas)"
    else:
        label = "PREDICTIVE VALUE NOT PROVEN"
    out["verdict"] = {**out.get("verdict", {}), "label": label, "algorithms_passing_all": passed}
    out["hypotheses"] = H
    out["holm_family_size"] = hrep["m_used"]
    out["c4_eval"] = {"adapter": ADAPTER_VERSION, "feature_version": B.FEATURE_VERSION, "holm": hrep,
                      "c2_rule": {"binding": list(C2_BINDING[tid]), "informational": list(C2_INFORMATIONAL[tid])}}
    return out


def sensitivity_flag(main_delta, sens):
    """U4: {analizė: ΔAUC}. Ženklas (−, 0, +) pasikeitė bent vienoje → „sensitive“. Išvada nekeičiama (tiriamoji)."""
    s0 = np.sign(main_delta) if main_delta is not None else None
    changed = sorted(k for k, v in sens.items() if v is not None and s0 is not None and np.sign(v) != s0)
    return {"label": "sensitive" if changed else "robust", "changed": changed, "exploratory": True}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["inventory", "ab5"])
    ap.add_argument("--coverage", required=True, help="JSON {požymis: aprėptis} (iš C4 rinkinio arba PIT patikros)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    cov = json.load(open(a.coverage))
    meta = c4_meta(cov)
    os.makedirs(a.out, exist_ok=True)
    if a.cmd == "ab5":
        json.dump(ab5_report(cov, meta), open(os.path.join(a.out, "ab5_coverage_report.json"), "w"), indent=1, ensure_ascii=False, sort_keys=True)
    else:
        inv = {tid: inventory(tid, meta) for tid in TARGETS}
        json.dump(inv, open(os.path.join(a.out, "holm_inventory.json"), "w"), indent=1, ensure_ascii=False, sort_keys=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
