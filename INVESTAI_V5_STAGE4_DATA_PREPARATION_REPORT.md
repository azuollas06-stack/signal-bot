# InvestAI V5 – 4.3 etapas: patvirtintas duomenų paruošimas (ataskaita)

Paleidimas: 2026-12-05T20:19:49.323731+00:00 → 2026-12-05T20:33:28.724693+00:00 · duomenų versija `v5s4-v4-d01cd16b41ff42ff-22206450` · būsena **ok**

> Šis etapas – tik duomenų paruošimas. Nėra reitingų, rekomendacijų, signalų, naujų AI tyrimų ar produkcinių pakeitimų. Tinkamumo būsenos (ELIGIBLE ir kt.) reiškia tik „patenka į tyrimo visatą“, ne pirkimo ar pardavimo signalą.

## 1. Įgyvendinti sprendimai

| Sprendimas | Įgyvendinimas |
|---|---|
| D1 – jokių mokamų duomenų | Nepirkta; jokių mokamų API užklausų; EODHD Personal nenaudojamas jokiems rezultatams; architektūra – per šaltinių registrą (`v5/data_sources.json`), kad būsimas komercinis teikėjas būtų pridėtas kaip naujas šaltinis. |
| D2 – būsimas komercinis SaaS | Šaltinių registras su licencijavimo laukais; Yahoo / yfinance – tik vidiniams tyrimams (REQUIRES_REVIEW), ne komerciniams ar viešiems rezultatams; `public_output_allowed()` grąžina „ne“, kol teisės nepatvirtintos. Esamos produkcinės integracijos nekeistos. |
| D3 – 13F kaip eksperimentinis dėmesio proxy | `v5/f13.py`, `v5/run_13f.py`; pateikimo datos, ≥ 45 d. vėlavimas, 0 ≠ trūksta, kilmė, nuotėkio testai; tik aprašomasis, ne atrankos kriterijus. Žr. `INVESTAI_V5_STAGE4_13F_VALIDATION.md`. |
| D4 – tinkamumo ribos | `v5/strategies.py` (atskirai kiekvienai strategijai, su data ir priežastimi), `v5/eligibility.py`; tik PIT kapitalizacija ir likvidumas; neoptimizuota. |
| D5 – bankai ir draudikai neįtraukiami | `v5/fin_class.py` (SIC); duomenys saugomi; nesuderinami bendrieji rodikliai blokuojami (`derived.py`); paruošta būsimam Financial Institutions keliui. |

## 2. Pakeisti failai (V5 šaka)

- `.github/workflows/v5_stage4.yml`
- `out_v5/pytest_stage4.txt`
- `out_v5/stage4/diag_13f.json`
- `out_v5/stage4_parser_audit.json`
- `out_v5/stage4_results.json`
- `tests/test_v5_stage3.py`
- `tests/test_v5_stage4.py`
- `v5/data_sources.json`
- `v5/data_sources.py`
- `v5/eligibility.py`
- `v5/f13.py`
- `v5/fin_class.py`
- `v5/parser_audit.py`
- `v5/quarterly.py`
- `v5/report_stage4.py`
- `v5/research/ai.py`
- `v5/research/derived.py`
- `v5/research/evidence.py`
- `v5/research/report.py`
- `v5/research/run.py`
- `v5/run_13f.py`
- `v5/run_stage4.py`
- `v5/sec_client.py`
- `v5/strategies.py`

Nekeista: `main`, produkcinės darbo eigos (`bot.yml` ir kt.), Telegram botas, svetainė, užšaldyti V1–V4 rezultatai ir `research_registry/` ataskaitos.

## 3. Duomenų šaltinių registras (licencijavimas)

Registras: `v5/data_sources.json` (versija 2026-12-05). Kategorijos: PUBLIC, PERSONAL_USE, COMMERCIAL_LICENSED, INTERNAL_NO_REDISTRIBUTION, UNCERTAIN. Neaiškios teisės – REQUIRES_REVIEW.

| ID | Teikėjas / rinkinys | Kategorija | Komercinis naudojimas | Rodymo teisės | Išvestiniai rezultatai | Patvirtinimas | Apribojimai |
|---|---|---|---|---|---|---|---|
| `sec_companyfacts` | U.S. SEC – XBRL companyfacts (bulk companyfacts.zip, data.sec.gov API) | PUBLIC | REQUIRES_REVIEW | REQUIRES_REVIEW | REQUIRES_REVIEW | APPROVED_INTERNAL_RESEARCH | SEC fair access: ≤ 10 užklausų/s; deklaruotas User-Agent; be nedeklaruotų botų |
| `sec_submissions` | U.S. SEC – submissions (bulk submissions.zip), 8-K punktai, išėjimų tipai | PUBLIC | REQUIRES_REVIEW | REQUIRES_REVIEW | REQUIRES_REVIEW | APPROVED_INTERNAL_RESEARCH | SEC fair access |
| `sec_10k_html` | U.S. SEC – 10-K / 10-Q / 8-K dokumentai (EDGAR Archives) | PUBLIC | REQUIRES_REVIEW | REQUIRES_REVIEW | REQUIRES_REVIEW | APPROVED_INTERNAL_RESEARCH | SEC fair access |
| `sec_fsn` | U.S. SEC – Financial Statement and Notes data sets | PUBLIC | REQUIRES_REVIEW | REQUIRES_REVIEW | REQUIRES_REVIEW | APPROVED_INTERNAL_RESEARCH | SEC fair access |
| `sec_13f` | U.S. SEC – Form 13F data sets (struktūrizuoti, nuo 2013-05 pateikimų) | PUBLIC | REQUIRES_REVIEW | REQUIRES_REVIEW | REQUIRES_REVIEW | APPROVED_INTERNAL_RESEARCH | SEC fair access; duomenys „kaip pateikta“ – gali būti pasikartojimų ir neatitikimų |
| `sec_company_tickers` | U.S. SEC – company_tickers_exchange.json | PUBLIC | REQUIRES_REVIEW | REQUIRES_REVIEW | REQUIRES_REVIEW | APPROVED_INTERNAL_RESEARCH | SEC fair access; istorinių tickerių nėra |
| `yahoo_yfinance` | Yahoo (per neoficialią yfinance biblioteką) – mėnesinės kainos, apimtis, dividendai, splitai | PERSONAL_USE | NOT_APPROVED | NOT_APPROVED | REQUIRES_REVIEW | INTERNAL_RESEARCH_ONLY_REQUIRES_REVIEW | yfinance nėra Yahoo produktas; Yahoo API skirta asmeniniam naudojimui; nelaikyti patvirtintu komerciniu šaltiniu (D2) |
| `eodhd_personal` | EODHD – EOD Historical Data – asmeninis planas (tik aprėpties auditas) | PERSONAL_USE | NOT_APPROVED | NOT_APPROVED | NOT_APPROVED | NOT_APPROVED_FOR_OUTPUTS | asmeniniam, nekomerciniam naudojimui; negalima dalintis duomenimis ar jų išvestiniais rezultatais; viešos svetainės / botai nepadengiami |
| `sharadar_candidate` | Sharadar / Nasdaq Data Link – SEP, SF1 (be išlikimo šališkumo) | UNCERTAIN | REQUIRES_REVIEW | REQUIRES_REVIEW | REQUIRES_REVIEW | NOT_PURCHASED | draudžiamas pardavimas, licencijavimas, komercinis platinimas be atitinkamos licencijos; nepirkti be savininko leidimo (D1) |
| `anthropic_api` | Anthropic – Claude API (Haiku 5.5) – AI tyrimų tekstas | COMMERCIAL_LICENSED | REQUIRES_REVIEW | REQUIRES_REVIEW | REQUIRES_REVIEW | APPROVED_INTERNAL_RESEARCH | ≤ 10 $/mėn.; išvestys gali klysti – tik validuotos; finansinių rekomendacijų reguliavimas – atskira peržiūra |

SEC prieiga (`v5/sec_client.py`): deklaruotas User-Agent (be jo klientas nesukuriamas), ≤ 8 užklausos/s (SEC riba – 10), talpykla, pakartojimai su eksponentine pauze (1, 2, 4 … ≤ 60 s) esant 429 / 5xx / ryšio klaidoms.

## 4. Finansų institucijų klasifikacija (R5)

- Bankai (SIC): 6000–6036, 6061–6062, 6081–6082, 6712.
- Draudikai (SIC): 6311, 6321, 6324, 6331, 6351, 6361, 6399.
- Neįtraukiami į keturias strategijas: bank, insurer; kiti finansų sektoriaus (`other_financial`) – įtraukiami.
- Bankams ir draudikams neskaičiuojama: gross_margin, operating_margin, fcf, fcf_margin, fcf_minus_sbc, returns_to_fcf, roic_proxy, cash_conversion, fcf_conversion, capex_to_cfo, capital_deployed_to_cfo.

| Klasė | Eilučių | Įmonių |
|---|---|---|
| non_financial | 21968 | 4200 |
| other_financial | 2567 | 501 |
| insurer | 914 | 147 |
| bank | 610 | 166 |
| unknown | 9 | 3 |

Dviprasmiški SIC kodai (eilutės):

| SIC | Aprašas | Sprendimas | Eilučių |
|---|---|---|---|
| 6798 | REIT – atskiri rodikliai (FFO) | other_financial (įtraukiama) | 1149 |
| 6211 | brokeriai-dileriai (kai kurie – bankų holdingai) | other_financial (įtraukiama) | 176 |
| 6324 | sveikatos planai / managed care – draudimo rizika, bet bendri rodikliai iš dalies tinka | draudikas (neįtraukiama) | 89 |
| 6411 | draudimo agentai ir brokeriai – ne rizikos prisiėmėjai | other_financial (įtraukiama) | 75 |
| 6099 | su bankininkyste susijusios funkcijos (pvz., mokėjimai) | other_financial (įtraukiama) | 24 |
| 6770 | SPAC / tuščios bendrovės | other_financial (įtraukiama) | 16 |

Be SIC: 9 eilučių (klasė `unknown`: nelaikoma banku ar draudiku, tinkamumas vertinamas pagal kapitalizaciją ir likvidumą, klasė pažymima peržiūrai). Bankai / draudikai pagal kainų buvimą: {'0': 524, '1': 1000}.

| Metai | Bankai | Draudikai | Kiti finansų | Ne finansų |
|---|---|---|---|---|
| 2012 | 17 | 90 | 199 | 2068 |
| 2013 | 23 | 89 | 208 | 2091 |
| 2014 | 29 | 99 | 239 | 2148 |
| 2015 | 30 | 99 | 243 | 2191 |
| 2016 | 32 | 96 | 252 | 2161 |
| 2017 | 29 | 89 | 244 | 2093 |
| 2018 | 83 | 90 | 277 | 2203 |
| 2019 | 124 | 86 | 291 | 2243 |
| 2020 | 125 | 87 | 299 | 2305 |
| 2021 | 118 | 89 | 315 | 2465 |

Pavyzdžiai: bank: FHN (6021), BAC (6021), PNC (6021), WSFS (6021), UCB (6022), CFFI (6022); insurer: AIG (6331), AAME (6311), AFL (6321), WRB (6331), CNA (6331), CINF (6331); other_financial: ALCO (6519), BRT (6798), CTO (6798), CUZ (6798), BEN (6282), EGP (6798); unknown: CSWC (nan), DXR (nan), nan (nan)

Ribiniai atvejai ir apribojimai:

- SIC – dabartinis (SEC submissions), ne istorinis; įmonės, pakeitusios veiklą, gali būti priskirtos pagal naują SIC.
- 6324 (sveikatos planai, pvz., HUM) priskirti draudikams – neįtraukiami, nors dalis bendrųjų rodiklių jiems tinka; peržiūrėti.
- Vartojimo kreditų, kortelių, hipotekos bendrovės (6141, 6153, 6159, 6162 ir pan.) bei brokeriai (6211) – `other_financial`, įtraukiami; jų marža ir FCF interpretuojami atsargiai.
- REIT (6798) įtraukiami; FFO nėra – bendrieji rodikliai tinka tik iš dalies.
- Bankų eilučių 2012–2017 m. gerokai mažiau nei nuo 2018 m.: tikėtina priežastis – universalios pajamų žymos (Revenues) bankų XBRL pradėtos naudoti vėliau, o visata reikalauja pajamų. Nepatikrinta.

Būsimas Financial Institutions kelias (neįgyvendinta): CET1, Tier 1, NPL, atidėjiniai, NIM, ROTCE, draudikų mokumas (RBC / Solvency). Šie rodikliai daugiausia nėra SEC companyfacts (reguliavimo ataskaitos – FFIEC, NAIC), todėl reikės atskiro šaltinio ir licencijos peržiūros.

## 5. Tinkamumas pagal strategiją (D4)

Taisyklės: bankai / draudikai → INELIGIBLE (fin_institution); žinomas neatitikimas nugali trūkstamus duomenis; trūksta PIT kapitalizacijos ar likvidumo → INSUFFICIENT_EVIDENCE; įmonėms be kainų kapitalizacija nežinoma (public float nenaudojamas). Likvidumas – vidutinė dienos apyvarta $ (PIT). Ribos parinktos 2026-12-05 savininko sprendimu (D4), neoptimizuotos pagal istorinius rezultatus.

| Strategija | Kapitalizacija | Apyvarta / d. | Perbalansavimas | ELIGIBLE | INELIGIBLE | INSUFFICIENT_EVIDENCE | Priežastys |
|---|---|---|---|---|---|---|---|
| Hidden Gems – 1–3 m. | 50 mln. $ – 2 mlrd. $ | 1000 tūkst. $ | quarterly | 5036 | 10873 | 10159 | {'mcap_above_max': 6903, 'fin_institution': 1524, 'mcap_below_min': 478, 'adv_below_min': 2403, 'mcap_missing': 10159, 'adv_missing': 10159} |
| Hidden Gems – 3–10 m. | 50 mln. $ – 2 mlrd. $ | 250 tūkst. $ | annually | 6206 | 9703 | 10159 | {'mcap_above_max': 6903, 'fin_institution': 1524, 'mcap_below_min': 478, 'adv_below_min': 1134, 'mcap_missing': 10159, 'adv_missing': 10159} |
| Quality & Value – 1–3 m. | ≥ 300 mln. $ | 1000 tūkst. $ | quarterly | 11115 | 4794 | 10159 | {'fin_institution': 1524, 'mcap_below_min': 2962, 'adv_below_min': 2403, 'mcap_missing': 10159, 'adv_missing': 10159} |
| Quality & Value – 3–10 m. | ≥ 300 mln. $ | 1000 tūkst. $ | annually | 11115 | 4794 | 10159 | {'fin_institution': 1524, 'mcap_below_min': 2962, 'adv_below_min': 2403, 'mcap_missing': 10159, 'adv_missing': 10159} |

PIT kapitalizacija žinoma 59,0 % eilučių, apyvarta – 59,0 % (visa visata su įmonėmis be kainų); tarp įmonių su kainomis apyvarta žinoma 100,0 %.

Pagal metus (ELIGIBLE / INELIGIBLE / INSUFFICIENT_EVIDENCE):

| Metai | Hidden Gems – 1–3 m. | Hidden Gems – 3–10 m. | Quality & Value – 1–3 m. | Quality & Value – 3–10 m. |
|---|---|---|---|---|
| 2012 | 350 / 755 / 1272 | 463 / 642 / 1272 | 739 / 366 / 1272 | 739 / 366 / 1272 |
| 2013 | 407 / 810 / 1196 | 494 / 723 / 1196 | 859 / 358 / 1196 | 859 / 358 / 1196 |
| 2014 | 415 / 896 / 1205 | 519 / 792 / 1205 | 915 / 396 / 1205 | 915 / 396 / 1205 |
| 2015 | 472 / 907 / 1185 | 573 / 806 / 1185 | 949 / 430 / 1185 | 949 / 430 / 1185 |
| 2016 | 441 / 1017 / 1084 | 567 / 891 / 1084 | 1015 / 443 / 1084 | 1015 / 443 / 1084 |
| 2017 | 470 / 1033 / 953 | 562 / 941 / 953 | 1083 / 420 / 953 | 1083 / 420 / 953 |
| 2018 | 566 / 1148 / 939 | 679 / 1035 / 939 | 1198 / 516 / 939 | 1198 / 516 / 939 |
| 2019 | 539 / 1335 / 870 | 675 / 1199 / 870 | 1296 / 578 / 870 | 1296 / 578 / 870 |
| 2020 | 642 / 1409 / 765 | 790 / 1261 / 765 | 1433 / 618 / 765 | 1433 / 618 / 765 |
| 2021 | 734 / 1563 / 690 | 884 / 1413 / 690 | 1628 / 669 / 690 | 1628 / 669 / 690 |

Būsenos NO ACTION, „Rejected by risk filters“ ir „Accepted for further research“ apibrėžtos (`v5/strategies.py` STATUSES), bet šiame etape nepriskiriamos – rizikos filtrai ir atranka dar neįgyvendinti. NO ACTION visada leistinas rezultatas; bendro reitingo tarp strategijų nėra.

## 6. R3 rodikliai (išvestiniai, `v5/research/derived.py`)

Kiekvienas rodiklis turi ID, formulę, įvestis su įrodymų ID, laikotarpius, valiutą ir vienetus, skaičiavimo datą, būseną ir žinomus apribojimus. Trūkstama įvestis niekada nelaikoma 0 – rodiklis pažymimas `unavailable` su priežastimi.

| Rodiklis | Formulė | Rūšis | Apribojimai |
|---|---|---|---|
| `roic_proxy` | veiklos pelnas / vid.(IC_t, IC_t−1); IC = nuosavas kapitalas + ilgalaikė skola + trumpalaikė skola − pinigai | santykis | Prieš mokesčius; reikia abiejų balanso datų; IC ≤ 0 – neskaičiuojama; bankams / draudikams netaikoma. |
| `chg_pp_<marža>` | marža[t] − marža[t−1] | p. p. | Tik palyginami metiniai laikotarpiai (330–400 d.). |
| `cash_conversion` | CFO / grynasis pelnas | kartai | Neprasminga, kai grynasis pelnas ≤ 0. |
| `fcf_conversion` | (CFO − capex) / grynasis pelnas | kartai | Neprasminga, kai grynasis pelnas ≤ 0. |
| `capex_to_cfo` | capex / CFO | santykis | Neprasminga, kai CFO ≤ 0. |
| `sbc_to_revenue` | SBC / pajamos | santykis | SBC atskleidimas skiriasi. |
| `capital_deployed_to_cfo` | (capex + įsigijimai + supirkimai + dividendai) / CFO | santykis | Reikia visų dalių; įsigijimai akcijomis neįtraukti. |
| `fcf`, `fcf_margin`, `fcf_minus_sbc`, `shareholder_returns`, `returns_to_*` | žr. `INVESTAI_V5_DERIVED_METRICS.md` | | |

Ketvirtinė pajamų akceleracija, maržų pokyčiai p. p. per metus ir TTM FCF – `INVESTAI_V5_STAGE4_QUARTERLY_FEATURES.md`.

## 7. Duomenų aprėptis (santrauka)

- Visata 2012–2021: 26068 įmonės-metų eilučių (5017 įmonių); su kainomis 15385, be kainų 10683.
- Ketvirtiniai požymiai: q_rev 97,6 %, q_rev_accel_pp 93,2 %, q_gm 56,8 %, ttm_fcf 86,0 %; PIT perskaičiavimo skirtumų 0.
- 13F (2013–2021): būsenos {'ok': 19282, 'unmapped': 4313, 'suspicious_ownership_gt_150pct': 96}; 0 turėtojų 1314, trūksta 4313.
- Financial Survival: eilučių su etikete 26059.
- 10-K patikra: 80 dokumentų.

## 8. Apsaugos ir testai

- ✅ duomenų versija žinoma (SHA-256 visiems šaltiniams + kainų maiša)
- ✅ skaidymai atstatyti (faktinė kaina) ir dividendai įskaičiuoti tik į grąžą
- ✅ nėra 2022+ kohortų
- ✅ tinkamumui nenaudojama įmonių be kainų kapitalizacija (public float)
- ✅ ketvirtiniai požymiai nesikeičia pašalinus vėliau pateiktus faktus

Automatiniai testai: 173 passed.

## 9. Neišspręsti licencijavimo klausimai

- SEC duomenys: viešieji, bet komercinio rodymo ir išvestinių rezultatų teisės pažymėtos REQUIRES_REVIEW (reikia teisininko patvirtinimo prieš SaaS).
- Yahoo / yfinance: kainos naudojamos tik vidiniams tyrimams (grąžų etiketės, kapitalizacija, likvidumas); komerciniam ar viešam naudojimui nepatvirtinta – reikės komercinio kainų teikėjo.
- EODHD Personal: nenaudojamas jokiems rezultatams.
- Sharadar / Nasdaq Data Link: nepirkta; licencijos sąlygos neperžiūrėtos (UNCERTAIN).
- Institucinių turėtojų rodiklis (13F): pagrįstas SEC duomenimis, bet CUSIP identifikatoriai priklauso CUSIP Global Services – CUSIP naudojimo SaaS produkte teisės REQUIRES_REVIEW.
- Kainomis pagrįstos istorinės grąžų analizės lieka tiriamosios (D1).

## 10. Likęs darbas (laukia peržiūros)

- 10-K skaidytuvas: filing-agent specifinis formatavimas (žr. patikros ataskaitą) – pataisyti ir pakartoti patikrą.
- 13F: geresnis CUSIP–CIK susiejimas (pvz., iš 10-K viršelio ar licencijuoto šaltinio), įtartinų > 150 % atvejų peržiūra.
- Bankų / draudikų kelias: reguliavimo duomenų šaltiniai ir licencijos.
- Komercinis kainų teikėjas: teisių peržiūra prieš bet kokius viešus rezultatus.
- Strategijų rizikos filtrai ir „Accepted for further research“ – tik pagal iš anksto registruotą vertinimo planą, po peržiūros.
- 60 mėn. strategijos – ir perspektyvinis vertinimas; 2022 kohorta – tik antrinė.

