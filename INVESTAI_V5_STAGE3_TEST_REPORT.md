# InvestAI V5 – 3 etapas: testų ataskaita

**Rezultatas: 113 passed, 0 failed.** Vietinis paleidimas 2026-12-05. Tas pats rinkinys paleistas GitHub Actions prieš kiekvieną tyrimą (`out_v5/pytest_stage3.txt`).

| Rinkinys | Testų | Pakeista 3 etape? |
|---|---|---|
| `tests/test_v2.py` | 15 | ne |
| `tests/test_v3.py` | 15 | ne |
| `tests/test_v4.py` | 17 | ne |
| `tests/test_v5.py` (1 etapas) | 20 | ne |
| `tests/test_v5_stage2.py` (2 etapas) | 21 | ne |
| `tests/test_v5_stage3.py` (3 etapas) | 25 | naujas |

`git diff 3606247..HEAD` patvirtina, kad 3 etapas nekeitė V2–V4 kodo, 1–2 etapų testų, 2 etapo modelių, tikslų, požymių ir rezultatų, Telegram workflow ir svetainės failų.

## Privalomi reikalavimai → testai

| Reikalavimas | Testas | Ką tikrina |
|---|---|---|
| Kiekvienas faktinis teiginys turi šaltinį | `test_every_factual_claim_has_source` | > 20 teiginių; kiekvienas (išskyrus AI hipotezes) turi įrodymą su URL / SEC ID, gavimo laiku ir SHA-256 |
| Trūkstami šaltiniai tvarkomi saugiai | `test_missing_sources_rejected` | neegzistuojantis įrodymas, faktas be įrodymų, įrodymas be šaltinio → schemos klaida |
| Publikavimo datos tikrinamos | `test_publication_dates_validated` | neteisingas formatas, neteisinga `date_status`; šaltinis be datos → `uncertain` ir netinka H / I skyriams |
| Ateities informacija nepatenka į istorinę kopiją | `test_future_information_cannot_enter_historical_snapshot` | 2025-06-30 tyrime naudojami FY2024 duomenys (ne FY2025, pateikti 2026-02); vėlesnis 8-K ir 10-K atmesti; schema atmeta vėlesnę datą |
| Konfliktai išsaugomi | `test_conflicting_sources_preserved` | dvi pajamų žymos (130 ir 144 mln. $) → abu teiginiai ir konflikto įrašas |
| Kategorijos – tik keturios | `test_claim_categories_valid` | „FACT“ atmetama |
| Neteisingas JSON atmetamas | `test_invalid_json_rejected` | sugadintas JSON ir neišsamus objektas → `SchemaError`; AI ne-JSON atsakymas → klaida |
| Privalomi laukai | `test_required_schema_fields_present` | visi `meta` laukai, 12 skyrių, 4 vertinimo horizontai |
| Ataskaitos neperrašomos | `test_reports_cannot_be_silently_overwritten`, `test_evaluation_only_after_due_and_write_once` | antras užšaldymas → `v2`, ne perrašymas; rašymas į esamą failą → klaida; pakeitimas aptinkamas; vertinimas tik nuo termino ir tik kartą |
| Pasitikėjimas ≠ grąžos tikimybė | `test_research_confidence_is_not_return_probability` | `not_a_return_probability`; be scenarijų lygis ne aukštesnis už „medium“; „2x return probability“ ir `probability` laukas atmetami |
| Trūkstami finansiniai duomenys ≠ 0 | `test_missing_financial_data_not_zero` | be skolos žymų nėra skolos, grynosios skolos ir EV teiginių; jie įrašomi į `missing_data` |
| AI hipotezė nepakeliama į faktą be įrodymų | `test_ai_hypothesis_cannot_be_promoted_without_evidence` | faktas su skaičiumi, kurio nėra įrodyme (999 mln.), atmetamas; faktas be įrodymų atmetamas; hipotezė lieka hipoteze; „strong buy“ atmetamas; „5x“ scenarijuje išmetamas; `reclassify` be įrodymų ar su netinkamais skaičiais → klaida |

## Papildomi testai

| Testas | Ką tikrina |
|---|---|
| `test_ai_merge_and_mock_provider_end_to_end` | visa grandinė su bandomuoju AI: sujungimas, schema, J skyrius, žetonų ir užklausos versija, užteršimo rizikos žyma, užšaldymas |
| `test_ai_budget_caps` | be rakto – klaida; vieno kvietimo ir mėnesio limitai; nežinoma modelio kaina – kvietimas draudžiamas (be tinklo) |
| `test_text_extraction_and_red_flags` | 10-K punktai, ištraukos, koncentracija iš 8 punkto = faktas, raudona vėliava, TAM neskaičiuojamas, paneigimo sąlygos su įrodymais, žymos ataskaitoje |
| `test_negated_concentration_is_not_a_red_flag_and_stale_facts_are_missing` | „No customer represented more than 10 %“ nėra raudona vėliava; 2018 m. faktas 2025 m. tyrime – nežinomas, ne „0 $“ |
| `test_long_item_headings_are_split` | ilgos 10-K antraštės (pvz., „ITEM 7. MANAGEMENT’S DISCUSSION…“) |
| `test_derived_metrics_carry_all_input_evidence` | EV/Sales remiasi ir kaina; įrodymų ID nesikartoja |
| `test_recommendation_filter_ignores_company_quotes_but_blocks_ours` | bendrovės citata „we sell“ leidžiama; „Strong buy“, „Tikslinė kaina“, „Buy rating“, „40 % tikimybė“ atmetami |
| `test_deterministic_report_is_reproducible` | tie patys duomenys → ta pati ataskaita |
| `test_number_check_handles_lithuanian_decimal_comma` | „646,875 mln.“ = 646 875 000; neteisingas skaičius atmetamas (klaida rasta per tikrą AI paleidimą) |
| `test_high_confidence_requires_broad_supported_evidence` | „high“ negalimas, kai skyriai tik „iš dalies“ |
| `test_ai_interpretation_numbers_must_exist_in_evidence_or_deterministic_claims` | AI interpretacija su išgalvotu skaičiumi (45 %) atmetama |
| `test_year_abbreviation_is_not_millions` | „2025 m.“ nėra 2025 mln. |

## Klaidos, rastos peržiūrint tikrą ataskaitą (AXON), ir pataisos

Pirmoji tikra ataskaita (`v1`, variklis 1.0) peržiūrėta ranka. Rastos 7 klaidos, visos pataisytos ir padengtos testais (variklis 1.1–1.3):

1. Sakinys „No customer represented more than 10 %“ buvo pažymėtas kaip koncentracijos raudona vėliava. Dabar atpažįstamas neiginys.
2. Paskutinis akcijų supirkimo faktas buvo 2018 m. („0 $“), bet rodytas kaip dabartinis. Dabar faktas senesnis nei 550 d. laikomas nežinomu.
3. Ilgos 10-K antraštės (Item 7) neatpažintos.
4. Išvestiniai rodikliai neperdavė visų įvesčių įrodymų (EV/Sales be kainos), o įrodymų ID kartojosi.
5. Paneigimo sąlyga „viršija 3“ buvo rodoma, nors rodiklis jau 28,9. Dabar sąlyga suformuluojama atsižvelgiant į dabartinę būklę. Taip pat pridėta pastaba, kai EBITDA labai maža.
6. Praeities 8-K įvykiai buvo rodomi kaip „katalizatoriai“ su būsena „pagrįsta“. Dabar jie pažymėti kaip praeities kontekstas, o I skyriaus būsena – ne aukštesnė už „iš dalies“.
7. Ištraukos parinktos netiksliai: ATM finansavimas pateko į „rinką“, apskaitos politika – į „augimą“. Dabar G skyriaus būsena – „nepakanka įrodymų“, užuot rodžius netinkamą tekstą.

Ankstesnės versijos (`v1`–`v3`) liko registre nepakeistos. Tai ir yra registro tikslas: niekas neperrašoma.

## Tikras AI paleidimas

Dvi AXON ataskaitos su `gpt-6-luna` (v5, v6) prėjo schemą. Nė vienas neteisingas skaičius nebuvo priimtas kaip faktas. Rastos ir pataisytos 4 problemos: lietuviško dešimtainio kablelio skaitymas, per švelni „high“ taisyklė, netikrinami skaičiai interpretacijose ir „m.“ (metai) skaitymas kaip milijonai.
