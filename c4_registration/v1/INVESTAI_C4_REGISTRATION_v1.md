# INVESTAI C4 – IŠANKSTINĖ REGISTRACIJA v1 (UŽŠALDYTA)

| | |
|---|---|
| **Statusas** | **UŽREGISTRUOTA IR UŽŠALDYTA (REGISTERED, FROZEN).** Šis failas neredaguojamas. Bet koks metodikos pakeitimas – tik nauja versija (`c4_registration/v2/`) su aiškiu savininko leidimu |
| **Registracijos laikas** | **2026-12-11T14:06:00Z** (2026-12-11 16:06 Vilniaus laiku) |
| **Savininko leidimai** | U1–U13 – 2026-12-11 14:54; **G1 – 2026-12-11 15:58** |
| **Šaka** | `investai-c4-impl` |
| **Užšaldytas kodas** | commit `54d9b83` (visi kodo ir duomenų failai – SHA manifeste); registracijos commit'as ir žyma `c4-registration-v1` – git istorijoje |
| **SHA manifestas** | `c4_registration/v1/C4_REGISTRATION_v1_MANIFEST.json` (manifesto SHA – registracijos commit'o žinutėje ir `tests/test_c4_registration.py`) |
| **Pagrindas** | Peržiūrėtas juodraštis `INVESTAI_C4_PREREGISTRATION_DRAFT.md` (išsaugotas nepakeistas; jo SHA – manifeste). Turinys perkeltas be metodikos pakeitimų; pridėti priedai D–F |
| **Požymių versija** | `pit_clean_v3` |
| **Vertinimo adapteris** | `c4_eval_v1` (`v7_pit_clean/evaluate.py`) |
| **Kas dar nepadaryta** | **C4 modeliai neapmokyti ir neįvertinti.** Duomenų rinkinys ir SEC archyvas nesukurti. Jokio C4 rezultato nėra. **G2–G9 – NO-GO** |

**Principai:**
- Kriterijai **ne silpnesni** nei V6.5b (`INVESTAI_V65B_PREREGISTRATION.md`).
- Kiekvienas nukrypimas pažymėtas ir pagrįstas (Priedas A).
- PIT teisingumas **neįrodo** prognozavimo vertės.
- Joks požymis ar modelis nevadinamas prognozuojančiu ar patvirtintu, kol registruotas eksperimentas neįvykdytas.

---

## 0. Santrauka savininko peržiūrai

1. **Kas tiriama:** ar modeliai, apmokyti tik su PIT-švariais SEC požymiais (`pit_clean_v3`), kūrimo kohortose 2012–2021 pranoksta stipriausius paprastus etalonus. Tikslai:
   - **A** – `hg_biz_g12_v1` (12 mėn. pajamų augimas ≥ 25 %);
   - **B** – `qv_q12_v1` (kitų metų veiklos pelnas > 0 ir FCF > 0).
2. **Metodika – V6.5b, nesusilpninta:**
   - walk-forward su embargo (horizontas + 1 m.);
   - 6 algoritmai;
   - stipriausias etalonas;
   - kriterijai C1–C6 ir F; Holm α = 0,05;
   - bootstrap 2 000; įmonių klasterių jautrumas.
3. **Vienintelis kriterijaus pakeitimas – S8:** tikslui B pirminis tikslumo kriterijus yra Precision@top 10 % ≥ stipriausias etalonas + 3 p. p.; P@25 – tik informacija.
   - Pakeitimą paskatino V6.5b stebėjimas: P@25 etalonas 0,977, todėl reikalavimas negalėjo būti įvykdytas. Tai atvirai deklaruojama.
   - Tikslui A V6.5b C2 (abu K) siūloma palikti nepakeistą (neišspręsta U1).
4. **Kūrimo rezultatas net ir sėkmės atveju yra tiriamasis, ne patvirtinimas.** Tos pačios kohortos jau matytos V6.5b (su užterštais požymiais). Patvirtinimas – tik atskirai registruotas H1 arba perspektyvinis testas.
5. **U1–U13 – išspręsti** (savininkas, 2026-12-11 14:54; Priedas B). Vertinimo adapteris įgyvendintas ir ištestuotas (G1a). Liko tik G1 – užšaldymo sprendimas.

---

## 1. Tyrimo klausimai ir hipotezės

| ID | Klausimas | Nulinė hipotezė (H0) | Alternatyva (H1) | Tipas |
|---|---|---|---|---|
| **Q-A** | Ar bent vienas registruotas algoritmas su `fund_v6` (115, `pit_clean_v3`, S2-B) rikiuoja `hg_biz_g12_v1` geriau už stipriausią ir pirminį etaloną? | Metų vidurkio ΔAUC ≤ 0 (ir ΔPR-AUC ≤ 0) | ΔAUC > 0 ir ΔPR-AUC > 0, kartu tenkinant C2–C6 ir F | **Registruota sprendimo analizė** (kūrimo duomenys) |
| **Q-B** | Tas pats `qv_q12_v1` | Tas pats | Tas pats; C2 – pagal S8 | **Registruota sprendimo analizė** (kūrimo duomenys) |
| Q-S9 | Kiek V6.5b metrikos pasikeičia, užšaldytas konfigūracijas pritaikius švariems požymiams? | – | – | Diagnostinė, aprašomoji (11 sk.) |
| Q-D | g36 / g60 elgsena, aprėptis, etikečių prieinamumas | – | – | Aprašomoji |

**Analizių klasės:**

| Klasė | Kas | Ar lemia išvadą |
|---|---|---|
| **Registruota sprendimo** (kūrimo duomenyse; ne nepriklausomas patvirtinimas) | C1–C6, F tikslams A ir B; Holm šeima (9 sk.) | Taip |
| **Tiriamoji** | AB-3, AB-4, AB-5, AB-6, AB-8b, F1, įmonių atskyrimas, IPW, semantikos jautrumas (`__strictA`, `__v62sem`, `__prior0`), be 1 621 Yahoo eilučių, P@25 tikslui B, BH | Ne (tik žymos, U4) |
| **Aprašomoji** | g36, g60, aprėptis, būsenos, S9 diagnostika, etikečių mechanizmas | Ne |
| **Patvirtinamoji** | H1 – **tik atskira būsima registracija** (13 sk.) | – |

**Galimos išvados tikslui (kaip V6.5b):**
- **INSUFFICIENT EVIDENCE** – < 4 tinkami testo metai arba C5 nepatikimumas;
- **„Pranašumas parodytas kūrimo duomenyse“** – tiriamasis, ne naudojimui; H1 neatidarytas;
- **PREDICTIVE VALUE NOT PROVEN.**

**NO ACTION yra visiškai priimtinas rezultatas.**

## 2. Tikslai ir etikečių versijos

| Tikslas | Apibrėžimas (`v6/targets_v6.py`) | Horizontas | Embargo E | Vaidmuo |
|---|---|---|---|---|
| **`hg_biz_g12_v1`** (A) | Pajamos po 12 mėn. ≥ 1,25 × bazinės TTM | 12 mėn. | 2 m. | **Pagrindinis A** |
| **`qv_q12_v1`** (B) | Kitų metų veiklos pelnas > 0 **ir** FCF > 0 | 12 mėn. | 2 m. | **Pagrindinis B** |
| `hg_biz_g36_v1` | Pajamos po 36 mėn. ≥ 1,75 ×, veiklos marža nesumažėjo daugiau nei leistina | 36 mėn. | 4 m. | **Tik aprašomasis / eksperimentinis** (S12) |
| `hg_biz_g60_v1` | Pajamos po 60 mėn. ≥ 2,5 × ir 5-ųjų metų veiklos pelnas > 0 | 60 mėn. | 6 m. | **Ne inferencinis tikslas** (S12); tik aprašomieji skaičiai |
| `qv_deterioration36_v1` | – | 36 mėn. | 4 m. | Aprašomasis |
| Grąžos tikslai (C šeima) | – | – | – | **BLOKUOTI** (D1) |

**Etiketės ir būsenos:**
- Etiketės – užšaldytos V6.3: `out_v6/stage3/targets_v6.csv.gz`, SHA-256 `c78e7e56d0c4d25e977b794cc6bf7d267916a79dc8e802d6c77d7684954ddedd`.
- Būsenos – V6.4: `out_v6/stage4/targets_v6_states_v64.csv.gz`, `cd363aa6bf365abf15ce5925bb73f63e7d0cfc9b76862694751fc25ab227b8d9`.
- Embargo – `v6/embargo_v64.json`, `a6f7b573…4a00`, `never_weaken: true`.
- **Suderinimas:** etiketės perskaičiuotos užšaldyta logika su dabartiniais SEC duomenimis – 40 760 / 40 760 `complete` etikečių sutampa (`INVESTAI_C4_LABEL_RECONCILIATION.md`). Perskaičiuotos etiketės **nenaudojamos**; naudojamos tik užšaldytos.

## 3. Požymių rinkinys ir semantikos versijos

**Rinkiniai:**

| Rinkinys | Požymių | Šaltinis | Paskirtis |
|---|---|---|---|
| `fund_v6_tree` | 115 | Užšaldytas V6.2 rinkinys (`out_v6/stage2/feature_set_v6.json`; kanoninis SHA `b7ece3bd…c73c`, failo baitai `88518131…c5fe3`) | Medžių pagrindinis |
| `fund_v6_logit` | 72 | Tas pats | Logit pagrindinis |
| `fund_v5` | 74 (medžiai) / 50 (logit) | Tas pats | Antrinis variantas – HGB, LightGBM, logit (Holm šeimoje, kaip V6.5b) |
| `all_v6` (AB-2) | 146 | 31 rinkos (Yahoo) požymis | **NETAIKOMA C4**: Yahoo požymiai C4 neleidžiami. Registruojama kaip neįvykdoma |

Visi 115 / 72 / 74 / 50 požymiai yra C4 rinkinio stulpeliuose (patikrinta 2026-12-11).

**Požymių versija:** `pit_clean_v3`:
- registras `v7_pit_clean/feature_registry.json`, SHA-256 `252d10533e3bb76705a6f6d0142a4612278f9c833041a6fe4c822c9dcdb3652c`;
- užšaldymo metu SHA bus pakartotinai įrašytas.

Savininko tekste minima `pit_clean_v2`; faktinė versija, apimanti S2-B, yra **v3** (neišspręsta U3).

| Semantika | Požymiai | Pagrindinis | Jautrumo variantai |
|---|---|---|---|
| **S2-B (pagrindinė)** | `roic`, `netdebt_ebitda`, `debt_equity`, `no_debt`, `debt_due12_to_cash`, `cash_runway_y` | `<požymis>` | `__strictA` (griežta A), `__v62sem` (V6.2) |
| S2-A (griežta) | 7 kiti S2 faktų požymiai (`fcf_margin`, `fcf_margin_chg`, `burn_to_cash`, `quick_ratio`, `fcf_conv`, `ebitda_g`, `ebitda_margin_chg`), sąveikos `growth_x_profitable`, `burn_x_low_runway`, `conc_disclosed` | `<požymis>` | `__v62sem` |
| S4 | `eq_issue_assets` | NaN, jei nėra laikotarpio fakto ≤ t | `__prior0` |
| Užšaldyta PIT | Kiti | – | – |

**Trūkstama ≠ 0.** Visur, išskyrus:
- `explicit_zero` (pateiktas 0);
- `never_reported_zero` – S2-B, su įrodymų įrašu (`INVESTAI_C4_S2B_SEMANTICS.md`).

### 3.1. Šeši S2-B požymiai – aprėptis ir apribojimai

- **Šaltinis:** patikros paleidimas 48773822498.
- **Imtis:** 24 666 `ok` eilutės.
- **Tik aprėptis, ne rezultatai.**

| Požymis | A (griežta) | **B (pagrindinė)** | V6.2 | B, kuriose yra išvestas 0 |
|---|---|---|---|---|
| `roic` | 1,2 % | **22,2 %** | 76,4 % | 5 183 iš 5 468 |
| `netdebt_ebitda` | 1,0 % | **18,5 %** | 63,0 % | 4 322 iš 4 572 |
| `debt_equity` | 6,8 % | **32,2 %** | 61,9 % | 6 279 iš 7 946 |
| `no_debt` | 7,2 % | **35,4 %** | 67,8 % | 6 962 iš 8 736 |
| `debt_due12_to_cash` | 7,5 % | **30,8 %** | 39,4 % | 5 743 iš 7 600 |
| `cash_runway_y` | 23,6 % | **64,9 %** | 96,8 % | 10 189 iš 16 003 |

**Apribojimai:**
1. **Baigtinis alternatyvių konceptų registras** (`semantics_b.OPTIONAL`: 4 komponentai, 9–19 alternatyvų kiekvienam; skolos įrodymų sąrašas – 18 konceptų). Nesąraše esantys ir įmonių nuosavi (extension) konceptai neįtraukti.
2. **Liekamoji klaidingo 0 rizika:** jei skola ar investicijos pažymėtos neįtrauktu konceptu, išvestas 0 gali būti klaidingas. Palūkanų / skolos įrodymų apsauga taikoma tik kai **visa** skola būtų 0; daliniam atvejui (pvz., tik `st_borrow`) – ne. Didžioji dalis B reikšmių remiasi bent vienu išvestu 0 (dažniausiai `sti`).
3. **Maža aprėptis:** `roic` (22 %) ir `netdebt_ebitda` (19 %) tarp `ok` eilučių; tarp visų 26 073 eilučių – 21,0 % ir 17,5 %. AB-5 variante (aprėptis < 40 %) pašalinami (preliminariai: medžiai – 20 požymių, logit – 5, įskaitant `roic`, `netdebt_ebitda`, `debt_equity`, `no_debt`, `eq_issue_assets`; `INVESTAI_C4_AB5_COVERAGE_REPORT.md`).
4. B reikšmė, kai V6.2 = NaN: `debt_equity` – 910, `no_debt` – 979 eilutės (visa skola – išvestas 0).

## 4. Duomenų rinkinio įtraukimo ir atmetimo taisyklės

| Taisyklė | Apibrėžimas |
|---|---|
| Eilučių visata (S6) | **Užšaldyta V6.2 kūrimo eilučių aibė**: 26 073 (įmonė, t = metų pabaiga), kohortos 2012–2021, V6.2 lentelės SHA `133511da…efe9`. Rinkinio komanda atsisako rašyti, jei aibė skiriasi |
| Eilučių būsenos (paleidimas 48773822498) | `ok` – 24 666; `no_revenue_at_t` – 899; `no_ttm_series` – 508. Pastarųjų faktų požymiai = NaN, eilutės lieka. 2018 m. – 306 `no_revenue_at_t` dėl ASC 606 (S5: NaN, naujos žymų taisyklės nėra) |
| Mokymui | Tik `complete` etiketės (V6.4 būsenos), kaip V6.5b |
| Testui | `eligible()` (V6.5b). Metrikos – `complete` etiketėms |
| Minimalios imtys | Mokymas ≥ 20 teigiamų ir ≥ 2 kohortos; testas ≥ 30 teigiamų; tikslui ≥ 4 tinkami testo metai, kitaip INSUFFICIENT EVIDENCE |
| Šaltinis | Tik **archyvuoti** SEC failai (S1); kiekvieno failo SHA-256 tikrinamas. Gyvas SEC failas – tik PIT patikrai, ne rinkiniui |
| Draudžiami stulpeliai | `listed_now`, `priced`, `tic`, `status_now` (V6.5b `FORBIDDEN_FEATURES`); nuo kapitalizacijos priklausantys stulpeliai į rinkinį nerašomi |
| Yahoo | Nenaudojamas jokiam C4 požymiui. `priced` žyma naudojama tik pogrupiams (C4) ir jautrumo analizei (10 sk.) |

## 5. PIT kontrolė

| Kontrolė | Įgyvendinimas | Būklė |
|---|---|---|
| Faktų tinkamumas | `filed ≤ t`, `end ≤ t`, leidžiami vienetai, `accn` ir `form` privalomi; pataisymai – vėliausia versija ≤ t | ✅ |
| Dvigubas kelias | A (`asof_cf`) ir B (`truncate_independent`) kiekvienai eilutei: faktų aibės, požymiai, S2-B įrodymai, sąveikos, įvykiai – tikslus NaN / 0 sutapimas | ✅ PASS (48773822498, gyvas 2026-12-11 failas) |
| Kilmė | Joks serijos įrašas su `filed > t` ar `end > t` | ✅ 0 |
| V6.2 TTM nutekėjimas (`mb_data.py` 115–122) | Išvengiama apkarpant žalius faktus prieš kūrimą | ✅ |
| S2-B įrodymai | Tik faktai ≤ t; du nepriklausomi keliai; kiekvienas išvestas 0 – įrodymų įrašas | ✅ |
| Nepriklausomumas nuo kapitalizacijos | Dvi kontrolinės reikšmės | ✅ |
| **Rinkinio PIT vartai** | Kartojami ant **archyvuoto** šaltinio rinkinio kūrimo metu + antras nepriklausomas atkūrimas (identiškas SHA). **Vienas nepaaiškintas skirtumas blokuoja mokymą** | Laukia (G4) |

## 6. Mokymo / testo padalijimas ir embargo

- **Walk-forward:** testo metai Y ∈ {2014, …, 2021}; 2014 – tik jei tenkina minimalias imtis (V6.5b – netenkino).
- **Mokymas:** kohortos ≤ Y − E, E = horizontas + 1 m. (g12 / q12 → E = 2).
- **Purge:** `v6/validation_v64.split` – mokymo etiketė žinoma ir jos langas pasibaigęs iki testo datos; `validate_split` tikrina kiekvieną padalijimą.
- **Vidinė validacija:** kohorta Y − 2; vidinis mokymas ≤ Y − 4; tas pats embargo ir purge.
- **Algoritmai ir tinkleliai:** logit (6), RF (6), HGB (8), XGBoost (8), LightGBM (8), CatBoost (8) – `v6/experiments_v65b.GRIDS`.
  - Ankstyvas sustabdymas: ≤ 2 000 iteracijų, kantrybė 100.
  - Konfigūracija parenkama pagal vidinės validacijos AUC; atsarginė – `DEFAULTS` + 300 iteracijų (registruojama).
  - Sėkla 0, 4 gijos.
- **Kodas:** užšaldytas `v6/experiments_v65b.py` (SHA `4aa1c7e6…c8d8`). Nekeičiamas – C4 adapteris (`v7_pit_clean/train.py`) tik paduoda `pit_clean_v3` įvestį.

## 7. Etalonai

- **Kaip V6.5b 5 sk.:** įvestys – tie patys `pit_clean_v3` požymiai (pagrindinė semantika).
- **Trūkstama reikšmė etalone → kohortos mediana** – V6.5b etalonų taisyklė, ne modelio. Deklaruojama.
- Ženklas parenkamas **tik mokymo** duomenyse.

| Šeima | Etalonai | Pirminis |
|---|---|---|
| A | `last_growth` (`rev_g`), `accel`, `size` (`log_public_float`), parsimoninis logit (7), atsitiktinis | `last_growth` |
| B | `quality_rule`, `fcf_margin_rule`, Piotroski aproksimacija (7 iš 9), parsimoninis logit (7; apima `debt_equity` – S2-B semantika), atsitiktinis | `quality_rule` |

- **Stipriausias etalonas:** didžiausias kiekvienos metrikos metų vidurkis kūrimo testo metais (V6.5b taisyklė). Ji ex post, bet konservatyvi – parenka sunkiausiai įveikiamą (U8).
- **C1 tikrinamas prieš stipriausią IR pirminį etaloną.**

## 8. Metrikos ir priėmimo kriterijai

**Metrikos kiekvienais testo metais:** AUC, PR-AUC, Precision@top 10 %, Precision@top 25. Agregatas – metų vidurkis (bendras AUC nenaudojamas).

**Kriterijai:** visi privalomi, kiekvienam algoritmui atskirai; pakanka, kad vienas algoritmas atitiktų visus.

| ID | Kriterijus | A (`hg_biz_g12_v1`) | B (`qv_q12_v1`) |
|---|---|---|---|
| **C1** | ΔAUC ir ΔPR-AUC prieš stipriausią (pagal tą metriką) ir pirminį: 95 % PI apatinė riba > 0 **ir** Holm atmeta H0 | Kaip V6.5b | Kaip V6.5b |
| **C2** | Ekonominė reikšmė | Precision@top 10 % **ir** P@25 ≥ stipriausias (pagal tą K) + 3 p. p. (V6.5b, nepakeista; U1) | **S8:** Precision@top 10 % ≥ stipriausias + 3 p. p. **P@25 – tik informacija** (U1) |
| **C3** | Stabilumas | ΔAUC > 0 ≥ 70 % testo metų; be 2020–2021 ΔAUC PI apatinė > 0; jokiame režime (2012–16, 2017–19, 2020–21) PI viršutinė < 0 | Tas pats |
| **C4** | Pogrupiai | Kainų buvimas (`priced` – tik pogrupiui), PF kvintiliai, sektorius, istorija (< 3, 3–7, > 7 m.). Pogrupis pakankamas, jei ≥ 30 teigiamų. Nepavyksta, jei kuriame nors pakankamame pogrupyje PI viršutinė < 0 arba pranašumas tik su kainomis | Tas pats |
| **C5** | Išlikimas | `acquired_unknown` = 0 ir = 1 ribos nekeičia C1 AUC išvados ir Δ ženklo; kitaip INSUFFICIENT EVIDENCE | Tas pats |
| **C6** | Ablacijos | Kiekvienam AB-1 pašalinimui (visos registro grupės, **įskaitant „8-K“ – 28 požymiai, S3**): ΔAUC prieš stipriausią PI > 0 ir Holm atmeta | Tas pats |
| **C7** | Kalibracija | Netaikoma – rodomi tik rangai (8.1 sk.) | Tas pats |
| **F** | Minimalus pranašumas | ΔAUC prieš stipriausią ≥ 0,02 | Tas pats |

**Riba „≥ 3 p. p.“** tikrinama su 1e-9 tolerancija (`evaluate.c2_eval`). V6.5b `a >= b + 0.03` slankiojo kablelio aritmetikoje tikslios ribos atveju gali klysti; registruota riba – „≥“.

**S8 deklaracija (U7):**
- B kriterijaus pakeitimą paskatino V6.5b rezultatas: P@25 etalonas 0,977, todėl +3 p. p. viršytų 1,0. Tai **matytų duomenų paskatintas** pakeitimas.
- Jis daromas prieš bet kokį C4 rezultatą. Jis nesilpnina top 10 % reikalavimo ir neliečia kitų kriterijų.
- **Atrankos zondo žyma:** V6.5a `priced` AUC 0,769 > 0,65 – rezultatai žymimi „galimai atrankos paveikti“.

### 8.1. Kalibracija – jei tikimybės kada nors būtų rodomos

C4 rodo tik rangus. Bet koks tikimybių pateikimas reikalautų **atskiros registracijos** su:
- kalibratoriumi, apmokytu tik mokymo / vidinės validacijos duomenyse;
- testo metų Brier balu ir pranašumu prieš bazinį dažnį (Brier skill > 0);
- ECE (10 grupių);
- kalibracijos nuolydžiu ir pertrauka su bootstrap PI;
- patikimumo diagrama kiekviems metams;
- pogrupių kalibracija.

Slenksčiai – toje registracijoje (U9).

## 9. Statistinė išvada ir daugkartiniai testai

| Elementas | Taisyklė |
|---|---|
| PI | 95 %, blokinis bootstrap pagal kohortos metus, **2 000** kartų (`N_BOOT`); ΔAUC, ΔPR-AUC, ΔP@10 % |
| p reikšmė (Holm) | Vienpusis porinis t testas per metus (df = metai − 1), kaip V6.5b. Empirinė bootstrap p – informacija |
| **Holm** | α = 0,05. Šeima kiekvienam tikslui (kaip V6.5b): 6 algoritmai × 5 etalonai × 2 metrikos (AUC, PR-AUC) su `fund_v6` + `fund_v5` (HGB, LightGBM, logit) × 5 × 2 + visos **aktyvios** registruotos ablacijos (AUC prieš stipriausią). No-op (AB-8 su E = 2; ablacijos be pakeitimo) ir AB-2 (netaikoma, U12) neįtraukiamos – su priežastimis inventoriuje. **m = max(m_C4, 196)** (U2). Registruotas inventorius – `INVESTAI_C4_HOLM_INVENTORY.md` / `out_c4/holm_inventory.json`; jis sutampa su V6.5b apskaičiuota šeima V6.5b sąlygomis. Neregistruota ar dubliuota hipotezė → vertinimas sustoja; registruota, bet neapskaičiuota → `not_evaluable` (įskaičiuojama į m) |
| C4 inventorius (preliminarus, 48788793974) | **191** hipotezė kiekvienam tikslui (60 `main` + 30 `fund_v5` + 101 ablacija) → **m = 196**. Neįtraukta: AB-2 × 6 (netaikoma), AB-8 × 6 (no-op), AB-1 „dydis“ logit (no-op). Galutinis – iš archyvuoto rinkinio (G3) prieš mokymą |
| BH | q = 0,10 – **tik informacija** (su tuo pačiu m) |
| Įmonių klasteriai | Jautrumas: įmonių klasterių bootstrap 1 000 (`N_BOOT_COMPANY`), ΔAUC prieš stipriausią |
| Įmonių atskyrimas | Iš mokymo pašalinamos testo kohortos įmonės (tiriamoji) |
| Atsitiktinis etalonas | Analitinė H0 (AUC 0,5; PR-AUC = dažnis) + 1 000 sėklų pasiskirstymas (informacija) |
| Metinis nuoseklumas | C3 |
| Pogrupiai | C4 |

## 10. Trūkstamumo ir išlikimo šališkumo analizė

| Analizė | Klasė | Pastaba |
|---|---|---|
| Etikečių prieinamumas (g12 – 92,2 %, q12 – 78,8 %) ir mechanizmas (avail / exit / acq / data) | Aprašomoji | Kaip balai susiję su etiketės buvimu |
| `acquired_unknown` ribos | **C5 (sprendimo)** | – |
| IPW (apkarpymai: nėra, p99, p95, ≤ 20, ≤ 10; ESS) | Tiriamoji | Neidentifikuojamų mechanizmų nepataiso |
| **1 621 Yahoo priklausomos eilutės (6,2 %)** | Tiriamoji (U4) | Pagrindinės metrikos be jų; pranešama, ar ΔAUC prieš stipriausią ženklas išlieka. Eilučių, kurias Yahoo filtrai **išmetė**, įvertinti negalima |
| Semantikos jautrumas | Tiriamoji (U4) | Šeši požymiai su `__strictA`, su `__v62sem`; `eq_issue_assets__prior0` |
| Požymių trūkumas | Tiriamoji | AB-3 (be trūkumo informacijos), AB-5 (aprėptis < 40 %; aprėptis – iš C4 rinkinio prieš mokymą, U5; preliminari – `INVESTAI_C4_AB5_COVERAGE_REPORT.md`) |
| Išėjimų klasifikacija | Aprašomoji | D1 imtyje ~39 galimai klaidingi išėjimai (aktyvios įmonės); rankinė peržiūra (S11) nebaigta – paveikia `exit_in_window` būsenas |
| Delistingas / grąžos | – | D1 neišspręstas, grąžos tikslai blokuoti |

## 11. S9 – V6.5b poveikio diagnostika

**Paskirtis:** įvertinti, kiek V6.5b metrikos priklausė nuo PIT nutekėjimo. **Tik diagnostika:**
- ne nepriklausomas validavimas;
- nenaudojama C4 konfigūracijoms, požymiams ar kriterijams rinktis;
- vykdoma tik po C4 registracijos užšaldymo, mokymo etape (G5).

1. **Apimtis:** 2 tikslai × 6 algoritmai; V6.5b pagrindinis variantas; V6.5b testo metai.
2. **Užšaldytos konfigūracijos:** cfg ir iteracijų skaičius iš išsaugotų V6.5b `pred_<tikslas>_<algoritmas>.json`. Jokio derinimo.
3. **(a) Atkūrimas su originaliais V6.2 požymiais:**
   - prognozės turi sutapti su išsaugotomis: |Δ| < 1e-9, tie patys (metai, CIK, t) raktai;
   - mokymo eilučių ir teigiamų skaičius bei praleisti stulpeliai = V6.5b.
4. **(b) Tik jei (a) praėjo tai porai:** tos pačios konfigūracijos su `pit_clean_v3`.
   - Pateikiama: metų AUC, PR-AUC, P@10 % (originalas ir švarūs) ir jų skirtumai, prognozių koreliacija, top 10 % persidengimas.
   - Jei (a) nepavyko – porai (b) nevykdoma, tai užrašoma.
5. **Kodas:** `v7_pit_clean/train.py` `s9` (`c4` režimas atsisako vykdyti be sėkmingo `original`).
6. **Išsaugotos prognozės:** privati repo `investai-private-archive`, 12 / 12, SHA patikrinti, **galioja iki 2027-03-10**. **U6:** S9 baigiamas iki 2027-03-10 arba prognozės pakartotinai išsaugomos privačiai iki 2027-03-01.

## 12. Atkuriamumas ir modelių išsaugojimas

| Elementas | Reikalavimas |
|---|---|
| Šaltinis | SEC archyvas (S1, privatus Google Drive, `rclone drive.file`, `--immutable`), manifestas su SHA-256; rinkinys – tik iš jo |
| Rinkinys | `v7_pit_clean/dataset.py`: manifestas (rinkinio, registro, V6.2 lentelės ir šaltinio SHA; kodo commit'as; vartai) |
| Antras atkūrimas | Antras nepriklausomas rinkinio paleidimas iš to paties archyvo → identiškas SHA |
| Modeliai (S13) | **Visi** apmokyti modeliai (`.pkl.gz`) privačioje saugykloje. Manifestas: SHA-256, cfg, iteracijos, požymiai, praleidimo indikatoriai, bibliotekų versijos, sėkla, gijos, rinkinio SHA, mokymo eilučių raktų SHA-256. Įkėlimo metu SHA tikrinamas |
| Dvi kopijos | Du nepriklausomi mokymo paleidimai; prognozės sutampa (\|Δ\| < 1e-9) |
| Aplinka | `requirements-v3.txt` (V6.5b versijos); kiekviename manifeste – `env_report()` |
| Kodas | Užšaldymo metu įrašomi `v6/experiments_v65b.py`, `v6/validation_v64.py`, `v7_pit_clean/*` SHA ir commit'as |
| Įmonių prognozės | Tik privačioje saugykloje; viešoje repo – tik suvestinės ir SHA |

## 13. H1 apribojimai

- **H1** – kohortos 2023-12-31 ir 2024-12-31. **Užantspauduotas** (`SealedReadGuard`), rezervuotas C4 (S7).
- **Nenaudojamas:**
  - požymiams, slenksčiams, hiperparametrams, modeliams ar semantikai rinktis;
  - jokiam derinimui;
  - jokiai šio protokolo daliai.
- **E1 / E2 / E3 / E4 – nebetęsiami.** E2 modeliai H1 nebus vertinami.
- H1 atidaromas tik po **naujos atskiros C4 H1 registracijos** (užšaldyti C4 modeliai su SHA, kriterijai, atkuriamumo vartai) ir **atskiro leidimo**. Vieną kartą.

## 14. Žinomi apribojimai

1. **C4 neapmokytas ir neįvertintas.** Jokio C4 rezultato dar nėra.
2. **PIT teisingumas neįrodo prognozavimo vertės.**
3. **Kūrimo imtis jau matyta.** 2012–2021 kohortos matytos V6.5b (su užterštais požymiais); C4 kūrimo rezultatai – tiriamieji. Statistinis trapumas: ~7 testo metai, t testas su df ≈ 6.
4. **Yahoo priklausomybė:** 1 621 eilutė (6,2 %) į V6.2 aibę pateko tik per Yahoo kainas; išmestos eilutės neįvertinamos.
5. **Likęs atrankos šališkumas:** etikečių prieinamumas, `acquired_unknown`, `priced` zondas (AUC 0,769).
6. **Baigtinis alternatyvių XBRL konceptų registras** ir **liekamoji išvestų nulių rizika** (3.1 sk.).
7. **Maža aprėptis:** `roic` – 22 %, `netdebt_ebitda` – 19 %.
8. **Įsigijimai ir delistingas:** D1 neišspręstas; išėjimų klasifikacijos klaidos; grąžos neanalizuojamos.
9. **8-K šaltinis:** 0,54 % neatitikimų 2013–2021; 2012 – nepatikrinama (S3).
10. **SEC failai gyvi:** kol nėra archyvo, rezultatai neatkuriami (G3).
11. **V6.5b kriterijų pakeitimas S8** paskatintas matytų duomenų (8 sk.).

## 15. GO / NO-GO vartai

Kiekvienas etapas – atskiras savininko leidimas. Joks leidimas automatiškai neapima kito.

| Vartai | Įėjimo sąlygos | Ką leidžia | Sustojimo sąlyga | Dabar |
|---|---|---|---|---|
| **G1 – registracijos užšaldymas** | U1–U13 išspręsti ✅; G1a ✅ | Užšaldyti (commit su laiko žyma, SHA lentelė: registras, kodas, inventorius) | – | ✅ **ĮVYKDYTA** 2026-12-11T14:06:00Z |
| G1a – vertinimo adapteris (U13) | Savininko leidimas ✅ | S8 C2, AB-5 aprėptis iš C4, Holm inventorius ir m = max(m_C4, 196), testai | – | ✅ **Įgyvendinta** (`INVESTAI_C4_EVALUATION_ADAPTER.md`) |
| **G2 – SEC archyvas** | G1; Drive vieta ≥ 10 GB; `RCLONE_CONF` (savininkas) | Archyvas + manifestas + patikra atgal + privatumo patikra | SHA nesutampa / failas viešas | NO-GO |
| **G3 – rinkinys** | G2 | `dataset.py` iš archyvo; antras atkūrimas | Bet koks A ≠ B, kilmės pažeidimas, SHA nesutapimas | NO-GO |
| **G4 – PIT vartų priėmimas** | G3 rezultatai | Savininkas priima vartus | Vienas nepaaiškintas skirtumas | NO-GO |
| **G5 – mokymas** | G4 | Mokymas (2 tikslai × 6 algoritmai × variantai), dvi kopijos, modelių išsaugojimas (S13), S9 (a) → (b) | Kopijos nesutampa; S9 (a) nepavyksta → tos poros (b) nevykdoma | NO-GO |
| **G6 – vertinimas** | G5; G1a | Kriterijai pagal užšaldytą registraciją; ataskaita (trys validumo tipai) | Bet koks nukrypimas nuo registracijos → nauja versija | NO-GO |
| **G7 – H1 registracija** | G6 (bet kokia išvada) | Nauja C4 H1 registracija ir pasirengimo patikra | – | NO-GO |
| **G8 – H1 vykdymas** | G7 | Vienas H1 paleidimas | – | NO-GO |
| G9 – perspektyvinis | C4 modelis užšaldytas prieš 2027-12-31 | B tipo snapshot'as | – | NO-GO |

---

## Priedas A. Sprendimų atsekamumas

| Sprendimas | Turinys | Skyrius |
|---|---|---|
| S1 | SEC archyvas – privatus Drive | 4, 12, 15 (G2) |
| S2 (A) | Griežta semantika pagrindinė (ne šešiems) | 3 |
| **S2-B** | Variantas B – pagrindinė šešiems; A ir V6.2 – jautrumo | 3, 3.1, 10 |
| S3 | 8-K bulk šaltinis; 2012 – nepatikrinama; be 8-K – jautrumas | 8 (C6 „8-K“ grupė), 14 |
| S4 | `eq_issue_assets` NaN; `__prior0` – jautrumo | 3, 10 |
| S5 | 2018 m. 306 eilutės – NaN | 4 |
| S6 | V6.2 eilučių aibė; Yahoo 1 621 – jautrumo analizė | 4, 10, 14 |
| S7 | H1 – C4, nauja registracija; E1–E4 nebetęsiami | 13 |
| S8 | B: P@10 % + 3 p. p.; P@25 – informacija | 8 |
| S9 | V6.5b poveikio diagnostika, atkūrimas < 1e-9 | 11, 15 (G5) |
| S10 | 2026 snapshot'as praleistas; pirmas B tipo – 2027-12-31 | 15 (G9) |
| S11 | D1 rankinė peržiūra; jokių tiekėjų | 10, 14 |
| S12 | g12 pagrindinis; g36 aprašomasis; g60 – ne inferencinis | 2 |
| S13 | Visi modeliai privačiai su SHA manifestais | 12 |

## Priedas B. Sprendimai U1–U13 (savininkas patvirtino 2026-12-11 14:54 – visos rekomendacijos priimtos)

| ID | Klausimas | Rekomendacija |
|---|---|---|
| **U1** | Ar S8 taikomas ir tikslui A? | **Ne.** A palikti V6.5b C2 (p10 ir P@25): A atveju P@25 įgyvendinamas, o keisti be priežasties – silpninti |
| **U2** | Holm m: AB-2 netaikomas, todėl šeima mažesnė nei V6.5b | Naudoti m = max(m_C4, 196), kad korekcija nesusilpnėtų |
| U3 | Versijos pavadinimas: savininko tekste `pit_clean_v2`, faktinė – `pit_clean_v3` (v2 + S2-B) | Patvirtinti v3 |
| **U4** | Jautrumo analizių (be Yahoo 1 621, `__strictA`, `__v62sem`) statusas | Tiriamosios; išvados nekeičia. Jei pasikeičia ΔAUC prieš stipriausią ženklas, rezultatas žymimas **„jautrus“** |
| U5 | AB-5 aprėpties šaltinis | C4 kūrimo rinkinio aprėptis (pagrindinė semantika), apskaičiuota prieš mokymą |
| **U6** | S9 terminas: išsaugotos prognozės galioja iki 2027-03-10 | S9 vykdyti iki tol, arba prieš 2027-03-01 pratęsti išsaugojimą (nauja privati kopija) |
| U7 | S8 paskatintas V6.5b rezultato | Savininkas patvirtina deklaraciją (8 sk.) |
| U8 | Stipriausio etalono parinkimas testo metais (V6.5b taisyklė) | Palikti (konservatyvu) |
| U9 | Kalibracijos reikalavimai (tik jei tikimybės būtų rodomos) | Kaip 8.1 sk.; slenksčiai – atskiroje registracijoje |
| U10 | Archyvo vieta ir paslaptis | Savininkas: Drive vieta ≥ 10 GB, `RCLONE_CONF` (blokuoja G2, ne G1) |
| U11 | Modelių saugykla (~1–2 GB) | Tas pats Drive aplankas kaip archyvas |
| U12 | Ar AB-2 (rinkos požymiai) registruoti kaip „netaikoma“ | Taip, su priežastimi (Yahoo neleidžiamas) |
| **U13** | Vertinimo adapteris (S8, AB-5, Holm m) – kodas prieš užšaldymą, kad registracija apimtų visą kodą | Leisti G1a prieš G1 |

## Priedas C. Juodraščio patikra (prieš užšaldymą)

Kiekvienas sprendimas S1–S13 ir S2-B turi skyrių (Priedas A). Visi 15 privalomų skyrių yra. Šiame dokumente minimi skaičiai ir SHA patikrinti automatiškai (žr. commit'o žinutę):
- aprėptis;
- Yahoo eilutės;
- būsenos;
- SHA.


## Priedas D. Šešios AB-8 hipotezės, kurias V6.5b praleido

- **V6.5b registracija** deklaravo: „AB-8 (be 2020–2021 kohortų mokyme) – su E = 2 tai no-op“.
- **V6.5b kodas** (`run_job`) kiekvieniems testo metams praleidžia variantą, jei išmetamų metų mokyme nėra. Todėl AB-8 prognozių neliko, o šešios hipotezės (po vieną kiekvienam algoritmui) į Holm šeimą **neatsirado ir nebuvo užrašytos**.
- V6.5b šeimos dydis (196) buvo **apskaičiuotų** hipotezių skaičius, ne registruotų.
- **C4:**
  - inventorius sudaromas pagal registraciją prieš vykdymą;
  - AB-8 įrašomas kaip `noop` su priežastimi („išmetami metai [2020, 2021] niekada nepatenka į mokymą (E = 2)“);
  - patikrinta, kad V6.5b sąlygomis inventorius tiksliai atkuria V6.5b apskaičiuotą šeimą (196, identiški ID);
  - registruota, bet neapskaičiuota hipotezė vertinant tampa `not_evaluable` – įskaičiuojama į m, niekada neatmetama;
  - neregistruota ar dubliuota – vertinimas sustoja.
- Šis V6.5b neatitikimas V6.5b rezultatų **nekeičia** (no-op hipotezė yra tapati `main`). Jis atskleidžiamas skaidrumo dėlei.

## Priedas E. Slankiojo kablelio elgsena ties +3 p. p. riba

- **V6.5b C2:** `a >= b + 0.03`. Kai skirtumas lygiai 3 p. p. (pvz., 0,43 ir 0,40), dvejetainėje aritmetikoje `0.40 + 0.03 = 0.43000000000000005`, todėl lygybė vertinama kaip „nepavyko“.
- **Registruotas tekstas – „≥ +3 p. p.“.** C4 (`evaluate.c2_eval`) tikrina `(a − b) ≥ 0,03 − 1e-9`.
- Metrikos vidurkiai V6.5b suapvalinami iki 4 ženklų, todėl tolerancija 1e-9 neleidžia praeiti jokiam skirtumui, mažesniam nei 3 p. p. (mažiausias kitas skirtumas – 0,0299).
- **Testai:** riba 0,43 / 0,40 → praeina; 0,4299 / 0,40 → nepraeina; 0,0999 / 0,07 → nepraeina.
- Tai tikslus registruotos ribos įgyvendinimas, **ne susilpninimas**.

## Priedas F. Visi žinomi duomenų ir metodikos apribojimai (užšaldymo metu)

1. **C4 neapmokytas ir neįvertintas.** PIT teisingumas neįrodo prognozavimo vertės.
2. **Kūrimo kohortos 2012–2021 jau matytos** (V6.5b su užterštais požymiais). Kūrimo rezultatas – tiriamasis; patvirtinimas – tik atskirai registruotas H1 arba perspektyvinis testas.
3. **Statistinis trapumas:** ~7 testo metai; t testas su df ≈ 6; Holm m = 196.
4. **Yahoo priklausomybė:** 1 621 eilutė (6,2 %) į V6.2 aibę pateko tik per Yahoo kainas; eilutės, kurias Yahoo filtrai išmetė, neįvertinamos.
5. **Atrankos šališkumas:**
   - etikečių prieinamumas – g12 92,2 %, q12 78,8 %;
   - `acquired_unknown`;
   - `priced` zondo AUC 0,769.
6. **S2-B:**
   - baigtinis alternatyvių XBRL konceptų registras;
   - liekamoji klaidingo išvesto 0 rizika (ypač daliniam skolos atvejui);
   - didžioji dalis B reikšmių remiasi bent vienu išvestu 0.
7. **Maža aprėptis** (visos eilutės): `netdebt_ebitda` 17,5 %, `roic` 21,0 %, `debt_equity` 30,5 %, `no_debt` 33,5 %.
8. **AB-5 sąrašas ir Holm inventorius** – preliminarūs (gyvas SEC failas `c4src-8117020d609b-3b32ffff696c`). Galutiniai perskaičiuojami ta pačia užšaldyta funkcija iš archyvuoto rinkinio (G3) prieš mokymą. Taikomas m = 196 nesikeičia, kol inventorius ≤ 196. Didesnis inventorius → m = inventorius (automatiškai, U2).
9. **Įsigijimai ir delistingas:** D1 neišspręstas; ~39 galimai klaidingi išėjimai (D1 imtis); grąžų tikslai blokuoti.
10. **8-K šaltinis:** 0,54 % neatitikimų 2013–2021; 2012 – nepatikrinama.
11. **2018 m.:** 306 eilutės be pajamų (ASC 606) – NaN.
12. **SEC failai gyvi:** kol nėra archyvo (G2), niekas neatkuriama baitas į baitą.
13. **S8 kriterijaus pakeitimą paskatino matyti V6.5b rezultatai** (U7).
14. **S9 terminas:** išsaugotos V6.5b prognozės galioja iki 2027-03-10 (U6).
15. **V6.5b neatitikimai:** AB-8 (Priedas D); slankiojo kablelio riba (Priedas E).
16. **AB-2 netaikoma** (U12): rinkos požymių C4 nėra, todėl V6.5b AB-2 ablacijos atitikmens nėra.
