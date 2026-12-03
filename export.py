"""Duomenys svetainei (investai → Signalai). Failas užšifruojamas slaptažodžiu (AES-GCM),
nes repozitorija vieša: be slaptažodžio niekas jo neperskaitys.

Struktūra (iššifravus): {generated_at, regime, ranked, signals, catalysts, paper}
"""
import base64
import datetime as dt
import hashlib
import json
import os
import time

import catalysts as K
import config as C
import paper as P

ITER = 250_000


def encrypt(obj, password):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    salt, iv = os.urandom(16), os.urandom(12)
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER).derive(password.encode())
    ct = AESGCM(key).encrypt(iv, json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode(), None)
    b64 = lambda b: base64.b64encode(b).decode()
    return {"v": 1, "alg": "AES-GCM", "kdf": "PBKDF2-SHA256", "iter": ITER, "salt": b64(salt), "iv": b64(iv), "ct": b64(ct)}


def _load(path, default):
    try:
        with open(path) as fh:
            return json.load(fh)
    except Exception:
        return default


def _save(path, obj):
    with open(path, "w") as fh:
        json.dump(obj, fh, ensure_ascii=False)


def save_scan(ranked, regime, report_rows=None):
    """Iškviečiama po kiekvieno skenavimo: įsimena reitingą ir signalų rezultatus."""
    st = _load(C.EXPORT_STATE_FILE, {})
    st["ranked"] = sorted(ranked, key=lambda a: -a["score"])[:30]
    st["regime"] = regime or st.get("regime", {})
    st["scan_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")
    if report_rows is not None:
        st["signals"] = report_rows
    _save(C.EXPORT_STATE_FILE, st)


def _catalysts(days=30):
    out, now = [], time.time()
    for t, items in K.load_all().items():
        for x in items:
            if now - x["t"] < days * 86400:
                out.append(dict(ticker=t, kind=x["kind"], label=x["label"], dir=x["dir"],
                                value=x.get("value"), owner=x.get("owner"),
                                at=dt.datetime.fromtimestamp(x["t"], dt.timezone.utc).isoformat(timespec="minutes")))
    return sorted(out, key=lambda x: x["at"], reverse=True)[:80]


def _paper():
    st = P.load()
    px = P.current_prices(st["positions"]) if st["positions"] else {}
    eq = P.equity(st, px)
    spy = P.price_stock("SPY")
    hist = st.setdefault("history", [])
    today = str(dt.date.today())
    if not hist or hist[-1][0] != today:
        hist.append([today, round(eq, 2), spy])
    else:
        hist[-1] = [today, round(eq, 2), spy]
    st["history"] = hist[-400:]
    P.save(st)
    spy_ret = (spy / st["spy_start"] - 1) if spy and st.get("spy_start") else None
    pos = [dict(symbol=p["symbol"], kind=p["kind"], qty=p["qty"], entry=p["entry"],
                last=px.get(p["symbol"]) or p["last"], stop=p["stop"], target=p["target"],
                opened=dt.datetime.fromtimestamp(p["opened"], dt.timezone.utc).date().isoformat(),
                setup=p.get("setup"), score=p.get("score")) for p in st["positions"]]
    closed = [dict(symbol=c["symbol"], kind=c["kind"], ret=c["ret"], pnl=c["pnl"], days=c["days"], why=c["why"],
                   closed=dt.datetime.fromtimestamp(c["closed"], dt.timezone.utc).date().isoformat(),
                   setup=c.get("setup"), score=c.get("score")) for c in st["closed"][-60:]]
    return dict(equity=eq, start_cash=st["start_cash"], cash=st["cash"], ret=eq / st["start_cash"] - 1,
                spy_ret=spy_ret, start=dt.datetime.fromtimestamp(st["start"], dt.timezone.utc).date().isoformat(),
                positions=pos, closed=closed, history=st["history"])


def export():
    """Sudeda viską į vieną užšifruotą failą. Grąžina True, jei turinys pasikeitė."""
    password = "".join((C.SITE_PASSWORD or "").split())
    if not password:
        return False
    st = _load(C.EXPORT_STATE_FILE, {})
    payload = dict(regime=st.get("regime", {}), ranked=st.get("ranked", []), signals=st.get("signals", []),
                   scan_at=st.get("scan_at"), catalysts=_catalysts(),
                   paper=_paper() if C.PAPER_ENABLED else None,
                   settings=dict(min_score=C.MIN_SCORE, paper_min_score=C.PAPER_MIN_SCORE, max_score=15))
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()
    if digest == st.get("digest") and os.path.exists(C.EXPORT_FILE):
        return False
    payload["generated_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")
    os.makedirs(os.path.dirname(C.EXPORT_FILE) or ".", exist_ok=True)
    _save(C.EXPORT_FILE, encrypt(payload, password))
    st["digest"] = digest
    _save(C.EXPORT_STATE_FILE, st)
    return True
