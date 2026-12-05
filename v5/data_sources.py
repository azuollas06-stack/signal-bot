"""Duomenų šaltinių registras (licencijos ir naudojimo ribos). Tik skaitymas ir patikra – jokių teisinių išvadų."""
import json
import os

PATH = os.path.join(os.path.dirname(__file__), "data_sources.json")
REQUIRED = ("id", "provider", "dataset", "intended_use", "category", "commercial_use", "display_rights", "derivative_outputs",
            "historical_coverage", "update_frequency", "attribution", "restrictions", "approval_status")
CATEGORIES = {"PUBLIC", "PERSONAL_USE", "COMMERCIAL_LICENSED", "INTERNAL_NO_REDISTRIBUTION", "UNCERTAIN"}
RIGHTS = {"APPROVED", "NOT_APPROVED", "REQUIRES_REVIEW"}


def load(path=PATH):
    return json.load(open(path, encoding="utf-8"))


def problems(reg):
    """Registro klaidos: trūkstami laukai, nežinomos kategorijos / teisių reikšmės, pasikartojantys ID,
    asmeninio naudojimo šaltinis su leidžiamomis komercinėmis / rodymo teisėmis."""
    P, seen = [], set()
    for s in reg.get("sources", []):
        sid = s.get("id")
        P += [f"{sid}: trūksta {k}" for k in REQUIRED if k not in s]
        if sid in seen:
            P.append(f"{sid}: pasikartoja")
        seen.add(sid)
        if s.get("category") not in CATEGORIES:
            P.append(f"{sid}: nežinoma kategorija {s.get('category')}")
        for k in ("commercial_use", "display_rights", "derivative_outputs"):
            if s.get(k) not in RIGHTS:
                P.append(f"{sid}: {k} turi būti {sorted(RIGHTS)}")
        if s.get("category") == "PERSONAL_USE" and any(s.get(k) == "APPROVED" for k in ("commercial_use", "display_rights", "derivative_outputs")):
            P.append(f"{sid}: asmeninio naudojimo šaltinis negali turėti patvirtintų komercinių / rodymo teisių")
    return P


def public_output_allowed(reg, source_id):
    """Ar šaltinio duomenis ar jų išvestinius rezultatus galima rodyti viešiems vartotojams. Tik jei VISOS teisės APPROVED."""
    s = next((x for x in reg["sources"] if x["id"] == source_id), None)
    return bool(s) and all(s.get(k) == "APPROVED" for k in ("commercial_use", "display_rights", "derivative_outputs"))
