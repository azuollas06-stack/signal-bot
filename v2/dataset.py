"""v2 duomenų rinkinys: istorinė visata × finansinės ataskaitos × kainos → kohortų eilutės su tikslais.

Požymiai skaičiuojami ESAMA funkcija mb_score.features (nepakeista), tik jai paduodamos kainos,
kuriose „close“ = kaina be dividendų korekcijos (todėl kapitalizacija = faktinė kaina × akcijų skaičius).
Tikslas (y3) – bendra grąža (su dividendais, adjclose) po 36 mėn.
"""
import datetime as dt
import zipfile

import numpy as np
import pandas as pd

import mb_data as MD
import mb_model as MM
import mb_score as MS

from . import prices as PR
from . import settings as S
from . import universe as UV


def build_facts(zip_path, ciks, log=print):
    """{cik: series} – mb_data.company_series + viešoji akcijų dalis (dei:EntityPublicFloat) jautrumo analizei."""
    import orjson
    want = {f"CIK{c:010d}.json": c for c in ciks}
    res, n = {}, 0
    with zipfile.ZipFile(zip_path) as z:
        for name in z.namelist():
            c = want.get(name)
            if c is None:
                continue
            n += 1
            try:
                cf = orjson.loads(z.read(name))
                s = MD.company_series(cf)
            except Exception:
                s = None
            if not s or not s["ttm"]:
                continue
            pf = MD._collect((cf.get("facts") or {}).get("dei") or {}, ["EntityPublicFloat"], False)
            if pf:
                s["inst"]["public_float"] = sorted((e.isoformat(), v, f.isoformat()) for e, (v, f, _) in pf.items())
            res[c] = s
            if n % 2000 == 0:
                log(f"  XBRL: {n}/{len(want)}")
    return res


def sec_only_features(s, t):
    """Rodikliai be kainos (išbrauktoms įmonėms be kainų istorijos). Kapitalizacija ≈ viešoji akcijų dalis (apatinė riba).
    Naudojama TIK jautrumo analizei, ne pagrindiniam vertinimui."""
    T, Q, I = s["ttm"], s["q"], s["inst"]
    rev = MS.known(T.get("rev"), t)
    pf = MS.known(I.get("public_float"), t, 500)
    if not rev or not pf or pf[1] <= 0:
        return None
    mcap = pf[1]
    f = {"price": None, "mcap": mcap, "rev": rev[1], "rev_end": rev[0], "mcap_proxy": "public_float"}
    r1 = MS.at_end(T.get("rev"), MS._yago(rev[0]), t)
    f["rev_g"] = (rev[1] / r1 - 1) if r1 and r1 > 0 else None
    gp = MS.at_end(T.get("gp"), rev[0], t, 5)
    f["gm"] = gp / rev[1] if gp is not None and rev[1] > 0 else None
    ni = MS.at_end(T.get("ni"), rev[0], t, 5)
    assets = MS.known(I.get("assets"), t)
    f["roa"] = ni / assets[1] if ni is not None and assets and assets[1] > 0 else None
    cfo = MS.at_end(T.get("cfo"), rev[0], t, 5)
    capex = MS.at_end(T.get("capex"), rev[0], t, 5)
    f["fcf"] = (cfo - (capex or 0)) if cfo is not None else None
    f["fcf_yield"] = f["fcf"] / mcap if f["fcf"] is not None else None
    eq = MS.known(I.get("equity"), t)
    f["bm"] = eq[1] / mcap if eq else None
    op = MS.at_end(T.get("opinc"), rev[0], t, 5)
    da = MS.at_end(T.get("da"), rev[0], t, 5)
    ebitda = (op + (da or 0)) if op is not None else None
    op1 = MS.at_end(T.get("opinc"), MS._yago(rev[0]), t)
    da1 = MS.at_end(T.get("da"), MS._yago(rev[0]), t)
    ebitda1 = (op1 + (da1 or 0)) if op1 is not None else None
    a1 = MS.at_end(I.get("assets"), MS._yago(assets[0]), t) if assets else None
    f["ebitda_g"] = (ebitda / ebitda1 - 1) if ebitda is not None and ebitda1 and ebitda1 > 0 else None
    f["asset_g"] = (assets[1] / a1 - 1) if assets and a1 and a1 > 0 else None
    sh = MS.known(I.get("shares"), t, 400)
    sh1 = MS.at_end(I.get("shares"), MS._yago(sh[0]), t, 60) if sh else None
    f["dilution"] = (sh[1] / sh1 - 1) if sh and sh1 and sh1 > 0 else None
    rnd = MS.at_end(T.get("rnd"), rev[0], t, 5)
    f["rnd_int"] = rnd / rev[1] if rnd is not None and rev[1] > 0 else None
    ts = MS._iso(t)
    qs = sorted(x for x in (Q.get("rev") or []) if x[2] <= ts and x[0] <= ts)
    growth = []
    for e, v, _ in reversed(qs[-6:]):
        prev = MS.at_end(Q.get("rev"), MS._yago(e), t)
        growth.append((v / prev - 1) if prev and prev > 0 and v is not None else None)
    f["q_growth"] = growth[:4]
    acc = 0
    for a, b in zip(growth, growth[1:]):
        if a is None or b is None or a <= b + 0.01:
            break
        acc += 1
    f["accel"] = acc
    gq = sorted(x for x in (Q.get("gp") or []) if x[2] <= ts and x[0] <= ts)
    gms = []
    for e, v, _ in gq[-3:]:
        rv = MS.at_end(Q.get("rev"), e, t, 5)
        if rv and rv > 0:
            gms.append(v / rv)
    f["gm_up"] = len(gms) == 3 and gms[2] > gms[1] > gms[0]
    f["ret12"] = f["rs12"] = f["dist_low"] = None
    return f


def data_cutoff(today=None):
    """Paskutinis pilnas mėnuo (mėnesio pradžios žyma)."""
    return PR.current_month_start(today) - pd.DateOffset(months=1)


def label_end(t, months=36):
    return (pd.Timestamp(t) + pd.DateOffset(months=months)).to_period("M").to_timestamp()


def build_rows(facts, prices, uni, tick_of, spy, old_ciks, today=None, log=print):
    """Grąžina (priced_df, unpriced_df, diag). priced – pagrindinis vertinimas; unpriced – jautrumo analizei."""
    cut = data_cutoff(today)
    rows, unp = [], []
    diag = {}
    for y in S.SNAPSHOT_YEARS:
        t = dt.date(y, 12, 31)
        d = {"listed_pit": 0, "no_facts": 0, "no_price": 0, "price_starts_after_t": 0, "no_features": 0,
             "filtered_small_or_penny": 0, "priced_rows": 0, "unpriced_rows": 0,
             "label": {"complete": 0, "exit_in_window": 0, "incomplete_window": 0, "price_gap": 0}}
        for cik, info in uni.items():
            ok, iv = UV.listing_at(info, t)
            if not ok:
                continue
            d["listed_pit"] += 1
            s = facts.get(cik)
            if not s:
                d["no_facts"] += 1
                continue
            ex_in, ex_type = UV.exit_within(iv, t, S.HORIZON_MONTHS)
            base = {"cik": cik, "t": t.isoformat(), "year": y, "sic": info.get("sic"), "sector": S.sic_division(info.get("sic")),
                    "status_now": info.get("status"), "start_conf": iv["start_conf"], "end_conf": iv["end_conf"],
                    "exit_in_window": bool(ex_in), "exit_type": ex_type if ex_in else None, "in_old_universe": cik in old_ciks,
                    "label_end": label_end(t).date().isoformat()}
            tic = tick_of.get(cik)
            px = prices.get(tic) if tic else None
            if px is not None and px.index[0] > pd.Timestamp(t):
                d["price_starts_after_t"] += 1
                px = None
            if px is None:
                d["no_price"] += 1
                f = sec_only_features(s, t)
                if f and f["mcap"] >= S.MIN_MCAP:
                    unp.append({**base, "tic": tic, "mcap": f["mcap"], **MM.row_features(f)})
                    d["unpriced_rows"] += 1
                continue
            try:
                f = MS.features(s, px, t, spy)
            except Exception:
                f = None
            if not f:
                d["no_features"] += 1
                continue
            if f["price"] < S.MIN_PRICE or f["mcap"] < S.MIN_MCAP:
                d["filtered_small_or_penny"] += 1
                continue
            r3, m3, _ = PR.forward(px, t, 36)
            r5, m5, _ = PR.forward(px, t, 60)
            le = label_end(t)
            if r3 is not None:
                ls = "complete"
            elif le > cut:
                ls = "incomplete_window"
            elif ex_in:
                ls = "exit_in_window"
            else:
                ls = "price_gap"
            d["label"][ls] += 1
            dv = float((px["close"] * px["volume"]).loc[:pd.Timestamp(t)].iloc[-3:].mean()) if "volume" in px else None
            rows.append({**base, "tic": tic, "price": f["price"], "mcap": f["mcap"], "dollar_vol_m": dv,
                         "r3": r3, "m3": m3, "r5": r5, "m5": m5, "label_status": ls,
                         "y3": (1 if r3 >= S.TARGET_MULT else 0) if r3 is not None else np.nan, **MM.row_features(f)})
            d["priced_rows"] += 1
        diag[y] = d
        log(f"  {y}: biržoje {d['listed_pit']}, su kainomis {d['priced_rows']}, be kainų {d['unpriced_rows']}, "
            f"tikslas pilnas {d['label']['complete']}")
    return pd.DataFrame(rows), pd.DataFrame(unp), diag


def quarterly_feasibility(facts, uni, years=range(2013, 2023)):
    """Ar užtenka šviežių point-in-time duomenų ketvirtiniams pjūviams? (tik vertinimas, neįgyvendinama)"""
    out = {}
    for y in years:
        for m, dd in ((3, 31), (6, 30), (9, 30), (12, 31)):
            t = dt.date(y, m, dd)
            n = fresh_rev = fresh_q = 0
            ages = []
            for cik, info in uni.items():
                if not UV.listing_at(info, t)[0]:
                    continue
                s = facts.get(cik)
                if not s:
                    continue
                n += 1
                rev = MS.known(s["ttm"].get("rev"), t)
                if rev:
                    age = (t - dt.date.fromisoformat(rev[0])).days
                    ages.append(age)
                    if age <= 135:
                        fresh_rev += 1
                q = [x for x in (s["q"].get("rev") or []) if x[2] <= t.isoformat() and x[0] <= t.isoformat()]
                if q and (t - dt.date.fromisoformat(max(q)[0])).days <= 135:
                    fresh_q += 1
            out[t.isoformat()] = {"listed_with_facts": n, "fresh_ttm_rev_share": round(fresh_rev / n, 4) if n else None,
                                  "fresh_quarter_share": round(fresh_q / n, 4) if n else None,
                                  "median_data_age_days": float(np.median(ages)) if ages else None}
    return out
