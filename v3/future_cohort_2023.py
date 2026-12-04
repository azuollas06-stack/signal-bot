"""Ateities kohortų prognozių snapshot'ai (nekeičiami).

Kiekvienam snapshot'ui (2023-12-31, 2024-12-31, 2025-12-31 ir kas mėnesį – „live“):
  - požymiai tik iš duomenų, pateiktų iki snapshot datos;
  - modeliai mokomi tik kohortomis, kurių tikslas žinomas snapshot dieną (≤ data − horizontas);
  - išsaugoma: CIK, tickeris, pavadinimas, data, visi požymiai, visų modelių balai, komponentai, modelio maišos, duomenų versija;
  - failas niekada neperrašomas; SHA-256 įrašoma į prediction_snapshots/manifest.json (tikrina leakage_tests.snapshots_immutable).
Vertinimas (kai rezultatai bus pilni) – evaluate_snapshot() pagal future_validation_protocol.md.
"""
import datetime as dt
import hashlib
import json
import os

import numpy as np
import pandas as pd

from . import features as FT
from . import model_registry_v3 as MR
from . import scores as SC
from . import settings as S
from . import validation_v3 as V

SNAP_MODELS = {"y3x36": ("hgb", "logit"), "y5x36": ("hgb",), "y10x60": ("hgb",)}


def _write_once(path, data_bytes, meta, manifest):
    name = os.path.basename(path)
    if os.path.exists(path):
        return False
    with open(path, "wb") as fh:
        fh.write(data_bytes)
    manifest[name] = {"sha256": hashlib.sha256(data_bytes).hexdigest(), **meta}
    return True


def make_snapshot(rows, labeled, date, kind, data_version, commit, work_dir, log=print):
    """rows – požymiai snapshot dieną; labeled – istorinės eilutės su tikslais. Grąžina (DataFrame su balais, meta)."""
    os.makedirs(S.SNAP_DIR, exist_ok=True)
    man_path = os.path.join(S.SNAP_DIR, "manifest.json")
    manifest = json.load(open(man_path)) if os.path.exists(man_path) else {}
    snap_year = int(date[:4])
    out = rows.copy()
    meta = {"snapshot_date": date, "kind": kind, "created_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "data_version": data_version, "code_commit": commit, "models": {}, "n": int(len(rows))}
    for target, names in SNAP_MODELS.items():
        emb = S.TARGET_EMBARGO[target]
        # mokymas: tik kohortos, kurių tikslas pasibaigęs iki snapshot datos
        tr = labeled[labeled[target].notna() & (pd.to_datetime(labeled[f"{target}_end"]) <= pd.Timestamp(date))]
        if tr[target].sum() < S.MIN_TRAIN_POS:
            meta["models"][target] = {"skipped": "per mažai teigiamų mokymui", "train_pos": int(tr[target].sum())}
            continue
        for n in names:
            p, m, med = V.fit_predict(tr, out.assign(year=snap_year), n, FT.ALL, target)
            out[f"p_{target}_{n}"] = p
            out[f"pct_{target}_{n}"] = (pd.Series(p, index=out.index).rank(pct=True) * 100).round(1)
            h = MR.register(m, {"purpose": f"snapshot_{date}_{target}_{n}", "target": target, "model": n, "train_years":
                                f"{int(tr.year.min())}–{int(tr.year.max())}", "n_train": int(len(tr)), "features": FT.ALL,
                                "params": V.model_params(n), "data_version": data_version}, work_dir)
            meta["models"][f"{target}_{n}"] = {"model_hash": h, "train_years": f"{int(tr.year.min())}–{int(tr.year.max())}",
                                               "n_train": int(len(tr)), "train_pos": int(tr[target].sum())}
    out["pct_size"] = (pd.Series(-out.log_mcap.values, index=out.index).rank(pct=True) * 100).round(1)
    out["p_random"] = np.random.default_rng(S.SEED + snap_year).random(len(out))
    sc = SC.component_scores(out)
    out = pd.concat([out, sc], axis=1)
    keep = ["cik", "tic", "name", "t", "sector", "sic", "mcap", "price", "data_age_days", "stale", "identity", "prov_rev_tag", "prov_rev_filed",
            "prov_rev_end"] + FT.ALL + [c for c in out.columns if c.startswith(("p_", "pct_", "score_"))]
    csv = out[[c for c in keep if c in out]].sort_values(f"pct_y3x36_{S.PRODUCTION_MODEL}" if f"pct_y3x36_{S.PRODUCTION_MODEL}" in out else "pct_size",
                                                          ascending=False).to_csv(index=False).encode()
    base = f"{date}_{kind}"
    wrote = _write_once(os.path.join(S.SNAP_DIR, base + ".csv"), csv, {"snapshot_date": date, "kind": kind, "rows": int(len(out))}, manifest)
    if wrote:
        mb = json.dumps(meta, ensure_ascii=False, indent=1, default=str).encode()
        _write_once(os.path.join(S.SNAP_DIR, base + ".meta.json"), mb, {"snapshot_date": date, "kind": kind}, manifest)
        with open(man_path, "w") as fh:
            json.dump(manifest, fh, ensure_ascii=False, indent=1)
        log(f"  snapshot {base}: {len(out)} įmonių (įrašytas, nekeičiamas)")
    else:
        log(f"  snapshot {base}: jau yra – NEPERRAŠOMAS")
    return out, meta, wrote


def evaluate_snapshot(csv_path, outcomes):
    """Kai rezultatai pilni: outcomes – DataFrame [cik, r36] (iš tų pačių kainų šaltinių). Taisyklės – future_validation_protocol.md."""
    snap = pd.read_csv(csv_path)
    d = snap.merge(outcomes, on="cik", how="left")
    known = d[d.r36.notna()].copy()
    known["y3x36"] = (known.r36 >= 3).astype(int)
    res = {"n_snapshot": int(len(snap)), "n_with_outcome": int(len(known)), "unknown_outcome_share": round(1 - len(known) / max(1, len(snap)), 4)}
    for col in [c for c in known.columns if c.startswith("p_y3x36_")] + ["pct_size", "p_random"]:
        known["year"] = 0
        res[col] = V.metrics(known.assign(year=0), col, "y3x36")
    return res
