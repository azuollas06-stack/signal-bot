"""Bendra atmintis: naujienos ir insiderių pirkimai, kuriuos mato ir kainų skeneris."""
import json
import time

import config as C


def _load():
    try:
        with open(C.CATALYST_FILE) as fh:
            return json.load(fh)
    except Exception:
        return {}


def add(ticker, kind, label, direction, value=None, owner=None, routine=False):
    """kind: 'news' arba 'insider'."""
    data = _load()
    data.setdefault(ticker, []).append(
        {"t": time.time(), "kind": kind, "label": label, "dir": direction, "value": value, "owner": owner,
         "routine": bool(routine)})
    cutoff = time.time() - 45 * 86400
    data = {k: [x for x in v if x["t"] > cutoff] for k, v in data.items()}
    with open(C.CATALYST_FILE, "w") as fh:
        json.dump({k: v for k, v in data.items() if v}, fh)


def recent(ticker, data=None):
    """Grąžina {'news': [...per 3 d.], 'insider': [...per 30 d.]}"""
    data = _load() if data is None else data
    now = time.time()
    items = data.get(ticker, [])
    return {
        "news": [x for x in items if x["kind"] == "news" and now - x["t"] < C.NEWS_BOOST_DAYS * 86400],
        "insider": [x for x in items if x["kind"] == "insider" and now - x["t"] < C.INSIDER_BOOST_DAYS * 86400],
    }


def load_all():
    return _load()


def insider_summary(buys):
    owners = {b["owner"] for b in buys}
    total = sum(b["value"] or 0 for b in buys)
    return len(owners), total


def fmt_money(x):
    if x >= 1e9:
        return f"${x / 1e9:.1f} mlrd."
    if x >= 1e6:
        return f"${x / 1e6:.1f} mln."
    return f"${x / 1e3:.0f} tūkst."
