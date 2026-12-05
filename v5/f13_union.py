"""4.4 etapas: įmonėms su keliais CUSIP6 – tiksli skirtingų valdytojų sąjunga (palyginimui su didžiausios reikšmės taisykle).

Atsisiunčiami tik tie SEC 13F rinkiniai, kuriuose yra metų pabaigų (2013–2021) ataskaitinių ketvirčių pateikimai. Ta pati PIT
logika kaip `f13.holders_at` (q*, filed ≤ t, pataisos).

  python -m v5.f13_union --groups work_44/f13_multi_groups.json --subs work_13f/subs_13f.csv.gz --out out_v5/stage44/f13_union.json
"""
import argparse
import datetime as dt
import json
import os
import sys
from collections import defaultdict

import pandas as pd

from . import f13 as F
from .sec_client import SecClient


def union_counts(groups, eff_holdings):
    """groups – [{"cik", "t", "cusip6": [...]}]; eff_holdings – {t: DataFrame(filer, cusip6, shares>0)} → [{cik, t, union, max, sum}]."""
    out = []
    for g in groups:
        h = eff_holdings.get(g["t"])
        if h is None:
            continue
        x = h[h.cusip6.isin(g["cusip6"])]
        per = x.groupby("cusip6").filer.nunique()
        out.append({"cik": g["cik"], "t": g["t"], "union": int(x.filer.nunique()), "max": int(per.max()) if len(per) else 0,
                    "sum": int(per.sum()) if len(per) else 0})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--groups", default="work_44/f13_multi_groups.json")
    ap.add_argument("--subs", default="work_13f/subs_13f.csv.gz")
    ap.add_argument("--out", default="out_v5/stage44/f13_union.json")
    a = ap.parse_args(argv)
    groups = json.load(open(a.groups))
    subs = pd.read_csv(a.subs, dtype={"accession": str, "zip": str})
    need_c6 = {c for g in groups for c in g["cusip6"]}
    ts = sorted({g["t"] for g in groups})
    cl = SecClient(cache_dir="work_44/cache_13f")
    url_of = {u.rsplit("/", 1)[-1].replace("_form13f.zip", ""): u for u in F.discover(cl)}
    eff_h, info = {}, {}
    hold_cache = {}
    for t in ts:
        td = dt.date.fromisoformat(t)
        q = F.ref_quarter(td)
        per = subs[(subs.period == q.isoformat()) & (subs.filed <= t)]
        eff, diag = F.effective(per, td)
        acc = {x: f for f, v in eff.items() for x in v}
        zips = sorted(set(per[per.accession.isin(acc)].zip))
        parts = []
        for z in zips:
            if z not in hold_cache:
                zp = os.path.join("work_44", "cache_13f", z + ".zip")
                os.makedirs(os.path.dirname(zp), exist_ok=True)
                cl.get(url_of[z], stream_to=zp)
                _, hold, _ = F.process_zip(zp, z)
                hold_cache[z] = hold[hold.cusip6.isin(need_c6)]
                os.remove(zp)
            parts.append(hold_cache[z])
        h = pd.concat(parts, ignore_index=True)
        h = h[h.accession.isin(set(acc)) & (h.shares > 0)].assign(filer=lambda d: d.accession.map(acc))
        eff_h[t] = h[["filer", "cusip6", "shares"]]
        info[t] = {"ref_quarter": q.isoformat(), "zips": zips, "filers": len(eff)}
        print(t, info[t], flush=True)
    rows = union_counts(groups, eff_h)
    df = pd.DataFrame(rows)
    summ = {}
    if len(df):
        df["union_over_max"] = df.union / df["max"].where(df["max"] > 0)
        df["sum_over_union"] = df["sum"] / df.union.where(df.union > 0)
        summ = {"rows": len(df), "union_over_max_quantiles": {str(q): round(float(df.union_over_max.quantile(q)), 4) for q in (.5, .75, .9, .99)},
                "share_union_eq_max": round(float((df.union == df["max"]).mean()), 4),
                "share_union_gt_max_by_10pct": round(float((df.union_over_max > 1.1).mean()), 4),
                "sum_over_union_quantiles": {str(q): round(float(df.sum_over_union.quantile(q)), 4) for q in (.5, .9, .99)},
                "largest_gaps": df.sort_values("union_over_max", ascending=False).head(15).to_dict("records")}
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump({"generated": dt.datetime.now(dt.timezone.utc).isoformat(), "dates": info, "summary": summ, "client_stats": cl.stats},
              open(a.out, "w"), ensure_ascii=False, indent=1, default=str)
    print("baigta", summ.get("rows"), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
