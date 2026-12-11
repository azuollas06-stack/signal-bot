"""C4 duomenų rinkinio rašymas (`pit_clean_v2`). ETAPO 4 KODAS – vykdomas tik gavus atskirą savininko leidimą.

Saugikliai:
  * šaltinis – TIK archyvuoti SEC failai: kiekvieno failo SHA-256 turi sutapti su archyvo manifestu, `archive_id` turi būti
    priskirtas (ne `NOT_ARCHIVED`). Išimtis – tik testams (`C4_ALLOW_UNARCHIVED=1`), ir ji įrašoma manifeste;
  * tik kūrimo kohortos 2012–2021, `SealedReadGuard`; V6.2 eilučių aibė (S6) su SHA patikra;
  * kiekviena eilutė skaičiuojama DVIEM keliais (A – `asof_cf`, B – `truncate_independent`); bet koks skirtumas, kilmės
    pažeidimas ar modelio požymio priklausomybė nuo kapitalizacijos → klaida, galutinis rinkinys nerašomas;
  * rašomi TIK leidžiami stulpeliai: 115 modelio požymių, jautrumo variantai, būsenos laukai, faktų maiša. Nuo kapitalizacijos
    priklausantys (vertinimo) stulpeliai nerašomi niekada.

  python -m v7_pit_clean.dataset facts --year 2015 --source-manifest M.json --work DIR --out PARTS
  python -m v7_pit_clean.dataset events --source-manifest M.json --work DIR --out PARTS
  python -m v7_pit_clean.dataset assemble --parts PARTS --source-manifest M.json --out DATASET
"""
import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import subprocess
import zipfile

import numpy as np
import pandas as pd

from . import asof as A
from . import build as B
from . import semantics_b as SB
from . import strict as ST
from . import verify as VF

SOURCE_FILES = ("companyfacts.zip", "submissions.zip")
REGISTRY = os.path.join(os.path.dirname(__file__), "feature_registry.json")
OUT_FILE = "c4_features.csv.gz"
KEYS = ["cik", "t", "year"]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def registry():
    return json.load(open(REGISTRY))


def columns(reg=None):
    """Leidžiami stulpeliai: modelio požymiai + variantai (be kapitalizacijos)."""
    reg = reg or registry()
    model = sorted(reg["features"])
    variants = sorted(reg["variants"])
    return model, variants


INTERACTION_INPUTS = ("rev_g", "fcf_margin", "burn_to_cash", "runway_burn_y", "fcf_positive", "accruals")


def fact_columns(reg=None):
    """Faktų dalies stulpeliai: faktų modelio požymiai, jų variantai ir sąveikų įvestys (be kapitalizacijos)."""
    reg = reg or registry()
    model, variants = columns(reg)
    fact = [f for f in model if not f.startswith(("k8_", "nt_", "conc_")) and "interactions" not in reg["features"][f]["module"]]
    strict = set(ST.FACT_STRICT + ST.AUX_STRICT)
    aux = [c for k in INTERACTION_INPUTS + ST.AUX_STRICT for c in ((k, k + ST.SUFFIX) if k in strict else (k,))]
    var = [v for v in variants if v.split("__")[0] in fact]
    return list(dict.fromkeys(fact + var + aux))


def check_source(manifest_path, work):
    """Archyvo manifestas → {failas: sha}. Klaida, jei SHA nesutampa arba archyvas nepriskirtas (išskyrus testus)."""
    m = json.load(open(manifest_path))
    archived = not str(m.get("archive_id", "")).startswith("NOT_ARCHIVED") and bool(m.get("archive_id"))
    allow = os.getenv("C4_ALLOW_UNARCHIVED") == "1"
    if not archived and not allow:
        raise RuntimeError("šaltinis nearchyvuotas: rinkinys kuriamas tik iš archyvuotų SEC failų (S1)")
    got = {}
    for f in SOURCE_FILES:
        p = os.path.join(work, f)
        h = sha256(p)
        want = m["files"][f]["sha256"]
        if h != want:
            raise RuntimeError(f"{f}: SHA-256 nesutampa su archyvo manifestu ({h[:12]} ≠ {want[:12]})")
        got[f] = h
    return {"archive_id": m.get("archive_id"), "archived": archived, "test_override_unarchived": (not archived) and allow,
            "data_version": m.get("data_version"), "files": got, "manifest_sha256": sha256(manifest_path)}


def _panel(year=None):
    panel = pd.read_csv(VF.PANEL, low_memory=False, usecols=lambda c: c in ("cik", "t", "year"))
    if os.getenv("V6_PANEL") is None and sha256(VF.PANEL) != VF.PANEL_SHA:
        raise RuntimeError("V6.2 lentelės SHA nesutampa")
    assert panel.year.between(2012, 2021).all(), "tik kūrimo kohortos"
    assert not panel.duplicated(["cik", "t"]).any()
    return panel if year is None else panel[panel.year == year]


def _git_commit():
    c = os.getenv("GITHUB_SHA")
    if c:
        return c
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        return None


# ---------------------------------------------------------------- faktų požymiai (vieneri metai)
def facts(year, manifest, work, out):
    assert 2012 <= year <= 2021, "tik kūrimo kohortos"
    src = check_source(manifest, work)
    os.environ["C4_WORK"] = work
    VF.WORK = work
    reg = registry()
    model, variants = columns(reg)
    keep = fact_columns(reg)
    P = _panel(year).sort_values(["cik", "t"], kind="stable").reset_index(drop=True)
    cfs = VF.load_cf(P.cik.unique())
    rows, gate = [], {"rows": int(len(P)), "ab_fact_set_diff": 0, "ab_feature_diff": 0, "provenance_fail": 0, "mcap_dependence": 0,
                      "no_companyfacts": 0, "b_evidence_ab_diff": 0, "examples": []}
    cacheA, cacheB = {}, {}
    for _, r in P.iterrows():
        cik, t = int(r.cik), r.t
        rec = {"cik": cik, "t": t, "year": int(r.year)}
        cf = cfs.get(cik)
        if cf is None:
            gate["no_companyfacts"] += 1
            rec.update({"__status": "no_companyfacts", "__fact_digest": None, "__max_filed": None})
            rows.append(rec)
            continue
        cfA, _ = A.asof_cf(cf, t)
        cfB = A.truncate_independent(cf, t)
        if A.canonical(cfA) != A.canonical(cfB):
            gate["ab_fact_set_diff"] += 1
        sA, sB = B.strict_cleanup(VF.frozen_series(cfA)), B.series_t(cfB)
        if not (B.series_provenance_ok(sA, t) and B.series_provenance_ok(sB, t)):
            gate["provenance_fail"] += 1
        evA, evB = SB.evidence_a(cf, t, cacheA), SB.evidence_b(cf, t, cacheB)      # S2-B įrodymai, du keliai
        if evA != evB:
            gate["b_evidence_ab_diff"] += 1
        fA, fB = B.fact_features(sA, t, evidence=evA), B.fact_features(sB, t, evidence=evB)
        for k in set(fA) | set(fB):
            if not VF.same(fA.get(k), fB.get(k)):
                gate["ab_feature_diff"] += 1
                if len(gate["examples"]) < 20:
                    gate["examples"].append([cik, t, k, str(fA.get(k)), str(fB.get(k))])
        if fA.get("__status") == "ok":
            f2 = B.fact_features(sA, t, mcap=B.MCAP_SENTINEL_2, evidence=evA)
            gate["mcap_dependence"] += sum(1 for k in keep if not VF.same(fA.get(k), f2.get(k)))
        rec.update({k: fA.get(k, np.nan) for k in keep})
        rec.update({"__status": fA.get("__status"), "__status_eq_issue_assets": fA.get("__status_eq_issue_assets"),
                    "__status_n_quarters_hist": fA.get("__status_n_quarters_hist"),
                    **{k: v for k, v in fA.items() if k.startswith("__b_")},
                    "__fact_digest": A.digest(cfA), "__max_filed": A.max_filed(cfA)})
        rows.append(rec)
    df = pd.DataFrame(rows)
    gate["passed"] = gate["ab_fact_set_diff"] == 0 and gate["ab_feature_diff"] == 0 and gate["provenance_fail"] == 0 \
        and gate["mcap_dependence"] == 0 and gate["b_evidence_ab_diff"] == 0 and len(df) == gate["rows"]
    os.makedirs(out, exist_ok=True)
    json.dump({"year": year, "source": src, "gate": gate, "feature_version": B.FEATURE_VERSION}, open(os.path.join(out, f"facts_{year}.json"), "w"),
              indent=1, default=str)
    if not gate["passed"]:
        raise SystemExit(f"{year}: PIT vartai nepraėjo – dalis nerašoma: {json.dumps({k: v for k, v in gate.items() if k != 'examples'})}")
    df.to_csv(os.path.join(out, f"facts_{year}.csv.gz"), index=False)
    print(year, {k: v for k, v in gate.items() if k != "examples"})
    return gate


# ---------------------------------------------------------------- įvykių požymiai (visos eilutės)
def events(manifest, work, out):
    from v5 import events_8k as E8
    from v6 import nt_filings as NT
    src = check_source(manifest, work)
    panel = _panel().reset_index(drop=True)
    keys = panel[["cik", "t"]]
    zp = os.path.join(work, "submissions.zip")
    with zipfile.ZipFile(zp) as z:
        in_zip = {int(n[3:13]) for n in z.namelist() if n.startswith("CIK") and n.endswith(".json") and "-submissions-" not in n}
    ciks = sorted(set(panel.cik.astype(int)))
    ev = E8.parse_zip(zp, ciks, print)
    nt, seen = NT.parse_zip(zp, ciks)
    fsn_files = sorted(glob.glob(os.path.join(os.getenv("V5_FSN_DIR", "work_fsn"), "**", "fsn_conc_*.csv.gz"), recursive=True))
    if not fsn_files:
        raise RuntimeError("FS&Notes failų nėra (V5_FSN_DIR)")
    filings = pd.concat([pd.read_csv(p, parse_dates=["filed", "period"]) for p in fsn_files], ignore_index=True).drop_duplicates("adsh")
    gate = {"rows": int(len(panel)), "ab_diff": {}, "fsn_files": {os.path.basename(p): sha256(p) for p in fsn_files}}
    frames = []
    for name, fn, frame, col in (("k8", lambda e: B.k8_clean(e, keys, in_zip), ev, "filing_date"),
                                 ("nt", lambda n: B.nt_clean(n, seen, keys), nt, "filing_date"),
                                 ("fsn", lambda f: B.fsn_clean(f, keys), filings, "filed")):
        full = fn(frame)
        parts = []
        for y in sorted(panel.year.unique()):
            idx = panel.index[panel.year == y]
            parts.append(fn(frame[pd.to_datetime(frame[col]) <= pd.Timestamp(f"{y}-12-31")]).loc[idx])
        trunc = pd.concat(parts).loc[full.index]
        for c in full.columns:
            a, b = full[c], trunc[c]
            n = int((~((a.isna() & b.isna()) | (a == b))).sum()) if pd.api.types.is_numeric_dtype(a) else int((a.astype(str) != b.astype(str)).sum())
            if n:
                gate["ab_diff"][f"{name}|{c}"] = n
        frames.append(full)
    E = pd.concat([panel[KEYS]] + [f.reset_index(drop=True) for f in frames], axis=1)
    gate["passed"] = not gate["ab_diff"] and len(E) == gate["rows"]
    os.makedirs(out, exist_ok=True)
    json.dump({"source": src, "gate": gate}, open(os.path.join(out, "events.json"), "w"), indent=1, default=str)
    if not gate["passed"]:
        raise SystemExit(f"įvykių PIT vartai nepraėjo: {gate['ab_diff']}")
    E.to_csv(os.path.join(out, "events.csv.gz"), index=False)
    return gate


# ---------------------------------------------------------------- surinkimas
def assemble(parts, manifest, out):
    src_m = json.load(open(manifest))
    reg = registry()
    model, variants = columns(reg)
    fparts = sorted(glob.glob(os.path.join(parts, "facts_*.csv.gz")))
    gates = [json.load(open(p.replace(".csv.gz", ".json"))) for p in fparts]
    years = sorted(g["year"] for g in gates)
    ev_meta = json.load(open(os.path.join(parts, "events.json")))
    problems = []
    if years != list(range(2012, 2022)):
        problems.append(f"trūksta metų: {sorted(set(range(2012, 2022)) - set(years))}")
    if not all(g["gate"]["passed"] for g in gates) or not ev_meta["gate"]["passed"]:
        problems.append("ne visi dalių vartai praėjo")
    srcs = {json.dumps(g["source"]["files"], sort_keys=True) for g in gates} | {json.dumps(ev_meta["source"]["files"], sort_keys=True)}
    if len(srcs) != 1:
        problems.append("dalys sukurtos iš skirtingų šaltinio failų")
    F = pd.concat([pd.read_csv(p, low_memory=False) for p in fparts], ignore_index=True)
    E = pd.read_csv(os.path.join(parts, "events.csv.gz"), low_memory=False)
    D = F.merge(E, on=KEYS, how="outer", validate="1:1", indicator=True)
    if (D._merge != "both").any():
        problems.append(f"faktų ir įvykių eilutės nesutampa: {int((D._merge != 'both').sum())}")
    D = D.drop(columns="_merge").copy()
    I = B.interactions(D)
    icols = [c for c in I.columns if c in model or c in variants]
    D = pd.concat([D.drop(columns=[c for c in icols if c in D.columns]), I[icols].set_axis(D.index)], axis=1)
    panel = _panel()
    if len(D) != len(panel) or set(map(tuple, D[["cik", "t"]].values)) != set(map(tuple, panel[["cik", "t"]].values)):
        problems.append("eilučių aibė ≠ V6.2 (S6)")
    miss = [f for f in model if f not in D.columns]
    if miss:
        problems.append(f"trūksta modelio požymių: {miss}")
    status_cols = [c for c in D.columns if c.startswith("__")]
    aux = [c for c in ST.AUX_STRICT if c in D.columns]                    # sąveikų įvestys (ne modelio požymiai)
    cols = KEYS + model + [v for v in variants if v in D.columns] + aux + status_cols
    if problems:
        raise SystemExit("rinkinys nerašomas: " + "; ".join(problems))
    D = D[cols].sort_values(["cik", "t"]).reset_index(drop=True)
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, OUT_FILE)
    D.to_csv(p, index=False)
    man = {"created_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "feature_version": B.FEATURE_VERSION,
           "file": OUT_FILE, "sha256": sha256(p), "rows": int(len(D)), "columns": cols, "model_features": model, "variants": variants,
           "registry_sha256": sha256(REGISTRY), "panel_sha256": VF.PANEL_SHA, "source_archive_id": src_m.get("archive_id"),
           "source_data_version": src_m.get("data_version"), "source_files": json.loads(next(iter(srcs))),
           "source_manifest_sha256": sha256(manifest), "test_override_unarchived": any(g["source"]["test_override_unarchived"] for g in gates),
           "code_commit": _git_commit(), "years": years, "gates": {"facts": {g["year"]: {k: v for k, v in g["gate"].items() if k != "examples"}
                                                                             for g in gates}, "events": ev_meta["gate"]},
           "nan_share": {f: round(float(D[f].isna().mean()), 4) for f in model}}
    json.dump(man, open(os.path.join(out, "dataset_manifest.json"), "w"), indent=1, default=str)
    print("rinkinys:", man["rows"], "eilučių,", len(model), "modelio požymių, SHA", man["sha256"][:12])
    return man


def main(argv=None):
    from v6.h1_guard import SealedReadGuard, is_sealed
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["facts", "events", "assemble"])
    ap.add_argument("--year", type=int)
    ap.add_argument("--source-manifest", required=True)
    ap.add_argument("--work", default="work_c4_archive")
    ap.add_argument("--parts", default="work_c4_parts")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    with SealedReadGuard() as g:
        if a.cmd == "facts":
            facts(a.year, a.source_manifest, a.work, a.out)
        elif a.cmd == "events":
            events(a.source_manifest, a.work, a.out)
        else:
            assemble(a.parts, a.source_manifest, a.out)
        sealed = sorted(p for p in set(g.opened) if is_sealed(p))
    assert not sealed, sealed
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
