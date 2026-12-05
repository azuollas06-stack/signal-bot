"""Ataskaitos surinkimas: deterministiniai + (jei yra) AI teiginiai → schema; pasitikėjimas; vertinimo grafikas."""
import datetime as dt
import hashlib
import json

from . import ai as AI
from . import derived as DV
from .. import fin_class as FC
from . import schema as SC

ENGINE_VERSION = "v5-research-engine-1.12"
LABEL = ("AI / automatiškai sugeneruotas tyrimas – NE patikrinta investavimo rekomendacija. Teiginiai pažymėti kategorijomis; "
         "pasitikėjimas aprašo tik įrodymų kokybę, ne grąžos tikimybę.")


def confidence(report):
    """Įrodymų kokybės įvertis pagal iš anksto nustatytas taisykles. NE grąžos ar kainos kilimo tikimybė."""
    C, S = report["claims"], report["sections"]
    by = {k: sum(1 for c in C if c["category"] == k) for k in SC.CATEGORIES}
    src = report["sources"]
    tiers = {}
    for s in src:
        tiers[str(s["tier"])] = tiers.get(str(s["tier"]), 0) + 1
    tenk = [s for s in src if s["source_type"] == "sec_filing" and s["name"].startswith("SEC 10-K")]
    age = None
    if tenk:
        age = (dt.date.fromisoformat(report["meta"]["research_date"]) - dt.date.fromisoformat(max(s["publication_date"] for s in tenk))).days
    st = {k: v["status"] for k, v in S.items()}
    supported = sum(1 for v in st.values() if v == "supported")
    partial = sum(1 for v in st.values() if v == "partial")
    not_gen = sum(1 for v in st.values() if v == "not_generated")
    insufficient = sum(1 for v in st.values() if v == "insufficient_evidence")
    uncertain = sum(1 for s in src if s["date_status"] != "known")
    has_fin = any(c.get("metric") == "revenue" for c in C)
    basis = []
    if not has_fin:
        level = "insufficient"
        basis.append("nėra XBRL pajamų duomenų iki tyrimo datos")
    elif supported >= 8 and insufficient == 0 and by["VERIFIED_FACT"] >= 15 and (age is not None and age <= 400) and not_gen == 0 and uncertain == 0:
        level = "high"
    elif supported + partial >= 6 and by["VERIFIED_FACT"] >= 10 and (age is not None and age <= 500):
        level = "medium"
    else:
        level = "low"
    if insufficient or supported < 8:
        basis.append(f"„high“ reikalauja ≥ 8 pagrįstų skyrių ir nė vieno be įrodymų (dabar pagrįstų {supported}, be įrodymų {insufficient})")
    if not_gen:
        basis.append(f"{not_gen} skyr. negeneruota (pvz., scenarijai be AI) – aukščiausias galimas lygis „medium“")
    if age is None:
        basis.append("nėra 10-K iki tyrimo datos")
    else:
        basis.append(f"naujausias 10-K pateiktas prieš {age} d.")
    basis.append(f"skyriai: {supported} pagrįsti, {partial} iš dalies, {not_gen} negeneruoti, {12 - supported - partial - not_gen} be pakankamų įrodymų")
    if uncertain:
        basis.append(f"{uncertain} šaltin. be patikimos datos")
    return {"level": level, "basis": basis, "counts": {"claims_by_category": by, "sources_by_tier": tiers, "section_status": st,
                                                       "latest_10k_age_days": age, "uncertain_date_sources": uncertain},
            "interpretation": "Aprašo tik įrodymų kiekį, šviežumą ir patikimumą. Tai nėra jokios investicijos sėkmės ar akcijos kilimo įvertis.",
            "not_a_return_probability": True}


def section_status(claims, sec, generated=True):
    if not generated:
        return "not_generated"
    cs = [c for c in claims if c["section"] == sec]
    if not cs:
        return "insufficient_evidence"
    if sec == "I" and not any(c.get("future_dated") for c in cs):
        return "partial"                         # tik praeities įvykiai – būsimų katalizatorių datos nepatvirtintos
    if any(c["category"] == "VERIFIED_FACT" for c in cs) and len(cs) >= 3:
        return "supported"
    return "partial"


def assemble(company, research_date, reg, B, snapshot, provider="none", model_id=None, ai_result=None, ai_usage=None, today=None):
    today = today or dt.date.today()
    claims = list(B.claims)
    conflicts = list(B.conflicts)
    unresolved = [dict(q) for q in B.unresolved]
    scenarios = None
    n = len(claims)
    if ai_result:
        for c in ai_result["accepted"]:
            n += 1
            claims.append({**c, "claim_id": f"C{n:04d}"})
        for k, x in enumerate(ai_result["conflicts"]):
            if len(x["evidence_ids"]) >= 2:
                ids = [c["claim_id"] for c in claims if set(c["evidence_ids"]) & set(x["evidence_ids"])][:4]
                if len(ids) >= 2:
                    conflicts.append({"conflict_id": f"KA{k + 1:02d}", "claim_ids": ids, "description": x["description"], "resolution": "neišspręsta (AI pažymėta)"})
        for x in ai_result["invalidation"]:
            n += 1
            claims.append({"claim_id": f"C{n:04d}", "section": "K", "text": x["condition"],
                           "category": "ANALYST_INTERPRETATION" if x["evidence_ids"] else "AI_HYPOTHESIS", "evidence_ids": x["evidence_ids"], "origin": "ai"})
        unresolved += [{"question": q, "section": "L", "origin": "ai"} for q in ai_result["unresolved"]]
        scenarios = ai_result["scenarios"]
        unresolved = [q for q in unresolved if not q["question"].startswith("Bear / base / bull scenarijai negeneruoti")]
    sections = {}
    for k, title in SC.SECTIONS.items():
        if k == "J":
            stt = "partial" if scenarios else "not_generated"
        elif k == "L":
            stt = "supported" if unresolved else "insufficient_evidence"
        else:
            stt = section_status(claims, k)
        sections[k] = {"title": title, "status": stt, "claim_ids": [c["claim_id"] for c in claims if c["section"] == k]}
    sections["J"]["scenarios"] = scenarios
    sections["E"]["missing_data"] = B.missing
    model_cut = AI.MODEL_KNOWLEDGE_CUTOFF.get(model_id or "")
    meta = {"schema_version": SC.SCHEMA_VERSION, "engine_version": ENGINE_VERSION, "ticker": company["ticker"], "cik": int(company["cik"]),
            "company_name": company.get("name"), "research_date": research_date, "data_snapshot_version": snapshot,
            "sic": company.get("sic"), "fin_class": FC.classify(company.get("sic"))["class"],
            "ai_provider": provider, "model_id": model_id, "prompt_version": AI.PROMPT_VERSION if provider != "none" else None,
            "prompt_hash": AI.prompt_hash() if provider != "none" else None,
            "validator_version": AI.VALIDATOR_VERSION if provider != "none" else None,
            "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "historical_mode": research_date < (today - dt.timedelta(days=7)).isoformat(),
            "historical_ai_contamination_risk": bool(provider != "none" and (research_date < model_cut if model_cut else
                                                                               research_date < (today - dt.timedelta(days=7)).isoformat())),
            "web_search": False, "ai_usage": ai_usage, "label": LABEL,
            "rejected_future_sources": reg.rejected}
    meta["report_id"] = f"{company['ticker']}-{int(company['cik'])}-{research_date}-" + hashlib.sha256(
        json.dumps([snapshot, provider, model_id, meta["prompt_version"]], default=str).encode()).hexdigest()[:8]
    rep = {"meta": meta, "sections": sections, "claims": claims, "sources": sorted(reg.sources.values(), key=lambda s: s["source_id"]),
           "evidence": sorted(reg.evidence.values(), key=lambda e: e["evidence_id"]), "conflicts": conflicts,
           "unresolved_questions": unresolved, "ai_rejected_claims": (ai_result or {}).get("rejected", []),
           "ai_dropped_unresolved": (ai_result or {}).get("dropped_unresolved", []),
           "evaluation_schedule": schedule(research_date)}
    rep["derived_metrics"] = DV.compute(rep)        # tik iš deterministinių XBRL teiginių – AI teiginiai įtakos neturi
    rep["confidence"] = confidence(rep)
    return rep


def schedule(research_date):
    d = dt.date.fromisoformat(research_date)
    out = []
    for m in SC.EVAL_HORIZONS_MONTHS:
        y, mo = d.year + (d.month - 1 + m) // 12, (d.month - 1 + m) % 12 + 1
        day = min(d.day, 28)
        out.append({"months": m, "due": dt.date(y, mo, day).isoformat(), "status": "pending",
                    "checks": ["ar faktiniai teiginiai buvo teisingi", "ar įvardytos rizikos pasireiškė", "ar augimo prielaidos pasitvirtino",
                               "ar tezė liko galioti (paneigimo sąlygos)", "ar praleisti svarbūs įvykiai"]})
    return out
