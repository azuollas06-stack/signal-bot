"""Treniruočių sąskaita: botas pats „prekiauja“ netikrais pinigais pagal savo signalus.
Rizikos taisyklės taikomos kaip tikroje sąskaitoje. Rezultatas lyginamas su S&P 500 (SPY).
Jei nustatyti Alpaca raktai, akcijų sandoriai papildomai siunčiami į Alpaca treniruočių sąskaitą.
"""
import datetime as dt
import json
import math
import time

import requests

import catalysts as K
import config as C
import data as D

FEE = {"stock": 0.0005, "crypto": 0.001}   # vienai krypčiai


# ---------------------------------------------------------------- būsena
def load():
    try:
        with open(C.PAPER_STATE_FILE) as fh:
            return json.load(fh)
    except Exception:
        return {"cash": C.PAPER_START_CASH, "start_cash": C.PAPER_START_CASH, "start": time.time(),
                "spy_start": None, "positions": [], "closed": [], "day": {}}


def save(st):
    with open(C.PAPER_STATE_FILE, "w") as fh:
        json.dump(st, fh)


# ---------------------------------------------------------------- kainos
def price_stock(sym):
    import yfinance as yf
    try:
        return float(yf.Ticker(sym).fast_info["lastPrice"])
    except Exception:
        return None


def price_crypto(sym):
    try:
        return float(D._binance("/api/v3/ticker/price", {"symbol": sym})["price"])
    except Exception:
        return None


def current_prices(positions):
    out = {}
    for p in positions:
        fn = price_stock if p["kind"] == "stock" else price_crypto
        out[p["symbol"]] = fn(p["symbol"])
    return out


def equity(st, px):
    return st["cash"] + sum(p["qty"] * (px.get(p["symbol"]) or p["last"]) for p in st["positions"])


# ---------------------------------------------------------------- sektoriai
def sector(sym, kind):
    if kind == "crypto":
        return "Kripta"
    try:
        with open(C.SECTOR_CACHE_FILE) as fh:
            cache = json.load(fh)
    except Exception:
        cache = {}
    if sym not in cache:
        import yfinance as yf
        try:
            cache[sym] = yf.Ticker(sym).info.get("sector") or "Kita"
        except Exception:
            cache[sym] = "Kita"
        with open(C.SECTOR_CACHE_FILE, "w") as fh:
            json.dump(cache, fh)
    return cache[sym]


# ---------------------------------------------------------------- rizikos kontrolė
def check_risk(st, alert, eq):
    """Grąžina (kiekis, None) arba (0, priežastis)."""
    sym, kind = alert["symbol"], alert["kind"]
    if any(p["symbol"] == sym for p in st["positions"]):
        return 0, "jau turima"
    if len(st["positions"]) >= C.MAX_POSITIONS:
        return 0, f"jau {C.MAX_POSITIONS} pozicijos (limitas)"
    day = st.get("day", {})
    if day.get("start_equity") and eq / day["start_equity"] - 1 <= -C.DAILY_LOSS_LIMIT:
        return 0, f"šiandien nuostolis viršijo {C.DAILY_LOSS_LIMIT * 100:.0f} % – nauji sandoriai sustabdyti iki rytojaus"
    sec = sector(sym, kind)
    limit = C.MAX_CRYPTO_POSITIONS if kind == "crypto" else C.MAX_PER_SECTOR
    if sum(1 for p in st["positions"] if p.get("sector") == sec) >= limit:
        return 0, f"jau {limit} pozicijos sektoriuje „{sec}“"
    risk_per_unit = alert["price"] - alert["stop"]
    if risk_per_unit <= 0:
        return 0, "neteisingas stop"
    qty = eq * C.RISK_PCT / risk_per_unit                       # rizika = 1 % sąskaitos
    qty = min(qty, eq * C.MAX_POSITION_PCT / alert["price"])    # pozicija ≤ 20 % sąskaitos
    qty = min(qty, st["cash"] / (alert["price"] * (1 + FEE[kind])))
    if kind == "stock":
        qty = math.floor(qty)
    if qty * alert["price"] < 20:
        return 0, "per mažai laisvų pinigų"
    return qty, None


# ---------------------------------------------------------------- Alpaca (neprivaloma)
def _alpaca(method, path, **kw):
    r = requests.request(method, "https://paper-api.alpaca.markets/v2" + path, timeout=20, headers={
        "APCA-API-KEY-ID": C.ALPACA_KEY, "APCA-API-SECRET-KEY": C.ALPACA_SECRET}, **kw)
    r.raise_for_status()
    return r.json() if r.text else {}


def alpaca_open(sym, qty, price, stop, target):
    _alpaca("POST", "/orders", json={
        "symbol": sym, "qty": str(int(qty)), "side": "buy", "type": "limit", "time_in_force": "gtc",
        "limit_price": f"{price * 1.01:.2f}", "order_class": "bracket",
        "take_profit": {"limit_price": f"{target:.2f}"}, "stop_loss": {"stop_price": f"{stop:.2f}"}})


def alpaca_close(sym):
    _alpaca("DELETE", f"/positions/{sym}")


# ---------------------------------------------------------------- veiksmai
def _start_day(st, eq):
    today = str(dt.date.today())
    if st.get("day", {}).get("date") != today:
        st["day"] = {"date": today, "start_equity": eq}


def try_open(st, alert):
    """Bandoma atidaryti poziciją pagal signalą. Grąžina tekstą žinutei."""
    if alert["score"] < C.PAPER_MIN_SCORE and alert.get("setup") != "earnings":
        return f"🧪 Treniruočių sąskaita: praleista (balas < {C.PAPER_MIN_SCORE})"
    px = current_prices(st["positions"])
    eq = equity(st, px)
    _start_day(st, eq)
    qty, why = check_risk(st, alert, eq)
    if not qty:
        return f"🧪 Treniruočių sąskaita: praleista – {why}"
    kind, price = alert["kind"], alert["price"]
    cost = qty * price * (1 + FEE[kind])
    st["cash"] -= cost
    st["positions"].append(dict(symbol=alert["symbol"], kind=kind, qty=qty, entry=price, last=price,
                                stop=alert["stop"], target=alert["target"], opened=time.time(),
                                setup=alert.get("setup", "momentum"), score=alert["score"],
                                sector=sector(alert["symbol"], kind)))
    if st["spy_start"] is None:
        st["spy_start"] = price_stock("SPY")
    note = ""
    if kind == "stock" and C.ALPACA_KEY:
        try:
            alpaca_open(alert["symbol"], qty, price, alert["stop"], alert["target"])
            note = " (+ Alpaca)"
        except Exception as e:
            note = f" (Alpaca klaida: {e})"
    q = f"{qty:,.0f}" if qty >= 10 else f"{qty:.4g}"
    return (f"🧪 Treniruočių sąskaita: nupirkta {q} vnt. už ${qty * price:,.0f} "
            f"({qty * price / eq * 100:.0f} % sąskaitos, rizika {C.RISK_PCT * 100:.0f} %){note}")


def update(st):
    """Patikrina atviras pozicijas: stop / tikslas / laikas. Grąžina žinutes apie uždarytas."""
    if not st["positions"]:
        return []
    px = current_prices(st["positions"])
    _start_day(st, equity(st, px))
    msgs, keep = [], []
    for p in st["positions"]:
        price = px.get(p["symbol"])
        if price is None:
            keep.append(p)
            continue
        p["last"] = price
        days = (time.time() - p["opened"]) / 86400
        if price <= p["stop"]:
            why, exit_px = "🛑 Stop", min(price, p["stop"])
        elif price >= p["target"]:
            why, exit_px = "🎯 Tikslas", p["target"]
        elif days >= C.MAX_HOLD_DAYS * 7 / 5:          # prekybos dienos → kalendorinės
            why, exit_px = "⌛ Laikas baigėsi", price
        else:
            keep.append(p)
            continue
        proceeds = p["qty"] * exit_px * (1 - FEE[p["kind"]])
        st["cash"] += proceeds
        pnl = proceeds - p["qty"] * p["entry"] * (1 + FEE[p["kind"]])
        ret = exit_px / p["entry"] - 1
        st["closed"].append(dict(symbol=p["symbol"], kind=p["kind"], setup=p["setup"], score=p["score"],
                                 entry=p["entry"], exit=exit_px, pnl=pnl, ret=ret, days=round(days, 1),
                                 closed=time.time(), why=why))
        if p["kind"] == "stock" and C.ALPACA_KEY and why.startswith("⌛"):
            try:
                alpaca_close(p["symbol"])
            except Exception:
                pass
        name = p["symbol"].replace("USDT", "")
        msgs.append(f"🧪 {why}: <b>{name}</b> {ret * 100:+.1f} % (${pnl:+,.0f}) per {days:.0f} d.")
    st["positions"] = keep
    if msgs:
        eq = equity(st, px)
        msgs[-1] += f"\nTreniruočių sąskaita dabar: ${eq:,.0f} ({(eq / st['start_cash'] - 1) * 100:+.1f} %)"
    return msgs


def summary(st):
    px = current_prices(st["positions"])
    eq = equity(st, px)
    ret = eq / st["start_cash"] - 1
    lines = [f"🧪 <b>Treniruočių sąskaita</b> (nuo {dt.date.fromtimestamp(st['start'])})",
             f"Vertė: <b>${eq:,.0f}</b> ({ret * 100:+.1f} %) · grynieji ${st['cash']:,.0f}"]
    spy = price_stock("SPY") if st.get("spy_start") else None
    if spy and st["spy_start"]:
        s = spy / st["spy_start"] - 1
        verdict = "✅ lenkia rinką" if ret > s else "❌ atsilieka nuo rinkos"
        lines.append(f"S&P 500 per tą patį laiką: {s * 100:+.1f} % → {verdict}")
    closed = st["closed"]
    if closed:
        wins = sum(1 for c in closed if c["pnl"] > 0)
        gains = sum(c["pnl"] for c in closed if c["pnl"] > 0)
        losses = -sum(c["pnl"] for c in closed if c["pnl"] < 0)
        pf = f"{gains / losses:.2f}" if losses else "∞"
        lines.append(f"Uždaryta: {len(closed)} · laimėta {wins / len(closed) * 100:.0f} % · PF {pf}"
                     f" · pelnas ${sum(c['pnl'] for c in closed):+,.0f}")
    if st["positions"]:
        lines.append("\nAtviros pozicijos:")
        for p in st["positions"]:
            pr = px.get(p["symbol"]) or p["last"]
            lines.append(f"  {p['symbol'].replace('USDT', '')}: {(pr / p['entry'] - 1) * 100:+.1f} %"
                         f" (stop {(p['stop'] / p['entry'] - 1) * 100:+.0f} %, tikslas {(p['target'] / p['entry'] - 1) * 100:+.0f} %)")
    return "\n".join(lines)
