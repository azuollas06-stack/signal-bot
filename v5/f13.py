"""SEC Form 13F – institucinių turėtojų skaičius (R1, sprendimas D3). EKSPERIMENTINIS „dėmesio“ proxy.

SVARBU: institucinių turėtojų skaičius NĖRA analitikų aprėptis ir nėra įrodytas grąžos prognozuotojas. Tik aprašomasis rodiklis;
Hidden Gems atrankoje nenaudojamas, kol nepatvirtintas nepriklausomai.

PIT taisyklė datai t:
  1. ataskaitinis ketvirtis q* – vėliausia ketvirčio pabaiga, kuriai q* + 45 d. ≤ t (ne mažiau 45 d. vėlavimas);
  2. naudojamos tik ataskaitos (13F-HR, 13F-HR/A) už q*, kurių FILING_DATE ≤ t;
  3. vienam valdytojui (filer CIK): bazė – vėliausia pateikta originali ataskaita (dublikatai → vėliausia, tie – pagal accession);
     RESTATEMENT pataisa, pateikta ≤ t, pakeičia bazę; NEW HOLDINGS pataisa, pateikta ≤ t ir po bazės, prideda pozicijas;
     pataisa nežinomo tipo – neįtraukiama (skaičiuojama diagnostikoje);
  4. turėtojas – valdytojas, kurio galutinėse pozicijose yra emitento CUSIP (6 ženklai) su > 0 akcijų (SH, ne opcionai).
Trūkumai: emitentas nesusietas su CIK → None (trūksta), ne 0. Susietas, bet niekas neturi → 0. t < 2013-09-30 → None.
VALUE iki 2023-01-03 – tūkstančiais USD, vėliau – USD (konvertuojama pagal pateikimo datą).
"""
import csv
import datetime as dt
import io
import os
import re
import zipfile
from collections import Counter, defaultdict

import pandas as pd

LIST_URL = "https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets"
DELAY_DAYS = 45
FIRST_RELIABLE_T = dt.date(2013, 9, 30)          # pirmas q* (2013-06-30), kurio pateikimai visi XML duomenų rinkiniuose
VALUE_DOLLARS_FROM = dt.date(2023, 1, 3)
NON_EQUITY = re.compile(r"\b(?:PFD|PREF|PREFERRED|NOTE|NOTES|BOND|DEBT|DEB|WARRANT|WARRANTS|WTS?|RIGHTS?|RTS|UNITS?|CONV|SR|SUB)\b", re.I)
MON = {m: i for i, m in enumerate(("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"), 1)}


def parse_date(s):
    """„31-MAR-2014“ → date; kiti formatai (ISO) taip pat."""
    s = str(s or "").strip()
    m = re.match(r"^(\d{1,2})-([A-Za-z]{3})-(\d{4})$", s)
    if m:
        return dt.date(int(m.group(3)), MON[m.group(2).upper()], int(m.group(1)))
    try:
        return dt.date.fromisoformat(s[:10])
    except ValueError:
        return None


def quarter_ends(a, b):
    out, y = [], a.year
    while True:
        for m, d in ((3, 31), (6, 30), (9, 30), (12, 31)):
            q = dt.date(y, m, d)
            if q > b:
                return out
            if q >= a:
                out.append(q)
        y += 1


def ref_quarter(t, delay=DELAY_DAYS):
    """Vėliausia ketvirčio pabaiga q, kuriai q + delay ≤ t."""
    qs = [q for q in quarter_ends(dt.date(t.year - 1, 1, 1), t) if q + dt.timedelta(days=delay) <= t]
    return max(qs) if qs else None


def discover(client):
    html = client.get(LIST_URL, cache=False).decode("utf-8", "ignore")
    urls = sorted(set(re.findall(r'href="([^"]*_form13f\.zip)"', html)))
    return [u if u.startswith("http") else "https://www.sec.gov" + u for u in urls]


def _member(z, stem):
    names = [n for n in z.namelist() if n.upper().rsplit("/", 1)[-1].startswith(stem) and n.lower().endswith(".tsv")]
    return names[0] if names else None


def _read(z, stem, usecols, chunksize=None):
    n = _member(z, stem)
    if not n:
        return None
    return pd.read_csv(io.TextIOWrapper(z.open(n), encoding="utf-8", errors="replace"), sep="\t", dtype=str, usecols=lambda c: c in usecols,
                       quoting=csv.QUOTE_NONE, on_bad_lines="skip", chunksize=chunksize, keep_default_na=False)


def amend_kind(is_amend, amend_type):
    if str(is_amend).strip().upper() not in ("Y", "TRUE", "1"):
        return "original"
    a = str(amend_type or "").upper()
    if "RESTATE" in a:
        return "restatement"
    if "NEW" in a:
        return "new_holdings"
    return "unknown"


def process_zip(path, tag):
    """→ (pateikimai, pozicijos (accession, cusip6, akcijos, vertė USD), emitentų pavadinimai). Tik ketvirčių 13F-HR / 13F-HR/A."""
    with zipfile.ZipFile(path) as z:
        sub = _read(z, "SUBMISSION", {"ACCESSION_NUMBER", "FILING_DATE", "SUBMISSIONTYPE", "CIK", "PERIODOFREPORT"})
        cov = _read(z, "COVERPAGE", {"ACCESSION_NUMBER", "ISAMENDMENT", "AMENDMENTTYPE", "REPORTTYPE"})
        sub = sub.merge(cov, on="ACCESSION_NUMBER", how="left") if cov is not None else sub.assign(ISAMENDMENT="", AMENDMENTTYPE="", REPORTTYPE="")
        sub["filed"] = sub.FILING_DATE.map(parse_date)
        sub["period"] = sub.PERIODOFREPORT.map(parse_date)
        sub["kind"] = [amend_kind(a, b) for a, b in zip(sub.ISAMENDMENT, sub.AMENDMENTTYPE)]
        sub = sub[sub.SUBMISSIONTYPE.str.upper().isin(["13F-HR", "13F-HR/A"]) & sub.filed.notna() & sub.period.notna()].copy()
        sub = sub[[q in set(quarter_ends(q.replace(month=1, day=1), q)) for q in sub.period]]
        sub = pd.DataFrame({"accession": sub.ACCESSION_NUMBER, "filer_cik": pd.to_numeric(sub.CIK, errors="coerce").astype("Int64"),
                            "filed": sub.filed.astype(str), "period": sub.period.astype(str), "kind": sub.kind,
                            "report_type": sub.REPORTTYPE.fillna(""), "zip": tag})
        keep = set(sub.accession)
        old_units = {a for a, f in zip(sub.accession, sub.filed) if f < VALUE_DOLLARS_FROM.isoformat()}
        parts, nparts, dropped_issue = [], [], [0]
        for ch in _read(z, "INFOTABLE", {"ACCESSION_NUMBER", "NAMEOFISSUER", "TITLEOFCLASS", "CUSIP", "VALUE", "SSHPRNAMT", "SSHPRNAMTTYPE",
                                         "PUTCALL"}, chunksize=500_000):
            ch = ch[ch.ACCESSION_NUMBER.isin(keep)]
            ch = ch[(ch.PUTCALL.str.strip() == "") & (ch.SSHPRNAMTTYPE.str.upper().str.strip() == "SH")]
            ch = ch[~ch.TITLEOFCLASS.str.contains(NON_EQUITY, na=False)]
            cus = ch.CUSIP.str.upper().str.strip()
            # 4.4: CUSIP 7–8 simboliai – emisijos kodas; raidės = skolos / kiti ne nuosavybės vertybiniai popieriai (konvertuojamos
            # obligacijos su tuo pačiu emitento CUSIP6 – pvz., „DBCV“, „SDCV“ pavadinimai, kurių NON_EQUITY nepagauna)
            iss = cus.str[6:8]
            debt = (cus.str.len() >= 8) & ~iss.str.fullmatch(r"\d\d", na=False)
            dropped_issue[0] += int((debt & (cus.str.len() >= 6)).sum())
            ch, cus = ch[~debt], cus[~debt]
            ch = ch[cus.str.len() >= 6].assign(cusip6=cus.str[:6])
            ch = ch.assign(shares=pd.to_numeric(ch.SSHPRNAMT, errors="coerce").fillna(0),
                           value_usd=pd.to_numeric(ch.VALUE, errors="coerce").fillna(0) * ch.ACCESSION_NUMBER.isin(old_units).map({True: 1000.0, False: 1.0}))
            parts.append(ch.groupby(["ACCESSION_NUMBER", "cusip6"], as_index=False)[["shares", "value_usd"]].sum())
            nparts.append(ch.assign(name=ch.NAMEOFISSUER.str.upper().str.strip()).groupby(["cusip6", "name"]).size().rename("count").reset_index())
    hold = (pd.concat(parts).groupby(["ACCESSION_NUMBER", "cusip6"], as_index=False)[["shares", "value_usd"]].sum()
            .rename(columns={"ACCESSION_NUMBER": "accession"}) if parts else pd.DataFrame(columns=["accession", "cusip6", "shares", "value_usd"]))
    nm = pd.concat(nparts).groupby(["cusip6", "name"], as_index=False)["count"].sum() if nparts else pd.DataFrame(columns=["cusip6", "name", "count"])
    hold.attrs["dropped_non_equity_issue_code"] = dropped_issue[0]
    return sub, hold, nm


def effective(sub_t, t):
    """Galutinės ataskaitos kiekvienam valdytojui datai t: {filer: [accessions]} + diagnostika. sub_t – jau tik q* ir filed ≤ t."""
    eff, diag = {}, Counter()
    for filer, g in sub_t.groupby("filer_cik"):
        g = g.sort_values(["filed", "accession"])
        orig, rest = g[g.kind == "original"], g[g.kind == "restatement"]
        diag["unknown_amendments"] += int((g.kind == "unknown").sum())
        if len(orig) > 1:
            diag["duplicate_originals"] += len(orig) - 1
        base = rest.iloc[-1] if len(rest) else (orig.iloc[-1] if len(orig) else None)
        if base is None:
            diag["only_new_holdings_or_unknown"] += 1
            continue
        if len(rest):
            diag["restatements_applied"] += 1
        adds = g[(g.kind == "new_holdings") & (g.filed >= base.filed)]
        diag["new_holdings_applied"] += len(adds)
        eff[filer] = [base.accession] + list(adds.accession)
    return eff, diag


def holders_at(subs, load_holdings, t, delay=DELAY_DAYS):
    """Turėtojų skaičius kiekvienam CUSIP6 datai t. load_holdings(accessions) → DataFrame(accession, cusip6, shares, value_usd)."""
    q = ref_quarter(t, delay)
    if q is None or t < FIRST_RELIABLE_T:
        return None, {"t": t.isoformat(), "status": "no_data"}
    per = subs[subs.period == q.isoformat()]
    late = int((per.filed > t.isoformat()).sum())
    sub_t = per[per.filed <= t.isoformat()]
    eff, diag = effective(sub_t, t)
    acc = [a for v in eff.values() for a in v]
    owner = {a: f for f, v in eff.items() for a in v}
    h = load_holdings(acc)
    h = h[h.accession.isin(set(acc)) & (h.shares > 0)].assign(filer=lambda d: d.accession.map(owner))
    g = h.groupby("cusip6").agg(holders=("filer", "nunique"), shares=("shares", "sum"), value_usd=("value_usd", "sum")).reset_index()
    info = {"t": t.isoformat(), "ref_quarter": q.isoformat(), "filers": len(eff), "filings_used": len(acc), "late_filings_excluded": late,
            **{k: int(v) for k, v in diag.items()}, "status": "ok"}
    return g.assign(t=t.isoformat(), ref_quarter=q.isoformat()), info


# ------------------------------------------------------------------ CUSIP6 ↔ CIK (pagal pavadinimą)
ABBR = {"CORPORATION": "CORP", "INCORPORATED": "INC", "COMPANY": "CO", "LIMITED": "LTD", "HOLDINGS": "HLDGS", "HOLDING": "HLDG",
        "INTERNATIONAL": "INTL", "MANUFACTURING": "MFG", "SYSTEMS": "SYS", "SERVICES": "SVCS", "FINANCIAL": "FINL",
        "TECHNOLOGIES": "TECHNOLOGIES", "AND": "&",
        # 4.4 (rankinė 13F peržiūra: „DIGITAL RIV“, „PHYSICIANS RLTY TR“, „CBL & ASSOC PPTYS“, „ELEPHANT TALK COMM“, „BERRY PETE“)
        "PROPERTIES": "PPTYS", "PPTY": "PPTYS", "REALTY": "RLTY", "TRUST": "TR", "COMMUNICATIONS": "COMM", "COMMUNICATION": "COMM",
        "RIVER": "RIV", "PETROLEUM": "PETE", "ASSOCIATES": "ASSOC", "PHARMACEUTICALS": "PHARMACEUTICAL", "BANCORPORATION": "BANCORP",
        "MANAGEMENT": "MGMT", "RESOURCES": "RES", "ENTERPRISES": "ENTERPRISE", "INDUSTRIES": "INDS", "LABORATORIES": "LABS",
        "ENTERTAINMENT": "ENTMT", "SOLUTIONS": "SOLUTIONS", "AMERICA": "AMER", "AMERICAN": "AMERN"}
SUFFIX = {"INC", "CORP", "CO", "LTD", "PLC", "LP", "LLC", "LLP", "SA", "NV", "AG", "SE", "HLDGS", "HLDG", "GROUP", "GRP", "THE", "CL", "CLASS",
          "A", "B", "C", "COM", "SHS", "ORD", "NEW", "DEL", "DE", "MD", "NJ", "NY", "PA", "OH", "TX", "CA", "NEV", "&"}


def norm(name):
    s = re.sub(r"[^A-Z0-9& ]", " ", str(name or "").upper().replace("&", " & "))
    toks = [ABBR.get(x, x) for x in s.split()]
    return " ".join(toks)


def core(name):
    toks = [x for x in norm(name).split() if x not in SUFFIX]
    return " ".join(toks)


DOMINANCE = 0.5     # susietas pavadinimas turi sudaryti ≥ 50 % CUSIP6 pavadinimų pasikartojimų (apsauga nuo valdytojų klaidų)


def build_mapping(cusip_names, cik_names, dominance=DOMINANCE):
    """cusip_names: {cusip6: {pavadinimas: pasikartojimų skaičius}} (arba aibė – tada po 1);
    cik_names: {cik: [dabartinis + buvę pavadinimai]}.
    → {cusip6: (cik arba None, būsena)} būsenos: exact / core / ambiguous / minority / none. Tik vienareikšmiai atitikmenys.
    Kiekvienam CIK sumuojami jį atitinkančių pavadinimų pasikartojimai; susiejama, jei vienas CIK turi ≥ dominance visų įrašų ir
    joks kitas – ne. „minority“: atitinkantys pavadinimai sudaro < dominance (dažniausiai – valdytojų įvesta klaida svetimame CUSIP);
    „ambiguous“: tas pats pavadinimas kelioms įmonėms arba kelios reikšmingos įmonės. Atsitiktiniai klaidingi pavadinimai
    (pvz., kitos įmonės vardas keliuose įrašuose) susiejimo nesugadina."""
    idx_exact, idx_core = defaultdict(set), defaultdict(set)
    for cik, ns in cik_names.items():
        for n in ns:
            idx_exact[norm(n)].add(cik)
            c = core(n)
            if len(c) >= 4:
                idx_core[c].add(cik)
    out = {}
    for c6, ns in cusip_names.items():
        cnt = dict(ns) if isinstance(ns, dict) else {n: 1 for n in ns}
        total = sum(cnt.values()) or 1
        hits, exact_ciks = defaultdict(int), set()
        for n, k in cnt.items():
            ex = idx_exact.get(norm(n), set())
            c = core(n)
            co = ex or (idx_core.get(c, set()) if len(c) >= 4 else set())
            for cik in co:
                hits[cik] += k
            exact_ciks |= ex
        if not hits:
            out[c6] = (None, "none")
            continue
        top = sorted(hits.items(), key=lambda kv: -kv[1])
        cik, k = top[0]
        if k / total < dominance:
            out[c6] = (None, "ambiguous" if len(top) > 1 and top[1][1] / total >= 0.2 else "minority")
        elif len(top) > 1 and top[1][1] / total >= dominance:
            out[c6] = (None, "ambiguous")          # tas pats pavadinimas – kelios įmonės
        else:
            out[c6] = (cik, "exact" if cik in exact_ciks else "core")
    return out


MAPPING_VERSION = "f13-mapping-v3 (4.4: santrumpos, branduolio atitikmenys ignoruojami, jei įmonė turi tikslų)"


def cusips_by_company(mp):
    """{cik: CUSIP6 aibė}. 4.4: jei įmonė turi bent vieną tikslų (exact) atitikmenį, „core“ atitikmenys neimami – rankinėje
    peržiūroje 7 iš 30 „core“ atitikmenų buvo kitas juridinis asmuo (pirmtakas / patronuojanti / SPAC su panašiu vardu)."""
    exact, core_ = defaultdict(set), defaultdict(set)
    for c6, (cik, st) in mp.items():
        if cik is None:
            continue
        (exact if st == "exact" else core_)[cik].add(c6)
    return {cik: (exact[cik] if exact.get(cik) else core_[cik]) for cik in set(exact) | set(core_)}


def company_features(cik, t, grid_by_t, cusips_of, shares_out=None):
    """Įmonės požymiai datai t: holders (None – trūksta; 0 – susieta, bet niekas neturi), inst_shares, inst_own_pct, statusas."""
    c6s = cusips_of.get(cik)
    if t < FIRST_RELIABLE_T:
        return {"inst_holders": None, "inst_shares": None, "inst_own_pct": None, "inst_status": "before_13f_data"}
    if not c6s:
        return {"inst_holders": None, "inst_shares": None, "inst_own_pct": None, "inst_status": "unmapped"}
    g = grid_by_t.get(t.isoformat())
    if g is None:
        return {"inst_holders": None, "inst_shares": None, "inst_own_pct": None, "inst_status": "no_grid"}
    rows = g[g.cusip6.isin(c6s)]
    # keli CUSIP6 vienai įmonei (dažniausiai – CUSIP pasikeitimas laike): imamas didžiausias turėtojų skaičius (ne suma – be dvigubo skaičiavimo)
    holders = int(rows.holders.max()) if len(rows) else 0
    shares = float(rows.shares.max()) if len(rows) else 0.0
    pct = shares / shares_out if shares_out and shares_out > 0 else None
    status = "ok" if pct is None or pct <= 1.5 else "suspicious_ownership_gt_150pct"
    return {"inst_holders": holders, "inst_shares": shares, "inst_own_pct": pct, "inst_status": status}
