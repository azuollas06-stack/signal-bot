"""Paleidimas.

  python run.py              – vienas skenavimas, signalai į Telegram
  python run.py --loop 60    – skenuoti kas 60 min. (palik veikti kompiuteryje)
  python run.py --dry-run    – tik parodyti ekrane, nieko nesiųsti
  python run.py --chat-id    – sužinoti savo Telegram chat ID
  python run.py --test       – išsiųsti bandomąją žinutę
  python run.py --only crypto (arba stocks)
  python run.py --report     – kaip sekėsi jau išsiųstiems signalams (ir į Telegram)
  python run.py --news       – įmonių pranešimai ir insiderių pirkimai (vieną kartą)
  python run.py --auto       – viskas, kas tuo metu priklauso (naudoja GitHub kas 15 min.)
  python run.py --paper      – treniruočių sąskaitos būklė
  python run.py --daemon     – veikia nuolat: pranešimai kas 5 min., signalai kas 60 min.,
                               sekmadienį 19 val. – savaitės ataskaita
"""
import argparse
import datetime as dt
import html
import json
import time
from zoneinfo import ZoneInfo

import activist as A
import commands as CMD
import export as X
import scan as S
import insider as I
import listings as L
import memes as M
import news as N
import paper as P

import config as C
import telegram as T
from report import build_report, format_report
from scan import filter_new, log_alerts, run_scan


def once(args):
    markets = (args.only,) if args.only else ("stocks", "crypto")
    alerts, errors = run_scan(markets)
    if not args.dry_run and not args.only:
        try:
            rep = build_report()
            rows = [] if rep is None or rep.empty else [
                {**r, "date": str(r["date"]), "ret": float(r["ret"])} for r in rep.to_dict("records")]
        except Exception as e:
            print("KLAIDA (ataskaita svetainei):", e)
            rows = None
        X.save_scan(list(S.RANKED), dict(S.REGIME), rows, list(S.RADAR), dict(S.STATS))
    new = alerts if args.dry_run else filter_new(alerts)
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    for e in errors:
        print("KLAIDA:", e)
    print(f"[{stamp}] signalų: {len(alerts)}, naujų: {len(new)}")
    if not new:
        return 0, errors
    if C.PAPER_ENABLED and not args.dry_run:
        st = P.load()
        for a in new:
            try:
                a["paper"] = P.try_open(st, a)
            except Exception as e:
                a["paper"] = f"🧪 Treniruočių sąskaitos klaida: {e}"
        P.save(st)
    msg = (f"🔎 <b>Signalai {stamp}</b> ({len(new)})\n\n"
           + "\n\n".join(T.format_alert(a) for a in new)
           + "\n\n<i>Tai neįprasto aktyvumo signalai, ne patarimas pirkti.</i>")
    if args.dry_run:
        print(msg)
    else:
        log_alerts(new)
        T.send(msg)
    return len(new), errors


def _send_or_print(args, msg):
    if args.dry_run:
        print(msg, "\n")
    else:
        T.send(msg)


def news_once(args):
    """Grąžina (išsiųstų įvykių skaičius, {dalis: klaida} visiškai neveikusioms dalims, smulkios klaidos)."""
    watch = set(C.STOCK_WATCHLIST) | set(C.MY_PORTFOLIO)
    stamp = dt.datetime.now().strftime("%H:%M")
    sent, failed, minor = 0, {}, []
    for name, fn, fmt in (("pranešimai", N.check_news, N.format_event),
                          ("insideriai", I.check_insiders, I.format_insider),
                          ("aktyvistai", A.check_activists, A.format_activist),
                          ("kriptos listingai", lambda w: L.check_listings(), L.format_listing)):
        try:
            events, errors, first = fn(watch)
        except Exception as e:
            print(f"KLAIDA ({name}): {e}")
            failed[name] = f"{type(e).__name__}: {str(e)[:120]}"
            continue
        for e in errors:
            print("KLAIDA:", e)
        minor += [f"{name}: {str(e)[:100]}" for e in errors]
        if first:
            print(f"[{stamp}] {name}: pirmas paleidimas – esami įsiminti, nauji bus siunčiami nuo dabar.")
            continue
        print(f"[{stamp}] {name}: naujų {len(events)}")
        for ev in events:
            _send_or_print(args, fmt(ev))
            sent += 1
    return sent, failed, minor


def _run_state():
    try:
        with open(C.RUN_STATE_FILE) as fh:
            return json.load(fh)
    except Exception:
        return {}


def _health(args, st, failed):
    """Įspėja Telegram'e, jei kuri nors dalis neveikia 3 kartus iš eilės (ir kai vėl pradeda veikti)."""
    fails = st.setdefault("fails", {})
    for name in set(fails) | set(failed):
        if name in failed:
            fails[name] = fails.get(name, 0) + 1
            if fails[name] == 3:
                _send_or_print(args, f"⚠️ <b>Botas:</b> neveikia „{name}“ (3 kartus iš eilės).\n"
                                     f"<code>{failed[name][:200]}</code>\nKitos dalys veikia toliau.")
        else:
            if fails.get(name, 0) >= 3:
                _send_or_print(args, f"✅ <b>Botas:</b> „{name}“ vėl veikia.")
            fails.pop(name, None)


def _briefing_facts():
    """Faktai rytiniam briefing'ui (be išgalvotų dalykų – tik tai, ką botas žino)."""
    est = X._load(C.EXPORT_STATE_FILE, {})
    f = {"rinka": est.get("regime"), "kandidatai": [
        {k: a.get(k) for k in ("symbol", "kind", "score", "ret_1d", "reasons", "warns")} for a in (est.get("ranked") or [])[:5]]}
    cats = X._catalysts(2)
    f["ivykiai_48h"] = [{k: c.get(k) for k in ("ticker", "label", "dir", "value")} for c in cats[:12]]
    try:
        ps = P.load()
        eq = P.equity(ps, P.current_prices(ps["positions"]))
        f["treniruociu_saskaita"] = {"verte": round(eq), "graza": round(eq / ps["start_cash"] - 1, 4),
                                    "pozicijos": [p["symbol"] for p in ps["positions"]]}
    except Exception:
        pass
    rad = X.load_radar()
    if rad:
        f["multibagger"] = {k: [{"ticker": a["ticker"], "score": a["score"], "kodel": (a.get("why") or [""])[0]} for a in v[:3]]
                            for k, v in (rad.get("candidates") or {}).items()}
    return f


def _daily_heartbeat(args, st, now):
    """Kasdien 7:30: AI rytinis briefing'as (+ boto būklė). Jei AI nepasiekiamas – trumpa būklės žinutė."""
    today = now.strftime("%Y-%m-%d")
    if (now.hour, now.minute) < (7, 30) or st.get("hb_day") == today:
        return
    s = st.get("stats", {})
    if st.get("hb_day"):
        lines = []
        try:
            facts = _briefing_facts()
            ai = X.ai_call("briefing", facts)
        except Exception as e:
            print("Briefing klaida:", e)
            ai, facts = None, {}
        if ai:
            X.save_briefing({"date": today, **ai})
            lines += [f"☀️ <b>{html.escape(ai.get('antraste', 'Rytinis briefing'))}</b>", html.escape(ai.get("tekstas", ""))]
            if ai.get("stebeti"):
                lines.append("\n👀 <b>Šiandien stebėti:</b>\n" + "\n".join(f"• {html.escape(x.strip())}" for x in ai["stebeti"].split(";") if x.strip()))
            lines.append("")
        else:
            lines.append("☀️ <b>Labas rytas</b>")
        lines.append(f"🤖 Botas veikia ✅ · per parą {s.get('runs', 0)} patikrinimai, {s.get('news', 0)} pranešimai, {s.get('signals', 0)} signalai")
        tp = (facts or {}).get("treniruociu_saskaita")
        if tp:
            lines.append(f"🧪 Treniruočių sąskaita: ${tp['verte']:,} ({tp['graza'] * 100:+.1f} %)".replace(",", " "))
        broken = [n for n, c in st.get("fails", {}).items() if c >= 3]
        if broken:
            lines.append("⚠️ Neveikia: " + ", ".join(broken))
        _send_or_print(args, "\n".join(lines))
    st["hb_day"] = today
    st["stats"] = {}


def tick(args):
    """Vienas „žingsnis“: pranešimai visada; signalai, ryto ir savaitės ataskaitos – kai ateina laikas."""
    st = _run_state()
    stats = st.setdefault("stats", {})
    stats["runs"] = stats.get("runs", 0) + 1
    if not args.dry_run:
        try:
            n = CMD.poll(st)
            if n:
                print(f"Atsakyta į {n} komandas")
        except Exception as e:
            print("KLAIDA (komandos):", e)
    sent, failed, minor = news_once(args)
    stats["news"] = stats.get("news", 0) + sent
    if C.MEMES_ENABLED:
        try:
            stats["news"] += M.relay(st, lambda t: _send_or_print(args, t))
        except Exception as e:
            print("KLAIDA (memecoin radaras):", e)
            failed["memecoin radaras"] = f"{type(e).__name__}: {str(e)[:120]}"
    if C.PAPER_ENABLED and not args.dry_run:
        try:
            ps = P.load()
            for m in P.update(ps):
                _send_or_print(args, m)
            P.save(ps)
        except Exception as e:
            print("KLAIDA (treniruočių sąskaita):", e)
            failed["treniruočių sąskaita"] = str(e)[:150]
    if time.time() - st.get("scan", 0) >= C.SCAN_EVERY_MIN * 60 - 120 or X.needs_rescan():
        try:
            n, errs = once(args)
            stats["signals"] = stats.get("signals", 0) + n
            minor += [f"signalai: {e[:100]}" for e in errs]
        except Exception as e:
            print("KLAIDA (signalai):", e)
            failed["signalai"] = f"{type(e).__name__}: {str(e)[:120]}"
        st["scan"] = time.time()
    stats["minor"] = sorted(set(stats.get("minor", []) + minor))[:30]
    _health(args, st, failed)
    now = dt.datetime.now(ZoneInfo("Europe/Vilnius"))
    _daily_heartbeat(args, st, now)
    week = now.strftime("%G-%V")
    if now.weekday() == 6 and now.hour >= 19 and st.get("report_week") != week:
        _send_or_print(args, format_report(build_report()))
        if C.PAPER_ENABLED:
            _send_or_print(args, P.summary(P.load()))
        st["report_week"] = week
    if not args.dry_run:
        try:
            X.maybe_calibrate()
        except Exception as e:
            print("KLAIDA (kalibracija):", e)
        try:
            if X.export():
                print("Svetainės duomenys atnaujinti")
        except Exception as e:
            print("KLAIDA (svetainės eksportas):", e)
    with open(C.RUN_STATE_FILE, "w") as fh:
        json.dump(st, fh)


def daemon(args):
    print("Veikia nuolat. Sustabdyti: Ctrl+C")
    while True:
        try:
            tick(args)
        except Exception as e:
            print("KLAIDA:", e)
        time.sleep(C.NEWS_EVERY_MIN * 60)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--loop", type=int, metavar="MIN")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--chat-id", action="store_true")
    p.add_argument("--test", action="store_true")
    p.add_argument("--only", choices=["stocks", "crypto"])
    p.add_argument("--report", action="store_true")
    p.add_argument("--news", action="store_true")
    p.add_argument("--daemon", action="store_true")
    p.add_argument("--auto", action="store_true")
    p.add_argument("--paper", action="store_true")
    p.add_argument("--keyhash", action="store_true")
    args = p.parse_args()

    if args.chat_id:
        return T.print_chat_id()
    if args.report:
        msg = format_report(build_report())
        print(msg)
        if not args.dry_run and C.TELEGRAM_TOKEN:
            T.send(msg)
        return
    if args.news:
        return news_once(args)
    if args.daemon:
        return daemon(args)
    if args.auto:
        return tick(args)
    if args.keyhash:          # AI serverio raktui: spausdina tik dvigubą maišos kodą (saugu rodyti)
        import hashlib
        print("BOT_KEY_HASH =", hashlib.sha256(X.bot_key().encode()).hexdigest())
        return
    if args.paper:
        msg = P.summary(P.load())
        print(msg)
        if not args.dry_run and C.TELEGRAM_TOKEN:
            T.send(msg)
        return
    if args.test:
        T.send("✅ Botas veikia! Signalai ateis čia.")
        return print("Išsiųsta.")
    while True:
        try:
            once(args)
        except Exception as e:
            print("KLAIDA:", e)
        if not args.loop:
            break
        time.sleep(args.loop * 60)


if __name__ == "__main__":
    main()
