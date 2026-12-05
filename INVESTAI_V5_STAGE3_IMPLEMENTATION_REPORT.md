# InvestAI V5 – 3 etapas: AI tyrimų variklio įgyvendinimas

**Būsena: COMPLETE (minimali apimtis).** Variklis veikia nuo pradžios iki galo, įskaitant tikrą AI žingsnį (`gpt-6-luna`, 2026-12-05, du kvietimai, iš viso 0,0093 $):
- įrodymai su datomis ir maišomis;
- schema ir tikrinimas;
- deterministiniai teiginiai;
- AI interpretacija su griežtu tikrinimu;
- užšaldytas registras su versijomis;
- vertinimo grafikas.

Ko trūksta (aprašyta žemiau): nepriklausomų šaltinių (pramonės, naujienų), todėl B, C ir I skyriai lieka „iš dalies“.

## Tikras AI paleidimas (AXON, 2026-12-05)

| | v5 (variklis 1.3) | v6 (variklis 1.4) |
|---|---|---|
| Žetonai (įvestis / išvestis) | 19 760 / 4 414 | 19 760 / 6 261 |
| Kaina | 0,0042 $ | 0,0051 $ |
| AI teiginiai priimti / atmesti | 16 / 5 | 26 / 7 |
| Priimti pagal kategoriją | – | 2 faktai, 9 vadovybės teiginiai, 15 interpretacijų |
| Pasitikėjimas | high (pagal 1.3 taisyklę) | medium (pagal griežtesnę 1.4 taisyklę) |

Ką parodė peržiūra:
- **Nė vienas neteisingas faktas nebuvo priimtas.** Visi atmesti AI „faktai“ buvo teisingi teiginiai, kurių skaičiai buvo apskaičiuoti (33,5 %, 59,7 %), suapvalinti arba buvo datos. Jų nėra cituotuose žaliaviniuose įrodymuose, todėl tikrinimas juos atmetė. Tai sąmoningai griežta: geriau atmesti tikrą teiginį nei priimti neparemtą. Tie patys skaičiai ataskaitoje jau yra kaip deterministiniai faktai.
- **v5 rasta mano klaida:** skaičius „646,875 mln.“ (lietuviškas dešimtainis kablelis) buvo perskaitytas kaip 646 875 mln. ir teisingas faktas atmestas. Pataisyta 1.4 versijoje, pridėtas testas.
- **Pasitikėjimas v5 buvo „high“, nors G skyriuje įrodymų nebuvo, o B ir C – tik iš dalies.** Tai per daug. Nuo 1.4 „high“ reikalauja ≥ 8 pagrįstų skyrių ir nė vieno be įrodymų. Taisyklė pakeista PO pirmo AI paleidimo, todėl tai pažymiu. v5 liko registre nepakeista.
- Scenarijai (bear / base / bull) kokybiniai, be procentų ir tikimybių, visi pažymėti kaip `AI_HYPOTHESIS`, su įrodymų nuorodomis.
- AI paneigimo sąlygos daugiausia pakartoja deterministines (augimas < 23,5 %, marža −5 p. p., FCF, skola, praskiedimas, rimti 8-K).
- **Peržiūrėjus v6 rastos dar dvi tikrinimo spragos, pataisytos variklyje 1.5:**
  1. AI interpretacijų ir vadovybės teiginių skaičiai nebuvo tikrinami. Dabar jie turi būti įrodymuose arba deterministiniuose teiginiuose.
  2. „2025 m.“ buvo skaitoma kaip „2025 mln.“. Dėl to keli teisingi teiginiai buvo atmesti.

  Pakartotinai patikrinus tuos pačius v5 / v6 AI atsakymus 1.5 versija (be naujo mokamo kvietimo):
  - v6 – 22 priimti, 5 atmesti;
  - v5 – 16 priimtų, 2 atmesti.

  Visi atmesti – „faktai“ su apskaičiuotais skaičiais (33,5 %, 59,7 %, P/S, sumos). Užšaldytos v5 / v6 nekeistos.

## Kas veikia

| Sritis | Ką daro | Įrodymas |
|---|---|---|
| A–L skyriai | visi 12 skyrių kiekvienoje ataskaitoje su būsena (pagrįsta / iš dalies / nepakanka įrodymų / negeneruota) | AXON v4 |
| Įrodymų sistema | kiekvienas teiginys: ID, tekstas, kategorija, šaltinis, URL / accession, publikavimo data, laikotarpis, gavimo laikas, ištrauka arba duomenys, SHA-256 | `validate_report` visoms 7 versijoms |
| 4 kategorijos | tik `VERIFIED_FACT`, `MANAGEMENT_CLAIM`, `ANALYST_INTERPRETATION`, `AI_HYPOTHESIS`; taisyklės pagal šaltinio tipą | testai 6, 12 |
| Šaltinių prioritetas | pakopos 1–6; v1 naudoja tik SEC (1) ir rinkos kainą (6) | architektūra §5 |
| Konfliktai | abu teiginiai išsaugomi, aprašoma priežastis | testas 5 |
| PIT | vėlesni šaltiniai atmetami; anksčiausia XBRL versija; nežinoma data → `uncertain`; AI užteršimo žyma | testas 4, AXON 2023-06-30 |
| Finansai (E) | pajamos, augimas, maržos, FCF, konversija, SBC, skola, likvidumas, rezervas, praskiedimas, koncentracija; trūkstami ≠ 0 | AXON v4 E skyrius |
| Rizikos (F) | 10 iš anksto užfiksuotų raudonų vėliavų taisyklių + 10-K 1A rizikos + rimti 8-K punktai | `deterministic.RULES` |
| Vertinimas (H) | P/S, P/E, EV, EV/Sales, EV/EBITDA, FCF pajamingumas, EV/Sales ir augimo santykis; kainos tikslas NEsudaromas | AXON v4 H skyrius |
| Paneigimas (K) | išmatuojamos sąlygos su įrodymais (augimas, marža, FCF, skola, praskiedimas, rimti 8-K) | AXON v4 K skyrius |
| Neatsakyti klausimai (L) | spragos + trūkstami duomenys | AXON v4 L skyrius |
| Pasitikėjimas | įrodymų kokybė pagal taisykles; `not_a_return_probability = true`; žodžiai apie grąžą ar tikimybę draudžiami | testas 10 |
| Registras | rašoma vieną kartą, versijos, `index.json`, `verify`; 3/6/12/24 mėn. vertinimai nuo termino, be automatinio modelių keitimo | testas 9 |
| AI adapteris | įrodymų paketas, griežta JSON schema, `validate_ai` (įrodymų ID, datos, skaičiai), `reclassify`, biudžetas ir žurnalas | testai 12, 14, 15 |

## Kas neveikia arba nedaryta

1. **AI tikrinimas griežtas skaičiams.** AI „faktai“ su apskaičiuotais skaičiais atmetami (pagal 1.5 – 5 iš 27 v6). Saugu, bet dalis naudingų teiginių prarandama. Skaičių tikrinimas mechaninis: jis tikrina, ar skaičius yra įrodyme, bet ne ar teiginio prasmė teisinga.
2. **Nepriklausomi šaltiniai** (pramonė, naujienos, stenogramos), **TAM**, **konkurentų rodikliai**, **vadovų biografijos ir vidinių asmenų nuosavybė**, **būsimų katalizatorių datos** – nesurinkta. Ataskaitose pažymėta kaip neatsakyti klausimai.
3. **2 etapo modelių balai.** 2 etapo modeliai neišsaugoti, o perkvalifikuoti juos draudžiama. Todėl pateikiami tik 2 etapo požymiai tyrimo datai.
4. **Segmentai ir geografija** – nėra (reikia dimensinių XBRL arba AI ištraukos).

Sąmoningai nedaryta pagal taisykles:
- jokių rekomendacijų, reitingų, bendro balo, kainos tikslų ar multibagger tikimybių;
- jokios prekybos, Telegram ar svetainės;
- nieko nesujungta ir neįkelta į `main`;
- 4 etapas nepradėtas.

## Sukurti ir pakeisti failai

Nauji:
- `v5/research/__init__.py`, `schema.py`, `evidence.py`, `deterministic.py`, `ai.py`, `report.py`, `registry.py`, `render.py`, `run.py`;
- `tests/test_v5_stage3.py` (25 testai);
- `.github/workflows/v5_stage3.yml` (tik rankinis, tik V5 šaka);
- `research_registry/` (9 užšaldytos AXON versijos, iš jų 2 su AI, + `index.json`);
- šie 5 dokumentai.

Pakeisti:
- `.gitignore` (+1 eilutė);
- `data_v5/raw_manifest.json` (nauji raw įrašai, kuriuos įrašė workflow).

V2–V4, 1–2 etapų kodas, testai ir rezultatai nepakeisti (`git diff` – architektūra ir testų ataskaita).

## Testai

**113 passed, 0 failed** (V2 15, V3 15, V4 17, V5-1 20, V5-2 21, V5-3 25). Ankstesni testai nesusilpninti. Žr. `INVESTAI_V5_STAGE3_TEST_REPORT.md`.

## Kainos (API)

| | Kaina |
|---|---|
| Šiame etape faktinės AI išlaidos | **0,0093 $** (2 kvietimai, `data_v5/ai_usage.json`) |
| 1 ataskaita su `gpt-6-luna` (įvertis) | ~0,01–0,02 $ |
| 25 ataskaitos per mėnesį (įvertis) | < 0,50 $ |

Įverčiai remiasi kainų suvestinėmis (0,10 / 0,50 $ už 1 mln. įvesties / išvesties žetonų). Saugikliai: vienas kvietimas iki 0,25 $, mėnesio limitas 10 $, žurnalas `data_v5/ai_usage.json`. SEC ir Yahoo – nemokami.

## Pavyzdinė ataskaita

`research_registry/AXON_1069183/2026-12-05/v6/report.md` – Axon Enterprise, tyrimo data 2026-12-05, su AI (`gpt-6-luna`). Variantas be AI – `v4`. Pažymėta: „AI / automatiškai sugeneruotas tyrimas – NE patikrinta investavimo rekomendacija“. Istorinis PIT pavyzdys – `research_registry/AXON_1069183/2023-06-30/v3/report.md`.

AXON pasirinkta todėl, kad yra daug viešos SEC informacijos ir ją lengva patikrinti. Tai ne rekomendacija ir ne atranka.

Pagrindiniai faktai (FY2025, SEC XBRL):
- pajamos 2,78 mlrd. $ (+33,5 %);
- bendroji marža 59,7 %;
- veiklos marža −2,2 %;
- akcijomis atlyginta 22,8 % pajamų;
- FCF 75,1 mln. $;
- nė vienas klientas neviršija 10 % pajamų.

Raudonos vėliavos (pagal iš anksto nustatytas taisykles): veiklos nuostolis, akcijomis atlyginta > 15 % pajamų, grynoji skola / EBITDA > 3. Pastarasis santykis menkai informatyvus, nes EBITDA maža.

## Saugumas ir kilmė

- Raktai tik GitHub paslaptyse; nespausdinami.
- Kiekvienas šaltinis ir įrodymas turi SHA-256.
- Raw failai įrašyti į `data_v5/raw_manifest.json`.
- Užšaldytos ataskaitos turi manifestą ir tikrinamos `verify`.
- Workflow rašo tik į V5 šaką.

## Rekomenduojami tolesni žingsniai (reikia tavo patvirtinimo)

1. Peržiūrėti AXON v6 ataskaitą ir nuspręsti, ar tikrinimo griežtumas tinkamas.
2. 15–25 įmonių bandomasis rinkinys (~0,10–0,15 $) ir pirmas 3 mėn. vertinimas (2027-03-05).
3. Nepriklausomi šaltiniai (paieška internete su datų tikrinimu) – tik po atskiro sprendimo, nes čia didžiausia pasenusios ar netikslios informacijos rizika.

## Perėjimas prie Claude (2026-12-05, tavo sprendimu)

**Kas pakeista:**
- Tyrimų variklis (tik V5 šaka) palaiko tiekėją `anthropic`. Numatytasis modelis – `claude-haiku-5-5`.
- Raktas saugomas paslaptyje `V5_ANTHROPIC_API_KEY` ir naudojamas tik `v5_stage3.yml`.
- Telegram botas ir main nepakeisti: botas naudoja `ANTHROPIC_API_KEY`, o šis pavadinimas nenustatytas.
- Workflow numatytasis tiekėjas dabar `anthropic`.

**Integracijos klaidos, kurias rado tikri kvietimai, ir pataisos:**

| Versija | Problema | Pataisa |
|---|---|---|
| v7 | Per privalomą įrankį Claude grąžino įdėtus objektus kaip tekstą, todėl scenarijai buvo prarasti | Tikrinimas atsparus tokiam formatui (variklis 1.6) |
| – | `output_config.format` su pilna schema grąžino klaidą „grammar too large“ (nemokama) | Claude naudoja plokščią schemą, kuri verčiama į bendrą struktūrą prieš tikrinimą (1.7) |
| – | Neapdorotas AI atsakymas nebuvo saugomas | Užšaldomas kartu su ataskaita (SHA-256) |

**Palyginimas: tas pats AXON paketas, n = 1, tik kryptinis:**

| | Luna (v6) | Haiku 5.5 (v8) |
|---|---|---|
| Įvesties / išvesties žetonai | 19 760 / 6 261 | 28 056 / 10 642 |
| Kaina | 0,0051 $ | 0,0081 $ |
| AI teiginiai priimti / atmesti | 26 / 7 | 32 / 2 |
| Priimti pagal kategoriją | 2 faktai, 9 vadovybės teiginiai, 15 interpretacijų | 13 faktų, 9 vadovybės teiginiai, 10 interpretacijų |
| Neteisingi skaičiai priimti kaip faktai | 0 | 0 |
| Scenarijai | yra | yra, konkretesni |
| AI neatsakyti klausimai | 5 | 7 (pvz., kodėl grynasis pelnas teigiamas esant veiklos nuostoliui) |

Pastebėjimai apie Haiku:
- Teisingai atskiria apskaičiuotus rodiklius kaip interpretacijas.
- Daug faktų tik pakartoja deterministinius, o finansai sudedami į F skyrių. G skyrius liko be įrodymų.
- Klaidingai teigia, kad kainos duomenų nėra.

**Visos AI išlaidos iki šiol:** 0,0293 $ (5 kvietimai, iš jų 1 nepavykęs su įrankio formatu).

## Užklausa research-prompt-1.1 (pagal AXON Haiku vertinimą)

- Pagrindinė skyrių klaidos priežastis: AI galėjo rašyti tik A,B,C,D,F,G,I,L – E (finansinė kokybė) ir H (vertinimas) buvo neleidžiami, todėl finansai krito į F. Dabar leidžiami A–L be J/K.
- Užklausoje: nedubliuoti deterministinių teiginių (rodiklis – tik interpretacijoje su priežastimis, pasekmėmis, laikina/struktūrinė), skyrių žemėlapis, „G netuščias, jei yra augimo įrodymų“, konkurenciniai pranašumai tik su įrodymais, duomenų prieinamumo taisyklė.
- Į įrodymų paketą pridėtas `available_data` (kaina, apskaičiuoti vertinimo rodikliai, 10-K tekstas, 8-K, XBRL metai, jau esami rodikliai, tikrai trūkstami duomenys).
- Validatorius griežtesnis: AI VERIFIED_FACT, kuris tik pakartoja deterministinius skaičius → atmetamas („dublikatas“); teiginys ar neišspręstas klausimas, kad duomenų nėra, kai jie pakete yra → atmetamas / išmetamas (`ai_dropped_unresolved`).
- Patikra be mokamų užklausų: senasis AXON v8 Haiku atsakymas pervertintas nauju validatoriumi – 11 dublikatų ir 1 klaidingas „vertinimo duomenų nėra“ būtų atmesti. Užšaldyta v8 ataskaita nekeista.
- Testai: 122/122 (6 nauji).

## Išvestiniai rodikliai (DERIVED_METRIC) – variklis 1.10, užklausa 1.2, validatorius 1.3

- Naujas modulis `v5/research/derived.py`: baigtinis rodiklių sąrašas (FCF, grąžinta akcininkams, FCF − SBC, 4 maržos, grąžinta / pelnas,
  grąžinta / FCF, absoliutūs ir procentiniai metiniai pokyčiai 21 metrikai), kiekvienas su formule, įvestimis, įrodymais, laikotarpiais,
  būsena ir priežastimi. Ribiniai atvejai – `unavailable` su priežastimi.
- Integracija: `report.assemble` → `derived_metrics[]`; AI įrodymų paketas → `derived_metrics`; AI schema → `derived_metric_ids`;
  užklausa – 11 taisyklė (pačiam neskaičiuoti); validatorius – ID, būsena, pakartojamumas, įrodymai, ne VERIFIED_FACT, reikšmė apvalinimo tikslumu;
  `validate_report` – struktūra; Markdown – rodiklių lentelė.
- Testai: 142/142 (9 nauji išvestinių rodiklių testai). Mokamų užklausų nebuvo; užšaldytos ataskaitos nekeistos.
- JPM: 57,49 % ir 84,52 % gauti iš XBRL faktų; „84 %“ buvo apvalinimo klaida. Detalės – `INVESTAI_V5_DERIVED_METRICS.md`.

## Validatorius 1.5, variklis 1.11 (v4 išvados)

Neprieinamų rodiklių aiškinimai (LT/EN), kainos tikslo neigimas, klientų koncentracijos klasifikacija (vienas klientas / grupė / ne klientai /
paneigta). SNOW 71 % (debesijos sąnaudos) ir 68 % (klientų grupė) nebėra raudonos vėliavos. Testai 154/154. Užšaldytos ataskaitos nekeistos.
