# INVESTAI V6.5b – išankstinė registracija (prieš paleidimą)

- **Data:** 2026-12-10. Savininko patvirtinimas – 2026-12-10.
- **Kodas:** `v6/experiments_v65b.py`. Visos ribos yra konstantos šiame faile. Commit užregistruojamas eksperimentų žurnale.
- **Šis dokumentas įrašomas į git PRIEŠ pirmą paleidimą.** Po rezultatų niekas nekeičiama; pakeitimai – tik nauja versija su nauju įrodymu.

**Šaltiniai (ne keičiami, o tik detalizuojami):**
- `INVESTAI_V64_MODEL_EXPERIMENT_PLAN.md`;
- `INVESTAI_V6_MODEL_EXPERIMENT_PLAN.md` 1–2, 4–6 skyriai;
- `INVESTAI_V6_VALIDATION_PROTOCOL.md` v1.1.

Kur planai nedetalizavo, pasirinkta **griežtesnė** kryptis. Ji pažymėta žyme **[O]** (operacionalizacija).

## 1. Apimtis

- **Tikslai – tik du:**
  - `hg_biz_g12_v1` (A) – pajamos po 12 mėn. ≥ 1,25 × bazinės TTM;
  - `qv_q12_v1` (B) – kitų metų veiklos pelnas > 0 ir FCF > 0.
- **Ko nedaroma:**
  - kiti tikslai, C šeima, V6.5c;
  - H1 holdout, reitingai, signalai;
  - mokami API, pirkimai, el. laiškai;
  - `main` ir produkcijos pakeitimai.
- **Užšaldyti duomenys (SHA tikrinamas prieš ir po – `out_v6/stage5b/sha_before.json`, `sha_after.json`):**
  - požymiai `b7ece3bd…c73c`;
  - tikslai `c78e7e56…dedd`;
  - būsenos `cd363aa6…b8d9`;
  - V6.2 lentelė `133511da…efe9`.
- **Įmonių lygio prognozės** tarp GitHub darbų perduodamos tik kaip trumpalaikiai artefaktai (3 d.). Į repo jos nerašomos – rašomos tik suvestinės.
- **Rezultatų galiojimas.** Standartiniai rezultatai galioja **turimų (`complete`) etikečių imčiai**, ne visai rinkai.

## 2. Padalijimai

- **Walk-forward su embargo E = 2 m.:**
  - testo metai Y – mokymas iš kohortų ≤ Y − 2;
  - `V.split` daro purge (etiketė žinoma ir langas pasibaigęs iki testo datos);
  - `V.validate_split` tikrina kiekvieną padalijimą.
- **Minimalios imtys:** mokyme ≥ 20 teigiamų ir ≥ 2 kohortos, teste ≥ 30 teigiamų. Tikėtini testo metai – 2015–2021; 2014 m. turi tik 1 mokymo kohortą.
- **Pakankamumas:** tikslui reikia ≥ 4 tinkamų testo metų. Kitaip žymima INSUFFICIENT EVIDENCE.
- **Mokymo įvestys:** tik `complete` etiketės.

## 3. Algoritmai ir derinimas (V6.1 plano 1–2 sk.)

- **Algoritmai ir tinkleliai:** 6 algoritmai, iš viso 44 konfigūracijos.

  | Algoritmas | Konfigūracijų |
  |---|---|
  | Logit | 6 |
  | RF (500 medžių) | 6 |
  | HGB | 8 |
  | XGBoost | 8 |
  | LightGBM | 8 |
  | CatBoost | 8 |

  Fiksuotos sėklos, 4 gijos.
- **Vidinė validacija kiekvieniems testo metams Y:**
  - validacija – kohorta Y − 2;
  - vidinis mokymas – kohortos ≤ Y − 4 (tas pats embargo, purge pagal (Y − 2)-12-31);
  - kodas tikrina, kad vidinė validacija < Y.
- **Ankstyvas sustabdymas** (boosting): maks. 2 000 iteracijų, kantrybė 100, kriterijus – logloss vidinėje validacijoje.
  - **[O]** Konfigūracija parenkama pagal vidinės validacijos AUC; lygybės atveju – pirma tinklelio tvarka.
  - **[O]** Galutinis modelis permokomas visame mokyme su rastu iteracijų skaičiumi.
- **[O] Atsarginė konfigūracija:** jei vidinė validacija neįmanoma (vidiniame mokyme < 20 kurios nors klasės arba validacijoje < 30 teigiamų – pvz., Y = 2015), naudojama iš anksto parinkta konservatyvi konfigūracija (`DEFAULTS`) ir 300 iteracijų. Registruojama.
- **Ko nėra tinklelyje:**
  - klasių svorių (planas leidžia tik kaip tinklelio parametrą);
  - sektoriaus kategorinio požymio – užšaldytame rinkinyje jo nėra; rinkinys nekeičiamas.
- **Logit:** winsorizavimas 1/99 % mokyme, mediana, trūkumo indikatoriai – tik kur `missing_indicator_allowed`, standartizavimas.
- **Visiškai tušti mokymo stulpeliai** praleidžiami (V6.5a v2 apsauga).

## 4. Požymių variantai ir ablacijos

**Pagrindiniai požymių rinkiniai:**
- `fund_v6_tree` (115) medžiams, `fund_v6_logit` (72) – logit.
- E-A2 / E-B2: `fund_v5` (HGB, LightGBM, Logit). **[O]** Iš 79 V5 požymių naudojami 74: 5 pašalinti V6.2 taisyklėmis (E4, E5, E7). Juos naudojant būtų pažeista užšaldyta požymių politika.

**Ablacijos.** Kiekvienam algoritmui naudojama ta pati per metus parinkta konfigūracija, iš naujo nederinama.

| ID | Pakeitimas |
|---|---|
| AB-1 | Pašalinama viena registro grupė: augimas, kokybė, sveikata, praskiedimas, koncentracija, 8-K, ketvirtiniai, sąveika, dydis, istorija, nauji V6 požymiai. **[O]** Visos grupės, ne tik 8 išvardytos |
| AB-2 | `all_v6` (su rinkos požymiais) – tik informacija |
| AB-3 | Be trūkumo informacijos. Medžiams – NaN pakeičiami mokymo mediana; logit – be indikatorių |
| AB-4 | Dydžiui neutralūs požymiai: procentilis kohortos × PF kvintilio grupėje; `log_public_float` pašalintas |
| AB-5 | Be požymių, kurių aprėptis < 40 %. Logit – no-op (logit rinkinyje visi ≥ 60 %) |
| AB-6 | Parsimoninis rinkinys (A – 11, B – 11 požymių; logit – tik tinkami) |
| AB-7 | ≡ AB-1 „sąveika“ |
| AB-8 | Be 2020–2021 kohortų mokyme. **Su E = 2 tai no-op**: tos kohortos mokyme niekada nepatenka (registruojama) |
| AB-8b | **[O]** Be kohortų, kurių etiketės langas apima 2020–2021 (≥ 2019). Keičia tik 2021 testo metus |
| F1 | Be visų V6.2 F1 („atrankos rizika“) požymių – informacija |

## 5. Etalonai (V6.4 plano 4 sk., protokolo 4 sk.)

**Bendros taisyklės:**
- trūkstama reikšmė → kohortos mediana (kaip V5);
- **[O]** Kiekvieno nemokomo etalono ženklas parenkamas **tik mokymo** duomenyse (AUC metų viduje ≥ 0,5). Tai daro etalonus stipresnius.

| Šeima | Etalonas | Apibrėžimas |
|---|---|---|
| A | `last_growth` (pirminis) | `rev_g` |
| A | `accel` | – |
| A | `size` | `log_public_float` |
| A | Parsimoninis logit (7) | `rev_g`, `g0`, `g1`, `accel`, `rev_consistency`, `op_margin`, `fcf_margin` |
| A | Atsitiktinis | Analitinė nulinė hipotezė (AUC 0,5; PR-AUC = dažnis); 1 000 sėklų pasiskirstymas pateikiamas informacijai |
| B | `quality_rule` (pirminis) | Procentilių vidurkis: ROA, GP / turtas, CFO dalis (V3 formulė; GP / turtas – V6 `gp_assets`) |
| B | `fcf_margin_rule` | – |
| B | **[O]** Piotroski aproksimacija | 7 iš 9 komponentų: ROA > 0, CFO > 0, kaupimai < 0, skolos augimas < 0, einamojo koef. pokytis > 0, akcijų nedaugėja, GM pokytis > 0. ΔROA ir Δturto apyvartos PIT požymių nėra |
| B | Parsimoninis logit (7) | `roa`, `op_margin`, `fcf_margin`, `cfo_pos_share`, `op_consistency`, `accruals`, `debt_equity` |
| B | Atsitiktinis | Kaip A |

**Stipriausias etalonas** – didžiausias kiekvienos metrikos vidurkis kūrimo testo metais (protokolas: „nustatomas kūrimo rinkinyje“).

## 6. Metrikos ir statistika

- **Metrikos kiekvienais testo metais (kohortoje):**
  - AUC;
  - PR-AUC;
  - Precision@top 10 %;
  - Precision@top 25 (protokolas).

  Lygybės skaidomos deterministiškai.
- **[O] Pagrindinis agregatas** – metų metrikų vidurkis. Bendras AUC nenaudojamas, nes V6.5a parodė, kad jį iškreipia metų lygio poslinkiai: sintetinio testo atsitiktiniai požymiai davė bendrą AUC 0,456, o metų viduje – 0,487.
- **Skirtumai** – modelis atėmus etaloną, kiekvieniems metams:
  - 95 % PI – blokinis bootstrap pagal kohortos metus, 2 000 kartų.
  - **[O] p reikšmė** – vienpusis porinis t testas per metus (df = metų skaičius − 1). Bootstrap p tikslumas (1 / 2 001) negalėtų pasiekti Holm slenksčio, kai m ≈ 200; t su df = 6 yra konservatyvesnis už normalųjį artinį. Empirinė bootstrap p pateikiama informacijai.
- **Holm (α = 0,05) šeima kiekvienam tikslui:**
  - algoritmai × požymių variantai (fund_v6, fund_v5) × visi etalonai × 2 metrikos (AUC, PR-AUC);
  - plius visos ablacijos (AUC prieš stipriausią).

  BH (q = 0,10) – tik informacijai.
- **Jautrumas:**
  - įmonių klasterių bootstrap (1 000) – ΔAUC prieš stipriausią;
  - įmonių atskyrimas (žr. 9 skyrių).

## 7. Priėmimo kriterijai (V6.4 plano 6 sk. + protokolo 7 sk.; visi privalomi, kiekvienam algoritmui atskirai)

**C1. Rikiavimas.** ΔAUC ir ΔPR-AUC prieš **stipriausią** (pagal tą metriką) **ir pirminį** etaloną: PI apatinė riba > 0 ir Holm atmeta nulinę hipotezę.

**C2. Ekonominė reikšmė.** Precision@top 10 % **ir** @top 25 ≥ stipriausias etalonas pagal tą K + 3 p. p.

**C3. Stabilumas:**
- ΔAUC prieš stipriausią > 0 ≥ 70 % testo metų (7 metai → ≥ 5);
- be 2020–2021 testo metų ΔAUC PI apatinė riba > 0;
- jokiame režime (2012–16, 2017–19, 2020–21) ΔAUC PI viršutinė riba < 0 (reikšmingai blogiau).

**C4. Pogrupiai:**
- tikrinami: kainų buvimas, PF kvintiliai, sektorius, istorijos ilgis (`n_quarters_hist`: < 3, 3–7, > 7 m.);
- pakankamas pogrupis – ≥ 30 teigiamų;
- pogrupio metai vertinami, jei yra ≥ 5 teigiami ir ≥ 5 neigiami;
- kriterijus nepavyksta, jei kuriame nors pakankamame pogrupyje ΔAUC PI viršutinė riba < 0;
- **[O]** kriterijus nepavyksta ir tada, jei pranašumas yra tik su kainomis (be kainų Δ ≤ 0).

**C5. Išlikimo kontrolės.** `acquired_unknown` = 0 ir = 1 ribos (testo eilutės pridedamos su ta etikete) neturi keisti C1 AUC išvados (PI > 0) ir Δ ženklo. Jei keičia – NEPATIKIMA, žymima INSUFFICIENT EVIDENCE.

**C6. Ablacija.** Su kiekvienu AB-1 pašalinimu ΔAUC prieš stipriausią: PI > 0 ir Holm atmeta.
- Nepavykusi ablacija = kriterijus nepavyksta.
- Tikras no-op (nėra ką šalinti) – praleidžiamas.

**C7. Kalibracija.** Tikimybės nerodomos – tik rangai, todėl kriterijus netaikomas.

**F. Minimalus pranašumas.** ΔAUC prieš stipriausią ≥ 0,02 (8 sk.).

**Atrankos zondo žyma.** V6.5a `priced` AUC = 0,769 > 0,65 su tuo pačiu `fund_v6_tree` rinkiniu. Rezultatai žymimi kaip **galimai atrankos paveikti**.

**Išvada tikslui:**

| Sąlyga | Išvada |
|---|---|
| < 4 tinkami testo metai | INSUFFICIENT EVIDENCE |
| Bent vienas algoritmas atitinka visus kriterijus | „Pranašumas parodytas kūrimo duomenyse“ – tiriamasis rezultatas, ne naudojimui; H1 neatidarytas |
| Kitais atvejais | **PREDICTIVE VALUE NOT PROVEN** |

## 8. Atrankos šališkumas

- **Etikečių prieinamumo mechanizmas** (V6.5a apibrėžimai: avail / exit / acq / data): kaip modelio ir stipriausio etalono balai susiję su etiketės buvimu testo kohortose.
- **Pogrupių etikečių prieinamumas.**
- **IPW – tik papildoma jautrumo analizė, ne pagrindinis rezultatas:**
  - prieinamumo L2 logit mokomas iš kohortų ≤ Y − 2, kurių būsena žinoma iki testo datos;
  - svoriai = 1 / p, normalizuoti metuose;
  - apkarpymas (clipping): nėra / p99 / p95 / ≤ 20 / ≤ 10;
  - pateikiama: svorių kvantiliai, ESS ir rezultato jautrumas kiekvienam apkarpymui;
  - IPW **negali** pataisyti neidentifikuojamų mechanizmų – kai etiketės buvimas priklauso nuo paties rezultato (pvz., įsigijimai).

## 9. Įmonių atskyrimas

Iš mokymo pašalinamos visos testo kohortos įmonės. Konfigūracija ta pati; etalonai (ženklas, parsimoninis logit) taip pat permokomi be jų.

Pateikiama atskirai:
- (a) galutinis AUC;
- (b) pokytis nuo standartinio walk-forward;
- (c) skirtumas nuo stipriausio etalono, taip pat be testo įmonių.
