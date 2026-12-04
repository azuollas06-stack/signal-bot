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


def save_scan(ranked, regime, report_rows=None, radar=None, stats=None):
    """Iškviečiama po kiekvieno skenavimo: įsimena reitingą, įmonių duomenis ir signalų rezultatus."""
    st = _load(C.EXPORT_STATE_FILE, {})
    ranked = sorted(ranked, key=lambda a: -a["score"])[:30]
    # Įmonių duomenys stipriausiems akcijų kandidatams
    top = [a["symbol"] for a in ranked if a["kind"] == "stock" and a["score"] >= 4][:12]
    if top:
        try:
            import fundamentals as F
            fund = F.get(top)
            for a in ranked:
                if a["symbol"] in fund:
                    a["fund"] = {k: v for k, v in fund[a["symbol"]].items() if not k.startswith("_")}
        except Exception as e:
            print("Įmonių duomenų klaida:", e)
    # AI santrauka (jei yra ANTHROPIC_API_KEY): 5 stipriausiems, kartą per dieną
    theses = st.get("theses", {})
    if C.ANTHROPIC_API_KEY or (C.AI_THESIS and bot_key()):
        today = str(dt.date.today())
        for a in ranked[:5]:
            key = f"{a['symbol']}:{today}"
            if not theses.get(key):
                theses[key] = _ai_thesis(a)
        theses = {k: v for k, v in theses.items() if k.endswith(today)}
        for a in ranked:
            t = theses.get(f"{a['symbol']}:{today}")
            if t:
                a["ai"] = t
    st["theses"] = theses
    st["ranked"] = ranked
    if radar is not None:
        st["radar"] = radar
    if stats is not None:
        st["stats"] = stats
    st["regime"] = regime or st.get("regime", {})
    st["scan_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")
    if report_rows is not None:
        st["signals"] = report_rows
    _save(C.EXPORT_STATE_FILE, st)


def bot_key():
    """Raktas AI serveriui: išvestas iš Telegram rakto (serveris žino tik jo maišos kodą)."""
    tok = "".join((C.TELEGRAM_TOKEN or "").split())
    return hashlib.sha256(("investai-bot|" + tok).encode()).hexdigest() if tok else ""


def _ai_thesis(a):
    """Trumpa, sąžininga AI analizė lietuviškai iš boto duomenų (ne iš atminties).
    Per tavo InvestAI AI serverį (Cloudflare), arba per Anthropic, jei nustatytas ANTHROPIC_API_KEY."""
    import requests
    f = a.get("fund", {})
    facts = json.dumps({k: a.get(k) for k in ("symbol", "kind", "score", "price", "ret_1d", "stop", "target",
                                                "reasons", "warns", "rel_vol", "ret20", "rs20", "rsi")} | {"fund": f},
                       ensure_ascii=False, default=str)[:5000]
    prompt = ("Tu esi atsargus akcijų analitikas. Remdamasis TIK šiais duomenimis (nieko neišgalvok), parašyk lietuviškai: "
              "1) 2–3 sakinius, kodėl šis kandidatas gali kilti; 2) 2 sakinius, kas gali nepavykti; "
              "3) vieną sakinį: kam šis sandoris tinka (pvz. trumpalaikis, didelė rizika). Be įžangos, be pažadų. "
              "Atsakyk JSON: {\"kodel\": \"...\", \"rizika\": \"...\", \"kam\": \"...\"}\n\nDUOMENYS: " + facts)
    if not C.ANTHROPIC_API_KEY:
        try:
            facts_obj = json.loads(facts) if facts.endswith("}") else {"duomenys": facts}
            r = requests.post(C.AI_WORKER_URL + "/thesis", timeout=90, json={"facts": facts_obj},
                              headers={"X-Bot-Key": bot_key(), "Content-Type": "application/json"})
            if r.ok:
                return r.json()
            print("AI serveris:", r.status_code, r.text[:120])
        except Exception as e:
            print("AI serverio klaida:", e)
        return None
    try:
        r = requests.post("https://api.anthropic.com/v1/messages", timeout=60, headers={
            "x-api-key": C.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"},
            json={"model": C.AI_MODEL, "max_tokens": 500, "messages": [{"role": "user", "content": prompt}]})
        r.raise_for_status()
        txt = r.json()["content"][0]["text"]
        return json.loads(txt[txt.index("{"): txt.rindex("}") + 1])
    except Exception as e:
        print("AI analizės klaida:", e)
        return None


def ai_call(kind, facts, timeout=120):
    """Bendra AI užklausa per InvestAI serverį: kind = thesis | debate | briefing."""
    import requests
    if not C.AI_THESIS or not bot_key():
        return None
    try:
        r = requests.post(C.AI_WORKER_URL + "/thesis", timeout=timeout, json={"kind": kind, "facts": facts},
                          headers={"X-Bot-Key": bot_key(), "Content-Type": "application/json"})
        if r.ok:
            return r.json()
        print(f"AI ({kind}):", r.status_code, r.text[:120])
    except Exception as e:
        print(f"AI ({kind}) klaida:", e)
    return None


def load_radar():
    """Naujausias multibagger radaras (užšifruotas faile public/radar.enc.json) – iššifruoja boto slaptažodžiu."""
    import base64
    pw = "".join((C.SITE_PASSWORD or "").split())
    try:
        with open("public/radar.enc.json") as fh:
            enc = json.load(fh)
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
        b = base64.b64decode
        key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=b(enc["salt"]), iterations=enc["iter"]).derive(pw.encode())
        return json.loads(AESGCM(key).decrypt(b(enc["iv"]), b(enc["ct"]), None))
    except Exception:
        return None


def maybe_calibrate():
    """Kartą per 7 d. perskaičiuoja istorinę statistiką pagal balą (užtrunka kelias min.)."""
    st = _load(C.EXPORT_STATE_FILE, {})
    cal = st.get("calibration") or {}
    small = C.SCAN_SP500 and ((cal.get("stocks") or {}).get("symbols") or 0) < 200   # skaičiuota ant mažo sąrašo
    if cal.get("computed") and (dt.date.today() - dt.date.fromisoformat(cal["computed"])).days < 7 and not small:
        return False
    import calibrate
    print("Skaičiuojama istorinė statistika (kelios min.)…")
    st = _load(C.EXPORT_STATE_FILE, {})
    st["calibration"] = calibrate.run()
    _save(C.EXPORT_STATE_FILE, st)
    return True


def _catalysts(days=30):
    out, now = [], time.time()
    for t, items in K.load_all().items():
        for x in items:
            if now - x["t"] < days * 86400:
                out.append(dict(ticker=t, kind=x["kind"], label=x["label"], dir=x["dir"],
                                value=x.get("value"), owner=x.get("owner"), routine=x.get("routine", False),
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
                   calibration=st.get("calibration"), radar=st.get("radar", []), stats=st.get("stats", {}),
                   briefing=st.get("briefing"),
                   risk=dict(stop_atr=C.STOP_ATR, target_atr=C.TARGET_ATR, max_days=C.MAX_HOLD_DAYS, risk_pct=C.RISK_PCT),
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


def needs_rescan():
    """Po atnaujinimo: jei reitinge dar nėra naujų laukų (grafiko istorijos), skenuoti iš karto."""
    st = _load(C.EXPORT_STATE_FILE, {})
    r = st.get("ranked") or []
    return bool(r) and (not any("hist" in a for a in r) or not st.get("radar"))


def save_briefing(b):
    st = _load(C.EXPORT_STATE_FILE, {})
    st["briefing"] = b
    _save(C.EXPORT_STATE_FILE, st)
