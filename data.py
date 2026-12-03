"""Duomenų šaltiniai: Yahoo Finance (akcijos), Binance (kripta), ApeWisdom (Reddit)."""
import datetime as dt
import re
from zoneinfo import ZoneInfo

import pandas as pd
import requests

UA = {"User-Agent": "Mozilla/5.0 (signal-bot)"}
NY = ZoneInfo("America/New_York")
BINANCE_HOSTS = ["https://api.binance.com", "https://data-api.binance.vision"]
STABLES = {"USDC", "FDUSD", "TUSD", "DAI", "USDP", "BUSD", "USDE", "PYUSD", "EUR",
           "AEUR", "EURI", "XUSD", "USD1", "BFUSD", "RLUSD", "USDS", "PAXG"}


def _get(url, params=None, timeout=20):
    r = requests.get(url, params=params, headers=UA, timeout=timeout)
    r.raise_for_status()
    return r.json()


# ---------------------------------------------------------------- akcijos
def fetch_stocks(tickers, period="1y"):
    """{ticker: DataFrame[high, low, close, volume]} dienos duomenys."""
    import yfinance as yf
    raw = yf.download(tickers, period=period, interval="1d", group_by="ticker",
                      auto_adjust=True, threads=True, progress=False)
    out = {}
    for t in tickers:
        try:
            df = raw[t] if isinstance(raw.columns, pd.MultiIndex) else raw
        except KeyError:
            continue
        df = df.dropna(subset=["Close"])
        if len(df) < 60:
            continue
        df = df[["High", "Low", "Close", "Volume"]].rename(columns=str.lower).astype(float)
        out[t] = df
    return out


def us_session_fraction(now=None):
    """Kokia JAV prekybos sesijos dalis praėjo (0..1), arba None jei rinka uždaryta."""
    now = now or dt.datetime.now(NY)
    if now.weekday() >= 5:
        return None
    start = now.replace(hour=9, minute=30, second=0, microsecond=0)
    end = now.replace(hour=16, minute=0, second=0, microsecond=0)
    if not (start <= now < end):
        return None
    return (now - start) / (end - start)


# ---------------------------------------------------------------- kripta
def _binance(path, params=None):
    err = None
    for host in BINANCE_HOSTS:
        try:
            return _get(host + path, params)
        except Exception as e:  # bandom kitą adresą
            err = e
    raise err


def crypto_universe(min_quote_volume):
    """{simbolis: 24h apyvarta USDT} visoms tinkamoms USDT poroms, surikiuota mažėjančiai."""
    rows = []
    for t in _binance("/api/v3/ticker/24hr"):
        s = t["symbol"]
        if not s.endswith("USDT") or s[:-4] in STABLES:
            continue
        qv = float(t["quoteVolume"])
        if qv >= min_quote_volume:
            rows.append((s, qv))
    rows.sort(key=lambda x: -x[1])
    return dict(rows)


def fetch_crypto(symbol, limit=250):
    """Dienos žvakės: DataFrame[high, low, close, volume(USDT)]."""
    k = _binance("/api/v3/klines", {"symbol": symbol, "interval": "1d", "limit": limit})
    df = pd.DataFrame(k).iloc[:, [0, 2, 3, 4, 7]]
    df.columns = ["time", "high", "low", "close", "volume"]
    df.index = pd.to_datetime(df.pop("time"), unit="ms", utc=True)
    return df.astype(float)


# ---------------------------------------------------------------- Reddit
def reddit_mentions(kind):
    """kind = 'all-stocks' arba 'all-crypto'. {TICKER: {mentions, prev, rank}}"""
    out = {}
    for page in (1, 2):
        try:
            j = _get(f"https://apewisdom.io/api/v1.0/filter/{kind}/page/{page}")
        except Exception:
            break
        for r in j.get("results", []):
            t = str(r.get("ticker", "")).upper().replace(".", "-")
            if not re.fullmatch(r"[A-Z0-9\-]{1,10}", t):
                continue
            out[t] = {
                "mentions": int(r.get("mentions") or 0),
                "prev": int(r.get("mentions_24h_ago") or 0),
                "rank": int(r.get("rank") or 999),
            }
    return out


# ---------------------------------------------------------------- įmonės kontekstas
def stock_context(ticker):
    """Artimiausia ataskaitos data ir naujausia naujiena (jei pavyksta gauti)."""
    import yfinance as yf
    out = {"earnings": None, "news": None}
    t = yf.Ticker(ticker)
    try:
        cal = t.calendar or {}
        dates = cal.get("Earnings Date") if isinstance(cal, dict) else None
        if dates:
            out["earnings"] = pd.Timestamp(dates[0]).date()
    except Exception:
        pass
    try:
        for n in (t.news or [])[:1]:
            c = n.get("content", n)
            title = c.get("title")
            url = (c.get("canonicalUrl") or {}).get("url") or c.get("link")
            if title:
                out["news"] = (title, url)
    except Exception:
        pass
    return out
