"""4.4.1 etapas: nepriklausoma 10-K skaidytuvo validacija (nauja sėkla; imtis užšaldoma prieš vertinimą).

  python -m v5.tenk_indep select   --out out_v5/stage441/tenk_indep_manifest.json
  (manifestas įrašomas į šaką ATSKIRU commit'u PRIEŠ vertinimą)
  python -m v5.tenk_indep evaluate --manifest out_v5/stage441/tenk_indep_manifest.json --out out_v5/stage441/tenk_indep_results.json

Imtis:
- kandidatai – SEC company_tickers_exchange (NYSE, Nasdaq, NYSE American, CBOE), išskyrus 4.3 / 4.4 patikros 80 dokumentų įmones;
- tvarka – sha256(SEED + CIK); kiekvienai įmonei – vienas originalus 10-K, atsitiktinai (pagal tą pačią sėklą) parinktas iš 2019–2026 m.;
- sluoksniai pagal pateikimo agentą (accession prefiksas) su kvotomis; dydis – SEC frames dei:EntityPublicFloat (metai prieš pateikimą).
Vertinimas – tuo skaidytuvo kodu, kuris buvo užfiksuotas prieš atrankos užšaldymą (versija ir git commit įrašomi). Šia imtimi
skaidytuvas NETOBULINAMAS; rasti defektai tik registruojami.
"""
import argparse
import datetime as dt
import gzip
import hashlib
import json
import os
import subprocess
import sys
from collections import Counter

from . import parser_audit as PA
from . import tenk_manual as TM
from .research import evidence as EV
from .research import report as RP
from .sec_client import SecClient

SEED = "investai-v5-stage441-independent-10k-2026-12-06"
YEARS = ("2019-01-01", "2026-12-31")
AGENTS = {  # accession prefiksas → sluoksnis (pavadinimai – pagal viešai žinomus EDGAR agentų CIK; nepatvirtinta SEC dokumentu)
    "0001193125": "Donnelley", "0000950170": "Donnelley", "0001564590": "Donnelley",
    "0001628280": "Workiva",
    "0001104659": "Toppan Merrill", "0001558370": "Toppan Merrill",
    "0001140361": "Broadridge",
    "0001493152": "M2 Compliance",
    "0001213900": "EdgarAgents",
}
QUOTA = {"Donnelley": 20, "Workiva": 20, "Toppan Merrill": 12, "Broadridge": 10, "M2 Compliance": 6, "EdgarAgents": 6, "Self-filed": 10, "Other": 16}
MANUAL_PER_STRATUM = 4
MAX_FETCH = 1500


def stratum(acc, cik):
    p = acc[:10]
    if p in AGENTS:
        return AGENTS[p]
    try:
        return "Self-filed" if int(p) == int(cik) else "Other"
    except ValueError:
        return "Other"


def h(*x):
    return hashlib.sha256((SEED + "|" + "|".join(map(str, x))).encode()).hexdigest()


def excluded_ciks():
    out = set()
    for p in ("out_v5/stage4_parser_audit.json", "out_v5/stage44/parser_audit_after.json"):
        if os.path.exists(p):
            out |= {int(d["cik"]) for d in json.load(open(p))["documents"]}
    return out


def select(cl, today):
    tick = json.loads(cl.get("https://www.sec.gov/files/company_tickers_exchange.json"))
    rows = [dict(zip(tick["fields"], r)) for r in tick["data"]]
    rows = [r for r in rows if r.get("exchange") in ("NYSE", "Nasdaq", "NYSE American", "CBOE")]
    excl = excluded_ciks()
    seen, cand = set(), []
    for r in sorted(rows, key=lambda r: h(r["cik"])):
        if r["cik"] in seen or int(r["cik"]) in excl:
            continue
        seen.add(r["cik"])
        cand.append(r)
    picked, by, tried = [], Counter(), 0
    for r in cand:
        if len(picked) >= sum(QUOTA.values()) or tried >= MAX_FETCH:
            break
        tried += 1
        try:
            sub = json.loads(cl.get(f"https://data.sec.gov/submissions/CIK{int(r['cik']):010d}.json"))
        except Exception:
            continue
        fl = [x for x in EV.filings_table(sub, today.isoformat())
              if x["form"] == "10-K" and YEARS[0] <= x["filing_date"] <= YEARS[1] and x.get("primary_doc")]
        if not fl:
            continue
        f = sorted(fl, key=lambda x: x["accession"])[int(h(r["cik"], "pick"), 16) % len(fl)]
        st = stratum(f["accession"], r["cik"])
        if by[st] >= QUOTA[st]:
            continue
        by[st] += 1
        picked.append({"cik": int(r["cik"]), "ticker": r["ticker"], "name": r["name"], "exchange": r["exchange"], "sic": sub.get("sic"),
                       "accession": f["accession"], "form": f["form"], "filing_date": f["filing_date"], "report_date": f.get("report_date"),
                       "agent_prefix": f["accession"][:10], "stratum": st,
                       "url": EV.SEC_ARCHIVE.format(cik=int(r["cik"]), acc=f["accession"].replace("-", ""), doc=f["primary_doc"])})
    # dydis: public float iš SEC frames (metų prieš pateikimą II ketv. pabaiga)
    years = sorted({int(p["filing_date"][:4]) - 1 for p in picked})
    fl_by = {}
    for y in years:
        try:
            fr = json.loads(cl.get(f"https://data.sec.gov/api/xbrl/frames/dei/EntityPublicFloat/USD/CY{y}Q2I.json"))
            fl_by[y] = {int(x["cik"]): x["val"] for x in fr.get("data", [])}
        except Exception:
            fl_by[y] = {}
    for p in picked:
        p["public_float_usd"] = fl_by.get(int(p["filing_date"][:4]) - 1, {}).get(p["cik"])
    # rankinės peržiūros poaibis – nustatomas PRIEŠ vertinimą: kiekviename sluoksnyje pirmi N pagal sėklos tvarką
    for st in QUOTA:
        mem = sorted((p for p in picked if p["stratum"] == st), key=lambda p: h(p["cik"], "manual"))
        for p in mem[:MANUAL_PER_STRATUM]:
            p["manual_subset"] = True
    meta = {"candidates": len(cand), "submissions_fetched": tried, "by_stratum": dict(by), "quota": QUOTA, "excluded_ciks": len(excl)}
    return picked, meta


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["select", "evaluate"])
    ap.add_argument("--manifest", default="out_v5/stage441/tenk_indep_manifest.json")
    ap.add_argument("--out", default="out_v5/stage441/tenk_indep_results.json")
    ap.add_argument("--skeletons", default="out_v5/stage441/tenk_indep_manual")
    a = ap.parse_args(argv)
    if a.cmd == "select" and os.path.exists(a.manifest):
        raise SystemExit(f"{a.manifest} jau yra – užšaldyta imtis neperrašoma")
    cl = SecClient(cache_dir="work_441/sec_cache")
    if a.cmd == "select":
        today = dt.date.today()
        picked, meta = select(cl, today)
        body = json.dumps(picked, sort_keys=True, ensure_ascii=False)
        man = {"seed": SEED, "created": dt.datetime.now(dt.timezone.utc).isoformat(), "git_commit": os.getenv("GITHUB_SHA"),
               "parser_engine_version": RP.ENGINE_VERSION, "rules": __doc__, "meta": meta, "n": len(picked),
               "documents_sha256": hashlib.sha256(body.encode()).hexdigest(), "documents": picked, "client_stats": cl.stats}
        os.makedirs(os.path.dirname(a.manifest), exist_ok=True)
        json.dump(man, open(a.manifest, "w"), ensure_ascii=False, indent=1)
        print("atrinkta", len(picked), meta, flush=True)
        return 0
    man = json.load(open(a.manifest))
    body = json.dumps(man["documents"], sort_keys=True, ensure_ascii=False)
    assert hashlib.sha256(body.encode()).hexdigest() == man["documents_sha256"], "manifestas pakeistas po užšaldymo"
    os.makedirs(a.skeletons, exist_ok=True)
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    docs = []
    for p in man["documents"]:
        rec = dict(p)
        try:
            html = cl.get(p["url"])
            paras = EV.html_to_paragraphs(html)
            merged, det = EV.split_items_detail(paras)
            items = EV.split_items(paras)
            aud = PA.audit_doc(paras, items, det, merged)
            rec.update({it: aud[it] for it in ("1", "1a", "7", "8")})
            rec["confidence"] = {it: (det.get(it) or {}).get("confidence") for it in ("1", "1a", "7", "8")}
            rec["paragraphs"] = len(merged)
            if p.get("manual_subset"):
                sk = TM.skeleton(merged, det)
                with gzip.open(os.path.join(a.skeletons, f"{p['ticker']}_{p['accession']}.json.gz"), "wt") as fh:
                    json.dump({k: p[k] for k in ("ticker", "accession", "filing_date", "stratum", "agent_prefix", "sic", "url")}
                              | {"status": {it: aud[it]["status"] for it in ("1", "1a", "7", "8")}} | sk, fh)
        except Exception as e:
            rec["error"] = f"{type(e).__name__}: {e}"
        docs.append(rec)
        print(p["ticker"], p["stratum"], {it: (rec.get(it) or {}).get("status") for it in ("1", "1a", "7", "8")}, flush=True)
    ok = [d for d in docs if "error" not in d]
    res = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(), "manifest_sha256": man["documents_sha256"], "seed": man["seed"],
           "parser_engine_version": RP.ENGINE_VERSION, "evaluated_at_commit": head, "n_documents": len(docs), "n_parsed": len(ok),
           "summary": {it: dict(Counter(d[it]["status"] for d in ok)) for it in ("1", "1a", "7", "8")},
           "client_stats": cl.stats, "documents": docs}
    json.dump(res, open(a.out, "w"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
