"""Insiderių (vadovų, direktorių) pirkimai iš SEC Form 4.
Kai vadovas už savo pinigus perka savo įmonės akcijas rinkoje – tai vienas stipriausių signalų.
Parduodama dažnai dėl asmeninių priežasčių, todėl sekami tik PIRKIMAI (kodas P).
"""
import json
import re
import time
import xml.etree.ElementTree as ET

import catalysts as K
import config as C
import news as N

ROLE_LT = {"CEO": "generalinis direktorius", "CFO": "finansų direktorius", "COO": "vyr. operacijų vadovas",
           "President": "prezidentas", "Chairman": "valdybos pirmininkas"}


def _txt(node, path):
    el = node.find(path)
    return el.text.strip() if el is not None and el.text else None


def parse_form4(xml_text):
    root = ET.fromstring(xml_text)
    ticker = (_txt(root, "issuer/issuerTradingSymbol") or "").upper().replace(".", "-")
    owners, ciks = [], []
    for o in root.findall("reportingOwner"):
        name = _txt(o, "reportingOwnerId/rptOwnerName") or "?"
        ciks.append(_txt(o, "reportingOwnerId/rptOwnerCik"))
        rel = o.find("reportingOwnerRelationship")
        role = []
        if rel is not None:
            title = _txt(rel, "officerTitle")
            if title:
                role.append(title)
            elif _txt(rel, "isOfficer") in ("1", "true"):
                role.append("vadovas")
            if _txt(rel, "isDirector") in ("1", "true"):
                role.append("direktorius")
            if _txt(rel, "isTenPercentOwner") in ("1", "true"):
                role.append("10 %+ akcininkas")
        owners.append((name, ", ".join(role) or "insideris"))
    shares = value = 0.0
    for t in root.findall("nonDerivativeTable/nonDerivativeTransaction"):
        if _txt(t, "transactionCoding/transactionCode") != "P":
            continue
        if _txt(t, "transactionAmounts/transactionAcquiredDisposedCode/value") != "A":
            continue
        sh = float(_txt(t, "transactionAmounts/transactionShares/value") or 0)
        px = float(_txt(t, "transactionAmounts/transactionPricePerShare/value") or 0)
        shares += sh
        value += sh * px
    return dict(ticker=ticker, owners=owners, owner_ciks=ciks, shares=shares, value=value,
                price=value / shares if shares else None)


_ROUTINE = {}


def is_routine(owner_cik, month=None, year=None):
    """Cohen-Malloy-Pomorski: „rutininis“ insideris – teikė Form 4 tą patį mėnesį 3 ankstesnius metus iš eilės.
    Tokių pirkimai beveik nieko nepasako; vertingi tik „oportunistiniai“."""
    if not owner_cik:
        return None
    import datetime as dt
    today = dt.date.today()
    month, year = month or today.month, year or today.year
    key = f"{owner_cik}:{year}-{month}"
    if key in _ROUTINE:
        return _ROUTINE[key]
    try:
        j = N._sec_get(f"https://data.sec.gov/submissions/CIK{int(owner_cik):010d}.json", as_json=True)
        rec = j.get("filings", {}).get("recent", {})
        seen = {(d[:4], d[5:7]) for f, d in zip(rec.get("form", []), rec.get("filingDate", [])) if f in ("4", "4/A")}
        res = all((str(year - k), f"{month:02d}") in seen for k in (1, 2, 3))
    except Exception:
        res = None
    _ROUTINE[key] = res
    return res


def _is_key_role(role):
    return bool(re.search(r"\b(CEO|CFO|Chief Executive|Chief Financial|President|Chair)", role, re.I))


def check_insiders(watchlist):
    try:
        with open(C.INSIDER_STATE_FILE) as fh:
            seen = json.load(fh)
    except Exception:
        seen = {}
    first_run = not seen
    url = ("https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type=4"
           "&company=&dateb=&owner=include&start=0&count=100&output=atom")
    root = ET.fromstring(N._sec_get(url))
    events, errors = [], []
    for e in root.iter(N.ATOM + "entry"):
        title = e.findtext(N.ATOM + "title") or ""
        if "(Issuer)" not in title:          # kiekvienas Form 4 rodomas du kartus
            continue
        link = e.find(N.ATOM + "link").get("href")
        uid = e.findtext(N.ATOM + "id") or link
        if uid in seen:
            continue
        seen[uid] = time.time()
        if first_run:
            continue
        try:
            base = link.rsplit("/", 1)[0]
            names = [i["name"] for i in N._sec_get(base + "/index.json", as_json=True)["directory"]["item"]]
            xml_name = next((n for n in names if n.lower().endswith(".xml")), None)
            if not xml_name:
                continue
            f = parse_form4(N._sec_get(f"{base}/{xml_name}"))
        except Exception as ex:
            errors.append(f"Form 4: {ex}")
            continue
        if not f["ticker"] or f["value"] < C.INSIDER_MIN_VALUE:
            continue
        in_watch = f["ticker"] in watchlist
        mk = N.market_info(f["ticker"])
        if not in_watch and mk.get("mcap") and mk["mcap"] < C.NEWS_MIN_MARKET_CAP:
            continue
        name, role = f["owners"][0]
        routine = is_routine((f.get("owner_ciks") or [None])[0])
        K.add(f["ticker"], "insider", "Rutininis insiderio pirkimas" if routine else "Insiderio pirkimas", +1,
              value=f["value"], owner=name, routine=bool(routine))
        buys = K.recent(f["ticker"])["insider"]
        n_owners, total = K.insider_summary(buys)
        events.append(dict(ticker=f["ticker"], owner=name, role=role, shares=f["shares"], price=f["price"],
                           value=f["value"], n_owners=n_owners, total=total, link=link, watch=in_watch,
                           key_role=_is_key_role(role), routine=routine, **{"mk": mk}))

    now = time.time()
    with open(C.INSIDER_STATE_FILE, "w") as fh:
        json.dump({k: v for k, v in seen.items() if now - v < 3 * 86400}, fh)
    return events, errors, first_run


def format_insider(ev):
    mk = ev["mk"]
    star = "⭐ " if ev["watch"] else ""
    tag = "Vadovo pirkimas" if ev["key_role"] else "Insiderio pirkimas"
    if ev.get("routine"):
        tag += " (rutininis)"
    elif ev.get("routine") is False:
        tag = "🔥 Oportunistinis " + tag[0].lower() + tag[1:]
    lines = [f"👤 {star}<b><a href=\"https://finance.yahoo.com/quote/{ev['ticker']}\">{ev['ticker']}</a></b> · {tag}",
             f"{N.html.escape(ev['owner'].title())} ({N.html.escape(ev['role'])}) nupirko "
             f"{ev['shares']:,.0f} akc. po ${ev['price']:,.2f} = <b>{K.fmt_money(ev['value'])}</b>"]
    if ev["n_owners"] >= 2:
        lines.append(f"👥 <b>Klasteris:</b> per {C.INSIDER_BOOST_DAYS} d. pirko {ev['n_owners']} insideriai, "
                     f"iš viso {K.fmt_money(ev['total'])} (stipriausias variantas)")
    if ev.get("routine"):
        lines.append("ℹ️ Šis insideris kasmet prekiauja tuo pačiu mėnesiu – tokie pirkimai istoriškai beveik nieko neprognozuoja.")
    elif ev.get("routine") is False:
        lines.append("✅ Neįprastas pirkimas: tyrimai rodo, kad būtent tokie insiderių pirkimai turi prognozinę vertę.")
    lines += N.market_lines(mk)
    lines.append(f"🔗 <a href=\"{N.html.escape(ev['link'])}\">SEC Form 4</a>")
    return "\n".join(lines)
