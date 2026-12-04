"""V3 duomenų rinkinys: istorinė visata (V2) × V3 XBRL (PIT) × kainos → kohortų eilutės su trimis tikslais.

Tikslai (galutinė bendra grąža su dividendais, NE trumpalaikis pikas):
  y3x36  – adjclose(t+36 mėn.) / adjclose(t) ≥ 3
  y5x36  – adjclose(t+36 mėn.) / adjclose(t) ≥ 5
  y10x60 – adjclose(t+60 mėn.) / adjclose(t) ≥ 10
Jei langas nepasibaigęs arba kainų istorija nutrūksta – tikslas NEŽINOMAS (NaN), niekada ne „sėkmė“.
Maksimalūs pikai (m36, m60) saugomi tik diagnostikai.
"""
import datetime as dt
import zipfile

import numpy as np
import pandas as pd

from v2 import prices as PR
from v2 import universe as UV

from . import features as FT
from . import settings as S
from . import xbrl as XB

TARGETS = {"y3x36": (36, 3.0), "y5x36": (36, 5.0), "y10x60": (60, 10.0)}


def build_facts(zip_path, ciks, log=print, with_v2_compare=False):
    """(V3 eilutės, V2 vs V3 palyginimas, pataisymų statistika, V2 eilutės šviežumo palyginimui, papildoma XBRL statistika)."""
    import orjson
    import mb_data as MD
    want = {f"CIK{c:010d}.json": c for c in ciks}
    res, cmp, restat, n = {}, {}, {"periods": 0, "multi_value": 0}, 0
    v2s, extra = {}, {"rev_tag_both": 0, "rev_tag_diff": 0, "fy_end_month": {}, "lags": []}
    with zipfile.ZipFile(zip_path) as z:
        for name in z.namelist():
            c = want.get(name)
            if c is None:
                continue
            n += 1
            try:
                cf = orjson.loads(z.read(name))
                s = XB.company_series(cf)
            except Exception:
                continue
            if not s or not s["ttm"]:
                continue
            res[c] = s
            if with_v2_compare:
                try:
                    cmp[c] = XB.compare_v2_v3(cf)
                    p, m = XB.restatements((cf.get("facts") or {}).get("us-gaap") or {}, XB.DURATION["rev"], True)
                    restat["periods"] += p
                    restat["multi_value"] += m
                    v2 = MD.company_series(cf)
                    if v2:
                        v2s[c] = {"ttm": {"rev": v2["ttm"].get("rev", [])}, "q": {"rev": v2["q"].get("rev", [])}, "inst": {}}
                    b, d = XB.revenue_tag_conflicts(cf)
                    extra["rev_tag_both"] += b
                    extra["rev_tag_diff"] += d
                    fm = XB.fiscal_year_end_month(cf)
                    if fm:
                        extra["fy_end_month"][fm] = extra["fy_end_month"].get(fm, 0) + 1
                    if len(extra["lags"]) < 400000:
                        extra["lags"].extend(XB.filing_lags(cf))
                except Exception:
                    pass
            if n % 2000 == 0:
                log(f"  XBRL v3: {n}/{len(want)}")
    return res, cmp, restat, v2s, extra


def label_end(t, months):
    return (pd.Timestamp(t) + pd.DateOffset(months=months)).to_period("M").to_timestamp()


def labels(px, t, cut, exit_in_window):
    out = {}
    for name, (m, mult) in TARGETS.items():
        r, mx, _ = PR.forward(px, t, m)
        le = label_end(t, m)
        if r is not None:
            st = "complete"
        elif le > cut:
            st = "incomplete_window"
        elif exit_in_window:
            st = "exit_in_window"
        else:
            st = "price_gap"
        out[f"r{m}"] = r
        out[f"m{m}"] = mx
        out[f"{name}_end"] = le.date().isoformat()
        out[f"{name}_status"] = st
        out[name] = (1.0 if r >= mult else 0.0) if r is not None else np.nan
    return out


def identity_check(s, px, t):
    """Ar kainų istorija tikrai šios CIK? SEC viešoji akcijų dalis (dei:EntityPublicFloat, jos data) lyginama su
    tos pačios datos kaina × akcijų skaičius. Kitos įmonės tickeris paprastai skiriasi eilėmis. Riba: 0,03–2,0."""
    pf = FT.known(s["inst"].get("public_float"), t, 800)
    if not pf or pf[1] <= 0:
        return None, "no_public_float"
    d = dt.date.fromisoformat(pf[0])
    sh = FT.known(s["inst"].get("shares"), d + dt.timedelta(days=120), 400)
    _, raw, i = FT.price_at(px, d)
    if not sh or raw is None or i < 0 or sh[1] <= 0:
        return None, "no_public_float"
    ratio = pf[1] / (raw * sh[1])
    return ratio, ("ok" if 0.03 <= ratio <= 2.0 else "mismatch")


def build_rows(facts, prices, uni, tick_of, spy, sector_px, old_ciks, years, today=None, log=print, with_labels=True):
    """(eilutės su kainomis, eilutės be kainų, diagnostika)."""
    cut = PR.current_month_start(today) - pd.DateOffset(months=1)
    rows, unp, diag = [], [], {}
    for t in years:
        y = t.year
        d = {"listed_pit": 0, "no_facts": 0, "no_price": 0, "price_starts_after_t": 0, "no_features": 0, "identity_mismatch": 0,
             "no_public_float_check": 0, "filtered_small_or_penny": 0, "priced_rows": 0, "unpriced_rows": 0, "stale_rows": 0}
        for cik, info in uni.items():
            ok, iv = UV.listing_at(info, t)
            if not ok:
                continue
            d["listed_pit"] += 1
            s = facts.get(cik)
            if not s:
                d["no_facts"] += 1
                continue
            ex_in, ex_type = UV.exit_within(iv, t, 36)
            ex60, ex60_type = UV.exit_within(iv, t, 60)
            sec = S.sector_of_sic(info.get("sic"))
            base = {"cik": cik, "t": t.isoformat(), "year": y, "sic": info.get("sic"), "sector": sec, "etf": S.etf_of_sic(info.get("sic")), "name": info.get("name"),
                    "status_now": info.get("status"), "start_conf": iv["start_conf"], "end_conf": iv["end_conf"],
                    "exit_in_36m": bool(ex_in), "exit_type_36m": ex_type if ex_in else None,
                    "exit_in_60m": bool(ex60), "exit_type_60m": ex60_type if ex60 else None, "in_old_universe": cik in old_ciks}
            tic = tick_of.get(cik)
            px = prices.get(tic) if tic else None
            if px is not None and px.index[0] > pd.Timestamp(t):
                d["price_starts_after_t"] += 1
                px = None
            if px is None:
                d["no_price"] += 1
                pf = FT.known(s["inst"].get("public_float"), t, 500)
                if pf and pf[1] >= S.MIN_MCAP:
                    f, _ = FT.features_fin(s, t, pf[1])
                    if f:
                        unp.append({**base, "tic": tic, "mcap": f["mcap"], "mcap_proxy": "public_float", **FT.row(f)})
                        d["unpriced_rows"] += 1
                continue
            try:
                f, prov = FT.features(s, px, t, spy, (sector_px or {}).get(S.etf_of_sic(info.get("sic"))))
            except Exception as e:
                f, prov = None, f"error:{type(e).__name__}"
            if not f:
                d["no_features"] += 1
                continue
            ratio, idc = identity_check(s, px, t)
            if idc == "mismatch":
                d["identity_mismatch"] += 1
                continue
            if idc == "no_public_float":
                d["no_public_float_check"] += 1
            if f["price"] < S.MIN_PRICE or f["mcap"] < S.MIN_MCAP:
                d["filtered_small_or_penny"] += 1
                continue
            d["stale_rows"] += int(bool(f["stale"]))
            r = {**base, "tic": tic, "price": f["price"], "mcap": f["mcap"], "pf_ratio": ratio, "identity": idc,
                 "data_age_days": f["data_age_days"], "stale": bool(f["stale"]), "rev": f["rev"], "debt": f.get("debt"), "cash": f.get("cash"),
                 "dollar_vol_d": f.get("dollar_vol_d"), "q_growth": f.get("q_growth"), "prov_rev_tag": prov["rev"][0],
                 "prov_rev_filed": prov["rev"][2], "prov_rev_end": prov["rev"][1], **FT.row(f)}
            if with_labels:
                r.update(labels(px, t, cut, ex_in))
            rows.append(r)
            d["priced_rows"] += 1
        diag[y if with_labels else t.isoformat()] = d
        log(f"  {t}: biržoje {d['listed_pit']}, su kainomis {d['priced_rows']}, be kainų {d['unpriced_rows']}, tapatybės neatitikimai {d['identity_mismatch']}")
    return pd.DataFrame(rows), pd.DataFrame(unp), diag

