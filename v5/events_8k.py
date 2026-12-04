"""SEC 8-K įvykių klasifikavimas pagal pranešimo punktus (Items).

Šaltinis: EDGAR submissions (bulk submissions.zip) – kiekvienam pranešimui: forma, pateikimo data, priėmimo laikas,
ataskaitos data, punktai. PIT: įvykis žinomas nuo pateikimo datos (filing_date ≤ t). Ataskaitos data (report_date) –
kada įvykis įvyko; ji NENAUDOJAMA prieinamumui.

Ribos (būtina žinoti): punktas rodo tik, KAD buvo pranešta apie tam tikro tipo įvykį, ne jo turinį ar svarbą.
Pvz., 5.02 apima ir rutininius atlyginimų pakeitimus, 8.01 – bet ką. Tekstas analizuojamas tik vėlesniuose etapuose.
"""
import datetime as dt
import zipfile

import numpy as np
import pandas as pd

ITEM_NAMES = {
    "1.01": "Reikšminga sutartis", "1.02": "Reikšmingos sutarties nutraukimas", "1.03": "Bankrotas / administravimas",
    "1.04": "Kasyklų sauga", "1.05": "Reikšmingas kibernetinis incidentas", "2.01": "Įsigijimo / pardavimo užbaigimas",
    "2.02": "Veiklos rezultatai", "2.03": "Nauja tiesioginė finansinė prievolė", "2.04": "Prievolę paspartinantis įvykis",
    "2.05": "Pasitraukimo / restruktūrizavimo kaštai", "2.06": "Reikšmingas vertės sumažėjimas", "3.01": "Pranešimas apie išbraukimą",
    "3.02": "Neregistruotas akcijų pardavimas", "3.03": "Akcininkų teisių pakeitimas", "4.01": "Auditoriaus pakeitimas",
    "4.02": "Ankstesnėmis ataskaitomis negalima remtis", "5.01": "Kontrolės pasikeitimas", "5.02": "Vadovų / direktorių pokyčiai",
    "5.03": "Įstatų pakeitimai / finansinių metų pakeitimas", "5.04": "Prekybos sustabdymas pensijų planuose", "5.05": "Etikos kodekso pakeitimai",
    "5.06": "„Shell“ statuso pasikeitimas", "5.07": "Akcininkų balsavimas", "5.08": "Akcininkų kandidatai į valdybą",
    "6.01": "ABS informacija", "6.02": "ABS administratoriaus pakeitimas", "6.03": "ABS kredito pagerinimo pakeitimas",
    "6.04": "ABS mokėjimų neatlikimas", "6.05": "ABS vertybinių popierių aktas", "7.01": "Reg FD informacija", "8.01": "Kiti įvykiai", "9.01": "Finansinės ataskaitos ir priedai"}

CATEGORIES = {
    "agreement": ("1.01",), "agreement_termination": ("1.02",), "mna": ("2.01", "5.01"), "earnings": ("2.02",),
    "debt_financing": ("2.03",), "equity_issuance": ("3.02",), "distress": ("1.03", "2.04", "3.01"),
    "accounting_flag": ("4.01", "4.02"), "restatement": ("4.02",), "auditor_change": ("4.01",),
    "restructuring_impairment": ("2.05", "2.06"), "management_change": ("5.02",), "cyber": ("1.05",),
    "governance": ("3.03", "5.03", "5.05", "5.07", "5.08"), "disclosure": ("7.01", "8.01")}
# Grupavimas tolesniems etapams (tik aprašomasis, ne prognozė)
ROLE = {"agreement": "katalizatorius", "mna": "katalizatorius", "disclosure": "katalizatorius",
        "distress": "raudona vėliava", "accounting_flag": "raudona vėliava", "restatement": "raudona vėliava",
        "auditor_change": "raudona vėliava", "restructuring_impairment": "raudona vėliava", "agreement_termination": "raudona vėliava",
        "cyber": "raudona vėliava", "equity_issuance": "finansavimas", "debt_financing": "finansavimas",
        "management_change": "valdymas", "governance": "valdymas", "earnings": "rutina"}


def parse_items(s):
    """'2.02,9.01' → ('2.02', '9.01'). Tušti / neteisingi → ()."""
    if not s or not isinstance(s, str):
        return ()
    out = []
    for p in s.replace(";", ",").split(","):
        p = p.strip()
        if len(p) == 4 and p[1] == "." and p[0].isdigit() and p[2:].isdigit():
            out.append(p)
    return tuple(dict.fromkeys(out))


def categories(items):
    return tuple(c for c, its in CATEGORIES.items() if any(i in its for i in items))


def _rows(cik, block):
    forms = block.get("form") or []
    get = lambda k, i: (block.get(k) or [None] * len(forms))[i] if i < len(block.get(k) or []) else None
    for i, f in enumerate(forms):
        if not f or not f.startswith("8-K"):
            continue
        yield {"cik": cik, "accession": get("accessionNumber", i), "form": f, "filing_date": get("filingDate", i),
               "acceptance": get("acceptanceDateTime", i), "report_date": get("reportDate", i), "items_raw": get("items", i) or "",
               "primary_doc": get("primaryDocument", i)}


def parse_zip(zip_path, ciks, log=print):
    """Visi 8-K ir 8-K/A pranešimai nurodytoms įmonėms (iš pagrindinio JSON ir papildomų puslapių)."""
    import orjson
    want = {f"CIK{c:010d}" for c in ciks}
    out = []
    with zipfile.ZipFile(zip_path) as z:
        names = [n for n in z.namelist() if n[:13] in want and n.endswith(".json")]
        for k, n in enumerate(names):
            try:
                j = orjson.loads(z.read(n))
            except Exception:
                continue
            cik = int(n[3:13])
            block = ((j.get("filings") or {}).get("recent") or {}) if "-submissions-" not in n else j
            out.extend(_rows(cik, block))
            if k % 5000 == 0:
                log(f"  8-K: {k}/{len(names)}")
    return frame(out)


def frame(rows):
    df = pd.DataFrame(rows, columns=["cik", "accession", "form", "filing_date", "acceptance", "report_date", "items_raw", "primary_doc"])
    if not len(df):
        return df.assign(items=[], cats=[], amendment=[])
    df = df.sort_values(["accession", "form", "filing_date"], kind="mergesort").drop_duplicates("accession")
    df["filing_date"] = pd.to_datetime(df.filing_date, errors="coerce")
    df["report_date"] = pd.to_datetime(df.report_date, errors="coerce")
    df["items"] = df.items_raw.map(parse_items)
    df["cats"] = df["items"].map(categories)
    df["amendment"] = df.form.str.endswith("/A")
    return df.dropna(subset=["filing_date"]).sort_values(["cik", "filing_date", "accession"], kind="mergesort").reset_index(drop=True)


def features(ev, keys, window_days=365, include_amendments=False):
    """keys: DataFrame su cik, t. Kiekvienai kategorijai – pranešimų skaičius per [t − window, t] pagal pateikimo datą
    ir dienos nuo paskutinio. Ateities pranešimai (filing_date > t) niekada neįtraukiami."""
    e = ev if include_amendments else ev[~ev.amendment]
    by = {c: g for c, g in e.groupby("cik")}
    cols = [f"k8_{c}_12m" for c in CATEGORIES] + ["k8_total_12m", "k8_items_missing_12m"] + [f"k8_days_since_{c}" for c in CATEGORIES]
    out = np.full((len(keys), len(cols)), np.nan)
    for r, (cik, t) in enumerate(zip(keys.cik, keys.t)):
        t = pd.Timestamp(t)
        g = by.get(int(cik))
        if g is None:
            out[r, :len(CATEGORIES) + 2] = 0
            continue
        past = g[g.filing_date <= t]
        w = past[past.filing_date > t - pd.Timedelta(days=window_days)]
        for j, c in enumerate(CATEGORIES):
            out[r, j] = sum(1 for cs in w.cats if c in cs)
            last = [d for d, cs in zip(past.filing_date, past.cats) if c in cs]
            out[r, len(CATEGORIES) + 2 + j] = (t - max(last)).days if last else np.nan
        out[r, len(CATEGORIES)] = len(w)
        out[r, len(CATEGORIES) + 1] = int(sum(1 for its in w["items"] if not its))
    return pd.DataFrame(out, columns=cols, index=keys.index)


def coverage(ev, eligible):
    """eligible: DataFrame su cik, year (tuo metu listinguotos tinkamos įmonės)."""
    e = ev.copy()
    e["year"] = e.filing_date.dt.year
    per_year = {}
    for y, g in e.groupby("year"):
        per_year[int(y)] = {"filings": int(len(g)), "amendments": int(g.amendment.sum()),
                            "with_items_share": round(float((g["items"].map(len) > 0).mean()), 4),
                            "by_category": {c: int(sum(1 for cs in g.cats if c in cs)) for c in CATEGORIES}}
    have = set(zip(e.cik, e.year))
    cov = {}
    for y, g in eligible.groupby("year"):
        cov[int(y)] = {"eligible": int(len(g)), "with_8k_in_year": round(float(np.mean([(c, y) in have for c in g.cik])), 4)}
    items_all = pd.Series([i for its in e["items"] for i in its]).value_counts()
    return {"per_year": per_year, "eligible_coverage": cov, "item_counts": {k: int(v) for k, v in items_all.items()},
            "unknown_items": sorted(set(items_all.index) - set(ITEM_NAMES))}
