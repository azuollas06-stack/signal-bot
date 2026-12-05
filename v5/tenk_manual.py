"""4.4 etapas: 10-K rankinės peržiūros medžiaga (SEC, nemokama).

Kiekvienam atrinktam dokumentui įrašomas „skeletas“: visos trumpos pastraipos (< 200 simb. – antraštės, turinys, puslapiai)
pilnai, ilgos – tik pradžia ir ilgis; parinktos skaidymo ribos su kandidatais; parašų / auditoriaus / priedų žymių vietos.
Skeleto pakanka antraštėms ir riboms įvertinti rankiniu būdu ir regresiniams testams (be viso teksto kopijavimo).

  python -m v5.tenk_manual --audit out_v5/stage4_parser_audit.json --out out_v5/stage44/tenk_manual
"""
import argparse
import gzip
import json
import os
import re
import sys

from .research import evidence as EV
from .sec_client import SecClient
from . import parser_audit as PA

MARKERS = {"signature": re.compile(r"^\s*(SIGNATURES?|Pursuant to the requirements of (Section 13|the Securities Exchange Act))", re.I),
           "auditor": EV.AUDIT_RE, "power_of_attorney": re.compile(r"KNOW ALL (MEN|PERSONS) BY THESE PRESENTS|POWER OF ATTORNEY", re.I),
           "exhibits": re.compile(r"^\s*(EXHIBIT INDEX|Exhibits? and Financial Statement Schedules)", re.I),
           "title_business": re.compile(r"^\s*(business|description of (the )?business)\s*\.?$", re.I),
           "title_risk": re.compile(r"^\s*risk factors\s*\.?$", re.I),
           "title_mdna": re.compile(r"^\s*management.{0,3}s discussion and analysis", re.I),
           "title_fs": re.compile(r"^\s*(consolidated )?financial statements( and supplementary data)?\s*\.?$", re.I)}
GOOD_AGENTS = ("0001193125", "0001628280", "0001104659", "0001140361")


def select(audit, n_extra_ok=10):
    docs = [d for d in audit["documents"] if "error" not in d]
    bad = [d for d in docs if any(d[i]["status"] not in ("ok", "not_required") for i in ("1", "1a", "7", "8"))]
    fixed = [d for d in docs if d["ticker"] in ("ALIS", "HOUR", "GNLN", "IVF", "VNOM", "BCTX")]
    rest = sorted((d for d in docs if d not in bad and d not in fixed), key=lambda d: (d["accession"][:10] not in GOOD_AGENTS, d["accession"]))
    by_agent, extra = {}, []
    for d in rest:                                   # po 2–3 sėkmingus iš kiekvieno dažno agento (kontrolė)
        a = d["accession"][:10]
        if by_agent.get(a, 0) < 3 and len(extra) < n_extra_ok:
            extra.append(d)
            by_agent[a] = by_agent.get(a, 0) + 1
    seen, out = set(), []
    for d in bad + fixed + extra:
        if d["accession"] not in seen:
            seen.add(d["accession"])
            out.append(d)
    return out


def skeleton(paras, det):
    sk = []
    for i, p in enumerate(paras):
        if len(p) < 200:
            sk.append([i, p, len(p)])
        else:
            sk.append([i, p[:80], len(p)])
    marks = {k: [i for i, p in enumerate(paras) if len(p) < 300 and rx.search(p)] for k, rx in MARKERS.items()}
    return {"paragraphs": sk, "markers": marks, "split": det}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit", default="out_v5/stage4_parser_audit.json")
    ap.add_argument("--out", default="out_v5/stage44/tenk_manual")
    a = ap.parse_args(argv)
    audit = json.load(open(a.audit))
    os.makedirs(a.out, exist_ok=True)
    cl = SecClient(cache_dir="work_44/sec_cache_10k")
    index = []
    for d in select(audit):
        try:
            html = cl.get(d["url"]).decode("utf-8", "ignore")
            paras = EV.html_to_paragraphs(html)
            merged, det = EV.split_items_detail(paras)
            items = EV.split_items(paras)
            aud = PA.audit_doc(paras, items, det, merged)
            st = {it: aud[it]["status"] for it in ("1", "1a", "7", "8")}
            ctx = {it: aud[it].get("contam_context") for it in ("1", "1a", "7", "8") if aud[it].get("contam_context")}
            sk = skeleton(merged, det)
            fn = f"{d['ticker']}_{d['accession']}.json.gz"
            with gzip.open(os.path.join(a.out, fn), "wt") as fh:
                json.dump({"ticker": d["ticker"], "accession": d["accession"], "filing_date": d["filing_date"], "agent": d["accession"][:10],
                           "sic": d["sic"], "url": d["url"], "status_now": st, "contam_context": ctx, **sk}, fh)
            index.append({"ticker": d["ticker"], "accession": d["accession"], "filing_date": d["filing_date"], "agent": d["accession"][:10],
                          "sic": d["sic"], "division": d["division"], "status_4_3": {i: d[i]["status"] for i in ("1", "1a", "7", "8")},
                          "status_now": st, "n_paragraphs": len(merged), "file": fn})
            print(d["ticker"], st, flush=True)
        except Exception as e:
            index.append({"ticker": d["ticker"], "accession": d["accession"], "error": f"{type(e).__name__}: {e}"})
    json.dump({"documents": index, "client_stats": cl.stats}, open(os.path.join(a.out, "index.json"), "w"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
