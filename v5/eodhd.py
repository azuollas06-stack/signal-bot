"""EODHD integracija: aprėpties auditas PRIEŠ atsisiuntimą, susiejimas pagal CIK, saugus atsisiuntimas.

Tvarka (patvirtinta savininko):
  1. Simbolių sąrašai (aktyvūs + išbraukti, tik paprastosios akcijos) ir ID mapping (CIK ↔ simbolis) – pigu (dešimtys užklausų).
  2. Susiejimas pagal CIK. Patvirtinta = vienintelis CIK atitikmuo tarp paprastųjų akcijų. Keli – „dviprasmiška“ (nepatvirtinta).
     Be CIK – tik pavadinimo atitikmuo („tikėtina“) – NESKAIČIUOJAMA į patvirtintą aprėptį.
  3. Kainų prieinamumo patikra kiekvienam patvirtintam (1 mėnesinė užklausa): ar yra kaina kiekvienų tinkamų metų pabaigoje
     ir ar istorija tęsiasi iki SEC išbraukimo datos.
  4. Sprendimas: ≥ 90 % – tęsti; 80–90 % – atskira analizė; < 80 % – sustoti.
  5. Pilnas atsisiuntimas (dienos kainos, splitai, dividendai) – TIK jei sprendimas „tęsti“ IR EODHD_DOWNLOAD=1 IR yra DATA_KEY.
     Duomenys licencijuoti (asmeniniam naudojimui) ir repozitorija vieša – todėl saugomi TIK užšifruoti (AES-256-GCM).
Raktas niekada neįrašomas į log'us ar manifestus (store.redact).
"""
import datetime as dt
import io
import json
import re
import tarfile
import time

import numpy as np
import pandas as pd
import requests

from . import store as ST

BASE = "https://eodhd.com/api"
THRESH_CONTINUE, THRESH_ANALYSIS = 0.90, 0.80
_SUFFIX = re.compile(r"\.US$", re.I)
_CORP = re.compile(r"\b(incorporated|inc|corporation|corp|company|co|ltd|limited|plc|holdings?|group|lp|llc|sa|nv|ag|the)\b\.?", re.I)


class Client:
    def __init__(self, token, max_calls=20000, pause=0.05, session=None):
        if not token:
            raise ValueError("nėra EODHD_API_KEY")
        self.token, self.max_calls, self.pause = token, max_calls, pause
        self.calls, self.errors = 0, []
        self.s = session or requests.Session()

    def get(self, path, params=None, raw=False):
        if self.calls >= self.max_calls:
            raise RuntimeError(f"pasiektas užklausų limitas ({self.max_calls})")
        p = {"api_token": self.token, "fmt": "json", **(params or {})}
        for attempt in range(4):
            self.calls += 1
            try:
                r = self.s.get(f"{BASE}/{path}", params=p, timeout=120)
            except requests.RequestException as e:
                self.errors.append({"path": path, "error": type(e).__name__})
                time.sleep(2 * (attempt + 1))
                continue
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(5 * (attempt + 1))
                continue
            if r.status_code != 200:
                self.errors.append({"path": path, "status": r.status_code})
                return None
            time.sleep(self.pause)
            return r.content if raw else r.json()
        self.errors.append({"path": path, "status": "retries_exhausted"})
        return None


def norm_symbol(s):
    return _SUFFIX.sub("", str(s or "").strip()).upper()


def norm_name(s):
    s = re.sub(r"[^a-z0-9 ]", " ", _CORP.sub(" ", str(s or "").lower()))
    return " ".join(s.split())


def symbol_lists(c):
    """(aktyvūs, išbraukti) – tik paprastosios akcijos, JAV."""
    out = []
    for d in (0, 1):
        j = c.get("exchange-symbol-list/US", {"delisted": d, "type": "common_stock"}) or []
        df = pd.DataFrame(j)
        if len(df):
            df["delisted"] = bool(d)
            df["sym"] = df.Code.map(norm_symbol)
        out.append(df)
    return out[0], out[1]


def id_mapping(c, page=1000, max_pages=400):
    rows, off = [], 0
    for _ in range(max_pages):
        j = c.get("id-mapping", {"filter[ex]": "US", "page[limit]": page, "page[offset]": off})
        if not j:
            break
        data = j.get("data") or []
        rows.extend(data)
        total = (j.get("meta") or {}).get("total")
        off += page
        if not data or (total is not None and off >= total) or not (j.get("links") or {}).get("next"):
            break
    df = pd.DataFrame(rows)
    if len(df):
        df["sym"] = df.symbol.map(norm_symbol)
        df["cik_i"] = pd.to_numeric(df.get("cik"), errors="coerce")
    return df


def needed_table(eligible, uni, listing_at):
    """eligible: DataFrame(cik, year). Kiekvienai įmonei: tinkami metai, ar išbraukta, išėjimo data ir tipas (SEC)."""
    rows = []
    for cik, g in eligible.groupby("cik"):
        info = uni.get(int(cik)) or {}
        yrs = sorted(int(y) for y in g.year)
        ok, iv = listing_at(info, dt.date(yrs[-1], 12, 31))
        end = (iv or {}).get("end")
        rows.append({"cik": int(cik), "name": info.get("name"), "years": yrs, "first_year": yrs[0], "last_year": yrs[-1],
                     "exited": bool(end), "exit_date": end, "exit_type": (iv or {}).get("exit"), "sec_tickers": ",".join(info.get("tickers") or [])})
    return pd.DataFrame(rows)


def match(needed, idmap, active, delisted):
    """Susiejimas. Grąžina needed + status, symbol, candidates."""
    common = pd.concat([active, delisted], ignore_index=True) if len(active) or len(delisted) else pd.DataFrame(columns=["sym", "Name", "delisted"])
    common_syms = set(common.sym) if len(common) else set()
    by_cik = {}
    if len(idmap):
        for cik, g in idmap.dropna(subset=["cik_i"]).groupby("cik_i"):
            by_cik[int(cik)] = sorted({s for s in g.sym if s in common_syms})
    names = {}
    if len(delisted):
        for s, n in zip(delisted.sym, delisted.Name):
            names.setdefault(norm_name(n), set()).add(s)
    st, sym, cand = [], [], []
    for _, r in needed.iterrows():
        c = by_cik.get(int(r.cik), [])
        if len(c) == 1:
            st.append("confirmed_cik"); sym.append(c[0]); cand.append(c)
        elif len(c) > 1:
            st.append("ambiguous_cik"); sym.append(None); cand.append(c)
        else:
            nm = names.get(norm_name(r["name"]), set())
            if len(nm) == 1:
                st.append("probable_name"); sym.append(next(iter(nm))); cand.append(sorted(nm))
            else:
                st.append("ambiguous_name" if nm else "not_found"); sym.append(None); cand.append(sorted(nm))
    out = needed.copy()
    out["status"], out["symbol"], out["candidates"] = st, sym, cand
    return out


def price_coverage(bars, years, exit_date=None, tol_days=40, exit_tol_days=62):
    """bars: [{'date': 'YYYY-MM-DD', ...}] mėnesiniai. Ar yra kaina kiekvienų metų pabaigoje ir iki išbraukimo."""
    if not bars:
        return {"ok": False, "reason": "nėra kainų", "years_covered": 0, "years_needed": len(years)}
    d = pd.to_datetime(pd.Series([b.get("date") for b in bars]), errors="coerce").dropna().sort_values()
    cov = 0
    for y in years:
        t = pd.Timestamp(dt.date(y, 12, 31))
        cov += int(((d <= t) & (d > t - pd.Timedelta(days=tol_days))).any())
    reach = True
    if exit_date:
        reach = bool(d.max() >= pd.Timestamp(exit_date) - pd.Timedelta(days=exit_tol_days))
    ok = cov == len(years) and reach
    reason = None if ok else ("trūksta metų pabaigos kainų" if cov < len(years) else "istorija baigiasi gerokai prieš SEC išbraukimą")
    return {"ok": ok, "reason": reason, "years_covered": cov, "years_needed": len(years), "first": str(d.min().date()), "last": str(d.max().date()),
            "reaches_exit": reach}


def check_prices(c, matched, statuses=("confirmed_cik",), log=print):
    """Grąžina (rezultatai, {simbolis: mėnesiniai barai}). Barai – licencijuoti: saugomi tik užšifruoti (žr. run_stage1)."""
    res, raw = [], {}
    todo = matched[matched.status.isin(statuses)]
    for k, (_, r) in enumerate(todo.iterrows()):
        bars = c.get(f"eod/{r.symbol}.US", {"period": "m", "from": f"{r.first_year - 1}-11-01"}) or []
        raw[r.symbol] = bars
        res.append({"cik": int(r.cik), **price_coverage(bars, r.years, r.exit_date if r.exited else None)})
        if k % 250 == 0:
            log(f"  EODHD kainų patikra: {k}/{len(todo)}")
    return pd.DataFrame(res), raw


def stitch(cand_bars, years, exit_date, today=None):
    """Taisyklė v5/eodhd_stitch_rule.json. cand_bars: {simbolis: mėnesiniai barai}.
    Grąžina {'ok', 'reason', 'chain': [(simbolis, pirma, paskutinė)], 'bars': sujungti barai}."""
    lo = pd.Timestamp(dt.date(min(years) - 1, 12, 1))
    hi = pd.Timestamp(exit_date) + pd.Timedelta(days=62) if exit_date else pd.Timestamp(today or dt.date.today())
    segs = []
    for sym, bars in cand_bars.items():
        if not bars:
            continue
        d = pd.DataFrame(bars)
        d["date"] = pd.to_datetime(d.get("date"), errors="coerce")
        d = d.dropna(subset=["date"]).sort_values("date")
        w = d[(d.date >= lo) & (d.date <= hi)]
        if len(w):
            segs.append((sym, d))
    if not segs:
        return {"ok": False, "reason": "lange nėra kainų", "chain": []}
    segs.sort(key=lambda x: (x[1].date.min(), x[0]))
    for (s1, a), (s2, b) in zip(segs, segs[1:]):
        overlap = (a.date.max() - b.date.min()).days
        gap = (b.date.min() - a.date.max()).days
        if overlap > 31:
            return {"ok": False, "reason": f"persidengia {s1}/{s2}", "chain": []}
        if gap > 62:
            return {"ok": False, "reason": f"tarpas {s1}→{s2} {gap} d.", "chain": []}
        p1, p2 = float(a.close.iloc[-1]), float(b.close.iloc[0])
        if not (p1 > 0 and 0.5 <= p2 / p1 <= 2.0):
            return {"ok": False, "reason": f"kainos šuolis {s1}→{s2}", "chain": []}
    parts, prev_end = [], None
    for sym, d in segs:
        if prev_end is not None:
            d = d[d.date > prev_end]
        parts.append(d.assign(symbol=sym))
        prev_end = d.date.max() if len(d) else prev_end
    allb = pd.concat(parts)
    bars = [{"date": str(x.date()), "close": c, "adjusted_close": a, "symbol": sy}
            for x, c, a, sy in zip(allb.date, allb.close, allb.get("adjusted_close", allb.close), allb.symbol)]
    pc = price_coverage(bars, years, exit_date)
    chain = [(sym, str(d.date.min().date()), str(d.date.max().date())) for sym, d in segs]
    return {"ok": pc["ok"], "reason": pc["reason"], "chain": chain, "bars": bars, "coverage": pc}


def resolve_ambiguous(c, matched, log=print):
    """Dviprasmiški CIK: atsisiunčiami visų kandidatų mėnesiniai barai, taikoma stitch(). Grąžina (rezultatai, barai)."""
    res, raw = [], {}
    amb = matched[matched.status == "ambiguous_cik"]
    for k, (_, r) in enumerate(amb.iterrows()):
        cb = {}
        for s in r.candidates:
            if s not in raw:
                raw[s] = c.get(f"eod/{s}.US", {"period": "m", "from": f"{r.first_year - 1}-11-01"}) or []
            cb[s] = raw[s]
        st = stitch(cb, r.years, r.exit_date if r.exited else None)
        res.append({"cik": int(r.cik), "stitch_ok": bool(st["ok"]), "stitch_reason": st["reason"],
                    "chain": ";".join(f"{a}:{b}..{e}" for a, b, e in st["chain"])})
        if k % 250 == 0:
            log(f"  EODHD dviprasmiški: {k}/{len(amb)}")
    return pd.DataFrame(res, columns=["cik", "stitch_ok", "stitch_reason", "chain"]), raw


def apply_stitch(matched, pc, st):
    """Sujungtiems CIK: status → confirmed_cik_stitched, ok iš stitch. Grąžina (matched, pc)."""
    m, p = matched.copy(), pc.copy()
    if not len(st):
        return m, p
    good = st[st.stitch_ok]
    idx = m.cik.isin(good.cik)
    m.loc[idx, "status"] = "confirmed_cik_stitched"
    m.loc[idx, "symbol"] = m.loc[idx, "cik"].map(dict(zip(good.cik, good.chain)))
    add = pd.DataFrame({"cik": good.cik, "ok": True, "reason": None})
    p = pd.concat([p[~p.cik.isin(good.cik)], add], ignore_index=True)
    return m, p


def decision(coverage):
    if coverage is None:
        return "nevertinta"
    if coverage >= THRESH_CONTINUE:
        return "tęsti"
    if coverage >= THRESH_ANALYSIS:
        return "atskira analizė"
    return "sustoti"


def summarize(matched, pc, scope_label):
    m = matched.merge(pc, on="cik", how="left") if len(pc) else matched.assign(ok=np.nan)
    n = len(m)
    CONF = ("confirmed_cik", "confirmed_cik_stitched")
    conf = m[m.status.isin(CONF) & (m.ok == True)]  # noqa: E712
    cov = len(conf) / n if n else None
    yrs_total = int(m.years.map(len).sum()) if n else 0
    yrs_conf = int(conf.years.map(len).sum()) if len(conf) else 0
    return {"scope": scope_label, "companies": n, "status_counts": m.status.value_counts().to_dict(),
            "confirmed_with_prices": int(len(conf)), "coverage": round(cov, 4) if cov is not None else None,
            "company_year_coverage": round(yrs_conf / yrs_total, 4) if yrs_total else None,
            "price_fail_reasons": m[(m.status == "confirmed_cik") & (m.ok == False)].reason.value_counts().to_dict() if "reason" in m else {},  # noqa: E712
            "by_exit_type": {str(k): {"n": int(len(g)), "confirmed_with_prices": int((g.status.isin(CONF) & (g.ok == True)).sum())}  # noqa: E712
                             for k, g in m.groupby(m.exit_type.fillna("none"))},
            "decision": decision(cov)}


def sample_corporate_actions(c, symbols, n=30, seed=42):
    """Splitų ir dividendų endpoint'ų prieinamumas išbrauktiems simboliams (imtis)."""
    rng = np.random.default_rng(seed)
    pick = list(rng.choice(symbols, size=min(n, len(symbols)), replace=False)) if len(symbols) else []
    out = {"sampled": len(pick), "splits_ok": 0, "div_ok": 0, "with_splits": 0, "with_div": 0}
    for s in pick:
        sp = c.get(f"splits/{s}.US", {"from": "2000-01-01"})
        dv = c.get(f"div/{s}.US", {"from": "2000-01-01"})
        out["splits_ok"] += int(sp is not None)
        out["div_ok"] += int(dv is not None)
        out["with_splits"] += int(bool(sp))
        out["with_div"] += int(bool(dv))
    return out


def full_download(c, symbols, key_text, start="2008-01-01", part_size=500, log=print):
    """Dienos kainos (CSV) + splitai + dividendai. Dalimis po part_size simbolių, kad tilptų atmintyje.
    Generatorius: (dalies nr., užšifruotas blob, vidinis manifestas)."""
    if not key_text:
        raise RuntimeError("nėra DATA_KEY – licencijuotų duomenų nešifruotų nesaugome")
    for part, i in enumerate(range(0, len(symbols), part_size)):
        buf, inner = io.BytesIO(), {}
        with tarfile.open(fileobj=buf, mode="w:gz") as tar:
            for s in symbols[i:i + part_size]:
                for kind, path, params in (("eod", f"eod/{s}.US", {"from": start, "fmt": "csv"}), ("splits", f"splits/{s}.US", {"from": start}),
                                           ("div", f"div/{s}.US", {"from": start})):
                    b = c.get(path, params, raw=True)
                    if b is None:
                        continue
                    name = f"{kind}/{s}.{'csv' if kind == 'eod' else 'json'}"
                    ti = tarfile.TarInfo(name)
                    ti.size, ti.mtime = len(b), 0
                    tar.addfile(ti, io.BytesIO(b))
                    inner[name] = ST.sha256_bytes(b)
        plain = buf.getvalue()
        log(f"  EODHD dalis {part}: {min(i + part_size, len(symbols))}/{len(symbols)} simbolių, užklausų {c.calls}")
        yield part, ST.encrypt_bytes(plain, key_text), {"files": len(inner), "plain_sha256": ST.sha256_bytes(plain), "file_sha256": inner,
                                                        "symbols": symbols[i:i + part_size], "start": start}
