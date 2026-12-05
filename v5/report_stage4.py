"""4.3 etapo ataskaitos iš out_v5/stage4_results.json ir out_v5/stage4_parser_audit.json (tik atvaizdavimas)."""
import json
import os

from . import f13 as F13
from . import quarterly as QF


def pct(x, d=1):
    return "–" if x is None else f"{x * 100:.{d}f} %".replace(".", ",")


def num(x, d=3):
    return "–" if x is None else f"{x:.{d}f}".replace(".", ",")


USD_FEATS = {"q_rev", "ttm_rev", "ttm_cfo", "ttm_capex", "ttm_fcf", "ttm_sbc", "q_cash", "q_debt_lt", "q_debt_lt_chg_yoy"}


def mln(x):
    return "–" if x is None else f"{x / 1e6:,.1f}".replace(",", " ").replace(".", ",")


def head(res):
    return f"Paleidimas: {res.get('started')} → {res.get('finished')} · duomenų versija `{res.get('data_version')}` · būsena **{res.get('status')}**"


def f13_doc(res):
    f = res.get("f13", {})
    L = ["# InvestAI V5 – 4.3 etapas: SEC 13F institucinių turėtojų skaičius (validacija)", "", head(res), "",
         "> **Institucinių turėtojų skaičius NĖRA analitikų aprėptis** ir nėra įrodytas grąžos prognozuotojas. Tai eksperimentinis, "
         "aprašomasis „dėmesio“ proxy (sprendimas D3). Hidden Gems atrankoje nenaudojamas, kol nepatvirtintas nepriklausomai.", ""]
    if f.get("_status") != "ok":
        return "\n".join(L + [f"Skyrius nepavyko: {f.get('error')}", ""])
    d = f["diag"]
    L += ["## Šaltinis ir apimtis", "",
          f"- SEC Form 13F duomenų rinkiniai: {len(f['sources'])} ZIP (pateikimai nuo 2013-05 iki {d['last_filed']}); klaidų: "
          f"{sum(1 for s in f['sources'] if s.get('error'))}. Kiekvieno failo SHA-256 – `out_v5/stage4/diag_13f.json`.",
          f"- Naudotų 13F-HR / 13F-HR/A pateikimų: {d['filings_total']:,}".replace(",", " ") + f"; tipai: {d['kinds']}.",
          f"- SEC užklausos: {d['client_stats']} (≤ 8 užklausos/s, deklaruotas User-Agent, pakartojimai su pauze, talpykla).", "",
          "## PIT taisyklė", "",
          f"1. Datai t naudojamas ataskaitinis ketvirtis q*, kuriam q* + {d['delay_days']} d. ≤ t (ne mažiau {d['delay_days']} d. vėlavimas).",
          "2. Tik pateikimai su FILING_DATE ≤ t (vėliau pateikti originalai ir pataisos – neįtraukiami, jų skaičius rodomas).",
          "3. Valdytojui: bazė – vėliausias originalas (dublikatai); RESTATEMENT pataisa ≤ t pakeičia bazę; NEW HOLDINGS ≤ t prideda; nežinomo tipo pataisos – neįtraukiamos.",
          "4. Turėtojas – valdytojas, kurio galutinėse pozicijose yra emitento CUSIP6 su > 0 akcijų (SH; be opcionų, obligacijų, privilegijuotųjų, warrantų).",
          f"5. Iki {d['first_reliable_t']} – duomenų nėra (None, ne 0).", "",
          f"PIT patikros: {d['delay_days']} d. pažeidimų – **{d['pit_delay_violations']}**; perskaičiavimas tik su ≤ t pateikimais: "
          + ", ".join(f"{c['t']} {'✅' if c['identical_after_truncation'] else '❌'}" for c in d["pit_truncation_checks"]) + ".", "",
          "## Datos (ketvirčių pabaigos)", "", "| t | q* | valdytojų | pateikimų | vėluojantys (neįtraukti) | dublikatai | RESTATEMENT | NEW HOLDINGS | nežinomos pataisos |",
          "|---|---|---|---|---|---|---|---|---|"]
    for g in f["grid_dates"]:
        if g.get("status") == "ok":
            L.append(f"| {g['t']} | {g['ref_quarter']} | {g['filers']} | {g['filings_used']} | {g['late_filings_excluded']} | {g.get('duplicate_originals', 0)} | "
                     f"{g.get('restatements_applied', 0)} | {g.get('new_holdings_applied', 0)} | {g.get('unknown_amendments', 0)} |")
    L += ["", "## CUSIP6 ↔ CIK susiejimas", "",
          "Nemokamo oficialaus CUSIP–CIK susiejimo nėra. Susiejama pagal emitento pavadinimą 13F duomenyse ir SEC pavadinimus (dabartinį ir buvusius): "
          "tikslus normalizuotas atitikmuo, kitaip – „branduolys“ be teisinių priesagų; tik vienareikšmiai (vienas CIK). Dviprasmiški – nesusiejami (trūksta, ne klaidingas CIK). "
          "Be to, atitinkantis pavadinimas turi sudaryti ≥ 50 % to CUSIP6 įrašų – kitaip („minority“) tai greičiausiai valdytojo klaida svetimame CUSIP ir nesusiejama.", "",
          f"- CUSIP6 su ≥ 2 pavadinimo pasikartojimais: {f['cusip6_total']}; būsenos: {f['mapping']}.",
          f"- Susietų įmonių: {f['companies_mapped']}; su keliais CUSIP6: {f['companies_multi_cusip6']} (imama didžiausia turėtojų reikšmė – be dvigubo skaičiavimo).", "",
          "Patikros pavyzdžiai (tikėtini CUSIP6 – iš viešų šaltinių, pipeline'e nepatvirtinti):", "", "| Tickeris | CIK | Susieti CUSIP6 | Tikėtinas | 13F pavadinimai |", "|---|---|---|---|---|"]
    for tk, s in f["spot_check"].items():
        L.append(f"| {tk} | {s['cik']} | {', '.join(s['mapped_cusip6']) or '–'} | {s['expected_cusip6_unverified']} | {'; '.join(s['names'])} |")
    L += ["", "## Aprėptis V5 visatoje (2013–2021 metų pabaigos)", "",
          f"- Būsenos (eilutės): {f['status_rows']}.", f"- Pagal kainų buvimą: {f['status_by_priced']}.",
          f"- 0 turėtojų (susieta, niekas neturi): {f['zero_holders_rows']}; trūksta: {f['missing_rows']}.",
          f"- Institucinė dalis (akcijos / apyvartinės akcijos) kvantiliai: {f['own_pct_quantiles']}; > 150 % (įtartinas susiejimas): {f['suspicious_rows']}.",
          f"- Turėtojų skaičius pagal grupę (eilučių su reikšme, mediana, dalis su 0): "
          + "; ".join(f"{'su kainomis' if str(p) == '1' else 'be kainų'} {v}" for p, v in (f.get("holders_by_priced") or {}).items()) + ".",
          "", "Tik įmonės su kainomis (dydis = PIT rinkos kapitalizacija; 0 – mažiausios):", "",
          "| Dydžio kvintilis | eilučių su reikšme | turėtojų mediana | dalis su 0 |", "|---|---|---|---|"]
    for q, v in sorted(f["holders_by_size_quintile"].items()):
        L.append(f"| {q} | {v[0]} | {v[1]} | {pct(v[2])} |")
    if f.get("holders_by_size_quintile_unpriced_public_float"):
        L += ["", "Įmonės be kainų (dydis = public float, ne kapitalizacija; tik orientacinis):", "", "| Dydžio kvintilis | eilučių su reikšme | turėtojų mediana | dalis su 0 |", "|---|---|---|---|"]
        for q, v in sorted(f["holders_by_size_quintile_unpriced_public_float"].items()):
            L.append(f"| {q} | {v[0]} | {v[1]} | {pct(v[2])} |")
    L += ["", "| Metai | Būsenos |", "|---|---|"] + [f"| {y} | {v} |" for y, v in sorted(f["status_by_year"].items())]
    L += ["", "## Žinomi apribojimai", "",
          "- Susiejimas pagal pavadinimą: dalis emitentų nesusieta arba dviprasmiški; galimos retos klaidos (tikrinama institucinės dalies tikėtinumu).",
          "- Keli CUSIP6 vienai įmonei: turėtojų skaičius – didžiausias, ne sąjunga (galimas nedidelis neįvertinimas).",
          "- 13F apima tik valdytojus, turinčius ≥ 100 mln. $ 13F vertybinių popierių; mažų įmonių turėtojai gali būti nepilni.",
          "- Duomenys „kaip pateikta“ (SEC įspėjimas): galimi pasikartojimai ir neatitikimai.",
          "- Pateikimai po paskutinio rinkinio pabaigos (vėluojantys) – nežinomi naujausioms datoms.",
          "- Rodiklis nevaliduotas kaip grąžos prognozuotojas – tik aprašomasis.", ""]
    return "\n".join(L)


def quarterly_doc(res):
    q = res.get("quarterly", {})
    L = ["# InvestAI V5 – 4.3 etapas: ketvirtiniai PIT finansiniai požymiai", "", head(res), ""]
    if q.get("_status") != "ok":
        return "\n".join(L + [f"Skyrius nepavyko: {q.get('error')}", ""])
    L += ["## PIT ir duomenų taisyklės", "",
          "- Šaltinis – SEC companyfacts per `v3.xbrl.company_series`: tik USD, 10-K / 10-Q (ir /A) formos; tam pačiam laikotarpiui – anksčiausiai pateikta versija "
          "(vėlesni pataisymai nenaudojami, kaip V3–V5).",
          "- Ketvirčiai – iš 3 mėn. faktų arba YTD skirtumų (Q4 = metai − 9 mėn.); išvestinio ketvirčio pateikimo data – vėliausia iš naudotų.",
          "- Datai t naudojamos tik reikšmės su pateikimo data ≤ t ir laikotarpiu ≤ t; naujausias ketvirtis senesnis nei "
          f"{q['max_age_days']} d. – požymis nežinomas.",
          f"- „Tas pats ketvirtis prieš metus“ – pabaiga ± {q['match_days']} d. (skirtingi finansiniai metai, 52/53 sav.).",
          "- Ketvirtiniai ir metiniai laikotarpiai nemaišomi; santykiai – tik tos pačios pabaigos reikšmėms.",
          "- Trūkstama reikšmė – None (niekada 0); santykiai su vardikliu ≤ 0 – None.",
          f"- PIT apsauga: {q['pit_sample']} atsitiktinių eilučių perskaičiuota iš faktų, nupjautų ties t – skirtumų **{q['pit_diffs']}**.",
          "- Kilmė: kiekvienam požymiui saugoma (eilutė, laikotarpio pabaiga, pateikimo data, XBRL žyma).", "",
          "## Požymiai ir aprėptis", "", "| Požymis | Apibrėžimas | Formulė | Visa visata | Ne finansų įmonės | Su kainomis | Be kainų | p10 / mediana / p90 |",
          "|---|---|---|---|---|---|---|---|"]
    for k in QF.FEATURES:
        dd = q["distribution"][k]
        L.append(f"| `{k}` | {q['features'][k]['definition']} | {q['features'][k]['formula']} | {pct(q['coverage_all'][k])} | {pct(q['coverage_non_financial'][k])} | "
                 f"{pct(q['coverage_by_priced']['1'][k] if '1' in q['coverage_by_priced'] else q['coverage_by_priced'].get(1, {}).get(k))} | "
                 f"{pct(q['coverage_by_priced']['0'][k] if '0' in q['coverage_by_priced'] else q['coverage_by_priced'].get(0, {}).get(k))} | "
                 + (f"{mln(dd['p10'])} / {mln(dd['median'])} / {mln(dd['p90'])} mln. $ |" if k in USD_FEATS else f"{num(dd['p10'])} / {num(dd['median'])} / {num(dd['p90'])} |"))
    L += ["", "## Aprėptis pagal metus (pasirinkti požymiai)", "", "| Metai | q_rev | q_rev_yoy | q_rev_accel_pp | q_gm | ttm_fcf | q_current_ratio |", "|---|---|---|---|---|---|---|"]
    for y, c in sorted(q["coverage_by_year"].items()):
        L.append(f"| {y} | {pct(c['q_rev'])} | {pct(c['q_rev_yoy'])} | {pct(c['q_rev_accel_pp'])} | {pct(c['q_gm'])} | {pct(c['ttm_fcf'])} | {pct(c['q_current_ratio'])} |")
    L += ["", "## Pagal finansų klasę", "", "| Klasė | q_rev | q_gm | ttm_fcf | q_current_ratio |", "|---|---|---|---|---|"]
    for k, c in q.get("coverage_by_fin_class", {}).items():
        L.append(f"| {k} | {pct(c['q_rev'])} | {pct(c['q_gm'])} | {pct(c['ttm_fcf'])} | {pct(c['q_current_ratio'])} |")
    L += ["", "## Apribojimai", "", "- Bendrasis pelnas žymimas ne visų įmonių (aprėptis mažesnė).",
          "- Bankams ir draudikams bendroji marža, FCF ir einamasis likvidumas neprasmingi – strategijose jie neįtraukiami (D5).",
          "- Anksčiausios versijos taisyklė: vėlesni pataisymai, žinomi t datai, nenaudojami (nuoseklumas su V5).",
          "- `q_debt_lt` naudoja LongTermDebt / LongTermDebtNoncurrent (žymos gali skirtis tarp įmonių).",
          "- Požymiai aprašomieji; modeliuose dar nenaudoti.", ""]
    return "\n".join(L)


def survival_doc(res):
    s = res.get("survival", {})
    L = ["# InvestAI V5 – 4.3 etapas: Financial Survival perskaičiavimas pilnoje visatoje", "", head(res), "",
         "> Tai **finansinio žlugimo** (bankrotas arba išbraukimas be įsigijimo per 36 mėn.) modelio vertinimas, **ne grąžos prognozė**. "
         "Tik walk-forward vertinimas su embargo; modelis neišsaugomas ir nenaudojamas jokiems reitingams ar signalams. "
         "Specifikacija ta pati kaip V4 (požymiai, HGB / logit); pakeista tik visata.", ""]
    if s.get("_status") != "ok":
        return "\n".join(L + [f"Skyrius nepavyko: {s.get('error')}", ""])
    u, v4 = res.get("universe", {}), s["v4_reference"]
    lab = s["labels"]
    L += ["## Visatos pokytis", "", "| | V4 (užšaldyta) | V5 4.3 |", "|---|---|---|",
          f"| Eilučių su etikete | {v4['rows']} | {lab['rows_with_label']} |",
          f"| Dalis su kainomis | {pct(v4['priced_share'])} | {pct(lab['by_priced'].get('1', lab['by_priced'].get(1, {})).get('n', 0) / max(1, lab['rows_with_label']))} |",
          f"| Žlugimo dažnis (S2) | {pct(v4['S2_rate'])} | {pct(lab['S2_pos'] / max(1, lab['rows_with_label']))} |",
          f"| Bankrotų (S1) teigiamų | – | {lab['S1_pos']} |", "",
          "V4 visata atmesdavo ~81,5 % įmonių be kainų (500 d. viešosios dalies taisyklė); V5 naudoja ≤ 600 d. Įmonės be kainų lieka – "
          "jų išėjimai iš SEC duomenų, todėl žlugimo etiketėms išlikimo šališkumas netaikomas.", "",
          "## Etikečių ir požymių prieinamumas", "", "| Grupė | n | S2 teigiamų | S1 teigiamų | S2 dažnis | be etiketės |", "|---|---|---|---|---|---|"]
    for p, x in lab["by_priced"].items():
        L.append(f"| {'su kainomis' if str(p) == '1' else 'be kainų'} | {x['n']} | {x['S2_pos']} | {x['S1_pos']} | {pct(x['S2_rate'])} | "
                 f"{lab['label_missing_by_priced'].get(p, lab['label_missing_by_priced'].get(str(p)))} |")
    L += ["", "Išėjimų tipai per 36 mėn. (SEC duomenys; iš jų – S1 ir S2):", "", "| Grupė | Tipai |", "|---|---|"]
    L += [f"| {'su kainomis' if str(p) == '1' else 'be kainų'} | {v} |" for p, v in (lab.get("exit_types_by_priced") or {}).items()]
    L += ["", "| Požymis | trūksta (su kainomis) | trūksta (be kainų) |", "|---|---|---|"]
    for f_, (a, b) in s["feature_missing_by_priced"].items():
        L.append(f"| `{f_}` | {pct(a)} | {pct(b)} |")
    v4s = s.get("v4_spec_on_v5_universe", {})
    L += ["", "## A. V4 specifikacija pilnoje visatoje (tas pats kodas: fs_hgb, fs_logit, atsitiktinis; testas 2017–2021)", ""]
    if "error" in v4s:
        L.append(f"Nepavyko: {v4s['error']}")
    else:
        L += ["| Modelis | S2 n / teig. | S2 AUC | S2 AUC dydžio grupėse | S2 tikslumas top 30 dydžio grupėse | S1 AUC | V4 (užšaldyta) S2 AUC |", "|---|---|---|---|---|---|---|"]
        for m, ref in (("fs_hgb", v4["fs_hgb_S2_auc"]), ("fs_logit", v4["fs_logit_S2_auc"]), ("random", None)):
            x2, x1 = (v4s.get(m) or {}).get("S2") or {}, (v4s.get(m) or {}).get("S1") or {}
            L.append(f"| {m} | {x2.get('n')} / {x2.get('pos')} | {num(x2.get('auc'))} | {num(x2.get('sn_auc'))} | {pct(x2.get('wg_p_at_30'))} | {num(x1.get('auc'))} | {num(ref)} |")
        b = v4s.get("fs_hgb_vs_random_S2") or {}
        a = b.get("sn_auc_diff") or {}
        L += ["", f"fs_hgb prieš atsitiktinį (S2, AUC dydžio grupėse): Δ {num(a.get('mean'))} [95 % PI {num((a.get('ci95') or [None, None])[0])}; "
              f"{num((a.get('ci95') or [None, None])[1])}]; geriau {b.get('years_wg_p30_better')} iš {b.get('years')} metų.",
              f"Bazinis S2 dažnis teste {pct(((v4s.get('fs_hgb') or {}).get('S2') or {}).get('base'))}; 30 rizikingiausių pagal fs_hgb kiekvienoje dydžio grupėje – "
              f"S2 dažnis {pct((v4s.get('riskiest_wg30') or {}).get('S2_rate'))}, 30 saugiausių – {pct((v4s.get('safest_wg30') or {}).get('S2_rate'))}.",
              "Pastaba: V4 dydžio grupės įmonėms be kainų skaičiuojamos pagal public float (ne rinkos kapitalizaciją) – grupių palyginimas apytikslis."]
    for target, title in (("distress36", "Žlugimas (S2 = distress36)"), ("bk36", "Bankrotas (S1 = bk36)")):
        r = s.get(target, {})
        L += ["", f"## B. {title} – V5 vertinimo karkasas, V4 požymiai, testas 2015–2021, embargo 3 m.", ""]
        if not r.get("metrics"):
            L.append(f"Nevertinta: {r.get('folds')}")
            continue
        L += ["| Modelis / baseline | n | teig. | AUC | PR-AUC | top 10 % tikslumas |", "|---|---|---|---|---|---|"]
        for k, m in r["metrics"].items():
            L.append(f"| {k} | {m['n']} | {m['pos']} | {num(m['auc'])} | {num(m['pr_auc'])} | {pct((m.get('top10') or {}).get('precision'))} |")
        L += ["", "| Palyginimas | ΔAUC [95 % PI] | p |", "|---|---|---|"]
        for k, c in r["comparisons"].items():
            a = (c or {}).get("auc_diff") or {}
            ci = a.get("ci95") or [None, None]
            L.append(f"| {k} | {num(a.get('mean'))} [{num(ci[0])}; {num(ci[1])}] | {num(a.get('p_one_sided'))} |")
        L += ["", "Pagal grupę (AUC):", ""] + [f"- {grp}: " + ", ".join(f"{k} {num(m['auc'])}" for k, m in ms.items()) for grp, ms in r.get("by_priced", {}).items()]
        L.append(f"- Teigiamų pagal grupę (testas): {r.get('by_priced_pos')}")
    sp = s.get("selection_probe", {})
    L += ["", "## Atrankos šališkumas", "",
          f"- Ar V4 žlugimo požymiai atskiria „su kainomis“ nuo „be kainų“ (HGB, mokymas ≤ 2016, testas 2017–2021): AUC **{num(sp.get('auc_priced_vs_unpriced'))}** "
          "(0,5 – neatskiria). Kuo aukštesnis, tuo labiau modelis visoje visatoje gali mokytis atrankos, ne finansinės būklės.",
          f"- Didžiausi trūkumų skirtumai tarp grupių: {sp.get('missing_gap_top')}.",
          "- Todėl rezultatai pateikiami ir atskirai pagal grupę; išvados – tik apie žlugimo rikiavimą, ne apie grąžą.", "",
          "## Apribojimai", "", "- `delisted_other` ≠ bankrotas (gali būti savanoriškas išregistravimas ar perėjimas į OTC); S1 ir S2 vertinami atskirai.",
          "- Testo metai persidengia rinkos režimais; bankrotų mažai – PI plačios.", "- Kalibracija nevertinama – balai nėra tikimybės.",
          "- Modelis nėra produkcinis ir nenaudojamas jokiam rikiavimui.", ""]
    return "\n".join(L)


def parser_doc(pa):
    L = ["# InvestAI V5 – 4.3 etapas: 10-K skaidytuvo patikra", "", f"Sugeneruota {pa.get('generated')} · sėkla `{pa.get('seed')}`", "",
         "## Imties metodika", "",
         "SEC `company_tickers_exchange.json` (NYSE, Nasdaq, NYSE American, CBOE) → tvarka pagal sha256(sėkla + CIK) → pirmos ≤ 500 įmonių, kurių naujausias "
         "originalus 10-K pateiktas per 30 mėn. → SIC skyrių kvotos (po 8), likutis – eilės tvarka. Įvertinimas – automatinės euristikos "
         "(ilgis, raktažodžiai, kryžminės nuorodos, parašų / įgaliojimų / auditoriaus išvados tekstas, kitų punktų antraštės), ne rankinė peržiūra.", "",
         f"- Dokumentų: **{pa['n_documents']}** (išanalizuota {pa['n_parsed']}); patikrinta kandidatų: {pa['sample_meta'].get('candidates_tried')}.",
         f"- Pasirinktas originalus 10-K: {pa['original_selected']}/{pa['n_documents']}; atvejų, kai naujausias metinis buvo 10-K/A (pasirinktas originalas): "
         f"{pa['latest_annual_was_amendment']}.",
         f"- Pateikimo data teisinga (≤ šiandien, atitinka priėmimo datą ± 3 d.): {pa['filing_date_ok']}/{pa['n_documents']}.",
         f"- Imtis pagal SIC skyrių: {pa['sample_meta'].get('by_division')}.", "",
         "## Ištraukimo kokybė pagal dalį", "", "| Dalis | ok | kryžminė nuoroda | nereikalaujama | per trumpa | nėra | įtartinas priskyrimas | užteršta | ribos nuotėkis | ok dalis |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for it, name in (("1", "Item 1 Business"), ("1a", "Item 1A Risk Factors"), ("7", "Item 7 MD&A"), ("8", "Item 8 / pastabos")):
        c = pa["summary"].get(it, {})
        n = sum(c.values()) or 1
        L.append(f"| {name} | {c.get('ok', 0)} | {c.get('cross_reference', 0)} | {c.get('not_required', 0)} | {c.get('short', 0)} | {c.get('missing', 0)} | "
                 f"{c.get('suspect_assignment', 0)} | {c.get('contaminated', 0)} | {c.get('boundary_leak', 0)} | {pct(c.get('ok', 0) / n)} |")
    ok_all = sum(1 for d in pa["documents"] if "error" not in d and all(d[i]["status"] in ("ok", "not_required") for i in ("1", "1a", "7", "8")))
    L += ["", f"Visos keturios dalys tinkamos (ok arba nereikalaujama): **{ok_all}/{pa['n_parsed']}**.", "",
          "## Pagal SIC skyrių (ne-ok būsenos)", "", "| Skyrius | Ne-ok būsenos |", "|---|---|"]
    for dv, c in sorted(pa["by_division"].items()):
        bad = {k: v for k, v in c.items() if not k.endswith(":ok")}
        L.append(f"| {dv} | {bad or '–'} |")
    L += ["", "## Nesėkmių pavyzdžiai", "", "| Tickeris | SIC | Skyrius | 1 | 1A | 7 | 8 | Pirmos eilutės (1 / 7) |", "|---|---|---|---|---|---|---|---|"]
    for d in pa["documents"]:
        if "error" in d:
            L.append(f"| {d['ticker']} | {d['sic']} | {d['division']} | klaida: {d['error'][:80]} | | | | |")
            continue
        st = [d[i]["status"] for i in ("1", "1a", "7", "8")]
        if any(x not in ("ok", "not_required") for x in st):
            L.append(f"| {d['ticker']} | {d['sic']} | {d['division']} | " + " | ".join(st) + f" | {d['1']['head'][:60]!r} / {d['7']['head'][:60]!r} |")
    return "\n".join(L)


def write_all(out_dir="out_v5", root="."):
    res = json.load(open(os.path.join(out_dir, "stage4_results.json")))
    files = {"INVESTAI_V5_STAGE4_13F_VALIDATION.md": f13_doc(res), "INVESTAI_V5_STAGE4_QUARTERLY_FEATURES.md": quarterly_doc(res),
             "INVESTAI_V5_STAGE4_SURVIVAL_RECALCULATION.md": survival_doc(res)}
    pp = os.path.join(out_dir, "stage4_parser_audit.json")
    if os.path.exists(pp):
        files["INVESTAI_V5_STAGE4_10K_PARSER_AUDIT.md"] = parser_doc(json.load(open(pp)))
    for name, text in files.items():
        open(os.path.join(root, name), "w").write(text + "\n")
    return list(files)


if __name__ == "__main__":
    print(write_all())
