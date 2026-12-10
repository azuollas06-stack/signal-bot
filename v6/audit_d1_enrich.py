"""D1 identifikatorių praturtinimas iš NEMOKAMŲ SEC šaltinių (savininko leista). Tiekėjams nesikreipiama, nieko neperkama.

Imtis – `out_v6/stage5/d1_sample.csv` (300 įmonių; originalūs laukai nekeičiami, eilutės neatmetamos, svoriai nekeičiami).
Kiekvienai įmonei:
  * SEC submissions (pagrindinis + papildomi puslapiai): ankstesni pavadinimai su datomis, dabartiniai tickeriai / biržos,
    8-A12B (registracija biržoje) ir 25 / 25-NSE (išbraukimas) datos;
  * iki 3 periodinių ataskaitų (10-K / 10-Q / 20-F / 40-F) prieš išėjimo datą: XBRL instancijoje `dei:TradingSymbol`,
    `dei:SecurityExchangeName` (istorinis tickeris tos ataskaitos datai).
Patikimumas (iš anksto nustatytas):
  HIGH   – XBRL tickeris ataskaitoje, pateiktoje ≤ išėjimo data ir ≤ 548 d. iki jos; viena reikšmė (arba sutampa visose);
  MEDIUM – XBRL tickeris senesnėje ataskaitoje ARBA kelios skirtingos reikšmės (kelios akcijų klasės / pasikeitimas);
  LOW    – tik dabartinis SEC tickeris (gali būti pakartotinai panaudotas) – automatiškai nepriimamas;
  NONE   – nerasta.
Tik HIGH laikomas „priimtu“; MEDIUM / LOW – `requires_review = True`. Tiekėjo aprėptis iš to nedaroma.

  python -m v6.audit_d1_enrich --out out_audit/d1_enrichment
"""
import argparse
import datetime as dt
import json
import os
import re
import time

import pandas as pd

from .audit_a1_diag import get
from .h1_guard import SealedReadGuard, is_sealed

SAMPLE = "out_v6/stage5/d1_sample.csv"
PERIODIC = {"10-K", "10-Q", "20-F", "40-F", "10-K405", "10-KSB", "10-QSB", "10-KT"}
RECENT_DAYS = 548
RX = {"sym": re.compile(r"<dei:TradingSymbol[^>]*>\s*([^<\s][^<]*?)\s*</dei:TradingSymbol>", re.I),
      "exch": re.compile(r"<dei:SecurityExchangeName[^>]*>\s*([^<]+?)\s*</dei:SecurityExchangeName>", re.I)}


def filings(m, ex):
    out = []
    for block in [m.get("filings", {}).get("recent", {})] + ex:
        n = len(block.get("form", []))
        for i in range(n):
            out.append({"form": block["form"][i], "date": block["filingDate"][i], "acc": block["accessionNumber"][i]})
    return sorted(out, key=lambda x: x["date"])


def instance_symbols(cik, acc):
    """XBRL instancija → (simboliai, biržos, failas). None, jei instancijos nėra (pvz., iki 2009 m.)."""
    nod = acc.replace("-", "")
    try:
        idx = get(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{nod}/index.json").json()
    except Exception as e:
        return None, None, f"index_error:{type(e).__name__}"
    names = [i["name"] for i in idx.get("directory", {}).get("item", [])]
    cand = [n for n in names if n.endswith("_htm.xml")] or [n for n in names if n.endswith(".xml") and not n.startswith(("FilingSummary", "R"))
                                                             and "_cal" not in n and "_def" not in n and "_lab" not in n and "_pre" not in n]
    if not cand:
        return None, None, "no_instance"
    try:
        txt = get(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{nod}/{cand[0]}").text
    except Exception as e:
        return None, None, f"instance_error:{type(e).__name__}"
    sym = sorted({x.strip().upper() for x in RX["sym"].findall(txt) if x.strip() and x.strip().upper() not in ("N/A", "NONE")})
    exch = sorted({x.strip() for x in RX["exch"].findall(txt)})
    return sym, exch, cand[0]


def enrich_one(r):
    m = get(f"https://data.sec.gov/submissions/CIK{int(r.cik):010d}.json").json()
    ex = [get(f"https://data.sec.gov/submissions/{f['name']}").json() for f in (m.get("filings", {}).get("files") or [])]
    fl = filings(m, ex)
    exit_d = str(r.exit_date)
    per = [f for f in fl if f["form"] in PERIODIC and f["date"] <= exit_d]
    picks, seen = [], set()
    for target_days in (0, 365, 1095):                                  # paskutinė, ~1 m. ir ~3 m. iki išėjimo
        lim = (pd.Timestamp(exit_d) - pd.Timedelta(days=target_days)).date().isoformat()
        c = [f for f in per if f["date"] <= lim]
        if c and c[-1]["acc"] not in seen:
            picks.append(c[-1])
            seen.add(c[-1]["acc"])
    obs = []
    for f in picks:
        sym, exch, src = instance_symbols(r.cik, f["acc"])
        obs.append({"form": f["form"], "filed": f["date"], "accession": f["acc"], "symbols": sym, "exchanges": exch, "source_file": src})
    with_sym = [o for o in obs if o["symbols"]]
    syms = sorted({s for o in with_sym for s in o["symbols"]})
    recent = [o for o in with_sym if (pd.Timestamp(exit_d) - pd.Timestamp(o["filed"])).days <= RECENT_DAYS]
    cur = m.get("tickers") or []
    if recent and len({tuple(o["symbols"]) for o in with_sym}) == 1 and len(recent[0]["symbols"]) == 1:
        conf, best = "HIGH", recent[0]["symbols"][0]
    elif with_sym:
        conf, best = "MEDIUM", with_sym[-1]["symbols"][0] if len(with_sym[-1]["symbols"]) == 1 else None
    elif cur:
        conf, best = "LOW", cur[0]
    else:
        conf, best = "NONE", None
    listing = [f for f in fl if f["form"] in ("8-A12B", "8-A12B/A", "25", "25-NSE")]
    return {"enr_hist_tickers_xbrl": "|".join(syms) or None, "enr_ticker_best": best, "enr_confidence": conf,
            "enr_requires_review": conf != "HIGH",
            "enr_exchanges_xbrl": "|".join(sorted({e for o in with_sym for e in (o["exchanges"] or [])})) or None,
            "enr_sec_current_tickers": "|".join(cur) or None,
            "enr_former_names": json.dumps(m.get("formerNames") or [], ensure_ascii=False),
            "enr_name_sec": m.get("name"),
            "enr_listing_filings": json.dumps([[f["form"], f["date"]] for f in listing][-6:]),
            "enr_xbrl_sources": json.dumps(obs, ensure_ascii=False),
            "enr_n_filings": len(fl), "enr_last_filing": fl[-1]["date"] if fl else None}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out_audit/d1_enrichment")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    today = dt.date.today().isoformat()
    with SealedReadGuard() as g:
        d = pd.read_csv(SAMPLE)
        recs = []
        for r in d.itertuples(index=False):
            try:
                e = enrich_one(r)
            except Exception as ex:
                e = {"enr_confidence": "NONE", "enr_requires_review": True, "enr_error": f"{type(ex).__name__}: {ex}"[:200]}
            e["enr_retrieved"] = today
            e["enr_source"] = "SEC submissions JSON + EDGAR filing index / XBRL instance (dei:TradingSymbol)"
            recs.append(e)
        E = pd.concat([d.reset_index(drop=True), pd.DataFrame(recs)], axis=1)
        E.to_csv(os.path.join(a.out, "d1_sample_enriched.csv"), index=False)            # pirmiausia įrašoma (darbas neprarandamas)
        try:                                                                            # originalūs laukai nepakeisti (NaN == NaN)
            pd.testing.assert_frame_equal(E[list(d.columns)], d.reset_index(drop=True))
            originals_ok = len(E) == len(d)
        except AssertionError:
            originals_ok = False
        summ = {"retrieved": today, "rows": int(len(E)),
                "confidence": E.enr_confidence.value_counts().to_dict(),
                "confidence_by_exit_type": {k: z.enr_confidence.value_counts().to_dict() for k, z in E.groupby("exit_type")},
                "confidence_by_year_group": {k: z.enr_confidence.value_counts().to_dict() for k, z in E.groupby(E.stratum.str.split("|").str[1])},
                "had_sec_ticker_before": int(d.sec_tickers.notna().sum()),
                "with_any_xbrl_ticker": int(E.enr_hist_tickers_xbrl.notna().sum()),
                "multi_symbol": int(E.enr_hist_tickers_xbrl.fillna("").str.contains(r"\|").sum()),
                "errors": int(E.get("enr_error", pd.Series(dtype=str)).notna().sum()),
                "originals_unchanged": bool(originals_ok), "rows_dropped": int(len(d) - len(E)),
                "sealed_opened": sorted(x for x in set(g.opened) if is_sealed(x))}
    json.dump(summ, open(os.path.join(a.out, "d1_enrichment_summary.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(summ, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
