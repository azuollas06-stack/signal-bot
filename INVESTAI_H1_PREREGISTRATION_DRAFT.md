# INVESTAI H1 – išankstinė registracija: GALUTINIS E1 KANDIDATAS (JUODRAŠTIS; NEPATVIRTINTA, nevykdoma)

- **Data:** 2026-12-10. Versija 4 – galutinė metodika (S1–S7 priimti; PR-AUC metodika užbaigta).
- **Statusas: GALUTINIS E1 KANDIDATAS – laukia savininko patvirtinimo.**
  - Šis failas nėra E1 commit'as.
  - E1 = atskiras commit'as po patvirtinimo, **prieš** bet kokį H1 duomenų materializavimą.
  - E2, E3 ir E4 – kiekvienas su atskiru patvirtinimu.
- **Statistikos kodas:** `v6/h1_stats.py`.
- **Įrodymai:** `out_v6/h1_readiness/` (`h1_stats_audit_v2.json`, `h1_stats_tail_audit.json`, `h1_prauc_final_audit.json`, `h1_readiness_audit.json`).
- **Pasirengimo auditas:** `INVESTAI_H1_VALIDATION_READINESS.md`.

## 0. Metodikos istorija (visi pakeitimai daryti BE H1 duomenų)

| Versija | Pakeitimas | Priežastis |
|---|---|---|
| v2 | S1–S6. p reikšmė: necentruota bootstrap uodega → DeLong (ΔAUC) ir bootstrap Wald (ΔPR-AUC). Holm 38 → 30 | Uodega nėra automatiškai validi p reikšmė; skaičiavimo klaida (8 C1, ne 16) |
| v3 | C6: abliuotas − etalonas → pilnas − abliuotas. ΔPR-AUC Wald → Bonferroni PI. Vienas CIK ėmimas | v2 C6 neįrodė indėlio. Wald PR-AUC I rūšies klaida 0,0632 > 0,06 (taisyklė užfiksuota prieš rezultatus, `04266cc`). Identiški indeksai |
| **v4** | **S7 = B:** C6 = **modelio robustiškumas** (sprendimo kriterijus); grupių indėlis = **D6 diagnostika** (ne kriterijus). **ΔPR-AUC galutinis metodas – M1** (procentilių PI, vienpusis 0,003125) | Savininko sprendimas. Galutinis PR-AUC auditas su dalinėmis H0 ir priklausomomis sąlygomis (taisyklė užfiksuota prieš rezultatus, `28b219c`) |

## 1. Paskirtis ir klasifikacija

- **H1 apima tik dvi kohortas:** 2023-12-31 ir 2024-12-31.
- **Tai RIBOTA IŠORINĖ LAIKO VALIDACIJA, ne pilnas statistinis patvirtinimas.**
  - Du metai **neatitinka** V6.4 reikalavimo turėti ≥ 4 tinkamus testo metus.
- **H1 negali įrodyti modelio veikimo visoje rinkoje**, kol neišspręsti etikečių trūkumas ir atrankos šališkumas (D1, `acquired_unknown`).
- Rezultatai galios tik **turimų (`complete`) etikečių imčiai**.
- **Verslo augimas ≠ akcijų grąža.** `hg_biz_g12_v1` – pajamų augimas ≥ 25 % per 12 mėn.
  - Jokios akcijų grąžos, portfelių, reitingų ar signalų.
  - Kainų tikslai lieka užantspauduoti.

## 2. Apimtis

| # | Sprendimas |
|---|---|
| S1 | Tik `hg_biz_g12_v1`; `qv_q12_v1` neįtraukiamas, jo etiketės užantspauduotos |
| – | 36 / 60 mėn. tikslai nesubrendę; kohorta 2022 nenaudojama |
| S4 | Yahoo kainų pogrupis praleidžiamas |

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
| **`v6/h1_stats.py` (galutinė statistika)** | `236f53efc0c9487b12c7cd7d869afce978e9ea3c3bd988504ae70826f1bdb82c` |
| `v6/h1_guard.py` | `9dcd4508ec10a7ba79dd5934550edfaa5a0dfe65e86efa6ad4b89ec93c603c81` |
| `out_v6/h1_readiness/h1_stats_audit_v2.json` | `2849cb37d84142f13539a04bd483722c1a18d1ad148b54f36f3aeba974ddcf8e` |
| `out_v6/h1_readiness/h1_stats_tail_audit.json` | `af3f10b7e72dcf14d0f1858abc79283a83711c464aaf0c122c9ad90f2cc96e4d` |
| `out_v6/h1_readiness/h1_prauc_final_audit.json` | `7f36924e123e0913db440eea348553b526fa37de5f8105e4194a179c3e51c0c1` |

E1 commit'e šis failas ir `v6/h1_stats.py` užfiksuojami su laiko žyma. Po E1 juos keisti galima tik nauja registracija.

## 4. Užšaldyta modelio specifikacija (S2, S6)

- **Algoritmai:** pirminis – **XGBoost**; HGB, LightGBM, CatBoost – antriniai, aprašomieji.
- **Parametrai:** tinkleliai, ankstyvas sustabdymas, sėkla, gijos, versijos ir `fund_v6_tree` (115) – kaip V6.5b.
- **Mokymas (S2 A):** vienas modelis ≤ 2021; vidinė validacija – 2021, vidinis mokymas ≤ 2019; abiem kohortoms.
- **AB-1 ablacijų XGBoost (11):** pirminio konfigūracija ir iteracijų skaičius.
  - Pašalinama požymių: augimas 19, kokybė 25, sveikata 14, praskiedimas 3, koncentracija 5, 8-K 28, ketvirtiniai 16, sąveika 3, dydis 1, istorija 1, nauji V6 25.
  - Rinkiniai skirtingi, ne no-op.
- **Etalonai:**
  - parsimoninis logit (7 požymiai, L2, C = 0,1, ≤ 2021) – **stipriausias, fiksuotas iš kūrimo**;
  - `last_growth` – pirminis;
  - ženklai iš ≤ 2021.
- **E2:** visi modeliai su SHA-256 įrašomi **prieš** E3.

## 5. H1 duomenys (E3)

- **Vartai:**
  - 2021 kohortos atkuriamumas (|Δ| ≤ 1e-9);
  - PIT (`filed ≤ t`);
  - `cik` unikalus kohortoje;
  - požymių poslinkio ataskaita.
- **Etiketės** – užšaldytu `targets_v6.py`; reikšmės užantspauduotos iki E4.
- **Viešinama tik:** SHA, būsenų skaičiai, prieinamumas pagal dydį, sektorių ir išėjimo tipą, S5 slenksčių TAIP / NE.
- **`acquired_unknown`** 0 / 1 ribos. Trūkstama ≠ 0. IPW – tik papildomai.

## 6. Statistika

### 6.1 Porinis įmonių bootstrap
- **Vienas `cohort_bootstrap` iškvietimas kohortai:**
  - B = 10 000; PCG64 sėkla 20231231 / 20241231;
  - imama iš (`complete` ∪ `acquired_unknown`) CIK;
  - tie patys svoriai visiems rinkiniams (pagrindinis, L / U, pogrupiai) ir balams.
- **Ėmimų SHA-256** įrašomas.
- **95 % PI** – procentilių.
- **Išsigimę pakartojimai > 1 %** → INSUFFICIENT EVIDENCE.

### 6.2 Holm šeima (α = 0,05; **m = 48**; `h1_stats.family()`)

Hipotezės kiekvienai kohortai c ∈ {2023-12-31, 2024-12-31}:

| Grupė | Kiekis | Hipotezės | Vaidmuo |
|---|---|---|---|
| **C1** | 2 × 2 | `C1\|c\|xgb\|pars_logit\|auc`, `C1\|c\|xgb\|last_growth\|auc` – XGBoost − etalonas, ΔAUC | Sprendimo kriterijus |
| **C6** | 11 × 2 | `C6\|c\|xgb_ab1_<g>\|pars_logit\|auc` – **abliuotas XGBoost − parsimoninis logit** | **MODELIO ROBUSTIŠKUMO kriterijus:** pranašumas prieš stipriausią etaloną išlieka pašalinus bet kurią vieną grupę |
| **D6** | 11 × 2 | `D6\|c\|xgb\|xgb_ab1_<g>\|auc` – **pilnas − abliuotas XGBoost** | **Grupės indėlio DIAGNOSTIKA, ne kriterijus.** Rezultatas niekada nekeičia išvados. **Netvirtinama, kad kuri nors grupė įrodo papildomą vertę** – pateikiami tik Δ, PI ir Holm p. D6 įtraukta į Holm šeimą konservatyviai (didesnis m griežtina C1 ir C6) |

- **Testas:** visos 48 hipotezės – vienpusis porinis **DeLong**, H0: Δ ≤ 0.
- **„Atmesta“:** Holm p ≤ 0,05 **ir** bootstrap 95 % PI apatinė riba > 0.

### 6.3 ΔPR-AUC sąlygos (ne Holm šeimoje)
- **4 sąlygos:** `C1PR|c|xgb|{pars_logit, last_growth}|prauc`.
- **Galutinis metodas M1:** įvykdyta, jei porinio bootstrap Δ*_PR-AUC **0,3125 % kvantilis > 0** (Bonferroni 99,375 % PI apatinė riba).
- **p reikšmė nenaudojama**, nes PR-AUC Wald testas nepatikimas.

### 6.4 Statistikos validumo įrodymai (tik sintetiniai duomenys)

| Testas / metodas | Įrodymas | Išvada |
|---|---|---|
| DeLong ΔAUC | 8 H0 × 5 000 sim.: 0,046–0,050; maži α: 0,96–1,24× nominalo (MC intervalai apima nominalą); = tiesioginis skaičiavimas (3e-18); Var / bootstrap Var 0,995 | Patikimas |
| Bootstrap Wald ΔPR-AUC | iki 0,0632 (n = 300); maži α 1,3–1,5× | **Nenaudojamas** |
| M1 – ΔPR-AUC procentilių PI | Galutinis auditas (4 000 sim. / scenarijų, B = 2 000, 2 kohortos su 70 % bendrų įmonių, 2 koreliuoti etalonai) – žr. žemiau | **Pasirinktas** pagal iš anksto užfiksuotą taisyklę |
| M2 – BCa | iki 0,0098 | Netinkamas |
| M3 – ypač konservatyvus | 0,0008–0,0023; galia 0,64 | Tinkamas, bet nepasirinktas |

**M1 galutinio audito rezultatai:**
- atskiros sąlygos klaida pilnoje, dalinėje (nesukeičiamoje) ir mažos imties (n = 300, 10 %) H0: 0,0029–0,0053 (≤ 0,00625);
- 4 sąlygų sankirtos klaidingas patvirtinimas – **0 / 4 000** (Wilson ≤ 0,001);
- galia (visos alternatyvos) – 0,79.

**Kas lieka (apribojimas, neslepiamas):**
- M1 atskiros sąlygos klaida mažoje imtyje siekia **1,7× nominalo** (0,0053 prieš 0,003125). Ji telpa į iš anksto nustatytą ribą 2×.
- C1 sprendimas yra sankirtos testas (reikia visų sąlygų), todėl klaidingo C1 patvirtinimo tikimybė ≤ didžiausia vienos sąlygos klaida ≈ 0,005 < 0,05.

### 6.5 Pagrindinės prielaidos
- **Įmonės kohortoje laikomos nepriklausomomis.** Bendri skerspjūvio šokai paklaidoje neatsispindi.
- **2 kohortos** – metų ir režimų neapibrėžties įvertinti neįmanoma.

## 7. Sprendimo taisyklės (`h1_stats.decide(R)`, testuota)

**INSUFFICIENT EVIDENCE** – bent viena sąlyga kurioje nors kohortoje:
- < 30 teigiamų arba < 30 neigiamų (S5);
- prieinamumas < 70 % (S5);
- nepraėję vartai;
- trūksta hipotezės ar ΔPR-AUC sąlygos;
- C5 nestabilus.

**Kriterijai (kiekvienai kohortai):**

| Kriterijus | Taisyklė |
|---|---|
| **C1** | 2 ΔAUC hipotezės atmestos **ir** 2 ΔPR-AUC sąlygos įvykdytos |
| **C2** | XGBoost P@10 % ≥ parsimoninio logit + 0,03 **ir** P@25 ≥ parsimoninio logit + 0,03 |
| **C4** | Pogrupiai (PF kvintilis, sektorius, istorija; pakankamas – ≥ 30 teig. ir ≥ 5 neig.): nė viename ΔAUC PI viršutinė riba < 0 |
| **C5** | `acquired_unknown` 0 / 1 ribos nekeičia išvados ir ženklo |
| **C6** | Visos 11 robustiškumo hipotezių atmestos |
| **F** | ΔAUC prieš parsimoninį logit ≥ 0,02 |
| **C3, C7** | Netaikomi. C3 pakeičia reikalavimas, kad praeitų abi kohortos |

**D6** pateikiama atskirai kaip diagnostika – sprendimui įtakos neturi.

**Išvados:**
- **ACCEPTED (ribota išorinė laiko validacija)** – nėra INSUFFICIENT ir abiejose kohortose C1, C2, C4, C5, C6 ir F įvykdyti.
- **NOT PROVEN** – kitaip.
- **Privaloma formuluotė:** „ribota išorinė laiko validacija (2 kohortos) turimų etikečių imtyje; ne pilnas V6.4 patvirtinimas; ne visos rinkos įrodymas; ne akcijų grąžos prognozė; D6 – diagnostika, ne grupių vertės įrodymas“.

## 8. Jautrumo analizės ir vykdymas

**Jautrumo analizės (sprendimų nekeičia):**
- įmonių atskyrimas;
- antriniai algoritmai;
- bendras AUC;
- IPW;
- prieinamumo mechanizmas;
- požymių poslinkis;
- stipriausias etalonas H1 (aprašomai).

**Vykdymas:**
- E4 – vieną kartą; pakartojimas tik dėl techninės klaidos.
- Bet koks nuokrypis → „su nuokrypiu“, ne ACCEPTED.

## 9. Likusios rizikos (neišspręstos – priimamos arba valdomos)

| # | Rizika | Poveikis | Valdymas |
|---|---|---|---|
| R1 | Tik 2 kohortos | Ne pilnas patvirtinimas; režimų neapibrėžtis neįvertinama | Klasifikacija „ribota“; abi kohortos turi praeiti |
| R2 | Žinių lygmeniu H1 nėra aklas (autoriaus žinios, AI ataskaitos, botas) | Galimas netiesioginis šališkumas projektuojant | Specifikacija užšaldyta iš kūrimo; jokių pakeitimų po E1 |
| R3 | Dalinis persidengimas: kūrimo 36 / 60 mėn. etiketės apima 2024–2025 m. | Informacija apie H1 laikotarpį yra kūrimo artefaktuose | `g12` atrankai nenaudota; atskleista |
| R4 | Atrankos šališkumas: `g12` balas susijęs su etikečių trūkumu; D1 neišspręstas | Rezultatas tik turimų etikečių imčiai | Ribos, prieinamumo ataskaita, IPW papildomai; formuluotė |
| R5 | Įmonių pasikartojimas su kūrimo mokymu | Galimas pervertinimas | Įmonių atskyrimo jautrumas |
| R6 | Skerspjūvio priklausomybė (bendri šokai) | PI gali būti per siauri | Atskleista; konservatyvūs slenksčiai (Holm m = 48, F ≥ 0,02) |
| R7 | M1 PR-AUC sąlygos klaida iki 1,7× nominalo mažose imtyse | Nedidelis | Telpa į 2× ribą; C1 sankirtos klaida ≤ 0,005 |
| R8 | Galia mažiems skirtumams ribota (H1 artimas, mažas skirtumas – 0,40–0,45) | Mažas tikras pranašumas gali likti NOT PROVEN | Priimta: konservatyvumas svarbiau už ACCEPTED |
| R9 | `v62-panel` artefaktas galioja iki ~2027-01-05 | E2 reikia lentelės | E2 atlikti iki tol arba atkurti (SHA turi sutapti) |
| R10 | XBRL aprėpties pokyčiai 2023–2024 m. | Požymių poslinkis | Poslinkio ataskaita E3, prieš E4 |

## 10. GO / NO-GO

| Veiksmas | Rekomendacija |
|---|---|
| **E1** – šio dokumento ir `v6/h1_stats.py` commit su laiko žyma | **GO** (po savininko patvirtinimo). Metodika užbaigta; tolesnis statistinis tobulinimas nerekomenduojamas |
| **E2** – modelių užšaldymas (mokymas tik 2012–2021) | **GO po E1** ir atskiro patvirtinimo; iki ~2027-01-05 |
| **E3** – H1 požymiai ir būsenos (etiketės užantspauduotos) | **GO po E2** ir atskiro patvirtinimo |
| **E4** – H1 atvėrimas | **NO-GO dabar.** Tik po E1–E3 ir atskiro patvirtinimo |

## 11. Savininko sprendimai

| # | Sprendimas |
|---|---|
| S1 | `qv_q12_v1` neįtraukiamas |
| S2 | A – vienas ≤ 2021 modelis |
| S3 | Porinis CIK bootstrap B = 10 000; ΔAUC – DeLong; ΔPR-AUC – M1 |
| S4 | Kainų pogrupis praleidžiamas |
| S5 | ≥ 30 / ≥ 30 / ≥ 70 % |
| S6 | XGBoost pirminis |
| S7 | **B** – C6 = robustiškumas; D6 – diagnostika |
