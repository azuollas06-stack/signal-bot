"""Žinučių siuntimas į Telegram."""
import html

import requests

import config as C
from signals import MAX_SCORE

LIMIT = 4000


def send(text):
    if not C.TELEGRAM_TOKEN or not C.TELEGRAM_CHAT_ID:
        raise SystemExit("Nenustatytas TELEGRAM_TOKEN arba TELEGRAM_CHAT_ID (žr. README).")
    url = f"https://api.telegram.org/bot{C.TELEGRAM_TOKEN}/sendMessage"
    for chunk in _chunks(text):
        r = requests.post(url, data={"chat_id": C.TELEGRAM_CHAT_ID, "text": chunk,
                                     "parse_mode": "HTML", "disable_web_page_preview": True},
                          timeout=20)
        r.raise_for_status()


def _chunks(text):
    parts, cur = [], ""
    for block in text.split("\n\n"):
        if len(cur) + len(block) + 2 > LIMIT and cur:
            parts.append(cur)
            cur = ""
        cur += ("\n\n" if cur else "") + block
    if cur:
        parts.append(cur)
    return parts


def print_chat_id():
    """Parodo chat ID: pirma parašyk savo botui bet kokią žinutę."""
    if not C.TELEGRAM_TOKEN:
        raise SystemExit("Pirma nustatyk TELEGRAM_TOKEN.")
    j = requests.get(f"https://api.telegram.org/bot{C.TELEGRAM_TOKEN}/getUpdates", timeout=20).json()
    seen = set()
    for u in j.get("result", []):
        chat = (u.get("message") or u.get("channel_post") or {}).get("chat")
        if chat and chat["id"] not in seen:
            seen.add(chat["id"])
            print(f"chat_id = {chat['id']}  ({chat.get('title') or chat.get('first_name', '')})")
    if not seen:
        print("Nerasta. Parašyk savo botui Telegram'e žinutę (pvz. /start) ir paleisk dar kartą.")


def _money(x):
    return f"${x:,.2f}" if x >= 1 else "$" + f"{x:.10f}".rstrip("0")


def format_alert(a):
    is_stock = a["kind"] == "stock"
    sym = a["symbol"]
    name = sym if is_stock else sym.replace("USDT", "")
    link = (f"https://finance.yahoo.com/quote/{sym}" if is_stock
            else f"https://www.tradingview.com/symbols/BINANCE-{sym}/")
    price, stop, target = a["price"], a["stop"], a["target"]
    risk = price - stop
    if a.get("setup") == "earnings":
        head = f"📊 <b><a href=\"{link}\">{html.escape(name)}</a></b> · Stipri ataskaita"
    else:
        head = (f"{'🏢' if is_stock else '🪙'} <b><a href=\"{link}\">{html.escape(name)}</a></b>"
                f" · balas <b>{a['score']}/{MAX_SCORE}</b>")
    lines = [
        head,
        f"Kaina {_money(price)} ({a['ret_1d'] * 100:+.1f} % per parą)",
        *a["reasons"], *a["warns"],
        f"🎯 Tikslas {_money(target)} ({(target / price - 1) * 100:+.1f} %)"
        f" · 🛑 Stop {_money(stop)} ({(stop / price - 1) * 100:+.1f} %)",
    ]
    if risk > 0:
        qty = C.RISK_PER_TRADE / risk
        q = f"{qty:,.0f}" if qty >= 10 else (f"{qty:.2f}" if qty >= 1 else f"{qty:.4g}")
        lines.append(f"💼 Rizikuojant {C.RISK_PER_TRADE} $: ~{q} vnt. (≈{_money(qty * price)})")
    if a.get("paper"):
        lines.append(a["paper"])
    news = a.get("news")
    if news:
        title, url = news
        t = html.escape(title[:120])
        lines.append(f"📰 <a href=\"{html.escape(url)}\">{t}</a>" if url else f"📰 {t}")
    return "\n".join(lines)
