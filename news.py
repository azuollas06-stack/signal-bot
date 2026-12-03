"""Įmonių pranešimų stebėjimas: SEC dokumentai (8-K, 6-K) ir pranešimai spaudai (RSS).
Kai įmonė praneša apie supirkimą, prognozės pakėlimą, įsigijimą, FDA sprendimą ir pan. → Telegram.
"""
import html
import json
import os
import re
import time
import xml.etree.ElementTree as ET

import requests

import catalysts as K
import config as C
import data as D

ATOM = "{http://www.w3.org/2005/Atom}"
BROWSER = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                         "Chrome/131.0 Safari/537.36",
           "Accept": "application/rss+xml, application/xml;q=0.9, */*;q=0.8"}

# (kodas, emoji, pavadinimas, svarba 1-3, kryptis +1/0/-1, regex)
RULES = [
    ("target", "🎯", "Įmonė bus įsigyta (dažnai su priemoka)", 3, +1,
     r"to be acquired by|agreed to be acquired|definitive (merger )?agreement to be acquired|take[- ]private"),
    ("sp_add", "⭐", "Įtraukiama į S&P indeksą", 3, +1,
     r"(to join|added to|set to join|will replace .* in) the S&P (500|MidCap 400|SmallCap 600)"),
    ("guid_up", "📈", "Pakėlė prognozę", 3, +1,
     r"rais(es|ed|ing) (its |the )?(full[- ]year |fiscal |annual |\d{4} |quarterly )*(revenue |earnings |eps )?(guidance|outlook|forecast)"
     r"|(guidance|outlook) (raised|increased)"),
    ("guid_down", "📉", "Sumažino prognozę", 3, -1,
     r"(lower|cut|reduc)(s|ed|es|ing)? (its |the )?(full[- ]year |fiscal |annual |\d{4} )*(revenue |earnings )?(guidance|outlook|forecast)"
     r"|withdraw(s|n)? (its )?(guidance|outlook)"),
    ("buyback", "💰", "Akcijų supirkimas", 3, +1,
     r"(share|stock) (repurchase|buyback)|buyback program|repurchase program|repurchase up to"),
    ("fda_ok", "💊", "FDA / klinikinių tyrimų sėkmė", 3, +1,
     r"FDA (approval|approves|approved|clearance|clears|grants)|breakthrough therapy designation"
     r"|met (its |the )?primary endpoint|positive topline"),
    ("fda_bad", "💊", "FDA / klinikinių tyrimų nesėkmė", 3, -1,
     r"(did not|failed to) meet (its |the )?primary endpoint|complete response letter"),
    ("offering", "⚠️", "Naujų akcijų išleidimas (vertės „skiedimas“)", 3, -1,
     r"(public|secondary|registered direct|underwritten) offering|at[- ]the[- ]market (equity )?offering"
     r"|convertible (senior )?notes offering"),
    ("bankrupt", "🚨", "Bankrotas / veiklos tęstinumo rizika", 3, -1,
     r"chapter 11|bankruptcy|going concern"),
    ("contract", "📝", "Laimėjo kontraktą / užsakymą", 2, +1,
     r"(awarded|wins|won|secures|secured|receives|received) (a |an )?(new )?(\$[\d\.,]+ ?(million|billion) )?"
     r"(contract|order|award)|multi-year (contract|agreement)"),
    ("dividend", "💵", "Didina / pradeda mokėti dividendus", 2, +1,
     r"(increases?|raises?|boosts?) (its |the )?(quarterly |annual )?(cash )?dividend|special (cash )?dividend"
     r"|initiates? (a |its first )?(quarterly )?dividend"),
    ("split", "✂️", "Akcijų skaidymas", 2, +1, r"(\d+-for-\d+ )?stock split"),
    ("partner", "🤝", "Partnerystė", 2, +1,
     r"strategic (partnership|collaboration|alliance)|partners with|partnership with|collaboration with"),
    ("acquirer", "🏗️", "Perka kitą įmonę", 2, 0,
     r"(to acquire|will acquire|agreement to acquire|completes? (the |its )?acquisition of)"),
    ("delist", "🚨", "Biržos įspėjimas / išbraukimas", 2, -1,
     r"delist|deficiency (letter|notice)|non-?compliance with .{0,40}listing"),
    ("ceo", "👔", "Vadovo pasikeitimas", 2, 0,
     r"(chief executive officer|CEO) (to step down|resigns|departure|steps down|to retire)"
     r"|appoints? .{0,60}(chief executive officer|CEO)"),
    ("layoffs", "✂️", "Atleidimai / restruktūrizacija", 2, 0, r"workforce reduction|layoffs?|restructuring plan"),
    ("launch", "🚀", "Naujas produktas", 1, +1, r"\b(launches|unveils|introduces)\b"),
]
RULES = [(k, e, n, imp, d, re.compile(rx, re.I)) for k, e, n, imp, d, rx in RULES]

SEC_ITEMS = {  # 8-K punktai, kurie patys savaime svarbūs
    "1.01": ("agreement", "📝", "Reikšminga sutartis (8-K 1.01)", 2, 0),
    "1.03": ("bankrupt", "🚨", "Bankrotas (8-K 1.03)", 3, -1),
    "2.05": ("layoffs", "✂️", "Restruktūrizacija (8-K 2.05)", 2, 0),
    "3.01": ("delist", "🚨", "Biržos įspėjimas / išbraukimas (8-K 3.01)", 2, -1),
    "4.02": ("restate", "🚨", "Ankstesnės ataskaitos nepatikimos (8-K 4.02)", 3, -1),
    "5.02": ("ceo", "👔", "Vadovybės pokyčiai (8-K 5.02)", 2, 0),
}
DIR_LT = {1: "teigiama", 0: "neutrali", -1: "neigiama"}
TICKER_RX = re.compile(r"\((?:NASDAQ|NYSE|NYSE American|NYSE Arca|Nasdaq|NasdaqGS|NasdaqGM|NasdaqCM|CBOE)"
                       r"(?:\s*(?:GS|GM|CM|Global Select Market))?\s*:\s*([A-Z]{1,5}(?:\.[A-Z])?)\s*[),;]", re.I)


def classify(text):
    """Visos atitikusios kategorijos, svarbiausios pirmos."""
    hits = [(k, e, n, imp, d) for k, e, n, imp, d, rx in RULES if rx.search(text)]
    if any(h[0] == "target" for h in hits):
        hits = [h for h in hits if h[0] != "acquirer"]
    return sorted(hits, key=lambda h: -h[3])


def _clean(raw):
    raw = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw))).strip()


# ---------------------------------------------------------------- SEC EDGAR
def _sec_get(url, as_json=False):
    r = requests.get(url, headers={"User-Agent": C.SEC_USER_AGENT}, timeout=20)
    r.raise_for_status()
    time.sleep(0.15)   # SEC leidžia ≤10 užklausų/s
    return r.json() if as_json else r.text


_CIK = None


def cik_to_ticker():
    global _CIK
    if _CIK is None:
        path = "sec_tickers.json"
        if not os.path.exists(path) or time.time() - os.path.getmtime(path) > 86400:
            j = _sec_get("https://www.sec.gov/files/company_tickers.json", as_json=True)
            with open(path, "w") as fh:
                json.dump(j, fh)
        with open(path) as fh:
            j = json.load(fh)
        _CIK = {}
        for v in j.values():
            _CIK.setdefault(int(v["cik_str"]), v["ticker"].replace(".", "-"))
    return _CIK


def sec_items(seen):
    out, ciks = [], cik_to_ticker()
    for form in ("8-K", "6-K"):
        url = ("https://www.sec.gov/cgi-bin/browse-edgar?action=getcurrent&type="
               f"{form}&company=&dateb=&owner=include&start=0&count=100&output=atom")
        root = ET.fromstring(_sec_get(url))
        for e in root.iter(ATOM + "entry"):
            title = e.findtext(ATOM + "title") or ""
            link = e.find(ATOM + "link").get("href")
            uid = e.findtext(ATOM + "id") or link
            if uid in seen:
                continue
            m = re.search(r"\((\d{10})\)", title)
            ticker = ciks.get(int(m.group(1))) if m else None
            if not ticker:   # neprekiaujama biržoje – praleidžiam
                seen[uid] = time.time()
                continue
            summary = _clean(e.findtext(ATOM + "summary") or "")
            out.append(dict(uid=uid, ticker=ticker, source=f"SEC {form}", link=link,
                            title=re.sub(r"\s*\(\d{10}\).*", "", title), items=re.findall(r"Item (\d\.\d\d)", summary)))
    return out


def sec_document_text(index_link, max_chars=8000):
    """Paima pranešimą spaudai (EX-99.1) arba pagrindinį dokumentą."""
    base = index_link.rsplit("/", 1)[0]
    names = [i["name"] for i in _sec_get(base + "/index.json", as_json=True)["directory"]["item"]]
    docs = [n for n in names if n.lower().endswith((".htm", ".html", ".txt", ".xml"))
            and "index" not in n.lower() and not n.lower().startswith("filingsummary")]
    docs.sort(key=lambda n: 0 if re.search(r"ex-?99", n, re.I) else (2 if n.lower().endswith(".xml") else 1))
    return _clean(_sec_get(f"{base}/{docs[0]}"))[:max_chars] if docs else ""


# ---------------------------------------------------------------- RSS
def rss_items(seen):
    out = []
    for feed in C.NEWS_RSS_FEEDS:
        try:
            r = requests.get(feed, headers=BROWSER, timeout=20)
            r.raise_for_status()
            root = ET.fromstring(r.content)
        except Exception as e:
            print(f"RSS klaida ({feed[:50]}…): {e}")
            continue
        for it in root.iter("item"):
            link = (it.findtext("link") or "").strip()
            uid = (it.findtext("guid") or link).strip()
            if not uid or uid in seen:
                continue
            title = _clean(it.findtext("title") or "")
            desc = _clean(it.findtext("description") or "")
            m = TICKER_RX.search(title + " " + desc)
            if not m:
                seen[uid] = time.time()
                continue
            out.append(dict(uid=uid, ticker=m.group(1).upper().replace(".", "-"), source="Pranešimas spaudai",
                            link=link, title=title, text=title + ". " + desc, items=[]))
    return out


# ---------------------------------------------------------------- kontekstas ir AI
def market_info(ticker):
    """Kaina, pokytis šiandien, kapitalizacija ir šiandienos apimtis, palyginti su 10 d. vidurkiu."""
    import yfinance as yf
    try:
        fi = yf.Ticker(ticker).fast_info
        last, prev = fi.get("lastPrice"), fi.get("previousClose")
        out = dict(price=last, chg=(last / prev - 1) if last and prev else None, mcap=fi.get("marketCap"))
        vol, avg = fi.get("lastVolume"), fi.get("tenDayAverageVolume")
        if vol and avg:
            frac = D.us_session_fraction()
            out["rel_vol"] = vol / max(frac, 0.25) / avg if frac is not None else vol / avg
        return out
    except Exception:
        return {}


def market_lines(mk):
    def money(x):
        return f"${x:,.2f}" if x >= 1 else f"${x:.4f}"
    lines, info = [], []
    if mk.get("price"):
        info.append(f"Kaina {money(mk['price'])}" + (f" ({mk['chg'] * 100:+.1f} % šiandien)" if mk.get("chg") is not None else ""))
    if mk.get("mcap"):
        info.append("kapitalizacija " + K.fmt_money(mk["mcap"]))
    if info:
        lines.append(" · ".join(info))
    rv = mk.get("rel_vol")
    if rv and rv >= C.REL_VOLUME and (mk.get("chg") or 0) > 0:
        lines.append(f"🔥 Apimtis ×{rv:.1f}: rinka jau perka (naujiena + pirkėjai = stipresnis signalas)")
    elif rv:
        lines.append(f"📊 Apimtis ×{rv:.1f} nuo 10 d. vidurkio")
    return lines


def ai_review(ticker, title, text):
    """Neprivaloma: Claude perskaito pranešimą ir įvertina (reikia ANTHROPIC_API_KEY)."""
    if not C.ANTHROPIC_API_KEY:
        return None
    prompt = (f"Tu esi akcijų analitikas. Įmonė {ticker} paskelbė:\n\nANTRAŠTĖ: {title}\n\nTEKSTAS: {text[:6000]}\n\n"
              "Kaip tai greičiausiai paveiks akcijų kainą per artimiausias dienas? Atsakyk TIK JSON formatu: "
              '{"svarba": 1-5, "kryptis": "teigiama|neigiama|neutrali", '
              '"santrauka": "1-2 sakiniai lietuviškai: kas konkrečiai pažadėta ar paskelbta, su skaičiais"}')
    try:
        r = requests.post("https://api.anthropic.com/v1/messages", timeout=60, headers={
            "x-api-key": C.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"},
            json={"model": C.AI_MODEL, "max_tokens": 300, "messages": [{"role": "user", "content": prompt}]})
        r.raise_for_status()
        txt = r.json()["content"][0]["text"]
        return json.loads(txt[txt.index("{"): txt.rindex("}") + 1])
    except Exception as e:
        print("AI klaida:", e)
        return None


# ---------------------------------------------------------------- pagrindinis
def _load(path):
    try:
        with open(path) as fh:
            return json.load(fh)
    except Exception:
        return {}


def check_news(watchlist):
    """Grąžina sąrašą įvykių, apie kuriuos verta pranešti."""
    state = _load(C.NEWS_STATE_FILE)
    seen, recent = state.get("seen", {}), state.get("recent", {})
    first_run = not seen
    items, errors = [], []
    for fn in (sec_items, rss_items):
        try:
            items += fn(seen)
        except Exception as e:
            errors.append(f"{fn.__name__}: {e}")

    events = []
    for it in items:
        seen[it["uid"]] = time.time()
        if first_run:     # pirmą kartą tik įsimenam, kad neužverstų senomis naujienomis
            continue
        t = it["ticker"]
        in_watch = t in watchlist
        hits = [SEC_ITEMS[i] for i in it["items"] if i in SEC_ITEMS]
        text = it.get("text") or ""
        if it["source"].startswith("SEC") and (in_watch or it["items"] or it["source"] == "SEC 6-K"):
            try:
                text = sec_document_text(it["link"])
            except Exception:
                text = ""
        hits = classify(it["title"] + ". " + text) + hits
        mk = None
        if "2.02" in it["items"]:        # ketvirčio rezultatai: žiūrim, kaip reaguoja kaina
            mk = market_info(t)
            chg = mk.get("chg") or 0
            if chg >= C.EARN_MIN_REACTION:
                hits.insert(0, ("earn_up", "📊", f"Ataskaita, kaina {chg * 100:+.1f} %", 3, +1))
            elif chg <= -C.EARN_MIN_REACTION:
                hits.insert(0, ("earn_down", "📊", f"Ataskaita, kaina {chg * 100:+.1f} %", 3, -1))
        if not hits:
            continue
        top = max(hits, key=lambda h: h[3])
        need = C.NEWS_MIN_IMPORTANCE_WATCHLIST if in_watch else C.NEWS_MIN_IMPORTANCE_ALL
        if top[3] < need:
            continue
        key = f"{t}:{top[0]}"
        if time.time() - recent.get(key, 0) < 12 * 3600:   # tas pats įvykis iš kito šaltinio
            continue
        mk = mk or market_info(t)
        if not in_watch and mk.get("mcap") and mk["mcap"] < C.NEWS_MIN_MARKET_CAP:
            continue
        ai = ai_review(t, it["title"], text or it["title"])
        if ai and not in_watch and int(ai.get("svarba", 3)) <= 2:
            continue
        recent[key] = time.time()
        if top[4] != 0:
            K.add(t, "news", top[2], top[4])
        uniq = list(dict.fromkeys(h[:3] for h in hits))
        events.append(dict(ticker=t, title=it["title"], link=it["link"], source=it["source"],
                           hits=uniq, direction=top[4], watch=in_watch, ai=ai, mk=mk))

    now = time.time()
    state = {"seen": {k: v for k, v in seen.items() if now - v < 3 * 86400},
             "recent": {k: v for k, v in recent.items() if now - v < 86400}}
    with open(C.NEWS_STATE_FILE, "w") as fh:
        json.dump(state, fh)
    return events, errors, first_run


def format_event(ev):
    star = "⭐ " if ev["watch"] else ""
    head = " · ".join(f"{e} {n}" for _, e, n in ev["hits"][:3])
    lines = [f"🔔 {star}<b><a href=\"https://finance.yahoo.com/quote/{ev['ticker']}\">{ev['ticker']}</a></b> · {head}",
             f"<i>{html.escape(ev['title'][:200])}</i>"]
    lines += market_lines(ev.get("mk") or {})
    ai = ev.get("ai")
    if ai:
        lines.append(f"🤖 {html.escape(str(ai.get('santrauka', '')))}")
        lines.append(f"AI vertinimas: svarba {ai.get('svarba')}/5, {ai.get('kryptis')}")
    else:
        lines.append(f"Kryptis: {DIR_LT[ev['direction']]}")
    lines.append(f"🔗 <a href=\"{html.escape(ev['link'])}\">{ev['source']}</a>")
    return "\n".join(lines)
