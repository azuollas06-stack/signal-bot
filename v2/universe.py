"""Istorinė (point-in-time) įmonių visata iš SEC Submissions.

Kiekvienai CIK nustatoma:
  - listingo nacionalinėje biržoje intervalai (pagal 8-A12B registraciją, 25 / 25-NSE išbraukimą, 15-12B išregistravimą);
  - išėjimo tipas: bankrotas (8-K 1.03), įsigijimas (8-K 5.01, DEFM14A, SC TO-T, SC 14D9), privati (SC 13E3),
    kitas išbraukimas, nežinoma; dabartinė būsena; SIC sektorius.

SVARBU (apribojimai, žr. ataskaitą):
  - SEC neturi istorinės biržos pavadinimo, todėl visata = „JAV nacionalinė birža“ (Nasdaq, NYSE, NYSE American ir kt.).
  - Įmonėms, listinguotoms iki elektroninio EDGAR (be 8-A12B), pradžia laikoma pirmoji EDGAR ataskaita (pažymima „inferred“).
  - Kai išbraukimo dokumento nėra, pabaiga = paskutinė periodinė ataskaita + 120 d. (pažymima „approx“).
  - Nustojusi teikti ataskaitas įmonė NĖRA laikoma bankrutavusia – tik su 8-K 1.03 įrodymu.
"""
import datetime as dt
import zipfile

PERIODIC = {"10-K", "10-Q", "10-K/A", "10-Q/A", "10-KT", "10-QT", "10-K405", "10-KSB", "10-QSB", "10-KSB/A", "10-QSB/A"}
END_FORMS = {"25-NSE", "25", "15-12B"}
DEREG = {"15-12B", "15-12G", "15-15D"}
MERGER = {"DEFM14A", "DEFM14C", "PREM14A", "PREM14C", "SC TO-T", "SC 14D9", "SC TO-T/A", "SC 14D9/A", "DEFM14A/A"}
GOPRIV = {"SC 13E3", "SC 13E3/A"}
EXIT_TYPES = ("bankrupt", "acquired", "went_private", "delisted_other", "unknown")


def _d(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except Exception:
        return None


def _filings(main, extras):
    """[(data, forma, items)] iš pagrindinio JSON ir papildomų puslapių."""
    out = []
    blocks = [(main.get("filings") or {}).get("recent") or {}] + list(extras)
    for b in blocks:
        forms, dates, items = b.get("form") or [], b.get("filingDate") or [], b.get("items") or []
        for i, f in enumerate(forms):
            d = _d(dates[i]) if i < len(dates) else None
            if d:
                out.append((d, f, items[i] if i < len(items) else ""))
    out.sort()
    return out


def classify_all(zip_path, ciks, today, national, log=print):
    """{cik: info} – submissions skaitomi ir klasifikuojami po vieną (kad neužpildytų atminties)."""
    import orjson
    want = {f"CIK{c:010d}" for c in ciks}
    res = {}
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        extras = {}
        for n in names:
            if "-submissions-" in n and n[:13] in want:
                extras.setdefault(n[:13], []).append(n)
        mains = [n for n in names if n.endswith(".json") and "-submissions-" not in n and n[:13] in want]
        for k, n in enumerate(mains):
            try:
                m = orjson.loads(z.read(n))
                ex = [orjson.loads(z.read(e)) for e in sorted(extras.get(n[:13], []))]
                res[int(n[3:13])] = classify(m, ex, today, national)
            except Exception:
                continue
            if k % 5000 == 0:
                log(f"  submissions: {k}/{len(mains)}")
    return res


def classify(main, extras, today, national):
    """Vienos įmonės istorija: listingo intervalai, išėjimo tipai, dabartinė būsena."""
    fl = _filings(main, extras)
    tickers = main.get("tickers") or []
    exch = main.get("exchanges") or []
    listed_now = any(e in national for e in exch if e)
    first_filing = fl[0][0] if fl else None
    periodic = [d for d, f, _ in fl if f in PERIODIC]
    first_periodic, last_periodic = (periodic[0], periodic[-1]) if periodic else (None, None)
    last_filing = fl[-1][0] if fl else None
    a12b = sorted({d for d, f, _ in fl if f == "8-A12B"})
    a12g = sorted({d for d, f, _ in fl if f == "8-A12G"})
    ends = sorted({d for d, f, _ in fl if f in END_FORMS})
    bk = sorted({d for d, f, it in fl if f.startswith("8-K") and "1.03" in str(it)})
    coc = sorted({d for d, f, it in fl if f.startswith("8-K") and "5.01" in str(it)})
    mrg = sorted({d for d, f, _ in fl if f in MERGER})
    gp = sorted({d for d, f, _ in fl if f in GOPRIV})
    dereg = sorted({d for d, f, _ in fl if f in DEREG})
    info = {"name": main.get("name"), "sic": main.get("sic") or None, "sic_desc": main.get("sicDescription") or None,
            "entity_type": main.get("entityType"), "tickers": tickers, "exchanges": exch, "listed_now": listed_now,
            "former_names": len(main.get("formerNames") or []), "first_filing": first_filing, "first_periodic": first_periodic,
            "last_periodic": last_periodic, "last_filing": last_filing, "n_filings": len(fl),
            "events": {"8-A12B": len(a12b), "8-A12G": len(a12g), "25/15-12B": len(ends), "bankruptcy_8K": len(bk),
                       "change_of_control_8K": len(coc), "merger_docs": len(mrg), "going_private": len(gp), "deregistration": len(dereg)}}
    has12b = bool(a12b or ends or listed_now)
    intervals = []
    if has12b and first_filing:
        if not a12b:
            start0, conf = first_filing, "inferred"
        elif a12g and a12g[0] < a12b[0]:
            start0, conf = a12b[0], "8-A12B"                                   # perėjimas iš OTC į biržą
        elif first_periodic and (a12b[0] - first_periodic).days > 365:
            start0, conf = first_filing, "inferred"                           # listinguota iki el. EDGAR; vėlesnė 8-A12B – kitam vertybiniam popieriui
        else:
            start0, conf = a12b[0], "8-A12B"
        starts = [start0] + [s for s in a12b if s > start0 + dt.timedelta(days=30)]
        cur = starts[0]
        while cur is not None:
            nxt = next((s for s in starts if s > cur), None)
            between = [e for e in ends if e > cur and (nxt is None or e < nxt)]
            if nxt is not None:
                if between:
                    intervals.append([cur, max(between), conf, "document"])
                    cur, conf = nxt, "8-A12B"
                else:
                    starts = [s for s in starts if s != nxt]                   # nėra pabaigos tarp – tas pats listingas
                continue
            if listed_now:
                intervals.append([cur, None, conf, "open"])
            elif between:
                intervals.append([cur, max(between), conf, "document"])
            else:
                end = (last_periodic or last_filing) + dt.timedelta(days=120)
                intervals.append([cur, end, conf, "approx"])
            cur = None
    # Išėjimo tipas kiekvienam uždarytam intervalui
    for iv in intervals:
        end = iv[1]
        if end is None:
            iv.append(None)
            continue
        lo, hi = end - dt.timedelta(days=540), end + dt.timedelta(days=180)
        inw = lambda arr: any(lo <= x <= hi for x in arr)
        if inw(bk):
            et = "bankrupt"
        elif inw(gp):
            et = "went_private"
        elif inw(coc) or inw(mrg):
            et = "acquired"
        elif iv[3] == "document":
            et = "delisted_other"
        else:
            et = "unknown"
        iv.append(et)
    info["intervals"] = [{"start": a.isoformat(), "end": b.isoformat() if b else None, "start_conf": c, "end_conf": e, "exit": x}
                         for a, b, c, e, x in intervals]
    if listed_now:
        status = "active_listed"
    elif last_filing and (today - last_filing).days <= 540:
        status = "active_unlisted"
    elif intervals:
        status = intervals[-1][4] or "unknown"
    else:
        status = "unknown"
    info["status"] = status
    info["ever_listed"] = bool(intervals)
    return info


def listing_at(info, t):
    """(ar listinguota data t, intervalas) – t yra dt.date."""
    for iv in info.get("intervals") or []:
        s = _d(iv["start"])
        e = _d(iv["end"]) if iv["end"] else None
        if s <= t and (e is None or t < e):
            return True, iv
    return False, None


def exit_within(iv, t, months=36):
    """Ar intervalas baigiasi (t, t+months] ir kokiu tipu."""
    if not iv or not iv.get("end"):
        return False, None
    e = _d(iv["end"])
    try:
        lim = dt.date(t.year + months // 12, t.month, t.day) if months % 12 == 0 else t + dt.timedelta(days=int(months * 30.44))
    except ValueError:                                   # vasario 29 d.
        lim = dt.date(t.year + months // 12, t.month, 28)
    return (t < e <= lim), iv.get("exit")
