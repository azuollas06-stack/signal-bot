"""Finansinių duomenų auditas: finansinių metų pabaigos, pateikimo vėlavimas, pataisymai, duomenų amžius, žymų kilmė."""
import numpy as np
import pandas as pd


def summarize(rows, restat, extra):
    out = {}
    lags = pd.DataFrame(extra.get("lags") or [], columns=["year", "lag"])
    if len(lags):
        out["filing_lag_days_by_period_year"] = {int(y): {"median": float(g.lag.median()), "p90": float(g.lag.quantile(0.9)), "n": int(len(g))}
                                                for y, g in lags[(lags.year >= 2010) & (lags.year <= 2025)].groupby("year")}
    out["fiscal_year_end_month"] = dict(sorted((int(k), v) for k, v in (extra.get("fy_end_month") or {}).items()))
    out["restatements_revenue"] = {**restat, "share": round(restat["multi_value"] / restat["periods"], 4) if restat.get("periods") else None,
                                   "policy": "V3 naudoja ANKSČIAUSIAI pateiktą (originalią) reikšmę – vėlesni pataisymai ankstesnėms prognozėms nenaudojami"}
    if len(rows):
        out["data_age_by_year"] = {int(y): {"median_days": float(g.data_age_days.median()), "stale_share_gt_200d": round(float(g.stale.mean()), 4)}
                                   for y, g in rows.groupby("year")}
        out["revenue_tag_used"] = rows.prov_rev_tag.value_counts().head(10).to_dict()
        out["revenue_tag_used_by_year"] = {int(y): g.prov_rev_tag.value_counts().head(4).to_dict() for y, g in rows.groupby("year")}
    return out
