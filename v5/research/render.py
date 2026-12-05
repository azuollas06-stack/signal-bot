"""Žmogui skaitoma ataskaita (Markdown) iš struktūrinio JSON. Nieko neprideda – tik atvaizduoja."""
from . import schema as SC

CAT = {"VERIFIED_FACT": "FAKTAS", "MANAGEMENT_CLAIM": "VADOVYBĖS TEIGINYS", "ANALYST_INTERPRETATION": "INTERPRETACIJA", "AI_HYPOTHESIS": "AI HIPOTEZĖ"}
STATUS = {"supported": "pagrįsta", "partial": "iš dalies", "insufficient_evidence": "nepakanka įrodymų", "not_generated": "negeneruota"}


def render(r):
    m, conf = r["meta"], r["confidence"]
    ev = {e["evidence_id"]: e for e in r["evidence"]}
    src = {s["source_id"]: s for s in r["sources"]}
    cl = {c["claim_id"]: c for c in r["claims"]}
    L = [f"# {m['company_name'] or m['ticker']} ({m['ticker']}) – tyrimo ataskaita", "",
         f"> **{m['label']}**", "",
         "| Laukas | Reikšmė |", "|---|---|",
         f"| CIK | {m['cik']} |", f"| Tyrimo data | {m['research_date']} |", f"| Duomenų momentinė kopija | `{m['data_snapshot_version']}` |",
         f"| AI tiekėjas / modelis | {m['ai_provider']} / {m['model_id'] or '–'} |", f"| Užklausos versija | {m['prompt_version'] or '–'} |",
         f"| Sugeneruota | {m['generated_at']} |", f"| Istorinis režimas | {'taip' if m['historical_mode'] else 'ne'} |",
         f"| AI žinių užteršimo rizika | {'TAIP – tai NE sąžiningas istorinis testas' if m['historical_ai_contamination_risk'] else 'ne'} |",
         f"| Paieška internete | {'taip' if m.get('web_search') else 'ne (tik SEC ir rinkos duomenys)'} |", "",
         f"## Tyrimo pasitikėjimas: **{conf['level']}**", "", conf["interpretation"], ""]
    L += [f"- {b}" for b in conf["basis"]]
    cc = conf["counts"]["claims_by_category"]
    L += ["", "Teiginiai pagal kategoriją: " + ", ".join(f"{CAT[k]} {v}" for k, v in cc.items()), ""]

    def claim_line(c):
        refs = []
        for e in c["evidence_ids"]:
            s = src[ev[e]["source_id"]]
            refs.append(f"{e} · {s['name']} · {s['publication_date'] or 'data nežinoma'}")
        tag = CAT[c["category"]]
        extra = f" _(taisyklė: {c['rule_text']})_" if c.get("rule_text") else ""
        if c.get("derived_metric_ids"):
            extra += f" _(išvestiniai rodikliai: {', '.join(c['derived_metric_ids'])})_"
        return f"- **[{c['claim_id']} · {tag}]** {c['text']}{extra}" + (f"  \n  <sub>Įrodymai: {'; '.join(refs)}</sub>" if refs else "")

    for k, title in SC.SECTIONS.items():
        s = r["sections"][k]
        L += [f"## {k}. {title} — {STATUS[s['status']]}", ""]
        if k == "J":
            sc = s.get("scenarios")
            if not sc:
                L += ["Scenarijai negeneruoti: tam reikia AI žingsnio, kuris remtųsi tik pateiktais įrodymais. Procentinių grąžų ir tikimybių nebus.", ""]
            else:
                for name, v in sc.items():
                    L += [f"**{name.upper()}** (AI HIPOTEZĖ, kokybinis scenarijus)", ""]
                    for f, t in (("assumptions", "Prielaidos"), ("required_developments", "Reikalingi pokyčiai"), ("key_risks", "Pagrindinės rizikos"),
                                 ("invalidated_if", "Paneigtų")):
                        if v.get(f):
                            L.append(f"- {t}: " + "; ".join(v[f]))
                    L += [f"- Įrodymai: {', '.join(v.get('supporting_evidence_ids') or []) or 'nėra'}", ""]
        if k == "L":
            L += [f"- ({q['section']}) {q['question']}" for q in r["unresolved_questions"]] + [""]
            continue
        if k == "K":
            L += ["**Kokia nauja informacija paneigtų šią tezę?** Išmatuojamos sąlygos:", ""]
        for cid in s["claim_ids"]:
            L.append(claim_line(cl[cid]))
        if k == "E" and s.get("missing_data"):
            L += ["", "Trūkstami duomenys (nelaikomi nuliu):"] + [f"- {x['metric']}: {x['note']}" for x in s["missing_data"]]
        L.append("")
    dms = r.get("derived_metrics") or []
    if dms:
        ok = [d for d in dms if d["status"] == "ok"]
        L += ["## Išvestiniai rodikliai (DERIVED_METRIC – apskaičiuota iš XBRL faktų, ne SEC faktas)", "",
              "| ID | Rodiklis | Formulė | Reikšmė |", "|---|---|---|---|"]
        L += [f"| `{d['metric_id']}` | {d['name']} | `{d['formula']}` | {d['display']} |" for d in ok]
        na = [d for d in dms if d["status"] != "ok"]
        if na:
            L += ["", f"Neprieinami ({len(na)}; pakaitalai neskaičiuojami):"] + [f"- `{d['metric_id']}`: {d['reason']}" for d in na]
        L.append("")
    if r["conflicts"]:
        L += ["## Šaltinių konfliktai (abu teiginiai išsaugoti)", ""]
        L += [f"- **{c['conflict_id']}** ({', '.join(c['claim_ids'])}): {c['description']} — {c.get('resolution', '')}" for c in r["conflicts"]] + [""]
    if r.get("ai_rejected_claims"):
        L += [f"## Atmesti AI teiginiai: {len(r['ai_rejected_claims'])}", ""]
        L += [f"- ({x['section']}, {x.get('category')}) {x['text'][:160]} — {'; '.join(x.get('problems', []))}" for x in r["ai_rejected_claims"][:20]] + [""]
    if m.get("rejected_future_sources"):
        L += ["## Atmesti šaltiniai (publikuoti po tyrimo datos)", ""] + [f"- {x['name']} ({x['publication_date']})" for x in m["rejected_future_sources"]] + [""]
    L += ["## Šaltinių registras", "", "| ID | Tipas (pakopa) | Pavadinimas | Publikuota | Laikotarpis | Gauta | SHA-256 |", "|---|---|---|---|---|---|---|"]
    for s in r["sources"]:
        L.append(f"| {s['source_id']} | {s['source_type']} ({s['tier']}) | {s['name']} | {s['publication_date'] or 'nežinoma'} | {s['period_covered'] or '–'} | "
                 f"{s['retrieved_at']} | `{s['sha256'][:12]}` |")
    L += ["", "## Vertinimo grafikas (perspektyvinis)", ""] + [f"- {h['months']} mėn.: {h['due']} – {h['status']}" for h in r["evaluation_schedule"]]
    return "\n".join(L) + "\n"
