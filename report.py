"""Tikri boto rezultatai: kiekvienas išsiųstas signalas – ar pasiekė tikslą, stop, ar dar atviras."""
import os

import pandas as pd

import config as C
import data as D
from signals import simulate


def build_report(days=60):
    if not os.path.exists(C.LOG_FILE):
        return None
    log = pd.read_csv(C.LOG_FILE)
    log["time_utc"] = pd.to_datetime(log["time_utc"], utc=True)
    log = log[log.time_utc >= pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=days)]
    if log.empty:
        return None

    stocks = sorted(log[log.kind == "stock"].symbol.unique())
    prices = D.fetch_stocks(stocks, period="6mo") if stocks else {}
    rows = []
    for r in log.itertuples():
        try:
            df = prices.get(r.symbol) if r.kind == "stock" else D.fetch_crypto(r.symbol, limit=days + 5)
        except Exception:
            df = None
        if df is None or df.empty:
            continue
        idx = df.index.tz_convert("UTC") if df.index.tz is not None else df.index.tz_localize("UTC")
        after = df[idx.normalize() > r.time_utc.normalize()]   # dienos po signalo
        status, ret, n = simulate(after.high.values, after.low.values, after.close.values,
                                  r.price, r.stop, r.target)
        rows.append(dict(symbol=r.symbol, kind=r.kind, setup=getattr(r, "setup", "momentum"),
                         date=r.time_utc.date(), score=r.score,
                         status=status, ret=ret, days=n))
    return pd.DataFrame(rows)


def format_report(rep):
    if rep is None or rep.empty:
        return "📒 Signalų žurnalas dar tuščias."
    closed = rep[rep.status != "open"]
    icon = {"target": "🎯", "stop": "🛑", "timeout": "⌛", "open": "⏳"}
    lines = [f"📒 <b>Boto rezultatai</b> ({len(rep)} signalų)"]
    if len(closed):
        lines += [
            f"Uždaryti: {len(closed)} · laimėta {(closed.ret > 0).mean() * 100:.0f} %",
            f"Vidutinis sandoris: {closed.ret.mean() * 100:+.1f} % · suma: {closed.ret.sum() * 100:+.1f} %",
        ]
        names = {"momentum": "Apimties signalai", "earnings": "Po ataskaitos"}
        for st, g in closed.groupby("setup"):
            lines.append(f"  {names.get(st, st)}: {len(g)} sand., vid. {g.ret.mean() * 100:+.1f} %,"
                         f" laimėta {(g.ret > 0).mean() * 100:.0f} %")
        mom = closed[closed.setup == "momentum"]
        for s, g in mom.groupby(mom.score.clip(upper=9)):
            label = f"{s}+" if s == 9 else str(s)
            lines.append(f"    balas {label}: {len(g)} sand., vid. {g.ret.mean() * 100:+.1f} %")
    lines.append("")
    for r in rep.sort_values("date", ascending=False).head(25).itertuples():
        name = r.symbol.replace("USDT", "")
        tag = "📊" if r.setup == "earnings" else f"({r.score})"
        lines.append(f"{icon[r.status]} {r.date} {name} {tag}: {r.ret * 100:+.1f} % per {r.days} d.")
    return "\n".join(lines)
