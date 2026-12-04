"""V4 nekeičiami prognozių snapshot'ai ir patvirtinamasis 2023 kohortos vertinimas.

Snapshot'as rašomas tik paleidime su V4_FREEZE=1 (žr. preregistration.json „freeze_rule“), vieną kartą; SHA-256 – v4/manifest.json.
Įrašoma: modelių maišos, duomenų versija, kodo commit, registracijos maiša, data, CIK, tickeris, kapitalizacija, visi požymiai,
komponentų balai, bendras reitingas, trūkstami duomenys. V3 snapshot'ai (prediction_snapshots/*.csv) neliečiami.
"""
import datetime as dt
import hashlib
import json
import os

import numpy as np
import pandas as pd

from v2 import prices as PR
from v3 import features as FT3
from v3 import model_registry_v3 as MR
from v3 import scores as SC3
from v3 import validation_v3 as V3

from . import features_v4 as F
from . import models_v4 as M
from . import research as R
from . import size_groups as G
from . import settings as S

MAN = os.path.join(S.SNAP_DIR, "manifest.json")
KEY_FEATS = ["rev_g", "gm", "fcf_margin", "cash_runway_y", "netdebt_ebitda", "dilution", "ps", "ret12", "vol12", "ins_buyers12"]


def _write_once(path, data, meta, manifest):
    if os.path.exists(path):
        return False
    with open(path, "wb") as fh:
        fh.write(data)
    manifest[os.path.basename(path)] = {"sha256": hashlib.sha256(data).hexdigest(), **meta}
    return True


def verify_manifest():
    if not os.path.exists(MAN):
        return {"files": 0, "changed_or_missing": []}
    man = json.load(open(MAN))
    bad = [k for k, v in man.items() if not os.path.exists(os.path.join(S.SNAP_DIR, k)) or
           hashlib.sha256(open(os.path.join(S.SNAP_DIR, k), "rb").read()).hexdigest() != v["sha256"]]
    return {"files": len(man), "changed_or_missing": bad}


def make_snapshot(rows, df_lab, dfS_lab, date, kind, data_version, commit, prereg_sha, n_unpriced, log=print):
    os.makedirs(S.SNAP_DIR, exist_ok=True)
    manifest = json.load(open(MAN)) if os.path.exists(MAN) else {}
    base = f"{date}_{kind}"
    if os.path.exists(os.path.join(S.SNAP_DIR, base + ".csv")):
        log(f"  V4 snapshot {base}: jau yra – NEPERRAŠOMAS")
        return None, None, False
    d = pd.Timestamp(date)
    lab = df_lab[df_lab.y3x36.notna() & (pd.to_datetime(df_lab.y3x36_end) <= d) & (df_lab.year != S.HOLDOUT_YEAR_V2)]
    labS = dfS_lab[dfS_lab.S2.notna() & ((dfS_lab.year + 3) <= d.year - (0 if d.month == 12 else 1)) & (dfS_lab.year != S.HOLDOUT_YEAR_V2)]
    out = rows.copy()
    out["year"] = d.year
    meta = {"snapshot_date": date, "kind": kind, "created_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "data_version": data_version, "code_commit": commit, "preregistration_sha256": prereg_sha, "n": int(len(out)),
            "eligible_unpriced_not_scored": int(n_unpriced), "models": {},
            "protocol": "v4/preregistration.json (criteria_confirmatory_2023) + future_validation_protocol.md"}
    fits = {"primary": ("hgb", "B", F.NON_SIZE, lab, "y3x36"), "growth": ("hgb", "B", F.GROWTH, lab, "y3x36"),
            "valuation": ("hgb", "B", F.VALUATION, lab, "y3x36"), "survival": ("hgb", "raw", F.SURV_MODEL, labS, "S2"),
            "A_hgb": ("hgb", "raw", [f for f in F.ALL if f != "log_mcap"], lab, "y3x36")}
    for name, (algo, mode, feats, tr, target) in fits.items():
        p, m, info = M.fit_predict(tr, out, algo, mode, feats, target)
        out[f"p_{name}"] = p
        meta["models"][name] = {"model_hash": MR.model_hash(m), "algo": algo, "mode": mode, "target": target,
                                "train_years": f"{int(tr.year.min())}–{int(tr.year.max())}", "n_train": int(len(tr)),
                                "train_pos": int(tr[target].sum()), "params": V3.model_params(algo)}
    lam, info = R.choose_lambda(lab, labS, int(lab.year.max()))
    meta["risk_adjusted_lambda"] = info
    q = lambda c: out.groupby("szq")[c].rank(pct=True)
    out["rank_overall"] = out.p_primary.rank(ascending=False, method="first").astype(int)
    out["score_overall"] = (out.p_primary.rank(pct=True) * 100).round(1)
    out["score_within_size"] = (q("p_primary") * 100).round(1)
    out["score_growth"] = (q("p_growth") * 100).round(1)
    out["score_valuation"] = (q("p_valuation") * 100).round(1)
    out["score_survival"] = ((1 - q("p_survival")) * 100).round(1)
    out["score_momentum"] = (q("ret12").fillna(0.5) * 100).round(1)
    out["score_risk"] = (q("vol12").fillna(0.5) * 100).round(1)
    out["score_data_quality"] = SC3.data_quality(out)
    if lam is not None:
        out["p_riskadj"] = q("p_primary") - lam[0] * q("p_survival") - lam[1] * q("vol12").fillna(0.5)
        out["rank_riskadj"] = out.p_riskadj.rank(ascending=False, method="first").astype(int)
    out["p_size"] = -out.log_mcap
    out["p_momentum"] = V3.baseline_score(out, "momentum")
    out["p_quality"] = V3.baseline_score(out, "quality")
    out["p_random"] = np.random.default_rng(S.SEED + d.year).random(len(out))
    out["missing"] = out[KEY_FEATS].isna().apply(lambda r: ";".join(c for c, v in r.items() if v), axis=1)
    keep = ["cik", "tic", "name", "t", "sector", "sic", "mcap", "price", "szq", "szbin", "dollar_vol_d", "data_age_days", "stale", "identity",
            "prov_rev_tag", "prov_rev_filed", "prov_rev_end"] + F.ALL + [c for c in out.columns if c.startswith(("p_", "score_", "rank_"))] + ["missing"]
    keep = list(dict.fromkeys(c for c in keep if c in out))
    data = out[keep].sort_values("rank_overall").to_csv(index=False).encode()
    _write_once(os.path.join(S.SNAP_DIR, base + ".csv"), data, {"snapshot_date": date, "kind": kind, "rows": int(len(out))}, manifest)
    _write_once(os.path.join(S.SNAP_DIR, base + ".meta.json"), json.dumps(meta, ensure_ascii=False, indent=1, default=str).encode(),
                {"snapshot_date": date, "kind": kind}, manifest)
    with open(MAN, "w") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=1)
    log(f"  V4 snapshot {base}: {len(out)} įmonių (įrašytas, nekeičiamas)")
    return out, meta, True


CONSERVATIVE = {"bankrupt": 0.0, "delisted_other": 0.1, "unknown": 0.1, "acquired": 1.0, "went_private": 1.0}


def evaluate_confirmatory(prices, uni, bench, today, log=print):
    """Vienkartinis 2023-12-31 kohortos vertinimas pagal K1–K4. Rašoma tik kartą."""
    out_path = "INVESTAI_V4_CONFIRMATORY_RESULT.json"
    csv = os.path.join(S.SNAP_DIR, f"{S.CONFIRM_DATE}_confirmatory.csv")
    if os.path.exists(out_path):
        return {"status": "jau įvertinta", "file": out_path}
    if today < dt.date.fromisoformat(S.CONFIRM_EVAL_AFTER):
        return {"status": f"laukiama iki {S.CONFIRM_EVAL_AFTER} (36 mėn. langas dar nepasibaigęs)"}
    if not os.path.exists(csv):
        return {"status": "nėra patvirtinamojo snapshot'o"}
    if verify_manifest()["changed_or_missing"]:
        return {"status": "KLAIDA: snapshot'as pakeistas – vertinimas negalimas"}
    snap = pd.read_csv(csv)
    t = dt.date.fromisoformat(S.CONFIRM_DATE)
    from v2 import universe as UV
    r, status = [], []
    for _, row in snap.iterrows():
        px = prices.get(row.tic)
        rr = PR.forward(px, t, 36)[0] if px is not None else None
        if rr is not None:
            r.append(rr)
            status.append("price")
            continue
        info = uni.get(int(row.cik)) or {}
        ok, iv = UV.listing_at(info, t) if info else (False, None)
        ex, typ = UV.exit_within(iv, t, 36) if iv else (False, None)
        r.append(np.nan)
        status.append(f"exit:{typ}" if ex else "unknown")
    snap["r36"], snap["outcome"] = r, status
    snap["year"] = t.year
    unknown = float(np.mean([s != "price" for s in status]))
    res = {"evaluated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "n": int(len(snap)), "unknown_share": round(unknown, 4),
           "outcomes": pd.Series(status).value_counts().to_dict()}
    for scen in ("real_only", "conservative"):
        d = snap.copy()
        if scen == "conservative":
            d["r36"] = [x if x == x else CONSERVATIVE.get(str(s).replace("exit:", ""), 0.1) for x, s in zip(d.r36, d.outcome)]
        d = d[d.r36.notna()].copy()
        d["y3x36"] = (d.r36 >= 3).astype(float)
        comp = G.bootstrap_vs(d, "p_primary", "p_size", "y3x36")
        wg = lambda c: d.groupby("szq", group_keys=False).apply(lambda h: h.nlargest(S.WG_PER_Q, c))
        net = lambda top: float(np.mean(top.r36 - np.array([0.02 if m < 3e8 else 0.01 if m < 2e9 else 0.003 for m in top.mcap])))
        iwm = PR.forward(bench.get("IWM"), t, 36)[0] if bench.get("IWM") is not None else None
        res[scen] = {"n": int(len(d)), "metrics_primary": G.metrics(d, "p_primary", "y3x36"), "metrics_size": G.metrics(d, "p_size", "y3x36"),
                     "comparison": comp, "wg30_net_primary": round(net(wg("p_primary")), 4), "wg30_net_size": round(net(wg("p_size")), 4),
                     "IWM_r36": iwm}
        c = res[scen]
        c["K1"] = bool(comp["sn_auc_diff"] and comp["sn_auc_diff"]["ci95"][0] > 0)
        c["K2"] = bool(comp["wg_p30_diff"]["ci95"][0] > 0)
        c["K3"] = bool(c["wg30_net_primary"] > c["wg30_net_size"] and (iwm is None or c["wg30_net_primary"] > iwm))
    res["K4"] = unknown <= 0.10 or all(res["conservative"][k] for k in ("K1", "K2", "K3"))
    res["confirmed"] = bool(all(res["real_only"][k] for k in ("K1", "K2", "K3")) and res["K4"])
    with open(out_path, "w") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1, default=str)
    log("PATVIRTINAMASIS TESTAS:", res["confirmed"])
    return res
