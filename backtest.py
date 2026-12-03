"""Istorinis testas su tikrais sandoriais: įeinam signalo dienos uždarymo kaina,
išeinam pasiekus tikslą, stop arba po MAX_HOLD_DAYS dienų. Įskaičiuoti mokesčiai.

  python backtest.py                    – akcijos ir kripta su dabartiniais nustatymais
  python backtest.py --market crypto
  python backtest.py --optimize         – ieško geriausių nustatymų (train/test padalijimas)

Ribos:
 * Reddit istorijos nėra – tikrinami tik kainos/apimties signalai.
 * Akcijų sąrašas = šiandien žinomos įmonės (išgyvenusiųjų šališkumas): realybėje kiek prasčiau.
 * Jei tą pačią dieną paliečiamas ir tikslas, ir stop, laikoma, kad pirma stop.
"""
import argparse
import itertools

import pandas as pd

import config as C
import data as D
from signals import compute_features, score_row, simulate, trade_levels

FEES = {"stocks": 0.001, "crypto": 0.002}   # sandorio kaina abiem kryptim


# ---------------------------------------------------------------- duomenys
def load(market, years):
    """[(simbolis, požymiai)]"""
    out = []
    if market == "stocks":
        import universe as U
        tickers = U.stock_universe()[0]
        data = D.fetch_stocks(["SPY"] + tickers, period=f"{years}y")
        bench = data.pop("SPY", None)
        for t, df in data.items():
            out.append((t, _prep(df, bench, C.MIN_PRICE_STOCK)))
    else:
        limit = min(1000, years * 365)
        bench = D.fetch_crypto("BTCUSDT", limit=limit)
        for s in list(D.crypto_universe(C.MIN_QUOTE_VOLUME_CRYPTO))[:30]:
            try:
                df = bench if s == "BTCUSDT" else D.fetch_crypto(s, limit=limit)
            except Exception:
                continue
            out.append((s, _prep(df, None if s == "BTCUSDT" else bench, 0)))
    return [(s, f) for s, f in out if len(f) > 30]


def _prep(df, bench, min_price):
    f = compute_features(df, bench)
    f["high"], f["low"] = df["high"], df["low"]
    f["ok_price"] = f["close"] >= min_price
    return f[f["ma200"].notna()]


def scored(frames):
    """Kiekvienai dienai: ar trigeris yra (be MIN_SCORE ribos) ir koks balas."""
    saved, C.MIN_SCORE = C.MIN_SCORE, -99
    rows = []
    for s, f in frames:
        for i, r in enumerate(f.itertuples()):
            ok, score, _, _ = score_row(r)
            if ok and r.ok_price:
                rows.append((s, i, r.Index, score))
    C.MIN_SCORE = saved
    return pd.DataFrame(rows, columns=["symbol", "i", "date", "score"])


def run_trades(frames, picks, fee):
    by = dict(frames)
    out = []
    for p in picks.itertuples():
        f = by[p.symbol]
        i = p.i
        if i + 1 >= len(f):
            continue
        r = f.iloc[i]
        stop, target = trade_levels(r.close, r.atr)
        status, ret, n = simulate(f.high.values[i + 1:], f.low.values[i + 1:], f.close.values[i + 1:],
                                  r.close, stop, target)
        if status != "open":
            out.append(dict(symbol=p.symbol, date=p.date, score=p.score, status=status, ret=ret - fee, days=n))
    return pd.DataFrame(out)


def baseline(frames, fee, step=3):
    """Tos pačios išėjimo taisyklės, bet įeinant bet kurią dieną (kas 3-ią, kad greičiau)."""
    rows = [(s, i, f.index[i], 0) for s, f in frames for i in range(0, len(f), step)]
    return run_trades(frames, pd.DataFrame(rows, columns=["symbol", "i", "date", "score"]), fee)


# ---------------------------------------------------------------- ataskaita
def stats(t):
    if t.empty:
        return dict(n=0, win=0, avg=0, pf=0, days=0)
    gains, losses = t.ret[t.ret > 0].sum(), -t.ret[t.ret < 0].sum()
    return dict(n=len(t), win=(t.ret > 0).mean() * 100, avg=t.ret.mean() * 100,
                pf=gains / losses if losses else float("inf"), days=t.days.mean())


def line(label, s):
    return (f"{label:<22}{s['n']:>6}{s['win']:>8.0f}%{s['avg']:>+9.2f}%"
            f"{s['pf']:>8.2f}{s['days']:>8.1f}")


HEADER = f"{'':<22}{'Sand.':>6}{'Laimi':>9}{'Vid.':>10}{'PF':>8}{'Dienos':>8}"


def report(name, frames, fee):
    sig = scored(frames)
    sig = sig[sig.score >= C.MIN_SCORE]
    t = run_trades(frames, sig, fee)
    b = baseline(frames, fee)
    print(f"\n=== {name} ===\n{HEADER}")
    print(line("Signalai", stats(t)))
    print(line("Bet kuri diena (bazė)", stats(b)))
    if not t.empty:
        for s, g in t.groupby(t.score.clip(upper=7)):
            print(line(f"  balas {s}{'+' if s == 7 else ''}", stats(g)))
        print(f"Rezultatai: 🎯 {(t.status == 'target').sum()}  🛑 {(t.status == 'stop').sum()}"
              f"  ⌛ {(t.status == 'timeout').sum()}")
    return t


def optimize(name, frames, fee):
    grid_rv = [2.0, 2.5, 3.0, 4.0]
    grid_ms = [3, 4, 5, 6]
    grid_exit = [(1.5, 3.0), (2.0, 3.0), (2.0, 4.0), (3.0, 6.0)]
    dates = pd.Series([d for _, f in frames for d in f.index])
    cut = dates.quantile(0.7)
    print(f"\n=== {name}: optimizavimas (mokymas iki {cut.date()}, testas po) ===")
    res = []
    saved = (C.REL_VOLUME, C.STOP_ATR, C.TARGET_ATR)
    for rv in grid_rv:
        C.REL_VOLUME = rv
        sc = scored(frames)
        for ms, (st, tg) in itertools.product(grid_ms, grid_exit):
            C.STOP_ATR, C.TARGET_ATR = st, tg
            t = run_trades(frames, sc[sc.score >= ms], fee)
            if t.empty:
                continue
            tr, te = stats(t[t.date < cut]), stats(t[t.date >= cut])
            res.append(dict(rv=rv, ms=ms, stop=st, target=tg, tr=tr, te=te))
    C.REL_VOLUME, C.STOP_ATR, C.TARGET_ATR = saved
    res = [r for r in res if r["tr"]["n"] >= 30]
    res.sort(key=lambda r: -r["tr"]["avg"])
    print(f"{'Apimtis  Balas  Stop  Tikslas':<32}{'MOKYMAS vid./n':>16}{'TESTAS vid./n':>16}{'Testo PF':>10}")
    for r in res[:10]:
        print(f"×{r['rv']:<7}{r['ms']:<7}{r['stop']:<6}{r['target']:<10}"
              f"{r['tr']['avg']:>+9.2f}%/{r['tr']['n']:<5}{r['te']['avg']:>+9.2f}%/{r['te']['n']:<5}{r['te']['pf']:>9.2f}")
    print("Rinkis nustatymus, kurie gerai veikia IR mokyme, IR teste. Jei teste prasčiau nei bazė – tai buvo atsitiktinumas.")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--market", choices=["stocks", "crypto", "both"], default="both")
    p.add_argument("--years", type=int, default=5)
    p.add_argument("--optimize", action="store_true")
    a = p.parse_args()
    markets = ["stocks", "crypto"] if a.market == "both" else [a.market]
    names = {"stocks": "JAV akcijos", "crypto": "Kripta (top 30)"}
    out = []
    for m in markets:
        try:
            frames = load(m, a.years)
        except Exception as e:
            print(f"{names[m]}: nepavyko gauti duomenų ({e})")
            continue
        if a.optimize:
            optimize(names[m], frames, FEES[m])
        else:
            out.append(report(names[m], frames, FEES[m]))
    if out:
        pd.concat(out).to_csv("backtest_trades.csv", index=False)
        print("\nVisi sandoriai: backtest_trades.csv")
        print("Vid. = vidutinis sandoris po mokesčių. PF (profit factor) = pelnas / nuostoliai; > 1.3 jau gerai.")


if __name__ == "__main__":
    main()
