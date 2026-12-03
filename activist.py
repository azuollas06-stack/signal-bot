"""Aktyvistai investuotojai (SEC Schedule 13D).
13D privaloma pateikti per kelias dienas, kai investuotojas įsigyja > 5 % įmonės IR nori daryti įtaką
(keisti vadovybę, parduoti įmonę, supirkti akcijas). Pasyvūs fondai teikia 13G – jie ignoruojami.
"""
import json
import re
import time
import xml.etree.ElementTree as ET

import catalysts as K
import config as C
import news as N

FORMS = ("SC 13D", "SCHEDULE 13D")


def _acc(link):
    m = re.search(r"/(\d{18})/", link)
    return m.group(1) if m else link


def purpose_snippet(text):
    m = re.search(r"(Item\s*4\.?\s*Purpose of (the )?Transaction|Purpose of (the )?Transaction)", text, re.I)
    if not m:
        return None
    s = text[m.end(): m.end() + 700].strip(" .:-")
    return s[:500] + ("…" if len(s) > 500 else "")


def check_activists(watchlist):
    try:
        with open(C.ACTIVIST_STATE_FILE) as fh:
            seen = json.load(fh)
    except Exception:
        seen = {}
    first_run = not seen
    ciks = N.cik_to_ticker()
    filings = {}
    for form in FORMS:
        url = ("https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type="
               f"{form.replace(' ', '%20')}&company=&dateb=&owner=include&start=0&count=100&output=atom")
        try:
            root = ET.fromstring(N._sec_get(url))
        except Exception:
            continue
        for e in root.iter(N.ATOM + "entry"):
            title = e.findtext(N.ATOM + "title") or ""
            link = e.find(N.ATOM + "link").get("href")
            f = filings.setdefault(_acc(link), {"link": link})
            f["form"] = title.split(" - ")[0].strip()
            m = re.search(r" - (.*?) \((\d{10})\) \((Subject|Filed by)\)", title)
            if not m:
                continue
            if m.group(3) == "Subject":
                f["ticker"] = ciks.get(int(m.group(2)))
                f["company"] = m.group(1)
            else:
                f["filer"] = m.group(1)

    events, errors = [], []
    for acc, f in filings.items():
        if acc in seen:
            continue
        seen[acc] = time.time()
        if first_run or not f.get("ticker"):
            continue
        t = f["ticker"]
        amendment = f["form"].endswith("/A")
        in_watch = t in watchlist
        if amendment and not in_watch:      # pakeitimai – tik stebimoms
            continue
        mk = N.market_info(t)
        if not in_watch and mk.get("mcap") and mk["mcap"] < C.NEWS_MIN_MARKET_CAP:
            continue
        purpose = None
        try:
            purpose = purpose_snippet(N.sec_document_text(f["link"], max_chars=40000))
        except Exception as ex:
            errors.append(f"13D: {ex}")
        ai = N.ai_review(t, f"{f.get('filer', '?')} pateikė {f['form']} apie {f.get('company', t)}",
                         purpose or "") if purpose else None
        if not amendment:
            K.add(t, "news", "Aktyvistas įsigijo > 5 %", +1)
        events.append(dict(ticker=t, filer=f.get("filer", "nežinomas"), form=f["form"], amendment=amendment,
                           purpose=purpose, link=f["link"], watch=in_watch, mk=mk, ai=ai))

    now = time.time()
    with open(C.ACTIVIST_STATE_FILE, "w") as fh:
        json.dump({k: v for k, v in seen.items() if now - v < 7 * 86400}, fh)
    return events, errors, first_run


def format_activist(ev):
    star = "⭐ " if ev["watch"] else ""
    what = "Aktyvisto pozicijos pakeitimas" if ev["amendment"] else "Aktyvistas įsigijo > 5 %"
    lines = [f"🦈 {star}<b><a href=\"https://finance.yahoo.com/quote/{ev['ticker']}\">{ev['ticker']}</a></b> · {what}",
             f"Investuotojas: <b>{N.html.escape(ev['filer'].title())}</b> ({ev['form']})"]
    lines += N.market_lines(ev["mk"])
    if ev.get("ai"):
        lines.append(f"🤖 {N.html.escape(str(ev['ai'].get('santrauka', '')))}")
    elif ev.get("purpose"):
        lines.append(f"🎯 Tikslas (originalo kalba): <i>{N.html.escape(ev['purpose'][:350])}</i>")
    lines.append(f"🔗 <a href=\"{N.html.escape(ev['link'])}\">SEC {ev['form']}</a>")
    return "\n".join(lines)
