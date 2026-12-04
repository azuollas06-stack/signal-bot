"""Duomenų šviežumas ketvirčių galuose: V2 (senas XBRL pasirinkimas) vs V3 (PIT pataisa). Nustato, ar 2017–2018 problema išspręsta."""
import datetime as dt

import numpy as np

import mb_score as MS
from v2 import universe as UV

from . import features as FT


def freshness(facts, uni, known_fn, years=range(2013, 2023)):
    out = {}
    for y in years:
        for m, d in ((3, 31), (6, 30), (9, 30), (12, 31)):
            t = dt.date(y, m, d)
            n = fresh = 0
            ages = []
            for cik, info in uni.items():
                s = facts.get(cik)
                if not s or not UV.listing_at(info, t)[0]:
                    continue
                n += 1
                rev = known_fn(s["ttm"].get("rev"), t)
                if rev:
                    a = (t - dt.date.fromisoformat(rev[0])).days
                    ages.append(a)
                    fresh += a <= 135
            out[t.isoformat()] = {"n": n, "fresh_share": round(fresh / n, 4) if n else None, "median_age": float(np.median(ages)) if ages else None}
    return out


def compare(facts_v2, facts_v3, uni):
    v2 = freshness(facts_v2, uni, MS.known)
    v3 = freshness(facts_v3, uni, FT.known)
    return {k: {"v2": v2[k], "v3": v3.get(k)} for k in v2}
