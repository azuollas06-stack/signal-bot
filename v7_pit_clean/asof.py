"""C4 PIT sluoksnis: SEC companyfacts faktai, žinomi datai t (savininko sprendimas: pataisymai – `latest`).

Du NEPRIKLAUSOMI įgyvendinimai (dvigubai patikrai):
  * `asof_cf` (kelias A) – grynas Python ciklas per visus faktus, filtras vidinis, kilmė ir atmetimo priežastys;
  * `truncate_independent` (kelias B) – pandas lentelė, vektorizuoti filtrai, `drop_duplicates(keep="last")`.
Abu grąžina tą pačią companyfacts JSON struktūrą, kurią supranta užšaldytas serijų kūrėjas (`v3.xbrl.company_series`).

Tinkamumas datai t (kiekvienam faktui):
  rejected:invalid_period   – nėra `end` / `filed`, neišskaitoma data, `start > end`;
  rejected:unverified_source – nėra `accn` (accession) arba `form`;
  rejected:unit             – vienetas neleidžiamas taksonomijai (us-gaap: USD, shares; dei: USD, shares, pure);
  rejected:filed_after_t    – `filed > t`;
  rejected:period_after_t   – `end > t`;
  superseded                – tas pats (taksonomija, žyma, vienetas, start, end) turi vėlesnę versiją, pateiktą ≤ t;
  selected                  – naudojama.
Pataisymai: vėliausia `filed ≤ t` versija; lygybė – didesnis `accn`. Vėlesni nei t pataisymai niekada nenaudojami.
"""
import datetime as dt
import hashlib
import json

ALLOWED_UNITS = {"us-gaap": ("USD", "shares"), "dei": ("USD", "shares", "pure")}
REASONS = ("selected", "superseded", "rejected:invalid_period", "rejected:unverified_source", "rejected:unit", "rejected:filed_after_t",
           "rejected:period_after_t")


def _date(x):
    try:
        return dt.date.fromisoformat(str(x)[:10])
    except (TypeError, ValueError):
        return None


def _check(f, unit, allowed, t):
    end, filed = _date(f.get("end")), _date(f.get("filed"))
    start = _date(f.get("start")) if f.get("start") else None
    if end is None or filed is None or (f.get("start") and start is None) or (start is not None and start > end):
        return "rejected:invalid_period"
    if not f.get("accn") or not f.get("form"):
        return "rejected:unverified_source"
    if unit not in allowed:
        return "rejected:unit"
    if filed > t:
        return "rejected:filed_after_t"
    if end > t:
        return "rejected:period_after_t"
    return "eligible"


def asof_cf(cf, t, lineage=None):
    """Kelias A. → (cf_t, priežasčių skaičiai). `lineage` (sąrašas) – papildomas visų sprendimų įrašas."""
    t = _date(t)
    counts = {r: 0 for r in REASONS}
    out = {"facts": {}}
    for tax, allowed in ALLOWED_UNITS.items():
        node = ((cf or {}).get("facts") or {}).get(tax) or {}
        for tag, tnode in node.items():
            best = {}
            for unit, arr in ((tnode or {}).get("units") or {}).items():
                for f in arr or []:
                    r = _check(f, unit, allowed, t)
                    if r != "eligible":
                        counts[r] += 1
                        if lineage is not None:
                            lineage.append((tax, tag, unit, f.get("start"), f.get("end"), f.get("filed"), f.get("accn"), f.get("val"), r))
                        continue
                    key = (unit, f.get("start"), f["end"])
                    cur = best.get(key)
                    if cur is not None:
                        counts["superseded"] += 1
                        newer = (f["filed"], f["accn"]) > (cur["filed"], cur["accn"])
                        loser = cur if newer else f
                        if lineage is not None:
                            lineage.append((tax, tag, unit, loser.get("start"), loser["end"], loser["filed"], loser["accn"], loser.get("val"), "superseded"))
                        if newer:
                            best[key] = f
                    else:
                        best[key] = f
            if best:
                units = {}
                for (unit, _, _), f in sorted(best.items(), key=lambda kv: (kv[0][0], kv[0][2], kv[0][1] or "")):
                    units.setdefault(unit, []).append(f)
                    counts["selected"] += 1
                    if lineage is not None:
                        lineage.append((tax, tag, unit, f.get("start"), f["end"], f["filed"], f["accn"], f.get("val"), "selected"))
                out["facts"].setdefault(tax, {})[tag] = {"units": units}
    return out, counts


def truncate_independent(cf, t):
    """Kelias B (nepriklausomas įgyvendinimas, pandas). Tos pačios taisyklės, kitas kodas."""
    import pandas as pd
    t = pd.Timestamp(_date(t))
    rows = []
    for tax, allowed in ALLOWED_UNITS.items():
        for tag, tnode in (((cf or {}).get("facts") or {}).get(tax) or {}).items():
            for unit, arr in ((tnode or {}).get("units") or {}).items():
                for i, f in enumerate(arr or []):
                    rows.append((tax, tag, unit, i, f, unit in allowed))
    if not rows:
        return {"facts": {}}
    d = pd.DataFrame(rows, columns=["tax", "tag", "unit", "i", "f", "unit_ok"])
    d["end"] = pd.to_datetime(d.f.map(lambda f: f.get("end")), errors="coerce", format="ISO8601")
    d["filed"] = pd.to_datetime(d.f.map(lambda f: f.get("filed")), errors="coerce", format="ISO8601")
    st = d.f.map(lambda f: f.get("start"))
    d["start"] = pd.to_datetime(st, errors="coerce", format="ISO8601")
    d["accn"] = d.f.map(lambda f: f.get("accn") or "")
    d["form"] = d.f.map(lambda f: f.get("form") or "")
    ok = (d.end.notna() & d.filed.notna() & (st.isna() | d.start.notna()) & (d.start.isna() | (d.start <= d.end))
          & (d.accn != "") & (d.form != "") & d.unit_ok & (d.filed <= t) & (d.end <= t))
    d = d[ok].copy()
    d["start_s"] = st[ok].fillna("")
    d["end_s"] = d.f.map(lambda f: f["end"])
    d["filed_s"] = d.f.map(lambda f: f["filed"])
    d = d.sort_values(["tax", "tag", "unit", "start_s", "end_s", "filed_s", "accn"]).drop_duplicates(
        ["tax", "tag", "unit", "start_s", "end_s"], keep="last")
    out = {"facts": {}}
    for (tax, tag), g in d.groupby(["tax", "tag"], sort=False):
        units = {}
        for unit, gu in g.groupby("unit", sort=False):
            units[unit] = list(gu.sort_values(["end_s", "start_s"]).f)
        out["facts"].setdefault(tax, {})[tag] = {"units": units}
    return out


def canonical(cf_t):
    """Deterministinis cf_t atvaizdas palyginimui ir SHA (tvarka nesvarbi)."""
    items = []
    for tax, node in sorted(((cf_t or {}).get("facts") or {}).items()):
        for tag, tnode in sorted(node.items()):
            for unit, arr in sorted(tnode["units"].items()):
                for f in arr:
                    items.append((tax, tag, unit, f.get("start") or "", f["end"], f["filed"], f["accn"], repr(f.get("val"))))
    items.sort()
    return items


def digest(cf_t):
    return hashlib.sha256(json.dumps(canonical(cf_t)).encode()).hexdigest()


def max_filed(cf_t):
    m = None
    for node in ((cf_t or {}).get("facts") or {}).values():
        for tnode in node.values():
            for arr in tnode["units"].values():
                for f in arr:
                    m = f["filed"] if m is None or f["filed"] > m else m
    return m
