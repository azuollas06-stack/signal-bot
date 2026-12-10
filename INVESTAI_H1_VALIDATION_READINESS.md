# INVESTAI H1 – validacijos pasirengimo auditas (be H1 rezultatų)

- **Data:** 2026-12-10. Savininko leidimas – 2026-12-10, tik auditas ir preregistracijos parengimas.
- **Audito kodas:** `v6/h1_readiness.py` + `v6/h1_guard.py`, commit `cf2933b`.
- **Audito išvestis:** `out_v6/h1_readiness/h1_readiness_audit.json`, SHA-256 `33aff864678c68b1cd94faad11050b62c4fb38969b04d6fb09b7aed3c50b0c48`. Eksperimentų žurnalo įrašas – `exp_id 2f3d4d6c1004`.
- **Preregistracijos juodraštis:** `INVESTAI_H1_PREREGISTRATION_DRAFT.md` (nevykdomas).

> **H1 rezultatai NEATVERTI.**
> - Visas auditas vyko `SealedReadGuard` apsaugoje. Bandymas atverti užantspauduotą failą kelia klaidą. Užregistruota 17 atvertų failų, **0 užantspauduotų**.
> - H1 prognozių ir etikečių nežiūrėta. H1 AUC, PR-AUC, Precision@K ar kitų rezultatų neskaičiuota.
> - Modelių nemokyta ir netestuota. Tinklo neprireikė.
> - Aukštesnio lygio ekspozicijos (V2–V5) vertintos pagal V6.2 H1 auditą (`out_v6/stage2/h1_audit.json`, 2026-12-06). Jis buvo atliktas be rezultatų skaitymo, o skaičiai išvestyje užmaskuoti.

**Būsenų žymos:**
- **PATVIRTINTA** – yra įrodymas;
- **RIZIKA** – žinomas trūkumas;
- **UNKNOWN** – įrodymų nėra;
- **BLOCKED** – negalima patikrinti nepažeidžiant draudimo arba be kito etapo.

## 1. H1 nepriklausomumo auditas

| Klausimas | Būsena | Įrodymas |
|---|---|---|
| Ar H1 kohortos (2023, 2024) naudotos V6 modelių kūrimui, atrankai ar derinimui? | **PATVIRTINTA: ne** | `targets_v6.csv.gz` metai 2012–2021, nėra 2022+. V6.5b testo metai ≤ 2021, vidinė validacija ≤ Y − 2. Eksperimentų žurnale (312 įrašų) didžiausi minimi kohortos metai – 2021, H1 datų eilučių 0. `run_v62.py` ir `run_v63.py` kode blokuoja 2022+ kohortas |
| Ar H1 požymiai ar etiketės iš viso egzistuoja? | **PATVIRTINTA: ne** (nematerializuota) | V6.2 lentelė – tik 2012–2021. V6 tikslai H1 neskaičiuoti |
| Ar H1 rezultatai vertinti V2–V5? | **Įrodymų apie naudojimą nėra; nesertifikuota** | V6.2 auditas: vertinimo įrašų nerasta. V4 patvirtinamojo 2023 m. rezultato failo nėra (36 mėn. langas – iki 2027-01-05). V2–V5 žurnaluose H1 datos minimos (snapshot'ų kontekste). Neigiamo fakto visiškai įrodyti negalima |
| Ar yra H1 kohortų prognozių snapshot'ų? | **RIZIKA** | `prediction_snapshots/` turi V3 (2023, 2024, 2025) ir V4 (2023 patvirtinamąjį) senesnių modelių prognozes. Sukurta 2026-12-04, **jau pasibaigus** 12 mėn. langams (retrospektyvios); be rezultatų stulpelių; nuo tada nekeista. Užantspauduota, nenaudojama. Šie snapshot'ai nėra V6 modelių H1 prognozės |
| Ar užšaldyti kūrimo artefaktai turi informacijos apie H1 laikotarpio rezultatus? | **RIZIKA** (dalinis persidengimas) | 2019–2021 kohortų 36 / 60 mėn. etiketės ir išėjimo būsenos baigiasi 2024–2026 m. Pvz.: `hg_biz_g36_v1` 2021 kohorta – 2 118 `complete` eilučių (langas iki 2024-12-31); `hg_biz_g60_v1` 2019 – 1 748, 2020 – 1 795 (iki 2024–2025). Tai dvejetainės etiketės (ne reikšmės), bet jos iš dalies atspindi tų pačių įmonių 2024–2025 m. pajamas ir išėjimus. **Nenaudota** `g12` modelių atrankai (V6.5b naudojo tik g12 / q12). V6.3 aprėpties suvestinėse ir V6.5a prieinamumo zonde naudotos tik būsenos |
| Ar H1 aklas žinių lygmeniu? | **RIZIKA: ne** | Autoriaus (Claude) žinios apie 2023 – 2026 m. vidurio rinką. 5 įmonių AI ataskaitos su po 2023 m. faktais (užantspauduota). Produkcinis botas. Tai nekeičia modelių, bet retrospektyvus holdout nėra „aklas“ projektavimo prasme |

**Išvada.** Duomenų ir atrankos lygmeniu H1 kohortos V6 kūrime nenaudotos (PATVIRTINTA). Tačiau H1 nėra visiškai nepriklausomas:
- kūrimo artefaktuose yra dalinis persidengimas su 2024–2025 m. informacija;
- žinių lygmeniu H1 nėra aklas.

Todėl H1 gali būti tik **ribota išorinė laiko validacija**.

## 2. PIT ir brandumo patikros

| Patikra | Būsena | Pastaba |
|---|---|---|
| `hg_biz_g12_v1` brandumas | **PATVIRTINTA: subrendę** | 2023 – langas iki 2024-12-31, etiketė žinoma iki 2025-04-30; 2024 – iki 2025-12-31 / 2026-04-30 |
| `qv_q12_v1` brandumas | **PATVIRTINTA: subrendę** | Tos pačios datos |
| 36 / 60 mėn. tikslai | **PATVIRTINTA: nesubrendę** | Žinomi 2027–2030 m. – į H1 neįtraukiami |
| Embargo | **PATVIRTINTA** | Mokymas ≤ 2021 → 2023 m. tarpas 2 m. (= E), 2024 m. – 3 m. |
| H1 požymių PIT (`filed ≤ t`, anksčiausia versija) | **BLOCKED** (iki E3) | Kodas tas pats (V6.2 PIT validacija praėjo kūrimo duomenyse). H1 eilutėms patikrinti galima tik materializavus (E3). Juodraštyje numatyti atkuriamumo vartai: 2021 kohorta tuo pačiu kodu = užšaldyta lentelė |
| Požymių šaltiniai | **PATVIRTINTA** | Visi `fund_v6_tree` požymiai – iš SEC (companyfacts, EDGAR submissions, FS&Notes, dei). **Yahoo požymiuose nenaudojamas** |
| Pasikartojančios eilutės, datos | **UNKNOWN** (H1) / **PATVIRTINTA** (kūrimas) | Kūrime (cik, t) jungimai tikrinti 1:1. H1 – tik po E3 (testas numatytas) |
| Išlikusiųjų šališkumas (survivorship) visatoje | **PATVIRTINTA pagal dizainą** / H1 **UNKNOWN** | Visata – iš SEC submissions (išbrauktos įmonės lieka). Išėjimai lange → būsenos, ne etiketės. H1 skaičiai – tik po E3 |
| XBRL taksonomijos ar aprėpties pokyčiai 2023–2024 m. | **UNKNOWN** | Požymių poslinkio (PSI, aprėptis) ataskaita numatyta E3, prieš atvėrimą |

## 3. Testo metai ir imčių dydžiai

**Tinkamos H1 kohortos:** **2** (2023-12-31, 2024-12-31).
- **Tai mažiau nei V6.4 reikalaujami ≥ 4 metai.** Todėl H1 klasifikuojama kaip **ribota išorinė laiko validacija, ne pilnas patvirtinimas pagal V6.4 kriterijus.**
- Kohorta 2022 (buvęs V2 holdout) nenaudojama.

**H1 įmonių, eilučių, teigiamų ir neigiamų skaičiai – UNKNOWN.** Duomenys nematerializuoti. Teigiamų ir neigiamų skaičiaus neįmanoma sužinoti neapskaičiavus etikečių, o tai uždrausta. Spragos neužpildau prielaidomis.

**Kūrimo duomenų projekcija** (tik orientyras, **ne H1 duomenys**; V6.5b `complete` testo eilutės per metus):

| Tikslas | Eilutės per metus | Teigiami per metus | Dažnis | Etiketė prieinama |
|---|---|---|---|---|
| `hg_biz_g12_v1` | 2 038–2 415 | 257–803 | 12,5–33,2 % | 92,2 % tinkamų eilučių |
| `qv_q12_v1` | 1 860–2 214 | 948–1 094 | 42,8–57,7 % | 78,8 % |

**Galia (aproksimacija):** ~2 000 eilučių ir ~300 teigiamų kohortoje → AUC standartinė paklaida ≈ 0,015.
- V6.5b dydžio pranašumas (+0,10) būtų aptinkamas kiekvienoje kohortoje.
- Mažas (+0,02) – ne.

## 4. Atrankos šališkumo apribojimai

1. **Etiketės trūksta ne atsitiktinai (kūrime – PATVIRTINTA).** V6.5b: `g12` modelio balas susijęs su prieinamumu (avail AUC 0,43–0,45 – aukštesnis balas, rečiau etiketė). H1 rezultatai galios tik turimų etikečių imčiai.
2. **H1 prieinamumas pagal dydį, sektorių ir išėjimo tipą – BLOCKED.** Tam reikia apskaičiuoti H1 būsenas (E3). Juodraštyje numatyta būsenas ir prieinamumą paskelbti E3 etape, o etikečių reikšmes laikyti užantspauduotas iki E4.
3. **D1 neišspręstas.** Išbrauktų įmonių kainų ir įsigijimų rezultatų nėra. `acquired_unknown` vertinamas tik ribomis (0 / 1). **H1 negali įrodyti veikimo visoje rinkoje.**
4. **Įmonių pasikartojimas.** Dalis H1 įmonių buvo kūrimo mokyme. V6.5b atskyrus įmones AUC sumažėjo 0,015–0,024 punkto. Jautrumas – tik įmonėms, kurių nebuvo kūrime.
5. **Kainų pogrupis.** Remiasi Yahoo (licencija PERSONAL_USE; vidiniams tyrimams REQUIRES_REVIEW) – **UNKNOWN / reikia sprendimo S4**.
6. **Licencijos (pagal vidinį registrą `v5/data_sources.json`, ne teisinė išvada).** SEC companyfacts, submissions, FS&Notes ir 10-K: PUBLIC, vidiniams tyrimams APPROVED – **PATVIRTINTA**. Yahoo – žr. 5 punktą.

## 5. Užšaldytos modelių specifikacijos

| Elementas | Būsena |
|---|---|
| Požymių rinkinys | Užšaldytas: `b7ece3bd…c73c` (kanoninis), failo baitai `88518131…c5fe3` |
| Tikslų apibrėžimas | `targets_v6.py` `4bdfe764…329e` |
| V6.5b kodas | Commit `184a507`, `experiments_v65b.py` `4aa1c7e6…c8d8` |
| V6.5b registracija | `06b7698b…ef61` |
| ACCEPTED algoritmai (`g12`) | HGB, XGBoost, LightGBM, CatBoost. Pirminis H1 – XGBoost (didžiausias kūrimo ΔAUC prieš stipriausią etaloną 0,1045) – S6 |
| Stipriausias etalonas | Parsimoninis logit (fiksuotas iš kūrimo duomenų) |
| Pirminis etalonas | `last_growth` |
| **Apmokyti modeliai** | **Neegzistuoja.** V6.5b mokė modelius kiekvieniems metams ir jų neišsaugojo. Juos reikia apmokyti **tik kūrimo duomenimis** (E2) ir užšaldyti prieš H1 materializavimą. Tam reikia atskiro patvirtinimo |

**Ar specifikacijas galima užšaldyti be pakeitimų?**
- **Taip:** algoritmams, tinkleliams, derinimo procedūrai, požymiams, tikslui ir etalonams.
- **Vienas būtinas pasirinkimas – S2.** V6.5b taisyklė „mokyti ≤ Y − 2“ 2024 kohortai reikalautų 2022 kohortos. Siūloma (A) – vienas ≤ 2021 modelis abiem kohortoms; tai konservatyvus nuokrypis.
- **V6.2 lentelės artefaktas** `v62-panel` galioja iki ~2027-01-05. E2 reikia atlikti iki tol, arba lentelę atkurti kodu (SHA turi sutapti).

**Ar priėmimo kriterijus galima taikyti nekeičiant jų po rezultatų?**

| Kriterijus | H1 |
|---|---|
| C1, C2, C4, C5, C6, F | **Taip** – kiekvienai kohortai |
| C7 | Netaikoma |
| C3 („≥ 70 % metų“, be 2020–21, režimai) | **Netaikoma** su 2 metais. Pakeičiama reikalavimu, kad praeitų abi kohortos |
| Holm įvestis | Metinis t testas su 2 metais (df = 1) neprasmingas. Pakeičiama bootstrap p iš įmonių bootstrap kiekvienoje kohortoje (B = 10 000) – S3 |

Visa tai užfiksuota juodraštyje **prieš** bet kokius H1 duomenis.

## 6. Siūloma preregistracija (santrauka; visa – `INVESTAI_H1_PREREGISTRATION_DRAFT.md`)

- **Apimtis ir klasifikacija:**
  - tik `hg_biz_g12_v1` (S1 – `qv_q12_v1` neįtraukti);
  - ribota išorinė laiko validacija, 2 kohortos;
  - turimų etikečių imtis;
  - verslo augimas, ne akcijų grąža.
- **Etapai:**
  - E1 – registracija patvirtinama ir įrašoma į git;
  - E2 – modeliai užšaldomi (mokymas tik 2012–2021);
  - E3 – H1 požymiai ir būsenos (etiketės užantspauduotos; atkuriamumo ir PIT vartai);
  - E4 – vienkartinis atvėrimas.
- **Sprendimai apibrėžti iš anksto:**
  - **INSUFFICIENT EVIDENCE:** < 30 teigiamų ar neigiamų arba < 70 % prieinamumo kurioje nors kohortoje; nepraėję vartai; modeliai neužšaldyti iki materializavimo; ribos keičia išvadą.
  - **ACCEPTED (ribota):** pirminis modelis abiejose kohortose atitinka C1, C2, C4, C5, C6 ir F; Holm m = 38.
  - **NOT PROVEN:** kitais atvejais.
- **Kiekvienai kohortai atskirai:** n, teigiamų skaičius, PI ir aiškus ribotumo įspėjimas. Bendras AUC – tik aprašomasis.

## 7. GO / NO-GO

| Veiksmas | Rekomendacija |
|---|---|
| Preregistracijos peržiūra ir sprendimai S1–S6 | **GO** |
| E2 – modelių užšaldymas (mokymas tik kūrimo duomenimis) | **GO po patvirtinimo** (iki ~2027-01-05) |
| E3 – H1 požymiai ir būsenos (etiketės užantspauduotos) | **GO po E2 ir patvirtinimo** |
| **H1 rezultatų atvėrimas (E4) dabar** | **NO-GO** |

## 8. Rizikos ir blokatoriai

**Blokatoriai (prieš H1 atvėrimą):**
- **B1.** Preregistracija nepatvirtinta ir neįrašyta į git (laukia sprendimų S1–S6).
- **B2.** Apmokytų užšaldytų modelių nėra (reikia E2).
- **B3.** H1 požymiai ir būsenos nematerializuoti (reikia E3); H1 imtys ir prieinamumas – UNKNOWN.
- **B4.** H1 PIT ir atkuriamumo patikros neatliktos (E3).
- **B5.** Kainų pogrupio licencija (Yahoo) – sprendimas S4.

**Rizikos:**
- **R1.** Žinių lygmeniu H1 nėra aklas (autoriaus žinios, AI ataskaitos, produkcinis botas).
- **R2.** Dalinis duomenų persidengimas: kūrimo 36 / 60 mėn. etiketės ir išėjimai apima 2024–2025 m.
- **R3.** Retrospektyvūs V3 / V4 H1 snapshot'ai (užantspauduoti) – negalima naudoti.
- **R4.** Tik 2 kohortos – neįmanoma įvertinti metų ar režimų neapibrėžties; rezultatas statistiškai trapus.
- **R5.** Atrankos šališkumas ir D1 – rezultatai tik turimų etikečių imčiai.
- **R6.** Įmonių pasikartojimas – reikia jautrumo be kūrimo įmonių.
- **R7.** 2023–2025 m. režimas skiriasi nuo kūrimo; galimi XBRL aprėpties pokyčiai.
- **R8.** `v62-panel` artefakto galiojimas baigiasi ~2027-01-05.
- **R9.** S2 nuokrypis (vienas ≤ 2021 modelis) arba poreikis materializuoti 2022 kohortą.
- **R10.** S3 nuokrypis (Holm su įmonių bootstrap p vietoj metinio t testo).

## 9. Testai, SHA ir git

**Testai:**
- `python -m pytest -q tests/` – **294 passed** (281 ankstesni + 13 naujų `tests/test_v6_h1_readiness.py`).
- Ankstesni testai nekeisti.
- **Nauji testai tikrina:**
  - užantspauduotų kelių klasifikavimą;
  - kad apsauga blokuoja `open`, `pandas.read_csv` ir `gzip.open`, o po darbo atstatoma;
  - kad auditas neatveria nė vieno užantspauduoto failo ir nepateikia H1 metrikų;
  - kad auditas sustoja, jei bandytų atverti užantspauduotą failą;
  - kad juodraštyje yra privalomi teiginiai ir SHA.

**Užšaldyti artefaktai:**
- `b7ece3bd…c73c` (požymiai), `c78e7e56…dedd` (tikslai), `cd363aa6…b8d9` (būsenos) – sutampa (`frozen_checks`).
- V6.2 / V6.3 failų pakeitimų git'e nėra.

**Git:**
- `cf2933b` – audito kodas, apsauga, testai, juodraštis;
- paskutinis commit – ši ataskaita, audito JSON ir handoff.

## 10. Ką reikia patvirtinti prieš H1 rezultatų atvėrimą

1. **Sprendimai S1–S6** (`INVESTAI_H1_PREREGISTRATION_DRAFT.md` 15 skyrius).
2. **Galutinė preregistracija (E1)** – įrašoma į git su laiko žyma.
3. **E2** – leidimas apmokyti ir užšaldyti modelius tik kūrimo duomenimis (iki ~2027-01-05).
4. **E3** – leidimas materializuoti H1 požymius ir būsenas (etiketės užantspauduotos), su atkuriamumo, PIT ir poslinkio ataskaita.
5. **E4** – atskiras leidimas vieną kartą atverti H1 rezultatus.

## 11. Papildymas (2026-12-10): savininko sprendimai S1–S6 ir S3 statistinis auditas

**Sprendimai:**
- S1 – `qv_q12_v1` neįtraukiamas;
- S2 – A (vienas ≤ 2021 modelis);
- S4 – Yahoo kainų pogrupis praleidžiamas;
- S5 – ≥ 30 / ≥ 30 / ≥ 70 %;
- S6 – XGBoost pirminis, kiti aprašomieji.

**S3 auditas (`v6/h1_stats.py`, `v6/h1_stats_audit.py`, `out_v6/h1_readiness/h1_stats_audit.json`):**
1. **Ankstesnė p formulė** (1 + #{Δ* ≤ 0}) / (B + 1) yra necentruoto bootstrap pasiskirstymo uodega, t. y. procentilių PI inversija. Ji validi tik esant pivotiškumo arba simetrijos prielaidai, todėl **atsisakyta**.
2. **Pakeista:**
   - ΔAUC – porinis DeLong testas;
   - ΔPR-AUC – centruotas Wald testas su porinio įmonių bootstrap SE.

   Bootstrap vienetas – CIK. Visos įmonės eilutės imamos kartu, poros išsaugomos, B = 10 000, fiksuotos sėklos.
3. **Simuliacijos (sintetiniai duomenys):**
   - I rūšies klaida 0,050–0,060 trijuose H0 scenarijuose: normalus, t3, 8 % dažnis (MC SE 0,011);
   - galia 0,90–0,93;
   - DeLong = tiesioginis skaičiavimas (1e-16);
   - DeLong SE ≈ bootstrap SE.
4. **Pirmos simuliacijos versijos klaida (dokumentuota).** t3 scenarijus nebuvo tikra H0 (skirtingi triukšmo pasiskirstymai), todėl visi metodai atmetė ~13 %. Konstrukcija pataisyta į sukeičiamą; rezultatai – 3 punkte.
5. **Holm šeima:** ankstesnis skaičius **38 buvo klaidingas** (8 C1 hipotezės, ne 16). Teisinga šeima – **30**: 2 × (4 C1 + 11 C6). Testas tikrina, kad ji be dublikatų ir kad 11 AB-1 rinkinių skirtingi bei ne no-op.
6. **Sprendimo taisyklės** C1, C2, C4, C5, C6, F ir INSUFFICIENT EVIDENCE įgyvendintos `decide()` ir patikrintos testais. Kiekvienas kriterijus atskirai keičia išvadą.

**Patikrinta, kad H1 nebuvo skaitytas:**
- pakartotinis auditas `80baa76` (`exp_id 763c7cbbc348`) – užantspauduotų failų atverta 0;
- statistikos auditas – 0 užantspauduotų, 0 repo duomenų failų;
- užantspauduotų kelių pakeitimų git'e po `cf2933b` – 0;
- `out_v6/h1/` ir `work_h1/` neegzistuoja.

**Testai:** 303 passed (294 + 9 nauji `tests/test_v6_h1_stats.py`).

## 12. Papildymas (2026-12-10): E1 galutinės peržiūros pataisos

**1. C6 auditas – PATVIRTINTA, kad v2 C6 neįrodė grupių indėlio.**
- v2 lygino abliuotą XGBoost su parsimoniniu logit. Tai rodo tik, kad pranašumas išlieka be grupės (robustiškumas, V6.5b C6 prasmė).
- v3: C6 = **pilnas XGBoost − abliuotas XGBoost** (ΔAUC = AUC_pilnas − AUC_abliuotas), porinis DeLong. C6 atskirtas nuo C1: C6 nenaudoja C1 etalonų (testas).
- **Kūrimo duomenų (V6.5b, ne H1) įrodymas.** Pilnas − abliuotas XGBoost per 7 metus:

  | Grupė | Vidutinis indėlis | Teigiami metai |
  |---|---|---|
  | augimas | +0,0225 | 7 / 7 |
  | 8-K | +0,0097 | 7 / 7 |
  | ketvirtiniai | +0,0027 | 6 / 7 |
  | kokybė | +0,0022 | 5 / 7 |
  | nauji V6 | +0,0020 | 5 / 7 |
  | sveikata | +0,0012 | 5 / 7 |
  | dydis | +0,0002 | 5 / 7 |
  | koncentracija | +0,0001 | 4 / 7 |
  | istorija | −0,0000 | 4 / 7 |
  | sąveika | −0,0001 | 2 / 7 |
  | praskiedimas | −0,0003 | 4 / 7 |

- **Išvada:** taisyklė „visų 11 grupių indėlis reikšmingas“ beveik neabejotinai nepavyktų nepriklausomai nuo modelio kokybės.
- **Sprendimas S7 (savininko):**
  - **A** – visų grupių indėlis (Holm m = 26);
  - **B** – robustiškumo vartai ir indėlio rezultatai be vartų (m = 48).

**2. PR-AUC Wald – NEPATIKIMAS pagal iš anksto užfiksuotą taisyklę.**
- Taisyklė užfiksuota `04266cc` prieš rezultatus: I rūšies klaida ≤ 0,06.
- Audito v2 (`h1_stats_audit_v2.json`, 8 H0 scenarijai × 5 000 simuliacijų, B = 2 000) rezultatai:

  | Testas | I rūšies klaida |
  |---|---|
  | DeLong | 0,046–0,050 |
  | Wald ΔAUC | 0,045–0,051 |
  | Wald ΔPR-AUC | n = 300 – **0,0632**; n = 2 000 – 0,0578 [0,0517; 0,0646] |

- **Maži α** (`h1_stats_tail_audit.json`, 20 000 + 10 000 simuliacijų): PR-AUC Wald 1,3–1,5× nominalo; DeLong 0,96–1,24× (MC intervalai apima nominalą).
- **Taikyta iš anksto užfiksuota atsarginė schema:** ΔPR-AUC – Bonferroni 99,375 % PI, ne Holm.
  - Jos faktinė klaida – 1,04× (n = 300) ir 1,41× (n = 800).
  - 4 sąlygų bendra klaida ≤ 0,018.
- **Nesukeičiami H0** (skirtingi balų pasiskirstymai, kalibruota vienodam AP / AUC) – DeLong 0,047, PR-AUC Wald 0,048.

**3. DeLong ir bootstrap.**
- DeLong = tiesioginis skaičiavimas su pilna 2 × 2 kovariacija (≤ 3e-18); antisimetrinis; invariantiškas monotoninėms transformacijoms; DeLong / bootstrap (B = 20 000) dispersija = 0,995.
- **Bendras CIK ėmimas** (`cohort_bootstrap`) – vienas kohortai visoms hipotezėms, pogrupiams ir L / U rinkiniams:
  - ėmimų SHA-256 nepriklauso nuo hipotezių sąrašo;
  - bloko ir nuoseklūs ėmimai identiški;
  - kiekvienas pakartojimas = sklearn (≤ 2e-16);
  - deterministinis (testai).

**4. Holm šeima:** 26 (A) arba 48 (B) – ne 30. Priežastis – iš anksto užfiksuota PR-AUC atsarginė schema (4 hipotezės išimtos).

**Patikrinta, kad H1 nebuvo skaitytas:**
- visi auditai vykdyti `SealedReadGuard` viduje: užantspauduotų failų atverta 0, repo duomenų failų – 0;
- užantspauduotų kelių pakeitimų git'e – 0.

## 13. Galutinis metodikos etapas (2026-12-10)

**S7 = B (savininko sprendimas).**
- **C6** – modelio robustiškumo kriterijus: abliuotas XGBoost − parsimoninis logit (11 grupių × 2 kohortos).
- **D6** – grupių indėlio diagnostika: pilnas − abliuotas, ne kriterijus, be teiginių apie grupių vertę.
- **Holm m = 48** (4 C1 + 22 C6 + 22 D6).

**Galutinis ΔPR-AUC auditas – vienas etapas.**
- **Taisyklė užfiksuota prieš rezultatus:** `28b219c`.
- **Scenarijai:**
  - pilna H0;
  - dalinė H0 su nesukeičiamu etalonu;
  - maža imtis (n = 300, 10 %);
  - galia.
- **Struktūra:** 4 000 simuliacijų, B = 2 000, 2 kohortos su 70 % bendrų įmonių, 2 koreliuoti etalonai.

| Metodas | Rezultatas | Išvada |
|---|---|---|
| M1 – procentilių 0,3125 % | 0,0029–0,0053; sankirta 0 / 4 000; galia 0,79 | **Pasirinktas** |
| M2 – BCa | iki 0,0098 | Netinkamas |
| M3 – ypač konservatyvus | Tinkamas; galia 0,64 | Nereikalingas |

**Likęs apribojimas:** M1 klaida mažoje imtyje iki 1,7× nominalo (riba 2×). C1 sankirtos klaida ≤ ~0,005.

**Galutinis E1 kandidatas:** `INVESTAI_H1_PREREGISTRATION_DRAFT.md` v4.
- Rizikos R1–R10 – 9 skyriuje.
- GO / NO-GO – 10 skyriuje:
  - E1 – **GO** po patvirtinimo;
  - E2 ir E3 – GO po atskirų patvirtinimų;
  - E4 dabar – **NO-GO**.

**Tolesnis statistinės metodikos tobulinimas nerekomenduojamas.**

**H1 neskaitytas:**
- visi auditai vykdyti `SealedReadGuard` viduje – užantspauduotų failų atverta 0;
- užantspauduotų kelių pakeitimų git'e – 0.

**STOP.** E1 commit'as nedarytas. E2, E3 ir E4 nevykdyti. Laukiu jūsų patvirtinimo E1.
