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
        L.append(f"| {tk} | {s['cik']} | {', '.join(s['mapped_cusip6']) or '–'} | {s['expected_cusip6_unverified']} "
                 f"({(s.get('expected_status') or ['', '–'])[1]}{', ' + ('susietas' if (s.get('expected_status') or [None])[0] == s['cik'] else 'NE šiai įmonei') if s.get('expected_status') else ''}) | "
                 f"{'; '.join(f'{n.strip()} ({c})' for n, c in (s.get('expected_top_names') or [])[:3]) or '; '.join(s['names'])} |")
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
    L += ["", "## Susiejimo patikrinimo istorija (šis etapas)", "",
          "1. Pirmasis variantas (pavadinimų aibės, tik vienareikšmiai): tikri didelių įmonių CUSIP6 (pvz., Apple 037833) tapdavo „dviprasmiški“, nes "
          "tarp tūkstančių įrašų pasitaikydavo kitos įmonės pavadinimas; įmonė buvo susiejama tik su klaidingais (įvedimo klaidų) CUSIP6 – "
          "didžiausių įmonių turėtojų mediana buvo neįtikėtinai maža (7). Rezultatas atmestas.",
          "2. Antrasis (≥ 50 % dominavimas, bet bet koks kitos įmonės pavadinimas – dviprasmybė): tikri CUSIP6 vis dar atmetami; "
          "turėtojų mediana daugelyje dydžio grupių – 0. Atmestas.",
          "3. Galutinis: kiekvienam CIK sumuojami jį atitinkančių pavadinimų pasikartojimai; susiejama, jei vienas CIK turi ≥ 50 % CUSIP6 įrašų. "
          "Visų 6 patikros įmonių tikėtini CUSIP6 susieti teisingai; turėtojų mediana auga su dydžiu (žr. lentelę). Įvedimo klaidų CUSIP6, kuriuose "
          "vyrauja tos pačios įmonės pavadinimas, taip pat susiejami – dėl didžiausios reikšmės taisyklės jie rezultato nedidina.",
          "", "## Žinomi apribojimai", "",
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
          "## Etikečių ypatumas: bankrotai beveik vien tarp įmonių be kainų", "",
          f"- S1 (bankrotas per 36 mėn.) teigiamų: be kainų {((lab.get('by_priced') or {}).get('0') or {}).get('S1_pos')}, su kainomis "
          f"{((lab.get('by_priced') or {}).get('1') or {}).get('S1_pos')}. Įmonių su kainomis bankrotai SEC duomenyse dažniausiai matomi kaip "
          "`delisted_other` (išbraukimas iš biržos anksčiau nei bankroto pranešimas), todėl S1 iš esmės aprašo įmones be kainų.",
          "- Kadangi modelis gali atskirti grupes (atrankos AUC aukščiau), S1 ir S2 AUC visoje visatoje iš dalies atspindi skirtumą tarp grupių, "
          "ne tik finansinę būklę. Patikimesnis rodiklis – AUC kiekvienoje grupėje atskirai.",
          f"- S2 (žlugimas) įmonėms su kainomis: hgb AUC {num((((s.get('distress36') or {}).get('by_priced') or {}).get('su kainomis') or {}).get('hgb', {}).get('auc'))}, "
          f"be kainų – {num((((s.get('distress36') or {}).get('by_priced') or {}).get('be kainų') or {}).get('hgb', {}).get('auc'))}; "
          "įmonėms su kainomis modelis veikia gerokai silpniau; bendras AUC iš dalies atspindi grupių skirtumą.",
          "- Su V4 užšaldytu rezultatu tiesiogiai lyginti negalima: kita visata (įtrauktos įmonės be kainų), kiti testo metai.", "",
          "## Apribojimai", "", "- `delisted_other` ≠ bankrotas (gali būti savanoriškas išregistravimas ar perėjimas į OTC); S1 ir S2 vertinami atskirai.",
          "- Testo metai persidengia rinkos režimais; bankrotų mažai – PI plačios.", "- Kalibracija nevertinama – balai nėra tikimybės.",
          "- Modelis nėra produkcinis ir nenaudojamas jokiam rikiavimui.", ""]
    return "\n".join(L)


def parser_doc(pa, before=None):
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
    agents = {}
    for d in pa["documents"]:
        ag = (d.get("accession") or "")[:10]
        a = agents.setdefault(ag, [0, 0])
        a[0] += 1
        a[1] += int("error" in d or any(d[i]["status"] not in ("ok", "not_required") for i in ("1", "1a", "7", "8")))
    L += ["", "## Pagal pateikimo agentą (accession prefiksas)", "",
          "Nesėkmės labiau priklauso nuo to, kas paruošė HTML (pateikimo agentas), nei nuo pramonės šakos.", "",
          "| Agentas (CIK) | Dokumentų | Su ne-ok dalimi |", "|---|---|---|"]
    for ag, (n, b) in sorted(agents.items(), key=lambda kv: (-kv[1][1], -kv[1][0])):
        if b or n >= 3:
            L.append(f"| {ag} | {n} | {b} |")
    if before:
        L += ["", "## Prieš ir po pataisymų (ta pati imtis)", "", "| Dalis | ok prieš | ok po |", "|---|---|---|"]
        for it in ("1", "1a", "7", "8"):
            L.append(f"| {it} | {before['summary'].get(it, {}).get('ok', 0)} | {pa['summary'].get(it, {}).get('ok', 0)} |")
        bd = {d["ticker"]: d for d in before["documents"]}
        ok_b = sum(1 for d in before["documents"] if "error" not in d and all(d[i]["status"] in ("ok", "not_required") for i in ("1", "1a", "7", "8")))
        L += ["", f"Visos keturios dalys tinkamos: prieš {ok_b}/{before['n_parsed']}, po {ok_all}/{pa['n_parsed']}.", "", "Pasikeitę dokumentai:", "",
              "| Tickeris | Prieš (1 / 1A / 7 / 8) | Po |", "|---|---|---|"]
        for d in pa["documents"]:
            b0 = bd.get(d["ticker"])
            if b0 and "error" not in d and "error" not in b0:
                x, y = [b0[i]["status"] for i in ("1", "1a", "7", "8")], [d[i]["status"] for i in ("1", "1a", "7", "8")]
                if x != y:
                    L.append(f"| {d['ticker']} | {' / '.join(x)} | {' / '.join(y)} |")
    L += ["", "## Priežastys ir pataisymai", "",
          "Įgyvendinta (V5 šaka, variklis 1.13, su regresiniais testais):", "",
          "1. `ITEM_RE` skaitydavo „Item 10“–„Item 16“ kaip „Item 1“ (pvz., VNOM 1 punktu laikytas 15 punktas, HCSG – 10 punktas, CDNL – 16 punktas). "
          "Pataisyta: 10–15 tikrinami pirmi, po numerio negali eiti skaitmuo.",
          "2. Kai kurių pateikimo agentų (pvz., 0001493152) HTML lentelėse „Item“, numeris ir pavadinimas yra atskirose ląstelėse – antraštės nebuvo "
          "atpažįstamos (visi 5 šio agento dokumentai be 1, 1A, 7 dalių). Pataisyta: tokios antraštės sujungiamos (`merge_split_headings`).",
          "3. „Items 1 and 2. Business and Properties“ (nafta ir dujos, kasyba) laikoma 1 punktu.", "",
          "Liko (nepataisyta, rekomenduojama kitame etape):", "",
          "- 0001193125 (Donnelley) dokumentai (CDNL, NB, RCKT, HCSG): atpažįstamas tik turinys (antraštė „Item 1.“, pavadinimas, puslapio numeris); "
          "tekste skyriai pažymėti kitaip (tikėtina – tik pavadinimu be „Item“ arba suskaidytu stiliumi). Reikia pavadinimais grįsto atsarginio skaidymo.",
          "- GJH (trust sertifikatai, SIC 6189): dauguma punktų „Not applicable“ – trumpumas teisėtas; tokie emitentai turėtų būti žymimi atskirai.",
          "- CHCI: dokumente iš viso nėra 1A punkto (mažesnė ataskaitas teikianti įmonė) – „missing“ teisėtas, turėtų būti „not_required“.",
          "- OSW, TIPT 1A „short“: tikėtina, kad 1A tekste nurodoma kita vieta arba antraštė yra turinyje – reikia rankinės peržiūros.",
          "- GLRE 7 „contaminated“, CXW 7 „suspect_assignment“: euristikos gali klysti (tekstas ilgas ir, tikėtina, teisingas) – reikia rankinės peržiūros.", "",
          "Apribojimai: būsenos nustatomos automatinėmis euristikomis, ne rankine peržiūra; „ok“ gali būti klaidinga (pvz., CDNL prieš pataisymą: 1 punktu "
          "laikytas 16 punktas buvo pažymėtas „ok“). Imtis – 80 dokumentų, naujausi originalūs 10-K; išvados apie visus 10-K negalimos.",
          "", "## Nesėkmių pavyzdžiai", "", "| Tickeris | SIC | Skyrius | 1 | 1A | 7 | 8 | Pirmos eilutės (1 / 7) |", "|---|---|---|---|---|---|---|---|"]
    for d in pa["documents"]:
        if "error" in d:
            L.append(f"| {d['ticker']} | {d['sic']} | {d['division']} | klaida: {d['error'][:80]} | | | | |")
            continue
        st = [d[i]["status"] for i in ("1", "1a", "7", "8")]
        if any(x not in ("ok", "not_required") for x in st):
            L.append(f"| {d['ticker']} | {d['sic']} | {d['division']} | " + " | ".join(st) + f" | {d['1']['head'][:60]!r} / {d['7']['head'][:60]!r} |")
    return "\n".join(L)


def write_all(out_dir="out_v5", root=".", tests_line="", changed=()):
    res = json.load(open(os.path.join(out_dir, "stage4_results.json")))
    files = {"INVESTAI_V5_STAGE4_13F_VALIDATION.md": f13_doc(res), "INVESTAI_V5_STAGE4_QUARTERLY_FEATURES.md": quarterly_doc(res),
             "INVESTAI_V5_STAGE4_SURVIVAL_RECALCULATION.md": survival_doc(res)}
    pp = os.path.join(out_dir, "stage4_parser_audit.json")
    pa = json.load(open(pp)) if os.path.exists(pp) else None
    if pa:
        bp = os.environ.get("PARSER_AUDIT_BEFORE")
        files["INVESTAI_V5_STAGE4_10K_PARSER_AUDIT.md"] = parser_doc(pa, json.load(open(bp)) if bp and os.path.exists(bp) else None)
    reg = json.load(open(os.path.join(os.path.dirname(__file__), "data_sources.json")))
    files["INVESTAI_V5_STAGE4_DATA_PREPARATION_REPORT.md"] = prep_doc(res, reg, pa, tests_line, changed)
    for name, text in files.items():
        open(os.path.join(root, name), "w").write(text + "\n")
    return list(files)


def registry_table(reg):
    L = ["| ID | Teikėjas / rinkinys | Kategorija | Komercinis naudojimas | Rodymo teisės | Išvestiniai rezultatai | Patvirtinimas | Apribojimai |",
         "|---|---|---|---|---|---|---|---|"]
    for s in reg["sources"]:
        r = s.get("legacy_v1") or s          # 4.4: schema v2 – 4.3 lentelei naudojami tuometiniai (v1) laukai
        if "commercial_use" not in r:
            continue
        L.append(f"| `{s['id']}` | {s['provider']} – {s['dataset']} | {s['category']} | {r['commercial_use']} | {r['display_rights']} | "
                 f"{r['derivative_outputs']} | {s['approval_status']} | {'; '.join(s.get('restrictions') or [])} |")
    return L


def prep_doc(res, reg, pa, tests_line, changed):
    from . import fin_class as FC
    from . import strategies as ST
    fc, el = res.get("fin_class", {}), res.get("eligibility", {})
    L = ["# InvestAI V5 – 4.3 etapas: patvirtintas duomenų paruošimas (ataskaita)", "", head(res), "",
         "> Šis etapas – tik duomenų paruošimas. Nėra reitingų, rekomendacijų, signalų, naujų AI tyrimų ar produkcinių pakeitimų. "
         "Tinkamumo būsenos (ELIGIBLE ir kt.) reiškia tik „patenka į tyrimo visatą“, ne pirkimo ar pardavimo signalą.", "",
         "## 1. Įgyvendinti sprendimai", "",
         "| Sprendimas | Įgyvendinimas |", "|---|---|",
         "| D1 – jokių mokamų duomenų | Nepirkta; jokių mokamų API užklausų; EODHD Personal nenaudojamas jokiems rezultatams; architektūra – per šaltinių registrą (`v5/data_sources.json`), kad būsimas komercinis teikėjas būtų pridėtas kaip naujas šaltinis. |",
         "| D2 – būsimas komercinis SaaS | Šaltinių registras su licencijavimo laukais; Yahoo / yfinance – tik vidiniams tyrimams (REQUIRES_REVIEW), ne komerciniams ar viešiems rezultatams; `public_output_allowed()` grąžina „ne“, kol teisės nepatvirtintos. Esamos produkcinės integracijos nekeistos. |",
         "| D3 – 13F kaip eksperimentinis dėmesio proxy | `v5/f13.py`, `v5/run_13f.py`; pateikimo datos, ≥ 45 d. vėlavimas, 0 ≠ trūksta, kilmė, nuotėkio testai; tik aprašomasis, ne atrankos kriterijus. Žr. `INVESTAI_V5_STAGE4_13F_VALIDATION.md`. |",
         "| D4 – tinkamumo ribos | `v5/strategies.py` (atskirai kiekvienai strategijai, su data ir priežastimi), `v5/eligibility.py`; tik PIT kapitalizacija ir likvidumas; neoptimizuota. |",
         "| D5 – bankai ir draudikai neįtraukiami | `v5/fin_class.py` (SIC); duomenys saugomi; nesuderinami bendrieji rodikliai blokuojami (`derived.py`); paruošta būsimam Financial Institutions keliui. |", "",
         "## 2. Pakeisti failai (V5 šaka)", ""] + [f"- `{c}`" for c in changed] + ["",
         "Nekeista: `main`, produkcinės darbo eigos (`bot.yml` ir kt.), Telegram botas, svetainė, užšaldyti V1–V4 rezultatai ir `research_registry/` ataskaitos.", "",
         "## 3. Duomenų šaltinių registras (licencijavimas)", "",
         f"Registras: `v5/data_sources.json` (versija {reg.get('version')}). Kategorijos: {', '.join(reg.get('categories', []))}. Neaiškios teisės – REQUIRES_REVIEW.", ""]
    L += registry_table(reg)
    L += ["", "SEC prieiga (`v5/sec_client.py`): deklaruotas User-Agent (be jo klientas nesukuriamas), ≤ 8 užklausos/s (SEC riba – 10), talpykla, "
          "pakartojimai su eksponentine pauze (1, 2, 4 … ≤ 60 s) esant 429 / 5xx / ryšio klaidoms.", "",
          "## 4. Finansų institucijų klasifikacija (R5)", "",
          f"- Bankai (SIC): {', '.join(f'{a}–{b}' if a != b else str(a) for a, b in FC.BANK_RANGES)}.",
          f"- Draudikai (SIC): {', '.join(map(str, sorted(FC.INSURER)))}.",
          f"- Neįtraukiami į keturias strategijas: {', '.join(FC.EXCLUDED_FROM_STRATEGIES)}; kiti finansų sektoriaus (`other_financial`) – įtraukiami.",
          f"- Bankams ir draudikams neskaičiuojama: {', '.join(FC.INCOMPATIBLE_METRICS)}.", "",
          "| Klasė | Eilučių | Įmonių |", "|---|---|---|"]
    for k, v in (fc.get("rows_by_class") or {}).items():
        L.append(f"| {k} | {v} | {(fc.get('companies_by_class') or {}).get(k)} |")
    L += ["", "Dviprasmiški SIC kodai (eilutės):", "", "| SIC | Aprašas | Sprendimas | Eilučių |", "|---|---|---|---|"]
    for sic, n in (fc.get("ambiguous_sic_rows") or {}).items():
        dec = "draudikas (neįtraukiama)" if int(sic) in FC.INSURER else "other_financial (įtraukiama)"
        L.append(f"| {sic} | {FC.AMBIGUOUS.get(int(sic), '')} | {dec} | {n} |")
    L += ["", f"Be SIC: {fc.get('missing_sic_rows')} eilučių (klasė `unknown`: nelaikoma banku ar draudiku, tinkamumas vertinamas pagal kapitalizaciją ir "
          "likvidumą, klasė pažymima peržiūrai). Bankai / draudikai pagal kainų buvimą: "
          f"{fc.get('bank_insurer_by_priced')}.", "", "| Metai | Bankai | Draudikai | Kiti finansų | Ne finansų |", "|---|---|---|---|---|"]
    for y, c in sorted((fc.get("by_year") or {}).items()):
        L.append(f"| {y} | {c.get('bank', 0)} | {c.get('insurer', 0)} | {c.get('other_financial', 0)} | {c.get('non_financial', 0)} |")
    L += ["", "Pavyzdžiai: " + "; ".join(f"{k}: " + ", ".join(f"{e[1]} ({e[3]})" for e in v[:6]) for k, v in (fc.get("examples") or {}).items()), "",
          "Ribiniai atvejai ir apribojimai:", "",
          "- SIC – dabartinis (SEC submissions), ne istorinis; įmonės, pakeitusios veiklą, gali būti priskirtos pagal naują SIC.",
          "- 6324 (sveikatos planai, pvz., HUM) priskirti draudikams – neįtraukiami, nors dalis bendrųjų rodiklių jiems tinka; peržiūrėti.",
          "- Vartojimo kreditų, kortelių, hipotekos bendrovės (6141, 6153, 6159, 6162 ir pan.) bei brokeriai (6211) – `other_financial`, įtraukiami; jų marža ir FCF interpretuojami atsargiai.",
          "- REIT (6798) įtraukiami; FFO nėra – bendrieji rodikliai tinka tik iš dalies.",
          "- Bankų eilučių 2012–2017 m. gerokai mažiau nei nuo 2018 m.: tikėtina priežastis – universalios pajamų žymos (Revenues) bankų XBRL pradėtos naudoti vėliau, o visata reikalauja pajamų. Nepatikrinta.", "",
          "Būsimas Financial Institutions kelias (neįgyvendinta): CET1, Tier 1, NPL, atidėjiniai, NIM, ROTCE, draudikų mokumas (RBC / Solvency). "
          "Šie rodikliai daugiausia nėra SEC companyfacts (reguliavimo ataskaitos – FFIEC, NAIC), todėl reikės atskiro šaltinio ir licencijos peržiūros.", "",
          "## 5. Tinkamumas pagal strategiją (D4)", "",
          "Taisyklės: bankai / draudikai → INELIGIBLE (fin_institution); žinomas neatitikimas nugali trūkstamus duomenis; trūksta PIT kapitalizacijos ar "
          "likvidumo → INSUFFICIENT_EVIDENCE; įmonėms be kainų kapitalizacija nežinoma (public float nenaudojamas). Likvidumas – vidutinė dienos apyvarta $ (PIT). "
          "Ribos parinktos 2026-12-05 savininko sprendimu (D4), neoptimizuotos pagal istorinius rezultatus.", "",
          "| Strategija | Kapitalizacija | Apyvarta / d. | Perbalansavimas | ELIGIBLE | INELIGIBLE | INSUFFICIENT_EVIDENCE | Priežastys |", "|---|---|---|---|---|---|---|---|"]
    for s in ST.STRATEGIES:
        e = el.get(s.key) or {}
        t, st = e.get("thresholds") or {}, e.get("status_total") or {}
        rng = (f"{t.get('mcap_min', 0) / 1e6:.0f} mln. $ – {t['mcap_max'] / 1e9:.0f} mlrd. $" if t.get("mcap_max")
               else f"≥ {t.get('mcap_min', 0) / 1e6:.0f} mln. $")
        L.append(f"| {s.name} | {rng} | {t.get('adv_min', 0) / 1e3:.0f} tūkst. $ | {t.get('rebalancing')} | "
                 f"{st.get('ELIGIBLE', 0)} | {st.get('INELIGIBLE', 0)} | {st.get('INSUFFICIENT_EVIDENCE', 0)} | {e.get('reasons_total')} |")
    mc = el.get("missing_coverage") or {}
    L += ["", f"PIT kapitalizacija žinoma {pct(mc.get('mcap_pit_available'))} eilučių, apyvarta – {pct(mc.get('adv_pit_available'))} (visa visata su įmonėmis be kainų); "
          f"tarp įmonių su kainomis apyvarta žinoma {pct(mc.get('priced_rows_with_adv'))}.", "",
          "Pagal metus (ELIGIBLE / INELIGIBLE / INSUFFICIENT_EVIDENCE):", "", "| Metai | " + " | ".join(s.name for s in ST.STRATEGIES) + " |",
          "|---|" + "---|" * len(ST.STRATEGIES)]
    for y in res.get("years", []):
        cells = []
        for s in ST.STRATEGIES:
            b = ((el.get(s.key) or {}).get("by_year") or {}).get(str(y)) or {}
            cells.append(f"{b.get('ELIGIBLE', 0)} / {b.get('INELIGIBLE', 0)} / {b.get('INSUFFICIENT_EVIDENCE', 0)}")
        L.append(f"| {y} | " + " | ".join(cells) + " |")
    L += ["", "Būsenos NO ACTION, „Rejected by risk filters“ ir „Accepted for further research“ apibrėžtos (`v5/strategies.py` STATUSES), bet šiame etape "
          "nepriskiriamos – rizikos filtrai ir atranka dar neįgyvendinti. NO ACTION visada leistinas rezultatas; bendro reitingo tarp strategijų nėra.", "",
          "## 6. R3 rodikliai (išvestiniai, `v5/research/derived.py`)", "",
          "Kiekvienas rodiklis turi ID, formulę, įvestis su įrodymų ID, laikotarpius, valiutą ir vienetus, skaičiavimo datą, būseną ir žinomus apribojimus. "
          "Trūkstama įvestis niekada nelaikoma 0 – rodiklis pažymimas `unavailable` su priežastimi.", "",
          "| Rodiklis | Formulė | Rūšis | Apribojimai |", "|---|---|---|---|",
          "| `roic_proxy` | veiklos pelnas / vid.(IC_t, IC_t−1); IC = nuosavas kapitalas + ilgalaikė skola + trumpalaikė skola − pinigai | santykis | Prieš mokesčius; reikia abiejų balanso datų; IC ≤ 0 – neskaičiuojama; bankams / draudikams netaikoma. |",
          "| `chg_pp_<marža>` | marža[t] − marža[t−1] | p. p. | Tik palyginami metiniai laikotarpiai (330–400 d.). |",
          "| `cash_conversion` | CFO / grynasis pelnas | kartai | Neprasminga, kai grynasis pelnas ≤ 0. |",
          "| `fcf_conversion` | (CFO − capex) / grynasis pelnas | kartai | Neprasminga, kai grynasis pelnas ≤ 0. |",
          "| `capex_to_cfo` | capex / CFO | santykis | Neprasminga, kai CFO ≤ 0. |",
          "| `sbc_to_revenue` | SBC / pajamos | santykis | SBC atskleidimas skiriasi. |",
          "| `capital_deployed_to_cfo` | (capex + įsigijimai + supirkimai + dividendai) / CFO | santykis | Reikia visų dalių; įsigijimai akcijomis neįtraukti. |",
          "| `fcf`, `fcf_margin`, `fcf_minus_sbc`, `shareholder_returns`, `returns_to_*` | žr. `INVESTAI_V5_DERIVED_METRICS.md` | | |", "",
          "Ketvirtinė pajamų akceleracija, maržų pokyčiai p. p. per metus ir TTM FCF – `INVESTAI_V5_STAGE4_QUARTERLY_FEATURES.md`.", "",
          "## 7. Duomenų aprėptis (santrauka)", ""]
    u = res.get("universe") or {}
    q = res.get("quarterly") or {}
    f = res.get("f13") or {}
    s = res.get("survival") or {}
    L += [f"- Visata 2012–2021: {u.get('rows')} įmonės-metų eilučių ({u.get('companies')} įmonių); su kainomis {u.get('priced')}, be kainų {u.get('unpriced')}.",
          f"- Ketvirtiniai požymiai: q_rev {pct((q.get('coverage_all') or {}).get('q_rev'))}, q_rev_accel_pp {pct((q.get('coverage_all') or {}).get('q_rev_accel_pp'))}, "
          f"q_gm {pct((q.get('coverage_all') or {}).get('q_gm'))}, ttm_fcf {pct((q.get('coverage_all') or {}).get('ttm_fcf'))}; PIT perskaičiavimo skirtumų {q.get('pit_diffs')}.",
          f"- 13F (2013–2021): būsenos {f.get('status_rows')}; 0 turėtojų {f.get('zero_holders_rows')}, trūksta {f.get('missing_rows')}.",
          f"- Financial Survival: eilučių su etikete {((s.get('labels') or {}).get('rows_with_label'))}.",
          f"- 10-K patikra: {pa.get('n_documents') if pa else '–'} dokumentų." if pa else "- 10-K patikra: nėra.", "",
          "## 8. Apsaugos ir testai", ""]
    for gd in res.get("guards") or []:
        L.append(f"- {'✅' if gd['ok'] else '❌'} {gd['name']}")
    L += ["", f"Automatiniai testai: {tests_line}.", "",
          "## 9. Neišspręsti licencijavimo klausimai", "",
          "- SEC duomenys: viešieji, bet komercinio rodymo ir išvestinių rezultatų teisės pažymėtos REQUIRES_REVIEW (reikia teisininko patvirtinimo prieš SaaS).",
          "- Yahoo / yfinance: kainos naudojamos tik vidiniams tyrimams (grąžų etiketės, kapitalizacija, likvidumas); komerciniam ar viešam naudojimui nepatvirtinta – reikės komercinio kainų teikėjo.",
          "- EODHD Personal: nenaudojamas jokiems rezultatams.",
          "- Sharadar / Nasdaq Data Link: nepirkta; licencijos sąlygos neperžiūrėtos (UNCERTAIN).",
          "- Institucinių turėtojų rodiklis (13F): pagrįstas SEC duomenimis, bet CUSIP identifikatoriai priklauso CUSIP Global Services – CUSIP naudojimo SaaS produkte teisės REQUIRES_REVIEW.",
          "- Kainomis pagrįstos istorinės grąžų analizės lieka tiriamosios (D1).", "",
          "## 10. Likęs darbas (laukia peržiūros)", "",
          "- 10-K skaidytuvas: filing-agent specifinis formatavimas (žr. patikros ataskaitą) – pataisyti ir pakartoti patikrą.",
          "- 13F: geresnis CUSIP–CIK susiejimas (pvz., iš 10-K viršelio ar licencijuoto šaltinio), įtartinų > 150 % atvejų peržiūra.",
          "- Bankų / draudikų kelias: reguliavimo duomenų šaltiniai ir licencijos.",
          "- Komercinis kainų teikėjas: teisių peržiūra prieš bet kokius viešus rezultatus.",
          "- Strategijų rizikos filtrai ir „Accepted for further research“ – tik pagal iš anksto registruotą vertinimo planą, po peržiūros.",
          "- 60 mėn. strategijos – ir perspektyvinis vertinimas; 2022 kohorta – tik antrinė.", ""]
    return "\n".join(L)


if __name__ == "__main__":
    import subprocess
    import sys
    tl = sys.argv[1] if len(sys.argv) > 1 else ""
    ch = subprocess.run(["git", "diff", "--name-only", "7f00fff..HEAD"], capture_output=True, text=True).stdout.split()
    print(write_all(tests_line=tl, changed=[c for c in ch if not c.startswith("research_registry/")]))
