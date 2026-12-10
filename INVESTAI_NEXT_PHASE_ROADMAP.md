# INVESTAI – kito modelių kūrimo etapo planas (roadmap)

- **Data:** 2026-12-10.
- **Šaka:** `investai-v65b-pit-impact` (apima `investai-c4-impl`).
- **Pobūdis:** tik analizė ir planavimas.
  - Kodas, duomenys, registracija ir užšaldyti artefaktai nekeisti.
  - Mokymo, rinkinio, H1, E3 / E4 nėra.

**Šaltiniai:**
- C4 dokumentai: `INVESTAI_C4_*`;
- `INVESTAI_V65B_REPORT.md` (15 sk. – savininko sprendimai);
- `INVESTAI_D1_IDENTIFIER_ENRICHMENT_REPORT.md`, `INVESTAI_V64_D1_PROVIDER_RESEARCH.md`;
- `INVESTAI_H1_E3_REPORT.md`, `INVESTAI_A1_C1_DECISION_PACK.md`;
- `INVESTAI_V7_READINESS_UPDATE.md`;
- `INVESTAI_V65B_PIT_IMPACT_REPORT.md`, `INVESTAI_V65B_ARTIFACT_PRESERVATION_REPORT.md`;
- Git istorija.

## 0. Santrauka

| Sistema | Reali būklė | Kitas etapas | GO / NO-GO |
|---|---|---|---|
| **A – Hidden Gems** (`hg_biz_g12_v1`) | V6.5b priimta (ACCEPTED) kūrimo imtyje, **bet požymiai turėjo PIT nutekėjimą** visuose 79 faktų požymiuose. Pranašumas (+0,10 AUC) be nutekėjimo **nepatvirtintas** | C4: sprendimai → registracija → švarus rinkinys → mokymas | Rinkinys ir mokymas – **NO-GO**, kol nėra sprendimų S1–S9 ir archyvo |
| **B1 – Quality** (`qv_q12_v1`) | V6.5b – PREDICTIVE VALUE NOT PROVEN (tik dėl neįgyvendinamo P@25 reikalavimo). Tas pats nutekėjimas | Kartu su C4, **su pataisytu iš anksto registruotu kriterijumi** (S8) | Kaip A |
| **B2 – Value (vertinimas)** | Vertinimo požymiams reikia rinkos kapitalizacijos. C4 jų nenaudoja (Yahoo neleidžiamas C4 požymiams) | Licencijuotas kainų šaltinis | **NO-GO** |
| **C – Stock Prediction** | D1 neišspręstas, tiekėjas nepatvirtintas | D1 vartai | **NO-GO** |

**Svarbiausi trys faktai:**
1. **PIT kodas yra ir patikrintas.** Kelias A = kelias B, 115 × 26 073.
2. **Bet nėra:**
   - archyvo;
   - 5 semantikos sprendimų;
   - švaraus rinkinio;
   - jokio švaraus modelio rezultato.
3. **H1 vis dar skirtas E2 (užterštam) modeliui.** Jį galima atidaryti tik **vieną kartą**, todėl jo paskirtį reikia nuspręsti prieš bet kokį tolesnį H1 darbą (S7).

## 1. Kas užbaigta

| # | Darbas | Įrodymas |
|---|---|---|
| 1 | V6.2 lentelė, V6.3 tikslai, V6.4 būsenos ir embargo, V6.5b eksperimentas su sprendimais | Užšaldyti SHA; `INVESTAI_V65B_REPORT.md` 15 sk. |
| 2 | E1 (H1 registracija), E2 (17 užšaldytų modelių) | `42770d3` šakoje `investai-v5-hybrid-intelligence`; SHA tikrinami kiekviename etape |
| 3 | E3 vykdytas ir sustojo pagal taisyklę (NO-GO). H1 neatidarytas | `INVESTAI_H1_E3_REPORT.md` |
| 4 | PIT užterštumo auditas (siauras) ir modelių poveikio matrica | `investai-c4-pit-audit` |
| 5 | **C4 `pit_clean_v1` įgyvendinimas:** 115 požymių, registras, 23 testai | `00595b4` |
| 6 | **Dviguba PIT patikra – PASS** (gyvas SEC failas `c4src-9a094b21d2d5-91489a97e308`) | Paleidimas 48640633158, `ffe1034` |
| 7 | V6.2 skirtumų priskyrimas. **Nutekėjimas – visi 79 faktų požymiai.** Mechanizmas: `mb_data.py` 115–122 | `INVESTAI_C4_PIT_VERIFICATION_REPORT.md` |
| 8 | V6.3 etikečių suderinimas: 40 760 / 40 760 sutampa | `INVESTAI_C4_LABEL_RECONCILIATION.md` |
| 9 | D1 identifikatorių praturtinimas: 150 HIGH / 57 MEDIUM; rankinės peržiūros lapas (74) | `out_c4/d1_manual_review_worksheet.csv` |
| 10 | V6.5b originalių prognozių išsaugojimas: 12 / 12, SHA sutampa, galioja iki 2027-03-10 | Privati repo `investai-private-archive`, paleidimas 48655330143 |
| 11 | Testai: 381 passed; užšaldyti SHA sutampa; `main` nekeistas nuo 2026-12-06 | `a02f9a8` |

## 2. Techniškai įgyvendinta, bet nepatvirtinta

| Darbas | Kas trūksta patvirtinimui |
|---|---|
| `pit_clean_v1` (73 IMPLEMENTED + 42 DECISION_REQUIRED) | S2–S5 sprendimai. Jei S2 = griežta – įgyvendinti 15 griežtų formulių, testai, pakartotinė PIT patikra |
| PIT patikra | Atlikta su **gyvu** SEC failu. Su archyvuotu – nepakartota, todėl rinkinio atkuriamumas neįrodytas |
| `INVESTAI_C4_FINAL_PREREGISTRATION_DRAFT.md` | Neregistruota. Turi **kliūtį** (S8): q12 kriterijuose paliktas P@25, kurio negalima įvykdyti |
| E3 pakartojimo variantai A1 / C1 | Nepatvirtinti (S7 juos gali padaryti nebereikalingus) |
| V7 snapshot'ų specifikacija (A / B / C tipai) | Neįgyvendinta. 2026-12-31 sprendimas (S10) |
| D1 praturtinimas | Rankinė peržiūra neatlikta. Tiekėjų aprėptis nepatikrinta |
| Worker'io saugumo sąrašas (12 p.) | Nepatikrinta (savininkas, Cloudflare skydelis) |

## 3. Reikalingi savininko sprendimai

Kiekvienas sprendimas priimamas **prieš** pamatant švarius rezultatus. Tvarka – pagal svarbą.

| ID | Sprendimas | Rekomendacija | Ką blokuoja | Skubumas |
|---|---|---|---|---|
| **S1** | SEC šaltinių archyvo vieta (~3 GB; privati GitHub repo nemokamai talpina tik 500 MB) | Jūsų Google Drive arba išorinis diskas (nemokama). Archyvavimo procedūra – `INVESTAI_C4_SOURCE_ARCHIVE_MANIFEST.md` 3 sk. | Rinkinį | Aukštas |
| **S2** | 16 požymių su paveldėtu „trūksta → 0“ | Pagrindinė – griežta (trūksta → NaN); užšaldyta – jautrumo | Rinkinį | Aukštas |
| **S3** | 8-K šaltinis (0,54 % neatitikimų 2013–2021; 2012 nepatikrinama) | Priimti ir dokumentuoti + jautrumo analizė be 8-K požymių | Rinkinį | Aukštas |
| **S4** | `eq_issue_assets` (NaN 76 % eilučių) | Palikti su NaN; `__prior0` – jautrumo | Rinkinį | Aukštas |
| **S5** | 2018 m. 306 eilutės be pajamų t metu (ASC 606) | Palikti NaN, naujos žymų taisyklės nekurti | Rinkinį | Vidutinis |
| **S6** | Eilučių visata. V6.2 eilučių įtraukimas iš dalies priklauso nuo Yahoo kainų (`priced` kelias; A1 atvejis BWMN) | C4 naudoti užšaldytą V6.2 eilučių aibę (etiketės V6.3 užšaldytos jai). Kiek eilučių priklauso nuo Yahoo – kiekybiškai įvertinti ir aprašyti kaip apribojimą (diagnostika be mokymo). Nauja SEC-only visata – tik atskiras būsimas tyrimas | Rinkinį | Aukštas |
| **S7** | **H1 paskirtis.** E1 skyrė H1 E2 modeliui (užterštam); E3 sustojo | **Neeikvoti H1 E2 modeliui.** E3 / E4 nutraukti ir dokumentuoti; E1 nekeičiamas, pažymimas kaip nebetęsiamas. H1 rezervuoti C4 su **nauja** H1 registracija prieš atidarymą | Nepriklausomą validavimą | Aukštas (prieš bet kokį H1 darbą) |
| **S8** | QV kriterijus. V6.5b P@25 reikalavimas q12 matematiškai neįgyvendinamas (etalonas 0,977); C4 juodraštis jį kopijuoja | C4 registracijoje q12 C2 = tik Precision@top 10 % ≥ etalonas + 0,03 (V6.4 plano kriterijus); P@25 – tik informacija. Keičiama **prieš** švarius rezultatus – leidžiama, nes C4 – naujas eksperimentas | Registraciją | Aukštas |
| **S9** | V6.5b poveikio auditas | Įtraukti į C4 registraciją kaip iš anksto aprašytą diagnostiką: (a) permokymas su užšaldytomis V6.5b konfigūracijomis ir originaliais požymiais, prognozės turi sutapti su išsaugotomis (< 1e-9); (b) tas pats su `pit_clean_v1`. Vykdyti tik kartu su C4 mokymu | Registraciją | Vidutinis |
| **S10** | 2026-12-31 snapshot'as (V7.1) | Praleisti. A tipas (E2) duotų tik aprašomuosius, įvesties poslinkio paveiktus balus. Pirmas tikras B tipo snapshot'as – 2027-12-31 su C4 | Perspektyvinę validaciją | **Terminas 2026-12-31** |
| **S11** | D1: rankinė 74 įmonių peržiūra; tiekėjų užklausos (Norgate, Sharadar, CRSP) | Peržiūra – žmogaus darbas. Užklausoms reikia jūsų leidimo susisiekti su tiekėjais. Pirkimas – atskiras sprendimas | C sistemą; iš dalies išėjimų būsenų kokybę | Žemas (C neprioritetinė) |
| **S12** | Hidden Gems tikslas. Siekis – „ilgalaikis augimo potencialas“, o pirminis tikslas – 12 mėn. pajamų augimas ≥ 25 % | Palikti g12 kaip pirminį (pakanka testo metų); g36 – tik aprašomasis. Ilgesni horizontai (g36 / g60) su E = horizontas + 1 m. turi per mažai testo metų | Registraciją | Vidutinis |
| **S13** | Modelių išsaugojimas (V6.5b pamoka) | C4 registracijoje privaloma išsaugoti **visus** apmokytus modelius su SHA manifestu, privačiai | Mokymą | Vidutinis |

## 4. Kas blokuoja duomenų rinkinio kūrimą

1. **S1** – archyvas. Be jo rinkinys neatkuriamas (kietas blokatorius).
2. **S2–S6** – semantikos ir visatos sprendimai.
3. **Kodas:**
   - jei S2 = griežta – 15 griežtų formulių, testai;
   - rinkinio rašymo komanda (`verify.py` dabar rašo tik suvestines). Ji turi išsaugoti požymius, būsenos laukus ir kiekvienos eilutės faktų maišą.
4. **C4 registracija** (2 etapas). Rinkinys kuriamas tik pagal užfiksuotą registrą (registro SHA įrašomas registracijoje).
5. **Atskiras leidimas rinkinio kūrimui.**

## 5. Kas blokuoja modelių mokymą

1. Visi 4 skyriaus punktai.
2. **PIT vartai ant archyvuoto rinkinio:**
   - kelias A = kelias B;
   - 0 kilmės pažeidimų;
   - antras nepriklausomas paleidimas duoda identišką rinkinį (SHA).
   
   Priimami atskiru leidimu.
3. **Mokymo adapteris:** V6.5b eksperimentų kodas su `pit_clean_v1` įvestimi (be formulių ar tinklelių keitimo), su modelių išsaugojimu (S13) ir dviem nepriklausomomis kopijomis. Testai.
4. S8, S9, S12 – įrašyti registracijoje.
5. **Atskiras leidimas mokymui.**

## 6. Kas blokuoja nepriklausomą validavimą

| Kelias | Blokatoriai |
|---|---|
| **H1** (2023, 2024 kohortos; tik **ribota** išorinė laiko validacija) | S7. Nauja C4 H1 registracija **prieš** atidarymą. C4 modeliai užšaldyti (SHA). H1 požymiai iš to paties archyvo per `pit_clean_v1`. Atkuriamumo vartai su leistinu duomenų versijos nuokrypiu (A1 tipo). H1 etiketės skaičiuojamos tik po užšaldymo. Pasirengimo patikra |
| **Perspektyvinis** (V7.1 B tipas) | C4 apmokytas ir užšaldytas prieš snapshot'o datą. Pirmas snapshot'as – 2027-12-31. g12 rezultatai – 2029 m. pradžioje |
| **C sistemos grąžų validacija** | D1 vartai (`v6/d1_gate.py` su realiu tiekėjo failu), tiekėjo licencija, S11 |

## 7. Rekomenduojama darbų seka

Kiekvienas etapas baigiasi sustojimu ir savininko patvirtinimu.

| Etapas | Darbas | Kas daro | Trukmė (apytikriai) | Reikalingas leidimas |
|---|---|---|---|---|
| **0** | Sprendimai S1–S13 | Savininkas | 1–3 d. | – |
| **1** | Kodo užbaigimas pagal sprendimus: griežtos formulės (S2), rinkinio rašymo komanda, mokymo adapteris su modelių išsaugojimu, testai; PIT patikra su gyvu SEC failu. **Be rinkinio ir mokymo** | Claude | 1–2 d. | Įgyvendinimo GO |
| **2** | Galutinė C4 registracija: registro SHA, sprendimai, S8 / S9 / S12 / S13, kriterijai; commit'as su laiko žyma | Claude + savininkas | 1 d. | Registracijos patvirtinimas |
| **3** | SEC archyvas pagal procedūrą (SHA, patikra atgal) | Claude (workflow) + savininko saugykla | 1 d. | Archyvo GO |
| **4** | Rinkinys iš archyvo; PIT vartai; antras nepriklausomas atkūrimas | Claude | 1 d. | Rinkinio GO, po to PIT vartų priėmimas |
| **5** | Mokymas (A ir B1), S9 diagnostika, modelių išsaugojimas | Claude | 1 d. | Mokymo GO |
| **6** | Vertinimas pagal registraciją (C1–C7, F, etalonai, Holm, bootstrap); ataskaita su trimis validumo tipais. **NO ACTION – leistina išvada** | Claude | 1–2 d. | Vertinimo GO |
| **7** | H1 C4 registracija, pasirengimo patikra, H1 vykdymas (vieną kartą) | Claude + savininkas | 2–3 d. | Atskiri: registracija, patikra, vykdymas |
| **8** | Perspektyviniai snapshot'ai (B tipas) nuo 2027-12-31 | – | Metai | Snapshot'o GO |
| **C** | D1: rankinė peržiūra; tiekėjų užklausos; vartai. **Lygiagrečiai, žemu prioritetu** | Savininkas + Claude | Savaitės | Susisiekimas su tiekėjais, pirkimas – atskirai |

## 8. GO / NO-GO dabar

| Etapas | Sprendimas | Kodėl |
|---|---|---|
| 0 – sprendimai | **GO** (savininkui) | – |
| 1 – kodo užbaigimas | **NO-GO** iki S2–S6, S13 | Kodas priklauso nuo sprendimų |
| 2 – registracija | **NO-GO** iki 1 etapo ir S7–S9, S12 | – |
| 3 – archyvas | **NO-GO** iki S1 | Nėra saugyklos |
| 4 – rinkinys | **NO-GO** | 1–3 etapai |
| 5 – mokymas | **NO-GO** | 4 etapas + PIT vartai |
| 6 – vertinimas | **NO-GO** | 5 etapas |
| 7 – H1 | **NO-GO** | S7 + 6 etapas + nauja registracija |
| 8 – perspektyvinis | **NO-GO** | C4 modelio nėra |
| E3 / E4 (E2 kelias) | **NO-GO**; rekomenduojama nutraukti (S7) | E2 požymiai užteršti |
| B2 Value | **NO-GO** | Licencijuotas kainų šaltinis |
| C Stock Prediction | **NO-GO** | D1 |

## 9. Rizikos ir ko šis planas neįrodo

1. **Pranašumas gali išnykti.** V6.5b g12 pranašumas gali būti iš dalies nutekėjimo rezultatas. Švarus C4 gali baigtis „PREDICTIVE VALUE NOT PROVEN“ – tai priimtina išvada.
2. **Kūrimo kohortos 2012–2021 jau matytos,** todėl C4 kūrimo rezultatai – tiriamieji. Patvirtinimas – tik H1 (ribotas, 2 kohortos) ir perspektyvinis (lėtas).
3. **Atrankos šališkumas** išlieka:
   - etikečių prieinamumas – g12 92,2 %, q12 78,8 %;
   - `acquired_unknown`;
   - eilučių įtraukimo priklausomybė nuo Yahoo (S6);
   - galimai klaidingi išėjimų tipai (D1 radinys, ~39 įmonės imtyje).
4. **Statistinis trapumas:** 7 testo metai, t testas su 6 laisvės laipsniais (V6.5b 15 sk.).
5. **SEC failai gyvi.** Kol nėra archyvo, bet kuris rezultatas atkuriamas tik ta pačia diena.
