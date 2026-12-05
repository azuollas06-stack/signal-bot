"""V5 3 etapas – vienos įmonės tyrimas.

  python -m v5.research.run --ticker AXON [--date 2026-12-05] [--provider none|openai|anthropic] [--model claude-haiku-5-5] [--max-usd 0.25]

Gaunami tik tos įmonės SEC failai (submissions, companyfacts, naujausias 10-K iki datos) ir mėnesio kaina.
Rezultatas užšaldomas research_registry/. Jokių rekomendacijų, reitingų ar bendro balo.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import sys

import pandas as pd

import config as C
from v2 import prices as PR
from v5 import store as ST

from . import ai as AI
from . import deterministic as DT
from . import evidence as EV
from . import registry as RG
from . import render as RD
from . import report as RP
from . import schema as SC

WORK = os.getenv("V5_WORK", "work_v5")


def resolve_cik(ticker, ua, raw):
    data, _ = EV.fetch("https://www.sec.gov/files/company_tickers.json", ua, raw)
    for v in json.loads(data).values():
        if v["ticker"].upper() == ticker.upper():
            return int(v["cik_str"]), v["title"]
    raise SystemExit(f"tickeris {ticker} nerastas SEC sąraše")


def month_price(ticker, research_date):
    """Paskutinio PILNO mėnesio, pasibaigusio ≤ tyrimo datos, faktinė (ne vėliau skaidymais pakoreguota) uždarymo kaina."""
    px = PR.download_monthly([ticker], log=lambda *a: None).get(ticker)
    if px is None or px.empty:
        return None
    rd = pd.Timestamp(research_date)
    ok = [i for i in px.index if (i + pd.offsets.MonthEnd(0)) <= rd]
    if not ok:
        return None
    m = ok[-1]
    month_end = (m + pd.offsets.MonthEnd(0)).date()
    close = PR.as_traded(px, month_end)
    return {"ticker": ticker, "month": m.strftime("%Y-%m"), "month_end": month_end.isoformat(), "close": round(float(close), 4),
            "source": "Yahoo Finance", "retrieved_at": EV.now()}


def stage2_features(cf, research_date, price):
    """2 etapo požymiai (tas pats kodas, PIT tyrimo datai) – papildomi duomenys, ne modelio balai."""
    try:
        from v3 import features as FT
        from v3 import xbrl as XB
        from v4 import features_v4 as F4
        from v5 import features_v5 as F5
        F4.extend_xbrl()
        F5.extend_xbrl()
        s = XB.company_series(cf)
        if not s:
            return {"status": "nėra XBRL serijų"}
        t = dt.date.fromisoformat(research_date)
        sh = FT.known(s["inst"].get("shares"), t, 400)
        mcap = price["close"] * sh[1] if price and sh else None
        f, prov = FT.features_fin(s, t, mcap) if mcap else (None, "nėra kapitalizacijos")
        if not f:
            return {"status": f"neapskaičiuota: {prov}"}
        row = FT.row(f)
        row.update(F5.extra5(s, t, {**row, "cash": f.get("cash"), "debt": f.get("debt")}))
        keep = ("rev_g", "g0", "rev_cagr3", "gm", "gm_stab", "roa", "roic", "fcf_margin", "cfo_pos_share", "cash_runway_y", "netdebt_ebitda",
                "int_cov", "dilution", "sbc_rev", "ni_g", "cash_conv", "op_consistency", "lease_to_assets", "debt_due12_to_cash")
        return {"status": "ok", "as_of": research_date, "values": {k: (None if row.get(k) is None or row.get(k) != row.get(k) else round(float(row[k]), 4)) for k in keep},
                "note": "Apskaičiuota 2 etapo kodu (PIT). 2 etapo modeliai neišsaugoti, todėl jų balai NEGENERUOJAMI; "
                        "2 etapo validacija: žlugimo / bankroto / kokybės modeliai lenkė paprastas taisykles, grąžos modeliai – ne."}
    except Exception as e:
        return {"status": f"klaida: {type(e).__name__}"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticker", required=True)
    ap.add_argument("--cik", type=int)
    ap.add_argument("--date", default=dt.date.today().isoformat())
    ap.add_argument("--provider", default="none", choices=sorted(AI.PROVIDERS - {"mock"}))
    ap.add_argument("--model", default=None, help="numatytasis pagal tiekėją: openai → gpt-6-luna, anthropic → claude-haiku-5-5")
    ap.add_argument("--max-usd", type=float, default=0.25)
    ap.add_argument("--run-budget-usd", type=float, default=None,
                    help="viso paleidimo (kelių bendrovių) AI išlaidų riba; kvietimas nedaromas, jei jau išleista + blogiausias įvertis > riba")
    ap.add_argument("--run-ledger-start", type=int, default=0, help="AI apskaitos įrašų skaičius paleidimo pradžioje")
    a = ap.parse_args(argv)
    rd = a.date
    if rd > dt.date.today().isoformat():
        raise SystemExit("tyrimo data negali būti ateityje")
    ua = C.SEC_USER_AGENT
    raw = ST.RawStore(os.path.join(WORK, "raw"))
    cik, title = (a.cik, None) if a.cik else resolve_cik(a.ticker, ua, raw)
    sub_b, sub_m = EV.fetch(EV.SEC_SUBMISSIONS.format(cik=cik), ua, raw)
    cf_b, cf_m = EV.fetch(EV.SEC_FACTS.format(cik=cik), ua, raw)
    sub, cf = json.loads(sub_b), json.loads(cf_b)
    company = {"ticker": a.ticker.upper(), "cik": cik, "name": sub.get("name") or title, "sic": sub.get("sic") or None}
    rows = EV.filings_table(sub, rd)
    tk, tk_amend = EV.latest_annual(rows)
    tenk = None
    if tk and tk["primary_doc"]:
        url = EV.SEC_ARCHIVE.format(cik=cik, acc=tk["accession"].replace("-", ""), doc=tk["primary_doc"])
        html, hm = EV.fetch(url, ua, raw)
        paras = EV.html_to_paragraphs(html)
        tenk = {"row": tk, "url": url, "paragraphs": paras, "items": EV.split_items(paras), "sha256": hm["sha256"], "retrieved_at": hm["retrieved_at"],
                "later_amendment": tk_amend}
    price = month_price(company["ticker"], rd)
    reg = EV.Registry(rd)
    B = DT.build(reg, rd, company, sub, cf, tenk, price)
    snap_parts = [sub_m["sha256"], cf_m["sha256"], tenk["sha256"] if tenk else "-", json.dumps(price, sort_keys=True, default=str) if price else "-"]
    snapshot = "snap-" + hashlib.sha256("|".join(snap_parts + [rd]).encode()).hexdigest()[:16]
    ai_result = usage = None
    model = (a.model or AI.DEFAULT_MODEL.get(a.provider)) if a.provider != "none" else None
    if a.provider != "none":
        draft = RP.assemble(company, rd, reg, B, snapshot, a.provider, model)
        pack = AI.evidence_pack(draft)
        if a.run_budget_usd is not None:
            spent = sum(x.get("cost_usd") or 0 for x in AI._ledger()[a.run_ledger_start:])
            worst = AI.estimate_cost(model, len(AI.SYSTEM) + len(pack), 25000)
            print(f"paleidimo biudžetas: išleista {spent:.4f} $, blogiausias šio kvietimo įvertis {worst:.4f} $, riba {a.run_budget_usd} $")
            if spent + worst > a.run_budget_usd:
                raise SystemExit(f"STOP: paleidimo biudžetas ({a.run_budget_usd} $) būtų viršytas – kvietimas nedaromas")
        txt, usage = AI.call(a.provider, model, pack, max_usd=a.max_usd)
        ai_result = AI.validate_ai(txt, draft)
    rep = RP.assemble(company, rd, reg, B, snapshot, a.provider, model, ai_result, usage)
    rep["stage2_features"] = stage2_features(cf, rd, price)
    if ai_result is not None:                     # neapdorotas AI atsakymas užšaldomas kartu (kilmei ir auditui)
        rep["ai_raw_response"] = {"sha256": hashlib.sha256(txt.encode()).hexdigest(), "chars": len(txt), "text": txt}
    rep["meta"]["raw_ids"] = [x for x in (sub_m["raw_id"], cf_m["raw_id"]) if x]
    errs = SC.validate_report(rep)
    if errs:
        print("SCHEMOS KLAIDOS:", errs[:10])
        return 1
    md = RD.render(rep)
    d, man = RG.freeze(rep, md)
    print(json.dumps({"frozen": d, "report_id": rep["meta"]["report_id"], "confidence": rep["confidence"]["level"],
                      "claims": rep["confidence"]["counts"]["claims_by_category"], "sources": len(rep["sources"]),
                      "sections": rep["confidence"]["counts"]["section_status"], "rejected_future_sources": len(reg.rejected)},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
