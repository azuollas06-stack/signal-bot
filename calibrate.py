"""Istorinė kalibracija: kaip praeityje baigdavosi signalai su tam tikru balu.
Svetainėje rodoma „kiek gali kilti“ ir „kokia tikimybė pasiekti tikslą“ – iš tikrų istorinių sandorių,
su tomis pačiomis išėjimo taisyklėmis (tikslas / stop / laikas) ir mokesčiais.
Skaičiuojama kartą per savaitę (užtrunka kelias minutes).
"""
import datetime as dt

import pandas as pd

import backtest as B
import config as C

BUCKETS = [(3, 4), (5, 5), (6, 6), (7, 99)]      # balas: 3–4, 5, 6, 7+


def _stats(t):
    if t is None or t.empty:
        return None
    r = t["ret"]
    return dict(n=int(len(t)), win=float((r > 0).mean()), avg=float(r.mean()),
                q10=float(r.quantile(0.10)), q50=float(r.quantile(0.50)), q90=float(r.quantile(0.90)),
                target=float((t["status"] == "target").mean()), stop=float((t["status"] == "stop").mean()),
                timeout=float((t["status"] == "timeout").mean()), days=float(t["days"].mean()))


def calibrate_market(market, years=5):
    frames = B.load(market, years)
    sc = B.scored(frames)                         # visi trigeriai su balu (be MIN_SCORE ribos)
    fee = B.FEES[market]
    trades = B.run_trades(frames, sc, fee)
    out = {"buckets": {}, "baseline": _stats(B.baseline(frames, fee)), "years": years,
           "symbols": len(frames), "stop_atr": C.STOP_ATR, "target_atr": C.TARGET_ATR, "max_days": C.MAX_HOLD_DAYS}
    if not trades.empty:
        for lo, hi in BUCKETS:
            sub = trades[(trades.score >= lo) & (trades.score <= hi)]
            out["buckets"][f"{lo}" if lo == hi else (f"{lo}+" if hi == 99 else f"{lo}-{hi}")] = _stats(sub)
    return out


def run(years=5):
    res = {"computed": str(dt.date.today())}
    for m in ("stocks", "crypto"):
        try:
            res[m] = calibrate_market(m, years)
        except Exception as e:
            print(f"Kalibracija ({m}) nepavyko: {e}")
    return res


def bucket_key(score):
    for lo, hi in BUCKETS:
        if lo <= score <= hi:
            return f"{lo}" if lo == hi else (f"{lo}+" if hi == 99 else f"{lo}-{hi}")
    return None


if __name__ == "__main__":
    import json
    print(json.dumps(run(), indent=1, default=str)[:3000])
