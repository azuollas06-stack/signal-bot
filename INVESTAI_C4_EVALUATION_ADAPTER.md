# INVESTAI C4 – vertinimo adapteris (G1a)

- **Data:** 2026-12-11.
- **Šaka:** `investai-c4-impl`.
- **Kodas:** `v7_pit_clean/evaluate.py` (`c4_eval_v1`). **Testai:** `tests/test_c4_evaluate.py`.
- **Leidimas:** „G1a Evaluation Adapter Implementation“ (2026-12-11 14:54) – savininkas patvirtino U1–U13.
- **Ko nedaryta:** rinkinio, mokymo, prognozių, S9, H1, eksperimento nėra. **Registracija – JUODRAŠTIS, NEUŽŠALDYTA.**

## 1. Principas

Užšaldytas V6.5b vertinimas (`v6/experiments_v65b.aggregate_target`, SHA `4aa1c7e6…c8d8`) **nekeičiamas**. Adapteris paima jo rezultatą ir:
1. suderina apskaičiuotas Holm hipotezes su **iš anksto užregistruotu inventoriumi** ir koreguoja su m = max(m_C4, 196);
2. perskaičiuoja C1 ir C6 (jie priklauso nuo Holm);
3. pritaiko C2 pagal S8 (U1);
4. perskaičiuoja išvadą tikslui.

**C3, C4, C5, F ir C7 – nekeičiami** (testas tikrina, kad sutampa su V6.5b reikšmėmis).

## 2. C2 (S8, U1)

| Tikslas | Privaloma | Informacinė |
|---|---|---|
| A `hg_biz_g12_v1` | P@top 10 % **ir** P@top 25 ≥ stipriausias etalonas (pagal tą K) + 3 p. p. (V6.5b, nepakeista) | – |
| B `qv_q12_v1` | P@top 10 % ≥ stipriausias + 3 p. p. | P@top 25 (rodoma, **nelemia**) |

**Taisyklės:**
- **Stipriausias etalonas** – parenkamas kiekvienam K atskirai, didžiausias testo metų vidurkis (V6.5b, U8). Adapteris naudoja V6.5b apskaičiuotą reikšmę.
- **Trūksta reikšmės** (modelio arba etalono) → privalomas K nepavyksta; informacinis – nelemia.
- **Riba „≥ 3 p. p.“** tikrinama su 1e-9 tolerancija. V6.5b išraiška `a >= b + 0.03` slankiojo kablelio aritmetikoje tikslios ribos atveju (pvz., 0,43 ir 0,40) gali duoti „ne“. Registruotas tekstas yra „≥“, todėl tai **ne susilpninimas**, o tikslus registruotos ribos įgyvendinimas (deklaruojamas nukrypimas nuo V6.5b kodo).
- **P@K skaičiavimas** – užšaldyta V6.5b `metrics()`:
  - k₁₀ = ⌈0,10·n⌉;
  - P@25 – 25 aukščiausių balų (jei n < 25 – visos eilutės);
  - lygybės skaidomos deterministiškai pagal eilutės tvarką.

## 3. Holm šeima (U2, U12)

**Inventorius sudaromas pagal registraciją, prieš vykdymą** (`inventory()`). Pagrindas – tos pačios taisyklės kaip `run_job`:

| Dalis | Taisyklė |
|---|---|
| Pagrindinis | 6 algoritmai × `main` × 5 etalonai (tikslo šeimos + atsitiktinis) × {AUC, PR-AUC} = 60 |
| `fund_v5` | E2 algoritmai (HGB, LightGBM, logit) × 5 × 2 = 30 |
| Ablacijos | Kiekvienam algoritmui – kiekviena **aktyvi** registruota ablacija (AB-1 grupės ir „nauji V6“, AB-3, AB-4, AB-5, AB-6, AB-8, AB-8b, F1) prieš stipriausią etaloną pagal AUC |
| Neįtraukiama | **No-op:** požymiai ir parinktys = `main`; `drop_train_years`, kurių nė vieneri metai niekada nepatenka į mokymą (≤ Y − E) – AB-8 su E = 2. **Netaikoma:** AB-2 (U12 – Yahoo rinkos požymiai C4 draudžiami). Įmonių atskyrimas (`cd`) – tiriamasis, ne šeimoje |
| **m** | **max(inventoriaus dydis, 196)** |

**Kad hipotezė nedingtų tyliai (`holm_apply`):**
- **neregistruota** apskaičiuota hipotezė (pvz., AB-2 su rinkos požymiais) → klaida, vertinimas sustoja;
- **dubliuota** hipotezė → klaida;
- ablacija prieš **ne stipriausią** etaloną → klaida;
- **registruota, bet neapskaičiuota** (nepavyko, per mažai metų) → `not_evaluable`: įskaičiuojama į m, niekada neatmetama, pranešama.

**Korekcija:**
- Holm su šeimos dydžiu m: i-ajai mažiausiai p daugiklis (m − i). Tai matematiškai lygu Holm, kai šeimą papildo p = 1 hipotezės, kurios niekada neatmetamos (testas).
- **Nė viena p reikšmė neišgalvojama.**
- **BH** (q = 0,10) – su tuo pačiu m, tik informacija.

**Patikrinimas su V6.5b:**
- V6.5b sąlygomis (rinkos požymiai yra, V6.2 aprėptis) inventorius sutampa su V6.5b apskaičiuota šeima: **196 hipotezės, identiški ID** abiem tikslams;
- `holm_m(p, 196)` atkuria V6.5b `p_holm` tiksliai.

**Pastebėjimas (V6.5b):**
- 6 AB-8 hipotezės V6.5b šeimoje neatsirado, nes vykdant visi metai buvo no-op. V6.5b registracija tai deklaravo („su E = 2 tai no-op“), bet kodas jų neužrašė.
- C4 inventorius šias hipotezes įrašo kaip `noop` su priežastimi.

## 4. AB-5 aprėptis (U5)

**Apibrėžimas:**
- `v6.profile.coverage` (V6.2 funkcija): ne NaN dalis **visose** 26 073 kūrimo eilutėse, 4 ženklai.
- Šaltinis – C4 rinkinys, `pit_clean_v3` pagrindinė semantika.
- Etiketės ir modelio rezultatai **nenaudojami** (testas).

**Taisyklė (užšaldyta V6.5b):** aprėptis ≥ 0,40 – įtraukiama; < 0,40 arba nėra – pašalinama.

**Įgyvendinimas:**
- `c4_meta()` pakeičia tik `coverage_dev` (V6.2 reikšmė išsaugoma `coverage_dev_v62`);
- `train.load_c4` tai daro automatiškai iš rinkinio;
- S9 `original` režimas lieka su užšaldyta V6.2 aprėptimi (turi atkurti V6.5b).

**Oficialus AB-5 sąrašas** apskaičiuojamas iš **archyvuoto** C4 rinkinio (G3) prieš mokymą. **Preliminari ataskaita** (gyva PIT patikra) – `INVESTAI_C4_AB5_COVERAGE_REPORT.md`.

## 5. U4 – jautrumo žyma

`sensitivity_flag(ΔAUC_pagrindinis, {analizė: ΔAUC})` → „sensitive“, jei bent vienoje jautrumo analizėje pasikeičia ženklas (−, 0, +). Išvada nekeičiama (tiriamoji).

## 6. U1–U13 atsekamumas

| U | Sprendimas | Įgyvendinimas |
|---|---|---|
| U1 | S8 tik B; A – P@10 ir P@25 | `C2_BINDING`, `c2_eval`; testai |
| U2 | m = max(m_C4, 196); jokių praleistų hipotezių | `inventory`, `holm_m`, `holm_apply`; testai |
| U3 | `pit_clean_v3` | `B.FEATURE_VERSION`; `c4_eval.feature_version`; testas |
| U4 | Jautrumas tiriamasis; ženklo pokytis → „sensitive“ | `sensitivity_flag`; testas |
| U5 | AB-5 aprėptis iš C4 rinkinio prieš mokymą | `coverage`, `c4_meta`, `ab5_report`, `train.load_c4`; testai |
| U6 | S9 iki 2027-03-10 arba pakartotinis išsaugojimas iki 2027-03-01 | Registracija (11 sk.), G5 |
| U7 | S8 motyvacija – V6.5b rezultatai | Registracija (8 sk.) |
| U8 | Stipriausio etalono procedūra – V6.5b | Adapteris naudoja V6.5b `strongest_baseline`; ablacijų etalonas tikrinamas |
| U9 | Kalibracija – atskira registracija | Registracija (8.1 sk.); C7 nekeičiamas |
| U10 | Archyvas ir `RCLONE_CONF` – savininko | G2 |
| U11 | Modeliai – tas pats privatus Drive | Registracija (12 sk.) |
| U12 | AB-2 netaikoma | `NOT_APPLICABLE`; testas (AB-2 apskaičiuotas → klaida) |
| U13 | Adapteris prieš užšaldymą | Šis dokumentas |

## 7. Rezultatai (preliminarūs, gyva PIT patikra 48788793974)

| | A `hg_biz_g12_v1` | B `qv_q12_v1` |
|---|---|---|
| Registruotų hipotezių (m_C4) | **191** | **191** |
| Taikomas m | **196** (= max(191, 196)) | **196** |
| Sudėtis | 60 (`main`) + 30 (`fund_v5`) + 101 (ablacijos) | Tas pats |
| Neįtraukti | AB-2 × 6 (netaikoma), AB-8 × 6 (no-op), AB-1 „dydis“ × 1 (logit, no-op) | Tas pats |
| AB-5 (aprėptis < 40 %) | medžiai – 20 iš 115 pašalinami; logit – 5 iš 72 | Tas pats |

- **Palyginti su V6.5b (196):** −6 (AB-2 netaikoma), +1 (logit AB-5 tampa aktyvus, nes S2-B požymių aprėptis < 40 %).
- **Logit rinkinyje pašalinami:** `netdebt_ebitda`, `roic`, `eq_issue_assets`, `debt_equity`, `no_debt`.

**Dokumentai:**
- AB-5 – `INVESTAI_C4_AB5_COVERAGE_REPORT.md`, `out_c4/ab5_coverage_report.json`;
- inventorius – `INVESTAI_C4_HOLM_INVENTORY.md`, `out_c4/holm_inventory.json`.

Abu – **preliminarūs**: galutiniai perskaičiuojami ta pačia funkcija iš archyvuoto rinkinio (G3) prieš mokymą.

## 8. Testai ir atkuriamumas

| Patikra | Rezultatas |
|---|---|
| `tests/test_c4_evaluate.py` | **37 passed** |
| Visas rinkinys | **609 passed**, 0 nepavykusių (lokaliai; CI – `out_c4/pytest.txt`) |
| Inventorius V6.5b sąlygomis = V6.5b apskaičiuota šeima | ✅ 196 / 196, identiški ID (abu tikslai) |
| `holm_m(p, 196)` = V6.5b `p_holm` | ✅ tiksliai (|Δ| ≤ 1e-12) |
| Holm su m = papildymas p = 1 | ✅ tiksliai |
| AB-2 apskaičiuotas (su rinkos požymiais) → adapteris sustoja | ✅ |
| Deterministinė išvestis (AB-5 ataskaita, inventorius – du kartus baitas į baitą) | ✅ |
| Gyva PIT patikra su aprėpties skaičiavimu (48788793974) | ✅ `pit_double_verification_pass` = TRUE |
| Užšaldyti SHA (`v6.h1_e3 sha`) | ✅ OK; `v6/experiments_v65b.py` `4aa1c7e6…` nekeistas; registras `252d1053…` nekeistas |

**Testų sąrašas (pagal užduoties 6 sk.):**
- A ir B C2 skirtumai;
- P@10 ir P@25 reikšmės ir ribos (n = 5, n = 95);
- lygybės;
- stipriausias etalonas (C2 detalė; ablacijų etalono patikra);
- 3 p. p. riba (įskaitant tikslią ribą);
- trūkstamos reikšmės;
- inventoriaus pilnumas ir atkūrimas;
- Holm teisingumas;
- m < 196 / = 196 / > 196;
- dubliuotos ir neregistruotos hipotezės;
- AB-5 aprėptis ir ribos (0,40; 0,39996 → 0,4; 0,3999; nėra);
- nepriklausomumas nuo etikečių;
- determinizmas;
- `pit_clean_v3`;
- U4;
- pilna integracija su V6.5b `aggregate()` (sintetiniai duomenys).

**Failų SHA-256** (pirmi 16 simbolių):

| Failas | SHA-256 |
|---|---|
| `v7_pit_clean/evaluate.py` | `9ee6f53648a72ed8` |
| `v7_pit_clean/train.py` | `bf752cba707a4ebc` |
| `v7_pit_clean/verify.py` | `575220a82e4cafba` |
| `out_c4/holm_inventory.json` | `50a26003d3728e3b` |
| `out_c4/ab5_coverage_report.json` | `8d2ebfee42bc60dd` |
| `out_c4/c4_feature_coverage.json` | `c3bdaaa1e47e68d1` |
