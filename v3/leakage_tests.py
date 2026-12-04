"""V3 apsaugos testai realiems duomenims (paleidimo metu). Nepavykęs testas sustabdo paleidimą prieš publikavimą."""
import datetime as dt
import hashlib
import json
import os

import numpy as np
import pandas as pd

from v2.guards import GuardError, Guards  # noqa: F401  (tas pats mechanizmas kaip V2)

from . import dataset as DS
from . import features as FT
from . import settings as S


def split_clean(g, tr, te, target, y):
    end_col = f"{target}_end"
    mx = pd.to_datetime(tr[end_col]).max() if len(tr) else None
    ok = (mx is None or mx <= pd.Timestamp(dt.date(y, 12, 31))) and (y not in set(tr.year)) and S.HOLDOUT_YEAR_V2 not in set(tr.year) \
        and S.HOLDOUT_YEAR_V2 not in set(te.year) and tr[target].notna().all()
    g.check(f"embargo ir purging ({target}, testas {y})", ok, {"train_years": sorted(int(x) for x in set(tr.year)),
                                                            "max_label_end": str(mx.date()) if mx is not None else None})


def no_future_financials(g, facts, prices, spy, rows, n=300):
    smp = rows.sample(min(n, len(rows)), random_state=S.SEED)
    checked = diff = 0
    keys = ["rev_g", "gm", "roa", "fcf_yield", "bm", "ebitda_g", "rev_cagr3", "netdebt_ebitda", "sbc_rev", "roic", "cash_runway_y", "g0", "accel"]
    for _, r in smp.iterrows():
        s, px = facts.get(int(r.cik)), prices.get(r.tic)
        if not s or px is None:
            continue
        t = dt.date.fromisoformat(r.t)
        ts = t.isoformat()
        trn = {sec: {k: [x for x in v if x[2] <= ts] for k, v in s[sec].items()} for sec in ("ttm", "q", "inst")}
        a, _ = FT.features(s, px, t, spy)
        b, _ = FT.features(trn, px, t, spy)
        if not a or not b:
            continue
        checked += 1
        if any((a.get(k) is None) != (b.get(k) is None) or (a.get(k) is not None and abs(a[k] - b[k]) > 1e-9 * max(1, abs(a[k]))) for k in keys):
            diff += 1
    g.check("nėra ateities finansinių duomenų (V3, filed ≤ t)", checked >= min(100, len(smp)) and diff == 0, {"checked": checked, "differences": diff})


def no_future_prices(g, prices, rows, cutoff, n=300):
    late = [t for t, df in prices.items() if len(df) and df.index[-1] > cutoff]
    smp = rows.sample(min(n, len(rows)), random_state=S.SEED)
    bad = 0
    for _, r in smp.iterrows():
        px = prices.get(r.tic)
        i = px.index.searchsorted(pd.Timestamp(r.t), side="right") - 1
        if i < 0 or px.index[i] > pd.Timestamp(r.t):
            bad += 1
    g.check("nėra ateities kainų (mėnuo ≤ t; be nebaigto mėnesio)", not late and bad == 0, {"future_rows_tickers": len(late), "bad_rows": bad})


def no_duplicates(g, df, name):
    n = int(df.duplicated(["cik", "t"]).sum()) if len(df) else 0
    g.check(f"nėra pasikartojančių įmonės-datos įrašų ({name})", n == 0, {"duplicates": n})


def no_ticker_contamination(g, df):
    bad = int((df.identity == "mismatch").sum()) if len(df) else 0
    unchecked = float((df.identity == "no_public_float").mean()) if len(df) else 0.0
    g.check("nėra tickerio pakartotinio naudojimo užteršimo (viešoji akcijų dalis / kapitalizacija tikrinta)", bad == 0,
            {"mismatch_rows_in_data": bad, "share_unchecked_no_public_float": round(unchecked, 4)})


def delisting_and_missing(g, df):
    bad = 0
    for tgt, (m, mult) in DS.TARGETS.items():
        r = df[f"r{m}"]
        bad += int(((df[tgt] == 1) & r.isna()).sum())
        bad += int(((df[f"{tgt}_status"] != "complete") & df[tgt].notna()).sum())
        bad += int(((df[tgt] == 1) & (r < mult)).sum())
    g.check("trūkstami / išbraukimo rezultatai niekada nelaikomi sėkme; tikslas = slenkstis", bad == 0, {"violations": bad})


def target_horizon(g, df):
    bad = 0
    for tgt, (m, _) in DS.TARGETS.items():
        exp = (pd.to_datetime(df.t) + pd.DateOffset(months=m)).dt.to_period("M").dt.to_timestamp()
        bad += int((pd.to_datetime(df[f"{tgt}_end"]) != exp).sum())
    g.check("tikslo horizontas teisingas (36 / 60 mėn.)", bad == 0, {"bad": bad})


def splits_and_dividends(g, prices):
    from v2 import prices as PR
    ref = {"AAPL": (100, 130), "NVDA": (80, 130), "KO": (35, 48)}
    got = {t: round(PR.as_traded(prices[t], dt.date(2016, 12, 31)), 2) for t in ref if t in prices}
    ok = bool(got) and all(ref[t][0] <= v <= ref[t][1] for t, v in got.items())
    div_ok = None
    if "KO" in prices:
        tr = PR.forward(prices["KO"], dt.date(2016, 12, 31), 36, "adjclose")[0]
        pr = PR.forward(prices["KO"], dt.date(2016, 12, 31), 36, "close")[0]
        div_ok = tr is not None and pr is not None and tr > pr
    g.check("skaidymai atstatyti (faktinė kaina) ir dividendai įskaičiuoti tik į grąžą", ok and div_ok is not False,
            {"as_traded_2016_12": got, "ko_total_return_gt_price_return": div_ok})


def pit_universe(g, df, uni, n=500):
    from v2 import universe as UV
    smp = df.sample(min(n, len(df)), random_state=S.SEED)
    bad = sum(1 for _, r in smp.iterrows() if not UV.listing_at(uni[int(r.cik)], dt.date.fromisoformat(r.t))[0])
    g.check("kiekviena eilutė – tuo metu biržoje listinguota įmonė (PIT visata)", bad == 0, {"checked": len(smp), "bad": bad})


def deterministic(g, df, target, names, feats):
    from . import validation_v3 as V
    lab = df[df[target].notna() & (df.year <= 2015)]
    te = df[df[target].notna() & (df.year == 2016)].head(800)
    diffs = {}
    for n in names:
        a, _, _ = V.fit_predict(lab, te, n, feats, target)
        b, _, _ = V.fit_predict(lab, te, n, feats, target)
        diffs[n] = float(np.max(np.abs(np.asarray(a) - np.asarray(b))))
    g.check("deterministinis mokymas (du kartus → identiškos prognozės)", all(v == 0 for v in diffs.values()), diffs)


def no_holdout_leakage(g, *frames):
    used = set()
    for f in frames:
        if f is not None and len(f) and "year" in f:
            used |= set(int(x) for x in f.year.unique())
    g.check("2022 m. holdout nenaudojamas V3 mokymui / vertinimui / pasirinkimui", S.HOLDOUT_YEAR_V2 not in used, {"years_used": sorted(used)})


def scores_normalized(g, sc):
    cols = [c for c in sc.columns if c.startswith("score_")]
    bad = {c: int(((sc[c] < 0) | (sc[c] > 100)).sum()) for c in cols}
    g.check("balai normalizuoti 0–100", all(v == 0 for v in bad.values()), bad)


def snapshots_immutable(g, snap_dir=S.SNAP_DIR):
    man = os.path.join(snap_dir, "manifest.json")
    if not os.path.exists(man):
        g.check("prognozių snapshot'ai nekeičiami", True, "dar nėra snapshot'ų")
        return
    m = json.load(open(man))
    bad = []
    for name, meta in m.items():
        p = os.path.join(snap_dir, name)
        if not os.path.exists(p) or hashlib.sha256(open(p, "rb").read()).hexdigest() != meta["sha256"]:
            bad.append(name)
    g.check("prognozių snapshot'ai nekeičiami (SHA-256 sutampa su manifestu)", not bad, {"files": len(m), "changed_or_missing": bad})
