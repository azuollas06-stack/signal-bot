"""Kilimas po stiprios ataskaitos (post-earnings announcement drift, PEAD).
Kai įmonė smarkiai viršija pelno prognozę ir kaina stipriai pašoka su didele apimtimi,
istoriškai tokios akcijos dažnai toliau kyla dar kelias savaites: rinka naujieną „suvirškina“ lėtai.
"""
import datetime as dt
import json
import math

import pandas as pd

import config as C
import data as D


def _num(x):
    try:
        x = float(x)
        return None if math.isnan(x) else x
    except (TypeError, ValueError):
        return None


def load_cache():
    try:
        with open(C.EARNINGS_CACHE_FILE) as fh:
            return json.load(fh)
    except Exception:
        return {}


def save_cache(cache):
    with open(C.EARNINGS_CACHE_FILE, "w") as fh:
        json.dump(cache, fh)


def earnings_rows(ticker, cache):
    """[(laikas ISO, EPS prognozė, EPS faktas, staigmena %)] – iš Yahoo, atnaujinama kartą per dieną."""
    today = str(dt.date.today())
    c = cache.get(ticker)
    if c and c.get("day") == today:
        return c["rows"]
    import yfinance as yf
    rows = []
    try:
        df = yf.Ticker(ticker).get_earnings_dates(limit=6)
        if df is not None:
            for ts, r in df.iterrows():
                rows.append([pd.Timestamp(ts).isoformat(), _num(r.get("EPS Estimate")),
                             _num(r.get("Reported EPS")), _num(r.get("Surprise(%)"))])
    except Exception:
        pass
    cache[ticker] = {"day": today, "rows": rows}
    return rows


def earnings_setup(df, rows, now=None):
    """df: dienos kainos (high, low, close, volume). Grąžina dict, jei yra stipri reakcija į ataskaitą."""
    now = now or pd.Timestamp.now(tz=D.NY)
    dates = [pd.Timestamp(i).date() for i in df.index]
    for ts, est, rep, sur in rows:
        if rep is None:
            continue
        ets = pd.Timestamp(ts)
        ets = ets.tz_localize(D.NY) if ets.tzinfo is None else ets.tz_convert(D.NY)
        if not (0 <= (now - ets).days <= C.EARN_LOOKBACK_DAYS):
            continue
        # ataskaita po uždarymo → reaguoja kitą dieną; prieš atidarymą → tą pačią
        cutoff = ets.date() if ets.hour >= 16 else ets.date() - dt.timedelta(days=1)
        pre = max((i for i, d in enumerate(dates) if d <= cutoff), default=None)
        if pre is None or pre >= len(df) - 1 or pre < 20:
            continue
        react = pre + 1
        pre_close = df.close.iloc[pre]
        price = df.close.iloc[-1]
        reaction = price / pre_close - 1
        vol = df.volume.iloc[react] / df.volume.iloc[react - 20:react].mean()
        if sur is None and est:
            sur = (rep - est) / abs(est) * 100
        if sur is None:
            continue
        if sur >= C.EARN_MIN_SURPRISE and reaction >= C.EARN_MIN_REACTION and vol >= C.EARN_MIN_VOL:
            return dict(date=ets.date(), eps=rep, est=est, surprise=sur, reaction=reaction,
                        vol=vol, pre_close=pre_close, price=price)
    return None
