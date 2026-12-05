"""AI žingsnis: interpretacija TIK iš pateiktų įrodymų, su griežtu atsakymo tikrinimu ir biudžeto apskaita.

- AI gauna įrodymų paketą (ID + ištrauka / duomenys + šaltinio data) ir deterministinius teiginius.
- Kiekvienas AI teiginys privalo nurodyti įrodymų ID; tikrinimas (schema.claim_problems + skaičių patikra) atmeta netinkamus.
- VERIFIED_FACT iš AI priimamas tik jei visi jame esantys skaičiai randami nurodytuose įrodymuose; kitaip atmetamas
  (AI hipotezė niekada nepakeliama į faktą be įrodymų).
- Paieška internete išjungta (v1: tik SEC). Istorinei datai prieš modelio žinių ribą – žymima užteršimo rizika.
- Biudžetas: mėnesio limitas (USD) ir vieno kvietimo limitas; išlaidos įrašomos į žurnalą. Raktai niekada nespausdinami.
"""
import datetime as dt
import hashlib
import json
import os
import re

from . import derived as DV
from . import schema as SC

PROMPT_VERSION = "research-prompt-1.3"
VALIDATOR_VERSION = "ai-validator-1.5"   # 1.3: DERIVED_METRIC; 1.4: reikšmė tekste, palyginimai, datos žodžiais; 1.5: neprieinamumo aiškinimai, kainos tikslo neigimas
PROVIDERS = {"none", "mock", "openai", "anthropic"}
DEFAULT_MODEL = {"openai": "gpt-6-luna", "anthropic": "claude-haiku-5-5", "mock": "gpt-6-luna"}
# kainos USD / 1 mln. žetonų (OpenAI kainų puslapis, tikrinta 2026-12-05); naudojamos tik išlaidų įverčiui ir limitui
PRICES = {"gpt-6-luna": (0.10, 0.50),
          "claude-haiku-5-5": (0.10, 0.50),          # užklausa ≤ 100 tūkst. žetonų (Anthropic kainų puslapis, 2026-12-05)
          "claude-sonnet-5-5": (2.00, 10.00)}
LONG_PRICES = {"claude-haiku-5-5": (100_000, 0.50, 2.50)}   # > 100 tūkst. įvesties žetonų – brangesnė pakopa visai užklausai
MODEL_KNOWLEDGE_CUTOFF = {"gpt-6-luna": "2026-05-18"}     # trečiųjų šalių šaltinis – laikoma apytiksle
MONTHLY_CAP_USD = float(os.getenv("V5_AI_MONTHLY_CAP_USD", "10"))
LEDGER = os.getenv("V5_AI_LEDGER", "data_v5/ai_usage.json")

SYSTEM = """You are a cautious equity research analyst. Write all output text in Lithuanian.
Your job is to ADD ANALYTICAL VALUE on top of a deterministic engine. Quality over quantity: fewer, deeper, evidence-backed claims.

INPUT
- "evidence": items with IDs (E...), source type, publication date and content (SEC XBRL facts, 10-K excerpts, 8-K filing index, market price).
- "deterministic_claims": facts and metrics the engine ALREADY computed (financials, growth, margins, FCF, debt, dilution, valuation
  multiples, red-flag rules, invalidation rules). They are already in the report.
- "available_data": what data exists in this package (e.g. market price and valuation multiples, 10-K sections, XBRL years).
- "derived_metrics": DERIVED_METRIC values the engine calculated from the XBRL facts (period changes, margins, shareholder
  returns vs net income and FCF, FCF minus SBC). Each has an id (DM-...), formula, periods, value or status "unavailable" + reason.

RULES (mandatory)
1. Use ONLY the provided evidence. No memory or outside knowledge as evidence. Never invent numbers, dates, competitors,
   market sizes, catalysts or management biographies.
2. Every claim lists evidence_ids that directly support it. Unsupported statements: omit, or label AI_HYPOTHESIS.
3. Categories: VERIFIED_FACT (directly stated in the cited evidence; every number must appear there), MANAGEMENT_CLAIM
   (company statement, not independently verified), ANALYST_INTERPRETATION (your reasoning from cited evidence),
   AI_HYPOTHESIS (unverified possibility). Never present a hypothesis or a management claim as fact.
4. DO NOT DUPLICATE deterministic_claims. Do not restate a metric as a standalone fact. You may mention a metric only inside an
   ANALYST_INTERPRETATION that explains (a) why it matters for this business, (b) possible causes found in the evidence,
   (c) likely consequences, and (d) whether it looks temporary or structural - and say when the evidence cannot tell.
5. SECTION MAP (put each claim in exactly one section):
   A business model, products, customers, revenue model | B industry, market, regulation | C competition, competitive advantages
   | D management, capital allocation (acquisitions, buybacks, dividends, executive changes) | E financial quality: profitability,
   margins, cash flow, cash conversion, earnings quality | F risks: debt, liquidity, dilution, concentration, regulatory, operational,
   financial vulnerabilities | G growth: revenue trends, growth drivers, new products, markets, expansion, operating leverage
   | H valuation: multiples and what they imply relative to growth and profitability (no price targets)
   | I catalysts: dated events only when a source gives the date | L unresolved questions.
   Do not leave G empty when revenue trends or growth-related evidence exists.
6. Competitive advantages: claim one only if evidence supports it; otherwise say evidence is insufficient.
7. DATA AVAILABILITY: before stating that data is missing, check "evidence" and "available_data". Never call data missing
   because it is not from SEC (e.g. market price is market data and IS available when listed). Only list genuinely absent data.
8. No buy/sell recommendations, no price targets, no return percentages, no probabilities of returns.
9. Prefer "insufficient evidence" over unsupported conclusions. If evidence items conflict, report the conflict and keep both sides.
10. Scenarios (bear/base/bull) are qualitative AI_HYPOTHESIS: assumptions, required developments, key risks,
    supporting evidence_ids, what would invalidate them. No return figures.
11. CALCULATIONS: never compute ratios, percentage changes, sums or differences yourself. If you need one, use a
    "derived_metrics" item: put its id in derived_metric_ids AND write its value in the text (as given in "value", or correctly
    rounded, e.g. "84,5 %" or "apie 85 %", never "84 %" for 84,52 %). Every cited derived metric must have its value in the text;
    cite only metrics your sentence actually uses. Use category ANALYST_INTERPRETATION (a derived metric is a calculation, not a
    reported SEC fact) and still cite evidence_ids. Comparisons ("exceeded", "more than", "faster than", "grew", "fell") must
    agree with the cited values: e.g. a ratio of 84,5 % of net income did NOT exceed net income.
    If a derived metric is "unavailable", do not compute a substitute: you may cite its id only to explain why it is not
    meaningful (e.g. negative base), without stating any value for it.
    Leave derived_metric_ids empty when you use no derived metric."""

AI_SECTIONS = ("A", "B", "C", "D", "E", "F", "G", "H", "I", "L")   # 1.1: + E (finansų kokybė) ir H (vertinimas)


def output_schema():
    S = lambda props, req=None: {"type": "object", "additionalProperties": False, "required": req or list(props), "properties": props}
    st = {"type": "string"}
    arr = lambda x: {"type": "array", "items": x}
    claim = S({"text": st, "category": {"type": "string", "enum": list(SC.CATEGORIES)}, "evidence_ids": arr(st), "derived_metric_ids": arr(st)})
    sec = S({"status": {"type": "string", "enum": ["supported", "partial", "insufficient_evidence"]}, "claims": arr(claim)})
    scen = S({"assumptions": arr(st), "required_developments": arr(st), "key_risks": arr(st), "supporting_evidence_ids": arr(st), "invalidated_if": arr(st)})
    return S({"sections": S({k: sec for k in AI_SECTIONS}), "scenarios": S({"bear": scen, "base": scen, "bull": scen}),
              "invalidation": arr(S({"condition": st, "evidence_ids": arr(st)})), "unresolved": arr(st),
              "conflicts": arr(S({"description": st, "evidence_ids": arr(st)}))})


def output_schema_flat():
    """Plokščia schema (Claude gramatikos riboms): vienas teiginių sąrašas su skyriaus lauku vietoj 8 įdėtų objektų.
    Prieš tikrinimą verčiama į tą pačią struktūrą kaip output_schema() (flat_to_nested) – tikrinimo taisyklės bendros."""
    S = lambda props: {"type": "object", "additionalProperties": False, "required": list(props), "properties": props}
    st = {"type": "string"}
    arr = lambda x: {"type": "array", "items": x}
    sec = {"type": "string", "enum": list(AI_SECTIONS)}
    return S({"section_status": arr(S({"section": sec, "status": {"type": "string", "enum": ["supported", "partial", "insufficient_evidence"]}})),
              "claims": arr(S({"section": sec, "text": st, "category": {"type": "string", "enum": list(SC.CATEGORIES)}, "evidence_ids": arr(st),
                               "derived_metric_ids": arr(st)})),
              "scenarios": arr(S({"name": {"type": "string", "enum": ["bear", "base", "bull"]}, "assumptions": arr(st), "required_developments": arr(st),
                                  "key_risks": arr(st), "supporting_evidence_ids": arr(st), "invalidated_if": arr(st)})),
              "invalidation": arr(S({"condition": st, "evidence_ids": arr(st)})), "unresolved": arr(st),
              "conflicts": arr(S({"description": st, "evidence_ids": arr(st)}))})


def flat_to_nested(text):
    o = json.loads(text)
    if not isinstance(o, dict) or "claims" not in o:
        return text
    secs = {k: {"status": "insufficient_evidence", "claims": []} for k in AI_SECTIONS}
    for x in o.get("section_status") or []:
        if isinstance(x, dict) and x.get("section") in secs:
            secs[x["section"]]["status"] = x.get("status")
    for c in o.get("claims") or []:
        if isinstance(c, dict):
            secs.setdefault(c.get("section"), {"status": "partial", "claims": []})["claims"].append(
                {k: c.get(k) for k in ("text", "category", "evidence_ids", "derived_metric_ids")})
    scen = {x.get("name"): {k: v for k, v in x.items() if k != "name"} for x in o.get("scenarios") or [] if isinstance(x, dict)}
    return json.dumps({"sections": secs, "scenarios": scen, "invalidation": o.get("invalidation") or [], "unresolved": o.get("unresolved") or [],
                       "conflicts": o.get("conflicts") or []}, ensure_ascii=False)


def annual_text_items(report):
    """Kiek 10-K ištraukų rasta pagal punktus (verslas, rizikos, MD&A, finansinės pastabos). 0 – punkto tekstas nerastas."""
    cnt = {"item_1_business": 0, "item_1a_risk_factors": 0, "item_7_mdna": 0, "item_8_notes": 0}
    for e in report["evidence"]:
        if e.get("kind") != "text_excerpt":
            continue
        loc = (e.get("locator") or "")
        key = ("item_1a_risk_factors" if loc.startswith("Item 1A") else "item_7_mdna" if loc.startswith("Item 7") else
               "item_8_notes" if loc.startswith("Item 8") else "item_1_business" if loc.startswith("Item 1") else None)
        if key:
            cnt[key] += 1
    return cnt


def available_data(report):
    """Kas paketo duomenyse YRA (kad modelis neteigtų, jog duomenų trūksta). Iš šaltinių ir deterministinių teiginių."""
    src = report["sources"]
    metrics = sorted({c.get("metric") for c in report["claims"] if c.get("metric")})
    types = {}
    for s in src:
        types[s["source_type"]] = types.get(s["source_type"], 0) + 1
    xbrl_years = sorted({str(c.get("period"))[:4] for c in report["claims"] if c.get("metric") in ("revenue", "revenue_prev") and c.get("period")})
    return {"source_types": types,
            "market_price": any(s["source_type"] == "market_data" for s in src),
            "valuation_metrics_computed": [m for m in metrics if m in ("price", "market_cap", "ps", "pe", "ev", "ev_sales", "ev_ebitda", "fcf_yield",
                                                                      "ev_sales_to_growth")],
            "annual_report_text": annual_text_items(report),
            "filings_index_8k": any("submissions" in s["name"] for s in src),
            "xbrl_fiscal_years": xbrl_years,
            "deterministic_metrics_already_in_report": metrics,
            "genuinely_missing": [m["metric"] for m in report["sections"]["E"].get("missing_data", [])]}


def evidence_pack(report, max_chars=180_000):
    """Įrodymų paketas AI: ištraukos sutrumpintos, eilės tvarka stabili (determinuota)."""
    src = {s["source_id"]: s for s in report["sources"]}
    items = []
    for e in sorted(report["evidence"], key=lambda e: e["evidence_id"]):
        s = src[e["source_id"]]
        d = e["excerpt_or_data"]
        items.append({"id": e["evidence_id"], "source": s["name"], "source_type": s["source_type"], "published": s["publication_date"],
                      "locator": e.get("locator"), "content": d if isinstance(d, str) else json.dumps(d, ensure_ascii=False)})
    claims = [{"id": c["claim_id"], "section": c["section"], "category": c["category"], "text": c["text"], "evidence_ids": c["evidence_ids"]}
              for c in report["claims"]]
    pack = {"company": {k: report["meta"][k] for k in ("ticker", "cik", "company_name", "research_date")},
            "available_data": available_data(report), "derived_metrics": DV.pack(report), "evidence": items, "deterministic_claims": claims}
    txt = json.dumps(pack, ensure_ascii=False)
    while len(txt) > max_chars and items:
        items.pop()                                     # paskutiniai (ID tvarka) – deterministiškai
        txt = json.dumps(pack, ensure_ascii=False)
    return txt


def prompt_hash():
    return hashlib.sha256((PROMPT_VERSION + SYSTEM + json.dumps([output_schema(), output_schema_flat()], sort_keys=True)).encode()).hexdigest()[:16]


# ------------------------------------------------------------------ biudžetas
def _ledger():
    try:
        return json.load(open(LEDGER))
    except (FileNotFoundError, ValueError):
        return []


def month_spend(month):
    return sum(x.get("cost_usd", 0) for x in _ledger() if x.get("month") == month)


def price_for(model, prompt_tokens):
    pin, pout = PRICES.get(model, (None, None))
    if model in LONG_PRICES and prompt_tokens > LONG_PRICES[model][0]:
        pin, pout = LONG_PRICES[model][1:]
    return pin, pout


def estimate_cost(model, prompt_chars, max_output_tokens):
    pin, pout = price_for(model, prompt_chars / 3.5)
    if pin is None:
        return None
    return prompt_chars / 3.5 / 1e6 * pin + max_output_tokens / 1e6 * pout


def record_usage(entry):
    L = _ledger()
    L.append(entry)
    os.makedirs(os.path.dirname(LEDGER) or ".", exist_ok=True)
    with open(LEDGER, "w") as fh:
        json.dump(L, fh, ensure_ascii=False, indent=1)


# ------------------------------------------------------------------ tiekėjai
def call(provider, model, pack, max_usd=0.25, max_output_tokens=25000, mock_response=None):
    """Grąžina (atsakymo tekstas, naudojimo įrašas). provider: mock (testams) | openai."""
    if provider == "mock":
        return mock_response, {"provider": "mock", "model": model, "cost_usd": 0.0}
    if provider not in ("openai", "anthropic"):
        raise ValueError(f"nežinomas tiekėjas {provider}")
    env = "OPENAI_API_KEY" if provider == "openai" else "ANTHROPIC_API_KEY"
    key = os.getenv(env)
    if not key:
        raise RuntimeError(f"{env} nenustatytas – AI žingsnis negalimas (raktas niekada nespausdinamas)")
    est = estimate_cost(model, len(SYSTEM) + len(pack), max_output_tokens)
    month = dt.date.today().strftime("%Y-%m")
    if est is None:
        raise RuntimeError(f"nežinoma modelio {model} kaina – kvietimas neleidžiamas")
    if est > max_usd:
        raise RuntimeError(f"įvertis {est:.4f} $ > vieno kvietimo limitas {max_usd} $")
    if month_spend(month) + est > MONTHLY_CAP_USD:
        raise RuntimeError(f"mėnesio AI biudžetas ({MONTHLY_CAP_USD} $) būtų viršytas")
    import requests
    if provider == "anthropic":
        return _call_anthropic(requests, key, model, pack, max_output_tokens, est, month)
    body = {"model": model, "reasoning_effort": "medium", "max_completion_tokens": max_output_tokens,
            "response_format": {"type": "json_schema", "json_schema": {"name": "research", "strict": True, "schema": output_schema()}},
            "messages": [{"role": "developer", "content": SYSTEM}, {"role": "user", "content": pack}]}
    r = requests.post("https://api.openai.com/v1/chat/completions", timeout=600, json=body,
                      headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    if not r.ok:
        raise RuntimeError(f"OpenAI {r.status_code}: {r.text[:200]}")
    j = r.json()
    u = j.get("usage") or {}
    pin, pout = PRICES[model]
    cost = u.get("prompt_tokens", 0) / 1e6 * pin + u.get("completion_tokens", 0) / 1e6 * pout
    usage = {"provider": "openai", "model": j.get("model", model), "month": month, "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
             "prompt_tokens": u.get("prompt_tokens"), "completion_tokens": u.get("completion_tokens"), "cost_usd": round(cost, 6), "estimate_usd": round(est, 6)}
    record_usage(usage)
    ch = j["choices"][0]
    usage["finish_reason"] = ch.get("finish_reason")
    if ch.get("finish_reason") == "length":
        raise RuntimeError("AI atsakymas nutrūko (pasiektas išvesties žetonų limitas) – ataskaita neužšaldoma")
    if (ch.get("message") or {}).get("refusal"):
        raise RuntimeError("AI atsisakė atsakyti: " + str(ch["message"]["refusal"])[:200])
    return ch["message"]["content"], usage


def _call_anthropic(requests, key, model, pack, max_output_tokens, est, month):
    """Claude Messages API su struktūrine išvestimi (output_config.format = json_schema; ta pati schema kaip OpenAI).
    Pirma versija naudojo įrankį (tool_choice) – Claude grąžino įdėtą objektą kaip tekstą, scenarijai buvo prarasti."""
    body = {"model": model, "max_tokens": min(max_output_tokens, 32000), "system": SYSTEM,
            "output_config": {"format": {"type": "json_schema", "schema": output_schema_flat()}},
            "messages": [{"role": "user", "content": pack}]}
    r = requests.post("https://api.anthropic.com/v1/messages", timeout=600, json=body,
                      headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    if not r.ok:
        raise RuntimeError(f"Anthropic {r.status_code}: {r.text[:200]}")
    j = r.json()
    u = j.get("usage") or {}
    pin, pout = price_for(model, u.get("input_tokens", 0))
    cost = u.get("input_tokens", 0) / 1e6 * pin + u.get("output_tokens", 0) / 1e6 * pout
    usage = {"provider": "anthropic", "model": j.get("model", model), "month": month, "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
             "prompt_tokens": u.get("input_tokens"), "completion_tokens": u.get("output_tokens"), "cost_usd": round(cost, 6), "estimate_usd": round(est, 6),
             "finish_reason": j.get("stop_reason")}
    record_usage(usage)
    if j.get("stop_reason") == "max_tokens":
        raise RuntimeError("AI atsakymas nutrūko (pasiektas išvesties žetonų limitas) – ataskaita neužšaldoma")
    if j.get("stop_reason") == "refusal":
        raise RuntimeError("AI atsisakė atsakyti (refusal) – ataskaita neužšaldoma")
    text = "".join(b.get("text", "") for b in j.get("content") or [] if b.get("type") == "text")
    if not text.strip():
        raise RuntimeError("Anthropic atsakyme nėra teksto (JSON)")
    return text, usage                     # plokščias JSON; validate_ai jį paverčia įprasta struktūra


# ------------------------------------------------------------------ atsakymo tikrinimas ir sujungimas
# Skaičius: tarpas leidžiamas tik kaip tūkstančių skirtukas (1 201 147 000); „11, 2026“ – du skaičiai, ne vienas.
NUM_RE = re.compile(r"(?<![\w.,])([-−]?\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?:,\d+)?|[-−]?\d+(?:[.,]\d+)*)\s*(%|proc|mlrd|mln|tūkst|billion|million|thousand|bn\b)?", re.I)
DATE_RE = re.compile(r"(?<!\d)((?:19|20)\d{2}-(?:0[1-9]|1[0-2])(?:-(?:0[1-9]|[12]\d|3[01]))?)(?!\d)")
DURATION_RE = re.compile(r"(?<![\d.,])\d{1,2}\s*(mėn\w*|metų|metus|months?|years?)\b", re.I)
RANGE_GAP = re.compile(r"^\s*(iki|–|—|-|ir|bei|and|to|→)?\s*$", re.I)
SCALE = {"mlrd": 1e9, "billion": 1e9, "bn": 1e9, "mln": 1e6, "million": 1e6, "tūkst": 1e3, "thousand": 1e3}   # be „m“: lietuviškai „2025 m.“ – metai


def _readings_ex(t):
    """Galimi skaičiaus perskaitymai su parašytų dešimtainių skaitmenų skaičiumi: „646,875“ gali būti 646 875 (tūkstančių
    skirtukas, 0 skaitmenų) arba 646,875 (dešimtainis kablelis, 3 skaitmenys)."""
    t = t.replace("−", "-").replace(" ", "").replace("\u00a0", "").replace("\u202f", "")
    outs = set()
    if t.count(",") == 1 and "." not in t:
        outs.add((t.replace(",", "."), len(t.split(",")[1])))      # lietuviškas dešimtainis kablelis
        if len(t.split(",")[1]) == 3:
            outs.add((t.replace(",", ""), 0))                       # arba tūkstančių skirtukas
    else:
        x = t.replace(",", "")
        outs.add((x, len(x.split(".")[1]) if x.count(".") == 1 else 0))
    vals = []
    for x, d in sorted(outs):
        try:
            vals.append((float(x), d))
        except ValueError:
            pass
    return vals


def _readings(t):
    return [v for v, _ in _readings_ex(t)]


def _numbers_tol(s):
    """[(perskaitymai, ar procentas, apvalinimo tolerancijos)]. Tolerancija – pusė paskutinio parašyto skaitmens vieneto
    (su masteliu): „84,5 %“ → ±0,05 p. p., „48 mlrd.“ → ±0,5 mlrd. ISO datos neskaitomos kaip skaičiai. Intervale
    „nuo 469,32 iki 343,34 mlrd.“ mastelis taikomas ir pirmam skaičiui (kaip papildomas perskaitymas)."""
    s = DATE_RE.sub(" ", s or "")
    ms = list(NUM_RE.finditer(s))
    out = []
    for k, m in enumerate(ms):
        rs = _readings_ex(m.group(1))
        if not rs:
            continue
        vals, tols = [v for v, _ in rs], [0.5 * 10 ** -d for _, d in rs]
        u = (m.group(2) or "").lower().rstrip(".")
        if not u and k + 1 < len(ms) and ms[k + 1].group(2) and RANGE_GAP.match(s[m.end():ms[k + 1].start()]):
            nu = ms[k + 1].group(2).lower().rstrip(".")
            if nu in ("%", "proc"):
                out.append(([v / 100 for v in vals], True, [t / 100 for t in tols]))
                continue
            vals, tols = vals + [v * SCALE.get(nu, 1) for v in vals], tols + [t * SCALE.get(nu, 1) for t in tols]
        if u in ("%", "proc"):
            out.append(([v / 100 for v in vals], True, [t / 100 for t in tols]))
        else:
            out.append(([v * SCALE.get(u, 1) for v in vals], False, [t * SCALE.get(u, 1) for t in tols]))
    return out


def _numbers(s):
    """[(perskaitymų sąrašas, ar procentas)] su masteliu pagal žodį po skaičiaus (mln., billion, % ...)."""
    return [(v, p) for v, p, _ in _numbers_tol(s)]


MONTHS = {"sausio": 1, "vasario": 2, "kovo": 3, "balandžio": 4, "gegužės": 5, "birželio": 6, "liepos": 7, "rugpjūčio": 8, "rugsėjo": 9,
          "spalio": 10, "lapkričio": 11, "gruodžio": 12, "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
          "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12}
WORD_DATE_RE = re.compile(r"\b(" + "|".join(MONTHS) + r")\s+(\d{1,2})(?:\s*d\.)?(?!\d)(?:,?\s+((?:19|20)\d{2})\b)?", re.I)
PART_DATE_RE = re.compile(r"--(\d{2})-(\d{2})")
YEAR_ANY = re.compile(r"\b((?:19|20)\d{2})\b")


def normalize_word_dates(text):
    """„2026 m. kovo 10“, „kovo 10, birželio 4 ir rugsėjo 23 dienomis“, „March 10, 2026“ → ISO datos (2026-03-10), kad būtų tikrinamos
    kaip datos, o ne kaip skaičiai. Metai – po datos (angl.) arba artimiausi prieš ją tame pačiame sakinyje; nežinomi – „--03-10“."""
    out, last = [], 0
    for sent_start, sent in _sentences(text or ""):
        for m in WORD_DATE_RE.finditer(sent):
            mon, day = MONTHS[m.group(1).lower()], int(m.group(2))
            if not 1 <= day <= 31:
                continue
            yr = m.group(3)
            if not yr:
                prev = YEAR_ANY.findall(sent[:m.start()])
                yr = prev[-1] if prev else None
            iso = f"{yr}-{mon:02d}-{day:02d}" if yr else f"--{mon:02d}-{day:02d}"
            a, b = sent_start + m.start(), sent_start + m.end()
            out.append(text[last:a] + iso)
            last = b
    out.append((text or "")[last:])
    return "".join(out)


def _sentences(text):
    pos = 0
    for part in re.split(r"(?<=[.!?])\s+(?=[A-ZĄČĘĖĮŠŲŪŽ])", text):
        i = text.find(part, pos)
        yield i, part
        pos = i + len(part)


def dates_supported(text, evidence_texts, allowed=()):
    """Kiekviena data teiginyje (ISO 2025-12-11 / 2026-11 arba žodžiais „kovo 10“) turi būti įrodymuose arba tarp leidžiamų (tyrimo data)."""
    text = normalize_word_dates(text or "")
    have = set(allowed)
    for t in evidence_texts:
        have.update(DATE_RE.findall(t or ""))
    have.update({d[:7] for d in list(have)})
    md = {d[5:10] for d in have if len(d) == 10}
    return all(d in have for d in DATE_RE.findall(text)) and all(f"{a}-{b}" in md for a, b in PART_DATE_RE.findall(text))


def numbers_supported(text, evidence_texts, allowed_dates=(), dm_values=()):
    """Kiekvienas teiginio skaičius (išskyrus metus ir mažus sveikus skaičius ≤ 10) turi atitikti įrodymų skaičių
    (leidžiamas apvalinimas iki 1 %; procentai lyginami ir su dalimis, pvz. 23 % = 0,23) ARBA – jei teiginys cituoja
    išvestinius rodiklius – vieno iš jų reikšmę apvalinimo tikslumu (pusė paskutinio parašyto skaitmens).
    ISO datos – turi būti įrodymuose."""
    if not dates_supported(text, evidence_texts, allowed_dates):
        return False
    text = PART_DATE_RE.sub(" ", normalize_word_dates(text or ""))   # datos jau patikrintos – dienos nebeskaitomos kaip skaičiai
    text = DURATION_RE.sub(" ", text)              # „per 12 mėnesių“, „3 metų“ – laikotarpio aprašas, ne duomuo
    have = [abs(v) for t in evidence_texts for vs, _ in _numbers(t) for v in vs]
    dms = [abs(d) for d in dm_values if d is not None]
    for vs, is_pct, tols in _numbers_tol(text):
        if not is_pct and any(float(v).is_integer() and (abs(v) <= 10 or 1900 <= abs(v) <= 2100) for v in vs):
            continue
        cands = [abs(v) for v in vs] + ([abs(v) * 100 for v in vs] if is_pct else [])
        # sveikas skaičius < 1000 (pvz., dokumentų skaičius) – leidžiama tik apvalinimo paklaida 0,5, ne 1 %
        if any(abs(h - c) <= (0.5 if float(c).is_integer() and c < 1000 else 0.01 * max(c, 1e-12) + 1e-12) for h in have for c in cands):
            continue
        if any(abs(abs(v) - d) <= t + 1e-12 for v, t in zip(vs, tols) for d in dms):
            continue
        return False
    return True


def _coerce_tree(x, depth=0):
    """Kai kurie modeliai įdėtus objektus grąžina kaip JSON tekstą („{...}“). Toks tekstas iššifruojamas;
    jei nepavyksta – paliekamas, o netinkamo tipo laukai vėliau atmetami (ne nulūžtama)."""
    if depth > 6:
        return x
    if isinstance(x, str) and x.strip()[:1] in "{[":
        try:
            x = json.loads(x)
        except ValueError:
            return x
    if isinstance(x, dict):
        return {k: _coerce_tree(v, depth + 1) for k, v in x.items()}
    if isinstance(x, list):
        return [_coerce_tree(v, depth + 1) for v in x]
    return x


def _d(x):
    return x if isinstance(x, dict) else {}


def _l(x):
    return x if isinstance(x, list) else []


MISSING_RE = re.compile(r"(nėra|nepateikt|trūksta|nežinom|neįtraukt|unavailable|not available|missing|no data)", re.I)
# Tik konkrečios frazės apie rinkos kainą ir vertinimo daugiklius (ne „savikaina“, „kainodara“, „uždarymo kaina“ kontekste).
TOPIC_RE = {"market_price": re.compile(r"(akcijos kain|rinkos kain|kainos duomen|kainų duomen|kotiruot|market price|share price|stock price|"
                                       r"price data|kapitalizacij|market cap|vertinimo (rodikl|daugikl)|valuation (data|metric|multiple)|"
                                       r"\bP/S\b|\bP/E\b|\bEV/)", re.I),
            "annual_report_text": re.compile(r"(10-K tekst|metinės ataskaitos tekst|annual report text)", re.I)}
NERA_MISSING = re.compile(r"\s*($|[.,;:)!?]|(įtraukt|pateikt|prieinam|pakete|šiame|duomen|informacij|nurodyt|apskaičiuot)\w*)", re.I)
SENT_SPLIT = re.compile(r"(?<=[.!?;])\s+")
NEAR = 30        # „duomenų nėra“ turi būti šalia temos frazės (simbolių), ne bet kur sakinyje


def contradicts_availability(text, avail):
    """Teiginys, kad duomenų nėra, nors paketas juos turi. Tikrinama sakinio lygiu: trūkumo žodis turi būti
    ≤ 30 simbolių nuo konkrečios temos frazės (pvz., „kainos duomenų nėra“, „P/E nėra įtrauktas“)."""
    have = {"market_price": bool(avail.get("market_price") and avail.get("valuation_metrics_computed")),
            "annual_report_text": bool(any((avail.get("annual_report_text") or {}).values())
                                       if isinstance(avail.get("annual_report_text"), dict) else avail.get("annual_report_text"))}
    for sent in SENT_SPLIT.split(text or ""):
        # „nėra“ – trūkumas tik kai po jo skyryba/pabaiga arba žodis apie duomenis; „P/E nėra prasmingas“ – ne trūkumas
        miss = [m.span() for m in MISSING_RE.finditer(sent)
                if m.group(1).lower() != "nėra" or NERA_MISSING.match(sent[m.end():])]
        if not miss:
            continue
        for key, rx in TOPIC_RE.items():
            if not have[key]:
                continue
            for t in rx.finditer(sent):
                if any(max(a, t.start()) - min(b, t.end()) <= NEAR for a, b in miss):
                    return True
    return False


# ---------------------------------------------------------------- krypties patikra („augo“ / „krito“ prieš skaičius)
# Vardininko formos (veiksnys), kad „pajamų kokybė pagerėjo“ nebūtų laikoma pajamų augimu. sign = -1: nuostolis (mažėja → rodiklis kyla).
DIR_METRICS = [
    (r"(bendrasis|bruto) pelnas", "gross_profit", 1), (r"(bendrasis|bruto) nuostolis", "gross_profit", -1),
    (r"veiklos pelnas", "operating_income", 1), (r"veiklos nuostolis", "operating_income", -1),
    (r"grynasis pelnas", "net_income", 1), (r"grynasis nuostolis", "net_income", -1),
    (r"(pinigų srautai|pinigų srautas) iš veiklos|veiklos pinigų srautai?", "cfo", 1),
    (r"laisvasis pinigų srautas|\bFCF\b", "fcf", 1), (r"kapitalo (investicijos|išlaidos)|\bcapex\b", "capex", 1),
    (r"nusidėvėjimas( ir amortizacija)?", "da", 1), (r"(pardavimų |pardavimo )?savikaina", "cogs", 1),
    (r"nuosavas kapitalas", "equity", 1), (r"pinigų likutis|\bpinigai\b", "cash", 1), (r"ilgalaikė skola", "lt_debt", 1),
    (r"trumpalaikė skola", "cur_debt", 1), (r"trumpalaikis turtas", "assets_cur", 1), (r"trumpalaikiai įsipareigojimai", "liab_cur", 1),
    (r"(akcijų )?supirkimai", "buybacks", 1), (r"(išmokėti )?dividendai", "dividends", 1), (r"įsigijimų išlaidos|\bįsigijimai", "acquisitions", 1),
    (r"akcijomis (grįstas|grindžiamas) atlygis", "sbc", 1), (r"\bpajamos\b", "revenue", 1),
    (r"(bendroji|bruto) marža", "gross_margin", 1), (r"veiklos marža", "operating_margin", 1), (r"grynoji marža", "net_margin", 1),
    (r"fcf marža", "fcf_margin", 1), (r"koreguotas fcf", "fcf_minus_sbc", 1), (r"akcininkams grąžint\w* (sumos|lėšos)", "shareholder_returns", 1)]
GENITIVE = [(r"pajamų", "revenue"), (r"(bendrojo|bruto) pelno", "gross_profit"), (r"veiklos pelno", "operating_income"),
            (r"grynojo pelno", "net_income"), (r"laisvojo pinigų srauto", "fcf")]
NO_QUALITY = {"cogs", "lt_debt", "cur_debt", "liab_cur", "capex", "da", "sbc", "buybacks", "dividends", "acquisitions"}
UP_RE = re.compile(r"^(ne)?(išaugo|augo|padidėjo|didėjo|pakilo|kilo|didesn\w*|increased|grew|rose)$|^(ne)?(pagerėjo|improved)$", re.I)
DOWN_RE = re.compile(r"^(ne)?(sumažėjo|mažėjo|krito|nukrito|susitraukė|smuko|siaurėjo|susiaurėjo|mažesn\w*|decreased|declined|fell)$|^(ne)?(pablogėjo)$", re.I)
CLAUSE_SPLIT = re.compile(r"[,;:!?()]|\.(?=\s+[A-ZĄČĘĖĮŠŲŪŽ]|\s*$)|\s(?:o|bet|tačiau|nors|kai|nes|todėl|kadangi|jei|jeigu|whereas|but|while)\s")
YEAR_RE = re.compile(r"\b(19|20)\d{2}\b")


DM_DIR_KEYS = ("fcf", "shareholder_returns", "fcf_minus_sbc", "gross_margin", "operating_margin", "net_margin", "fcf_margin")


def _det_values(report):
    v = {c["metric"]: c.get("value") for c in report["claims"] if c.get("origin") == "deterministic" and c.get("metric") and c.get("value") is not None}
    for key in DM_DIR_KEYS:                            # du laikotarpiai iš išvestinių rodiklių (jei yra) – pakeičia vieno laikotarpio senąsias reikšmes
        ds = sorted((d for d in report.get("derived_metrics") or [] if d["metric_id"].startswith(f"DM-{key}-") and d["status"] == "ok"),
                    key=lambda d: d["metric_id"])
        if len(ds) >= 2:
            v[key], v[key + "_prev"] = ds[-1]["value"], ds[-2]["value"]
    yrs = {str(c.get("period") or "")[:4] for c in report["claims"] if c.get("origin") == "deterministic" and c.get("metric") in ("revenue", "revenue_prev")}
    return v, yrs


def _direction_word(tok):
    """(+1 auga / −1 mažėja / None, ar paneigta „neaugo“, ar kokybinis žodis „pagerėjo/pablogėjo“)."""
    for rx, d in ((UP_RE, 1), (DOWN_RE, -1)):
        m = rx.match(tok)
        if m:
            return d, bool(m.group(1) or m.group(3)), m.group(4) is not None
    return None, False, False


def direction_conflicts(text, report):
    """Teiginio krypties žodžiai („pajamos augo“, „bendrasis pelnas sumažėjo“, „be bruto pelno augimo“), kurie prieštarauja
    deterministinėms reikšmėms (dabartiniai prieš ankstesnius metus). Tikrinama tik praeities veiksmažodžiams; jei sakinyje
    minimi kiti metai nei du turimi – praleidžiama. Pokytis < 1 % laikomas nepakitusiu (neprieštarauja)."""
    vals, yrs = _det_values(report)
    out = []

    def check(metric, asserted, negated, label):
        cur, prev = vals.get(metric), vals.get(metric + "_prev")
        if cur is None or prev is None:
            return
        rel = (cur - prev) / max(abs(prev), 1.0)
        if abs(rel) < 0.01:
            return
        actual = 1 if rel > 0 else -1
        if (not negated and asserted != actual) or (negated and asserted == actual):
            out.append(f"kryptis prieštarauja duomenims: „{label}“ – iš tikrųjų {'padidėjo' if actual > 0 else 'sumažėjo'} "
                       f"({prev:,.0f} → {cur:,.0f})".replace(",", " "))

    for clause in CLAUSE_SPLIT.split(text or ""):
        if not clause or (set(YEAR_RE.findall(clause)) and {m.group(0) for m in YEAR_RE.finditer(clause)} - yrs):
            continue
        low = clause.lower()
        for rx, metric, sign in DIR_METRICS:
            for m in re.finditer(rx, low):
                toks = low[m.end():].split()[:6]
                for t in toks:
                    d, neg, quality = _direction_word(t.strip("„“\"'"))
                    if d is None:
                        continue
                    if not (quality and metric in NO_QUALITY):
                        check(metric, d * sign, neg, (clause.strip()[:80]))
                    break
        for rx, metric in GENITIVE:                       # „be bruto pelno augimo“ → teigiama, kad neaugo
            for m in re.finditer(r"\bbe\s+" + rx + r"\s+(augimo|padidėjimo|pagerėjimo)", low):
                check(metric, 1, True, clause.strip()[:80])
    return list(dict.fromkeys(out))


def duplicates_deterministic(text, det_texts):
    """AI „faktas“, kurio visi reikšmingi skaičiai jau yra deterministiniuose teiginiuose (tik pakartojimas)."""
    nums = [vs for vs, _ in _numbers(text) if not any(float(v).is_integer() and (abs(v) <= 10 or 1900 <= abs(v) <= 2100) for v in vs)]
    if not nums:
        return False
    return numbers_supported(text, det_texts)


# Aiškinimas, kodėl rodiklis neapskaičiuojamas / neprieinamas (LT ir EN). Tik leidžia cituoti NEPRIEINAMĄ rodiklį – jo reikšmės nėra,
# todėl jokio skaičiaus jis nepagrindžia (skaičių patikra nesikeičia).
EXPLAIN_NA_RE = re.compile(
    r"(neprasming|nėra prasming|neturi prasmės|neapibrėžt|neigiam\w* baz|klaidinan|neprieinam|nepasiekiam|"
    r"(negalima|neįmanoma|nepavyksta)\s+(jo\s+|jos\s+|šio\s+\w+\s+)?(apskaičiuoti|skaičiuoti|nustatyti|įvertinti|išvesti)|"
    r"negali\s+būti\s+(apskaičiuot|skaičiuoj|nustatyt|įvertint)\w*|neapskaičiuo\w*|neskaičiuo\w*|"
    r"nėra\s+(pateikt|apskaičiuot|duomenų|įvesties|žinom)\w*|nepateikt\w*|nėra\s+\w+\s+duomenų|trūksta\s+\w+|"
    r"not\s+meaningful|undefined|negative\s+base|unavailable|not\s+available|cannot\s+be\s+(calculated|computed|determined)|"
    r"can't\s+be\s+(calculated|computed)|could\s+not\s+be\s+(calculated|computed)|not\s+(reported|provided|disclosed)|missing\s+(input|data))",
    re.I)


def dm_value_in_text(text, d):
    """Ar išvestinio rodiklio reikšmė parašyta tekste (apvalinimo tikslumu; ženklas gali būti išreikštas žodžiu „sumažėjo“)."""
    t = PART_DATE_RE.sub(" ", normalize_word_dates(text or ""))
    kind, v = d.get("kind"), abs(d["value"])
    # (ar teksto skaičius – procentas, lyginama reikšmė): p. p. rašomi be „%“ (×100); kartotiniai – be „%“
    want = {"ratio": [(True, v)], "pct_change": [(True, v)], "pp_change": [(False, v * 100), (True, v)],
            "multiple": [(False, v)]}.get(kind, [(False, v)])
    for vs, is_pct, tols in _numbers_tol(t):
        for p_, target in want:
            if is_pct == p_ and any(abs(abs(x) - target) <= tol + 1e-12 for x, tol in zip(vs, tols)):
                return True
    return False


def _dm_number_values(d):
    """Skaičiai, kuriuos teiginio tekste gali pagrįsti cituotas rodiklis (p. p. – ir ×100 forma)."""
    return [d["value"], d["value"] * 100] if d.get("kind") == "pp_change" else [d["value"]]


def derived_problems(dmids, category, dms, dm_bad, ev, text=""):
    """Išvestinių rodiklių citavimo taisyklės (validatorius 1.4):
    ID egzistuoja; prieinamas rodiklis – pakartojamas, jo įvesčių įrodymai ataskaitoje ir jo REIKŠMĖ PARAŠYTA tekste;
    neprieinamą galima cituoti tik aiškinant, kodėl jis neprasmingas (be reikšmės); VERIFIED_FACT išvestinių rodiklių necituoja."""
    P = []
    for x in dmids:
        d = dms.get(x)
        if d is None:
            P.append(f"nežinomas išvestinis rodiklis {x}")
        elif d.get("status") != "ok":
            if not EXPLAIN_NA_RE.search(text or ""):
                P.append(f"išvestinis rodiklis {x} neprieinamas: {d.get('reason')} (cituoti galima tik aiškinant, kodėl jis neprasmingas)")
        elif x in dm_bad:
            P.append(f"išvestinis rodiklis {x} nepakartojamas: {dm_bad[x]}")
        elif [e for e in d.get("input_evidence_ids") or [] if e not in ev]:
            P.append(f"išvestinio rodiklio {x} įvesčių įrodymų nėra")
        elif not dm_value_in_text(text, d):
            P.append(f"cituojamas {x}, bet jo reikšmė ({d.get('display')}) tekste nenurodyta")
    if dmids and category == "VERIFIED_FACT":
        P.append("išvestinis rodiklis nėra tiesioginis SEC faktas – turi būti ANALYST_INTERPRETATION")
    return P


# ---------------------------------------------------------------- žodinių palyginimų patikra pagal apskaičiuotus rodiklius
CMP_STEMS = [(r"laisv\w* pinigų sraut\w*|\bfcf\b", "fcf"), (r"pinigų sraut\w* iš veiklos|veiklos pinigų sraut\w*", "cfo"),
             (r"\bpajam(os|ų|oms|as|omis)\b", "revenue"), (r"savikain\w*", "cogs"), (r"bendr\w* pel\w*|bruto pel\w*", "gross_profit"),
             (r"veiklos pel\w*|veiklos nuostol\w*", "operating_income"), (r"gryn\w* pel\w*|gryn\w* nuostol\w*", "net_income"),
             (r"kapitalo investicij\w*|\bcapex\b", "capex"), (r"nusidėvėjim\w*", "da"), (r"akcijomis (atlygint|grįst|grindžiam)\w*|\bsbc\b", "sbc"),
             (r"supirkim\w*", "buybacks"), (r"dividend\w*", "dividends"), (r"įsigijim\w*", "acquisitions"),
             (r"trumpalaik\w* įsipareigojim\w*", "liab_cur"), (r"trumpalaik\w* turt\w*", "assets_cur"), (r"nuosav\w* kapital\w*", "equity"),
             (r"pinigų likut\w*|\bpinigai\b", "cash"), (r"ilgalaik\w* skol\w*", "lt_debt"), (r"trumpalaik\w* skol\w*", "cur_debt")]
BIGGER = re.compile(r"\b(labiau|daugiau|greičiau|sparčiau|stipriau)\b", re.I)
SMALLER = re.compile(r"\b(lėčiau|mažiau|silpniau)\b", re.I)
RET_RE = re.compile(r"(grąžin\w*|išmok\w* akcininkams|akcininkams išmok\w*|shareholder returns)", re.I)
EXCEED_RE = re.compile(r"\b(viršijo|viršija|didesn\w* (nei|už)|exceeded)\b", re.I)
BELOW_RE = re.compile(r"\b(neviršijo|neviršija|nesiekė|mažesn\w* (nei|už)|tilpo|buvo padengt\w*)\b", re.I)
TGT = [(re.compile(r"(laisv\w* pinigų sraut\w*|\bfcf\b)", re.I), "returns_to_fcf"),
       (re.compile(r"(gryn\w* pel\w*|\bpelno\b|\bpelną\b|net income)", re.I), "returns_to_net_income")]
CLAUSE_CMP = re.compile(r",\s*(?=o\b|bet\b|tačiau\b|nors\b)|;")


def _dm_period(report, key, year=None):
    """Išvestinio rodiklio (vieno laikotarpio) reikšmė: nurodytų metų arba naujausia."""
    ds = [d for d in report.get("derived_metrics") or [] if d["metric_id"].startswith(f"DM-{key}-") and d["status"] == "ok"]
    if year:
        ds = [d for d in ds if d["metric_id"][-10:-6] == str(year)] or []
    return max(ds, key=lambda d: d["metric_id"]) if ds else None


def _dm_change(report, kind, metric):
    ds = [d for d in report.get("derived_metrics") or [] if d["metric_id"].startswith(f"DM-chg_{kind}_{metric}-") and d["status"] == "ok"]
    return max(ds, key=lambda d: d["metric_id"]) if ds else None


def comparison_conflicts(text, report, dmids=()):
    """Žodiniai palyginimai, prieštaraujantys apskaičiuotiems rodikliams:
    (1) „akcininkams grąžinta … viršijo grynąjį pelną / FCF“ ↔ santykis > 100 % (arba < 100 % – „buvo mažesni už“);
    (2) „X mažėjo labiau / augo greičiau nei Y“ ↔ |pokytis X| > |pokytis Y| (cituota rūšis: % ar absoliutus; jei necituota –
        prieštaravimas tik kai abi rūšys prieštarauja)."""
    out = []
    for sent in re.split(r"(?<=[.!?])\s+(?=[A-ZĄČĘĖĮŠŲŪŽ])", text or ""):
        # (1) grąžinimai prieš pelną / FCF
        year = None
        has_ret = bool(RET_RE.search(sent))
        for cl in CLAUSE_CMP.split(sent):
            ys = YEAR_ANY.findall(cl)
            year = ys[-1] if ys else year
            if not has_ret:                                   # sakinyje kalbama apie akcininkams grąžintas sumas
                continue
            for rx, want in ((BELOW_RE, -1), (EXCEED_RE, 1)):
                m = rx.search(cl)
                if not m:
                    continue
                tg = [(t.search(cl, m.end()), key) for t, key in TGT]
                tg = [(x.start(), key) for x, key in tg if x]
                if not tg:
                    break
                key = min(tg)[1]
                d = _dm_period(report, key, year)
                if d is not None and ((want == 1 and d["value"] <= 1) or (want == -1 and d["value"] >= 1)):
                    out.append(f"palyginimas prieštarauja apskaičiuotam rodikliui: „{cl.strip()[:70]}“ – {d['name']} = {d['display']} "
                               f"({d['metric_id']})")
                break
        # (2) „labiau / greičiau nei“
        low = sent.lower()
        ments = sorted({(m.start(), key) for rx, key in CMP_STEMS for m in re.finditer(rx, low)})
        for rx, bigger in ((BIGGER, True), (SMALLER, False)):
            for m in rx.finditer(low):
                if re.match(r"\s+(nei|už)\s+\d", low[m.end():]) or re.match(r"\s+neigiam", low[m.end():]):
                    continue                                   # „daugiau nei 74 000“, „mažiau neigiamas“ – ne rodiklių palyginimas
                before = [k for p_, k in ments if p_ < m.start()]
                if not before:
                    continue
                subj = before[-1]
                nxt = re.match(r"\s+(nei|už)\s+(\w+\s+){0,2}", low[m.end():])
                after = [k for p_, k in ments if p_ > m.end() and (nxt and p_ <= m.end() + len(nxt.group(0)) + 2)]
                other = after[0] if after else next((k for k in before[:-1] if k != subj), None)
                if other is None or other == subj:
                    continue
                cited = {x.split("-")[1].split("_", 2)[1] for x in dmids if x.startswith(f"DM-chg_") and x.split("-")[1].endswith("_" + subj)}
                kinds = [k for k in ("pct", "abs") if k in cited] or ["pct", "abs"]
                verdicts = []
                for k in kinds:
                    a, b = _dm_change(report, k, subj), _dm_change(report, k, other)
                    if a is None or b is None:
                        continue
                    ok = abs(a["value"]) > abs(b["value"]) if bigger else abs(a["value"]) < abs(b["value"])
                    verdicts.append((ok, a, b))
                if verdicts and not any(v[0] for v in verdicts):
                    _, a, b = verdicts[0]
                    out.append(f"palyginimas prieštarauja apskaičiuotiems rodikliams: „{sent.strip()[:70]}“ – {a['name']} {a['display']}, "
                               f"{b['name']} {b['display']}")
    return list(dict.fromkeys(out))


def validate_ai(raw_text, report):
    """AI atsakymas → (priimti teiginiai, atmesti teiginiai su priežastimis, scenarijai, paneigimas, klausimai, konfliktai).
    Neteisingas JSON → ValueError."""
    try:
        out = json.loads(raw_text)
    except (TypeError, ValueError) as e:
        raise ValueError(f"AI atsakymas – neteisingas JSON: {e}") from None
    if isinstance(out, dict) and "claims" in out and "sections" not in out:
        out = json.loads(flat_to_nested(raw_text))           # plokščia schema (Claude)
    if not isinstance(out, dict) or "sections" not in out:
        raise ValueError("AI atsakymas neatitinka schemos (nėra sections)")
    out = _coerce_tree(out)
    if not isinstance(out.get("sections"), dict):
        raise ValueError("AI atsakymas neatitinka schemos (sections nėra objektas)")
    ev = {e["evidence_id"]: e for e in report["evidence"]}
    src = {s["source_id"]: s for s in report["sources"]}
    rd = report["meta"]["research_date"]
    acc, rej = [], []
    statuses = {}
    det_texts = [c["text"] for c in report["claims"] if c.get("origin") == "deterministic"]
    avail = available_data(report)
    rd_dates = (rd, rd[:7])
    dms = {d["metric_id"]: d for d in report.get("derived_metrics") or []}
    dm_bad = DV.verify(report)                           # pakartotinis skaičiavimas – nesutampantys rodikliai nenaudojami
    for sec, body in _d(out.get("sections")).items():
        body = _d(body)
        if sec not in AI_SECTIONS:
            rej.append({"section": sec, "reason": "skyrius neleidžiamas AI"})
            continue
        statuses[sec] = body.get("status")
        for c in _l(body.get("claims")):
            if not isinstance(c, dict):
                rej.append({"section": sec, "text": str(c)[:200], "category": None, "evidence_ids": [], "origin": "ai", "problems": ["netinkamas teiginio formatas"]})
                continue
            cl = {"section": sec, "text": c.get("text", ""), "category": c.get("category"), "evidence_ids": list(c.get("evidence_ids") or []), "origin": "ai"}
            dmids = [str(x) for x in _l(c.get("derived_metric_ids"))]
            prob = SC.claim_problems(cl, ev, src, rd)
            prob += derived_problems(dmids, cl["category"], dms, dm_bad, ev, cl["text"])
            dm_vals = [v for x in dmids if x in dms and dms[x].get("status") == "ok"
                       and not derived_problems([x], "ANALYST_INTERPRETATION", dms, dm_bad, ev, cl["text"]) for v in _dm_number_values(dms[x])]
            texts = [ev[e]["excerpt_or_data"] if isinstance(ev[e]["excerpt_or_data"], str) else json.dumps(ev[e]["excerpt_or_data"])
                     for e in cl["evidence_ids"] if e in ev]
            if not prob and cl["category"] == "VERIFIED_FACT" and not numbers_supported(cl["text"], texts, rd_dates):
                prob.append("VERIFIED_FACT skaičiai ar datos nerasti nurodytuose įrodymuose – atmesta (nepakeliama į faktą)")
            elif not prob and cl["category"] in ("MANAGEMENT_CLAIM", "ANALYST_INTERPRETATION") and not numbers_supported(cl["text"], texts + det_texts, rd_dates,
                                                                                                                    dm_vals):
                prob.append("skaičiai ar datos nerasti nei įrodymuose, nei deterministiniuose teiginiuose, nei cituotuose išvestiniuose rodikliuose"
                            if dmids else "skaičiai ar datos nerasti nei įrodymuose, nei deterministiniuose teiginiuose – atmesta")
            if not prob and cl["category"] in ("VERIFIED_FACT", "ANALYST_INTERPRETATION", "AI_HYPOTHESIS"):
                prob += direction_conflicts(cl["text"], report) + comparison_conflicts(cl["text"], report, dmids)
            if not prob and cl["category"] == "VERIFIED_FACT" and duplicates_deterministic(cl["text"], det_texts):
                prob.append("dublikatas: tik pakartoja deterministinius rodiklius (nepridedama analitinės vertės)")
            if not prob and contradicts_availability(cl["text"], avail):
                prob.append("prieštarauja turimiems duomenims: teigiama, kad duomenų nėra, nors jie pakete yra")
            if dmids:
                cl["derived_metric_ids"] = dmids
                if not prob:                                   # kilmė: išvestinio rodiklio įvesčių įrodymai pridedami prie teiginio
                    cl["evidence_ids"] = list(dict.fromkeys(cl["evidence_ids"] + [e for x in dmids for e in dms[x]["input_evidence_ids"]]))
            (rej if prob else acc).append({**cl, "problems": prob} if prob else cl)
    scen = {}
    for k, s in _d(out.get("scenarios")).items():
        s = _d(s)
        s = {f: [str(t) for t in _l(s.get(f))] for f in ("assumptions", "required_developments", "key_risks", "supporting_evidence_ids", "invalidated_if")}
        ids = [e for e in s.get("supporting_evidence_ids") or [] if e in ev]
        scen[k] = {**s, "supporting_evidence_ids": ids, "dropped_evidence_ids": [e for e in s.get("supporting_evidence_ids") or [] if e not in ev],
                   "category": "AI_HYPOTHESIS"}
        bad = [t for t in s.get("assumptions", []) + s.get("required_developments", []) if SC.forbidden_claim(t) or re.search(r"\d+\s?[x×]\b", t)]
        if bad:
            scen[k]["rejected_text"] = bad
            for f in ("assumptions", "required_developments"):
                scen[k][f] = [t for t in s.get(f, []) if t not in bad]
    inval = [{"condition": str(x.get("condition", "")), "evidence_ids": [e for e in _l(x.get("evidence_ids")) if e in ev]}
             for x in _l(out.get("invalidation")) if isinstance(x, dict) and str(x.get("condition", "")).strip()]
    confl = [{"description": str(x.get("description", "")), "evidence_ids": [e for e in _l(x.get("evidence_ids")) if e in ev]}
             for x in _l(out.get("conflicts")) if isinstance(x, dict)]
    return {"accepted": acc, "rejected": rej, "section_status": statuses, "scenarios": scen, "invalidation": inval,
            "unresolved": [q for q in _l(out.get("unresolved")) if isinstance(q, str) and not contradicts_availability(q, avail)],
            "dropped_unresolved": [q for q in _l(out.get("unresolved")) if isinstance(q, str) and contradicts_availability(q, avail)],
            "conflicts": confl}


def reclassify(claim, new_category, evidence_ids, report):
    """Vienintelis būdas pakeisti kategoriją. AI_HYPOTHESIS / ANALYST_INTERPRETATION → VERIFIED_FACT leidžiama TIK su
    pirminiais įrodymais, kuriuose yra visi teiginio skaičiai. Grąžina naują teiginį arba kelia ValueError."""
    ev = {e["evidence_id"]: e for e in report["evidence"]}
    src = {s["source_id"]: s for s in report["sources"]}
    c = {**claim, "category": new_category, "evidence_ids": list(evidence_ids)}
    p = SC.claim_problems(c, ev, src, report["meta"]["research_date"])
    if new_category == "VERIFIED_FACT" and not p:
        texts = [ev[e]["excerpt_or_data"] if isinstance(ev[e]["excerpt_or_data"], str) else json.dumps(ev[e]["excerpt_or_data"]) for e in evidence_ids]
        if not numbers_supported(c["text"], texts):
            p.append("skaičiai nerasti įrodymuose")
    if p:
        raise ValueError("perklasifikuoti negalima: " + "; ".join(p))
    c["reclassified_from"] = claim["category"]
    return c
