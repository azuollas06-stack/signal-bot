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

from . import schema as SC

PROMPT_VERSION = "research-prompt-1.1"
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
    supporting evidence_ids, what would invalidate them. No return figures."""

AI_SECTIONS = ("A", "B", "C", "D", "E", "F", "G", "H", "I", "L")   # 1.1: + E (finansų kokybė) ir H (vertinimas)


def output_schema():
    S = lambda props, req=None: {"type": "object", "additionalProperties": False, "required": req or list(props), "properties": props}
    st = {"type": "string"}
    arr = lambda x: {"type": "array", "items": x}
    claim = S({"text": st, "category": {"type": "string", "enum": list(SC.CATEGORIES)}, "evidence_ids": arr(st)})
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
              "claims": arr(S({"section": sec, "text": st, "category": {"type": "string", "enum": list(SC.CATEGORIES)}, "evidence_ids": arr(st)})),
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
                {k: c.get(k) for k in ("text", "category", "evidence_ids")})
    scen = {x.get("name"): {k: v for k, v in x.items() if k != "name"} for x in o.get("scenarios") or [] if isinstance(x, dict)}
    return json.dumps({"sections": secs, "scenarios": scen, "invalidation": o.get("invalidation") or [], "unresolved": o.get("unresolved") or [],
                       "conflicts": o.get("conflicts") or []}, ensure_ascii=False)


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
            "annual_report_text": any(s["source_type"] == "sec_filing" and s["name"].startswith(("SEC 10-K", "SEC 20-F")) for s in src),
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
            "available_data": available_data(report), "evidence": items, "deterministic_claims": claims}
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
NUM_RE = re.compile(r"(?<![\w.])([-−]?\d[\d\s ,.]*\d|[-−]?\d)\s*(%|proc|mlrd|mln|tūkst|billion|million|thousand|bn\b)?", re.I)
SCALE = {"mlrd": 1e9, "billion": 1e9, "bn": 1e9, "mln": 1e6, "million": 1e6, "tūkst": 1e3, "thousand": 1e3}   # be „m“: lietuviškai „2025 m.“ – metai


def _readings(t):
    """Galimi skaičiaus perskaitymai: „646,875“ gali būti 646 875 (tūkstančių skirtukas) arba 646,875 (dešimtainis kablelis)."""
    t = t.replace("−", "-").replace(" ", "").replace("\u00a0", "")
    outs = set()
    if t.count(",") == 1 and "." not in t:
        outs.add(t.replace(",", "."))                    # lietuviškas dešimtainis kablelis
        if len(t.split(",")[1]) == 3:
            outs.add(t.replace(",", ""))                 # arba tūkstančių skirtukas
    else:
        outs.add(t.replace(",", ""))
    vals = []
    for x in outs:
        try:
            vals.append(float(x))
        except ValueError:
            pass
    return vals


def _numbers(s):
    """[(perskaitymų sąrašas, ar procentas)] su masteliu pagal žodį po skaičiaus (mln., billion, % ...)."""
    out = []
    for m in NUM_RE.finditer(s or ""):
        vals = _readings(m.group(1))
        if not vals:
            continue
        u = (m.group(2) or "").lower().rstrip(".")
        if u in ("%", "proc"):
            out.append(([v / 100 for v in vals], True))
        else:
            out.append(([v * SCALE.get(u, 1) for v in vals], False))
    return out


def numbers_supported(text, evidence_texts):
    """Kiekvienas teiginio skaičius (išskyrus metus ir mažus sveikus skaičius ≤ 10) turi atitikti įrodymų skaičių
    (leidžiamas apvalinimas iki 1 %; procentai lyginami ir su dalimis, pvz. 23 % = 0,23)."""
    have = [abs(v) for t in evidence_texts for vs, _ in _numbers(t) for v in vs]
    for vs, is_pct in _numbers(text):
        if not is_pct and any(float(v).is_integer() and (abs(v) <= 10 or 1900 <= abs(v) <= 2100) for v in vs):
            continue
        cands = [abs(v) for v in vs] + ([abs(v) * 100 for v in vs] if is_pct else [])
        if not any(abs(h - c) <= 0.01 * max(c, 1e-12) + 1e-12 for h in have for c in cands):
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
TOPIC_RE = {"market_price": re.compile(r"(kain|price|kapitalizacij|market cap|vertinimo rodikl|valuation|P/S|P/E|EV/)", re.I),
            "annual_report_text": re.compile(r"(10-K tekst|metinės ataskaitos tekst|annual report text)", re.I)}


def contradicts_availability(text, avail):
    """Teiginys, kad duomenų nėra, nors paketas juos turi (pvz., kaina iš rinkos duomenų)."""
    if not MISSING_RE.search(text or ""):
        return False
    for key, rx in TOPIC_RE.items():
        has = avail.get(key) and (key != "market_price" or avail.get("valuation_metrics_computed"))
        if has and rx.search(text):
            return True
    return False


def duplicates_deterministic(text, det_texts):
    """AI „faktas“, kurio visi reikšmingi skaičiai jau yra deterministiniuose teiginiuose (tik pakartojimas)."""
    nums = [vs for vs, _ in _numbers(text) if not any(float(v).is_integer() and (abs(v) <= 10 or 1900 <= abs(v) <= 2100) for v in vs)]
    if not nums:
        return False
    return numbers_supported(text, det_texts)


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
            prob = SC.claim_problems(cl, ev, src, rd)
            texts = [ev[e]["excerpt_or_data"] if isinstance(ev[e]["excerpt_or_data"], str) else json.dumps(ev[e]["excerpt_or_data"])
                     for e in cl["evidence_ids"] if e in ev]
            if not prob and cl["category"] == "VERIFIED_FACT" and not numbers_supported(cl["text"], texts):
                prob.append("VERIFIED_FACT skaičiai nerasti nurodytuose įrodymuose – atmesta (nepakeliama į faktą)")
            elif not prob and cl["category"] in ("MANAGEMENT_CLAIM", "ANALYST_INTERPRETATION") and not numbers_supported(cl["text"], texts + det_texts):
                prob.append("skaičiai nerasti nei įrodymuose, nei deterministiniuose teiginiuose – atmesta")
            if not prob and cl["category"] == "VERIFIED_FACT" and duplicates_deterministic(cl["text"], det_texts):
                prob.append("dublikatas: tik pakartoja deterministinius rodiklius (nepridedama analitinės vertės)")
            if not prob and contradicts_availability(cl["text"], avail):
                prob.append("prieštarauja turimiems duomenims: teigiama, kad duomenų nėra, nors jie pakete yra")
            (rej if prob else acc).append({**cl, "problems": prob} if prob else cl)
    scen = {}
    for k, s in _d(out.get("scenarios")).items():
        s = _d(s)
        s = {f: [str(t) for t in _l(s.get(f))] for f in ("assumptions", "required_developments", "key_risks", "supporting_evidence_ids", "invalidated_if")}
        ids = [e for e in s.get("supporting_evidence_ids") or [] if e in ev]
        scen[k] = {**s, "supporting_evidence_ids": ids, "dropped_evidence_ids": [e for e in s.get("supporting_evidence_ids") or [] if e not in ev],
                   "category": "AI_HYPOTHESIS"}
        bad = [t for t in s.get("assumptions", []) + s.get("required_developments", []) if SC.FORBIDDEN_CLAIM.search(t) or re.search(r"\d+\s?[x×]\b", t)]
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
