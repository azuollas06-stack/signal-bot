"""Vienas skenavimas: surenka duomenis, randa signalus, grąžina sąrašą."""
import csv
import datetime as dt
import json
import os
import time

import catalysts as K
import config as C
import data as D
import earnings as E
import universe as U
from signals import MAX_SCORE, compute_features, score_row, trade_levels

BENCH_STOCK, BENCH_CRYPTO = "SPY", "BTCUSDT"
RANKED = []      # visi kandidatai su balu (svetainės reitingui)
REGIME = {}      # rinkos būklė: SPY ir BTC
RADAR = []       # visi peržiūrėti simboliai radarui: [simbolis, rūšis, apimtis ×, 3 d. %, 20 d. %, balas, dienos %]
STATS = {}       # kiek peržiūrėta
NAMES = {}       # tikeris → (pavadinimas, sektorius)


def _radar(kind, symbol, r, score):
    def n(x, d=3):
        try:
            x = float(x)
            return None if x != x else round(x, d)
        except (TypeError, ValueError):
            return None
    RADAR.append([symbol, 1 if kind == "crypto" else 0, n(r.rel_vol, 2), n(r.ret_3d), n(r.ret20), int(score), n(r.ret_1d)])


def _num(x, nd=4):
    try:
        x = float(x)
        return None if x != x else round(x, nd)
    except (TypeError, ValueError):
        return None


def _rank(kind, symbol, r, score, reasons, warns, alert, df=None):
    if score < 3:
        return
    stop, target = trade_levels(r.close, r.atr)
    item = dict(kind=kind, symbol=symbol, score=int(score), price=float(r.close),
                ret_1d=float(r.ret_1d) if r.ret_1d == r.ret_1d else 0.0,
                stop=float(stop), target=float(target), reasons=reasons, warns=warns, alert=bool(alert),
                rel_vol=_num(r.rel_vol, 2), ret20=_num(r.ret20), rs20=_num(r.rs20), rsi=_num(r.rsi, 1),
                atr_pct=_num(r.atr / r.close), ma50=_num(r.ma50, 6), ma200=_num(r.ma200, 6))
    if symbol in NAMES:
        item["name"], item["sector"] = NAMES[symbol]
    if df is not None and len(df):
        closes = df["close"].iloc[-90:]
        item["hist"] = [float(f"{v:.6g}") for v in closes]
        item["hist_start"] = str(closes.index[0].date())
        item["hi52"] = float(df["high"].iloc[-252:].max())
        item["lo52"] = float(df["low"].iloc[-252:].min())
    RANKED.append(item)


def _regime(name, df):
    try:
        f = compute_features(df).iloc[-1]
        REGIME[name] = dict(up=bool(f.close > f.ma50), above200=bool(f.close > f.ma200),
                            ret20=float(f.ret20), price=float(f.close))
    except Exception:
        pass


def _alert(kind, symbol, r, score, reasons, warns, setup="momentum", stop=None, target=None):
    if stop is None:
        stop, target = trade_levels(r.close, r.atr)
    return dict(kind=kind, symbol=symbol, score=score, price=float(r.close), ret_1d=float(r.ret_1d),
                stop=float(stop), target=float(target), reasons=reasons, warns=warns, setup=setup,
                key=symbol if setup == "momentum" else f"{symbol}:{setup}")


def _earnings_alert(t, r, e, score):
    # Stop: kaina prieš ataskaitą (jei „spraga“ užsidaro, idėja nebegalioja), bet ne toliau nei 3 ATR
    stop = max(e["pre_close"], r.close - 3 * r.atr)
    target = r.close + 2 * (r.close - stop)
    est = f" vs prognozė ${e['est']:.2f}" if e["est"] is not None else ""
    reasons = [
        f"💵 EPS ${e['eps']:.2f}{est} (<b>{e['surprise']:+.0f} %</b>), ataskaita {e['date']}",
        f"🚀 Kaina {e['reaction'] * 100:+.1f} % nuo ataskaitos · apimtis ×{e['vol']:.1f}",
        "📈 Tokios akcijos istoriškai dažnai kyla dar kelias savaites (post-earnings drift)",
    ]
    warns = ["🛑 Stop = kaina prieš ataskaitą: jei ten grįžta, idėja nebegalioja"]
    return _alert("stock", t, r, score, reasons, warns, setup="earnings", stop=stop, target=target)


def scan_stocks(errors):
    social = {}
    try:
        social = D.reddit_mentions("all-stocks")
    except Exception as e:
        errors.append(f"Reddit (akcijos): {e}")
    trending = [t for t, _ in sorted(social.items(), key=lambda kv: kv[1]["rank"])][:C.ADD_TRENDING_STOCKS]
    base, names = U.stock_universe()
    NAMES.update(names)
    tickers = list(dict.fromkeys([BENCH_STOCK] + base + trending))

    data = D.fetch_stocks(tickers)
    bench = data.get(BENCH_STOCK)
    if bench is not None:
        _regime("stocks", bench)
    if bench is None:
        errors.append("Nepavyko gauti SPY: rinkos filtras išjungtas")
    frac = D.us_session_fraction()
    today = dt.datetime.now(D.NY).date()
    alerts = []
    cat_data = K.load_all()
    ecache = E.load_cache()
    earn_universe = set(C.STOCK_WATCHLIST) | set(C.MY_PORTFOLIO) | set(trending)
    for t, df in data.items():
        if t == BENCH_STOCK:
            continue
        df = df.copy()
        # Sesijos metu šiandienos apimtis dar nepilna: perskaičiuojam į visos dienos tempą
        if frac is not None and df.index[-1].date() == today:
            df.iloc[-1, df.columns.get_loc("volume")] /= max(frac, 0.25)
        r = compute_features(df, bench).iloc[-1]
        if r.close < C.MIN_PRICE_STOCK:
            continue
        if (df.close * df.volume).iloc[-21:-1].mean() < C.MIN_DOLLAR_VOLUME_STOCK:
            continue
        cats = K.recent(t, cat_data)
        ok, score, reasons, warns = score_row(r, social.get(t), cats)
        _radar("stock", t, r, score)
        STATS["stocks"] = STATS.get("stocks", 0) + 1
        _rank("stock", t, r, score, reasons, warns, ok, df)
        if ok:
            alerts.append(_alert("stock", t, r, score, reasons, warns))
        if t in earn_universe:
            e = E.earnings_setup(df, E.earnings_rows(t, ecache))
            if e:
                alerts.append(_earnings_alert(t, r, e, score))
    E.save_cache(ecache)

    for a in alerts:   # kontekstas tik signalams (kad būtų greita)
        try:
            ctx = D.stock_context(a["symbol"])
        except Exception:
            continue
        if ctx["earnings"]:
            days = (ctx["earnings"] - today).days
            if 0 <= days <= C.EARNINGS_WARN_DAYS:
                a["warns"].append(f"📅 Ataskaita po {days} d. ({ctx['earnings']}): galimas didelis šuolis į bet kurią pusę")
        a["news"] = ctx["news"]
    return alerts


def scan_crypto(errors):
    social = {}
    try:
        social = D.reddit_mentions("all-crypto")
    except Exception as e:
        errors.append(f"Reddit (kripta): {e}")
    universe = D.crypto_universe(C.MIN_QUOTE_VOLUME_CRYPTO)
    symbols = list(universe)[:C.CRYPTO_TOP_N]
    symbols += [s for s in C.CRYPTO_EXTRA if s not in symbols]
    symbols += [t + "USDT" for t in social if t + "USDT" in universe and t + "USDT" not in symbols]

    try:
        bench = D.fetch_crypto(BENCH_CRYPTO)
        _regime("crypto", bench)
    except Exception as e:
        bench = None
        errors.append(f"Nepavyko gauti BTC: rinkos filtras išjungtas ({e})")

    alerts = []
    for s in symbols:
        try:
            df = bench.copy() if s == BENCH_CRYPTO and bench is not None else D.fetch_crypto(s)
        except Exception as e:
            errors.append(f"{s}: {e}")
            continue
        if len(df) < 60:
            continue
        # paskutinė dienos žvakė nepilna: imam slenkančią 24 h apyvartą
        if s in universe:
            df.iloc[-1, df.columns.get_loc("volume")] = universe[s]
        r = compute_features(df, None if s == BENCH_CRYPTO else bench).iloc[-1]
        ok, score, reasons, warns = score_row(r, social.get(s[:-4]))   # kriptai SEC naujienų nėra
        _radar("crypto", s, r, score)
        STATS["crypto"] = STATS.get("crypto", 0) + 1
        _rank("crypto", s, r, score, reasons, warns, ok, df)
        if ok:
            alerts.append(_alert("crypto", s, r, score, reasons, warns))
        time.sleep(0.05)
    return alerts


def run_scan(markets=("stocks", "crypto")):
    errors, alerts = [], []
    RANKED.clear()
    REGIME.clear()
    RADAR.clear()
    STATS.clear()
    if "stocks" in markets:
        try:
            alerts += scan_stocks(errors)
        except Exception as e:
            errors.append(f"Akcijos: {type(e).__name__}: {e}")
    if "crypto" in markets:
        try:
            alerts += scan_crypto(errors)
        except Exception as e:
            errors.append(f"Kripta: {type(e).__name__}: {e}")
    alerts.sort(key=lambda a: -a["score"])
    return alerts, errors


# ---------------------------------------------------------------- pasikartojimai ir žurnalas
def filter_new(alerts):
    state = {}
    if os.path.exists(C.STATE_FILE):
        try:
            with open(C.STATE_FILE) as fh:
                state = json.load(fh)
        except Exception:
            state = {}
    now = time.time()
    cooldown = C.ALERT_COOLDOWN_HOURS * 3600
    fresh = [a for a in alerts if now - state.get(a.get("key", a["symbol"]), 0) > cooldown]
    for a in fresh:
        state[a.get("key", a["symbol"])] = now
    state = {k: v for k, v in state.items() if now - v < 7 * 86400}
    with open(C.STATE_FILE, "w") as fh:
        json.dump(state, fh)
    return fresh


LOG_FIELDS = ["time_utc", "kind", "setup", "symbol", "price", "score", "stop", "target"]


def log_alerts(alerts):
    new_file = not os.path.exists(C.LOG_FILE)
    with open(C.LOG_FILE, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=LOG_FIELDS)
        if new_file:
            w.writeheader()
        now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
        for a in alerts:
            w.writerow({"time_utc": now, "kind": a["kind"], "setup": a.get("setup", "momentum"), "symbol": a["symbol"],
                        "price": round(a["price"], 8), "score": a["score"],
                        "stop": round(a["stop"], 8), "target": round(a["target"], 8)})
