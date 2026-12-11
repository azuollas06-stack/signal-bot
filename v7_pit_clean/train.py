"""C4 mokymo adapteris (ETAPO 5 KODAS – vykdomas tik gavus atskirą savininko leidimą; prognozės – taip pat).

Principas: užšaldytas V6.5b eksperimentų kodas (`v6/experiments_v65b.py`) NEKEIČIAMAS. Adapteris:
  * vietoj V6.2 požymių paduoda `pit_clean_v2` rinkinį (tos pačios V6.2 eilutės – S6; etiketės V6.3 ir būsenos V6.4 – užšaldytos,
    su SHA patikra), per tą pačią `prepare()` funkciją;
  * S13: išsaugo KIEKVIENĄ apmokytą modelį (pickle) su SHA-256, konfigūracija, požymių sąrašu, praleidimo indikatoriais, versijomis,
    rinkinio SHA ir mokymo eilučių identifikatorių maiša. Modelis susiejamas su (variantas, testo metai) atkartojant `run_job` tvarką,
    kiekvienas susiejimas patikrinamas pagal mokymo eilučių ir teigiamų skaičių bei konfigūraciją;
  * S9: V6.5b diagnostika – pagrindinio varianto permokymas su IŠSAUGOTOMIS V6.5b konfigūracijomis (be derinimo):
      (a) su originaliais V6.2 požymiais → prognozės turi sutapti su išsaugotomis (|Δ| < 1e-9);
      (b) TIK jei (a) praėjo – tas pats su `pit_clean_v2`. Tai diagnostika, ne nepriklausomas validavimas;
  * dvi nepriklausomos kopijos – prognozės turi sutapti (|Δ| < 1e-9).
H1 neliečiamas: tik kūrimo kohortos (2012–2021), `SealedReadGuard`.
"""
import argparse
import datetime as dt
import glob
import gzip
import hashlib
import json
import os
import pickle

import numpy as np
import pandas as pd

from v6 import experiments_v65b as X
from v6 import validation_v64 as V

from . import build as B
from . import dataset as DS
from . import verify as VF

TOL = 1e-9


def _sha(p):
    return DS.sha256(p)


def keys_sha(frame):
    """Mokymo eilučių identifikatorių maiša: SHA-256 nuo surūšiuotų „cik|t“ eilučių."""
    lines = sorted(f"{int(c)}|{str(t)[:10]}" for c, t in zip(frame.cik, frame.t))
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()


# ---------------------------------------------------------------- duomenys
def load_c4(dataset_dir, meta=None):
    """C4 rinkinys → V6.5b `prepare()` formatas. Tikrina rinkinio SHA, požymių versiją, V6.2 eilučių aibę, etikečių ir būsenų SHA."""
    man = json.load(open(os.path.join(dataset_dir, "dataset_manifest.json")))
    p = os.path.join(dataset_dir, man["file"])
    if _sha(p) != man["sha256"]:
        raise RuntimeError("C4 rinkinio SHA-256 nesutampa su manifestu")
    if man["feature_version"] != B.FEATURE_VERSION:
        raise RuntimeError(f"požymių versija {man['feature_version']} ≠ {B.FEATURE_VERSION}")
    if man.get("test_override_unarchived") and os.getenv("C4_ALLOW_UNARCHIVED") != "1":
        raise RuntimeError("rinkinys sukurtas iš nearchyvuoto šaltinio – mokymui netinka")
    D = pd.read_csv(p, low_memory=False)
    from . import evaluate as EV
    base = meta or X.feature_meta()
    meta = EV.c4_meta(EV.coverage(D, sorted(base["reg"])), base)     # U5: AB-5 aprėptis – iš C4 rinkinio (pagrindinė semantika), be etikečių
    panel = pd.read_csv(VF.PANEL, low_memory=False, usecols=["cik", "t", "year", "pfq", "sector_hist"])
    if os.getenv("V6_PANEL") is None and _sha(VF.PANEL) != X.PANEL_SHA:
        raise RuntimeError("V6.2 lentelės SHA nesutampa")
    P = panel.merge(D.drop(columns=["year"]), on=["cik", "t"], how="inner", validate="1:1")
    if not (len(P) == len(panel) == len(D)):
        raise RuntimeError("C4 rinkinio eilutės ≠ V6.2 eilučių aibė (S6)")
    T = V.load_targets()
    if V.sha256(X.STATES) != X.STATES_SHA:
        raise RuntimeError("V6.4 būsenų SHA nesutampa")
    d = X.prepare(T, pd.read_csv(X.STATES, low_memory=False), P, meta)
    return d, meta, man


# ---------------------------------------------------------------- mokymas su modelių išsaugojimu (S13)
def run(tid, algo, d, meta, out_dir, models_dir, dataset_sha, years=X.TEST_YEARS, feature_version=None):
    assert tid in X.TARGETS and algo in X.ALGOS
    assert d.year.between(2012, 2021).all(), "tik kūrimo kohortos"
    cap, orig = [], X.fit_final

    def wrapped(algo_, cfg, n_iter, Xtr, ytr, mi_allowed=()):
        m = orig(algo_, cfg, n_iter, Xtr, ytr, mi_allowed)
        cap.append({"model": m, "cols": list(Xtr.columns), "index": Xtr.index, "n": int(len(Xtr)), "pos": int(ytr.sum()),
                    "cfg": cfg, "n_iter": n_iter, "mi": list(mi_allowed), "algo": algo_})
        return m

    X.fit_final = wrapped
    try:
        info = X.run_job(tid, algo, d=d, meta=meta, years=years, out_dir=out_dir)
    finally:
        X.fit_final = orig
    # susiejimas: run_job tvarka – metai (išoriniai), variantai (vidiniai, `jobs` tvarka = info["variants"] tvarka)
    expected = [(name, int(Y), v["fits"][int(Y)]) for Y in years for name, v in info["variants"].items() if int(Y) in v.get("fits", {})]
    i, matched, unmatched = 0, [], []
    for name, Y, f in expected:
        while i < len(cap) and not (cap[i]["n"] == f["train_rows"] and cap[i]["pos"] == f["train_pos"] and cap[i]["cfg"] == f["cfg"]
                                    and cap[i]["n_iter"] == f["n_iter"]):
            unmatched.append(i)                                   # apmokytas, bet prognozė nepavyko (įrašyta info „failed“)
            i += 1
        if i >= len(cap):
            raise RuntimeError(f"modelio susiejimas nepavyko: {name} {Y}")
        matched.append((name, Y, f, cap[i]))
        i += 1
    unmatched += list(range(i, len(cap)))
    rows = []
    libs = X.env_report()
    for name, Y, f, c in matched:
        rel = os.path.join(tid, algo, name, f"{Y}.pkl.gz")
        p = os.path.join(models_dir, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with gzip.GzipFile(p, "wb", mtime=0) as fh:
            pickle.dump(c["model"], fh, protocol=5)
        rows.append({"file": rel, "sha256": _sha(p), "bytes": os.path.getsize(p), "target": tid, "algo": algo, "variant": name,
                     "test_year": Y, "cfg": c["cfg"], "n_iter": c["n_iter"], "features": c["cols"], "missing_indicator_features": c["mi"],
                     "dropped_all_nan": f.get("dropped_all_nan"), "train_rows": c["n"], "train_pos": c["pos"],
                     "train_keys_sha256": keys_sha(d.loc[c["index"]]), "variant_opts": info["variants"][name]["opts"]})
    man = {"created_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "target": tid, "algo": algo,
           "feature_version": feature_version or B.FEATURE_VERSION, "dataset_sha256": dataset_sha, "seed": X.SEED, "threads": X.THREADS,
           "env": libs, "models": rows, "n_models": len(rows), "unmatched_fits": len(unmatched),
           "failed": {k: v.get("failed") for k, v in info["variants"].items() if v.get("failed")},
           "predictions_file": f"pred_{tid}_{algo}.csv.gz",
           "predictions_sha256": _sha(os.path.join(out_dir, f"pred_{tid}_{algo}.csv.gz"))}
    os.makedirs(models_dir, exist_ok=True)
    json.dump(man, open(os.path.join(models_dir, f"models_manifest_{tid}_{algo}.json"), "w"), indent=1, default=str)
    return info, man


def load_model(models_dir, rec):
    p = os.path.join(models_dir, rec["file"])
    if _sha(p) != rec["sha256"]:
        raise RuntimeError(f"modelio SHA nesutampa: {rec['file']}")
    with gzip.open(p, "rb") as fh:
        return pickle.load(fh)


# ---------------------------------------------------------------- S9: V6.5b permokymas su išsaugotomis konfigūracijomis
def refit_main(tid, algo, d, meta, info_v65b, check_dropped=True):
    """Pagrindinis variantas, kiekvieniems metams – išsaugota V6.5b konfigūracija ir iteracijos (be derinimo). → prognozės."""
    fam = X.TARGETS[tid]
    el = X.eligible(d, tid)
    feats = X.variants(meta, fam, algo)["main"][0]
    mi = X.mi_for(meta, feats, {})
    out, notes = [], {}
    for Ys, f in sorted(info_v65b["variants"]["main"].get("fits", {}).items(), key=lambda kv: int(kv[0])):
        Y = int(Ys)
        tr, te = V.split(d, tid, Y)
        V.validate_split(tr, te, tid)
        if len(tr) != f["train_rows"] or int(tr[tid].sum()) != f["train_pos"]:
            raise RuntimeError(f"{Y}: mokymo eilutės ≠ V6.5b ({len(tr)} vs {f['train_rows']})")
        cols = X.usable_cols(tr[feats])
        dropped = sorted(set(feats) - set(cols))
        notes[Y] = {"dropped_all_nan": dropped, "dropped_matches_v65b": dropped == sorted(f.get("dropped_all_nan") or [])}
        if check_dropped and not notes[Y]["dropped_matches_v65b"]:
            raise RuntimeError(f"{Y}: praleisti stulpeliai ≠ V6.5b")
        m = X.fit_final(algo, f["cfg"], f["n_iter"], tr[feats][cols], tr[tid].astype(int), mi)
        pr = el[el.year == Y]
        out.append(pd.DataFrame({"variant": "main", "year": Y, "cik": pr.cik.values, "t": pr.t.values,
                                 "score": m.predict_proba(pr[feats][cols])[:, 1]}))
    return (pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=["variant", "year", "cik", "t", "score"])), notes


def compare_preds(new, ref, tol=TOL):
    """Dvi prognozių lentelės (tas pats variantas) → {passed, n, max_abs_diff, key_mismatch}."""
    k = ["variant", "year", "cik", "t"]
    a = new[k + ["score"]].copy()
    b = ref[k + ["score"]].copy()
    for f in (a, b):
        f["t"] = f["t"].astype(str).str[:10]
        f["cik"] = f["cik"].astype(int)
        f["year"] = f["year"].astype(int)
    m = a.merge(b, on=k, how="outer", suffixes=("_new", "_ref"), indicator=True)
    km = int((m._merge != "both").sum())
    both = m[m._merge == "both"]
    mx = float((both.score_new - both.score_ref).abs().max()) if len(both) else float("nan")
    return {"passed": km == 0 and len(both) > 0 and mx < tol, "n": int(len(both)), "key_mismatch": km, "max_abs_diff": mx, "tol": tol}


def s9(tid, algo, mode, v65b_dir, out_dir, reproduction_report=None, dataset_dir=None):
    """mode='original' – V6.2 požymiai, palyginimas su išsaugotomis prognozėmis; mode='c4' – tik jei 'original' praėjo."""
    info = json.load(open(os.path.join(v65b_dir, f"pred_{tid}_{algo}.json")))
    meta = X.feature_meta()
    os.makedirs(out_dir, exist_ok=True)
    if mode == "original":
        d = X.load_data(meta=meta)
        pred, notes = refit_main(tid, algo, d, meta, info)
        ref = pd.read_csv(os.path.join(v65b_dir, f"pred_{tid}_{algo}.csv.gz"))
        res = compare_preds(pred, ref[ref.variant == "main"])
    else:
        rep = json.load(open(reproduction_report))
        if not (rep.get("passed") and rep.get("target") == tid and rep.get("algo") == algo and rep.get("mode") == "original"):
            raise RuntimeError("S9: c4 režimas leidžiamas tik po sėkmingo originalo atkūrimo tam pačiam tikslui ir algoritmui")
        d, meta, man = load_c4(dataset_dir, meta)
        pred, notes = refit_main(tid, algo, d, meta, info, check_dropped=False)
        res = {"passed": None, "n": int(len(pred)), "dataset_sha256": man["sha256"]}
    pred.to_csv(os.path.join(out_dir, f"s9_{mode}_{tid}_{algo}.csv.gz"), index=False)
    rep = {"target": tid, "algo": algo, "mode": mode, **res, "notes": {str(k): v for k, v in notes.items()}, "env": X.env_report(),
           "diagnostic_only": True, "note": "S9 – diagnostika, ne nepriklausomas validavimas"}
    json.dump(rep, open(os.path.join(out_dir, f"s9_{mode}_{tid}_{algo}.json"), "w"), indent=1, default=str)
    return rep


# ---------------------------------------------------------------- dvi nepriklausomos kopijos
def compare_replicas(dir_a, dir_b, tol=TOL):
    out = {}
    fa = sorted(os.path.basename(p) for p in glob.glob(os.path.join(dir_a, "pred_*.csv.gz")))
    fb = sorted(os.path.basename(p) for p in glob.glob(os.path.join(dir_b, "pred_*.csv.gz")))
    if fa != fb or not fa:
        return {"passed": False, "reason": "skirtingi prognozių failai", "a": fa, "b": fb}
    for f in fa:
        out[f] = compare_preds(pd.read_csv(os.path.join(dir_a, f)), pd.read_csv(os.path.join(dir_b, f)), tol)
    return {"passed": all(v["passed"] for v in out.values()), "files": out}


def main(argv=None):
    from v6.h1_guard import SealedReadGuard, is_sealed
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "s9", "replicas"])
    ap.add_argument("--target")
    ap.add_argument("--algo")
    ap.add_argument("--dataset")
    ap.add_argument("--out")
    ap.add_argument("--models")
    ap.add_argument("--mode", choices=["original", "c4"])
    ap.add_argument("--v65b-dir")
    ap.add_argument("--reproduction-report")
    ap.add_argument("--a")
    ap.add_argument("--b")
    a = ap.parse_args(argv)
    with SealedReadGuard() as g:
        if a.cmd == "run":
            d, meta, man = load_c4(a.dataset)
            run(a.target, a.algo, d, meta, a.out, a.models, man["sha256"], feature_version=man["feature_version"])
        elif a.cmd == "s9":
            r = s9(a.target, a.algo, a.mode, a.v65b_dir, a.out, a.reproduction_report, a.dataset)
            print(json.dumps({k: r[k] for k in ("target", "algo", "mode", "passed", "n")}))
            if a.mode == "original" and not r["passed"]:
                raise SystemExit("S9: originalo atkūrimas nepavyko – c4 palyginimas nevykdomas")
        else:
            r = compare_replicas(a.a, a.b)
            json.dump(r, open(os.path.join(a.out, "replicas.json"), "w"), indent=1)
            if not r["passed"]:
                raise SystemExit("kopijų prognozės nesutampa")
        sealed = sorted(p for p in set(g.opened) if is_sealed(p))
    assert not sealed, sealed
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
