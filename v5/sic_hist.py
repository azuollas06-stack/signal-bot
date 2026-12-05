"""4.4 etapas: istorinis SIC iš 10-K pateikimų antraščių (SEC, nemokama).

Kiekvienai įmonei – pirmojo ir paskutinio 2012–2022 m. 10-K antraštė (`.hdr.sgml` → ASSIGNED-SIC, t. y. SIC pateikimo metu).
Jei skiriasi – nuskaitomi ir visi tarpiniai 10-K. Rezultatas: {cik: [(pateikimo data, SIC)]} + dabartinis SIC.

  python -m v5.sic_hist --list work_44/sic_tenk_list.json --out out_v5/stage44/sic_hist.json
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import time

from .sec_client import SecClient

SIC_RE = re.compile(r"<ASSIGNED-SIC>\s*(\d{3,4})|STANDARD INDUSTRIAL CLASSIFICATION:[^\[]*\[(\d{3,4})\]", re.I)
T0 = time.time()


def parse_sic(text):
    m = SIC_RE.search(text or "")
    return (m.group(1) or m.group(2)) if m else None


def header_url(cik, acc):
    return f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace('-', '')}/{acc}.hdr.sgml"


def history(cl, cik, tenk):
    """tenk – [(data, accession)] chronologiškai. → [(data, SIC arba None)]."""
    if not tenk:
        return []
    got = {}

    def get(i):
        if i not in got:
            d, a = tenk[i]
            try:
                got[i] = (d, parse_sic(cl.get(header_url(cik, a)).decode("latin-1", "ignore")))
            except Exception as e:
                got[i] = (d, None)
        return got[i]
    first, last = get(0), get(len(tenk) - 1)
    if first[1] != last[1] or first[1] is None:
        for i in range(1, len(tenk) - 1):
            get(i)
    return [got[i] for i in sorted(got)]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", default="work_44/sic_tenk_list.json")
    ap.add_argument("--out", default="out_v5/stage44/sic_hist.json")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    lst = json.load(open(a.list))
    cl = SecClient(cache_dir="work_44/sec_cache_hdr")
    out = {}
    items = sorted(lst.items(), key=lambda kv: int(kv[0]))
    if a.limit:
        items = items[:a.limit]
    # lygiagrečiai (SEC vėlinimas ~0,5 s); bendras SecClient ribotuvas užtikrina ≤ 8 užklausų/s visoms gijoms kartu
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = {cik: ex.submit(history, cl, cik, [tuple(x) for x in v.get("tenk") or []]) for cik, v in items}
        for k, (cik, v) in enumerate(items):
            try:
                h = futs[cik].result()
            except Exception as e:
                h = [("error", str(e)[:80])]
            out[cik] = {"current_sic": v.get("current_sic"), "history": h}
            if k % 500 == 0:
                print(f"[{time.time() - T0:6.0f}s] {k}/{len(items)} {cl.stats}", flush=True)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump({"generated": dt.datetime.now(dt.timezone.utc).isoformat(), "client_stats": cl.stats, "companies": out},
              open(a.out, "w"), separators=(",", ":"))
    print("baigta", cl.stats, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
