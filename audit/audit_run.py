"""InvestAI multibagger modelio AUDITAS (tik skaitymas ir matavimas).

Šis skriptas NEKEIČIA jokio esamo kodo, modelio parametrų ar duomenų failų:
  - importuoja esamus modulius (mb_data, mb_score, mb_model, mb_run) tokius, kokie yra;
  - parsisiunčia tuos pačius šaltinius (SEC companyfacts.zip, SEC company_tickers_exchange.json, Yahoo kainos);
  - perskaičiuoja deklaruotus rodiklius ir papildomus diagnostinius rodiklius;
  - rezultatus spausdina žurnale (JSON eilutė „AUDIT_JSON“) ir įrašo į audit_out/.
Diagnostiniai pertestavimai (pvz. su „embargo“) naudoja TĄ PATĮ modelį ir TUOS PAČIUS parametrus – nieko nederinant.
Viešame žurnale spausdinami tik agreguoti skaičiai (be dabartinių kandidatų).
"""
import datetime as dt
import json
import math
import os
import random
import sys
import time
import zipfile
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd

import mb_data as MD
import mb_model as MM
import mb_run as MR
import mb_score as MS

OUT = "audit_out"
WORK = os.getenv("MB_WORK", "mb_work")
T0 = time.time()
R = {"generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")}


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


def wilson(k, n, z=1.96):
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 4), round(c + h, 4)]


def rnd(x, k=4):
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return None
    return round(float(x), k)


# ------------------------------------------------------------------ 1. Duomenys (tas pats kelias kaip mb_run.main)
def load_all():
    os.makedirs(WORK, exist_ok=True)
    uni = MD.universe()
    zp = os.path.join(WORK, "companyfacts.zip")
    if not os.path.exists(zp):
        log("SEC companyfacts.zip atsisiuntimas…")
        MD.download_zip(zp)
    R["zip_gb"] = rnd(os.path.getsize(zp) / 1e9, 2)
    facts = MD.build_facts(zp, [c for c, *_ in uni], os.path.join(WORK, "facts.json.gz"))
    tickers = [t for c, t, *_ in uni if str(c) in facts]
    prices = MD.monthly_prices(["SPY"] + tickers)
    spy = prices.pop("SPY", None)
    log(f"visata {len(uni)}, XBRL {len(facts)}, kainos {len(prices)}")
    return uni, zp, facts, prices, spy


# ------------------------------------------------------------------ 2. Duomenų kokybė
def data_quality(uni, facts, prices, df):
    q = {}
    q["universe_current_listed"] = len(uni)
    q["universe_by_exchange"] = dict(Counter(ex for *_, ex in uni))
    q["with_xbrl_series"] = len(facts)
    q["with_prices"] = len(prices)
    q["rows_total"] = int(len(df))
    q["unique_companies_in_rows"] = int(df.tic.nunique())
    q["features_per_row"] = len(MM.FEATS) + 6
    q["feature_names"] = MM.FEATS
    q["duplicates_t_ticker"] = int(df.duplicated(["t", "tic"]).sum())
    by = df.groupby("t")
    q["per_year"] = {t: {"n": int(len(g)), "pos_3x_3y": int((g.r3 >= 3).sum()), "rate_3x_3y": rnd((g.r3 >= 3).mean()),
                         "pos_max5x_5y": int((g.m5 >= 5).sum()), "pos_max10x_5y": int((g.m5 >= 10).sum()),
                         "n_with_5y": int(g.m5.notna().sum()), "median_r3": rnd(g.r3.median()),
                         "share_r3_below_0_1": rnd((g.r3 < 0.1).mean())} for t, g in by}
    q["pos_3x_total"] = int((df.r3 >= 3).sum())
    q["neg_3x_total"] = int((df.r3 < 3).sum())
    q["share_r3_below_0_1_total"] = rnd((df.r3 < 0.1).mean())
    q["missing_pct"] = {c: rnd(df[c].isna().mean() * 100, 2) for c in MM.FEATS}
    q["missing_pct_by_year"] = {c: {t: rnd(g[c].isna().mean() * 100, 1) for t, g in by} for c in MM.FEATS}
    bins = [0, 100e6, 300e6, 1e9, 2e9, 10e9, 1e15]
    labs = ["<100M", "100-300M", "300M-1B", "1-2B", "2-10B", ">10B"]
    cut = pd.cut(df.mcap, bins, labels=labs)
    q["mcap_buckets"] = {str(k): {"n": int(v.size), "rate_3x": rnd((v >= 3).mean())} for k, v in df.r3.groupby(cut, observed=False)}
    # įmonės, kurios atsiranda tik vėlesniais metais (IPO / XBRL pradžia), ir kurių pradžia „vėluoja“
    first = df.groupby("tic").t.min()
    q["companies_by_first_year"] = {k: int(v) for k, v in first.value_counts().sort_index().items()}
    q["sector_data_available"] = False
    return q


# ------------------------------------------------------------------ 3. Išgyvenusiųjų šališkumas (visas companyfacts.zip)
def _scan_one(args):
    zp, names = args
    import orjson
    rev_tags = MD.DURATION["rev"]
    out = []
    with zipfile.ZipFile(zp) as z:
        for name in names:
            try:
                j = orjson.loads(z.read(name))
            except Exception:
                continue
            g = (j.get("facts") or {}).get("us-gaap") or {}
            last = ""
            early_rev = 0.0
            dei = (j.get("facts") or {}).get("dei") or {}
            # paskutinė ataskaita: viršelio (dei) faktai yra kiekvienoje 10-K/10-Q + pajamų žymos
            nodes = [(t, n) for t, n in dei.items()] + [(t, g[t]) for t in rev_tags if t in g]
            for tag, node in nodes:
                for unit, arr in (node.get("units") or {}).items():
                    for f in arr:
                        fd = f.get("filed") or ""
                        if f.get("form") in MD.FORMS and fd > last:
                            last = fd
                        if tag in rev_tags and unit == "USD" and f.get("form") == "10-K" and "2012-01-01" <= fd <= "2016-12-31":
                            s, e = f.get("start"), f.get("end")
                            if s and e:
                                try:
                                    if 350 <= (dt.date.fromisoformat(e) - dt.date.fromisoformat(s)).days <= 380:
                                        early_rev = max(early_rev, float(f.get("val") or 0))
                                except Exception:
                                    pass
            if early_rev > 0:
                out.append((int(name[3:13]), early_rev, last))
    return out


def survivorship(zp, uni, facts, df):
    from multiprocessing import Pool
    with zipfile.ZipFile(zp) as z:
        names = [n for n in z.namelist() if n.startswith("CIK") and n.endswith(".json")]
    chunks = [names[i::4] for i in range(4)]
    with Pool(4) as p:
        res = [r for part in p.map(_scan_one, [(zp, c) for c in chunks]) for r in part]
    cur = {c for c, *_ in uni}
    s = {"companies_in_zip": len(names)}
    a = [(c, rv, last) for c, rv, last in res if rv >= 10e6]
    s["filed_10K_revenue_ge_10M_in_2012_2016"] = len(a)
    inu = [x for x in a if x[0] in cur]
    out = [x for x in a if x[0] not in cur]
    s["of_which_in_current_universe"] = len(inu)
    s["of_which_missing_from_universe"] = len(out)
    s["missing_share"] = rnd(len(out) / len(a)) if a else None
    stop = Counter((x[2] or "")[:4] for x in out)
    s["missing_by_last_filing_year"] = dict(sorted(stop.items()))
    s["missing_still_filing_2025_plus"] = sum(1 for x in out if (x[2] or "") >= "2025-01-01")
    s["missing_stopped_filing_before_2025"] = sum(1 for x in out if (x[2] or "") < "2025-01-01")
    # eilučių skaičius 2012 m. lyginant su tuo metu ataskaitas teikusiomis įmonėmis
    s["rows_2012_snapshot"] = int((df.t == "2012-12-31").sum())
    s["note"] = ("Visata = šiandien Nasdaq/NYSE listinguojamos įmonės (SEC company_tickers_exchange.json). "
                 "Įmonės, kurios 2012–2021 m. bankrutavo, buvo įsigytos, perkeltos į OTC ar išregistruotos, į testą nepatenka.")
    return s


# ------------------------------------------------------------------ 4. Taškinio laiko (point-in-time) patikra
def _truncate(s, t):
    ts = t.isoformat()
    return {sec: {k: [x for x in v if x[2] <= ts] for k, v in s[sec].items()} for sec in ("ttm", "q", "inst")}


def pit_check(facts, prices, uni, spy, n=600):
    random.seed(7)
    pool = [(c, t) for c, t, *_ in uni if str(c) in facts and t in prices]
    sample = random.sample(pool, min(n, len(pool)))
    keys = ["rev", "rev_g", "gm", "roa", "fcf", "bm", "ebitda_g", "asset_g", "dilution", "rnd_int", "accel", "gm_up", "mcap"]
    checked, mismatch = 0, 0
    for c, tic in sample:
        t = random.choice(MR.SNAPSHOTS)
        s = facts[str(c)]
        try:
            a = MS.features(s, prices[tic], t, spy)
            b = MS.features(_truncate(s, t), prices[tic], t, spy)
        except Exception:
            continue
        if not a or not b:
            continue
        checked += 1
        for k in keys:
            x, y = a.get(k), b.get(k)
            if (x is None) != (y is None) or (x is not None and abs(float(x) - float(y)) > 1e-9 * max(1, abs(float(x)))):
                mismatch += 1
                break
    return {"rows_checked": checked, "rows_with_any_difference": mismatch,
            "method": "Rodikliai perskaičiuoti iš duomenų, kuriuose palikti tik iki t pateikti faktai (filed ≤ t); lyginama su įprastu skaičiavimu."}


def price_checks(prices, spy):
    import yfinance as yf
    out = {}
    # a) mėnesinės eilutės data ir uždarymo kaina: ar gruodžio eilutė = paskutinė gruodžio prekybos diena?
    d = yf.download("SPY", start="2016-11-25", end="2017-01-10", interval="1d", auto_adjust=True, progress=False)
    m = spy.loc["2016-12-01":"2016-12-31"]
    dc = d["Close"].squeeze()
    out["spy_monthly_index_dec2016"] = str(m.index[0].date()) if len(m) else None
    out["spy_monthly_close_dec2016"] = rnd(float(m.close.iloc[0]), 4) if len(m) else None
    out["spy_daily_close_2016_12_30"] = rnd(float(dc.loc["2016-12-30"]), 4)
    out["spy_daily_close_2017_01_03"] = rnd(float(dc.loc["2017-01-03"]), 4)
    # b) dividendų korekcija: kiek auto_adjust=True kainos mažesnės už tikras (be dividendų korekcijos) – 150 akcijų imtis
    random.seed(11)
    tick = random.sample(sorted(prices), min(150, len(prices)))
    raw = yf.download(tick, period="max", interval="1mo", actions=True, auto_adjust=False, group_by="ticker", progress=False, threads=True)
    ratios = defaultdict(list)
    for tc in tick:
        try:
            r = raw[tc].dropna(subset=["Close"])
        except Exception:
            continue
        a = prices[tc]
        for t in ("2012-12-31", "2016-12-31", "2021-12-31"):
            ta = a.loc[:t]
            tr = r.loc[:t]
            if len(ta) and len(tr):
                # Close (be dividendų, su skaidymais) vs close (su dividendais ir skaidymais)
                ratios[t].append(float(ta.close.iloc[-1]) / float(tr["Close"].iloc[-1]))
    out["adj_to_unadj_price_ratio_median"] = {t: rnd(float(np.median(v))) for t, v in ratios.items() if v}
    out["adj_to_unadj_price_ratio_p10"] = {t: rnd(float(np.percentile(v, 10))) for t, v in ratios.items() if v}
    out["adj_ratio_sample"] = len(tick)
    return out


# ------------------------------------------------------------------ 5. Modelio vertinimas
def metrics(y, p, t, top_frac=0.1):
    from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
    d = pd.DataFrame({"y": y, "p": p, "t": t})
    o = {"n": int(len(d)), "pos": int(d.y.sum()), "base": rnd(d.y.mean()),
         "roc_auc": rnd(roc_auc_score(d.y, d.p)), "pr_auc": rnd(average_precision_score(d.y, d.p)),
         "brier_raw": rnd(brier_score_loss(d.y, d.p)), "brier_base_rate": rnd(brier_score_loss(d.y, np.full(len(d), d.y.mean())))}
    for k in (10, 30):
        tk = d.groupby("t", group_keys=False).apply(lambda g: g.nlargest(k, "p"))
        o[f"p_at_{k}_per_year"] = rnd(tk.y.mean())
        o[f"hits_at_{k}"] = int(tk.y.sum())
        o[f"n_at_{k}"] = int(len(tk))
        o[f"p_at_{k}_ci95"] = wilson(int(tk.y.sum()), int(len(tk)))
    tp = d.groupby("t", group_keys=False).apply(lambda g: g.nlargest(max(1, int(len(g) * top_frac)), "p"))
    o["top10pct_precision"] = rnd(tp.y.mean())
    o["top10pct_recall"] = rnd(tp.y.sum() / d.y.sum()) if d.y.sum() else None
    o["per_year"] = {}
    for tt, g in d.groupby("t"):
        try:
            au = roc_auc_score(g.y, g.p) if 0 < g.y.sum() < len(g) else None
        except Exception:
            au = None
        top = g.nlargest(30, "p")
        o["per_year"][tt] = {"n": int(len(g)), "base": rnd(g.y.mean()), "auc": rnd(au), "p_at_30": rnd(top.y.mean())}
    return o


def outcome_rates(sel):
    return {"n": int(len(sel)), "x3_3y": rnd((sel.r3 >= 3).mean()), "x5_max_5y": rnd((sel.m5.dropna() >= 5).mean()) if sel.m5.notna().any() else None,
            "x10_max_5y": rnd((sel.m5.dropna() >= 10).mean()) if sel.m5.notna().any() else None,
            "x5_end_5y": rnd((sel.r5.dropna() >= 5).mean()) if sel.r5.notna().any() else None,
            "mean_r3": rnd(sel.r3.mean()), "median_r3": rnd(sel.r3.median()), "lost_half_3y": rnd((sel.r3 <= 0.5).mean())}


def reproduce(df, runs=5):
    """Tiksliai tas pats MM.walk_forward kelis kartus – ar rezultatas stabilus."""
    out = []
    for i in range(runs):
        wf = MM.walk_forward(df, "y3")
        out.append({k: {m: rnd(v[m]) for m in ("auc", "top10pct", "top30", "lift10", "lift30")} for k, v in wf.items()})
    return out


def oos_predictions(df, splits_fn, name):
    """Tas pats modelis/parametrai; grąžina OOS prognozes pagal nurodytus padalijimus."""
    mk = MM._models()[name]
    preds = []
    for tr, te in splits_fn(sorted(df.t.unique())):
        a, b = df[df.t.isin(tr)], df[df.t.isin(te)]
        if not len(a) or not len(b) or a.y3.sum() < 20:
            continue
        Xa, med = MM.matrix(a)
        Xb, _ = MM.matrix(b, med)
        m = mk().fit(Xa, a.y3)
        preds.append(b.assign(p=m.predict_proba(Xb)[:, 1], train_years=",".join(x[:4] for x in tr)))
    return pd.concat(preds) if preds else None


def original_splits(years):
    return [(years[:5], years[5:7]), (years[:7], years[7:])]


def embargo_splits(years):
    # testo metai Y: mokomasi tik iš kohortų, kurių 3 m. rezultatas jau žinomas metų Y pabaigoje (t ≤ Y−3)
    out = []
    for i, y in enumerate(years):
        tr = [x for x in years if int(x[:4]) <= int(y[:4]) - 3]
        if int(y[:4]) >= 2017 and len(tr) >= 2:
            out.append((tr, [y]))
    return out


def evaluate_model(df):
    from sklearn.isotonic import IsotonicRegression
    from sklearn.metrics import brier_score_loss, roc_auc_score
    ev = {}
    ev["reproduce_walk_forward_5x"] = reproduce(df, 5)
    for label, fn in (("original_splits", original_splits), ("embargo_3y", embargo_splits)):
        ev[label] = {}
        for name in ("gbm", "logit"):
            runs = []
            for k in range(5 if name == "gbm" else 1):
                o = oos_predictions(df, fn, name)
                runs.append(o)
            o = runs[0]
            m = metrics(o.y3.values, o.p.values, o.t.values)
            if name == "gbm":
                aucs = [roc_auc_score(r.y3, r.p) for r in runs]
                p30 = [r.groupby("t", group_keys=False).apply(lambda g: g.nlargest(30, "p")).y3.mean() for r in runs]
                m["auc_5runs"] = [rnd(x) for x in aucs]
                m["p_at_30_5runs"] = [rnd(x) for x in p30]
            # kalibracija: izotoninė ant ankstesnio OOS bloko, tikrinama ant vėlesnio (be persidengimo)
            ys = sorted(o.t.unique())
            early, late = o[o.t.isin(ys[: len(ys) // 2])], o[o.t.isin(ys[len(ys) // 2:])]
            if len(early) and len(late) and early.y3.sum():
                iso = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(early.p, early.y3)
                pc = iso.predict(late.p)
                m["brier_calibrated_late"] = rnd(brier_score_loss(late.y3, pc))
                m["brier_base_late"] = rnd(brier_score_loss(late.y3, np.full(len(late), early.y3.mean())))
                dec = pd.qcut(pc, 10, duplicates="drop") if len(set(pc)) > 3 else None
                if dec is not None:
                    m["calibration_late"] = [{"pred": rnd(g.pc.mean()), "obs": rnd(g.y.mean()), "n": int(len(g))}
                                             for _, g in pd.DataFrame({"pc": pc, "y": late.y3.values}).groupby(dec, observed=True)]
            deciles = pd.qcut(o.p.rank(method="first"), 10, labels=False)
            m["raw_prob_deciles"] = [{"dec": int(k) + 1, "pred": rnd(g.p.mean()), "obs": rnd(g.y3.mean()), "n": int(len(g))} for k, g in o.groupby(deciles)]
            top30 = o.groupby("t", group_keys=False).apply(lambda g: g.nlargest(30, "p"))
            top10 = o.groupby("t", group_keys=False).apply(lambda g: g.nlargest(max(1, len(g) // 10), "p"))
            m["outcomes_top30"] = outcome_rates(top30)
            m["outcomes_top10pct"] = outcome_rates(top10)
            m["outcomes_all_test_rows"] = outcome_rates(o)
            m["train_test"] = sorted(set(zip(o.train_years, o.t)))
            ev[label][name] = m
    # Tos pačios įmonės persidengimas: ar testo „3x“ įmonės jau buvo „3x“ mokymo kohortose, kurių laikotarpis persidengia
    ov = []
    for tr, te in original_splits(sorted(df.t.unique())):
        a, b = df[df.t.isin(tr)], df[df.t.isin(te)]
        pos_tr = set(a[a.y3 == 1].tic)
        late_tr = [x for x in tr if int(x[:4]) > int(min(te)[:4]) - 3]     # kohortos, kurių 3 m. langas persidengia su testu
        pos_late = set(a[(a.y3 == 1) & a.t.isin(late_tr)].tic)
        bp, bn = b[b.y3 == 1], b[b.y3 == 0]
        ov.append({"train": [x[:4] for x in tr], "test": [x[:4] for x in te], "overlapping_train_cohorts": [x[:4] for x in late_tr],
                   "test_companies_also_in_train": rnd(b.tic.isin(set(a.tic)).mean()),
                   "test_pos_that_were_pos_in_train": rnd(bp.tic.isin(pos_tr).mean()) if len(bp) else None,
                   "test_neg_that_were_pos_in_train": rnd(bn.tic.isin(pos_tr).mean()) if len(bn) else None,
                   "test_pos_that_were_pos_in_overlapping_train": rnd(bp.tic.isin(pos_late).mean()) if len(bp) else None,
                   "test_neg_that_were_pos_in_overlapping_train": rnd(bn.tic.isin(pos_late).mean()) if len(bn) else None})
    ev["company_overlap"] = ov
    # Vienmatis kiekvieno požymio AUC (2017–2021, be modelio) – „prognozavimo nauda“
    test = df[df.t >= "2017-12-31"]
    train = df[df.t < "2017-12-31"]
    uni = {}
    for c in MM.FEATS:
        res = {}
        for lab, d in (("train_2012_2016", train), ("test_2017_2021", test)):
            x = d[[c, "y3"]].dropna()
            if len(x) > 50 and 0 < x.y3.sum() < len(x):
                a = roc_auc_score(x.y3, x[c])
                res[lab] = rnd(a)
        uni[c] = res
    ev["univariate_auc"] = uni
    # Paprastas palyginimas: tik dydis (mažesnė kapitalizacija = didesnė tikimybė)
    ev["baseline_small_cap_only_test_auc"] = rnd(roc_auc_score(test.y3, -test.log_mcap))
    return ev


def branch_check(df):
    """Taisyklių šakų (value/growth) top30 – kaip mb_run.summarize, bet su pasikliautinais intervalais."""
    out = {}
    for key, col in (("value", "v"), ("growth", "g")):
        d = df.dropna(subset=[col])
        top = pd.concat([g.sort_values(col, ascending=False).head(30) for _, g in d.groupby("t")]) if len(d) else d
        k = int((top.r3 >= 3).sum())
        out[key] = {"eligible": int(len(d)), "top30_n": int(len(top)), "top30_hits": k, "top30_rate": rnd(k / len(top)) if len(top) else None,
                    "ci95": wilson(k, len(top)), "base": rnd((df.r3 >= 3).mean()), "outcomes": outcome_rates(top)}
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    uni, zp, facts, prices, spy = load_all()
    df = MR.evaluate(facts, prices, uni, spy)
    df["y3"] = (df.r3 >= 3).astype(int)
    log("eilučių:", len(df))
    R["data_quality"] = data_quality(uni, facts, prices, df)
    log("duomenų kokybė – baigta")
    R["point_in_time"] = pit_check(facts, prices, uni, spy)
    log("PIT:", R["point_in_time"])
    try:
        R["price_checks"] = price_checks(prices, spy)
    except Exception as e:
        R["price_checks"] = {"error": str(e)[:200]}
    log("kainos:", R["price_checks"])
    import sklearn
    R["env"] = {"sklearn": sklearn.__version__, "pandas": pd.__version__, "python": sys.version.split()[0],
                "train_rows_split1": int(df.t.isin(sorted(df.t.unique())[:5]).sum()),
                "train_rows_split2": int(df.t.isin(sorted(df.t.unique())[:7]).sum()),
                "hgb_early_stopping_auto_threshold": 10000}
    R["model"] = evaluate_model(df)
    log("modelis – baigta")
    R["rule_branches"] = branch_check(df)
    try:
        R["survivorship"] = survivorship(zp, uni, facts, df)
    except Exception as e:
        R["survivorship"] = {"error": str(e)[:300]}
    log("išgyvenusieji:", R["survivorship"])
    R["runtime_s"] = int(time.time() - T0)
    with open(os.path.join(OUT, "audit_results.json"), "w") as fh:
        json.dump(R, fh, default=str)
    s = json.dumps(R, default=str, ensure_ascii=False)
    for i in range(0, len(s), 6000):
        print(f"AUDIT_JSON {i // 6000:03d} {s[i:i + 6000]}", flush=True)
    log("BAIGTA")


if __name__ == "__main__":
    main()
