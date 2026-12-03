"""Nauji kriptovaliutų listingai didžiosiose biržose.
Kai moneta patenka į Binance, Coinbase ar Upbit (Korėja), jos kaina dažnai stipriai šokteli –
bet dažnai ir greitai nukrenta. Botas lygina biržų porų sąrašus ir praneša apie naujas.
"""
import json
import re
import time

import requests

import config as C

UA = {"User-Agent": "Mozilla/5.0"}


def _get(url, params=None):
    r = requests.get(url, params=params, headers=UA, timeout=20)
    r.raise_for_status()
    return r.json()


def binance_assets():
    from data import _binance
    info = _binance("/api/v3/exchangeInfo", {"permissions": "SPOT"})
    return {s["baseAsset"]: s["status"] for s in info["symbols"] if s["quoteAsset"] in ("USDT", "USDC")}


def coinbase_assets():
    out = {}
    for p in _get("https://api.exchange.coinbase.com/products"):
        status = "TRADING"
        if p.get("trading_disabled") or p.get("status") != "online":
            status = "NEPREKIAUJAMA"
        elif p.get("post_only") or p.get("limit_only"):
            status = "TIK PAVEDIMAI (netrukus prekyba)"
        if out.get(p["base_currency"]) != "TRADING":
            out[p["base_currency"]] = status
    return out


def upbit_assets():
    return {m["market"].split("-")[1]: "TRADING" for m in _get("https://api.upbit.com/v1/market/all")
            if m["market"].startswith("KRW-")}


def binance_announcements():
    """Neoficialus, bet plačiai naudojamas Binance skelbimų API (kategorija 48 = nauji listingai)."""
    j = _get("https://www.binance.com/bapi/composite/v1/public/cms/article/list/query",
             {"type": 1, "catalogId": 48, "pageNo": 1, "pageSize": 10})
    arts = (j.get("data") or {}).get("catalogs", [{}])[0].get("articles", [])
    return [(str(a["id"]), a["title"], f"https://www.binance.com/en/support/announcement/{a['code']}") for a in arts]


EXCHANGES = {"Binance": binance_assets, "Coinbase": coinbase_assets, "Upbit (KRW)": upbit_assets}


def check_listings():
    try:
        with open(C.LISTINGS_STATE_FILE) as fh:
            st = json.load(fh)
    except Exception:
        st = {}
    events, errors, first_run = [], [], not st
    snaps = {}
    for name, fn in EXCHANGES.items():
        try:
            snaps[name] = fn()
        except Exception as e:
            errors.append(f"{name}: {e}")
    for name, assets in snaps.items():
        old = st.get(name)
        if old is not None:
            for a, status in assets.items():
                if a not in old:
                    where = [n for n, s in snaps.items() if n != name and s.get(a) == "TRADING"]
                    events.append(dict(asset=a, exchange=name, status=status, where=where,
                                       title=None, link=None))
                elif old[a] != "TRADING" and status == "TRADING" and name == "Coinbase":
                    events.append(dict(asset=a, exchange=name, status="PREKYBA PRADĖTA", where=[],
                                       title=None, link=None))
        st[name] = assets

    had_ann = "ann" in st
    seen = st.get("ann", {})
    try:
        for uid, title, link in binance_announcements():
            if uid not in seen:
                seen[uid] = time.time()
                if had_ann and re.search(r"will list|will add|listing|launchpool|hodler airdrops?", title, re.I) \
                        and not re.search(r"delist|removal|will remove", title, re.I):
                    events.append(dict(asset=None, exchange="Binance skelbimas", status=None, where=[],
                                       title=title, link=link))
    except Exception as e:
        errors.append(f"Binance skelbimai: {e}")
    st["ann"] = {k: v for k, v in seen.items() if time.time() - v < 30 * 86400}

    with open(C.LISTINGS_STATE_FILE, "w") as fh:
        json.dump(st, fh)
    return ([] if first_run else events), errors, first_run


def format_listing(ev):
    if ev["title"]:
        return (f"🆕 <b>Binance skelbimas</b>\n{ev['title']}\n"
                f"⚠️ Kaina dažnai šokteli iš karto po skelbimo ir greitai krenta – didelė rizika.\n"
                f"🔗 <a href=\"{ev['link']}\">Skelbimas</a>")
    lines = [f"🆕 <b>{ev['asset']}</b> · naujas listingas: <b>{ev['exchange']}</b>",
             f"Būsena: {ev['status']}"]
    lines.append("Jau prekiaujama: " + (", ".join(ev["where"]) if ev["where"] else "niekur kitur iš stebimų biržų"))
    lines.append("⚠️ Listingo šuoliai dažnai būna trumpi: dauguma monetų per kelias savaites atiduoda dalį kilimo.")
    return "\n".join(lines)
