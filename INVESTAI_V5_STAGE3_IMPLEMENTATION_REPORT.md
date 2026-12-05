# InvestAI V5 – 3 etapas: AI tyrimų variklio įgyvendinimas

**Būsena: PARTIALLY COMPLETE (iš dalies užbaigta).** Visas variklis veikia be AI:
- įrodymai su datomis ir maišomis;
- schema ir tikrinimas;
- deterministiniai teiginiai;
- užšaldytas registras su versijomis;
- vertinimo grafikas;
- pavyzdinės ataskaitos.

AI dalis (scenarijai, interpretacijos) yra parašyta ir patikrinta tik su bandomuoju tiekėju. Su tikru modeliu nepaleista: nėra prieigos be produkcijos pakeitimo arba be naujo rakto, tam reikia tavo sprendimo.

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

1. **Tikras AI kvietimas.** Kad AI žingsnis veiktų, reikia vieno iš dviejų:
   - (A) pridėti `OPENAI_API_KEY` į signal-bot paslaptis;
   - (B) leisti naują Worker maršrutą (produkcijos pakeitimas).

   Iki tol J skyrius „negeneruota“, o pasitikėjimas ne aukštesnis už „medium“.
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
- `tests/test_v5_stage3.py` (21 testas);
- `.github/workflows/v5_stage3.yml` (tik rankinis, tik V5 šaka);
- `research_registry/` (7 užšaldytos AXON versijos + `index.json`);
- šie 5 dokumentai.

Pakeisti:
- `.gitignore` (+1 eilutė);
- `data_v5/raw_manifest.json` (nauji raw įrašai, kuriuos įrašė workflow).

V2–V4, 1–2 etapų kodas, testai ir rezultatai nepakeisti (`git diff` – architektūra ir testų ataskaita).

## Testai

**109 passed, 0 failed** (V2 15, V3 15, V4 17, V5-1 20, V5-2 21, V5-3 21). Ankstesni testai nesusilpninti. Žr. `INVESTAI_V5_STAGE3_TEST_REPORT.md`.

## Kainos (API)

| | Kaina |
|---|---|
| Šiame etape faktinės AI išlaidos | **0 $** (nė vieno mokamo kvietimo) |
| 1 ataskaita su `gpt-6-luna` (įvertis) | ~0,01–0,02 $ |
| 25 ataskaitos per mėnesį (įvertis) | < 0,50 $ |

Įverčiai remiasi kainų suvestinėmis (0,10 / 0,50 $ už 1 mln. įvesties / išvesties žetonų). Saugikliai: vienas kvietimas iki 0,25 $, mėnesio limitas 10 $, žurnalas `data_v5/ai_usage.json`. SEC ir Yahoo – nemokami.

## Pavyzdinė ataskaita

`research_registry/AXON_1069183/2026-12-05/v4/report.md` – Axon Enterprise, tyrimo data 2026-12-05. Pažymėta: „AI / automatiškai sugeneruotas tyrimas – NE patikrinta investavimo rekomendacija“. Istorinis PIT pavyzdys – `research_registry/AXON_1069183/2023-06-30/v3/report.md`.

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

1. Nuspręsti dėl AI prieigos (A arba B).
2. Paleisti 1 ataskaitą su AI (~0,02 $) ir peržiūrėti, kiek AI teiginių atmesta ir kodėl.
3. Tik tada – 15–25 įmonės (sprendimas Nr. 3) ir 3 mėn. vertinimas (pirmas terminas 2027-03-05).
