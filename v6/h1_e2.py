"""H1 E2 – modelių mokymas ir užšaldymas (savininko patvirtinta 2026-12-10 17:59: „PATVIRTINU E2 – GO“).

Pagal E1 registruotą preregistraciją v4 (`INVESTAI_H1_PREREGISTRATION_DRAFT.md`, SHA b7f6cbb6…, E1 commit 4920ebd), 4 sk.:
  * tikslas – tik `hg_biz_g12_v1` (S1);
  * S2 A – VIENAS modelis abiem H1 kohortoms: mokymas – kohortos ≤ 2021 (V6.5b walk-forward padalijimas 2023-12-31 testo datai,
    embargo E = 2); vidinė validacija – 2021 kohorta, vidinis mokymas ≤ 2019;
  * pirminis – XGBoost (S6); parametrai, tinkleliai, ankstyvas sustabdymas, sėkla, gijos, versijos ir `fund_v6_tree` – kaip V6.5b
    (kodas imamas iš `v6/experiments_v65b.py`, nekeičiamas);
  * AB-1 ablacijų XGBoost (11) – pirminio konfigūracija ir iteracijų skaičius;
  * etalonai – parsimoninis logit (7 požymiai, L2, C = 0,1, ≤ 2021) ir `last_growth` (ženklas iš ≤ 2021);
  * antriniai, aprašomieji – HGB, LightGBM, CatBoost (ta pati V6.5b derinimo procedūra);
  * papildomai (tik jautrumui) – IPW prieinamumo modelis (V6.5b `ipw()` specifikacija, mokymas ≤ 2021).

H1 duomenys NENAUDOJAMI ir neatveriami: V6.2 lentelėje ir V6.3 tiksluose yra tik 2012–2021 kohortos (`prepare()` tai tikrina), o visos
komandos vykdomos `SealedReadGuard` viduje. Įmonių lygio prognozės į repo nerašomos (tik kūrimo 2021 kohortos kontrolinių prognozių
SHA-256 ir trumpalaikiai workflow artefaktai).

  python -m v6.h1_e2 train --part xgb --work work_e2      # part ∈ xgb, hgb, lgbm, cat, base
  python -m v6.h1_e2 v65b_check --ref work_v65b_ref --work work_e2_check
  python -m v6.h1_e2 freeze --rep-a work_e2_a --rep-b work_e2_b --check work_e2_check
  python -m v6.h1_e2 sha --out out_v6/h1_models/sha_before.json
"""
import argparse
import datetime as dt
import gzip
import hashlib
import io
import json
import os
import pickle
import platform
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from . import experiments_v65b as X
from . import profile as P
from . import validation_v64 as V
from .h1_guard import SealedReadGuard, is_sealed

TID = "hg_biz_g12_v1"
FAM = "A"
ANCHOR = 2023                       # pirmoji H1 testo data 2023-12-31; S2 A: tas pats modelis ir 2024-12-31 kohortai
TRAIN_MAX_YEAR = 2021
INNER_VAL_YEAR = 2021
INNER_TRAIN_MAX_YEAR = 2019
CHECK_YEAR = 2021                   # kontrolinės (kūrimo) prognozės atkuriamumui; ne H1
V65B_REF_RUN = 48500743738          # V6.5b paleidimas (commit 184a507), kurio 2021 m. prognozės atkuriamos
OUT = os.path.join(os.getenv("V6_OUT", "out_v6"), "h1_models")
E1_COMMIT = "4920ebd"
REGISTERED = {"INVESTAI_H1_PREREGISTRATION_DRAFT.md": "b7f6cbb666f5e4c0e4736293d3401c7cb2916a328b86e334089c083d7bbb809e",
              "v6/h1_stats.py": "236f53efc0c9487b12c7cd7d869afce978e9ea3c3bd988504ae70826f1bdb82c"}
FROZEN_CODE = {"v6/experiments_v65b.py": "4aa1c7e6eb372b0e8af6c4ccde7c21861697b801ecb4bf2ac150e448aa4bc8d8",
               "v6/h1_guard.py": "9dcd4508ec10a7ba79dd5934550edfaa5a0dfe65e86efa6ad4b89ec93c603c81",
               "v6/targets_v6.py": "4bdfe764808ff47018a54416d23e8d950a2e3b351174c723de933fb6c100329e",
               "v6/features_v6.py": "9701cf22dbe886e3caf4edb133620c561ac05e25f01f6e4e4d9418ae2caece9b",
               "v6/formulas.py": "330e96a6758e2de9def6318adc5b67571e468a333e97c26a051bcd5a9967e300",
               "v6/embargo_v64.json": "a6f7b573852563e698d02da0edf1bf1c5877e07b6d1462afb2aae6c1c9c24a00",
               "out_v6/stage2/feature_set_v6.json": "885181319961a98d820d743bebdbc6d06e5deb6fd737582edc9e250df7cc5fe3",
               "out_v6/stage2/feature_registry_v6.json": "e4cdae4054e3898a3a6e447362cfe91b54373eabb0f88304a84f73a246320438"}
AB1_KEYS = X.AB1_GROUPS + ["new_v6"]                          # = h1_stats.AB1_GROUPS (11)
SECONDARY = ("hgb", "lgbm", "cat")
PARTS = ("xgb", "hgb", "lgbm", "cat", "base")
REPRO_TOL = 1e-9
CSV_TOL = 1e-6                      # tik V6.5b CSV palyginimui (float32 tekstinis įrašas)
EXT = {"xgboost_ubj": "ubj", "lightgbm_txt": "txt", "catboost_cbm": "cbm", "pickle5": "pkl"}
SLUG = str.maketrans({"ė": "e", "ą": "a", "-": ""})
OWNER_APPROVAL = ("PATVIRTINU E2 – GO. Leidžiu pradėti H1 modelių mokymą ir užšaldymą pagal E1 preregistraciją. "
                  "Griežtos sąlygos: 1. Mokymas tik 2012–2021 m. kūrimo duomenimis. 2. Naudoti tik iš anksto užregistruotą XGBoost "
                  "specifikaciją ir parametrų parinkimo procedūrą. 3. Užšaldyti modelio failus, požymių sąrašą, konfigūraciją, aplinką ir "
                  "SHA-256. 4. Atlikti atkuriamumo, PIT, testų ir užšaldytų artefaktų patikras. 5. H1 duomenys ir rezultatai lieka visiškai "
                  "užantspauduoti. 6. E1 registruoti failai negali būti keičiami. E3 ir E4 pradėti draudžiama. (2026-12-10 17:59 Europe/Vilnius)")


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def sha_bytes(b):
    return hashlib.sha256(bytes(b)).hexdigest()


def pred_digest(p):
    return sha_bytes(np.ascontiguousarray(np.asarray(p, dtype="<f8")).tobytes())


def gz_bytes(b):
    """Deterministinis gzip (mtime = 0, be failo vardo)."""
    buf = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buf, mtime=0, compresslevel=9) as g:
        g.write(bytes(b))
    return buf.getvalue()


def file_slug(name):
    return name.translate(SLUG)


# ---------------------------------------------------------------- padalijimai ir PIT patikros
def splits(d, anchor=ANCHOR):
    """V6.5b `run_job` padalijimas testo metams `anchor` (be testo eilučių): mokymas ≤ anchor − E, vidinis ≤ anchor − 2E, val anchor − E."""
    E = V.embargo_years(TID)
    tr, _ = V.split(d, TID, anchor)
    inner_tr, inner_va = V.split(d, TID, anchor - E)
    inner_va = inner_va[inner_va.index.isin(tr.index)]
    return tr, inner_tr, inner_va


def pit_checks(d, tr, inner_tr, inner_va, anchor=ANCHOR):
    """Nepriklausomos patikros, kad mokyme nėra nieko po kūrimo laikotarpio ir nieko, kas žinoma po testo datos."""
    E = V.embargo_years(TID)
    td = pd.Timestamp(f"{anchor}-12-31")
    av, we = pd.to_datetime(tr[f"{TID}__available"]), pd.to_datetime(tr[f"{TID}__window_end"])
    c = {
        "embargo_years": E,
        "panel_years": [int(d.year.min()), int(d.year.max())],
        "panel_max_t": str(pd.to_datetime(d.t).max().date()),
        "no_rows_after_2021": bool(pd.to_datetime(d.t).max() <= pd.Timestamp(f"{TRAIN_MAX_YEAR}-12-31") and d.year.max() <= TRAIN_MAX_YEAR),
        "train_cohorts": sorted(map(int, tr.year.unique())),
        "train_max_year_ok": bool(tr.year.max() <= anchor - E and tr.year.max() <= TRAIN_MAX_YEAR),
        "train_labels_known_by_test_date": bool(av.max() <= td),
        "train_windows_closed_by_test_date": bool(we.max() <= td),
        "train_max_available": str(av.max().date()), "train_max_window_end": str(we.max().date()),
        "train_only_complete_labels": bool((tr[f"{TID}__status"] == "complete").all() and tr[TID].notna().all()),
        "inner_train_cohorts": sorted(map(int, inner_tr.year.unique())),
        "inner_val_cohort": sorted(map(int, inner_va.year.unique())),
        "inner_train_max_ok": bool(inner_tr.year.max() <= anchor - 2 * E),
        "inner_val_ok": sorted(map(int, inner_va.year.unique())) == [anchor - E],
        "purged_rows": int(tr.attrs.get("purged", -1)),
        "cik_unique_per_cohort": bool(not d.duplicated(["cik", "t"]).any()),
    }
    c["all_ok"] = all(v for k, v in c.items() if k.startswith(("no_", "train_max_year", "train_labels", "train_windows", "train_only",
                                                                 "inner_train_max", "inner_val_ok", "cik_unique")))
    return c


# ---------------------------------------------------------------- serializacija
def serialize(algo, m):
    """→ (modelio baitai, formatas). Formatai – bibliotekų natūralūs (XGBoost UBJ, LightGBM tekstas, CatBoost CBM); sklearn – pickle."""
    if algo == "xgb":
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "m.ubj")
            m.save_model(p)
            return open(p, "rb").read(), "xgboost_ubj"
    if algo == "lgbm":
        return m.booster_.model_to_string().encode("utf-8"), "lightgbm_txt"
    if algo == "cat":
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "m.cbm")
            m.save_model(p, format="cbm")
            return open(p, "rb").read(), "catboost_cbm"
    return pickle.dumps(m, protocol=5), "pickle5"


class _LgbmLoaded:
    def __init__(self, booster):
        self.b = booster

    def predict_proba(self, Xp):
        p = self.b.predict(Xp)
        return np.c_[1 - p, p]


def deserialize(fmt, b):
    if fmt == "xgboost_ubj":
        import xgboost as xgb
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "m.ubj")
            open(p, "wb").write(bytes(b))
            m = xgb.XGBClassifier()
            m.load_model(p)
            return m
    if fmt == "lightgbm_txt":
        import lightgbm as lgb
        return _LgbmLoaded(lgb.Booster(model_str=bytes(b).decode("utf-8")))
    if fmt == "catboost_cbm":
        import catboost as cb
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "m.cbm")
            open(p, "wb").write(bytes(b))
            return cb.CatBoostClassifier().load_model(p)
    if fmt == "pickle5":
        return pickle.loads(bytes(b))
    raise ValueError(fmt)


def logit_params(m):
    """Skaidrumui – LogitPipe parametrai JSON (koeficientai, winsorizavimo ribos, medianos, standartizavimas)."""
    f = lambda s: {k: (None if v != v else float(v)) for k, v in s.items()}
    return {"C": m.C, "penalty": m.penalty, "missing_indicators": list(m.mi), "lo": f(m.lo), "hi": f(m.hi), "median": f(m.med),
            "mu": f(m.mu), "sd": f(m.sd), "coef": [float(x) for x in m.m.coef_.ravel()], "intercept": float(m.m.intercept_[0]),
            "columns": list(m.mu.index)}


# ---------------------------------------------------------------- mokymas
def model_specs(meta, part):
    """→ [(pavadinimas, algoritmas, požymiai, vaidmuo, derinimo šaltinis)]."""
    v = X.variants(meta, FAM, "xgb")
    if part == "xgb":
        specs = [("xgb", "xgb", v["main"][0], "pirminis (S6)", "own")]
        specs += [(f"xgb_ab1_{g}", "xgb", v[f"ab1_{g}"][0], "AB-1 ablacija (C6 robustiškumas / D6 diagnostika)", "xgb") for g in AB1_KEYS]
        return specs
    if part in SECONDARY:
        return [(part, part, v["main"][0], "antrinis, aprašomasis", "own")]
    if part == "base":
        feats = [f for f in X.PARS_LOGIT[FAM] if f in meta["logit"]]
        return [("pars_logit", "logit_fixed", feats, "stipriausias etalonas (fiksuotas: L2, C = 0,1)", "fixed"),
                ("ipw_availability", "logit_fixed", meta["logit"], "IPW prieinamumo modelis (tik papildoma jautrumo analizė)", "fixed")]
    raise ValueError(part)


def fit_part(d, meta, part, anchor=ANCHOR, check_year=CHECK_YEAR):
    """Apmoko vienos dalies modelius. → (įrašai be modelių, {pavadinimas: (formatas, baitai)}, {pavadinimas: kontrolinės prognozės})."""
    tr, inner_tr, inner_va = splits(d, anchor)
    el = X.eligible(d, TID)
    chk = el[el.year == check_year]
    pit = pit_checks(d, tr, inner_tr, inner_va, anchor)
    if not pit["all_ok"]:
        raise AssertionError(f"PIT / embargo patikra nepraėjo: {pit}")
    y = tr[TID].astype(int)
    recs, blobs, preds, tuned = {}, {}, {}, {}
    for name, algo, feats, role, tsrc in model_specs(meta, part):
        miss = [f for f in feats if f not in d.columns]
        if miss:
            raise AssertionError(f"{name}: lentelėje trūksta požymių {miss}")
        assert not set(feats) & X.FORBIDDEN_FEATURES
        rec = {"name": name, "algo": "logit" if algo == "logit_fixed" else algo, "role": role, "n_features_spec": len(feats)}
        if algo == "logit_fixed" and name == "pars_logit":
            mi = X.mi_for(meta, feats, {})
            cols = X.usable_cols(tr[feats])
            m = X.LogitPipe(0.1, "l2", mi).fit(tr[cols], y)
            rec.update(cfg={"C": 0.1, "penalty": "l2"}, n_iter=None, tuned=False, tuning_source="fixed (preregistracija 4 sk.)",
                       train_rows=int(len(tr)), train_pos=int(y.sum()))
        elif algo == "logit_fixed":                                   # V6.5b ipw(): mokymas ≤ Y − E, etiketės būsena žinoma iki testo datos
            E = V.embargo_years(TID)
            h = V.load_config()["targets"][TID]["horizon_months"]
            trn = el[el.year <= anchor - E]
            known = pd.to_datetime(trn.t) + pd.DateOffset(months=h) + pd.Timedelta(days=120)
            trn = trn[known <= pd.Timestamp(f"{anchor}-12-31")]
            ya = (trn[f"{TID}__status_v64"] == "complete").astype(int)
            mi = X.mi_for(meta, feats, {})
            cols = list(feats)                                       # V6.5b ipw() be usable_cols
            if ya.nunique() < 2:
                rec.update(cfg=None, single_class=True)
                recs[name] = rec
                continue
            m = X.LogitPipe(0.1, "l2", mi).fit(trn[cols], ya)
            rec.update(cfg={"C": 0.1, "penalty": "l2"}, n_iter=None, tuned=False, tuning_source="fixed (V6.5b ipw())",
                       train_rows=int(len(trn)), train_available_share=P.r4(ya.mean()), target="status_v64 == complete",
                       train_cohorts=sorted(map(int, trn.year.unique())))
        else:
            mi = X.mi_for(meta, feats, {})
            if tsrc == "own":
                t0 = X.tune(algo, feats, inner_tr, inner_va, TID, mi)
                tuned[algo] = t0
            else:
                t0 = tuned[tsrc]
            if not t0["tuned"]:
                raise AssertionError(f"{name}: vidinė validacija neįvyko ({t0.get('reason')}) – registruota procedūra reikalauja derinimo")
            cols = X.usable_cols(tr[feats])
            m = X.fit_final(algo, t0["cfg"], t0["n_iter"], tr[cols], y, mi)
            rec.update(cfg=t0["cfg"], n_iter=t0["n_iter"], tuned=True, tuning_source="own (V6.5b tune)" if tsrc == "own" else f"{tsrc} pirminio",
                       train_rows=int(len(tr)), train_pos=int(y.sum()))
            if tsrc == "own":
                rec["tuning"] = {k: t0[k] for k in ("trials", "inner_train_cohorts", "inner_val_cohort")}
        b, fmt = serialize(rec["algo"], m)
        p = m.predict_proba(chk[cols])[:, 1]
        rec.update(features=list(cols), features_sha256=P.canonical_sha(list(cols)), dropped_all_nan=sorted(set(feats) - set(cols)),
                   missing_indicators=list(mi), format=fmt, model_sha256=sha_bytes(b), model_bytes=len(b),
                   check_rows=int(len(chk)), check_pred_sha256=pred_digest(p))
        if rec["algo"] == "logit":
            rec["params"] = logit_params(m)
        recs[name], blobs[name], preds[name] = rec, (fmt, b), p
    extra = {"pit": pit, "train_rows": int(len(tr)), "train_pos": int(y.sum()), "inner_train_rows": int(len(inner_tr)),
             "inner_val_rows": int(len(inner_va)), "inner_val_pos": int(inner_va[TID].sum()),
             "check_cohort": check_year, "check_keys_sha256": P.canonical_sha(list(zip(chk.cik.astype(int).tolist(), chk.t.astype(str).tolist())))}
    if part == "base":
        signs = {}
        ytr, yrs = tr[TID].astype(int).values, tr.year.values
        rs_tr = {}
        for _, g in tr.groupby("year"):
            for k, v in X.rule_scores(g, FAM).items():
                rs_tr.setdefault(k, []).append(v)
        for k, parts_ in rs_tr.items():
            s_tr = pd.concat(parts_).loc[tr.index].values
            auc = X.wy_auc(ytr, s_tr, yrs)
            signs[k] = {"sign": 1 if auc >= 0.5 else -1, "train_within_year_auc": P.r4(auc),
                        "rule": "kohortos skerspjūvis, trūkstama → kohortos mediana (V6.5b rule_scores)"}
        extra["rule_signs"] = signs
        ciks = sorted(map(int, tr.cik.unique()))
        extra["train_ciks"] = {"n": len(ciks), "sha256": sha_bytes("\n".join(map(str, ciks)).encode()), "list": ciks}
    return recs, blobs, preds, extra


def write_part(work, part, recs, blobs, preds, extra):
    os.makedirs(work, exist_ok=True)
    for name, (fmt, b) in blobs.items():
        open(os.path.join(work, f"{file_slug(name)}.model"), "wb").write(bytes(b))
    np.savez(os.path.join(work, f"devcheck_{part}.npz"), **{file_slug(k): v for k, v in preds.items()})
    json.dump({"part": part, "models": recs, "extra": extra, "env": env_report(), "finished": now()},
              open(os.path.join(work, f"part_{part}.json"), "w"), ensure_ascii=False, indent=1, default=str)


# ---------------------------------------------------------------- V6.5b atkuriamumas (2021 testo metai)
def v65b_check(d, meta, ref_dir):
    """Tas pats E2 kodo kelias su anchor = 2021 turi atkurti V6.5b XGBoost 2021 m. prognozes (pagrindinis + 11 ablacijų)
    ir parinktą konfigūraciją / iteracijas. Tik kūrimo duomenys."""
    ref = pd.read_csv(os.path.join(ref_dir, f"pred_{TID}_xgb.csv.gz"))
    info = json.load(open(os.path.join(ref_dir, f"pred_{TID}_xgb.json")))
    recs, _, preds, _ = fit_part(d, meta, "xgb", anchor=2021, check_year=2021)
    el = X.eligible(d, TID)
    chk = el[el.year == 2021][["cik", "t"]].reset_index(drop=True)
    out = {"ref_run": V65B_REF_RUN, "anchor": 2021, "models": {}}
    t_ref = info["variants"]["main"]["tuning"]["2021"]
    out["tuning_match"] = {"cfg": recs["xgb"]["cfg"] == t_ref["cfg"], "n_iter": recs["xgb"]["n_iter"] == t_ref["n_iter"],
                           "ref_cfg": t_ref["cfg"], "ref_n_iter": t_ref["n_iter"], "e2_cfg": recs["xgb"]["cfg"], "e2_n_iter": recs["xgb"]["n_iter"]}
    for name, p in preds.items():
        var = "main" if name == "xgb" else name.replace("xgb_", "")
        r = ref[(ref.variant == var) & (ref.year == 2021)][["cik", "t", "score"]]
        mm = chk.assign(e2=p).merge(r, on=["cik", "t"], how="outer", indicator=True)
        both = mm[mm._merge == "both"]
        dmax = float(np.max(np.abs(both.e2 - both.score))) if len(both) else None
        # XGBoost prognozės – float32; V6.5b CSV jas įrašė trumpiausiu float32 pavidalu. Todėl lyginama float32 tikslumu (tapatumas),
        # papildomai |Δ| ≤ 1e-6 float64 skalėje.
        f32 = bool(len(both) and np.array_equal(both.e2.to_numpy().astype(np.float32), both.score.to_numpy().astype(np.float32)))
        out["models"][name] = {"rows_e2": int(len(chk)), "rows_ref": int(len(r)), "matched": int(len(both)), "max_abs_diff": dmax,
                               "float32_identical": f32,
                               "ok": bool(len(both) == len(chk) == len(r) and f32 and dmax is not None and dmax <= CSV_TOL)}
    out["all_ok"] = bool(all(v["ok"] for v in out["models"].values()) and all(out["tuning_match"][k] for k in ("cfg", "n_iter")))
    return out


# ---------------------------------------------------------------- užšaldymas
def load_part(work, part):
    j = json.load(open(os.path.join(work, f"part_{part}.json")))
    z = np.load(os.path.join(work, f"devcheck_{part}.npz"))
    return j, {k: z[k] for k in z.files}


def freeze(d, meta, rep_a, rep_b, check_dir, out_dir=OUT, guard=None, commit=None):
    """Palygina dvi nepriklausomas mokymo kopijas, patikrina perkrovimą, įrašo modelius ir manifestą."""
    el = X.eligible(d, TID)
    chk = el[el.year == CHECK_YEAR]
    os.makedirs(out_dir, exist_ok=True)
    models, checks, extras = {}, {"replicates": {}, "reload": {}}, {}
    for part in PARTS:
        ja, pa = load_part(rep_a, part)
        jb, pb = load_part(rep_b, part)
        extras[part] = ja["extra"]
        for name, ra in ja["models"].items():
            rb = jb["models"][name]
            if ra.get("single_class"):
                models[name] = ra
                continue
            s = file_slug(name)
            ba = open(os.path.join(rep_a, f"{s}.model"), "rb").read()
            bb = open(os.path.join(rep_b, f"{s}.model"), "rb").read()
            dmax = float(np.max(np.abs(pa[s] - pb[s])))
            same_cfg = (ra["cfg"], ra["n_iter"], ra["features"]) == (rb["cfg"], rb["n_iter"], rb["features"])
            checks["replicates"][name] = {"bytes_identical": sha_bytes(ba) == sha_bytes(bb), "max_abs_pred_diff": dmax,
                                          "note": "CatBoost CBM turi atsitiktinį modelio GUID – baitų tapatumas negalimas" if ra["format"] == "catboost_cbm" else None,
                                          "same_cfg_iter_features": same_cfg, "ok": bool(same_cfg and dmax <= REPRO_TOL)}
            m = deserialize(ra["format"], ba)                          # perkrovimas iš išsaugotų baitų
            pr = m.predict_proba(chk[ra["features"]])[:, 1]
            rdiff = float(np.max(np.abs(pr - pa[s])))
            checks["reload"][name] = {"max_abs_diff_vs_in_memory": rdiff, "pred_sha_equal": pred_digest(pr) == ra["check_pred_sha256"],
                                      "ok": bool(rdiff <= REPRO_TOL)}
            gz = gz_bytes(ba)
            fn = f"{s}.{EXT[ra['format']]}.gz"
            open(os.path.join(out_dir, fn), "wb").write(gz)
            models[name] = {**ra, "file": f"{os.path.basename(out_dir)}/{fn}", "file_sha256": sha_bytes(gz)}
    chk_res = json.load(open(os.path.join(check_dir, "v65b_check.json")))
    ciks = extras["base"].pop("train_ciks")
    lst = ciks.pop("list")
    open(os.path.join(out_dir, "train_ciks.txt"), "w").write("\n".join(map(str, lst)) + "\n")
    ciks["file"] = "h1_models/train_ciks.txt"
    ciks["file_sha256"] = sha_bytes(open(os.path.join(out_dir, "train_ciks.txt"), "rb").read())
    pit = extras["xgb"]["pit"]
    e2_scope = {"anchor_2023": all(extras[p]["pit"]["train_cohorts"] and max(extras[p]["pit"]["train_cohorts"]) == TRAIN_MAX_YEAR
                                   and extras[p]["pit"]["inner_val_cohort"] == [INNER_VAL_YEAR]
                                   and max(extras[p]["pit"]["inner_train_cohorts"]) <= INNER_TRAIN_MAX_YEAR for p in PARTS),
                "all_parts_pit_ok": all(extras[p]["pit"]["all_ok"] for p in PARTS)}
    feat_lists = {n: {"features": m["features"], "sha256": m["features_sha256"]} for n, m in models.items() if "features" in m}
    json.dump(feat_lists, open(os.path.join(out_dir, "feature_lists.json"), "w"), ensure_ascii=False, indent=1)
    man = {
        "stage": "H1 E2 – modelių užšaldymas", "created": now(), "code_commit": commit, "owner_approval": OWNER_APPROVAL,
        "e1_commit": E1_COMMIT, "registered_files": REGISTERED, "target": TID,
        "training": {"scheme": "S2 A: vienas modelis abiem H1 kohortoms (2023-12-31, 2024-12-31)", "anchor_test_date": f"{ANCHOR}-12-31",
                     "train_cohorts": pit["train_cohorts"], "inner_train_cohorts": pit["inner_train_cohorts"],
                     "inner_val_cohort": pit["inner_val_cohort"], **{k: extras["xgb"][k] for k in
                                                                     ("train_rows", "train_pos", "inner_train_rows", "inner_val_rows", "inner_val_pos")},
                     "seed": X.SEED, "threads": X.THREADS, "es_max": X.ES_MAX, "es_patience": X.ES_PATIENCE, "grid_xgb": X.GRIDS["xgb"]},
        "models": models, "rule_baselines": extras["base"]["rule_signs"], "train_ciks": ciks,
        "feature_lists_file": "h1_models/feature_lists.json",
        "feature_lists_file_sha256": sha_bytes(open(os.path.join(out_dir, "feature_lists.json"), "rb").read()),
        "env": {"rep_a": json.load(open(os.path.join(rep_a, "part_xgb.json")))["env"], "freeze": env_report()},
        "checks": {"pit": pit, "e2_scope": e2_scope, "replicates_all_ok": all(v["ok"] for v in checks["replicates"].values()),
                   "reload_all_ok": all(v["ok"] for v in checks["reload"].values()), "v65b_reproduction_all_ok": chk_res["all_ok"],
                   "replicates": checks["replicates"], "reload": checks["reload"], "v65b_reproduction": chk_res,
                   "check_cohort": CHECK_YEAR, "check_keys_sha256": extras["xgb"]["check_keys_sha256"]},
        "not_done": ["E3 (H1 požymiai / būsenos) – nevykdyta", "E4 (H1 atvėrimas) – nevykdyta", "H1 prognozės neskaičiuotos"],
    }
    if guard is not None:
        man["checks"]["guard"] = {"opened_files": len(set(guard.opened)), "sealed_opened": [p for p in set(guard.opened) if is_sealed(p)]}
    man["checks"]["all_ok"] = bool(all(e2_scope.values()) and man["checks"]["replicates_all_ok"] and man["checks"]["reload_all_ok"]
                                   and chk_res["all_ok"] and not man["checks"].get("guard", {}).get("sealed_opened"))
    json.dump(man, open(os.path.join(out_dir, "e2_manifest.json"), "w"), ensure_ascii=False, indent=1, default=str)
    return man


# ---------------------------------------------------------------- SHA ir aplinka
def sha_report():
    rep = X.sha_report()
    rep["registered_e1"] = {p: {"expected": s, "actual": V.sha256(p)} for p, s in REGISTERED.items()}
    rep["frozen_code"] = {p: {"expected": s, "actual": V.sha256(p)} for p, s in FROZEN_CODE.items()}
    rep["all_match"] = bool(rep["all_match"] and all(v["expected"] == v["actual"] for v in rep["registered_e1"].values())
                            and all(v["expected"] == v["actual"] for v in rep["frozen_code"].values()))
    rep["sealed_dirs_absent"] = {p: not os.path.exists(p) for p in ("out_v6/h1", "work_h1")}
    rep["all_match"] &= all(rep["sealed_dirs_absent"].values())
    return rep


def env_report():
    e = X.env_report()
    try:
        fr = subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True, timeout=120).stdout
    except Exception as ex:                                       # pragma: no cover
        fr = f"klaida: {ex}"
    e["pip_freeze_sha256"] = sha_bytes(fr.encode())
    e["pip_freeze"] = sorted(fr.split())
    e["platform_full"] = platform.platform()
    return e


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["train", "v65b_check", "freeze", "sha"])
    ap.add_argument("--part", choices=PARTS)
    ap.add_argument("--work")
    ap.add_argument("--ref")
    ap.add_argument("--rep-a")
    ap.add_argument("--rep-b")
    ap.add_argument("--check")
    ap.add_argument("--out")
    ap.add_argument("--commit")
    a = ap.parse_args(argv)
    with SealedReadGuard() as g:
        if a.cmd == "sha":
            rep = sha_report()
            os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
            json.dump(rep, open(a.out, "w"), indent=1)
            print("SHA", "OK" if rep["all_match"] else "NESUTAMPA")
            return 0 if rep["all_match"] else 1
        meta = X.feature_meta()
        d = X.load_data(meta=meta)
        if a.cmd == "train":
            recs, blobs, preds, extra = fit_part(d, meta, a.part)
            write_part(a.work, a.part, recs, blobs, preds, extra)
            for n, r in recs.items():
                print(n, r.get("cfg"), r.get("n_iter"), r.get("model_sha256", "")[:12], flush=True)
        elif a.cmd == "v65b_check":
            res = v65b_check(d, meta, a.ref)
            os.makedirs(a.work, exist_ok=True)
            json.dump(res, open(os.path.join(a.work, "v65b_check.json"), "w"), indent=1)
            print("V6.5b atkuriamumas", "OK" if res["all_ok"] else "NESUTAMPA")
        else:
            man = freeze(d, meta, a.rep_a, a.rep_b, a.check, guard=g, commit=a.commit)
            print("E2 patikros", "OK" if man["checks"]["all_ok"] else "NEPRAĖJO")
            return 0 if man["checks"]["all_ok"] else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
