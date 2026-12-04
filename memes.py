"""Memecoin radaro įspėjimai Telegram'e.
Radaras veikia InvestAI serveryje (Cloudflare, kas minutę); botas kas paleidimą pasiima naujus įspėjimus
ir jų rezultatus po 24 val. (kad matytum ir nesėkmes, ne tik sėkmes)."""
import html

import config as C
import export as X


def _usd(v):
    if not v:
        return "–"
    return f"${v / 1e6:.1f} mln." if v >= 1e6 else f"${v / 1e3:.0f} tūkst."


def _x(v):
    return "rug (≈0)" if not v else f"×{v:.2f}".replace(".", ",")


def fmt_alert(a):
    why = "\n".join(f"✓ {html.escape(w)}" for w in (a.get("why") or [])[:3])
    flags = "\n".join(f"⚠️ {html.escape(w)}" for w in (a.get("flags") or [])[:2])
    sym = html.escape(a.get("sym") or a["mint"][:6])
    return (f"🚀 <b>Memecoin radaras: {sym}</b> · balas {a.get('score')}/100\n"
            f"{a.get('age')} min. nuo starto · FDV {_usd(a.get('fdv'))} · liq. {_usd(a.get('liq'))} · rizika {a.get('risk')}/100\n"
            f"{why}\n{flags}\n"
            f"<code>{a['mint']}</code>\n"
            f"<a href=\"https://dexscreener.com/solana/{a['mint']}\">DexScreener</a> · "
            f"<a href=\"https://rugcheck.xyz/tokens/{a['mint']}\">RugCheck</a>\n"
            f"<i>Eksperimentas: dauguma tokių token'ų vis tiek krenta. Rezultatą parodysiu po 24 val.</i>").replace("\n\n", "\n")


def fmt_result(a, cost):
    o = a.get("out") or {}
    net = (o.get("h24") or 0) * (1 - cost) - 1
    icon = "✅" if net > 0 else "❌"
    return (f"{icon} <b>{html.escape(a.get('sym') or a['mint'][:6])}</b> po 24 val.: {_x(o.get('h24'))} "
            f"({net * 100:+.0f} % po kaštų) · 1 val. {_x(o.get('h1'))} · 6 val. {_x(o.get('h6'))} · maks. {_x(a.get('max'))}")


def relay(st, send):
    """Grąžina išsiųstų žinučių skaičių. st – run_state žodynas (įsimena, ką jau siuntė)."""
    import requests
    key = X.bot_key()
    if not key:
        return 0
    r = requests.get(C.AI_WORKER_URL + "/memes", timeout=30, headers={"X-Bot-Key": key})
    if r.status_code == 404:
        return 0                        # serveris dar neatnaujintas
    r.raise_for_status()
    v = r.json()
    alerts = v.get("alerts") or []
    m = st.setdefault("memes", {})
    first = "t" not in m
    last = m.get("t", 0)
    sent = 0
    if not first:
        for a in sorted((a for a in alerts if a.get("t", 0) > last), key=lambda a: a["t"])[:5]:
            send(fmt_alert(a))
            sent += 1
    m["t"] = max([last] + [a.get("t", 0) for a in alerts])
    done = m.setdefault("done", [])
    res = [a for a in alerts if (a.get("out") or {}).get("h24") is not None and a["mint"] not in done]
    if res and not first:
        stats = (v.get("stats") or {}).get("h24") or {}
        lines = [fmt_result(a, v.get("cost", 0.03)) for a in res[:8]]
        if stats.get("n"):
            lines.append(f"\n📊 Iš viso {stats['n']} įspėj.: mediana {stats['median'] * 100:+.0f} %, "
                         f"pelningi {stats['win'] * 100:.0f} %, „rug“ {stats['rug'] * 100:.0f} %")
        send("🧾 <b>Memecoin radaro rezultatai</b>\n" + "\n".join(lines))
        sent += 1
    m["done"] = (done + [a["mint"] for a in res])[-200:]
    return sent
