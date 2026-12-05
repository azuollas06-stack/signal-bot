"""Duomenų šaltinių registras (licencijos ir naudojimo ribos). Tik skaitymas ir patikra – jokių teisinių išvadų.

Schema v2 (4.4): kiekvienas šaltinis turi `rights` su šešiomis naudojimo rūšimis ir `evidence` – dokumentiniais įrodymais
kiekvienai APPROVED teisei. Be įrodymo APPROVED negalimas (registras laikomas klaidingu)."""
import json
import os

PATH = os.path.join(os.path.dirname(__file__), "data_sources.json")
REQUIRED = ("id", "provider", "dataset", "intended_use", "category", "rights", "evidence", "historical_coverage", "update_frequency",
            "attribution", "restrictions", "approval_status")
CATEGORIES = {"PUBLIC", "PERSONAL_USE", "COMMERCIAL_LICENSED", "INTERNAL_NO_REDISTRIBUTION", "UNCERTAIN"}
RIGHT_KEYS = ("internal_research", "personal_use", "commercial_use", "public_display", "derivative_outputs", "redistribution")
OUTPUT_KEYS = ("commercial_use", "public_display", "derivative_outputs", "redistribution")
RIGHTS = {"APPROVED", "NOT_APPROVED", "REQUIRES_REVIEW", "NOT_APPLICABLE"}
APPROVAL = {"APPROVED_INTERNAL_RESEARCH", "INTERNAL_RESEARCH_ONLY_REQUIRES_REVIEW", "NOT_APPROVED_FOR_OUTPUTS", "NOT_PURCHASED"}


def load(path=PATH):
    return json.load(open(path, encoding="utf-8"))


def problems(reg):
    """Registro neatitikimai (tušti – registras nuoseklus)."""
    P, seen = [], set()
    for s in reg.get("sources", []):
        sid = s.get("id")
        P += [f"{sid}: trūksta {k}" for k in REQUIRED if k not in s]
        if sid in seen:
            P.append(f"{sid}: pasikartoja")
        seen.add(sid)
        cat, r, ev = s.get("category"), s.get("rights") or {}, s.get("evidence") or {}
        if cat not in CATEGORIES:
            P.append(f"{sid}: nežinoma kategorija {cat}")
        if s.get("approval_status") not in APPROVAL:
            P.append(f"{sid}: nežinoma approval_status {s.get('approval_status')}")
        for k in RIGHT_KEYS:
            if r.get(k) not in RIGHTS:
                P.append(f"{sid}: rights.{k} turi būti {sorted(RIGHTS)}")
            if r.get(k) == "APPROVED" and not ev.get(k):
                P.append(f"{sid}: rights.{k} = APPROVED be dokumentinio įrodymo (evidence.{k})")
        if cat in ("PERSONAL_USE", "UNCERTAIN") and any(r.get(k) == "APPROVED" for k in OUTPUT_KEYS):
            P.append(f"{sid}: {cat} šaltinis negali turėti patvirtintų komercinių / viešų / išvestinių / platinimo teisių")
        if cat == "COMMERCIAL_LICENSED" and not ev.get("licence"):
            P.append(f"{sid}: COMMERCIAL_LICENSED be licencijos dokumento (evidence.licence)")
        st = s.get("approval_status")
        if st == "APPROVED_INTERNAL_RESEARCH" and r.get("internal_research") != "APPROVED":
            P.append(f"{sid}: approval_status {st}, bet internal_research ≠ APPROVED")
        if st in ("NOT_APPROVED_FOR_OUTPUTS", "INTERNAL_RESEARCH_ONLY_REQUIRES_REVIEW") and any(r.get(k) == "APPROVED" for k in OUTPUT_KEYS):
            P.append(f"{sid}: approval_status {st} prieštarauja patvirtintoms išvesčių teisėms")
        if st == "NOT_PURCHASED" and any(r.get(k) not in ("NOT_APPLICABLE", "NOT_APPROVED") for k in RIGHT_KEYS):
            P.append(f"{sid}: nepirktas šaltinis negali turėti teisių")
    return P


def allowed(reg, source_id, use):
    """Ar konkreti naudojimo rūšis leidžiama (tik APPROVED). Nežinomas šaltinis ar rūšis – ne."""
    s = next((x for x in reg["sources"] if x["id"] == source_id), None)
    return bool(s) and use in RIGHT_KEYS and (s.get("rights") or {}).get(use) == "APPROVED"


def public_output_allowed(reg, source_id):
    """Ar šaltinio duomenis ar jų išvestinius rezultatus galima rodyti viešai (svetainė, Telegram, klientai).
    Tik jei komercinis naudojimas, viešas rodymas ir išvestiniai rezultatai – APPROVED."""
    return all(allowed(reg, source_id, k) for k in ("commercial_use", "public_display", "derivative_outputs"))
