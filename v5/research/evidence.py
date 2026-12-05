"""Šaltinių ir įrodymų registras + SEC gavimas (tik vienos įmonės failai, ne visi rinkiniai).

Šaltinis – dokumentas su publikavimo data (SEC: pateikimo data), gavimo laiku ir SHA-256.
Įrodymas – konkreti ištrauka (tekstas) arba duomenų nuoroda (XBRL faktas su accession), su savo SHA-256.
PIT: viskas, kas publikuota po tyrimo datos, atmetama jau čia; nežinoma data → „uncertain“.
"""
import datetime as dt
import hashlib
import json
import re

from . import schema as SC

SEC_SUBMISSIONS = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
SEC_FACTS = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
SEC_ARCHIVE = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{doc}"


def sha(x):
    b = x if isinstance(x, bytes) else json.dumps(x, sort_keys=True, ensure_ascii=False, default=str).encode() if not isinstance(x, str) else x.encode()
    return hashlib.sha256(b).hexdigest()


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


class Registry:
    """Šaltiniai + įrodymai vienai ataskaitai. Po tyrimo datos publikuoti šaltiniai neįtraukiami (grąžinama None)."""

    def __init__(self, research_date):
        self.rd = research_date
        self.sources, self.evidence, self.rejected = {}, {}, []

    def add_source(self, source_type, name, ident, publication_date, period=None, retrieved_at=None, content_sha=None, extra=None):
        if source_type not in SC.SOURCE_TIERS:
            raise ValueError(f"nežinomas šaltinio tipas {source_type}")
        known = isinstance(publication_date, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", publication_date or "") is not None
        if known and publication_date > self.rd:
            self.rejected.append({"name": name, "identifier": ident, "publication_date": publication_date, "reason": "publikuota po tyrimo datos"})
            return None
        sid = "S" + sha(f"{source_type}|{ident}")[:10]
        if sid not in self.sources:
            self.sources[sid] = {"source_id": sid, "source_type": source_type, "tier": SC.SOURCE_TIERS[source_type], "name": name,
                                 "url_or_identifier": ident, "publication_date": publication_date if known else None,
                                 "date_status": "known" if known else "uncertain", "period_covered": period,
                                 "retrieved_at": retrieved_at or now(), "sha256": content_sha or sha(ident), **(extra or {})}
        return sid

    def add_evidence(self, source_id, kind, excerpt_or_data, locator=None):
        if source_id is None or source_id not in self.sources:
            return None
        h = sha({"s": source_id, "d": excerpt_or_data})
        eid = "E" + h[:10]
        if eid not in self.evidence:
            self.evidence[eid] = {"evidence_id": eid, "source_id": source_id, "kind": kind, "excerpt_or_data": excerpt_or_data,
                                  "locator": locator, "sha256": h}
        return eid


# ------------------------------------------------------------------ SEC gavimas (tik Actions; sandbox SEC nepasiekia)
def fetch(url, user_agent, raw=None, source="sec_research"):
    import requests
    r = requests.get(url, headers={"User-Agent": user_agent, "Accept-Encoding": "gzip, deflate"}, timeout=120)
    r.raise_for_status()
    data = r.content
    rec = raw.put_bytes(source, url.rsplit("/", 1)[-1], data, url=url, license="SEC EDGAR – vieši duomenys") if raw else None
    return data, {"sha256": hashlib.sha256(data).hexdigest(), "retrieved_at": now(), "raw_id": rec["id"] if rec else None}


def filings_table(sub_json, research_date):
    """Visi pateikimai iš submissions JSON (recent + papildomi puslapiai jei pateikti) iki tyrimo datos."""
    rec = (sub_json.get("filings") or {}).get("recent") or {}
    n = len(rec.get("form") or [])
    rows = []
    for i in range(n):
        g = lambda k: (rec.get(k) or [None] * n)[i]
        if (g("filingDate") or "9999") > research_date:
            continue
        rows.append({"form": g("form"), "filing_date": g("filingDate"), "report_date": g("reportDate"), "accession": g("accessionNumber"),
                     "primary_doc": g("primaryDocument"), "items": g("items") or "", "acceptance": g("acceptanceDateTime")})
    return rows


def latest(rows, forms):
    c = [r for r in rows if r["form"] in forms]
    return max(c, key=lambda r: (r["filing_date"], r["accession"])) if c else None


ORIGINAL_ANNUAL = ("10-K", "20-F", "10-KT", "40-F")


def latest_annual(rows):
    """(metinė ataskaita tekstui, vėlesnis pakeitimas arba None). Pirmenybė – originalus 10-K: 10-K/A dažnai turi tik priedus
    (pvz., kitos bendrovės finansines ataskaitas) arba III dalį, todėl verslo, rizikų ir MD&A teksto jame nėra.
    10-K/A imamas tik tada, kai originalo nėra."""
    orig = latest(rows, ORIGINAL_ANNUAL)
    amend = latest(rows, tuple(f + "/A" for f in ORIGINAL_ANNUAL))
    if orig is None:
        return amend, None
    later = amend if amend and (amend["filing_date"], amend["accession"]) > (orig["filing_date"], orig["accession"]) else None
    return orig, later


# ------------------------------------------------------------------ XBRL faktai (PIT, su accession)
ANNUAL_FORMS = ("10-K", "10-K/A", "10-KT", "20-F", "40-F")


def xbrl_facts(cf, tags, research_date, unit="USD", duration=True, annual=True):
    """Naujausias metinis (≈ 1 m. trukmės) faktas, pateiktas ≤ tyrimo datos; tam pačiam laikotarpiui – ANKSČIAUSIAI pateikta
    versija (kaip V3). Grąžina (dabartinis, ankstesnių metų) arba (None, None)."""
    g = (cf.get("facts") or {}).get("us-gaap") or {}
    best = {}
    for prio, tag in enumerate(tags):
        for f in ((g.get(tag) or {}).get("units") or {}).get(unit) or []:
            if f.get("filed", "9999") > research_date or "end" not in f:
                continue
            if annual and f.get("form") not in ANNUAL_FORMS:
                continue
            if duration:
                if "start" not in f:
                    continue
                days = (dt.date.fromisoformat(f["end"]) - dt.date.fromisoformat(f["start"])).days
                if annual and not 350 <= days <= 380:
                    continue
            key = f["end"]
            cur = best.get(key)
            cand = (f["filed"], prio)
            if cur is None or cand < (cur["filed"], cur["_prio"]):
                best[key] = {**f, "tag": tag, "_prio": prio}
    if not best:
        return None, None
    ends = sorted(best)
    cur = best[ends[-1]]
    prev = None
    for e in reversed(ends[:-1]):
        if 340 <= (dt.date.fromisoformat(cur["end"]) - dt.date.fromisoformat(e)).days <= 390:
            prev = best[e]
            break
    return cur, prev


def dei_fact(cf, tag, research_date, unit="shares"):
    d = ((cf.get("facts") or {}).get("dei") or {}).get(tag) or {}
    rows = [f for f in (d.get("units") or {}).get(unit) or [] if f.get("filed", "9999") <= research_date and "end" in f]
    return max(rows, key=lambda f: (f["end"], f["filed"])) if rows else None


# ------------------------------------------------------------------ 10-K tekstas
# 10–15 tikrinami pirmi ir po numerio negali eiti skaitmuo: kitaip „Item 10“ / „Item 15“ būdavo skaitomi kaip „Item 1“ (4.3 patikra: VNOM, HCSG).
# „Items 1 and 2. Business and Properties“ (kasyba, nafta ir dujos) – laikoma 1 punktu.
ITEM_RE = re.compile(r"^\s*items?\s+(1[0-6]|1a|1b|1c|1|2|3|4|5|6|7a|7|8|9a|9b|9)(?![0-9])(?:\s*(?:and|&|,)\s*\d{1,2}[a-c]?(?![0-9]))?"
                     r"\s*[\.:\-–—]?\s*(.{0,160})$", re.I)
ITEM_WORD_ONLY = re.compile(r"^\s*items?\s*$", re.I)
ITEM_NUM_ONLY = re.compile(r"^\s*(1[0-6]|1a|1b|1c|1|2|3|4|5|6|7a|7|8|9a|9b|9)(?![0-9])\s*[\.:\-–—]?\s*(.{0,160})$", re.I)


# 4.4: raidėmis išretintos / į tekstą įlietos antraštės (rankinė peržiūra: Donnelley 0001193125 – „It em 1. Business.“,
# „I TEM 1A. RISK FACTORS“, „ITEM 1A. R ISK FACTORS Our business…“, „PA RT I ITEM 1. B USINESS Introdu ction“,
# „Item 6. Re served Item 7. Management’s …“; HCSG – „Item I. Business.“). Atpažįstama tik kai po numerio eina to punkto
# standartinis pavadinimas (be tarpų palyginus) – kitaip pastraipa nekeičiama.
SQ_HEAD_RE = re.compile(r"^(?:PART[IV]+\.?)?ITEMS?(1[0-6]|1[A-C]|[1-9][A-C]?|I)(?![0-9])(?:(?:AND|&|,)\d{1,2}[A-C]?)?[\.:\-–—]?")
SQ_TITLES = {"1": r"BUSINESS", "1A": r"RISKFACTORS", "1B": r"UNRESOLVED(STAFF|SEC)COMMENTS", "1C": r"CYBERSECURITY", "2": r"PROPERTIES",
             "3": r"LEGALPROCEEDINGS", "4": r"MINESAFETYDISCLOSURES?", "5": r"MARKETFORTHE?REGISTRANT[’'`]?S",
             "6": r"(\[?RESERVED\]?|SELECTEDFINANCIALDATA|NOTAPPLICABLE)", "7": r"MANAGEMENT[’'`]?S?DISCUSSIONANDANALYSIS(OFFINANCIALCONDITIONANDRESULTSOFOPERATIONS)?",
             "7A": r"QUANTITATIVEANDQUALITATIVEDISCLOSURES?ABOUTMARKETRISKS?", "8": r"(CONSOLIDATED)?FINANCIALSTATEMENTSANDSUPPLEMENTA(RY|L)DATA",
             "9": r"CHANGESINANDDISAGREEMENTSWITHACCOUNTANTS(ONACCOUNTINGANDFINANCIALDISCLOSURE)?", "9A": r"CONTROLSANDPROCEDURES",
             "9B": r"OTHERINFORMATION", "9C": r"DISCLOSUREREGARDINGFOREIGNJURISDICTIONS(THATPREVENTINSPECTIONS?)?",
             "10": r"DIRECTORS,?EXECUTIVEOFFICERS,?ANDCORPORATEGOVERNANCE", "11": r"EXECUTIVECOMPENSATION",
             "12": r"SECURITYOWNERSHIPOFCERTAINBENEFICIALOWNERSANDMANAGEMENT(ANDRELATEDSTOCKHOLDERMATTERS|ANDRELATEDSHAREHOLDERMATTERS)?",
             "13": r"CERTAINRELATIONSHIPSANDRELATED(PARTY)?TRANSACTIONS,?(ANDDIRECTORINDEPENDENCE)?",
             "14": r"PRINCIPALACCOUNT(ANT|ING)FEESANDSERVICES", "15": r"EXHIBITS?(,|AND)?(FINANCIALSTATEMENTSCHEDULES)?", "16": r"FORM10-?KSUMMARY"}
SQ_TITLE_RE = {k: re.compile(v) for k, v in SQ_TITLES.items()}
CANON = {"1": "Business", "1A": "Risk Factors", "1B": "Unresolved Staff Comments", "1C": "Cybersecurity", "2": "Properties",
         "3": "Legal Proceedings", "4": "Mine Safety Disclosures", "5": "Market for Registrant's Common Equity", "6": "Reserved",
         "7": "Management's Discussion and Analysis of Financial Condition and Results of Operations",
         "7A": "Quantitative and Qualitative Disclosures About Market Risk", "8": "Financial Statements and Supplementary Data",
         "9": "Changes in and Disagreements with Accountants", "9A": "Controls and Procedures", "9B": "Other Information",
         "9C": "Disclosure Regarding Foreign Jurisdictions", "10": "Directors, Executive Officers and Corporate Governance",
         "11": "Executive Compensation", "12": "Security Ownership", "13": "Certain Relationships and Related Transactions",
         "14": "Principal Accountant Fees and Services", "15": "Exhibits and Financial Statement Schedules", "16": "Form 10-K Summary"}


def squeezed_heading(p):
    """(punktas, pavadinimo pabaigos vieta originaliame tekste) arba None. Lyginama be tarpų ir didžiosiomis raidėmis."""
    pos = [i for i, ch in enumerate(p) if not ch.isspace()]
    sq = "".join(p[i] for i in pos).upper()
    m = SQ_HEAD_RE.match(sq)
    if not m:
        return None
    item = "1" if m.group(1) == "I" else m.group(1)
    if item not in SQ_TITLE_RE:                       # pvz., „8C“ – ne 10-K punktas (MMED, 4.4 pakartotinė patikra)
        return None
    t = SQ_TITLE_RE[item].match(sq, m.end())
    if not t:
        return None
    end = t.end()
    while end < len(sq) and sq[end] in ".:;-–—)":
        end += 1
    return item, (pos[end - 1] + 1 if end > 0 else 0)


def heading_item(p):
    """Punktas, jei pastraipa – (galbūt išretinta) antraštė, o ne sakinio dalis su nuoroda; kitaip None."""
    h = squeezed_heading(p)
    if not h:
        return None
    rest = p[h[1]:].strip()
    return None if rest and (rest[0] in ",;" or rest[0].islower()) else h[0]


def normalize_headings(paras, _depth=0):
    """Išretintos / įlietos antraštės → „Item N. Pavadinimas“ (+ likęs tekstas atskira pastraipa). Kiti tekstai nekeičiami."""
    out = []
    for p in paras:
        h = squeezed_heading(p)
        rest = p[h[1]:].strip() if h else ""
        # sakinio tęsinys („Item 1A. Risk Factors, of this report …“) – tai nuoroda, ne antraštė
        if not h or (rest and (rest[0] in ",;" or rest[0].islower())):
            out.append(p)
            continue
        item = h[0]
        head = f"Item {item}. {CANON[item]}"
        if rest.startswith("(") and len(rest) < 80:
            rest = ""                                   # „(CONTINUED FROM PRIOR PAGE)“ ir pan. – antraštės dalis
        out.append(head)
        if rest:
            out.extend(normalize_headings([rest], _depth + 1) if _depth < 3 else [rest])
    return out


def merge_split_headings(paras):
    """Antraštės, kurias HTML lentelė išskaido į kelias pastraipas, sujungiamos (4.3 patikra):
    „Item“ + „1.“ (+ „Business“) → „Item 1. Business“; „Item 1.“ + „Business“ → „Item 1. Business“. Kitas tekstas nekeičiamas."""
    out, i, n = [], 0, len(paras)
    while i < n:
        p = paras[i]
        if ITEM_WORD_ONLY.match(p) and i + 1 < n and len(paras[i + 1]) < 200 and ITEM_NUM_ONLY.match(paras[i + 1]):
            p, i = f"Item {paras[i + 1].strip()}", i + 1
        m = ITEM_RE.match(p) if len(p) < 200 else None
        if m and not re.search(r"[A-Za-z]", m.group(2) or "") and i + 1 < n:
            nxt = paras[i + 1].strip()
            title_like = (0 < len(nxt) <= 100 and len(nxt.split()) <= 12 and re.search(r"[A-Za-z]{3}", nxt)
                          and (nxt.isupper() or not nxt.endswith((".", ":"))))
            if title_like and not ITEM_RE.match(nxt) and not ITEM_WORD_ONLY.match(nxt):
                p, i = f"{p.strip()} {nxt}", i + 1
        out.append(p)
        i += 1
    return out


def html_to_paragraphs(html):
    """HTML → pastraipų sąrašas (tekstas be žymių). lxml, jei yra; kitaip – paprastas valymas."""
    try:
        import lxml.html
        doc = lxml.html.fromstring(html)
        for bad in doc.xpath("//script|//style|//ix:header|//*[local-name()='header']"):
            bad.drop_tree()
        blocks = doc.xpath("//p|//div[not(descendant::div) and not(descendant::p)]|//li|//td[not(descendant::p) and not(descendant::div)]|//h1|//h2|//h3|//h4")
        paras = [" ".join(b.text_content().split()) for b in blocks]
    except Exception:
        txt = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html.decode("utf-8", "ignore") if isinstance(html, bytes) else html, flags=re.S | re.I)
        txt = re.sub(r"<br\s*/?>|</p>|</div>|</tr>|</li>", "\n", txt, flags=re.I)
        txt = re.sub(r"<[^>]+>", " ", txt)
        import html as H
        paras = [" ".join(H.unescape(x).split()) for x in txt.split("\n")]
    out = []
    for p in paras:
        if len(p) < 2 or (out and out[-1] == p):          # tik iš eilės pasikartojančios (įdėtos žymės)
            continue
        out.append(p)
    return out


ITEM_TITLES = {"1": r"business", "1a": r"risk\s+factors", "7": r"management", "8": r"financial\s+statements"}
# Pastraipos, kuriose punkto tekstas tikrai baigiasi (parašai, priedai, įgaliojimai, kita dalis). Auditoriaus išvada – riba visiems,
# išskyrus 8 punktą (ten ji yra finansinių ataskaitų dalis).
STOP_RE = re.compile(r"^\s*(signatures?|exhibit\s+index|power\s+of\s+attorney|know\s+all\s+(men|persons)\s+by\s+these\s+presents|"
                     r"part\s+(i|ii|iii|iv)\b|pursuant\s+to\s+the\s+requirements\s+of\s+the\s+securities\s+exchange\s+act)", re.I)
AUDIT_RE = re.compile(r"^\s*report\s+of\s+independent\s+registered\s+public\s+accounting\s+firm", re.I)


PART_OF = {**{k: "i" for k in ("1", "1a", "1b", "1c", "2", "3", "4")}, **{k: "ii" for k in ("5", "6", "7", "7a", "8", "9", "9a", "9b")},
           **{k: "iii" for k in ("10", "11", "12", "13", "14")}, **{k: "iv" for k in ("15",)}}
PART_RE = re.compile(r"^\s*part\s+(i|ii|iii|iv)\b", re.I)


def _stops(p, item):
    """Ar pastraipa baigia punkto tekstą. „Part I“ puslapio antraštė (JPM kartoja kiekviename puslapyje) to paties punkto
    dalies tekstą nenutraukia – nutraukia tik kitos dalies antraštė."""
    m = PART_RE.match(p)
    if m:
        return len(p) < 40 and m.group(1).lower() != PART_OF.get(item)
    return bool(STOP_RE.match(p))


def _audit_at(paras, i):
    """Auditoriaus išvados antraštė – ir kai ji suskaidyta į dvi pastraipas („REPORT“ + „OF INDEPENDENT REGISTERED …“, BCTX)."""
    p = paras[i]
    if AUDIT_RE.match(p):
        return True
    return len(p) < 40 and i + 1 < len(paras) and len(paras[i + 1]) < 200 and bool(AUDIT_RE.match(f"{p} {paras[i + 1]}"))


def _item_title(paras, i):
    m = ITEM_RE.match(paras[i])
    t = (m.group(2) or "").strip()
    if not t and i + 1 < len(paras) and len(paras[i + 1]) < 120:
        t = paras[i + 1]
    return t


def split_items_detail(paras):
    """Kaip split_items, bet grąžina ir ribas: (sujungtos pastraipos, {punktas: {"start", "end", "candidates", "f_pages"}})."""
    paras = normalize_headings(merge_split_headings(paras))
    heads = [(i, ITEM_RE.match(p).group(1).lower()) for i, p in enumerate(paras) if len(p) < 200 and ITEM_RE.match(p)]
    cands = {}
    for k, (i, item) in enumerate(heads):
        j = heads[k + 1][0] if k + 1 < len(heads) else len(paras)
        stop = "next_item" if k + 1 < len(heads) else "end_of_document"
        for x in range(i + 1, j):
            p = paras[x]
            if len(p) < 200 and (_stops(p, item) or (item != "8" and _audit_at(paras, x))):
                j, stop = x, ("auditor_report" if (item != "8" and _audit_at(paras, x)) else "stop_marker")
                break
        size = sum(len(p) for p in paras[i + 1:j])
        want = ITEM_TITLES.get(item)
        ok = bool(want and re.search(want, _item_title(paras, i), re.I))
        cands.setdefault(item, []).append((ok, size, i + 1, j, stop))
    det = {}
    for item, cs in cands.items():
        biggest = max(c[1] for c in cs)
        # pavadinimas teikia pirmenybę tik jei skyrius nėra vien trumpa nuoroda (JPM: „Item 1A“ santrauka, o tikras tekstas kitur)
        ok, size, a, b, stop = max(cs, key=lambda c: (c[0] and c[1] >= 0.3 * biggest, c[1]))
        if size > 0:
            # ribos neaiškios → INSUFFICIENT_DATA (tekstas nenaudojamas): viduje – kito punkto antraštė (išretinta / be numerio atpažinimo)
            leak = next((x for x in range(a, b) if len(paras[x]) < 200 and (heading_item(paras[x]) or item).lower() != item), None)
            det[item] = {"start": a, "end": b, "chars": size, "stop": stop, "title_ok": ok, "confidence": "uncertain" if leak is not None else "ok",
                         "leak_at": leak, "candidates": [{"start": c[2], "end": c[3], "chars": c[1], "title_ok": c[0], "stop": c[4]} for c in cs]}
    if sum(len(p) for p in paras[det["8"]["start"]:det["8"]["end"]]) < 2000 if "8" in det else True:
        head_idx = {i for i, _ in heads}
        best = (0, 0, 0)
        for a, p in enumerate(paras):
            if len(p) < 200 and _audit_at(paras, a):
                b = next((x for x in range(a + 1, len(paras)) if x in head_idx or (len(paras[x]) < 200 and (_stops(paras[x], "8") or heading_item(paras[x])))),
                         len(paras))
                size = sum(len(q) for q in paras[a:b])
                if size > best[2]:
                    best = (a, b, size)
        if best[2] > 2000:
            det.setdefault("8", {"start": None, "end": None, "chars": 0, "stop": None, "title_ok": False, "candidates": []})
            det["8"]["f_pages"] = {"start": best[0], "end": best[1], "chars": best[2]}
    return paras, det


def split_items(paras):
    """{item: [pastraipos]}. Kiekvienam punktui imamas pasikartojimas, kurio pavadinimas atitinka laukiamą (Business, Risk Factors,
    Management's Discussion, Financial Statements) ir kurio tekstas ilgiausias (ne turinys). Punkto tekstas nutraukiamas ties
    kitu punktu arba riba (parašai, priedų sąrašas, įgaliojimas, kita dalis; ne 8 punktui – ir auditoriaus išvada)."""
    paras, det = split_items_detail(paras)
    out = {}
    for item, x in det.items():
        if x.get("confidence") == "uncertain":
            continue                                   # INSUFFICIENT_DATA: geriau jokio teksto nei neteisingos ribos
        part = paras[x["start"]:x["end"]] if x.get("start") is not None else []
        if x.get("f_pages"):
            part = part + paras[x["f_pages"]["start"]:x["f_pages"]["end"]]
        if part:
            out[item] = part
    return out


NEG_CONC_RE = re.compile(r"\b(no (single |one |individual |other )?(customer|client|distributor)s?|none of (our|the) customers|did not have any customer|"
                         r"no customers? (accounted|represented))", re.I)
SENT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z(“\"])")
CONC_RE = re.compile(r"(customer|customers|client|distributor)[^.]{0,200}?(accounted for|represented|comprised|constituted)[^.]{0,120}?\d{1,3}(\.\d+)?\s?%", re.I)

SINGLE_CUST_RE = re.compile(r"\b(one|a single|single|largest|individual|another|any one)\s+(customer|client|distributor)s?\b|"
                            r"(?-i:\b(Customer|Client)\s+[A-Z]\b)|\beach\b", re.I)
NOT_CUSTOMER_RE = re.compile(r"\b(expense|expenses|cost|costs|spend|spending|infrastructure|hosting|payments?|purchases?|suppliers?|vendors?)\b", re.I)


def classify_concentration(sent):
    """Klientų koncentracijos sakinio rūšis: (rūšis, procentas).
    single – aiškiai vienas klientas („one customer“, „our largest customer“, „Customer A“, „each“) → gali būti raudona vėliava;
    group – klientų grupė („such customers“, „top 10 customers“) → ne vieno kliento dalis, vėliavos nėra;
    not_customer – veiksnys yra sąnaudos / išlaidos (pvz., debesijos infrastruktūros sąnaudų dalis) → ne koncentracija;
    negated – atskleidžiama, kad koncentracijos virš ribos nėra; None – ne koncentracijos sakinys.
    Procentas – pirmasis po veiksmažodžio (dažniausiai naujausi metai), o ne didžiausias sakinyje."""
    m = CONC_RE.search(sent)
    if NEG_CONC_RE.search(sent) and re.search(r"\d{1,3}\s?%", sent):
        return "negated", None
    if not m:
        return None, None
    subject = sent[:m.start(2)]
    after = re.search(r"(\d{1,3}(?:\.\d+)?)\s?%", sent[m.start(2):])
    pct = float(after.group(1)) if after else None
    if SINGLE_CUST_RE.search(subject):
        return "single", pct
    if NOT_CUSTOMER_RE.search(subject):
        return "not_customer", pct
    return "group", pct
