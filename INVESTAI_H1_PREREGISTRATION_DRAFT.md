# INVESTAI H1 – išankstinė registracija: E1 KANDIDATAS v3 (JUODRAŠTIS; NEPATVIRTINTA, nevykdoma)

- **Data:** 2026-12-10. Versija 3 – C6 perdarytas, PR-AUC testas patikrintas, bendri bootstrap indeksai.
- **Statusas: E1 KANDIDATAS – laukia savininko galutinio patvirtinimo ir sprendimo S7.**
  - Šis failas nėra E1 commit'as.
  - Iki E1 nevykdoma: nėra E2 mokymo, E3 materializavimo ar E4 atvėrimo.
- **Susiję failai:**
  - `INVESTAI_H1_VALIDATION_READINESS.md` (11–12 sk.);
  - `v6/h1_stats.py`;
  - `out_v6/h1_readiness/h1_stats_audit_v2.json`;
  - `out_v6/h1_readiness/h1_stats_tail_audit.json`.

## 0. Metodikos pakeitimai ir jų priežastys

| # | v2 | v3 | Priežastis |
|---|---|---|---|
| 1 | C6: abliuotas XGBoost − parsimoninis logit | **C6: pilnas XGBoost − abliuotas XGBoost** (ΔAUC = AUC_pilnas − AUC_abliuotas), porinis DeLong, tos pačios įmonės | v2 palyginimas rodė tik **robustiškumą**: abliuotas modelis vis dar lenkia etaloną. Jis **neįrodo**, kad grupė prideda vertės (savininko nurodymas). Dabar C6 tikrina tikrą indėlį ir yra aiškiai atskirtas nuo C1 (C1 – modelis prieš etalonus) |
| 2 | C6 taisyklė „visos grupės“ | **S7 – savininko sprendimas** (A arba B, 6 sk.) | Kūrimo (V6.5b, ne H1) duomenys: indėlis stabilus tik grupėms „augimas“ (+0,0225, 7 / 7 metų) ir „8-K“ (+0,0097, 7 / 7). Kitų 9 grupių indėlis −0,0003…+0,0027. Taisyklė „visos 11 reikšmingos“ neišsilaikytų net kūrimo duomenyse |
| 3 | ΔPR-AUC – bootstrap Wald p, Holm šeimoje | **ΔPR-AUC – atsarginė schema:** porinio bootstrap Bonferroni 99,375 % PI apatinė riba > 0, ne Holm šeimoje | Iš anksto užfiksuota validumo taisyklė (commit `04266cc`, prieš rezultatus): I rūšies klaida ≤ 0,06 kiekviename tinkamame H0. PR-AUC Wald: n = 300 – **0,0632**; n = 2 000 – 0,0578 [0,0517; 0,0646]; maži α – 1,3–1,5× nominalo |
| 4 | Holm m = 30 | **m = 26** (S7 A) arba **48** (S7 B) | 4 ΔPR-AUC hipotezės išimtos pagal 3 pakeitimą. B variante pridedamos 22 robustiškumo hipotezės. Struktūra „8 C1 + 22 C6“ pasikeitė dėl iš anksto užfiksuotos atsarginės schemos, ne dėl pasirinkimo |
| 5 | Bootstrap atskirai kiekvienam palyginimui | **Vienas CIK ėmimas kohortai** (`cohort_bootstrap`) visoms hipotezėms, pogrupiams ir `acquired_unknown` ribų rinkiniams | Identiški CIK indeksai. Ėmimų SHA-256 įrašomas į rezultatus. Testas tikrina, kad indeksai nepriklauso nuo hipotezių sąrašo |
| 6 | – | Vektorizuotas bootstrap | Rezultatai identiški sklearn kiekvienam pakartojimui (≤ 2e-16) – greičiau, ta pati statistika |

Visi pakeitimai daryti **be H1 duomenų** – tik su sintetiniais ir kūrimo (V6.5b) duomenimis.

## 1. Paskirtis ir klasifikacija

- **H1 apima tik dvi kohortas:** 2023-12-31 ir 2024-12-31.
- **Tai RIBOTA IŠORINĖ LAIKO VALIDACIJA, ne pilnas statistinis patvirtinimas.**
  - Du metai **neatitinka** V6.4 reikalavimo turėti ≥ 4 tinkamus testo metus.
- **H1 negali įrodyti modelio veikimo visoje rinkoje**, kol neišspręsti etikečių trūkumas ir atrankos šališkumas (D1, `acquired_unknown`).
- Rezultatai galios tik **turimų (`complete`) etikečių imčiai**.
- **Verslo augimas ≠ akcijų grąža.** `hg_biz_g12_v1` – pajamų augimas ≥ 25 % per 12 mėn.
  - Jokios akcijų grąžos, portfelių, reitingų ar signalų.
  - Kainų tikslai lieka užantspauduoti.

## 2. Apimtis (S1)

- Tik `hg_biz_g12_v1`.
- `qv_q12_v1` neįtraukiamas; etiketės užantspauduotos.
- 36 / 60 mėn. tikslai nesubrendę.
- Kohorta 2022 nenaudojama.

## 3. Užšaldyti artefaktai (SHA-256)

| Artefaktas | SHA-256 |
|---|---|
| Požymių rinkinys (kanoninis ID) | `b7ece3bd206ec3fbadf46411f97cd7a399b7108da371327f28af9e6c6a9bc73c` |
| `out_v6/stage2/feature_set_v6.json` | `885181319961a98d820d743bebdbc6d06e5deb6fd737582edc9e250df7cc5fe3` |
| `out_v6/stage2/feature_registry_v6.json` | `e4cdae4054e3898a3a6e447362cfe91b54373eabb0f88304a84f73a246320438` |
| V6.3 tikslai | `c78e7e56d0c4d25e977b794cc6bf7d267916a79dc8e802d6c77d7684954ddedd` |
| V6.4 būsenos | `cd363aa6bf365abf15ce5925bb73f63e7d0cfc9b76862694751fc25ab227b8d9` |
| V6.2 lentelė `v62-panel` | `133511da044e7b8262fbb846337d692eedabc54b75d6860972078f18eb6eefe9` |
| `v6/targets_v6.py` | `4bdfe764808ff47018a54416d23e8d950a2e3b351174c723de933fb6c100329e` |
| `v6/features_v6.py` | `9701cf22dbe886e3caf4edb133620c561ac05e25f01f6e4e4d9418ae2caece9b` |
| `v6/formulas.py` | `330e96a6758e2de9def6318adc5b67571e468a333e97c26a051bcd5a9967e300` |
| `v6/embargo_v64.json` | `a6f7b573852563e698d02da0edf1bf1c5877e07b6d1462afb2aae6c1c9c24a00` |
| `v6/experiments_v65b.py` (commit `184a507`) | `4aa1c7e6eb372b0e8af6c4ccde7c21861697b801ecb4bf2ac150e448aa4bc8d8` |
| `INVESTAI_V65B_PREREGISTRATION.md` | `06b7698b022b71fcc276a339f64876466787d0f44765202c9048636e6c09ef61` |
| `out_v6/stage5b/results_v65b.json` | `7826c1298386ce52cd7933fb94735c1de4c94f1666c38f9042180d44a52771e7` |
| `v6/h1_stats.py` (v3 kandidatas; galutinis – E1 commit'e) | `e67995b767fca036ccf5f76776ccc2f4e9c90a34ece8e9ca4d6d0333607c6c5b` |
| `v6/h1_guard.py` | `9dcd4508ec10a7ba79dd5934550edfaa5a0dfe65e86efa6ad4b89ec93c603c81` |
| `out_v6/h1_readiness/h1_stats_audit_v2.json` | `2849cb37d84142f13539a04bd483722c1a18d1ad148b54f36f3aeba974ddcf8e` |
| `out_v6/h1_readiness/h1_stats_tail_audit.json` | `af3f10b7e72dcf14d0f1858abc79283a83711c464aaf0c122c9ad90f2cc96e4d` |

## 4. Užšaldyta modelio specifikacija (S2, S6)

**Algoritmai:** pirminis – XGBoost; HGB, LightGBM ir CatBoost – antriniai, aprašomieji.

**Mokymo parametrai:** tinkleliai, ankstyvas sustabdymas, sėkla, gijos, versijos ir `fund_v6_tree` (115) – kaip V6.5b.

**Mokymas (S2 A):**
- vienas modelis, mokytas ≤ 2021;
- vidinė validacija – 2021, vidinis mokymas ≤ 2019;
- naudojamas abiem kohortoms.

**AB-1 ablacijų XGBoost modeliai (11):**
- Pirminio modelio konfigūracija ir iteracijų skaičius.
- Pašalinama požymių pagal grupę:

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

- Visi rinkiniai skirtingi, nė vienas nėra no-op (testas).

**Etalonas – parsimoninis logit** (7 požymiai, C = 0,1, L2), mokytas ≤ 2021.

**E2:** visi modeliai įrašomi su SHA-256 **prieš** E3.

## 5. H1 duomenys (E3) ir etiketės

**Atkuriamumo ir PIT vartai, kaip v2:**
- 2021 kohorta perskaičiuota = užšaldyta lentelė (|Δ| ≤ 1e-9);
- `filed ≤ t`;
- `cik` unikalus kohortoje.

**Būsenos ir etiketės** skaičiuojamos užšaldytu `targets_v6.py`.
- Etikečių reikšmės užantspauduotos iki E4.
- **Viešinama tik:** SHA, būsenų skaičiai, prieinamumas pagal dydį, sektorių ir išėjimo tipą, S5 slenksčių TAIP / NE.

**Kiti nustatymai:**
- `acquired_unknown` 0 / 1 ribos (C5);
- trūkstama ≠ 0;
- IPW – tik papildomai;
- **S4:** kainų pogrupis praleidžiamas.

## 6. Hipotezės, testai ir Holm šeima

### 6.1 Porinis įmonių bootstrap (visoms PI)
- **Vienas `cohort_bootstrap` iškvietimas kohortai:** B = 10 000, PCG64 sėkla (20231231 / 20241231). Įmonės (CIK) imamos su grąžinimu iš visų kohortos vertinimo eilučių sąjungos (`complete` ∪ `acquired_unknown`).
- **Tie patys svoriai** taikomi visiems rinkiniams (pagrindinis, ribos L / U, pogrupiai) ir visiems balams (modelis, 11 ablacijų, etalonai).
- **Ėmimų SHA-256** įrašomas.
- **95 % PI** – procentilių.
- **Išsigimę pakartojimai** (be vienos klasės) skaičiuojami. Jei jų > 1 %, tai INSUFFICIENT EVIDENCE.

### 6.2 p reikšmės
- **ΔAUC – porinis DeLong** (vienpusis, H0: Δ ≤ 0):
  - Var(Δ) = S₁₁ + S₂₂ − 2·S₁₂, S = Cov(V10)/m + Cov(V01)/n;
  - patikrinta su tiesioginiu skaičiavimu (≤ 3e-18);
  - DeLong / bootstrap dispersija = 0,995.
- **ΔPR-AUC – p reikšmė nenaudojama** (6.4).

### 6.3 Holm šeima (α = 0,05)

**C1 – modelis prieš etalonus (4 hipotezės):** kiekvienai kohortai `C1|c|xgb|pars_logit|auc`, `C1|c|xgb|last_growth|auc` – DeLong.

**C6 – grupės indėlis (22):** kiekvienai kohortai ir grupei `C6|c|xgb|xgb_ab1_<g>|auc`.
- Kryptis: **ΔAUC = AUC(pilnas XGBoost) − AUC(abliuotas XGBoost)**; H0: Δ ≤ 0.
- DeLong ant tų pačių įmonių.

**C6R – robustiškumas (22, tik S7 B):** `C6R|c|xgb_ab1_<g>|pars_logit|auc` – abliuotas XGBoost − parsimoninis logit (V6.5b C6 prasmė).

**Šeimos dydis:**

| S7 variantas | Hipotezės | m |
|---|---|---|
| A | 4 + 22 | **26** |
| B | 4 + 22 + 22 | **48** |

Visos išvardytos `h1_stats.family()`. Testas tikrina, kad jos unikalios ir kad C6 nenaudoja C1 etalonų.

**Hipotezė „atmesta“**, jei Holm p ≤ 0,05 **ir** porinio bootstrap 95 % PI apatinė riba > 0.

### 6.4 ΔPR-AUC sąlygos (ne Holm šeimoje)

**4 sąlygos:** `C1PR|c|xgb|{pars_logit, last_growth}|prauc`. Įvykdyta, jei porinio bootstrap **Bonferroni 99,375 %** PI (0,3125 % kvantilis) apatinė riba > 0.

**Validumas (`h1_stats_tail_audit.json`):**
- faktinė vienpusė klaida esant nominaliam 0,003125: n = 300 – 0,00325 (1,04×), n = 800 – 0,0044 (1,41×; Wilson [0,0033; 0,0059]);
- net su šiuo pertekliumi 4 sąlygų bendra klaidos tikimybė ≤ 4 × 0,0044 ≈ 0,018 < 0,05;
- C1 reikalauja **visų** sąlygų (sankirtos testas), o tai tik didina griežtumą.

**Alternatyvos (neįvertintos, ne šiai registracijai):** studentizuotas bootstrap-t, logit transformacija.

## 7. Sprendimo taisyklės (`h1_stats.decide(R, c6_rule)`, testuota)

**INSUFFICIENT EVIDENCE** – bent viena sąlyga kurioje nors kohortoje:
- < 30 teigiamų arba < 30 neigiamų;
- prieinamumas < 70 % (S5);
- nepraėję vartai (atkuriamumas, PIT, užšaldymas prieš materializavimą, `cik` unikalumas, bootstrap);
- trūksta hipotezės ar ΔPR-AUC sąlygos;
- C5 nestabilus.

**Kriterijai (kiekvienai kohortai):**

| Kriterijus | Taisyklė |
|---|---|
| **C1** (modelis prieš etalonus) | 2 ΔAUC hipotezės atmestos **ir** 2 ΔPR-AUC sąlygos įvykdytos |
| **C2** | XGBoost P@10 % ≥ parsimoninio logit + 0,03 **ir** P@25 ≥ parsimoninio logit + 0,03 (taškiniai, be lubų išimčių) |
| **C4** | Pogrupiai: PF kvintilis, sektorius, istorija; pakankamas – ≥ 30 teig. ir ≥ 5 neig. Nė viename pakankamame XGBoost − parsimoninis logit ΔAUC PI viršutinė riba < 0 |
| **C5** | `acquired_unknown` 0 / 1 ribose „PI apatinė riba > 0“ ir Δ ženklas nesikeičia (nestabilu → INSUFFICIENT) |
| **C6** (požymių grupės) | Žr. žemiau – priklauso nuo S7 |
| **F** | XGBoost − parsimoninis logit ΔAUC ≥ 0,02 |
| **C3, C7** | Netaikomi. C3 pakeičia reikalavimas, kad praeitų abi kohortos |

**C6 pagal S7:**
- **S7 A – „contribution_all“:** C6 įvykdytas, jei **visų 11** indėlio hipotezių (pilnas − abliuotas) atmestos.
  - Tikrina kiekvienos grupės papildomą vertę.
  - **Rizika:** kūrimo duomenyse 9 iš 11 grupių indėlis ≈ 0, todėl C6 beveik neabejotinai nepavyktų, nepriklausomai nuo to, ar modelis veikia.
- **S7 B – „robustness_gate“:** C6 vartai = **visos 11 C6R** hipotezių atmestos (pašalinus bet kurią grupę, modelis vis dar lenkia stipriausią etaloną).
  - Tai V6.5b C6 prasmė.
  - Grupių indėlio hipotezės (C6) testuojamos su Holm ir pateikiamos kaip atskiras rezultatas („indėlis įrodytas“ / „neįrodytas“ kiekvienai grupei), bet **nėra vartai**.

**Išvados:**
- **ACCEPTED (ribota išorinė laiko validacija)** – nėra INSUFFICIENT ir **abiejose** kohortose C1, C2, C4, C5, C6 ir F įvykdyti.
- **NOT PROVEN** – kitaip.
- **Privaloma formuluotė:** „ribota išorinė laiko validacija (2 kohortos) turimų etikečių imtyje; ne pilnas V6.4 patvirtinimas; ne visos rinkos įrodymas; ne akcijų grąžos prognozė“.

## 8. Statistikos validumo įrodymai (tik sintetiniai duomenys)

**Simuliacija:** 8 H0 scenarijai × 5 000 simuliacijų, B = 2 000, vienpusis α = 0,05.

| Testas | I rūšies klaida (tinkamuose H0) | Išvada |
|---|---|---|
| DeLong ΔAUC | 0,0462–0,0504 | Patikimas |
| Wald ΔAUC | 0,0454–0,0508 | Patikimas |
| Wald ΔPR-AUC | 0,0480–**0,0632** | **Nepatikimas** – atsarginė schema |

- **Scenarijai:** normalus, t3, 8 % dažnis, n = 300, n = 2 000, H1 artimas (n = 2 000, 15 %, AUC ≈ 0,84), nesukeičiami H0 (vienodas AP / AUC).
- **Maži α (Holm sritis):** DeLong 0,96–1,24× nominalo (MC intervalai apima nominalą); PR-AUC Wald 1,3–1,5×.
- **Galia:**

  | Scenarijus | DeLong | Wald PR-AUC |
  |---|---|---|
  | n = 800, ΔAUC ≈ 0,05 | 0,907 | 0,852 |
  | H1 artimas, mažas skirtumas | 0,454 | 0,398 |

- **Apribojimas:** įmonės kohortoje laikomos nepriklausomomis; bendri skerspjūvio šokai neįvertinami; 2 kohortos.

## 9. Jautrumo analizės, vykdymas, apribojimai

Kaip v2: įmonių atskyrimas, antriniai algoritmai, bendras AUC, IPW, prieinamumas, poslinkis.
- **E4** – vienkartinis.
- **Nuokrypis** → „su nuokrypiu“.
- **Žinių lygmeniu H1 nėra aklas.**
- **Dalinis kūrimo etikečių persidengimas.**

## 10. Etapai ir sprendimai

| Etapas | Statusas |
|---|---|
| E1 | **Nepatvirtinta** – laukia S7 ir galutinio patvirtinimo |
| E2 | Laukia atskiro patvirtinimo |
| E3 | Laukia atskiro patvirtinimo |
| E4 | Laukia atskiro patvirtinimo |

| # | Sprendimas |
|---|---|
| S1 | `qv_q12_v1` neįtraukiamas |
| S2 | A |
| S3 | Porinis CIK bootstrap B = 10 000; ΔAUC – DeLong; ΔPR-AUC – Bonferroni PI (atsarginė schema, 6.4) |
| S4 | Kainų pogrupis praleidžiamas |
| S5 | ≥ 30 / ≥ 30 / ≥ 70 % |
| S6 | XGBoost pirminis |
| **S7** | **NEPRIIMTAS:** C6 taisyklė A („contribution_all“, m = 26) ar B („robustness_gate“, m = 48) |
