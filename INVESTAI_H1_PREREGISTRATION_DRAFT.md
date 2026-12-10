# INVESTAI H1 – išankstinė registracija: E1 KANDIDATAS (JUODRAŠTIS; NEPATVIRTINTA, nevykdoma)

- **Data:** 2026-12-10. Versija 2 – su savininko sprendimais S1–S6 ir S3 pataisa.
- **Statusas: E1 KANDIDATAS – laukia savininko galutinio patvirtinimo.**
  - Šis failas nėra E1 commit'as.
  - E1 = atskiras commit'as po savininko patvirtinimo, **prieš** bet kokį H1 duomenų materializavimą.
  - Iki tol niekas nevykdoma: nėra E2 mokymo, E3 materializavimo ar E4 atvėrimo.
- **Susiję dokumentai:**
  - pasirengimo auditas – `INVESTAI_H1_VALIDATION_READINESS.md`;
  - statistikos auditas – `out_v6/h1_readiness/h1_stats_audit.json`;
  - statistikos kodas – `v6/h1_stats.py`.

## 0. Pakeitimai nuo 1 versijos

1. **Įrašyti savininko sprendimai S1–S6** (žr. 15 skyrių).
2. **S3 pataisa – p reikšmės.**
   - 1 versijos formulė p = (1 + #{Δ*_b ≤ 0}) / (B + 1) **atsisakyta**. Tai necentruoto bootstrap pasiskirstymo uodega, t. y. procentilių intervalo inversija. Ji validi tik esant pivotiškumo arba simetrijos prielaidai, ir automatiškai validžia nelaikoma.
   - Nauja metodika – 9 skyrius.
3. **Holm šeimos dydžio klaida ištaisyta.** 1 versijoje parašyta „16 + 22 = 38“, bet pirminis modelis × 2 etalonai × 2 metrikos × 2 kohortos = **8**, ne 16. Teisinga šeima – **8 + 22 = 30 hipotezių**. Jos išvardytos 9.3 skyriuje ir patikrintos kodu bei testu.
4. **S4 pasekmė.** Kainų pogrupis ir „pranašumas tik su kainomis“ patikra pašalinti.
5. **Sprendimo taisyklės įgyvendintos kode.** `v6/h1_stats.py::decide` padengtas testais; kodo SHA bus užfiksuotas E1 commit'e.

## 1. Paskirtis ir klasifikacija

- **H1 apima tik dvi kohortas:** 2023-12-31 ir 2024-12-31.
- **Tai RIBOTA IŠORINĖ LAIKO VALIDACIJA, ne pilnas statistinis patvirtinimas.**
  - Du metai **neatitinka** V6.4 reikalavimo turėti ≥ 4 tinkamus testo metus.
  - Joks H1 rezultatas nebus vadinamas pilnu patvirtinimu pagal V6.4 kriterijus.
- **H1 negali įrodyti modelio veikimo visoje rinkoje**, kol neišspręsti etikečių trūkumas ir atrankos šališkumas (D1 neišspręstas; `acquired_unknown`).
- Rezultatai galios tik **turimų (`complete`) etikečių imčiai**.
- **Verslo augimas ≠ akcijų grąža.** `hg_biz_g12_v1` – **įmonės pajamų augimas ≥ 25 % per 12 mėn.**
  - H1 neskaičiuoja ir neteigia nieko apie akcijų grąžą, portfelius, reitingus ar signalus.
  - Kainų tikslai į H1 neįtraukti ir lieka užantspauduoti.

## 2. Apimtis

- **Tikslas:** tik `hg_biz_g12_v1`.
- **S1:** `qv_q12_v1` į H1 **neįtraukiamas**; jo H1 etiketės lieka užantspauduotos.
- **36 / 60 mėn. tikslai** nesubrendę – neįtraukiami.
- **Kohorta 2022** (buvęs V2 holdout) nenaudojama nei mokymui, nei testui.

## 3. Užšaldyti artefaktai (SHA-256)

| Artefaktas | SHA-256 |
|---|---|
| Požymių rinkinys (kanoninis ID) | `b7ece3bd206ec3fbadf46411f97cd7a399b7108da371327f28af9e6c6a9bc73c` |
| `out_v6/stage2/feature_set_v6.json` (failo baitai) | `885181319961a98d820d743bebdbc6d06e5deb6fd737582edc9e250df7cc5fe3` |
| `out_v6/stage2/feature_registry_v6.json` | `e4cdae4054e3898a3a6e447362cfe91b54373eabb0f88304a84f73a246320438` |
| V6.3 tikslai (kūrimo) | `c78e7e56d0c4d25e977b794cc6bf7d267916a79dc8e802d6c77d7684954ddedd` |
| V6.4 būsenos | `cd363aa6bf365abf15ce5925bb73f63e7d0cfc9b76862694751fc25ab227b8d9` |
| V6.2 lentelė `v62-panel` | `133511da044e7b8262fbb846337d692eedabc54b75d6860972078f18eb6eefe9` |
| `v6/targets_v6.py` (tikslų apibrėžimas) | `4bdfe764808ff47018a54416d23e8d950a2e3b351174c723de933fb6c100329e` |
| `v6/features_v6.py` | `9701cf22dbe886e3caf4edb133620c561ac05e25f01f6e4e4d9418ae2caece9b` |
| `v6/formulas.py` | `330e96a6758e2de9def6318adc5b67571e468a333e97c26a051bcd5a9967e300` |
| `v6/embargo_v64.json` | `a6f7b573852563e698d02da0edf1bf1c5877e07b6d1462afb2aae6c1c9c24a00` |
| `v6/experiments_v65b.py` (V6.5b, commit `184a507`) | `4aa1c7e6eb372b0e8af6c4ccde7c21861697b801ecb4bf2ac150e448aa4bc8d8` |
| `INVESTAI_V65B_PREREGISTRATION.md` | `06b7698b022b71fcc276a339f64876466787d0f44765202c9048636e6c09ef61` |
| `out_v6/stage5b/results_v65b.json` | `7826c1298386ce52cd7933fb94735c1de4c94f1666c38f9042180d44a52771e7` |
| `v6/h1_stats.py` (šio kandidato versija; galutinis – E1 commit'e) | `e8e86b298f19c9ff3caf8de5124eb6eaa1c584dcd5cc02ee8fa35ea8ab340f77` |
| `v6/h1_guard.py` | `9dcd4508ec10a7ba79dd5934550edfaa5a0dfe65e86efa6ad4b89ec93c603c81` |

## 4. Užšaldyta modelio specifikacija

**Algoritmai (S6):**
- **pirminis – XGBoost**;
- **antriniai, tik aprašomieji** – HGB, LightGBM, CatBoost.

**Mokymo parametrai:** tinkleliai, ankstyvas sustabdymas (2 000 / 100, logloss), sėkla 0, 4 gijos ir bibliotekų versijos – kaip V6.5b. Požymiai – `fund_v6_tree` (115), be pakeitimų. Visiškai tušti mokymo stulpeliai praleidžiami (kaip V6.5b).

**Mokymo procedūra (S2, variantas A).** Vienas modelis kiekvienam algoritmui, naudojamas abiem kohortoms:
- mokymas – visos `complete` kohortos ≤ 2021;
- vidinė validacija – kohorta 2021, vidinis mokymas ≤ 2019 (V6.5b procedūra, kai Y = 2023);
- konfigūracija parenkama pagal vidinės validacijos AUC;
- galutinis modelis permokomas ≤ 2021 su rastu iteracijų skaičiumi;
- 2024 kohortai tarpas 3 m. (konservatyvus nuokrypis nuo „≤ Y − 2“).

**AB-1 ablacijų modeliai (C6):**
- 11 XGBoost modelių, kiekviename pašalinta viena grupė (kiek požymių pašalinama):

  | Grupė | Pašalinama požymių |
  |---|---|
  | augimas | 19 |
  | kokybė | 25 |
  | sveikata | 14 |
  | praskiedimas | 3 |
  | koncentracija | 5 |
  | 8-K | 28 |
  | ketvirtiniai | 16 |
  | sąveika | 3 |
  | dydis | 1 |
  | istorija | 1 |
  | nauji V6 | 25 |

- Pirminio modelio konfigūracija ir iteracijų skaičius be naujo derinimo (kaip V6.5b).
- Visi 11 rinkinių skirtingi ir nė vienas nėra no-op (testas).

**Etalonas – parsimoninis logit** (7 požymiai): C = 0,1, L2, apmokomas ≤ 2021.

**Užšaldymas (E2).** Visi modeliai įrašomi su SHA-256, konfigūracijomis ir požymių sąrašais **prieš** E3. Po to jie nebekeičiami.

## 5. H1 duomenų materializavimas (E3) – PIT ir dviejų žingsnių atvėrimas

1. **Požymiai.** Naujas paleidimo failas (nauja versija) kviečia tas pačias V6.2 funkcijas tik su kohortomis 2023-12-31 ir 2024-12-31.
   - **Atkuriamumo vartai:** perskaičiuota 2021 kohorta = užšaldyta V6.2 lentelė (|Δ| ≤ 1e-9, NaN pozicijos identiškos).
   - **PIT patikros** kaip V6.2.
2. **Būsenos ir etiketės** skaičiuojamos užšaldytu `targets_v6.py`.
   - **Etikečių reikšmės** saugomos tik užantspauduotoje vietoje (`out_v6/h1/sealed/`, trumpalaikis artefaktas, ne repo); nespausdinamos.
   - **Viešinama tik:** SHA, eilučių ir būsenų skaičiai, prieinamumas pagal dydį, sektorių ir išėjimo tipą, S5 slenksčių TAIP / NE.
   - **Teigiamų skaičius iki E4 neviešinamas.**
3. **Struktūros vartai:**
   - `cik` unikalus kiekvienoje kohortoje (1 eilutė įmonei);
   - požymių poslinkio ataskaita (PSI, aprėptis).
4. **E4 – tik po atskiro savininko patvirtinimo.**

## 6. Etikečių trūkumas ir išimtys

- **Pagrindinis vertinimas** – tik `complete` etiketės.
- **`acquired_unknown` = 0 ir = 1 ribos** (C5).
- **Kitos būsenos** – kaip V6.3 / V6.4. Trūkstama ≠ 0.
- **Prieinamumo mechanizmas** ir **IPW** – tik papildomai, kaip V6.5b.
- **S4:** Yahoo kainų pogrupis **neleidžiamas** – praleidžiamas.

## 7. Etalonai

| Etalonas | Pastaba |
|---|---|
| `last_growth` | Pirminis |
| `accel` | – |
| Dydis (`log_public_float`) | – |
| Parsimoninis logit | – |
| Atsitiktinis | Analitinis |

- **Ženklai** – iš mokymo (≤ 2021).
- **Stipriausias etalonas – parsimoninis logit, fiksuotas iš kūrimo duomenų.** H1 jis iš naujo neparenkamas.
- Hipotezėse naudojami tik **parsimoninis logit** ir **`last_growth`**. Kiti – aprašomieji.

## 8. Metrikos (kiekvienai kohortai atskirai)

- **Pagrindinės:** n, teigiamų skaičius, dažnis, AUC, PR-AUC (vidutinis tikslumas, kaip sklearn), Precision@top 10 % (⌈0,1·n⌉), Precision@top 25.
- **Lygybės** skaidomos deterministiškai pagal eilučių tvarką (`experiments_v65b.metrics`).
- **Aprašomieji rodikliai:** abiejų kohortų bendras AUC, dviejų metų vidurkis, antriniai algoritmai, kiti etalonai.

## 9. Neapibrėžtis ir daugkartiniai testai (S3, pataisyta)

### 9.1 Imties vienetas ir porinis bootstrap
- **Vienetas – įmonė (CIK).** Kiekvienoje kohortoje įmonės imamos su grąžinimu (n_įmonių kartų).
  - Visos tos įmonės eilutės imamos kartu.
  - Modelio, ablacijų ir visų etalonų balai lieka toje pačioje eilutėje (poros išsaugomos).
  - Visiems balams ir hipotezėms naudojami **tie patys** pakartojimai.
- **Parametrai:** B = 10 000; PCG64 sėkla – 20231231 (2023) ir 20241231 (2024); deterministinis.
- **Išsigimę pakartojimai.** Pakartojimai be vienos klasės praleidžiami ir skaičiuojami. Jei jų > 1 %, tai INSUFFICIENT EVIDENCE (techninė).
- **95 % PI** – procentilių (2,5 %, 97,5 %, numpy „linear“).

### 9.2 p reikšmės (vienpusės, H0: Δ ≤ 0)
- **ΔAUC – porinis DeLong testas** (DeLong ir kt. 1988; Sun ir Xu 2014 algoritmas, vidutiniai rangai lygybėms):
  - z = Δ̂ / SE_DeLong, p = 1 − Φ(z).
  - Tai standartinis porinis testas koreliuotoms AUC tame pačiame vienetų rinkinyje. Kadangi kiekvienoje kohortoje įmonė = 1 eilutė, DeLong vienetas sutampa su bootstrap vienetu.
- **ΔPR-AUC – centruotas Wald testas su porinio įmonių bootstrap standartine paklaida:**
  - z = Δ̂ / SE*, kur SE* – Δ*_b standartinis nuokrypis; p = 1 − Φ(z).
  - Testas centruotas pagal H0 (statistika lyginama su 0 per paklaidą), ne necentruoto pasiskirstymo uodega.
  - Standartinio analitinio PR-AUC porinio testo nėra. Asimptotinis vidutinio tikslumo normalumas – žinomas rezultatas; patikrinta simuliacijomis.
- **Necentruota bootstrap uodega** (#{Δ* ≤ 0}) **nenaudojama** – tik informacijai audito ataskaitoje.
- **Validumo patikra (`h1_stats_audit.json`; sintetiniai duomenys, n = 800, 400 simuliacijų, B = 400):**

  | H0 scenarijus | I rūšies klaida (α = 0,05) |
  |---|---|
  | Normalus triukšmas | 0,050–0,060 |
  | Sunkios uodegos (t3) | 0,050–0,060 |
  | Mažas dažnis (8 %) | 0,050–0,060 |

  - Monte Carlo SE – 0,011.
  - DeLong SE / bootstrap SE ≈ 1,00.
  - Galia, kai ΔAUC ≈ +0,05: 0,90–0,93.
  - DeLong = tiesioginis skaičiavimas (skirtumas 1e-16).
- **Prielaida (apribojimas).** Įmonės kohortoje laikomos nepriklausomomis. Bendri skerspjūvio šokai (sektorius, makro) gali sumažinti tikrąją paklaidą. Nei DeLong, nei įmonių bootstrap to nepataiso, o metų ar režimų neapibrėžties su 2 kohortomis įvertinti neįmanoma.
- **Kas nenaudojama.** Metinis t testas (df = 1) ir blokinis bootstrap pagal metus kaip įrodymas nenaudojami. Tai būtinas nuokrypis nuo V6.5b.

### 9.3 Holm šeima (α = 0,05; m = 30; tiksliai, be dublikatų – `h1_stats.family()`)

Kiekvienai kohortai c ∈ {2023-12-31, 2024-12-31}:

| # | ID | Testas |
|---|---|---|
| 1 | `C1\|c\|xgb\|pars_logit\|auc` | DeLong |
| 2 | `C1\|c\|xgb\|pars_logit\|prauc` | Bootstrap Wald |
| 3 | `C1\|c\|xgb\|last_growth\|auc` | DeLong |
| 4 | `C1\|c\|xgb\|last_growth\|prauc` | Bootstrap Wald |
| 5–15 | `C6\|c\|xgb_ab1_<grupė>\|pars_logit\|auc` – 11 grupių | DeLong |

- **Grupės:** augimas, kokybė, sveikata, praskiedimas, koncentracija, 8-K, ketvirtiniai, sąveika, dydis, istorija, new_v6.
- **Iš viso:** 2 × 15 = **30**. Holm korekcija taikoma visoms 30 kartu.
- **Hipotezė „atmesta“**, jei Holm pakoreguota p ≤ 0,05 **ir** porinio bootstrap 95 % PI apatinė riba > 0.

## 10. Sprendimo taisyklės (`h1_stats.decide`, testuota)

**INSUFFICIENT EVIDENCE**, jei tenkinama bent viena sąlyga:
1. Kurioje nors kohortoje < 30 teigiamų arba < 30 neigiamų `complete` etikečių (S5).
2. Prieinamumas < 70 % (`complete` / tinkamos eilutės) (S5).
3. Nepraėjo vartai: atkuriamumas, PIT, modelių užšaldymas prieš materializavimą, `cik` unikalumas, bootstrap (išsigimusių ≤ 1 %).
4. Trūksta bent vienos iš 30 hipotezių.
5. **C5 nestabilu.**

**Kriterijai kiekvienai kohortai:**

| Kriterijus | Operacionalizacija |
|---|---|
| **C1** | Hipotezės 1–4 atmestos (Holm ir PI > 0) |
| **C2** | XGBoost P@10 % ≥ parsimoninio logit P@10 % + 0,03 **ir** P@25 ≥ parsimoninio logit P@25 + 0,03. Taškiniai įverčiai, kaip V6.5b; jokių lubų išimčių |
| **C4** | Pogrupiai: PF kvintilis (H1 kohortos skerspjūvyje, V6.2 kodu), sektorius (`sector_hist`), istorijos ilgis (`n_quarters_hist`: < 12, 12–28, > 28 ketv.). Pakankamas – ≥ 30 teigiamų ir ≥ 5 neigiamų. Nepavyksta, jei kuriame nors pakankamame pogrupyje XGBoost − parsimoninis logit ΔAUC porinio bootstrap 95 % PI viršutinė riba < 0. Pogrupiai į Holm neįtraukiami (griežtesnė kryptis) |
| **C5** | Ribos: `acquired_unknown` eilutės pridedamos su etikete 0 (L) ir 1 (U). Skaičiuojama XGBoost − parsimoninis logit ΔAUC su poriniu bootstrap PI. Stabilu, jei „PI apatinė riba > 0“ sutampa base / L / U ir Δ ženklas vienodas. Nestabilu → INSUFFICIENT EVIDENCE |
| **C6** | Visos 11 ablacijos hipotezių (5–15) atmestos (Holm ir PI > 0) |
| **F** | XGBoost − parsimoninis logit ΔAUC (taškinis) ≥ 0,02 |
| **C3, C7** | Netaikomi (2 metai; tik rangai). C3 pakeičia reikalavimas, kad praeitų **abi** kohortos |

**Išvados etiketės:**
- **ACCEPTED (ribota išorinė laiko validacija)** – nėra INSUFFICIENT EVIDENCE ir **abiejose** kohortose C1, C2, C4, C5, C6 ir F įvykdyti.
- **NOT PROVEN** – nėra INSUFFICIENT EVIDENCE, bet bent vienas kriterijus kurioje nors kohortoje neįvykdytas.

**Privaloma formuluotė (net ACCEPTED atveju):** „ribota išorinė laiko validacija (2 kohortos) turimų etikečių imtyje; ne pilnas patvirtinimas pagal V6.4; ne visos rinkos įrodymas; ne akcijų grąžos prognozė“.

## 11. Jautrumo analizės (sprendimų nekeičia)

1. **Įmonių atskyrimas.** H1 įmonės, kurių nebuvo kūrimo mokyme (2012–2021) – tie patys rodikliai.
2. **Antriniai algoritmai** (HGB, LightGBM, CatBoost).
3. **Bendras AUC.**
4. **IPW.**
5. **Prieinamumo mechanizmas.**
6. **Požymių poslinkis.**
7. **Stipriausias etalonas H1** (aprašomai).
8. **Necentruota bootstrap uodega** – tik informacijai.

## 12. Vykdymo taisyklės

- **E4 vykdomas vieną kartą.** Rezultatai įrašomi į papildomą žurnalą ir niekada nenaudojami modeliams, požymiams, tikslams, metodams ar kriterijams keisti.
- **Pakartojimas** – tik dėl techninės klaidos, su tuo pačiu kodu ir sėklomis; priežastis dokumentuojama, pirmas bandymas išsaugomas.
- **Bet koks nukrypimas** aprašomas, o rezultatas žymimas „su nuokrypiu“, ne ACCEPTED.

## 13. Žinomi apribojimai

- **Žinių lygmeniu H1 nėra aklas.**
- **Dalinis duomenų persidengimas** per kūrimo 36 / 60 mėn. etiketes.
- **Retrospektyvūs V3 / V4 snapshot'ai** – užantspauduoti.
- **Įmonių pasikartojimas** su kūrimo mokymu.
- **Skerspjūvio priklausomybė** (9.2) ir **tik 2 kohortos**.

## 14. Etapai

| Etapas | Veiksmas | Patvirtinimas |
|---|---|---|
| E1 | Ši registracija – galutinė versija, commit su laiko žyma | **Savininkas – dar nepatvirtinta** |
| E2 | Modelių užšaldymas (mokymas tik 2012–2021) | Savininkas |
| E3 | H1 požymiai ir būsenos; etiketės užantspauduotos | Savininkas |
| E4 | Vienkartinis atvėrimas | Savininkas |

## 15. Savininko sprendimai (2026-12-10)

| # | Sprendimas |
|---|---|
| S1 | `qv_q12_v1` į H1 neįtraukiamas; etiketės užantspauduotos |
| S2 | Variantas A – vienas ≤ 2021 modelis abiem kohortoms |
| S3 | Porinis įmonių klasterinis bootstrap, B = 10 000. p reikšmių metodika pataisyta (9.2) – **laukia savininko patvirtinimo** |
| S4 | Yahoo kainų pogrupis neleidžiamas – praleidžiamas |
| S5 | ≥ 30 teigiamų, ≥ 30 neigiamų, ≥ 70 % prieinamumo kiekvienoje kohortoje |
| S6 | Pirminis – XGBoost; HGB, LightGBM, CatBoost – antriniai, aprašomieji |
