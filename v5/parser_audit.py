"""10-K skaidytuvo patikra (R6) – 50–100 įmonių, stratifikuota pagal SIC skyrius, fiksuota sėkla. Tik SEC, nemokama.

  python -m v5.parser_audit --n 80 --out out_v5/stage4_parser_audit.json

Imties metodika: SEC company_tickers_exchange (NYSE, Nasdaq, NYSE American / CBOE) → tvarka pagal sha256(sėkla + CIK) →
eilės tvarka imamos įmonės, kurių naujausias originalus 10-K pateiktas per 30 mėn., kol užpildomos SIC skyrių kvotos
(po 9; jei skyriuje įmonių mažiau – likutis paskirstomas kitiems). Rezultatai – automatinės euristikos, ne rankinė peržiūra.
"""
import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from collections import Counter

from .research import evidence as EV
from .sec_client import SecClient

DIVISIONS = [("A", "Žemės ūkis", 100, 999), ("B", "Kasyba", 1000, 1499), ("C", "Statyba", 1500, 1799), ("D", "Gamyba", 2000, 3999),
             ("E", "Transportas, ryšiai, komunalinės", 4000, 4999), ("F", "Didmeninė prekyba", 5000, 5199), ("G", "Mažmeninė prekyba", 5200, 5999),
             ("H", "Finansai, draudimas, NT", 6000, 6799), ("I", "Paslaugos", 7000, 8999), ("J", "Viešasis administravimas", 9100, 9999)]
SEED = "investai-v5-stage4-parser-audit-1"
KW = {"1": (re.compile(r"\b(products?|services?|customers?|employees|competition|competitors?|segments?|operations)\b", re.I), 3),
      "1a": (re.compile(r"\b(risks?|adversely|could|may)\b", re.I), 10),
      "7": (re.compile(r"(results of operations|liquidity|capital resources|net (sales|revenues?)|revenues?)", re.I), 2),
      "8": (re.compile(r"(balance sheets?|statements? of (operations|income|earnings|cash flows)|notes to)", re.I), 2)}
MIN_CHARS = {"1": 2000, "1a": 2000, "7": 2000, "8": 2000}
XREF = re.compile(r"(incorporated (herein )?by reference|appears? (on|in) pages?|is (included|contained) in|see (the )?information (under|in))", re.I)
NOT_REQ = re.compile(r"(not required|smaller reporting compan(y|ies)|not applicable)", re.I)
# 4.4: auditoriaus išvados antraštė – tik pastraipos pradžioje (GLRE: nuoroda „see “Report of Independent …” in the Exhibits“
# MD&A tekste nėra užteršimas; patikrinta rankiniu būdu). Kitos žymės – kaip 4.3.
CONTAM = re.compile(r"(KNOW ALL (MEN|PERSONS) BY THESE PRESENTS|Pursuant to the requirements of (Section 13|the Securities Exchange Act)|"
                    r"^\s*Report of Independent Registered Public Accounting Firm|^/s/)", re.I | re.M)


def division(sic):
    try:
        x = int(sic)
    except (TypeError, ValueError):
        return None
    return next((d for d in DIVISIONS if d[2] <= x <= d[3]), None)


ITEM_WORD = re.compile(r"\bitem\b", re.I)


NA_RE = re.compile(r"^(notapplicable|none|omitted|n/?a|notrequired)\.?$")


def contam_context(text, width=120):
    m = CONTAM.search(text or "")
    return None if not m else text[max(0, m.start() - width):m.end() + width]


def section_status(item, paras, det_item=None, present_anywhere=True, n_items_found=99):
    """Vienos dalies būsena.
    Tikrai nėra (ne skaidymo klaida): not_applicable (parašyta „Not applicable“ / „None“), not_required (1A mažoms įmonėms),
    not_present (punkto nėra nei turinyje, nei tekste, nors kitų punktų antraštės rastos).
    Skaidymo problema: missing, short, cross_reference, suspect_assignment, contaminated, boundary_leak, insufficient_data (ribos neaiškios)."""
    if det_item and det_item.get("confidence") == "uncertain":
        return "insufficient_data", det_item.get("chars", 0)
    text = "\n".join(paras or [])
    n = len(text)
    if not paras:
        return ("not_present" if not present_anywhere and n_items_found >= 8 else "missing"), n
    if NA_RE.match(re.sub(r"\s", "", text).lower()):
        return "not_applicable", n
    if item != "8" and CONTAM.search(text):
        return "contaminated", n
    if any(len(p) < 200 and (EV.ITEM_RE.match(p) or (EV.heading_item(p) or item).lower() != item) for p in paras):
        return "boundary_leak", n
    if n < MIN_CHARS[item]:
        if NOT_REQ.search(text) and item == "1a":
            return "not_required", n
        if XREF.search(text):
            return "cross_reference", n
        return "short", n
    rx, k = KW[item]
    if len(rx.findall(text[:20000])) < k:
        return "suspect_assignment", n
    return "ok", n


ABSENT_OK = ("ok", "not_required", "not_applicable", "not_present")


def audit_doc(paras, items, det=None, merged=None):
    out = {}
    merged = merged if merged is not None else paras
    found = {EV.ITEM_RE.match(p).group(1).lower() for p in merged if len(p) < 200 and EV.ITEM_RE.match(p)}
    for it in ("1", "1a", "7", "8"):
        present = it in found or any(len(p) < 200 and (EV.heading_item(p) or "").lower() == it for p in merged)
        st, n = section_status(it, items.get(it), (det or {}).get(it), present, len(found))
        out[it] = {"status": st, "chars": n, "head": ((items.get(it) or [""])[0])[:120]}
        if st == "contaminated":
            out[it]["contam_context"] = contam_context("\n".join(items.get(it) or []))
    conc = Counter(EV.classify_concentration(s)[0] for p in items.get("8", []) for s in EV.SENT_RE.split(p))
    out["notes_concentration_sentences"] = {k: v for k, v in conc.items() if k}
    out["paragraphs"] = len(paras)
    if any(out[it]["status"] not in ABSENT_OK for it in ("1", "1a", "7", "8")):
        # diagnostika: trumpos pastraipos su žodžiu „item“ (kaip dokumente užrašytos antraštės), be viso teksto
        out["item_like_paragraphs"] = [p[:100] for p in paras if len(p) < 200 and ITEM_WORD.search(p)][:40]
    return out


def sample(client, n, today):
    tick = json.loads(client.get("https://www.sec.gov/files/company_tickers_exchange.json"))
    rows = [dict(zip(tick["fields"], r)) for r in tick["data"]]
    rows = [r for r in rows if r.get("exchange") in ("NYSE", "Nasdaq", "NYSE American", "CBOE")]
    seen, cand = set(), []
    for r in sorted(rows, key=lambda r: hashlib.sha256(f"{SEED}{r['cik']}".encode()).hexdigest()):
        if r["cik"] in seen:
            continue
        seen.add(r["cik"])
        cand.append(r)
    quota = {d[0]: max(1, n // len(DIVISIONS)) for d in DIVISIONS}
    lo = (today - dt.timedelta(days=913)).isoformat()
    elig, tried = [], 0
    for r in cand[:500]:                                   # ne daugiau 500 submissions užklausų
        tried += 1
        try:
            sub = json.loads(client.get(f"https://data.sec.gov/submissions/CIK{int(r['cik']):010d}.json"))
        except Exception:
            continue
        d = division(sub.get("sic"))
        rows_ = EV.filings_table(sub, today.isoformat())
        tk, am = EV.latest_annual(rows_)
        if d is None or not tk or tk["form"] != "10-K" or tk["filing_date"] < lo or not tk.get("primary_doc"):
            continue
        any_latest = EV.latest(rows_, ("10-K", "10-K/A"))
        elig.append({"cik": int(r["cik"]), "ticker": r["ticker"], "name": r["name"], "exchange": r["exchange"], "sic": sub.get("sic"),
                     "division": d[0], "division_name": d[1], "filing": tk, "later_amendment": am,
                     "latest_annual_is_amendment": bool(any_latest and any_latest["form"] == "10-K/A")})
    picked, by_div = [], Counter()
    for e in elig:                                         # 1 etapas – skyrių kvotos
        if by_div[e["division"]] < quota[e["division"]]:
            picked.append(e)
            by_div[e["division"]] += 1
    for e in elig:                                         # 2 etapas – likutis iš eilės (jei skyriuje įmonių per mažai)
        if len(picked) >= n:
            break
        if e not in picked:
            picked.append(e)
            by_div[e["division"]] += 1
    picked = picked[:n]
    return picked, {"candidates_tried": tried, "by_division": dict(by_div), "quota": quota}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=80)
    ap.add_argument("--out", default="out_v5/stage4_parser_audit.json")
    a = ap.parse_args(argv)
    today = dt.date.today()
    cl = SecClient(cache_dir="work_v5/sec_cache_audit")
    picked, meta = sample(cl, a.n, today)
    docs = []
    for p in picked:
        f = p["filing"]
        url = EV.SEC_ARCHIVE.format(cik=p["cik"], acc=f["accession"].replace("-", ""), doc=f["primary_doc"])
        rec = {k: p[k] for k in ("cik", "ticker", "name", "exchange", "sic", "division", "division_name", "latest_annual_is_amendment")}
        rec.update(form=f["form"], accession=f["accession"], filing_date=f["filing_date"], report_date=f.get("report_date"),
                   acceptance=f.get("acceptance"), later_amendment=(p["later_amendment"] or {}).get("accession"), url=url)
        acc_date = (f.get("acceptance") or "")[:10]
        rec["filing_date_ok"] = bool(f["filing_date"] <= today.isoformat() and (not acc_date or 0 <= (dt.date.fromisoformat(f["filing_date"])
                                                                                                         - dt.date.fromisoformat(acc_date)).days <= 3))
        try:
            html = cl.get(url)
            paras = EV.html_to_paragraphs(html)
            merged, det = EV.split_items_detail(paras)
            rec.update(audit_doc(paras, EV.split_items(paras), det, merged))
        except Exception as e:
            rec["error"] = f"{type(e).__name__}: {e}"
        docs.append(rec)
        print(p["ticker"], {k: rec.get(k, {}).get("status") for k in ("1", "1a", "7", "8")}, flush=True)
    ok = [d for d in docs if "error" not in d]
    summ = {it: dict(Counter(d[it]["status"] for d in ok)) for it in ("1", "1a", "7", "8")}
    by_div = {}
    for d in ok:
        by_div.setdefault(d["division"], Counter()).update({f"{it}:{d[it]['status']}" for it in ("1", "1a", "7", "8")})
    res = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(), "seed": SEED, "n_requested": a.n, "n_documents": len(docs),
           "n_parsed": len(ok), "sample_meta": meta, "summary": summ, "by_division": {k: dict(v) for k, v in by_div.items()},
           "original_selected": sum(1 for d in docs if d["form"] == "10-K"),
           "latest_annual_was_amendment": sum(1 for d in docs if d["latest_annual_is_amendment"]),
           "filing_date_ok": sum(1 for d in docs if d["filing_date_ok"]), "client_stats": cl.stats, "documents": docs}
    import os
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    json.dump(res, open(a.out, "w"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
