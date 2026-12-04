"""Telegram komandos: /check TIKERIS, /top, /paper, /help.
Botas tikrina naujas žinutes kiekvieno paleidimo metu (GitHub – kas ~15 min., --daemon – kas 5 min.).
Atsako tik tavo pokalbiui (TELEGRAM_CHAT_ID)."""
import html
import json

import requests

import catalysts as K
import config as C
import data as D
import telegram as T
from signals import MAX_SCORE, compute_features, score_row, trade_levels

HELP = ("🤖 <b>Komandos</b>\n"
        "/ca ADRESAS – memecoin rizikos patikra (Solana; galima tiesiog įklijuoti adresą)\n"
        "/check GRAB – pilna akcijos ar kriptovaliutos analizė (galima rašyti ir tiesiog <code>GRAB</code>)\n"
        "/top – 5 stipriausi šiandienos kandidatai\n"
        "/paper – treniruočių sąskaitos būklė\n"
        "/help – šis sąrašas\n\n"
        "Atsakau per ~15 min. (tikrinu kiekvieno paleidimo metu).")


def _pct(v):
    return "–" if v is None or v != v else f"{v * 100:+.1f} %"


def _money(x):
    return f"${x:,.2f}" if x >= 1 else f"${x:.6g}"


def _calib_line(kind, score):
    try:
        with open(C.EXPORT_STATE_FILE) as fh:
            cal = (json.load(fh).get("calibration") or {}).get("crypto" if kind == "crypto" else "stocks") or {}
    except Exception:
        return ""
    key = "7+" if score >= 7 else "6" if score >= 6 else "5" if score >= 5 else "3-4" if score >= 3 else None
    b = (cal.get("buckets") or {}).get(key) if key else None
    if not b:
        return ""
    return (f"📚 Panašūs signalai istoriškai ({b['n']} atv.): 🎯 tikslas {b['target'] * 100:.0f} % · "
            f"🛑 stop {b['stop'] * 100:.0f} % · mediana {_pct(b['q50'])} (8 iš 10: {_pct(b['q10'])}…{_pct(b['q90'])})")


def check(sym):
    sym = sym.upper().strip().lstrip("$").replace("/", "")
    if not sym or len(sym) > 12:
        return "Nurodyk tikerį, pvz. <code>/check GRAB</code>."
    kind, df, bench, name = "stock", None, None, sym
    if not sym.endswith("USDT"):
        try:
            data = D.fetch_stocks([sym, "SPY"])
            df, bench = data.get(sym), data.get("SPY")
        except Exception:
            df = None
    if df is None:
        pair = sym if sym.endswith("USDT") else sym + "USDT"
        try:
            df, bench, kind, name = D.fetch_crypto(pair), D.fetch_crypto("BTCUSDT"), "crypto", pair
        except Exception:
            return f"Neradau <b>{html.escape(sym)}</b> nei tarp JAV akcijų, nei Binance kriptovaliutų."
    if df is None or len(df) < 60:
        return f"<b>{html.escape(sym)}</b>: per mažai istorijos analizei."
    r = compute_features(df, None if name == "BTCUSDT" else bench).iloc[-1]
    ok, score, reasons, warns = score_row(r, None, K.recent(name))
    stop, target = trade_levels(r.close, r.atr)
    lines = [f"🔎 <b>{html.escape(name.replace('USDT', ''))}</b> · balas <b>{score}/{MAX_SCORE}</b>"
             f"{' · ✅ atitinka signalą' if ok else ''}",
             f"Kaina {_money(r.close)} ({_pct(r.ret_1d)} per parą, {_pct(r.ret20)} per 20 d.)"]
    if kind == "stock":
        try:
            import fundamentals as F
            f = F.get([sym]).get(sym, {})
            if f.get("name"):
                lines[0] += f"\n{html.escape(f['name'])}{' · ' + html.escape(f['sector']) if f.get('sector') else ''}"
            bits = []
            if f.get("rev_growth") is not None:
                bits.append(f"pajamų augimas {_pct(f['rev_growth'])}")
            if f.get("profit_margin") is not None:
                bits.append(f"pelno marža {_pct(f['profit_margin'])}")
            if f.get("fpe"):
                bits.append(f"P/E {f['fpe']:.0f}")
            if bits:
                lines.append("🏢 " + ", ".join(bits))
            if f.get("target_mean"):
                lines.append(f"🎓 Analitikai ({f.get('analysts', '?')}): {f.get('rec', '–')}, tikslas {_money(f['target_mean'])}"
                             f" ({_pct(f['target_mean'] / r.close - 1)})")
        except Exception:
            pass
    lines += reasons or ["Šiuo metu ypatingų požymių nėra."]
    lines += warns
    lines.append(f"🎯 Tikslas {_money(target)} ({_pct(target / r.close - 1)}) · 🛑 Stop {_money(stop)} ({_pct(stop / r.close - 1)})")
    cal = _calib_line(kind, score)
    if cal:
        lines.append(cal)
    lines.append("<i>Ne investavimo rekomendacija.</i>")
    return "\n".join(lines)


B58 = __import__("re").compile(r"[1-9A-HJ-NP-Za-km-z]{32,44}")


def ca(text):
    """Memecoin rizikos skeneris per InvestAI serverį (tas pats kaip svetainės Fomo puslapyje)."""
    import export as X
    m = B58.search(text or "")
    if not m:
        return "Įklijuok Solana token'o adresą, pvz. <code>/ca DvdmEnzt…pump</code>."
    addr = m.group(0)
    try:
        r = requests.get(C.AI_WORKER_URL + "/token", params={"ca": addr}, headers={"X-Bot-Key": X.bot_key()}, timeout=25)
        j = r.json()
    except Exception:
        return "Skeneris šiuo metu nepasiekiamas. Pabandyk vėliau."
    if not r.ok:
        return html.escape(j.get("error") or f"Klaida {r.status_code}")
    mk, sec, rk = j.get("market") or {}, j.get("security") or {}, j["risk"]
    def usd(v):
        if v is None:
            return "–"
        return f"${v / 1e6:.2f} mln." if v >= 1e6 else f"${v / 1e3:.1f} tūkst." if v >= 1e3 else f"${v:.0f}"
    icon = {"lo": "🟢", "mid": "🟡", "hi": "🔴", "xhi": "⛔"}.get(rk["cls"], "⚪")
    ratio = mk.get("fdv") / mk["liq"] if mk.get("fdv") and mk.get("liq") else None
    lines = [f"{icon} <b>{html.escape(mk.get('symbol') or addr[:6])}</b> · rizika <b>{rk['score']}/100</b> – {rk['level']}",
             f"Kaina {_money(mk['price']) if mk.get('price') else '–'} ({_pct((mk.get('ch24') or 0) / 100)} per 24 h, {_pct((mk.get('ch1') or 0) / 100)} per 1 h)",
             f"FDV {usd(mk.get('fdv'))} · Liq {usd(mk.get('liq'))}{f' [×{ratio:.0f}]' if ratio else ''} · Vol {usd(mk.get('vol24'))}"]
    if sec.get("holders") or sec.get("top10") is not None:
        lines.append(f"👥 Holderių {sec.get('holders') or '?'} · top 10: {sec.get('top10', 0):.0f} %"
                     + (f" · kūrėjas {sec['creatorPct']:.1f} %" if sec.get("creatorPct") is not None else ""))
    lines += [f"🚩 {html.escape(f['title'])}" for f in rk["red"][:6]]
    lines += [f"✅ {html.escape(g)}" for g in rk["green"][:4]]
    lines.append(f"🔗 <a href=\"https://dexscreener.com/solana/{addr}\">DexScreener</a> · "
                 f"<a href=\"https://app.bubblemaps.io/sol/token/{addr}\">Bubblemaps</a> · "
                 f"<a href=\"https://rugcheck.xyz/tokens/{addr}\">RugCheck</a>")
    lines.append("<i>Rizikos patikra, ne pirkimo signalas. ~98 % pump.fun token'ų baigiasi rug/dump.</i>")
    return "\n".join(lines)


def top():
    try:
        with open(C.EXPORT_STATE_FILE) as fh:
            ranked = json.load(fh).get("ranked") or []
    except Exception:
        ranked = []
    if not ranked:
        return "Šiandien kandidatų dar nėra."
    out = ["🏆 <b>Stipriausi kandidatai</b>"]
    for i, a in enumerate(ranked[:5], 1):
        out.append(f"{i}. <b>{html.escape(a['symbol'].replace('USDT', ''))}</b> – {a['score']}/{MAX_SCORE}, "
                   f"{_pct(a.get('ret_1d'))} per parą. {html.escape((a.get('reasons') or [''])[0])}")
    out.append("\nDetaliau: /check TIKERIS arba svetainės Signalų skiltyje.")
    return "\n".join(out)


def poll(state):
    """Perskaito naujas žinutes ir atsako. state – run_state žodynas (saugo offset)."""
    tok, chat = T._token(), T._chat()
    if not tok or not chat:
        return 0
    try:
        r = requests.get(f"https://api.telegram.org/bot{tok}/getUpdates",
                         params={"offset": state.get("tg_offset", 0), "timeout": 0, "allowed_updates": '["message"]'}, timeout=20)
        ups = r.json().get("result", []) if r.ok else []
    except Exception:
        return 0
    n = 0
    for u in ups:
        state["tg_offset"] = u["update_id"] + 1
        m = u.get("message") or {}
        if str((m.get("chat") or {}).get("id")) != chat:
            continue                       # tik tavo pokalbis
        text = (m.get("text") or "").strip()
        if not text:
            continue
        cmd, _, arg = text.partition(" ")
        cmd = cmd.split("@")[0].lower()
        try:
            if cmd in ("/start", "/help", "/pagalba"):
                reply = HELP
            elif cmd in ("/check", "/c", "/analize"):
                reply = check(arg) if arg else "Nurodyk tikerį, pvz. <code>/check GRAB</code>."
            elif cmd in ("/ca", "/fomo", "/rug"):
                reply = ca(arg)
            elif B58.fullmatch(text.strip()):
                reply = ca(text)
            elif cmd == "/top":
                reply = top()
            elif cmd in ("/paper", "/saskaita"):
                import paper as P
                reply = P.summary(P.load())
            elif not cmd.startswith("/") and 1 <= len(text) <= 10 and text.replace("-", "").isalnum():
                reply = check(text)
            else:
                reply = "Nežinau tokios komandos. " + HELP
            T.send(reply)
            n += 1
        except Exception as e:
            T.send(f"Nepavyko: {html.escape(str(e))[:200]}")
    return n
