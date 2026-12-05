"""V5 3 etapas – tyrimo ataskaitos schema ir griežtas tikrinimas (be išorinių bibliotekų).

Ataskaita = metaduomenys + 12 skyrių (A–L) + teiginiai + šaltinių registras + konfliktai + neatsakyti klausimai + pasitikėjimas.
Kiekvienas teiginys turi ID, tekstą, kategoriją (tik 4 leidžiamos) ir įrodymus (šaltinis, URL / SEC ID, publikavimo data,
laikotarpis, gavimo laikas, ištrauka arba duomenų nuoroda, maiša). Pasitikėjimas aprašo TIK įrodymų kokybę – niekada ne grąžos tikimybę.
"""
import json
import re

SCHEMA_VERSION = "v5-research-1.0"
CATEGORIES = ("VERIFIED_FACT", "MANAGEMENT_CLAIM", "ANALYST_INTERPRETATION", "AI_HYPOTHESIS")
SECTIONS = {
    "A": "Verslo modelis", "B": "Pramonė ir rinka", "C": "Konkurencinė padėtis", "D": "Vadovybė ir kapitalo paskirstymas",
    "E": "Pajamų ir finansų kokybė", "F": "Rizikos ir raudonos vėliavos", "G": "Augimo galimybės", "H": "Vertinimo kontekstas",
    "I": "Katalizatoriai", "J": "Bear / base / bull scenarijai", "K": "Tezės paneigimas", "L": "Neatsakyti klausimai",
}
SECTION_STATUS = ("supported", "partial", "insufficient_evidence", "not_generated")
# šaltinių pakopos (mažesnis skaičius – patikimesnis)
SOURCE_TIERS = {"sec_filing": 1, "sec_structured_data": 1, "company_report": 2, "investor_relations": 3, "earnings_call": 4,
                "independent_industry": 5, "financial_news": 6, "market_data": 6, "derived": 1}
PRIMARY_TYPES = ("sec_filing", "sec_structured_data", "company_report", "derived")
COMPANY_TYPES = ("sec_filing", "sec_structured_data", "company_report", "investor_relations", "earnings_call")
TIME_SENSITIVE_SECTIONS = ("H", "I")
EVAL_HORIZONS_MONTHS = (3, 6, 12, 24)
# žodžiai, kurių negali būti pasitikėjimo bloke (jis – ne grąžos tikimybė)
FORBIDDEN_CONFIDENCE = re.compile(r"probab|tikimyb|\b\d+(\.\d+)?\s*[x×]\b|multibag|return|grąž|upside|price target|kainos tiksl", re.I)
# žodžiai, kurių negali būti jokiame teiginyje (ne rekomendacija, ne kainos tikslas)
FORBIDDEN_CLAIM = re.compile(r"\bstrong\s+(buy|sell)\b|\b(buy|sell|hold)\s+(rating|recommendation|signal)\b|\brecommend\w*\s+(buying|selling|to\s+(buy|sell))|"
                             r"pirkti dabar|parduoti dabar|rekomenduoj\w*\s+(pirkti|parduoti)|price target|kainos tikslas|tikslinė kaina|"
                             r"\d+(\.\d+)?\s*%\s*(probability|tikimyb)", re.I)
# Kainos tikslas – su linksniais; tikrinama su neigimu („tai nėra kainos tikslas“ / „this is not a price target“ – leidžiama).
PRICE_TARGET_RE = re.compile(r"\bprice\s+targets?\b|\btarget\s+prices?\b|\bkainos\s+tiksl(as|o|ą|u|ai|ų|ui)?\b|\btikslin(ė|ės|ę|ei|ėje|ių)\s+kain\w*", re.I)
OTHER_FORBIDDEN_RE = re.compile(r"\bstrong\s+(buy|sell)\b|\b(buy|sell|hold)\s+(rating|recommendation|signal)\b|\brecommend\w*\s+(buying|selling|to\s+(buy|sell))|"
                                r"pirkti dabar|parduoti dabar|rekomenduoj\w*\s+(pirkti|parduoti)|\d+(\.\d+)?\s*%\s*(probability|tikimyb)", re.I)
CLAUSE_BREAK = re.compile(r"[,;:.!?()–—]|\b(o|bet|tačiau|but|however|while|whereas)\b", re.I)
NEG_BEFORE = re.compile(r"\b(nėra|ne|nebus|nebūtų|nelaikytin\w*|nelaikom\w*|nereiškia|nesudaro|neturėtų|nenustat\w*|nepateik\w*|neteik\w*|"
                        r"jokio|jokios|jokių|be|not|no|never|isn't|aren't|doesn't|without|neither|nor)\b", re.I)
NEG_AFTER = re.compile(r"^\s*(\w+\s+){0,2}?(nėra|nebus|nenustat\w*|nepateik\w*|neskaičiuoj\w*|nenurod\w*|neteik\w*|is\s+not|isn't|are\s+not|"
                       r"was\s+not|will\s+not|not)\b", re.I)


def _negated(text, m):
    """Ar draudžiama frazė paneigta tame pačiame sakinio dalyje (prieš ar po jos). „ne tik“ / „not only“ – ne neigimas."""
    before = text[:m.start()]
    cut = max([x.end() for x in CLAUSE_BREAK.finditer(before)] or [0])
    ctx = re.sub(r"\b(ne tik|not only)\b", " ", before[cut:], flags=re.I)
    if NEG_BEFORE.search(ctx):
        return True
    after = text[m.end():]
    nxt = CLAUSE_BREAK.search(after)
    return bool(NEG_AFTER.match(after[:nxt.start()] if nxt else after))


def forbidden_claim(text):
    """Ar teiginyje yra rekomendacija, kainos tikslas ar grąžos tikimybė (citatos neskaičiuojamos).
    Kainos tikslo frazė leidžiama tik tada, kai ji paneigta („ši interpretacija nėra kainos tikslas“)."""
    t = QUOTE_RE.sub(" ", text or "")
    if OTHER_FORBIDDEN_RE.search(t):
        return True
    return any(not _negated(t, m) for m in PRICE_TARGET_RE.finditer(t))


QUOTE_RE = re.compile(r"„[^“]*“|\"[^\"]*\"")      # citatos iš šaltinių netikrinamos (tai bendrovės žodžiai, ne mūsų išvada)

REQ_META = ("report_id", "schema_version", "ticker", "cik", "company_name", "research_date", "data_snapshot_version",
            "ai_provider", "model_id", "prompt_version", "generated_at", "engine_version", "historical_mode",
            "historical_ai_contamination_risk", "label")
REQ_SOURCE = ("source_id", "source_type", "tier", "name", "url_or_identifier", "publication_date", "date_status",
              "period_covered", "retrieved_at", "sha256")
REQ_EVIDENCE = ("evidence_id", "source_id", "kind", "excerpt_or_data", "sha256")
REQ_CLAIM = ("claim_id", "section", "text", "category", "evidence_ids", "origin")
REQ_CONF = ("level", "basis", "interpretation", "counts")


class SchemaError(ValueError):
    pass


def parse_report(text):
    """JSON tekstas → ataskaita; neteisingas JSON arba schema → SchemaError."""
    try:
        obj = json.loads(text)
    except (TypeError, ValueError) as e:
        raise SchemaError(f"neteisingas JSON: {e}") from None
    errs = validate_report(obj)
    if errs:
        raise SchemaError("; ".join(errs[:10]))
    return obj


def _date(s):
    return isinstance(s, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", s) is not None


REQ_DERIVED = ("metric_id", "type", "name", "formula", "inputs", "input_evidence_ids", "periods", "value", "status", "reason", "as_of")


def validate_report(r):
    """Grąžina klaidų sąrašą (tuščias – ataskaita tinkama)."""
    E = []
    if not isinstance(r, dict):
        return ["ataskaita turi būti JSON objektas"]
    for k in ("meta", "sections", "claims", "sources", "evidence", "conflicts", "unresolved_questions", "confidence", "evaluation_schedule"):
        if k not in r:
            E.append(f"trūksta lauko: {k}")
    if E:
        return E
    m = r["meta"]
    E += [f"meta: trūksta {k}" for k in REQ_META if k not in m]
    if m.get("schema_version") != SCHEMA_VERSION:
        E.append("meta: netinkama schema_version")
    if not _date(m.get("research_date")):
        E.append("meta: research_date turi būti YYYY-MM-DD")
    rd = m.get("research_date") or ""
    if set(r["sections"]) != set(SECTIONS):
        E.append(f"sections: turi būti lygiai {sorted(SECTIONS)}")
    for k, s in r["sections"].items():
        if s.get("status") not in SECTION_STATUS:
            E.append(f"sections.{k}: netinkama būsena")
    src = {}
    for s in r["sources"]:
        miss = [k for k in REQ_SOURCE if k not in s]
        if miss:
            E.append(f"source {s.get('source_id')}: trūksta {miss}")
            continue
        if s["source_type"] not in SOURCE_TIERS:
            E.append(f"source {s['source_id']}: nežinomas tipas")
        if s["date_status"] == "known":
            if not _date(s["publication_date"]):
                E.append(f"source {s['source_id']}: neteisinga publikavimo data")
            elif s["publication_date"] > rd:
                E.append(f"source {s['source_id']}: publikuota po tyrimo datos ({s['publication_date']} > {rd})")
        elif s["date_status"] != "uncertain":
            E.append(f"source {s['source_id']}: date_status turi būti known/uncertain")
        src[s["source_id"]] = s
    ev = {}
    for e in r["evidence"]:
        miss = [k for k in REQ_EVIDENCE if k not in e]
        if miss:
            E.append(f"evidence {e.get('evidence_id')}: trūksta {miss}")
            continue
        if e["source_id"] not in src:
            E.append(f"evidence {e['evidence_id']}: nėra šaltinio {e['source_id']}")
        ev[e["evidence_id"]] = e
    ids = set()
    for c in r["claims"]:
        miss = [k for k in REQ_CLAIM if k not in c]
        if miss:
            E.append(f"claim {c.get('claim_id')}: trūksta {miss}")
            continue
        if c["claim_id"] in ids:
            E.append(f"claim {c['claim_id']}: pasikartojantis ID")
        ids.add(c["claim_id"])
        E += [f"claim {c['claim_id']}: {x}" for x in claim_problems(c, ev, src, rd)]
    dms = {}
    for d in r.get("derived_metrics") or []:                 # neprivalomas laukas (senesnės ataskaitos jo neturi)
        miss = [k for k in REQ_DERIVED if k not in d]
        if miss:
            E.append(f"derived {d.get('metric_id')}: trūksta {miss}")
            continue
        if d["type"] != "DERIVED_METRIC" or d["status"] not in ("ok", "unavailable"):
            E.append(f"derived {d['metric_id']}: netinkamas tipas ar būsena")
        if d["status"] == "ok" and d["value"] is None:
            E.append(f"derived {d['metric_id']}: ok be reikšmės")
        if d["status"] == "unavailable" and (d["value"] is not None or not d["reason"]):
            E.append(f"derived {d['metric_id']}: neprieinamas turi turėti priežastį ir neturėti reikšmės")
        if [e for e in d["input_evidence_ids"] if e not in ev]:
            E.append(f"derived {d['metric_id']}: nėra įvesties įrodymų")
        dms[d["metric_id"]] = d
    for c in r["claims"]:
        for x in c.get("derived_metric_ids") or []:
            if x not in dms or dms[x]["status"] != "ok":
                E.append(f"claim {c.get('claim_id')}: cituoja neegzistuojantį ar neprieinamą išvestinį rodiklį {x}")
        if c.get("derived_metric_ids") and c.get("category") == "VERIFIED_FACT":
            E.append(f"claim {c.get('claim_id')}: išvestinis rodiklis negali būti VERIFIED_FACT")
    for cf in r["conflicts"]:
        for cid in cf.get("claim_ids", []):
            if cid not in ids:
                E.append(f"conflict: nėra teiginio {cid}")
        if len(cf.get("claim_ids", [])) < 2:
            E.append("conflict: turi būti bent du teiginiai")
    conf = r["confidence"]
    E += [f"confidence: trūksta {k}" for k in REQ_CONF if k not in conf]
    if conf.get("level") not in ("high", "medium", "low", "insufficient"):
        E.append("confidence: netinkamas lygis")
    if conf.get("not_a_return_probability") is not True:
        E.append("confidence: privalo turėti not_a_return_probability = true")
    if FORBIDDEN_CONFIDENCE.search(json.dumps({k: v for k, v in conf.items() if k not in ("interpretation", "not_a_return_probability")}, ensure_ascii=False)):
        E.append("confidence: negali minėti grąžos ar tikimybės")
    for k in ("score", "investment_score", "rating", "recommendation", "probability", "multibagger_probability", "price_target"):
        if k in r or k in m:
            E.append(f"draudžiamas laukas: {k}")
    if [h for h in r["evaluation_schedule"] if h.get("months") not in EVAL_HORIZONS_MONTHS]:
        E.append("evaluation_schedule: tik 3/6/12/24 mėn.")
    return E


def claim_problems(c, ev, src, research_date):
    """Vieno teiginio taisyklės. Naudojama ir tikrinant AI atsakymą."""
    P = []
    cat = c.get("category")
    if cat not in CATEGORIES:
        return [f"netinkama kategorija {cat!r}"]
    if c.get("section") not in SECTIONS:
        P.append("netinkamas skyrius")
    if not isinstance(c.get("text"), str) or len(c["text"].strip()) < 3:
        P.append("tuščias tekstas")
    elif forbidden_claim(c["text"]):
        P.append("rekomendacija / kainos tikslas / tikimybė neleidžiami")
    eids = c.get("evidence_ids") or []
    missing = [e for e in eids if e not in ev]
    if missing:
        P.append(f"nėra įrodymų {missing}")
    srcs = [src.get(ev[e]["source_id"]) for e in eids if e in ev]
    if cat in ("VERIFIED_FACT", "MANAGEMENT_CLAIM", "ANALYST_INTERPRETATION") and not eids:
        P.append(f"{cat} privalo turėti bent vieną įrodymą")
    if cat == "VERIFIED_FACT" and srcs and not all(s and s["source_type"] in PRIMARY_TYPES + ("market_data",) for s in srcs):
        P.append("VERIFIED_FACT gali remtis tik pirminiais šaltiniais (SEC / bendrovės ataskaitos / išvestiniai / rinkos duomenys)")
    if cat == "MANAGEMENT_CLAIM" and srcs and not any(s and s["source_type"] in COMPANY_TYPES for s in srcs):
        P.append("MANAGEMENT_CLAIM turi remtis bendrovės medžiaga")
    for s in srcs:
        if s and s["date_status"] == "known" and s["publication_date"] > research_date:
            P.append(f"šaltinis {s['source_id']} publikuotas po tyrimo datos")
        if s and s["date_status"] != "known" and c.get("section") in TIME_SENSITIVE_SECTIONS:
            P.append(f"šaltinio {s['source_id']} data nežinoma – netinka laikui jautriam skyriui")
    return P
