"""D1 patikros imtis: ≤ 300 iš biržos išėjusių įmonių (2012–2021 kūrimo kohortų visata), stratifikuota pagal išėjimo tipą,
išėjimo metų grupę ir dydį. Tik viešai prieinami SEC duomenys (submissions) ir V6.2 lentelė. Jokių pirkimų ar mokamų API.

  python -m v6.d1_sample      # → out_v6/stage5/d1_sample.csv, d1_sample_meta.json

Atranka deterministinė (sėkla fiksuota). Išėjimo data ir tipas – V2 visatos klasifikacija (Form 25 / 15, 8-K 1.03, 5.01,
susijungimo ir privatizavimo dokumentai); `exit_end_conf` = document (pagal dokumentą) arba approx (pagal paskutinę ataskaitą).
"""
import datetime as dt
import hashlib
import json
import os
import sys
import zipfile

import numpy as np
import pandas as pd

OUT = os.path.join(os.getenv("V6_OUT", "out_v6"), "stage5")
PANEL = os.getenv("V6_PANEL", "work_v6/v62_panel.csv.gz")
PANEL_SHA = "133511da044e7b8262fbb846337d692eedabc54b75d6860972078f18eb6eefe9"
SEED = "investai-v65a-d1-sample-2026-12-07"
TOTAL = 300
ALLOC = {"bankrupt": 90, "acquired": 90, "delisted_other": 75, "went_private": 30, "unknown": 15}
YEAR_GROUPS = [(2013, 2015), (2016, 2018), (2019, 2021), (2022, 2026)]
SIZE_GROUPS = {0: "small", 1: "small", 2: "mid", 3: "mid", 4: "large"}


def year_group(y):
    for a, b in YEAR_GROUPS:
        if a <= y <= b:
            return f"{a}-{b}"
    return None


def population(panel, uni):
    """Kiekviena įmonė su išėjimu po savo paskutinės kohortos datos t (intervalas, apimantis t, baigiasi po t)."""
    rows = []
    last = panel.sort_values("t").groupby("cik").tail(1)
    for r in last.itertuples(index=False):
        info = uni.get(int(r.cik)) or {}
        t = dt.date.fromisoformat(r.t)
        iv = next((x for x in info.get("intervals") or [] if dt.date.fromisoformat(x["start"]) <= t and
                   (x["end"] is None or t < dt.date.fromisoformat(x["end"]))), None)
        if not iv or not iv.get("end"):
            continue
        end = dt.date.fromisoformat(iv["end"])
        yg = year_group(end.year)
        if yg is None:
            continue
        pfq = r.pfq if r.pfq == r.pfq else None
        rows.append({"cik": int(r.cik), "last_cohort": r.t, "exit_date": iv["end"], "exit_year": end.year, "exit_year_group": yg,
                     "exit_type": iv.get("exit") or "unknown", "exit_end_conf": iv.get("end_conf"),
                     "size_group": SIZE_GROUPS.get(int(pfq)) if pfq is not None else "unknown",
                     "public_float_usd": None if r.public_float != r.public_float else round(float(r.public_float)),
                     "yahoo_ticker": r.tic if isinstance(r.tic, str) and int(r.priced) == 1 else None, "priced_at_last_cohort": int(r.priced)})
    return pd.DataFrame(rows)


def stratified(pop, alloc=ALLOC, seed=SEED):
    """Kiekvienam išėjimo tipui – lygiomis dalimis tarp (metų grupė × dydis) langelių; trūkstant – likutis perskirstomas."""
    rng = np.random.default_rng(int(hashlib.sha256(seed.encode()).hexdigest()[:16], 16))
    picks = []
    for et, n in alloc.items():
        p = pop[pop.exit_type == et]
        cells = {k: g.sort_values("cik") for k, g in p.groupby(["exit_year_group", "size_group"])}
        quota = {k: 0 for k in cells}
        left = min(n, len(p))
        while left > 0:
            open_ = [k for k in sorted(cells) if quota[k] < len(cells[k])]
            if not open_:
                break
            for k in open_:
                if left == 0:
                    break
                quota[k] += 1
                left -= 1
        for k in sorted(cells):
            if quota[k]:
                g = cells[k]
                idx = rng.choice(len(g), size=quota[k], replace=False)
                picks.append(g.iloc[sorted(idx)])
    s = pd.concat(picks, ignore_index=True) if picks else pop.iloc[:0]
    s["stratum"] = s.exit_type + "|" + s.exit_year_group + "|" + s.size_group
    s.insert(0, "sample_id", [f"D1-{i + 1:03d}" for i in range(len(s))])
    return s


def sec_identifiers(zip_path, ciks):
    want = {f"CIK{int(c):010d}.json": int(c) for c in ciks}
    out = {}
    with zipfile.ZipFile(zip_path) as z:
        for n in z.namelist():
            if n in want:
                j = json.loads(z.read(n))
                fn = j.get("formerNames") or []
                out[want[n]] = {"name": j.get("name"), "sec_tickers": "|".join(j.get("tickers") or []),
                                "sec_exchanges": "|".join(x for x in (j.get("exchanges") or []) if x),
                                "former_names": "|".join(x.get("name", "") for x in fn[-3:]), "sic": j.get("sic"),
                                "state_of_incorporation": j.get("stateOfIncorporation")}
    return out


def main():
    from v2 import settings as S2
    from v2 import sources as SRC
    from v2 import universe as UV
    os.makedirs(OUT, exist_ok=True)
    h = hashlib.sha256(open(PANEL, "rb").read()).hexdigest()
    if h != PANEL_SHA:
        raise ValueError("V6.2 lentelės SHA nesutampa")
    panel = pd.read_csv(PANEL, usecols=["cik", "t", "priced", "tic", "pfq", "public_float"], low_memory=False)
    zp = "work_d1/submissions.zip"
    man = SRC.download(S2.SEC_SUBMISSIONS, zp)
    uni = UV.classify_all(zp, sorted(set(panel.cik.astype(int))), dt.date.today(), S2.NATIONAL_EXCHANGES)
    pop = population(panel, uni)
    s = stratified(pop)
    ids = sec_identifiers(zp, s.cik)
    for k in ("name", "sec_tickers", "sec_exchanges", "former_names", "sic", "state_of_incorporation"):
        s[k] = [ids.get(int(c), {}).get(k) for c in s.cik]
    cols = ["sample_id", "cik", "name", "former_names", "sec_tickers", "sec_exchanges", "yahoo_ticker", "sic", "state_of_incorporation",
            "exit_date", "exit_year", "exit_type", "exit_end_conf", "size_group", "public_float_usd", "last_cohort", "priced_at_last_cohort", "stratum"]
    p = os.path.join(OUT, "d1_sample.csv")
    s[cols].to_csv(p, index=False)
    tick = s.sec_tickers.fillna("").ne("") | s.yahoo_ticker.notna()
    meta = {"seed": SEED, "allocation": ALLOC, "year_groups": YEAR_GROUPS, "size_groups": "PF kvintiliai: 0–1 small, 2–3 mid, 4 large; NaN unknown",
            "panel_sha": PANEL_SHA, "submissions_last_modified": (man or {}).get("last_modified"), "generated": dt.datetime.now(dt.timezone.utc).isoformat(),
            "population": {"companies_with_exit": int(len(pop)), "by_exit_type": pop.exit_type.value_counts().to_dict(),
                           "by_cell": {f"{a}|{b}|{c}": int(n) for (a, b, c), n in pop.groupby(["exit_type", "exit_year_group", "size_group"]).size().items()},
                           "end_conf": pop.exit_end_conf.value_counts().to_dict()},
            "sample": {"n": int(len(s)), "by_exit_type": s.exit_type.value_counts().to_dict(), "by_year_group": s.exit_year_group.value_counts().to_dict(),
                       "by_size": s.size_group.value_counts().to_dict(), "with_any_ticker": int(tick.sum()),
                       "with_sec_ticker": int(s.sec_tickers.fillna("").ne("").sum()), "with_yahoo_ticker": int(s.yahoo_ticker.notna().sum()),
                       "end_conf": s.exit_end_conf.value_counts().to_dict()},
            "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest()}
    json.dump(meta, open(os.path.join(OUT, "d1_sample_meta.json"), "w"), ensure_ascii=False, indent=1, default=str)
    print("D1 imtis:", meta["sample"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
