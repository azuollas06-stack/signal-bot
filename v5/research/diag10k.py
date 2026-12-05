"""10-K skaidymo diagnostika (be AI, be registro įrašų): kuri metinė ataskaita pasirinkta ir kokie punktai rasti.
Naudojimas: python -m v5.research.diag10k --ticker MO --date 2026-12-05"""
import argparse
import json
import os

import config as C
from v5 import store as ST

from . import evidence as EV
from .run import WORK, resolve_cik


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticker", required=True)
    ap.add_argument("--date", required=True)
    a = ap.parse_args(argv)
    ua = C.SEC_USER_AGENT
    raw = ST.RawStore(os.path.join(WORK, "raw"))
    cik, _ = resolve_cik(a.ticker, ua, raw)
    sub = json.loads(EV.fetch(EV.SEC_SUBMISSIONS.format(cik=cik), ua, raw)[0])
    rows = EV.filings_table(sub, a.date)
    tk, am = EV.latest_annual(rows)
    print(f"== {a.ticker} cik={cik} pasirinkta: {tk and (tk['form'], tk['accession'], tk['filing_date'])}; vėlesnis pakeitimas: "
          f"{am and (am['form'], am['accession'], am['filing_date'])}")
    if not tk:
        return 0
    html, _ = EV.fetch(EV.SEC_ARCHIVE.format(cik=cik, acc=tk["accession"].replace("-", ""), doc=tk["primary_doc"]), ua, raw)
    paras = EV.html_to_paragraphs(html)
    heads = [(i, p[:70]) for i, p in enumerate(paras) if len(p) < 200 and EV.ITEM_RE.match(p)]
    print(f"pastraipų: {len(paras)}; punktų antraščių: {len(heads)}")
    for i, h in heads:
        m = EV.ITEM_RE.match(paras[i]).group(1).lower()
        if m in ("1", "1a", "7"):
            nxt = next((x for x in range(i + 1, len(paras)) if len(paras[x]) < 200 and (EV.ITEM_RE.match(paras[x]) or EV.STOP_RE.match(paras[x])
                        or (m != "8" and EV.AUDIT_RE.match(paras[x])))), len(paras))
            print(f"    antraštė {i} {h!r} → riba {nxt} {paras[nxt][:60]!r}" if nxt < len(paras) else f"    antraštė {i} {h!r} → iki galo",
                  sum(len(q) for q in paras[i + 1:nxt]))
    items = EV.split_items(paras)
    for k in ("1", "1a", "7", "8"):
        ps = items.get(k, [])
        first = next((p for p in ps if len(p) >= 200), "")
        print(f"  Item {k}: {len(ps)} pastr., {sum(map(len, ps))} simb.; pirma ilga: {first[:140]!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
