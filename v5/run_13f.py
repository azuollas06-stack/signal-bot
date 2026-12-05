"""SEC 13F duomenų rinkiniai → institucinių turėtojų skaičius ketvirčių pabaigoms (PIT). Tik SEC, nemokama.

  python -m v5.run_13f --out work_13f

Rezultatai: grid_13f.csv.gz (t, ref_quarter, cusip6, holders, shares, value_usd), names_13f.csv.gz (cusip6, name, count),
subs_13f.csv.gz (visi naudoti pateikimai), diag_13f.json (kiekvienos datos diagnostika, šaltiniai, SHA-256).
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import random
import sys
import time

import pandas as pd

from . import f13 as F
from .sec_client import SecClient

T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="work_13f")
    ap.add_argument("--max-zips", type=int, default=0, help="tik bandymui")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    cl = SecClient(cache_dir=os.path.join(a.out, "cache"))
    urls = F.discover(cl)
    if a.max_zips:
        urls = urls[:a.max_zips]
    log(f"13F rinkinių: {len(urls)}")
    sources, subs = [], []
    for u in urls:
        tag = u.rsplit("/", 1)[-1].replace("_form13f.zip", "")
        zp = os.path.join(a.out, "cache", tag + ".zip")
        hp = os.path.join(a.out, f"hold_{tag}.csv.gz")
        try:
            cl.get(u, stream_to=zp)
            src = {"tag": tag, "url": u, "bytes": os.path.getsize(zp), "sha256": sha(zp), "retrieved_at": dt.datetime.now(dt.timezone.utc).isoformat()}
            sub, hold, nm = F.process_zip(zp, tag)
            sub.to_csv(os.path.join(a.out, f"subs_{tag}.csv.gz"), index=False)
            hold.to_csv(hp, index=False)
            nm.to_csv(os.path.join(a.out, f"names_{tag}.csv.gz"), index=False)
            src.update(filings=len(sub), positions=len(hold), dropped_non_equity_issue_code=hold.attrs.get("dropped_non_equity_issue_code"))
            subs.append(sub)
            os.remove(zp)
            log(f"  {tag}: pateikimų {len(sub)}, pozicijų {len(hold)}")
        except Exception as e:
            src = {"tag": tag, "url": u, "error": f"{type(e).__name__}: {e}"}
            log(f"  {tag}: KLAIDA {src['error']}")
        sources.append(src)
    S = pd.concat(subs, ignore_index=True).drop_duplicates("accession", keep="last")
    S.to_csv(os.path.join(a.out, "subs_13f.csv.gz"), index=False)
    zip_of = dict(zip(S.accession, S.zip))
    cache = {}

    def load(acc):
        need = sorted({zip_of[x] for x in acc if x in zip_of})
        for z in need:
            if z not in cache:
                if len(cache) >= 4:
                    cache.pop(next(iter(cache)))
                cache[z] = pd.read_csv(os.path.join(a.out, f"hold_{z}.csv.gz"), dtype={"cusip6": str, "accession": str})
        return pd.concat([cache[z] for z in need], ignore_index=True) if need else pd.DataFrame(columns=["accession", "cusip6", "shares", "value_usd"])

    last_filed = dt.date.fromisoformat(S.filed.max())
    grid_t = [t for t in F.quarter_ends(F.FIRST_RELIABLE_T, last_filed)]
    grids, diags = [], []
    for t in grid_t:
        g, info = F.holders_at(S, load, t)
        diags.append(info)
        if g is not None:
            grids.append(g)
        log(f"  t={t}: {info.get('filers')} valdytojų, emitentų {0 if g is None else len(g)}")
    G = pd.concat(grids, ignore_index=True)
    G.to_csv(os.path.join(a.out, "grid_13f.csv.gz"), index=False)
    # PIT apsauga: kiekvienai datai panaudoti tik pateikimai su filed ≤ t ir ref_quarter + 45 d. ≤ t
    viol = 0
    for info in diags:
        if info.get("status") != "ok":
            continue
        t, q = dt.date.fromisoformat(info["t"]), dt.date.fromisoformat(info["ref_quarter"])
        viol += int((t - q).days < F.DELAY_DAYS)
    # atsitiktinė patikra: perskaičiavus tik su pateikimais ≤ t rezultatas nesikeičia
    rnd = random.Random(42)
    checks = []
    for t in rnd.sample([x for x in grid_t if x >= F.FIRST_RELIABLE_T], k=min(4, len(grid_t))):
        g1, _ = F.holders_at(S, load, t)
        g2, _ = F.holders_at(S[S.filed <= t.isoformat()], load, t)
        same = g1 is not None and g2 is not None and g1.sort_values("cusip6").holders.tolist() == g2.sort_values("cusip6").holders.tolist()
        checks.append({"t": t.isoformat(), "identical_after_truncation": bool(same)})
    names = pd.concat([pd.read_csv(os.path.join(a.out, f"names_{s['tag']}.csv.gz"), dtype={"cusip6": str}) for s in sources if "error" not in s])
    names = names.groupby(["cusip6", "name"], as_index=False)["count"].sum()
    names.to_csv(os.path.join(a.out, "names_13f.csv.gz"), index=False)
    out = {"finished": dt.datetime.now(dt.timezone.utc).isoformat(), "sources": sources, "grid": diags, "delay_days": F.DELAY_DAYS,
           "first_reliable_t": F.FIRST_RELIABLE_T.isoformat(), "last_filed": last_filed.isoformat(), "pit_delay_violations": viol,
           "pit_truncation_checks": checks, "client_stats": cl.stats, "filings_total": len(S),
           "kinds": S.kind.value_counts().to_dict(), "grid_rows": len(G),
           "dropped_non_equity_issue_code": sum(int(x.get("dropped_non_equity_issue_code") or 0) for x in sources)}
    json.dump(out, open(os.path.join(a.out, "diag_13f.json"), "w"), ensure_ascii=False, indent=1, default=str)
    log("baigta")
    return 0 if viol == 0 and all(c["identical_after_truncation"] for c in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
