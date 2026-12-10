# INVESTAI V6.5b – A ir B pagrindinių tikslų eksperimentai: ataskaita

- **Data:** 2026-12-10. Savininko patvirtinimas – 2026-12-10.
- **Kodas:** `v6/experiments_v65b.py`, commit `184a507` (išankstinė registracija – `INVESTAI_V65B_PREREGISTRATION.md`, tame pačiame commit'e, prieš paleidimą).
- **Paleidimas:** GitHub Actions 48500743738.
- **Rezultatai:** `out_v6/stage5b/results_v65b.json`; papildomas aprašomasis bendras AUC – `pooled_auc_v65b.json`. Eksperimentų žurnalas – `out_v6/experiment_log_v6.jsonl`: +270 įrašų, iš viso 310; pirmi 40 sutampa baitas į baitą.

> **Svarbu skaityti pirmiausia**
> - Tai **tiriamasis** rezultatas kūrimo kohortose 2012–2021. Šios kohortos jau matytos V2–V5 etapuose. H1 holdout neatidarytas.
> - Tai **ne investavimo signalas** ir ne reitingas. Įmonių lygio prognozės į repo neįrašytos.
> - **Standartiniai rezultatai galioja turimų (`complete`) etikečių imčiai, o ne visai rinkai.**
>   - `hg_biz_g12_v1`: etiketė prieinama 92,2 % tinkamų testo eilučių;
>   - `qv_q12_v1`: 78,8 %.
> - Atrankos zondas su tuo pačiu požymių rinkiniu (V6.5a): kainų buvimo AUC 0,769 > 0,65. **Rezultatai žymimi kaip galimai atrankos paveikti.**
> - **Statistinė išvada remiasi tik 7 metiniais stebėjimais (2015–2021), todėl yra trapi.** Ji negali būti aiškinama kaip plataus, visos rinkos patvirtinimas (žr. 15 skyrių).
> - **Savininko sprendimai (2026-12-10)** – 15 skyrius. Aprašomasis bendras AUC – 16 skyrius.

## 0. Santrauka

**`hg_biz_g12_v1` (A, pajamų augimas ≥ 25 % per 12 mėn.).**
- **Išvada:** **pranašumas parodytas kūrimo duomenyse (tiriamasis; ne naudojimui; H1 neatidarytas).**
- **Kas atitiko visus kriterijus:** HGB, XGBoost, LightGBM ir CatBoost.
- **Pagrindiniai skaičiai:**
  - AUC metų viduje – 0,838–0,843;
  - stipriausias etalonas (parsimoninis logit) – 0,738;
  - ΔAUC ≈ +0,10, 95 % PI apatinė riba ≥ 0,077;
  - Precision@top 10 % – 0,646–0,655 (etalono 0,537).
- **Kas neatitiko:**
  - RF – vien dėl C6 (ablacija „augimas“ po Holm nereikšminga);
  - Logit – dėl C1, C2 ir C6.

**`qv_q12_v1` (B, kitų metų veiklos pelnas > 0 ir FCF > 0).**
- **Išvada:** **PREDICTIVE VALUE NOT PROVEN.**
- **Pagrindiniai skaičiai:**
  - boosting modelių AUC – 0,923;
  - parsimoninis logit – 0,887;
  - ΔAUC +0,035–0,036, PI apatinė riba ≥ 0,029, Holm reikšminga.
- **Kodėl NOT PROVEN.** Visi boosting modeliai ir RF atitinka C1, C3–C6 ir F, bet **neatitinka C2**. Taip yra **tik dėl protokolo papildomo reikalavimo Precision@top 25**:
  - etalono P@25 = 0,977;
  - reikalaujama ≥ 1,007, o tai matematiškai neįmanoma.
- **Pagal V6.4 plano top 10 % reikalavimą** C2 tenkina RF, HGB, XGBoost, LightGBM ir CatBoost (+0,031…+0,039). Išvada nekeičiama, nes registracijoje abu K užfiksuoti kaip privalomi. **Tai savininko sprendimui (12 skyrius).**

**Įmonių atskyrimas (abu tikslai).** Pranašumas prieš etaloną išlieka ir tada, kai etalonai taip pat permokomi be testo įmonių:
- `g12` boosting: ΔAUC +0,121…+0,127;
- `q12`: +0,037…+0,038.

**SHA patikra.** Prieš ir po eksperimentų visi 4 užšaldyti artefaktai sutampa.

**Testai.** 279 passed – lokaliai ir CI.

## 1. Apimtis, saugikliai ir duomenys

- **Tikslai:** tik `hg_biz_g12_v1` ir `qv_q12_v1`. Kodas atmeta kitus (testas).
- **Ko nedaryta:**
  - V6.5c, C šeima, H1;
  - reitingai, signalai;
  - mokami API, pirkimai, el. laiškai;
  - `main` ir produkcijos pakeitimai.
- **Prognozių saugojimas.** Įmonių lygio prognozės buvo tik trumpalaikiai workflow artefaktai (3 d.), į repo neįrašytos. Tai tikrina testas.
- **Walk-forward, E = 2 m.:**
  - testo metai 2015–2021 (7);
  - 2014 m. praleisti – tik 1 mokymo kohorta;
  - purge pašalino 0 eilučių: su E = 2 visos mokymo etiketės žinomos iki testo datos.

| Testo metai | g12 mokymas (teig.) | g12 testas (teig.) | q12 mokymas (teig.) | q12 testas (teig.) |
|---|---|---|---|---|
| 2014 (praleista) | 2012 (262) | 2069 (322) | 1808 (1105) | 1900 (1102) |
| 2015 | 4060 (581) | 2061 (257) | 3648 (2207) | 1926 (1094) |
| 2016 | 6129 (903) | 2044 (354) | 5548 (3309) | 1895 (1084) |
| 2017 | 8190 (1160) | 2038 (387) | 7474 (4403) | 1860 (1074) |
| 2018 | 10234 (1514) | 2189 (322) | 9369 (5487) | 1960 (1082) |
| 2019 | 12272 (1901) | 2215 (280) | 11229 (6561) | 1986 (987) |
| 2020 | 14461 (2223) | 2251 (675) | 13189 (7643) | 2029 (1076) |
| 2021 | 16676 (2503) | 2415 (803) | 15175 (8630) | 2214 (948) |

## 2. Metodika (trumpai; visa – išankstinėje registracijoje)

**Modeliai:**
- 6 algoritmai su fiksuotais tinkleliais (44 konfigūracijos);
- derinimas – tik vidinėje validacijoje: kohorta Y − 2, vidinis mokymas ≤ Y − 4;
- 2015 m. – atsarginė konfigūracija;
- ankstyvas sustabdymas – maks. 2 000 iteracijų, kantrybė 100.

**Požymiai:** užšaldyti `fund_v6` (115 medžiams / 72 logit); E-A2 ir E-B2 – `fund_v5` (74).

**Etalonai:**
- A: `last_growth` (pirminis), `accel`, dydis, parsimoninis logit (7 požymiai), atsitiktinis;
- B: kokybės taisyklė (pirminis), FCF maržos taisyklė, Piotroski aproksimacija, parsimoninis logit (7), atsitiktinis;
- ženklas parenkamas tik mokyme.

**Metrikos:** metų (kohortų) metrikų vidurkis – AUC, PR-AUC, Precision@top 10 % ir @top 25.

**Statistika:**
- 95 % PI – blokinis bootstrap pagal metus (2 000);
- p – vienpusis porinis t testas per metus;
- Holm (α = 0,05) visoje šeimoje: m = 196 kiekvienam tikslui (6 algoritmai × 5 etalonai × 2 metrikos + fund_v5 3 × 5 × 2 + ablacijos);
- BH (q = 0,10) – informacija.

## 3. `hg_biz_g12_v1` – pagrindiniai rezultatai

**Etalonai** (AUC ir kitos metrikos – metų vidurkis). Stipriausias pagal visas metrikas – parsimoninis logit.

| Etalonas | AUC | PR-AUC | P@10 % | P@25 |
|---|---|---|---|---|
| last_growth (pirminis) | 0,628 | 0,334 | 0,465 | 0,406 |
| accel | 0,575 | 0,245 | 0,305 | 0,337 |
| dydis | 0,581 | 0,242 | 0,253 | 0,274 |
| parsimoninis logit | 0,738 | 0,447 | 0,537 | 0,709 |
| atsitiktinis | 0,500 | 0,199 | 0,199 | 0,199 |

**Modeliai prieš stipriausią ir pirminį etaloną** (Holm m = 196):

| Algoritmas | AUC | PR-AUC | P@10 % | P@25 | ΔAUC prieš stipriausią [95 % PI] | Holm p | ΔPR-AUC prieš stipriausią [95 % PI] | Holm p | ΔAUC prieš pirminį [95 % PI] |
|---|---|---|---|---|---|---|---|---|---|
| Logit | 0,793 | 0,510 | 0,610 | 0,726 | +0,055 [0,026; 0,080] | 8.6e-02 | +0,063 [0,031; 0,092] | 8.6e-02 | +0,166 [0,131; 0,202] |
| RF | 0,838 | 0,580 | 0,653 | 0,863 | +0,100 [0,074; 0,122] | 7.7e-03 | +0,133 [0,085; 0,173] | 2.3e-02 | +0,210 [0,173; 0,245] |
| HGB | 0,842 | 0,584 | 0,655 | 0,846 | +0,104 [0,080; 0,122] | 5.4e-03 | +0,138 [0,097; 0,172] | 1.1e-02 | +0,214 [0,177; 0,249] |
| XGBoost | 0,843 | 0,577 | 0,654 | 0,817 | +0,104 [0,083; 0,121] | 4.3e-03 | +0,131 [0,096; 0,160] | 7.7e-03 | +0,215 [0,177; 0,251] |
| LightGBM | 0,839 | 0,579 | 0,646 | 0,857 | +0,101 [0,077; 0,121] | 5.6e-03 | +0,132 [0,092; 0,167] | 1.2e-02 | +0,211 [0,175; 0,245] |
| CatBoost | 0,838 | 0,569 | 0,655 | 0,789 | +0,100 [0,078; 0,119] | 5.1e-03 | +0,123 [0,092; 0,151] | 7.8e-03 | +0,210 [0,174; 0,245] |

**Priėmimo kriterijai:**

| Algoritmas | C1 | C2 | C3 | C4 | C5 | C6 | C7 | F (≥ 0,02) | Visi |
|---|---|---|---|---|---|---|---|---|---|
| Logit | ✗ | ✗ | ✓ | ✓ | ✓ | ✗ | n/t | ✓ | **NE** |
| RF | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | n/t | ✓ | **NE** |
| HGB | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | n/t | ✓ | **TAIP** |
| XGBoost | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | n/t | ✓ | **TAIP** |
| LightGBM | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | n/t | ✓ | **TAIP** |
| CatBoost | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | n/t | ✓ | **TAIP** |

**C2 – Precision@K** (stipriausias etalonas pagal tą K + 0,03):

| Algoritmas | P@10 % modelis | Etalonas | Skirtumas | P@25 modelis | Etalonas | Skirtumas |
|---|---|---|---|---|---|---|
| Logit | 0,610 | 0,537 | +0,073 | 0,726 | 0,709 | +0,017 |
| RF | 0,653 | 0,537 | +0,116 | 0,863 | 0,709 | +0,154 |
| HGB | 0,655 | 0,537 | +0,119 | 0,846 | 0,709 | +0,137 |
| XGBoost | 0,654 | 0,537 | +0,118 | 0,817 | 0,709 | +0,108 |
| LightGBM | 0,646 | 0,537 | +0,109 | 0,857 | 0,709 | +0,148 |
| CatBoost | 0,655 | 0,537 | +0,118 | 0,789 | 0,709 | +0,080 |

**C3 – stabilumas ir 2020–2021 m. (ΔAUC prieš stipriausią pagal metus):**

| Algoritmas | Laimėti metai | ΔAUC be 2020–21 [PI] | ΔAUC tik 2020–21 [PI] | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|---|---|---|---|---|
| Logit | 6/7 | +0,076 [0,067; 0,086] | +0,003 [−0,017; 0,022] | +0,060 | +0,069 | +0,077 | +0,092 | +0,084 | +0,022 | −0,017 |
| RF | 7/7 | +0,113 [0,091; 0,130] | +0,065 [0,038; 0,092] | +0,070 | +0,113 | +0,136 | +0,127 | +0,121 | +0,092 | +0,038 |
| HGB | 7/7 | +0,118 [0,102; 0,128] | +0,068 [0,045; 0,092] | +0,086 | +0,123 | +0,131 | +0,127 | +0,123 | +0,092 | +0,045 |
| XGBoost | 7/7 | +0,117 [0,100; 0,126] | +0,073 [0,052; 0,095] | +0,084 | +0,124 | +0,128 | +0,125 | +0,123 | +0,095 | +0,052 |
| LightGBM | 7/7 | +0,116 [0,099; 0,128] | +0,064 [0,045; 0,083] | +0,083 | +0,118 | +0,132 | +0,124 | +0,122 | +0,083 | +0,045 |
| CatBoost | 7/7 | +0,112 [0,094; 0,127] | +0,070 [0,052; 0,088] | +0,077 | +0,112 | +0,131 | +0,128 | +0,114 | +0,088 | +0,052 |

- **2020–2021 m.** Pranašumas mažesnis (boosting +0,064…+0,073, 2021 m. +0,045…+0,052), bet teigiamas, PI > 0.
- **Be 2020–2021 m.** Pranašumas +0,112…+0,118.
- **Teigiamų dalis** 2020–2021 m. didesnė: 30 % ir 33 %, palyginti su 12,5–19,0 % 2015–2019 m.
- **AB-8** (be 2020–2021 kohortų mokyme) – no-op: su E = 2 jos mokyme niekada nepatenka.
- **AB-8b** (be kohortų, kurių etiketės langas apima 2020–2021) keičia tik 2021 m. Boosting ΔAUC 2021 m. – +0,054…+0,061 (pagrindinis +0,045…+0,052).

## 4. `qv_q12_v1` – pagrindiniai rezultatai

**Etalonai.** Stipriausias pagal visas metrikas – parsimoninis logit.

| Etalonas | AUC | PR-AUC | P@10 % | P@25 |
|---|---|---|---|---|
| kokybės taisyklė (pirminis) | 0,842 | 0,833 | 0,907 | 0,960 |
| FCF maržos taisyklė | 0,811 | 0,748 | 0,737 | 0,503 |
| Piotroski (aprox.) | 0,797 | 0,770 | 0,852 | 0,863 |
| parsimoninis logit | 0,887 | 0,878 | 0,946 | 0,977 |
| atsitiktinis | 0,500 | 0,532 | 0,532 | 0,532 |

**Modeliai:**

| Algoritmas | AUC | PR-AUC | P@10 % | P@25 | ΔAUC prieš stipriausią [95 % PI] | Holm p | ΔPR-AUC prieš stipriausią [95 % PI] | Holm p | ΔAUC prieš pirminį [95 % PI] |
|---|---|---|---|---|---|---|---|---|---|
| Logit | 0,911 | 0,909 | 0,972 | 0,989 | +0,024 [0,017; 0,032] | 1.4e-02 | +0,031 [0,021; 0,042] | 1.4e-02 | +0,069 [0,060; 0,080] |
| RF | 0,921 | 0,920 | 0,977 | 0,994 | +0,033 [0,027; 0,040] | 4.4e-03 | +0,042 [0,033; 0,050] | 4.4e-03 | +0,079 [0,069; 0,089] |
| HGB | 0,923 | 0,924 | 0,985 | 1,000 | +0,036 [0,029; 0,043] | 4.2e-03 | +0,047 [0,036; 0,058] | 4.8e-03 | +0,081 [0,073; 0,091] |
| XGBoost | 0,923 | 0,924 | 0,980 | 1,000 | +0,036 [0,029; 0,043] | 4.4e-03 | +0,046 [0,035; 0,058] | 5.6e-03 | +0,082 [0,073; 0,091] |
| LightGBM | 0,923 | 0,924 | 0,984 | 1,000 | +0,036 [0,029; 0,043] | 4.4e-03 | +0,047 [0,036; 0,058] | 5.0e-03 | +0,081 [0,073; 0,091] |
| CatBoost | 0,923 | 0,923 | 0,977 | 1,000 | +0,035 [0,029; 0,043] | 4.4e-03 | +0,045 [0,034; 0,057] | 5.4e-03 | +0,081 [0,072; 0,091] |

**Priėmimo kriterijai:**

| Algoritmas | C1 | C2 | C3 | C4 | C5 | C6 | C7 | F (≥ 0,02) | Visi |
|---|---|---|---|---|---|---|---|---|---|
| Logit | ✓ | ✗ | ✓ | ✓ | ✓ | ✗ | n/t | ✓ | **NE** |
| RF | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | n/t | ✓ | **NE** |
| HGB | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | n/t | ✓ | **NE** |
| XGBoost | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | n/t | ✓ | **NE** |
| LightGBM | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | n/t | ✓ | **NE** |
| CatBoost | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | n/t | ✓ | **NE** |

**C2 – Precision@K:**

| Algoritmas | P@10 % modelis | Etalonas | Skirtumas | P@25 modelis | Etalonas | Skirtumas |
|---|---|---|---|---|---|---|
| Logit | 0,972 | 0,946 | +0,026 | 0,989 | 0,977 | +0,011 |
| RF | 0,977 | 0,946 | +0,031 | 0,994 | 0,977 | +0,017 |
| HGB | 0,985 | 0,946 | +0,039 | 1,000 | 0,977 | +0,023 |
| XGBoost | 0,980 | 0,946 | +0,034 | 1,000 | 0,977 | +0,023 |
| LightGBM | 0,984 | 0,946 | +0,038 | 1,000 | 0,977 | +0,023 |
| CatBoost | 0,977 | 0,946 | +0,031 | 1,000 | 0,977 | +0,023 |

**Kodėl C2 nepavyksta.** Stipriausio etalono P@25 = 0,977, todėl reikalavimas „≥ etalonas + 0,03“ reiškia ≥ 1,007.
- Precision negali viršyti 1. HGB, XGBoost, LightGBM ir CatBoost pasiekia **1,000** (visos 25 viršutinės įmonės kiekvienais metais teigiamos), bet kriterijus vis tiek neįvykdomas.
- Top 10 % reikalavimą (V6.4 plano 6 sk. 2 p.) atitinka RF (+0,031), HGB (+0,039), XGBoost (+0,034), LightGBM (+0,038) ir CatBoost (+0,031). Logit neatitinka (+0,026).
- **Patvirtinta:** pagal registraciją išvada – PREDICTIVE VALUE NOT PROVEN.
- **Faktas, ne pakeitimas:** jei būtų taikomas tik V6.4 plano top 10 % reikalavimas, RF, HGB, XGBoost, LightGBM ir CatBoost atitiktų visus kriterijus.
- Kriterijaus po rezultatų nekeičiu. Tai klausimas savininkui (12 skyrius).

**C3 – stabilumas ir 2020–2021 m.:**

| Algoritmas | Laimėti metai | ΔAUC be 2020–21 [PI] | ΔAUC tik 2020–21 [PI] | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|---|---|---|---|---|
| Logit | 7/7 | +0,024 [0,015; 0,035] | +0,023 [0,021; 0,025] | +0,016 | +0,011 | +0,021 | +0,026 | +0,045 | +0,025 | +0,021 |
| RF | 7/7 | +0,035 [0,026; 0,043] | +0,030 [0,026; 0,035] | +0,031 | +0,019 | +0,037 | +0,037 | +0,049 | +0,035 | +0,026 |
| HGB | 7/7 | +0,036 [0,027; 0,046] | +0,035 [0,033; 0,037] | +0,032 | +0,021 | +0,035 | +0,037 | +0,054 | +0,037 | +0,033 |
| XGBoost | 7/7 | +0,036 [0,026; 0,047] | +0,035 [0,033; 0,037] | +0,036 | +0,018 | +0,036 | +0,038 | +0,054 | +0,037 | +0,033 |
| LightGBM | 7/7 | +0,036 [0,026; 0,046] | +0,035 [0,034; 0,037] | +0,033 | +0,019 | +0,036 | +0,039 | +0,053 | +0,037 | +0,034 |
| CatBoost | 7/7 | +0,036 [0,026; 0,046] | +0,034 [0,033; 0,035] | +0,035 | +0,019 | +0,037 | +0,037 | +0,053 | +0,035 | +0,033 |

Pranašumas stabilus visais metais (7 iš 7), taip pat 2020–2021 m. (+0,034…+0,035) ir be jų (+0,035…+0,036).

## 5. Įmonių atskyrimo jautrumas (savininko 4 punktas – trys dydžiai atskirai)

**Žymėjimas:**
- (a) galutinis AUC, kai iš mokymo pašalintos visos testo kohortos įmonės;
- (b) standartinis walk-forward AUC;
- (a) − (b) – pokytis **AUC punktais**;
- (c) skirtumas nuo stipriausio etalono, kai etalonas taip pat permokytas be testo įmonių.

Visi dydžiai – AUC metų viduje.

**`hg_biz_g12_v1`:**

| Algoritmas | (a) AUC be testo įmonių | (b) Standartinis AUC | (a) − (b), punktai [PI] | (c) Etalono AUC be testo įmonių | (c) ΔAUC prieš etaloną be testo įmonių [PI] | Įmonių klasterių bootstrap ΔAUC PI |
|---|---|---|---|---|---|---|
| Logit | 0,746 | 0,793 | −0,048 [−0,068; −0,033] | 0,696 | +0,050 [0,021; 0,078] | [0,045; 0,066] |
| RF | 0,820 | 0,838 | −0,017 [−0,027; −0,009] | 0,696 | +0,125 [0,095; 0,154] | [0,090; 0,110] |
| HGB | 0,818 | 0,842 | −0,024 [−0,040; −0,009] | 0,696 | +0,122 [0,091; 0,149] | [0,094; 0,114] |
| XGBoost | 0,821 | 0,843 | −0,022 [−0,036; −0,010] | 0,696 | +0,125 [0,096; 0,152] | [0,094; 0,115] |
| LightGBM | 0,817 | 0,839 | −0,022 [−0,036; −0,009] | 0,696 | +0,121 [0,091; 0,149] | [0,091; 0,112] |
| CatBoost | 0,823 | 0,838 | −0,015 [−0,024; −0,007] | 0,696 | +0,127 [0,102; 0,150] | [0,090; 0,111] |

**`qv_q12_v1`:**

| Algoritmas | (a) AUC be testo įmonių | (b) Standartinis AUC | (a) − (b), punktai [PI] | (c) Etalono AUC be testo įmonių | (c) ΔAUC prieš etaloną be testo įmonių [PI] | Įmonių klasterių bootstrap ΔAUC PI |
|---|---|---|---|---|---|---|
| Logit | 0,902 | 0,911 | −0,009 [−0,017; −0,003] | 0,881 | +0,021 [0,013; 0,030] | [0,019; 0,028] |
| RF | 0,918 | 0,921 | −0,003 [−0,005; −0,002] | 0,881 | +0,037 [0,033; 0,041] | [0,028; 0,038] |
| HGB | 0,918 | 0,923 | −0,005 [−0,006; −0,003] | 0,881 | +0,038 [0,034; 0,042] | [0,031; 0,041] |
| XGBoost | 0,919 | 0,923 | −0,004 [−0,007; −0,002] | 0,881 | +0,038 [0,035; 0,043] | [0,031; 0,041] |
| LightGBM | 0,918 | 0,923 | −0,005 [−0,007; −0,004] | 0,881 | +0,037 [0,033; 0,042] | [0,031; 0,041] |
| CatBoost | 0,918 | 0,923 | −0,004 [−0,006; −0,003] | 0,881 | +0,038 [0,032; 0,043] | [0,030; 0,041] |

**Skaitymas:**
- **`g12`:** atskyrus įmones, boosting AUC **sumažėja 0,015–0,024 punkto**, iki 0,817–0,823. Logit sumažėja 0,048 punkto, iki 0,746. Skirtumas nuo etalono be testo įmonių – **+0,121…+0,127**: didesnis nei standartinis, nes etalonas be testo įmonių nukrenta labiau (0,738 → 0,696).
- **`q12`:** sumažėja 0,003–0,009 punkto, iki 0,902–0,919; skirtumas nuo etalono +0,021…+0,038.
- Įmonių pasikartojimo efektas šiems dviem tikslams daug mažesnis nei V6.5a ilgesnių horizontų tikslams.

## 6. Pogrupiai (C4)

Ženklai: „Imtis“ – pakankama / ribota / per maža (≥ 30 / ≥ 10 / < 10 teigiamų). ΔAUC – HGB prieš stipriausią etaloną. Paskutinis stulpelis – mažiausias Δ tarp visų 6 algoritmų.

**`hg_biz_g12_v1`:**

| Grupė | Reikšmė | n | Teig. | Imtis | HGB AUC | Etalono AUC | ΔAUC [95 % PI] | Mažiausias Δ tarp 6 algoritmų |
|---|---|---|---|---|---|---|---|---|
| Kaina datai t | 0 | 4973 | 952 | pakankama | 0,839 | 0,727 | +0,112 [0,091; 0,131] | +0,061 (logit) |
| Kaina datai t | 1 | 10240 | 2126 | pakankama | 0,846 | 0,744 | +0,102 [0,075; 0,127] | +0,055 (logit) |
| PF kvintilis | 0 | 2526 | 637 | pakankama | 0,818 | 0,737 | +0,081 [0,056; 0,103] | +0,039 (logit) |
| PF kvintilis | 1 | 2801 | 656 | pakankama | 0,805 | 0,728 | +0,077 [0,055; 0,098] | +0,027 (logit) |
| PF kvintilis | 2 | 3022 | 616 | pakankama | 0,833 | 0,722 | +0,111 [0,062; 0,162] | +0,068 (logit) |
| PF kvintilis | 3 | 3114 | 527 | pakankama | 0,842 | 0,712 | +0,130 [0,097; 0,167] | +0,083 (logit) |
| PF kvintilis | 4 | 3197 | 441 | pakankama | 0,876 | 0,739 | +0,137 [0,101; 0,169] | +0,075 (logit) |
| PF kvintilis | nan | 553 | 201 | pakankama | 0,844 | 0,755 | +0,089 [0,054; 0,123] | −0,001 (logit) |
| Sektorius | Didmeninė prekyba | 535 | 83 | pakankama | 0,827 | 0,626 | +0,201 [0,107; 0,283] | +0,053 (logit) |
| Sektorius | Finansai ir nekilnojamas turtas | 1601 | 325 | pakankama | 0,832 | 0,721 | +0,111 [0,079; 0,147] | +0,021 (logit) |
| Sektorius | Gamyba | 6897 | 1418 | pakankama | 0,826 | 0,737 | +0,089 [0,068; 0,105] | +0,051 (logit) |
| Sektorius | Kasyba ir energetika | 711 | 223 | pakankama | 0,765 | 0,677 | +0,087 [0,040; 0,149] | +0,074 (logit) |
| Sektorius | Mažmeninė prekyba | 1097 | 106 | pakankama | 0,879 | 0,742 | +0,137 [0,075; 0,198] | +0,074 (logit) |
| Sektorius | Paslaugos | 2789 | 627 | pakankama | 0,885 | 0,788 | +0,097 [0,070; 0,128] | +0,056 (logit) |
| Sektorius | SPAC / tuščios bendrovės | 34 | 19 | ribota | 0,966 | 0,852 | +0,114 [0,114; 0,114] | −0,261 (logit) |
| Sektorius | Statyba | 223 | 43 | pakankama | 0,854 | 0,729 | +0,125 [0,048; 0,197] | +0,068 (logit) |
| Sektorius | Transportas, ryšiai, komunalinės | 1264 | 225 | pakankama | 0,835 | 0,711 | +0,123 [0,075; 0,163] | +0,059 (logit) |
| Sektorius | Žemės ūkis | 62 | 9 | per maža | – | – | – – | – (–) |
| Istorija | 3-7m | 5200 | 1077 | pakankama | 0,840 | 0,739 | +0,101 [0,088; 0,113] | +0,048 (logit) |
| Istorija | <3m | 1446 | 499 | pakankama | 0,848 | 0,738 | +0,110 [0,091; 0,129] | +0,033 (logit) |
| Istorija | >7m | 8567 | 1502 | pakankama | 0,836 | 0,696 | +0,140 [0,100; 0,176] | +0,094 (logit) |
| Režimas | 2012-16 | 4105 | 611 | pakankama | 0,863 | 0,758 | +0,104 [0,086; 0,123] | +0,065 (logit) |
| Režimas | 2017-19 | 6442 | 989 | pakankama | 0,864 | 0,737 | +0,127 [0,123; 0,131] | +0,084 (logit) |
| Režimas | 2020-21 | 4666 | 1478 | pakankama | 0,788 | 0,719 | +0,068 [0,045; 0,092] | +0,003 (logit) |

**`qv_q12_v1`:**

| Grupė | Reikšmė | n | Teig. | Imtis | HGB AUC | Etalono AUC | ΔAUC [95 % PI] | Mažiausias Δ tarp 6 algoritmų |
|---|---|---|---|---|---|---|---|---|
| Kaina datai t | 0 | 4630 | 1929 | pakankama | 0,914 | 0,882 | +0,032 [0,025; 0,043] | +0,021 (logit) |
| Kaina datai t | 1 | 9240 | 5416 | pakankama | 0,923 | 0,884 | +0,040 [0,033; 0,046] | +0,026 (logit) |
| PF kvintilis | 0 | 2799 | 753 | pakankama | 0,900 | 0,880 | +0,021 [0,011; 0,032] | +0,011 (logit) |
| PF kvintilis | 1 | 2686 | 1046 | pakankama | 0,907 | 0,874 | +0,034 [0,023; 0,048] | +0,018 (logit) |
| PF kvintilis | 2 | 2686 | 1557 | pakankama | 0,885 | 0,845 | +0,041 [0,029; 0,053] | +0,026 (logit) |
| PF kvintilis | 3 | 2563 | 1719 | pakankama | 0,893 | 0,829 | +0,065 [0,051; 0,079] | +0,051 (logit) |
| PF kvintilis | 4 | 2580 | 2068 | pakankama | 0,932 | 0,866 | +0,066 [0,050; 0,086] | +0,049 (logit) |
| PF kvintilis | nan | 556 | 202 | pakankama | 0,946 | 0,920 | +0,026 [0,011; 0,042] | +0,002 (logit) |
| Sektorius | Didmeninė prekyba | 509 | 337 | pakankama | 0,817 | 0,781 | +0,035 [0,013; 0,062] | +0,010 (logit) |
| Sektorius | Finansai ir nekilnojamas turtas | 680 | 396 | pakankama | 0,935 | 0,884 | +0,051 [0,027; 0,076] | +0,031 (logit) |
| Sektorius | Gamyba | 7054 | 3499 | pakankama | 0,935 | 0,918 | +0,017 [0,014; 0,019] | +0,006 (logit) |
| Sektorius | Kasyba ir energetika | 532 | 171 | pakankama | 0,870 | 0,781 | +0,088 [0,056; 0,126] | +0,073 (rf) |
| Sektorius | Mažmeninė prekyba | 1024 | 699 | pakankama | 0,887 | 0,862 | +0,026 [0,002; 0,047] | +0,020 (rf) |
| Sektorius | Paslaugos | 2621 | 1458 | pakankama | 0,938 | 0,920 | +0,018 [0,013; 0,025] | +0,007 (logit) |
| Sektorius | SPAC / tuščios bendrovės | 45 | 6 | per maža | – | – | – – | – (–) |
| Sektorius | Statyba | 169 | 102 | pakankama | 0,774 | 0,783 | −0,008 [−0,039; 0,019] | −0,008 (hgb) |
| Sektorius | Transportas, ryšiai, komunalinės | 1174 | 648 | pakankama | 0,878 | 0,748 | +0,130 [0,106; 0,155] | +0,116 (logit) |
| Sektorius | Žemės ūkis | 62 | 29 | ribota | – | – | – – | – (–) |
| Istorija | 3-7m | 4902 | 2312 | pakankama | 0,928 | 0,902 | +0,025 [0,017; 0,034] | +0,016 (logit) |
| Istorija | <3m | 1485 | 433 | pakankama | 0,953 | 0,917 | +0,036 [0,024; 0,051] | +0,019 (logit) |
| Istorija | >7m | 7483 | 4600 | pakankama | 0,911 | 0,860 | +0,050 [0,045; 0,055] | +0,038 (logit) |
| Režimas | 2012-16 | 3821 | 2178 | pakankama | 0,926 | 0,900 | +0,026 [0,021; 0,032] | +0,014 (logit) |
| Režimas | 2017-19 | 5806 | 3143 | pakankama | 0,919 | 0,877 | +0,042 [0,035; 0,054] | +0,031 (logit) |
| Režimas | 2020-21 | 4243 | 2024 | pakankama | 0,925 | 0,890 | +0,035 [0,033; 0,037] | +0,023 (logit) |

**Skaitymas:**
- Nė vienas algoritmas neturi reikšmingai blogesnio rezultato jokiame pakankamame pogrupyje.
- Pranašumas yra ir **be kainų**:
  - `g12` HGB: be kainų +0,112, su kainomis +0,102;
  - `q12` HGB: be kainų +0,032, su kainomis +0,040.
- Pranašumas **didėja su dydžiu**:
  - `g12`: nuo +0,081 (kvintilis 0) iki +0,137 (kvintilis 4);
  - `q12`: nuo +0,021 iki +0,066.
- **Silpniausi pogrupiai (nereikšmingi, PI apima 0):**
  - `q12` statyba (HGB −0,008; 169 eilutės);
  - `g12` logit – PF nežinomas (−0,001) ir 2020–21 m. režimas (+0,003).

## 7. Išlikimo kontrolės (C5): `acquired_unknown` = 0 / 1 ribos

**`hg_biz_g12_v1`:**

| Algoritmas | Pagrindinis ΔAUC [PI] | acquired_unknown = 0 [PI] | acquired_unknown = 1 [PI] |
|---|---|---|---|
| Logit | +0,055 [0,026; 0,080] | +0,053 [0,025; 0,077] | +0,060 [0,032; 0,085] |
| RF | +0,100 [0,074; 0,122] | +0,098 [0,072; 0,120] | +0,093 [0,071; 0,113] |
| HGB | +0,104 [0,080; 0,122] | +0,102 [0,078; 0,120] | +0,098 [0,078; 0,116] |
| XGBoost | +0,104 [0,083; 0,121] | +0,102 [0,081; 0,119] | +0,100 [0,081; 0,115] |
| LightGBM | +0,101 [0,077; 0,121] | +0,099 [0,075; 0,118] | +0,096 [0,075; 0,115] |
| CatBoost | +0,100 [0,078; 0,119] | +0,098 [0,076; 0,117] | +0,098 [0,079; 0,115] |

**`qv_q12_v1`:**

| Algoritmas | Pagrindinis ΔAUC [PI] | acquired_unknown = 0 [PI] | acquired_unknown = 1 [PI] |
|---|---|---|---|
| Logit | +0,024 [0,017; 0,032] | +0,024 [0,018; 0,033] | +0,022 [0,016; 0,029] |
| RF | +0,033 [0,027; 0,040] | +0,034 [0,027; 0,041] | +0,032 [0,026; 0,038] |
| HGB | +0,036 [0,029; 0,043] | +0,036 [0,029; 0,044] | +0,034 [0,028; 0,041] |
| XGBoost | +0,036 [0,029; 0,043] | +0,036 [0,029; 0,044] | +0,034 [0,027; 0,041] |
| LightGBM | +0,036 [0,029; 0,043] | +0,036 [0,029; 0,044] | +0,034 [0,027; 0,041] |
| CatBoost | +0,035 [0,029; 0,043] | +0,036 [0,029; 0,044] | +0,034 [0,028; 0,041] |

Abiem tikslams, visiems algoritmams išvada ir ženklas nesikeičia: nestabilumo žymos nėra.

## 8. Ablacijos (C6 ir informacija)

Pagal AB-1 grupę pateiktas ΔAUC prieš stipriausią. ✗ – PI apima 0 arba po Holm nereikšminga; no-op – logit rinkinyje tos grupės nėra.

**`hg_biz_g12_v1` (AB-1):**

| Algoritmas | augimas | kokybė | sveikata | praskiedimas | koncentracija | 8-K | ketvirtiniai | sąveika | dydis | istorija | new_v6 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Logit | +0,031 ✗ | +0,055 ✗ | +0,055 ✗ | +0,052 ✗ | +0,055 ✗ | +0,045 ✗ | +0,054 ✗ | +0,055 ✗ | no-op | +0,056 ✗ | +0,053 ✗ |
| RF | +0,077 ✗ | +0,099 | +0,100 | +0,100 | +0,100 | +0,093 | +0,095 | +0,100 | +0,100 | +0,099 | +0,099 |
| HGB | +0,083 | +0,101 | +0,104 | +0,103 | +0,104 | +0,093 | +0,099 | +0,103 | +0,103 | +0,104 | +0,102 |
| XGBoost | +0,082 | +0,102 | +0,103 | +0,105 | +0,104 | +0,095 | +0,102 | +0,105 | +0,104 | +0,104 | +0,102 |
| LightGBM | +0,082 | +0,102 | +0,102 | +0,103 | +0,102 | +0,091 | +0,098 | +0,101 | +0,102 | +0,103 | +0,102 |
| CatBoost | +0,080 | +0,100 | +0,100 | +0,100 | +0,101 | +0,091 | +0,099 | +0,100 | +0,100 | +0,101 | +0,099 |

**`hg_biz_g12_v1` (kitos ablacijos, informacija):**

| Algoritmas | ab2_all | ab3_no_missing | ab4_size_neutral | ab5_cov40 | ab6_parsimonious | ab8b_no_covid_label_windows | abf1_no_f1 |
|---|---|---|---|---|---|---|---|
| Logit | +0,066 | +0,052 | +0,056 | no-op | +0,003 | −0,016 | +0,055 |
| RF | +0,103 | +0,100 | +0,086 | +0,100 | +0,077 | +0,040 | +0,101 |
| HGB | +0,109 | +0,100 | +0,091 | +0,103 | +0,070 | +0,058 | +0,103 |
| XGBoost | +0,110 | +0,100 | +0,094 | +0,104 | +0,071 | +0,054 | +0,104 |
| LightGBM | +0,107 | +0,100 | +0,091 | +0,102 | +0,071 | +0,055 | +0,104 |
| CatBoost | +0,105 | +0,101 | +0,087 | +0,099 | +0,072 | +0,061 | +0,102 |

**`qv_q12_v1` (AB-1):**

| Algoritmas | augimas | kokybė | sveikata | praskiedimas | koncentracija | 8-K | ketvirtiniai | sąveika | dydis | istorija | new_v6 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Logit | +0,022 | +0,004 ✗ | +0,024 | +0,024 | +0,024 | +0,024 | +0,018 | +0,024 | no-op | +0,024 | +0,022 |
| RF | +0,033 | +0,031 | +0,034 | +0,033 | +0,033 | +0,034 | +0,029 | +0,033 | +0,033 | +0,033 | +0,033 |
| HGB | +0,035 | +0,033 | +0,035 | +0,036 | +0,036 | +0,036 | +0,033 | +0,036 | +0,036 | +0,035 | +0,035 |
| XGBoost | +0,036 | +0,034 | +0,036 | +0,036 | +0,036 | +0,037 | +0,033 | +0,036 | +0,036 | +0,036 | +0,036 |
| LightGBM | +0,035 | +0,033 | +0,036 | +0,036 | +0,036 | +0,036 | +0,032 | +0,036 | +0,036 | +0,036 | +0,035 |
| CatBoost | +0,034 | +0,033 | +0,035 | +0,035 | +0,035 | +0,035 | +0,031 | +0,035 | +0,035 | +0,035 | +0,035 |

**`qv_q12_v1` (kitos ablacijos):**

| Algoritmas | ab2_all | ab3_no_missing | ab4_size_neutral | ab5_cov40 | ab6_parsimonious | ab8b_no_covid_label_windows | abf1_no_f1 |
|---|---|---|---|---|---|---|---|
| Logit | +0,029 | +0,014 | +0,013 | no-op | +0,000 | +0,021 | −0,011 |
| RF | +0,035 | +0,029 | +0,028 | +0,034 | +0,027 | +0,026 | +0,024 |
| HGB | +0,038 | +0,034 | +0,030 | +0,035 | +0,027 | +0,032 | +0,028 |
| XGBoost | +0,039 | +0,034 | +0,029 | +0,037 | +0,027 | +0,033 | +0,029 |
| LightGBM | +0,038 | +0,033 | +0,031 | +0,036 | +0,027 | +0,033 | +0,028 |
| CatBoost | +0,037 | +0,033 | +0,031 | +0,035 | +0,027 | +0,029 | +0,026 |

**Skaitymas:**
- **`g12`:**
  - didžiausią signalo dalį neša grupė „augimas“: be jos boosting Δ sumažėja nuo ~0,10 iki ~0,08, bet išlieka reikšmingas;
  - RF be „augimo“ (+0,077) po Holm nereikšmingas – todėl RF neatitinka C6;
  - parsimoninis 11 požymių rinkinys (AB-6) su boosting duoda +0,070…+0,072;
  - dydžiui neutralūs požymiai (AB-4) – +0,086…+0,094. Signalas nėra vien dydis.
- **`q12`:**
  - logit be grupės „kokybė“ prarandą pranašumą (+0,004);
  - boosting rezultatas nuo vienos grupės nepriklauso;
  - be F1 („atrankos rizikos“) požymių boosting išlaiko +0,026…+0,029, logit – −0,011.
- **Naujų V6 požymių nauda maža** (aprašomoji, netikrinta testu).
  - `fund_v5` prieš `fund_v6` HGB: `g12` – 0,838 prieš 0,842; `q12` – 0,915 prieš 0,923.
  - AB-1 „nauji V6“ Δ pokytis ≤ 0,002 (`g12`).

**fund_v5 variantai (E-A2 / E-B2):**

`hg_biz_g12_v1`:

| Algoritmas | fund_v6 AUC | fund_v5 AUC | fund_v5 ΔAUC prieš stipriausią [PI] | Holm |
|---|---|---|---|---|
| Logit | 0,793 | 0,790 | +0,052 [0,022; 0,076] | ✗ |
| HGB | 0,842 | 0,838 | +0,100 [0,079; 0,119] | ✓ |
| LightGBM | 0,839 | 0,837 | +0,099 [0,077; 0,119] | ✓ |

`qv_q12_v1`:

| Algoritmas | fund_v6 AUC | fund_v5 AUC | fund_v5 ΔAUC prieš stipriausią [PI] | Holm |
|---|---|---|---|---|
| Logit | 0,911 | 0,899 | +0,012 [0,007; 0,017] | ✓ |
| HGB | 0,923 | 0,915 | +0,028 [0,022; 0,033] | ✓ |
| LightGBM | 0,923 | 0,914 | +0,027 [0,022; 0,033] | ✓ |

## 9. Atrankos šališkumas: etikečių prieinamumo mechanizmas

Lentelėje – modelio balų AUC metų viduje, atskiriant mechanizmus (V6.5a apibrėžimai) visose tinkamose testo kohortų eilutėse:
- avail – etiketė yra;
- exit – išėjimas lange;
- acq – įsigijimas;
- data – trūksta duomenų.

AUC < 0,5 reiškia atvirkštinį ryšį.

**`hg_biz_g12_v1`:**

| Algoritmas | avail | exit | acq | data |
|---|---|---|---|---|
| Logit | 0,436 | 0,532 | 0,535 | 0,625 |
| RF | 0,435 | 0,525 | 0,508 | 0,650 |
| HGB | 0,449 | 0,528 | 0,519 | 0,600 |
| XGBoost | 0,444 | 0,532 | 0,522 | 0,607 |
| LightGBM | 0,447 | 0,531 | 0,521 | 0,599 |
| CatBoost | 0,429 | 0,539 | 0,528 | 0,634 |
| Stipriausias etalonas | 0,493 | 0,455 | 0,466 | 0,613 |

**`qv_q12_v1`:**

| Algoritmas | avail | exit | acq | data |
|---|---|---|---|---|
| Logit | 0,664 | 0,412 | 0,454 | 0,310 |
| RF | 0,642 | 0,419 | 0,456 | 0,337 |
| HGB | 0,644 | 0,418 | 0,455 | 0,334 |
| XGBoost | 0,648 | 0,417 | 0,454 | 0,330 |
| LightGBM | 0,646 | 0,416 | 0,452 | 0,332 |
| CatBoost | 0,646 | 0,417 | 0,455 | 0,332 |
| Stipriausias etalonas | 0,593 | 0,434 | 0,469 | 0,397 |

**Patvirtinti faktai:**
- **`g12`:**
  - įmonės su aukštesniu modelio balu **rečiau turi etiketę** (avail AUC 0,43–0,45);
  - jos dažniau neturi duomenų (data 0,60–0,65) arba išeina (exit 0,53);
  - etalono balas su prieinamumu beveik nesusijęs (0,49).
- **`q12`:**
  - įmonės su aukštesniu balu **dažniau turi etiketę** (avail 0,64–0,66);
  - duomenų trūksta daugiausia žemo balo įmonėms (data 0,31–0,34).
  - Vertinamoje imtyje per mažai silpnų įmonių, kurių rezultatas nežinomas.

**Pasekmė.** Standartiniai rezultatai aprašo tik turimų etikečių imtį. Kaip modelis veiktų įmonėms be etikečių (`g12` – 7,8 %, `q12` – 21,2 % tinkamų eilučių), **nežinoma**. Tai negali būti patikrinta be išbrauktų ir trūkstamų duomenų (D1).

## 10. IPW – papildoma jautrumo analizė (ne pagrindinis rezultatas)

**Metodas:**
- **Svoriai** = 1 / P(etiketė prieinama | PIT požymiai).
- **Prieinamumo modelis:** L2 logit, `fund_v6_logit`. Mokomas tik kohortose ≤ Y − 2, kurių būsena žinoma iki testo datos.
- Svoriai normalizuojami kiekvienais metais.
- **ESS** = (Σw)² / Σw².
- **Stipriausias etalonas** – tas pats kaip be svorių.

**`hg_biz_g12_v1`:**

| Apkarpymas | Svoriai p50 | p90 | p99 | maks. | ESS / n | HGB ΔAUC_w [PI] | HGB ΔPR-AUC_w [PI] | Logit ΔAUC_w [PI] |
|---|---|---|---|---|---|---|---|---|
| none | 0,964 | 1,028 | 1,308 | 185,086 | 10987 / 15213 (72 %) | +0,110 [0,086; 0,129] | +0,151 [0,104; 0,195] | +0,051 [0,023; 0,075] |
| p99 | 0,985 | 1,050 | 1,281 | 1,749 | 15147 / 15213 (100 %) | +0,103 [0,080; 0,122] | +0,136 [0,096; 0,170] | +0,054 [0,026; 0,079] |
| p95 | 0,991 | 1,056 | 1,104 | 1,117 | 15191 / 15213 (100 %) | +0,104 [0,080; 0,122] | +0,137 [0,097; 0,171] | +0,055 [0,027; 0,079] |
| cap20 | 0,971 | 1,035 | 1,321 | 18,771 | 13234 / 15213 (87 %) | +0,103 [0,080; 0,121] | +0,138 [0,100; 0,168] | +0,053 [0,025; 0,077] |
| cap10 | 0,974 | 1,037 | 1,323 | 9,428 | 14140 / 15213 (93 %) | +0,103 [0,079; 0,121] | +0,137 [0,098; 0,167] | +0,053 [0,026; 0,077] |

**`qv_q12_v1`:**

| Apkarpymas | Svoriai p50 | p90 | p99 | maks. | ESS / n | HGB ΔAUC_w [PI] | HGB ΔPR-AUC_w [PI] | Logit ΔAUC_w [PI] |
|---|---|---|---|---|---|---|---|---|
| none | 0,806 | 0,911 | 3,835 | 350,037 | 2879 / 13870 (21 %) | +0,033 [0,022; 0,047] | +0,056 [0,040; 0,076] | +0,024 [0,013; 0,040] |
| p99 | 0,877 | 0,986 | 3,868 | 4,863 | 10953 / 13870 (79 %) | +0,038 [0,028; 0,052] | +0,057 [0,040; 0,079] | +0,027 [0,017; 0,042] |
| p95 | 0,939 | 1,056 | 2,035 | 2,124 | 13246 / 13870 (96 %) | +0,037 [0,029; 0,048] | +0,052 [0,038; 0,069] | +0,025 [0,017; 0,037] |
| cap20 | 0,846 | 0,951 | 4,114 | 16,386 | 7894 / 13870 (57 %) | +0,036 [0,026; 0,050] | +0,056 [0,040; 0,077] | +0,025 [0,015; 0,040] |
| cap10 | 0,860 | 0,966 | 4,202 | 8,254 | 9567 / 13870 (69 %) | +0,037 [0,028; 0,052] | +0,057 [0,041; 0,079] | +0,027 [0,016; 0,042] |

**Skaitymas:**
- **`g12`:** su visais apkarpymais (clipping) HGB ΔAUC_w lieka +0,103…+0,110; logit – +0,051…+0,055.
- **`q12`:**
  - be apkarpymo ESS tik 21 % (maks. svoris 350) – įvertis nestabilus;
  - su apkarpymu HGB ΔAUC_w +0,036…+0,038.
- **Išvada nesikeičia.**
- **Apribojimas (privalomas).** IPW koreguoja tik dėl **stebimų** PIT požymių. Jei etiketės buvimas priklauso nuo paties nestebimo rezultato (pvz., įsigijimai, `acquired_unknown`, bankrotai prieš pateikiant ataskaitas), toks mechanizmas **neidentifikuojamas**, ir IPW jo neišsprendžia. IPW rezultatai pagrindinių rezultatų nekeičia.

## 11. Priėmimo kriterijų rezultatai (santrauka)

| Tikslas | Atitinka visus | Neatitinka | Išvada |
|---|---|---|---|
| `hg_biz_g12_v1` | HGB, XGBoost, LightGBM, CatBoost | RF (C6), Logit (C1, C2, C6) | Pranašumas parodytas kūrimo duomenyse (tiriamasis) |
| `qv_q12_v1` | – | RF, HGB, XGBoost, LightGBM, CatBoost (tik C2 – P@25 lubos); Logit (C2, C6) | **PREDICTIVE VALUE NOT PROVEN** |

- **INSUFFICIENT EVIDENCE žymų nėra:**
  - abu tikslai turi 7 tinkamus testo metus (reikia ≥ 4);
  - `acquired_unknown` ribos išvados nekeičia.
- **Holm:**
  - `g12` – atmesta 172 iš 196 hipotezių;
  - `q12` – 184 iš 196.
- **C7 (kalibracija) netaikomas.** Tikimybės nerodomos, tik rangai.

## 12. Patvirtinta ir hipotezės

**Patvirtinta (kūrimo duomenyse, su PI, po Holm; tiriamasis lygis):**
1. `hg_biz_g12_v1`: boosting modeliai rikiuoja geriau nei visi užregistruoti etalonai, įskaitant parsimoninį logit:
   - ΔAUC ≈ +0,10;
   - P@10 % +0,11…+0,12;
   - visais 7 metais;
   - be kainų ir su kainomis;
   - visuose pakankamuose pogrupiuose;
   - atskyrus įmones.
2. `qv_q12_v1`: boosting modeliai turi statistiškai reikšmingą, stabilų, bet mažą pranašumą prieš parsimoninį logit (ΔAUC ≈ +0,036). Iš anksto užregistruoto C2 jie neatitinka.
3. Abiejų tikslų etiketės trūksta ne atsitiktinai, ir trūkumas susijęs su modelio balu (9 skyrius).

**Hipotezės (netikrinta):**
1. Pranašumas išliktų perspektyviose kohortose arba H1 (neatidaryta).
2. Pranašumas galioja ir įmonėms be etikečių (reikia D1).
3. Naujų V6 požymių nauda reali – skirtumas mažas ir testu netikrintas.
4. `g12` pranašumo mažėjimas 2021 m. – režimo efektas, o ne laipsniškas blogėjimas. Tik 1 metai su AB-8b pakeitimu.

**Atviri klausimai savininkui (sprendimai – ne mano):**
1. **`qv_q12_v1` C2.** Protokolo top 25 reikalavimas negali būti įvykdytas, kai etalono P@25 > 0,97. Ar tai turi likti privaloma? Pagal taisykles keisti galima tik naujos versijos registracija ir nauju įrodymu. Šių rezultatų pakartotinai vertinti negalima.
2. **Operacionalizacijos.** Ar priimtinos operacionalizacijos, pažymėtos **[O]** registracijoje:
   - p reikšmė iš t testo per metus;
   - metų vidurkis kaip agregatas;
   - visos AB-1 grupės;
   - top 25 kaip privalomas.
3. **Toliau.** Ar ir kada pereiti prie V6.5c ar H1. Tam reikia atskiro patvirtinimo.

## 13. Testai ir SHA

**Testai.** `python -m pytest -q tests/` – **279 passed**:
- lokaliai;
- CI `pre` darbe – `out_v6/stage5b/pytest.txt`.

**Nauji testai (`tests/test_v6_stage5b.py`, 19):**
- tik du tikslai;
- tinkleliai = planas;
- Holm / BH;
- PI ir t testas;
- Precision@K;
- **deterministiškumas visiems 6 algoritmams** (tas pats eksperimentas du kartus → skirtumas < 1e-9);
- atsarginė konfigūracija;
- ablacijų grupės;
- embargo, derinimas be testo metų ir įmonių atskyrimas;
- etalonų ženklas tik iš mokymo;
- Piotroski;
- SHA;
- workflow nerašo prognozių;
- agregavimas sintetiniuose duomenyse be įmonių lygio išvesties.

Testų nesilpninta ir netrinta.

**SHA prieš ir po** (`out_v6/stage5b/sha_before.json` / `sha_after.json`, `all_match: true`):

| Artefaktas | SHA-256 | Prieš | Po |
|---|---|---|---|
| V6.2 požymių rinkinys | `b7ece3bd206ec3fb…c73c` (perskaičiuotas kanoniškai) | ✓ | ✓ |
| V6.3 tikslai | `c78e7e56d0c4…dedd` | ✓ | ✓ |
| V6.4 būsenos | `cd363aa6bf36…b8d9` | ✓ | ✓ |
| V6.2 lentelė | `133511da044e…efe9` | ✓ | ✓ |

**Aplinka (`env_v65b.json`):**
- Python 3.12.16;
- scikit-learn 1.9.1, XGBoost 3.4.1, LightGBM 4.7.0, CatBoost 1.2.10;
- sėkla 0, 4 gijos, Linux runner.

## 14. Git

| Commit | Turinys |
|---|---|
| `184a507` | Išankstinė registracija, eksperimentų kodas, testai, workflow, V6.5a formuluotės pataisa |
| `de69690` | CI rezultatai (suvestinės, SHA, pytest, žurnalas) |
| Paskutinis | Ši ataskaita ir handoff |

## 15. Savininko sprendimai (2026-12-10)

**V6.5b išvados:**
- **`hg_biz_g12_v1` – ACCEPTED.** Atitiko užregistruotus V6.5b kriterijus kūrimo imtyje, kurioje yra turimos etiketės. Tai **nėra** veikimo visoje rinkoje įrodymas.
- **`qv_q12_v1` – PREDICTIVE VALUE NOT PROVEN** pagal užregistruotus kriterijus.
  - P@25 reikalavimas šiam baigtam eksperimentui lieka privalomas; atgal nekeičiamas.
  - Kitokia metrika būsimam QV eksperimentui galima tik su nauja išankstine registracija prieš atveriant naują testo imtį.

**Statistinė metodika (variantas A).** Patikrinta pagal laiko žyma pažymėtą registraciją: `184a507`, 2026-12-10 08:01:19 UTC. Paleidimas 48500743738 sukurtas 08:01:27 UTC.
- Holm korekcijos įvestis lieka metinio t testo p reikšmės, kaip užregistruota.
- Bootstrap p – tik informacijai.
- Pagrindinis rodiklis – metų vidurkis.
- Visos požymių grupių ablacijos – privalomos.
- Bootstrap pagal kohortos metus – privalomas.
- Registracija atgal nekeičiama, priėmimas kita procedūra neperskaičiuojamas.
- **Neatitikimo pastaba.** Savininko pirminiame aprašyme t testo p buvo pavadintos „papildomomis“. Registracijoje jos yra Holm įvestis. Neatitikimas užfiksuotas ir išspręstas pasirinkus variantą A (registracija galioja tokia, kokia buvo).
- Informacijai: su 2 000 bootstrap kartų mažiausia empirinė p = 0,0005 > Holm slenkstis 0,05 / 196 = 0,000255. Todėl Holm korekcija su bootstrap p negalėtų atmesti nė vienos hipotezės (0 / 196). Tai procedūros skiriamosios gebos riba, ne naujas rezultatas.

**Apribojimas – statistinis trapumas:**
- Visa išvada remiasi **7 metiniais stebėjimais** (testo metai 2015–2021).
- t testas turi 6 laisvės laipsnius. Bootstrap pagal metus imama tik iš 7 blokų, todėl PI gali būti per siauri, ypač jei metų efektai koreliuoti (režimai).
- Kohortos 2012–2021 jau matytos V2–V5 etapuose; tai **tiriamasis** rezultatas.
- Rezultatas galioja **turimų etikečių imčiai** (`g12` – 92,2 %, `q12` – 78,8 % tinkamų eilučių), ne visai rinkai.
- **Jo negalima aiškinti kaip plataus patvirtinimo visoje rinkoje.**

**H1 (būsimai registracijai):**
- H1 turi **tik dvi kohortas – 2023 ir 2024**. Tai **ribota išorinė laiko validacija**, ne pilnas statistinis patvirtinimas pagal V6.4 kriterijus.
- Kur taikoma, išsaugoma V6.5b statistinė metodika.
- H1 rezultatai neatveriami, kol atskirai nepatvirtinta registracija ir pasirengimo patikra.

## 16. Papildomas APRAŠOMASIS rodiklis: bendras (eilutėmis pasvertas) out-of-fold AUC

**Leidimas ir šaltinis.** Savininko sprendimas 2, 2026-12-10. Kodas – `v6/pooled_v65b.py`, paleidimas 48529838287, rezultatai – `out_v6/stage5b/pooled_auc_v65b.json`.
- Skaičiuota **tik iš jau išsaugotų** V6.5b prognozių (paleidimas 48500743738, artefaktai `v65b-pred-*`).
- Modeliai nemokyti, V6.5b nepaleistas iš naujo.
- H1 duomenys nenaudoti (kodas tikrina, kad kohortos – tik 2012–2021).

**Prognozės nepakeistos:**
- 12 failų SHA-256 ir eilučių skaičiai užfiksuoti JSON;
- testas tikrina, kad failai po skaičiavimo baitas į baitą tie patys.

**Atkuriamumo kontrolė.** Iš tų pačių prognozių perskaičiuotas metų vidurkio AUC **tiksliai sutampa** su `results_v65b.json` visiems 6 algoritmams ir 6 taisyklių etalonams (leistinas nuokrypis ≤ 1e-4). Kitaip kodas būtų sustojęs.

**Šis rodiklis yra tik aprašomasis.** Jis nekeičia jokio priėmimo sprendimo. Pagrindinis rodiklis lieka metų vidurkis.

**`hg_biz_g12_v1`:**

| Balas | Metų vidurkio AUC (pagrindinis) | Bendras AUC (aprašomasis) | Skirtumas | Bendras AUC iš metų procentilių | Bendras PR-AUC |
|---|---|---|---|---|---|
| Logit | 0,793 | 0,781 | −0,012 | 0,768 | 0,504 |
| RF | 0,838 | 0,833 | −0,004 | 0,815 | 0,573 |
| HGB | 0,842 | 0,833 | −0,009 | 0,818 | 0,573 |
| XGBoost | 0,843 | 0,835 | −0,007 | 0,820 | 0,574 |
| LightGBM | 0,839 | 0,832 | −0,007 | 0,815 | 0,566 |
| CatBoost | 0,838 | 0,829 | −0,009 | 0,816 | 0,570 |
| last_growth (etalonas) | 0,628 | 0,616 | −0,012 | 0,613 | 0,335 |
| accel (etalonas) | 0,575 | 0,580 | +0,005 | 0,592 | 0,253 |
| dydis (etalonas) | 0,581 | 0,576 | −0,005 | 0,575 | 0,248 |

n = 15213, teigiamų 3078. Teigiamų dalis pagal metus: 2015 – 12,5 %, 2016 – 17,3 %, 2017 – 19,0 %, 2018 – 14,7 %, 2019 – 12,6 %, 2020 – 30,0 %, 2021 – 33,2 %.

**`qv_q12_v1`:**

| Balas | Metų vidurkio AUC (pagrindinis) | Bendras AUC (aprašomasis) | Skirtumas | Bendras AUC iš metų procentilių | Bendras PR-AUC |
|---|---|---|---|---|---|
| Logit | 0,911 | 0,909 | −0,002 | 0,906 | 0,907 |
| RF | 0,921 | 0,917 | −0,003 | 0,916 | 0,916 |
| HGB | 0,923 | 0,921 | −0,002 | 0,918 | 0,924 |
| XGBoost | 0,923 | 0,921 | −0,002 | 0,919 | 0,920 |
| LightGBM | 0,923 | 0,921 | −0,002 | 0,918 | 0,923 |
| CatBoost | 0,923 | 0,920 | −0,002 | 0,918 | 0,920 |
| kokybės taisyklė (etalonas) | 0,842 | 0,839 | −0,003 | 0,838 | 0,829 |
| FCF maržos taisyklė (etalonas) | 0,811 | 0,811 | ≈ 0 | 0,808 | 0,744 |
| Piotroski aprox. (etalonas) | 0,797 | 0,798 | +0,001 | 0,795 | 0,771 |

n = 13870, teigiamų 7345. Teigiamų dalis pagal metus: 2015 – 56,8 %, 2016 – 57,2 %, 2017 – 57,7 %, 2018 – 55,2 %, 2019 – 49,7 %, 2020 – 53,0 %, 2021 – 42,8 %.

**Ko nepateikta:** parsimoninio logit (stipriausio etalono) bendras AUC. Jo balai nebuvo išsaugoti, o jiems gauti reikėtų iš naujo mokyti modelį (draudžiama). Bendras skirtumas prieš stipriausią etaloną todėl **neskaičiuotas**.

**Kaip metų balų pasiskirstymas veikia bendrą AUC:**
- **Skirtingi modeliai.** Kiekvieniems testo metams naudojamas atskirai apmokytas modelis, todėl balų skalė tarp metų skiriasi. Bendras AUC lygina ir skirtingų metų įmones tarpusavyje – tai ne tas pats klausimas kaip rikiavimas vienoje kohortoje.
- **Skirtingas teigiamų dažnis.** `g12`: 12,5–19,0 % 2015–2019 m., o 2020–2021 m. – 30,0–33,2 %. Jei balai nepakankamai „pakyla“ dažnesnių teigiamų metais, bendras AUC būna mažesnis už metų vidurkį.
- **Stebėta:** visų `g12` modelių bendras AUC 0,004–0,012 mažesnis už metų vidurkį; `q12` – 0,002–0,003 mažesnis.
- **Bendras AUC iš metų procentilių** (kiekvieni metai paversti procentiliais) pašalina skalės skirtumus, bet ir metų lygio informaciją, todėl yra dar mažesnis (`g12` HGB 0,818). Vadinasi, neapdoroti balai dalį metų lygio skirtumų atspindi, bet ne visus.
- **Bendras PR-AUC** priklauso nuo bendro teigiamų dažnio, todėl tiesiogiai nelyginamas su metų vidurkio PR-AUC.
- **Išvada (aprašomoji).** Modelių ir taisyklių etalonų santykis bendrame AUC toks pat kaip metų vidurkyje:
  - `g12`: boosting 0,829–0,835, `last_growth` 0,616;
  - `q12`: boosting 0,920–0,921, kokybės taisyklė 0,839.

**Eksperimentų žurnalas:** +2 įrašai (`pooled_auc_descriptive`), iš viso 312; ankstesni 310 nepakeisti. SHA prieš ir po sutampa (`sha_pooled_before.json`, `sha_pooled_after.json`). Testai – 281 passed (`pytest_pooled.txt`).

**STOP.** V6.5c ir kiti etapai nepradėti. Laukiu savininko peržiūros.
