"""Automatiniai apsaugos testai. Bet kuris nepavykęs testas STABDO paleidimą (GuardError),
kol rezultatai dar nepaskelbti. Kiekvieno testo rezultatas įrašomas į eksperimentų žurnalą."""
import datetime as dt
import json
import subprocess

import numpy as np
import pandas as pd

import mb_score as MS

from . import settings as S


class GuardError(RuntimeError):
    pass


class Guards:
    def __init__(self):
        self.results = []

    def check(self, name, ok, detail=None, fatal=True):
        self.results.append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok and fatal:
            raise GuardError(f"APSAUGOS TESTAS NEPAVYKO: {name} – {detail}")
        return ok


def data_version_known(g, manifest, price_hash):
    ok = all(v.get("sha256") for v in manifest.values()) and bool(price_hash)
    g.check("duomenų versija žinoma (SHA-256 visiems šaltiniams + kainų maiša)", ok,
            {k: v.get("sha256", "")[:12] for k, v in manifest.items()} | {"prices": price_hash})


def no_duplicates(g, df, keys=("cik", "t"), name="eilutės"):
    n = int(df.duplicated(list(keys)).sum()) if len(df) else 0
    g.check(f"nėra pasikartojančių įrašų ({name}, raktas {'+'.join(keys)})", n == 0, {"duplicates": n})


def label_windows_closed(g, df, cutoff):
    lab = df[df.y3.notna()]
    bad = int((pd.to_datetime(lab.label_end) > cutoff).sum())
    g.check("tikslas skaičiuojamas tik pasibaigusiems 36 mėn. langams", bad == 0, {"rows_with_open_window": bad, "cutoff": str(cutoff.date())})


def split_is_clean(g, train, test_year, name):
    """Mokymo kohortų rezultatų langai turi pasibaigti iki testo datos; testo kohortos mokyme nėra."""
    t_test = pd.Timestamp(dt.date(test_year, 12, 31))
    max_end = pd.to_datetime(train.label_end).max() if len(train) else None
    ok = (max_end is None or max_end <= t_test) and (test_year not in set(train.year)) and (train.year.max() <= test_year - S.EMBARGO_YEARS if len(train) else True)
    g.check(f"mokymas ir testas nepersidengia ({name}, testas {test_year})", ok,
            {"train_years": sorted(set(int(x) for x in train.year)), "max_train_label_end": str(max_end.date()) if max_end is not None else None})


def point_in_time(g, facts, prices, spy, rows, n=400, seed=S.SEED):
    """Rodikliai perskaičiuojami iš duomenų, kuriuose palikti tik iki t pateikti faktai (filed ≤ t) → turi sutapti."""
    sample = rows.sample(min(n, len(rows)), random_state=seed) if len(rows) else rows
    keys = ["rev", "rev_g", "gm", "roa", "fcf", "bm", "ebitda_g", "asset_g", "dilution", "rnd_int", "accel", "gm_up", "mcap"]
    checked = diff = 0
    for _, r in sample.iterrows():
        s, px = facts.get(int(r.cik)), prices.get(r.tic)
        if not s or px is None:
            continue
        t = dt.date.fromisoformat(r.t)
        ts = t.isoformat()
        tr = {sec: {k: [x for x in v if x[2] <= ts] for k, v in s[sec].items()} for sec in ("ttm", "q", "inst")}
        try:
            a = MS.features(s, px, t, spy)
            b = MS.features(tr, px, t, spy)
        except Exception:
            continue
        if not a or not b:
            continue
        checked += 1
        for k in keys:
            x, y = a.get(k), b.get(k)
            if (x is None) != (y is None) or (x is not None and abs(float(x) - float(y)) > 1e-9 * max(1.0, abs(float(x)))):
                diff += 1
                break
    g.check("nėra ateities finansinių duomenų (filed ≤ t)", checked >= min(100, len(sample)) and diff == 0,
            {"checked": checked, "differences": diff})


def price_index_before_t(g, prices, rows, n=300, seed=S.SEED):
    """Kaina, naudojama požymiams data t, turi būti iš mėnesio ≤ t (ne vėlesnio)."""
    sample = rows.sample(min(n, len(rows)), random_state=seed) if len(rows) else rows
    bad = 0
    for _, r in sample.iterrows():
        px = prices.get(r.tic)
        if px is None:
            continue
        i = px.index.searchsorted(pd.Timestamp(r.t), side="right") - 1
        if i < 0 or px.index[i] > pd.Timestamp(r.t):
            bad += 1
    g.check("požymių kaina paimta ne vėliau nei t", bad == 0, {"checked": len(sample), "bad": bad})


def price_not_future(g, prices, cutoff):
    late = [t for t, df in prices.items() if len(df) and df.index[-1] > cutoff]
    g.check("kainose nėra nebaigto / ateities mėnesio", not late, {"tickers_with_future_rows": late[:5], "n": len(late)})


def price_reference(g, prices):
    """Žinomi faktai: faktinė (tuo metu buvusi) kaina 2016-12 po vėlesnių skaidymų atstatymo."""
    from . import prices as PR
    refs = {"AAPL": (100, 130), "NVDA": (80, 130), "KO": (35, 48)}   # 2016-12-30 uždarymai: ~115.8, ~106.7, ~41.5
    got = {}
    for t, (lo, hi) in refs.items():
        if t in prices:
            got[t] = round(PR.as_traded(prices[t], dt.date(2016, 12, 31)), 2)
    ok = bool(got) and all(refs[t][0] <= v <= refs[t][1] for t, v in got.items())
    g.check("skaidymai atstatyti teisingai (AAPL/NVDA/KO 2016-12 faktinė kaina)", ok, got)


def monthly_alignment(g, prices, sample=("AAPL", "MSFT", "KO", "XOM", "JPM")):
    """Mėnesio eilutės uždarymas = paskutinės to mėnesio prekybos dienos uždarymas (be ateities kainų)."""
    import yfinance as yf
    tick = [t for t in sample if t in prices]
    if not tick:
        g.check("mėnesinių kainų datų suderinimas", False, "nėra imties")
        return
    d = yf.download(tick, start="2016-12-01", end="2017-01-10", interval="1d", auto_adjust=False, group_by="ticker", progress=False)
    bad = {}
    for t in tick:
        try:
            dc = d[t]["Close"].dropna() if isinstance(d.columns, pd.MultiIndex) else d["Close"].dropna()
            last_dec = float(dc.loc[:"2016-12-31"].iloc[-1])
            m = float(prices[t]["close"].loc["2016-12-01"])
            if abs(m / last_dec - 1) > 0.002:
                bad[t] = (m, last_dec)
        except Exception as e:
            bad[t] = str(e)[:60]
    g.check("mėnesinių kainų datų suderinimas (2016-12)", not bad, {"checked": tick, "mismatch": bad})


def missing_critical(g, df, min_rows_per_year=500):
    per = df.groupby("year").size().to_dict() if len(df) else {}
    crit = {c: float(df[c].isna().mean()) if len(df) else 1.0 for c in ("log_mcap", "mcap", "price")}
    small = {int(y): int(n) for y, n in per.items() if n < min_rows_per_year}
    g.check("užtenka svarbių duomenų (kapitalizacija, kaina; ≥ 500 eilučių kasmet)", not small and all(v == 0 for v in crit.values()),
            {"rows_per_year": {int(k): int(v) for k, v in per.items()}, "missing_share": crit})


def reproducible(g, make_model, X, y):
    a = make_model().fit(X, y).predict_proba(X)[:, 1]
    b = make_model().fit(X, y).predict_proba(X)[:, 1]
    g.check("modelis atkuriamas (du mokymai → identiškos prognozės)", bool(np.array_equal(a, b)), {"max_abs_diff": float(np.max(np.abs(a - b)))})


def holdout_protocol(g, protocol_path, log_entries, config_hash):
    """Holdout tik pagal iš anksto užfiksuotą protokolą; jei jau įvykdytas su kita konfigūracija – stop."""
    import hashlib
    try:
        raw = open(protocol_path, "rb").read()
    except FileNotFoundError:
        g.check("holdout protokolas užregistruotas iš anksto", False, "nėra failo")
        return None
    ph = hashlib.sha256(raw).hexdigest()[:16]
    p = json.loads(raw)
    try:
        ts = int(subprocess.check_output(["git", "log", "-1", "--format=%ct", "--", protocol_path]).strip() or 0)
    except Exception:
        ts = 0
    g.check("holdout protokolas užregistruotas Git'e prieš paleidimą", ts > 0, {"protocol_sha": ph, "committed_unix": ts})
    g.check("holdout konfigūracija sutampa su protokolu", p.get("config_hash") == config_hash,
            {"protocol": p.get("config_hash"), "current": config_hash})
    prev = [e for e in log_entries if e.get("holdout") and e["holdout"].get("protocol_sha")]
    other = [e for e in prev if e["holdout"]["protocol_sha"] != ph]
    g.check("holdout neperleidžiamas su pakeistu protokolu", not other, {"previous_runs": len(prev)})
    return ph
