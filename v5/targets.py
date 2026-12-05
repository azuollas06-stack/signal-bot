"""V5 tikslai (tyrimo etiketės, ne pažadėti rezultatai).

GRĄŽOS (tik įmonėms su patvirtinta kainų istorija – Yahoo, beveik vien išlikusios; EODHD dalinis rinkinys NENAUDOJAMAS):
  r2x36  – bendra grąža (su dividendais) po 36 mėn. ≥ 2×
  r5x60  – po 60 mėn. ≥ 5×
  r10x84 – po 84 mėn. ≥ 10×
  severe36 – po 36 mėn. ≤ 0,2× (prarasta ≥ 80 %)
  Būsenos: complete / incomplete_window / exit_in_window (SEC išbraukimas lange, kainos nėra) / price_gap.
  Etiketė tik „complete“; kitos – NaN ir skaičiuojamos aprėpties lentelėje (niekada tyliai nepraleidžiamos).
SEC IŠĖJIMAI (visa listinguota visata – su kainomis ir be; nepriklauso nuo kainų, todėl be išlikimo šališkumo):
  exit36_type – bankrupt / acquired / went_private / delisted_other / unknown / none
  bk36 – bankrotas per 36 mėn. (SEC 8-K 1.03 ir kt. V2 klasifikacija)
  distress36 – bankrotas ARBA išbraukimas be įsigijimo (delisted_other). delisted_other ≠ bankrotas (gali būti
               savanoriškas išregistravimas ar perėjimas į OTC) – todėl bk36 ir distress36 vertinami atskirai.
  Įsigijimai ir privatizavimai – atskiri indikatoriai, niekada nelaikomi žlugimu.
VERSLO (iš vėliau pateiktų ataskaitų – tik etiketės, niekada požymiai):
  biz25 – TTM pajamos po 4 ketv. ≥ 1,25 × dabartinės
  quality_next – po 4 ketv. TTM veiklos pelnas > 0 IR TTM laisvasis pinigų srautas > 0
"""
import datetime as dt

import numpy as np
import pandas as pd

from v2 import prices as PR
from v2 import universe as UV
from v3 import dataset as DS
from v4 import features_v4 as F4

RETURN = {"r2x36": (36, 2.0), "r5x60": (60, 5.0), "r10x84": (84, 10.0)}
HORIZON_YEARS = {"r2x36": 3, "r5x60": 5, "r10x84": 7, "severe36": 3, "bk36": 3, "distress36": 3, "biz25": 2, "quality_next": 2}


def return_labels(px, t, iv, cut):
    out = {}
    for name, (m, mult) in RETURN.items():
        le = DS.label_end(t, m)
        r = PR.forward(px, t, m)[0] if px is not None and le <= cut else None     # nebaigtas mėnuo / langas – niekada
        ex, _ = UV.exit_within(iv, t, m) if iv else (False, None)
        st = "complete" if r is not None else ("incomplete_window" if le > cut else ("exit_in_window" if ex else "price_gap"))
        out[f"r{m}"] = r
        out[f"{name}_status"] = st
        out[f"{name}_end"] = le.date().isoformat()
        out[name] = (1.0 if r >= mult else 0.0) if r is not None else np.nan
    out["severe36"] = (1.0 if out["r36"] <= 0.2 else 0.0) if out["r36"] is not None else np.nan
    out["severe36_status"] = out["r2x36_status"]
    return out


def sec_outcomes(iv, t, today, months=36):
    done = DS.label_end(t, months) <= pd.Timestamp(today)
    ex, typ = UV.exit_within(iv, t, months) if iv else (False, None)
    typ = (typ or "unknown") if ex else "none"
    if not done:
        return {"exit36_type": None, "bk36": np.nan, "distress36": np.nan, "acquired36": np.nan, "private36": np.nan, "sec36_status": "incomplete_window"}
    unk = typ == "unknown"
    return {"exit36_type": typ, "bk36": np.nan if unk else float(typ == "bankrupt"),
            "distress36": np.nan if unk else float(typ in ("bankrupt", "delisted_other")),
            "acquired36": float(typ == "acquired"), "private36": float(typ == "went_private"),
            "sec36_status": "unknown_exit_type" if unk else "complete"}


def quality_label(s, rev_end):
    """Po ~4 ketv.: TTM veiklos pelnas > 0 ir TTM (CFO − capex) > 0. Naudoja bet kada pateiktus duomenis (tik etiketė)."""
    if not s or not isinstance(rev_end, str):
        return np.nan
    target = dt.date.fromisoformat(rev_end) + dt.timedelta(days=365)

    def val(key):
        ser = (s["ttm"].get(key) or [])
        hit = [x for x in ser if abs((dt.date.fromisoformat(x[0]) - target).days) <= 25]
        return hit[0][1] if hit else None
    op, cfo, capex = val("opinc"), val("cfo"), val("capex")
    if op is None or cfo is None:
        return np.nan
    return float(op > 0 and (cfo - (capex or 0)) > 0)


def business_labels(s, t, rev_end):
    b = F4.biz_label(s, t, rev_end) if s and isinstance(rev_end, str) else None
    return {"biz_ratio": b, "biz25": (float(b >= 1.25) if b is not None else np.nan), "quality_next": quality_label(s, rev_end)}


def coverage_table(df, unpriced):
    """Kiekvieniems metams: tinkamos įmonės (su kainomis ir be), etikečių būsenos, įmonių be kainų išėjimo tipai."""
    out = {}
    for y in sorted(set(df.year) | set(unpriced.year)):
        a, u = df[df.year == y], unpriced[unpriced.year == y]
        r = {"eligible_total": int(len(a) + len(u)), "priced": int(len(a)), "unpriced": int(len(u))}
        for name in list(RETURN) + ["severe36"]:
            st = a.get(f"{name}_status")
            if st is not None:
                r[name] = {k: int(v) for k, v in st.value_counts().items()}
                r[name]["labeled_share_of_eligible"] = round(float((st == "complete").sum() / max(1, len(a) + len(u))), 4)
        r["unpriced_exit36"] = {str(k): int(v) for k, v in u.exit36_type.fillna("n/a").value_counts().items()}
        r["priced_exit36"] = {str(k): int(v) for k, v in a.exit36_type.fillna("n/a").value_counts().items()}
        out[int(y)] = r
    return out


SCENARIOS = {  # jautrumo analizė įmonėms BE kainų, kurios išėjo lange (ne pagrindiniai rezultatai)
    "konservatyvus": {"acquired": 0.0, "went_private": 0.0, "bankrupt": 0.0, "delisted_other": 0.0, "unknown": 0.0, "none": np.nan},
    "optimistinis": {"acquired": 1.0, "went_private": 1.0, "bankrupt": 0.0, "delisted_other": 0.0, "unknown": 0.0, "none": np.nan},
}
