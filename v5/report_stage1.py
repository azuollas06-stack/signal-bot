"""INVESTAI_V5_DATA_QUALITY.md iš 1 etapo rezultatų."""
import json
import os

from . import events_8k as E8
from . import xbrl_coverage as XC


def pc(x, d=1):
    return "–" if x is None else f"{x * 100:.{d}f}".replace(".", ",") + " %"


def write(res, path="INVESTAI_V5_DATA_QUALITY.md"):
    L = ["# InvestAI V5 – duomenų kokybė (1 etapas: duomenų pagrindas)", "",
         f"Paleidimas: {res.get('finished')} · duomenų versija `{res.get('data_version')}` · kodas `{(res.get('code_commit') or '')[:7]}` · "
         f"būsena **{res.get('status')}**", ""]
    if res.get("error"):
        L += [f"**Klaida:** {res['error']}", ""]
    L += ["## 1. Raw / processed atskyrimas ir kilmė", "",
          "- Raw failai nekeičiami: kitas turinys → nauja versija (vardas su SHA-256), sena lieka. Manifestas: `data_v5/raw_manifest.json` "
          "(šaltinis, URL be raktų, gavimo ir publikavimo data, identifikatorius, SHA-256, dydis, licencija, ar užšifruota).",
          "- Processed rinkiniai: `data_v5/processed_lineage.json` (įvestys, transformacija, parametrai, commit, SHA-256). Kiekvienas atsekamas iki raw.",
          f"- SEC raw šio paleidimo SHA-256 (pradžia): {res.get('raw_sec')}", ""]
    ev = res.get("events_8k") or {}
    if ev:
        L += ["## 2. SEC 8-K įvykiai", "", f"Pranešimų (8-K ir 8-K/A) tinkamoms įmonėms: **{ev.get('rows')}**. PIT: įvykis žinomas nuo pateikimo datos; "
              "apsauga patikrino, kad požymiai nepasikeičia nupjovus vėlesnius pranešimus.", "",
              "| Metai | Pranešimų | Pataisymų | Su punktais | Tinkamų įmonių | Turėjo ≥ 1 8-K |", "|---|---|---|---|---|---|"]
        cov = ev.get("eligible_coverage", {})
        for y, v in sorted(ev.get("per_year", {}).items(), key=lambda kv: int(kv[0])):
            if int(y) < 2011:
                continue
            c = cov.get(y) or cov.get(str(y)) or cov.get(int(y)) or {}
            L.append(f"| {y} | {v['filings']} | {v['amendments']} | {pc(v['with_items_share'])} | {c.get('eligible', '–')} | {pc(c.get('with_8k_in_year'))} |")
        L += ["", "**Kategorijos (visi metai):**", "", "| Kategorija | Punktai | Vaidmuo | Pranešimų |", "|---|---|---|---|"]
        tot = {}
        for v in ev.get("per_year", {}).values():
            for k, n in v["by_category"].items():
                tot[k] = tot.get(k, 0) + n
        for k, its in E8.CATEGORIES.items():
            L.append(f"| {k} | {', '.join(its)} | {E8.ROLE.get(k, '–')} | {tot.get(k, 0)} |")
        L += ["", f"Nežinomi punktų kodai: {ev.get('unknown_items') or 'nėra'}.",
              "Ribos: punktas rodo tik įvykio tipą, ne turinį ar svarbą (pvz., 5.02 apima ir rutininius atlyginimų pakeitimus).", ""]
    xc = res.get("xbrl_coverage") or {}
    if xc:
        fams = list(XC.FAMILIES)
        L += ["## 3. Klientų koncentracija ir skolų grąžinimo grafikas (companyfacts, nedimensiniai faktai)", "",
              f"Tinkamų įmonės-metų (listinguota metų pabaigoje, viešoji dalis ≥ 30 mln. $): **{xc.get('eligible_company_years')}**. "
              "Dalis = turėjo bent vieną šios šeimos faktą 10-K / 10-Q, pateiktuose tais metais.", "",
              "| Metai | Tinkamų | " + " | ".join(fams) + " |", "|---" * (2 + len(fams)) + "|"]
        for y, v in sorted(xc["by_year"].items(), key=lambda kv: int(kv[0])):
            L.append(f"| {y} | {v['eligible']} | " + " | ".join(pc(v[f]) for f in fams) + " |")
        L += ["", "| Dydis (viešoji dalis) | Tinkamų | " + " | ".join(fams) + " |", "|---" * (2 + len(fams)) + "|"]
        for k, v in xc["by_size"].items():
            L.append(f"| {k} | {v['eligible']} | " + " | ".join(pc(v[f]) for f in fams) + " |")
        L += ["", f"**Rasta V3/V4 klaida:** įmonių be kainų tinkamumas V3 tikrintas su viešosios dalies amžiumi ≤ 500 d. Kalendorinių metų įmonėms "
              f"gruodžio 31 d. naujausia žinoma viešoji dalis yra ~549 d. senumo (birželio 30 d., paskelbta kitų metų 10-K). "
              f"Tokios įmonės be kainų V3/V4 buvo praleistos (įmonėms su kainomis tai netaikyta – jų kapitalizacija iš kainos × akcijų). "
              f"Šiame audite {pc(xc.get('pf_age_over_500_share'))} tinkamų įmonės-metų turi viešosios dalies amžių > 500 d. V5 naudoja ≤ 600 d. "
              "V3/V4 rezultatai nekeičiami; poveikis aprašytas ataskaitoje."]
        L += ["", "Dažniausios žymos: " + "; ".join(f"{f}: {', '.join(f'{t} ({n})' for t, n in tags.items())}" for f, tags in xc.get("top_tags", {}).items()), ""]
    fs = res.get("fsn_dimensional") or {}
    if fs:
        L += ["## 4. Dimensiniai duomenys (SEC Financial Statement and Notes)", ""]
        if fs.get("status") == "ok":
            L += [f"Rinkinys: `{fs['source']}`. Periodines ataskaitas pateikė {fs['periodic_filers']} įmonių, iš jų mūsų visatoje {fs['universe_filers']}.",
                  f"- Klientų koncentracija su klientų dimensija: **{pc(fs['concentration_customer_dim_share'])}** visatos įmonių",
                  f"- Bet kokia koncentracijos žyma: {pc(fs['concentration_any_share'])}; be dimensijų: {pc(fs['concentration_nondim_share'])}",
                  f"- Skolų grąžinimo grafikas: {pc(fs['debt_maturity_share'])}",
                  f"- Dimensijų pavyzdžiai: {fs.get('example_segments')}", ""]
        else:
            L += [f"Būsena: {fs.get('status')}. Bandyti URL: " + ", ".join(f"{t['url'].rsplit('/', 1)[-1]} ({'ok' if t['ok'] else 'nėra'})" for t in fs.get("tried", [])[:8]), ""]
    eo = res.get("eodhd") or {}
    L += ["## 5. EODHD (išbrauktų įmonių kainos)", ""]
    if eo.get("status") != "ok":
        L += [f"Būsena: **{eo.get('status')}**.", ""]
    else:
        d = eo["delisted"]
        b, stc = eo.get("delisted_before_stitch") or {}, eo.get("stitch") or {}
        if stc:
            L += [f"**Tickerių sujungimas** (taisyklė `{stc['rule']}`, užregistruota prieš paleidimą): dviprasmiškų {stc['ambiguous']}, sujungta {stc['resolved']}. "
                  f"Aprėptis prieš sujungimą {pc(b.get('coverage'))}. Nesujungimo priežastys: " + ", ".join(f"{k}: {v}" for k, v in stc["reasons"].items()), ""]
        L += [f"Simbolių sąrašai (paprastosios akcijos): aktyvių {eo['symbol_lists']['active_common']}, išbrauktų {eo['symbol_lists']['delisted_common']}. "
              f"ID mapping įrašų: {eo['id_mapping']['records']} (su CIK – {eo['id_mapping']['with_cik']}). Užklausų panaudota: {eo['calls_used']}.", "",
              f"**Išbrauktos tinkamos įmonės: {d['companies']}. Patvirtinta pagal CIK ir su kainomis visais tinkamais metais bei iki išbraukimo: "
              f"{d['confirmed_with_prices']} → aprėptis {pc(d['coverage'])}** (įmonės-metai: {pc(d['company_year_coverage'])}).", "",
              f"**Sprendimas pagal patvirtintus slenksčius (≥ 90 % tęsti, 80–90 % analizė, < 80 % sustoti): {d['decision']}.**", "",
              "Susiejimo būsenos: " + ", ".join(f"{k}: {v}" for k, v in d["status_counts"].items()) + ". "
              "Tik `confirmed_cik` (vienintelis CIK atitikmuo) skaičiuojamas; `probable_name` ir dviprasmiški – ne.", "",
              "Kainų patikros nesėkmių priežastys: " + (", ".join(f"{k}: {v}" for k, v in d["price_fail_reasons"].items()) or "nėra"), "",
              "| Išėjimo tipas (SEC) | Įmonių | Patvirtinta su kainomis |", "|---|---|---|"]
        for k, v in d["by_exit_type"].items():
            L.append(f"| {k} | {v['n']} | {v['confirmed_with_prices']} ({pc(v['confirmed_with_prices'] / max(1, v['n']))}) |")
        a = eo.get("active_sample", {})
        y = eo.get("yahoo_crosscheck", {})
        ca = eo.get("corporate_actions_sample", {})
        L += ["", f"Aktyvių įmonių imtis: aprėptis {pc(a.get('coverage'))}. Visos visatos susiejimas: {eo['all_mapping']['status_counts']}.",
              f"Palyginimas su Yahoo (koreguotos mėnesinės grąžos 2015–2024): {y}.",
              f"Splitai / dividendai (imtis {ca.get('sampled')} išbrauktų): endpoint'ai atsakė {ca.get('splits_ok')} / {ca.get('div_ok')}, "
              f"turėjo įrašų {ca.get('with_splits')} / {ca.get('with_div')}.", "",
              f"Atsisiuntimas: {json.dumps(eo.get('download'), ensure_ascii=False)[:600]}", ""]
    L += ["## 6. Apsaugos", ""] + [f"- {'✅' if g['ok'] else '❌'} {g['name']}" + (f" – {g['detail']}" if not g["ok"] and g.get("detail") else "")
                                   for g in res.get("guards", [])] + [""]
    with open(path, "w") as fh:
        fh.write("\n".join(L))
