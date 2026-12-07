"""V6.5a – diagnostinis etiketės buvimo zondas (savininko patvirtinta 2026-12-07). NE investavimo modelis: prognozuoja tik tai,
ar V6.3 etiketė žinoma (ir kodėl nežinoma), iš PIT požymių datai t. Nenaudojamas jokiame reitinge ar kaip požymis.

  python -m v6.probe_v65a     # → out_v6/stage5/probe_v65a.json; papildo out_v6/experiment_log_v6.jsonl

Mechanizmai (tinkamos eilutės – be finansų, dydžio, bazės filtrų ir nepasibaigusių langų):
  avail – 1 = etiketė žinoma (complete), 0 = nežinoma dėl bet kokios priežasties;
  exit  – tarp complete ir išėjimo būsenų: 1 = išėjo lange (acquired/bankrupt/private/delisted_other/unknown);
  acq   – tarp complete ir acquired_unknown: 1 = įsigyta;
  data  – tarp complete ir duomenų trūkumo (data_missing, base_stale, data_missing_base): 1 = trūksta duomenų.
Įmonės lygio zondai (be laiko): priced (kainų buvimas datai t), survival (listinguota šiandien) – GroupKFold pagal įmonę.
Padalijimai: walk-forward su patvirtintu embargo (horizontas + 1 m.); jautrumas – be testo įmonių mokyme.
Hiperparametrai fiksuoti (be derinimo). Visi eksperimentai (ir nesėkmingi) – papildomame žurnale.
"""
import datetime as dt
import hashlib
import json
import os
import sys
import traceback

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GroupKFold

from . import profile as P
from . import validation_v64 as V

OUT = os.path.join(os.getenv("V6_OUT", "out_v6"), "stage5")
LOG = os.path.join(os.getenv("V6_OUT", "out_v6"), "experiment_log_v6.jsonl")
PANEL = os.getenv("V6_PANEL", "work_v6/v62_panel.csv.gz")
PANEL_SHA = "133511da044e7b8262fbb846337d692eedabc54b75d6860972078f18eb6eefe9"
STATES = "out_v6/stage4/targets_v6_states_v64.csv.gz"
STATES_SHA = "cd363aa6bf365abf15ce5925bb73f63e7d0cfc9b76862694751fc25ab227b8d9"
TIDS = ["hg_biz_g12_v1", "hg_biz_g36_v1", "hg_biz_g60_v1", "qv_q12_v1", "qv_q36_v1", "qv_q60_v1", "qv_deterioration36_v1"]
NOT_ELIGIBLE = {"excluded_financial", "below_size_threshold", "size_unknown", "base_too_small", "incomplete_window"}
EXIT = {"acquired_unknown", "bankrupt_exit", "private_exit", "delisted_other_exit", "unknown_exit"}
DATA = {"data_missing", "base_stale", "data_missing_base"}
HGB = dict(max_iter=200, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=50, l2_regularization=1.0, early_stopping=False, random_state=0)
LOGIT = dict(C=0.1, max_iter=3000)
MIN_CLASS = 20
FORBIDDEN_FEATURES = {"priced", "listed_now", "tic", "status_now"}
r4 = P.r4


def mech_frame(d, tid, mech):
    st = d[f"{tid}__status_v64"]
    e = d[~d[f"{tid}__status"].isin(NOT_ELIGIBLE)].copy()
    s = st.loc[e.index]
    if mech == "avail":
        y = (s == "complete").astype(int)
    elif mech == "exit":
        e, s = e[s.isin(EXIT | {"complete"})], s[s.isin(EXIT | {"complete"})]
        y = s.isin(EXIT).astype(int)
    elif mech == "acq":
        e, s = e[s.isin({"acquired_unknown", "complete"})], s[s.isin({"acquired_unknown", "complete"})]
        y = (s == "acquired_unknown").astype(int)
    elif mech == "data":
        e, s = e[s.isin(DATA | {"complete"})], s[s.isin(DATA | {"complete"})]
        y = s.isin(DATA).astype(int)
    e = e.copy()
    e["_y"] = y.values
    return e


class Logit:
    """Winsorizavimas (mokymo 1–99 %), mediana + trūkumo indikatoriai, standartizavimas, L2 logit."""
    def fit(self, X, y):
        X = X.astype(float)
        self.lo, self.hi = X.quantile(0.01), X.quantile(0.99)
        Xc = X.clip(self.lo, self.hi, axis=1)
        self.med = Xc.median()
        self.ind = [c for c in X if X[c].isna().any()]
        Z = self._z(Xc, fit=True)
        self.m = LogisticRegression(**LOGIT).fit(Z, y)
        return self

    def _z(self, Xc, fit=False):
        Z = pd.concat([Xc.fillna(self.med).fillna(0.0), Xc[self.ind].isna().astype(float).add_suffix("__miss")], axis=1)
        if fit:
            self.mu, self.sd = Z.mean(), Z.std().replace(0, 1).fillna(1)
        return ((Z - self.mu) / self.sd).values

    def predict_proba(self, X):
        return self.m.predict_proba(self._z(X.astype(float).clip(self.lo, self.hi, axis=1)))


def wy_auc(y, s, years):
    """Metų viduje AUC (svertinis pagal n) – pagrindinė metrika: pašalina metų lygio prognozių ir dažnių poslinkius."""
    num = den = 0.0
    for yr in np.unique(years):
        m = years == yr
        if 0 < y[m].sum() < m.sum():
            num += roc_auc_score(y[m], s[m]) * m.sum()
            den += m.sum()
    return num / den if den else None


def metrics(y, s, years=None):
    y, s = np.asarray(y), np.asarray(s, dtype=float)
    if len(set(y)) < 2:
        return {"n": int(len(y)), "pos": int(y.sum()), "auc": None, "pr_auc": None}
    out = {"n": int(len(y)), "pos": int(y.sum()), "prevalence": r4(y.mean()), "auc": r4(roc_auc_score(y, s)), "pr_auc": r4(average_precision_score(y, s))}
    if years is not None:
        out["auc_within_year"] = r4(wy_auc(y, s, np.asarray(years)))
    return out


def baselines(tr, te, feats):
    """Paprasti etalonai: trūkstamų požymių skaičius, dydis, geriausias vienmatis požymis (renkamas TIK mokymo aibėje)."""
    out = {}
    mc_tr, mc_te = -tr[feats].isna().sum(axis=1), -te[feats].isna().sum(axis=1)
    sgn = 1 if (wy_auc(tr._y.values, mc_tr.values, tr.year.values) or 0.5) >= 0.5 else -1
    out["missing_count"] = sgn * mc_te.values
    lp_tr = tr.log_public_float.fillna(tr.log_public_float.median())
    sgn = 1 if (wy_auc(tr._y.values, lp_tr.values, tr.year.values) or 0.5) >= 0.5 else -1
    out["size_log_public_float"] = sgn * te.log_public_float.fillna(tr.log_public_float.median()).values
    best, best_a, best_s = None, 0.5, 1
    ty, tyr = tr._y.values, tr.year.values
    for f in feats:
        x = tr[f].fillna(tr[f].median())
        if x.nunique() < 2:
            continue
        a = wy_auc(ty, x.values, tyr)
        if a is None:
            continue
        if max(a, 1 - a) > best_a:
            best, best_a, best_s = f, max(a, 1 - a), (1 if a >= 0.5 else -1)
    out["best_univariate_train"] = best_s * te[best].fillna(tr[best].median()).values if best else np.zeros(len(te))
    return out, best


def log_exp(rec):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False, sort_keys=True, default=str) + "\n")


def hgb_features(tr, feats):
    """Požymiai, turintys bent vieną reikšmę mokymo imtyje (sprendžiama tik iš mokymo duomenų)."""
    return [c for c in feats if tr[c].notna().any()]


def walk_forward_probe(d, tid, mech, feats, commit, fs_sha, company_disjoint=False):
    E = V.embargo_years(tid)
    h = V.load_config()["targets"][tid]["horizon_months"]
    x = mech_frame(d, tid, mech)
    preds = {k: [] for k in ("hgb", "logit", "missing_count", "size_log_public_float", "best_univariate_train")}
    ys, yrs, idx, folds, best_feats = [], [], [], [], {}
    for Y in range(2014, 2022):
        tr, te = x[x.year <= Y - E], x[x.year == Y]
        if company_disjoint:
            tr = tr[~tr.cik.isin(set(te.cik))]
        # etiketės buvimo būsena žinoma tik po t + h + 120 d.: tikrinama, kad mokymo būsenos žinomos iki testo datos
        known = pd.to_datetime(tr.t) + pd.DateOffset(months=h) + pd.Timedelta(days=120)
        if len(tr) and known.max() > pd.Timestamp(f"{Y}-12-31"):
            raise V.EmbargoViolation(f"{tid}/{mech}: mokymo būsena žinoma po testo datos")
        if tr._y.sum() < MIN_CLASS or (len(tr) - tr._y.sum()) < MIN_CLASS or te._y.nunique() < 2 or tr.year.nunique() < 2:
            continue
        # v2 apsauga: sklearn 1.9 HGB lūžta, kai mokymo stulpelis visas NaN (įmonių atskyrimas QV tiksluose) – toks stulpelis
        # mokyme neinformatyvus, todėl praleidžiamas; jei tokių nėra, rezultatas identiškas v1
        hf = hgb_features(tr, feats)
        m1 = HistGradientBoostingClassifier(**HGB).fit(tr[hf], tr._y)
        preds["hgb"].append(m1.predict_proba(te[hf])[:, 1])
        if not company_disjoint:
            m2 = Logit().fit(tr[feats], tr._y)
            preds["logit"].append(m2.predict_proba(te[feats])[:, 1])
            b, bf = baselines(tr, te, feats)
            for k, v in b.items():
                preds[k].append(v)
            best_feats[int(Y)] = bf
        ys.append(te._y.values)
        yrs.append(te.year.values)
        idx.append(te.index.values)
        folds.append({"test_year": int(Y), "train_rows": int(len(tr)), "train_pos": int(tr._y.sum()), "test_rows": int(len(te)),
                      "test_pos": int(te._y.sum()), "train_cohorts": sorted(map(int, tr.year.unique())),
                      "hgb_dropped_all_nan": sorted(set(feats) - set(hf))})
    if not ys:
        return {"status": "skipped", "reason": "nepakanka klasių ar metų", "rows": int(len(x)), "pos": int(x._y.sum())}
    y, yr, ix = np.concatenate(ys), np.concatenate(yrs), np.concatenate(idx)
    res = {"status": "ok", "folds": folds, "rows": int(len(x)), "pos": int(x._y.sum()), "best_univariate_by_year": best_feats, "models": {}}
    for k, v in preds.items():
        if v:
            res["models"][k] = metrics(y, np.concatenate(v), yr)
    # įmonių klasterių bootstrap: HGB AUC − geriausias etalonas
    if not company_disjoint:
        s_h = np.concatenate(preds["hgb"])
        base_keys = ["missing_count", "size_log_public_float", "best_univariate_train"]
        best_b = max(base_keys, key=lambda k: res["models"][k].get("auc_within_year") or 0)
        s_b = np.concatenate(preds[best_b])
        ciks = d.loc[ix, "cik"].values
        diffs = []
        for bi in V.group_bootstrap(ciks, n=300, seed=7):
            a, b = wy_auc(y[bi], s_h[bi], yr[bi]), wy_auc(y[bi], s_b[bi], yr[bi])
            if a is not None and b is not None:
                diffs.append(a - b)
        res["hgb_vs_best_baseline"] = {"baseline": best_b, "metric": "auc_within_year",
                                       "delta_auc": r4(res["models"]["hgb"]["auc_within_year"] - res["models"][best_b]["auc_within_year"]),
                                       "ci95": [r4(np.quantile(diffs, .025)), r4(np.quantile(diffs, .975))] if diffs else None,
                                       "bootstrap": "įmonių klasteriai, 300"}
        sub = {}
        te_all = d.loc[ix]
        for col in ("priced", "pfq", "sector_hist", "year"):
            g = {}
            for k, m in te_all.groupby(col, dropna=False).groups.items():
                pos = np.isin(ix, m)
                yy = y[pos]
                if yy.sum() >= 10 and (len(yy) - yy.sum()) >= 10:
                    g[str(k)] = {"n": int(pos.sum()), "pos": int(yy.sum()), "auc_hgb": r4(roc_auc_score(yy, s_h[pos])),
                                 "auc_hgb_within_year": r4(wy_auc(yy, s_h[pos], yr[pos])),
                                 "auc_best_baseline": r4(roc_auc_score(yy, s_b[pos])), "auc_best_baseline_within_year": r4(wy_auc(yy, s_b[pos], yr[pos]))}
            sub[col] = g
        res["subgroups"] = sub
        res["oof_ix"], res["oof_hgb"] = ix.tolist(), s_h.tolist()
    return res


def company_probe(d, label, feats):
    x = d[d[label].notna()].copy()
    x["_y"] = x[label].astype(int)
    oof_h, oof_l = np.zeros(len(x)), np.zeros(len(x))
    for tr_i, te_i in GroupKFold(n_splits=5).split(x, x._y, groups=x.cik):
        tr, te = x.iloc[tr_i], x.iloc[te_i]
        oof_h[te_i] = HistGradientBoostingClassifier(**HGB).fit(tr[feats], tr._y).predict_proba(te[feats])[:, 1]
        oof_l[te_i] = Logit().fit(tr[feats], tr._y).predict_proba(te[feats])[:, 1]
    mc = -x[feats].isna().sum(axis=1).values
    return {"rows": int(len(x)), "pos": int(x._y.sum()), "split": "GroupKFold(5) pagal įmonę",
            "models": {"hgb": metrics(x._y, oof_h, x.year.values), "logit": metrics(x._y, oof_l, x.year.values),
                       "missing_count": metrics(x._y, mc if roc_auc_score(x._y, mc) >= .5 else -mc, x.year.values)}}


def importance(d, tid, feats, n_top=12):
    """Mechanizmo „avail“ HGB permutacinė svarba paskutiniame walk-forward testo metais (tik diagnostikai)."""
    from sklearn.inspection import permutation_importance
    E = V.embargo_years(tid)
    x = mech_frame(d, tid, "avail")
    Y = int(x.year.max())
    tr, te = x[x.year <= Y - E], x[x.year == Y]
    if tr._y.nunique() < 2 or te._y.nunique() < 2:
        return None
    m = HistGradientBoostingClassifier(**HGB).fit(tr[feats], tr._y)
    pi = permutation_importance(m, te[feats], te._y, scoring="roc_auc", n_repeats=3, random_state=0)
    o = np.argsort(-pi.importances_mean)[:n_top]
    return {"test_year": Y, "top": [(feats[i], r4(pi.importances_mean[i])) for i in o]}


RERUN_V2 = ["qv_q36_v1|avail|company_disjoint", "qv_q60_v1|avail|company_disjoint", "qv_deterioration36_v1|avail|company_disjoint"]


def main():
    rerun = "--rerun-v2" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    commit = os.popen("git rev-parse HEAD").read().strip()
    T = V.load_targets()
    if V.sha256(PANEL) != PANEL_SHA or V.sha256(STATES) != STATES_SHA:
        raise ValueError("lentelės arba būsenų SHA nesutampa")
    fs = json.load(open("out_v6/stage2/feature_set_v6.json"))
    feats = list(fs["sets"]["fund_v6_tree"])
    assert not (set(feats) & (FORBIDDEN_FEATURES | set(TIDS))), "draudžiami požymiai"
    panel = pd.read_csv(PANEL, low_memory=False)
    St = pd.read_csv(STATES, low_memory=False)
    d = T.merge(St.drop(columns=["year"]), on=["cik", "t"], validate="1:1").merge(
        panel[["cik", "t", "pfq", "sector_hist", "listed_now"] + feats], on=["cik", "t"], validate="1:1")
    d = d.reset_index(drop=True)
    assert d.year.between(2012, 2021).all()
    res = {"stage": "V6.5a", "purpose": "diagnostinis etiketės buvimo zondas – ne investavimo modelis", "code_commit": commit,
           "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "feature_set": "fund_v6_tree", "n_features": len(feats),
           "feature_set_sha": fs["sha256"], "targets_sha": V.TARGETS_V63_SHA, "states_sha": STATES_SHA, "hgb": HGB, "logit": LOGIT,
           "probes": {}, "company_probes": {}, "importance": {}}
    for tid in TIDS:
        for mech in ("avail", "exit", "acq", "data"):
            for cd in (False, True):
                if cd and mech != "avail":
                    continue
                key = f"{tid}|{mech}|{'company_disjoint' if cd else 'walk_forward'}"
                if rerun:
                    if key not in RERUN_V2:
                        continue
                    key += "|v2_allnan_guard"         # naujas eksperimentas; nesėkmingas v1 įrašas žurnale paliekamas
                rec = {"exp_id": hashlib.sha256((key + commit).encode()).hexdigest()[:12], "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
                       "stage": "V6.5a", "task": "label_availability_probe", "target": tid, "mechanism": mech,
                       "split": "walk_forward_embargo_v64" + ("_company_disjoint" if cd else ""), "code_commit": commit,
                       "feature_set_sha": fs["sha256"], "models": ["hgb"] if cd else ["hgb", "logit", "baselines"], "config": {"hgb": HGB, "logit": LOGIT}}
                try:
                    r = walk_forward_probe(d, tid, mech, feats, commit, fs["sha256"], cd)
                    r.pop("oof_ix", None)                 # įmonių lygio prognozės nesaugomos (ne investavimo įvestis)
                    r.pop("oof_hgb", None)
                    res["probes"][key] = r
                    rec.update(status=r["status"], metrics=r.get("models"), delta=r.get("hgb_vs_best_baseline"))
                except Exception as e:
                    res["probes"][key] = {"status": "failed", "error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc()[-1500:]}
                    rec.update(status="failed", error=f"{type(e).__name__}: {e}")
                log_exp(rec)
                print(key, rec["status"], flush=True)
    if rerun:
        res["rerun_of"] = RERUN_V2
        res["rerun_reason"] = "v1: ValueError HGB, kai mokymo stulpelis visas NaN; v2: tokie stulpeliai praleidžiami"
        json.dump(res, open(os.path.join(OUT, "probe_v65a_rerun_v2.json"), "w"), ensure_ascii=False, indent=1, default=str)
        print("baigta (v2)")
        return 0
    for lab in ("priced", "listed_now"):
        key = f"company|{lab}"
        rec = {"exp_id": hashlib.sha256((key + commit).encode()).hexdigest()[:12], "ts": dt.datetime.now(dt.timezone.utc).isoformat(), "stage": "V6.5a",
               "task": "selection_probe", "target": lab, "split": "GroupKFold5_company", "code_commit": commit, "feature_set_sha": fs["sha256"],
               "config": {"hgb": HGB, "logit": LOGIT}}
        try:
            r = company_probe(d, lab, feats)
            res["company_probes"][lab] = r
            rec.update(status="ok", metrics=r["models"])
        except Exception as e:
            res["company_probes"][lab] = {"status": "failed", "error": str(e)}
            rec.update(status="failed", error=str(e))
        log_exp(rec)
    for tid in TIDS:
        try:
            res["importance"][tid] = importance(d, tid, feats)
        except Exception as e:
            res["importance"][tid] = {"status": "failed", "error": str(e)}
    json.dump(res, open(os.path.join(OUT, "probe_v65a.json"), "w"), ensure_ascii=False, indent=1, default=str)
    print("baigta")
    return 0


if __name__ == "__main__":
    sys.exit(main())
