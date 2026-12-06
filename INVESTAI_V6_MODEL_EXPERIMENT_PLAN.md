# InvestAI V6 – modelių eksperimentų planas

Būsena: **projektas.** Šiame etape **jokie modeliai nemokomi.** Planas vykdomas tik po savininko patvirtinimo, žingsniais V6.2–V6.8 (architektūra, 9 sk.). Kiekvienas žingsnis – atskiras patvirtinimas.

Visi eksperimentai:
- vykdomi GitHub Actions šakoje `investai-v5-hybrid-intelligence`;
- be mokamų API ir be naujų mokamų duomenų;
- be viešų išvesčių.

## 1. Algoritmai

| Algoritmas | Versija | Trūkumų tvarkymas | Paskirtis | Determinizmas |
|---|---|---|---|---|
| Logistinė regresija (L2 ir L1) | scikit-learn 1.9.1 | Mediana iš mokymo + trūkumo indikatoriai; winsorizavimas 1/99 % mokyme; standartizavimas | Interpretuojamas, parsimoninis etalonas | `random_state` fiksuotas; `liblinear` / `saga` |
| Random Forest | scikit-learn 1.9.1 | Natūraliai palaiko NaN (1.4+) | Mažos dispersijos medžių etalonas | `random_state`, `n_jobs` fiksuoti |
| HistGradientBoosting | scikit-learn 1.9.1 | Natūraliai | V5 pagrindinis – tęstinumas | `random_state`; `early_stopping` tik vidinėje validacijoje |
| XGBoost | 3.4.1 | Natūraliai | Boosting palyginimas | `tree_method="hist"`, `seed`, `nthread` fiksuoti |
| LightGBM | 4.7.0 | Natūraliai | Greitas boosting | `deterministic=True`, `force_row_wise=True`, `seed`, `num_threads` |
| CatBoost | 1.2.10 | Natūraliai (`nan_mode="Min"`) | Tvarkingas boosting (ordered), mažiau perdėto pritaikymo mažuose duomenyse | `random_seed`, `thread_count` |

- Klasių disbalansas: tik `class_weight` / `scale_pos_weight` kaip tinklelio parametras. Jokio pervertinimo (SMOTE), nes jis iškreipia kalibraciją.
- Kategoriniai požymiai (sektorius): one-hot logit ir RF modeliams; natūralūs – CatBoost ir LightGBM. Vienas kodavimo būdas kiekvienam algoritmui, užfiksuotas prieš eksperimentus.

## 2. Hiperparametrų tinkleliai (iš anksto fiksuoti, ≤ 12 konfigūracijų)

| Algoritmas | Tinklelis | Konfig. |
|---|---|---|
| Logit | C ∈ {0,01, 0,1, 1}; bauda ∈ {L1, L2} | 6 |
| RF | `max_depth` ∈ {6, 12, None}; `min_samples_leaf` ∈ {20, 100}; 500 medžių | 6 |
| HGB | `learning_rate` ∈ {0,03, 0,1}; `max_leaf_nodes` ∈ {15, 31}; `min_samples_leaf` ∈ {20, 100} | 8 |
| XGBoost | `eta` ∈ {0,03, 0,1}; `max_depth` ∈ {3, 6}; `min_child_weight` ∈ {5, 20}; `subsample` 0,8; `colsample_bytree` 0,8 | 8 |
| LightGBM | `learning_rate` ∈ {0,03, 0,1}; `num_leaves` ∈ {15, 31}; `min_data_in_leaf` ∈ {20, 100} | 8 |
| CatBoost | `learning_rate` ∈ {0,03, 0,1}; `depth` ∈ {4, 6}; `l2_leaf_reg` ∈ {3, 10} | 8 |

- Boosting iteracijų skaičius – ankstyvas sustabdymas pagal vidinę validaciją (maks. 2 000, kantrybė 100).
- Iš viso ≤ 44 konfigūracijos vienam tikslui. Pasirenkama viena kiekvienam algoritmui (pagal vidinę validaciją).
- Į palyginimą prieš etalonus patenka 6 algoritmai × tikslas.

## 3. Eksperimentų etapai

### V6.2 – požymių profiliavimas (be mokymo)
Požymių trūkumų analizės 6 sk. užduotys. Rezultatas – užšaldytas `feature_set_v6.json`.

### V6.3 – tikslų skaičiavimas
Tik kūrimo kohortos. Aprėpties lentelės pagal tikslą, metus, kainų buvimą. H1 tikslai **neskaičiuojami**.

### V6.4 – holdout užšaldymas
H1 manifestas su SHA; prieigos žurnalas; etalonų rinkinys užfiksuotas.

### V6.5 – A ir B šeimos (verslo tikslai)

| Eksperimentas | Tikslai | Požymiai | Algoritmai |
|---|---|---|---|
| E-A1 | `hg_biz_g12_v1`, `hg_biz_g36_v1`, `hg_biz_g60_v1` | `fund_v6` | 6 |
| E-A2 | Tas pats | `fund_v5` (79) | HGB, LightGBM, Logit (naujų požymių naudos matas) |
| E-B1 | `qv_q12_v1`, `qv_q36_v1`, `qv_q60_v1`, `qv_deterioration36_v1` | `fund_v6` | 6 |
| E-B2 | Tas pats | `fund_v5` | HGB, LightGBM, Logit |

### V6.6 – C šeima (tiriamoji, kol D1 neišspręstas)

| Eksperimentas | Tikslai | Požymiai |
|---|---|---|
| E-C1 | `ret_rel_spy_12/36`, `ret_rel_sector_12/36` (regresija – LightGBM / HGB / Ridge; rangų metrikos) | `all_v6` |
| E-C2 | `top_q_rel_spy_12/36`, `r2x36`, `r5x60` | `all_v6` |
| E-C3 | `severe36`, `mdd50_12_v1`, `underperf_severe_36_v1` | `all_v6` |

### V6.7 – strategijų sluoksnis
- **Hidden Gems:** verslo modelio (A) rangas + rizikos filtrai (C3) + NO ACTION.
- **Quality & Value:** kokybės modelio (B) rangas ∩ `val_rank`; ≤ 3 variantai (V-A taisyklė, V-B modelis, V-0 tik filtrai), kaip 4 etapo plane.
- Portfelio metrikos, kaštai, išlikimo scenarijai, Deflated Sharpe.

### V6.8 – H1 atidarymas
Tik iš anksto užregistruotiems kandidatams (≤ 1 šeimai ir tikslui).

## 4. Ablacijos

| ID | Pakeitimas | Klausimas |
|---|---|---|
| AB-1 | − kiekviena požymių grupė (augimas, kokybė, sveikata, praskiedimas, koncentracija, 8-K, ketvirtiniai, nauji V6) | Kuri grupė neša signalą? |
| AB-2 | `fund` prieš `all` | Ar rinkos požymiai padeda verslo tikslams (ar tik koduoja atranką)? |
| AB-3 | − trūkumo indikatoriai | Ar modelis mokosi iš trūkumo (atranka)? |
| AB-4 | Dydžiui neutralūs požymiai (procentiliai dydžio grupėje) | Ar signalas ≠ dydis? |
| AB-5 | Be požymių su aprėptimi < 40 % | Ar retų požymių nauda tikra? |
| AB-6 | Tik parsimoninis rinkinys (8–12 požymių) | Ar sudėtingumas pateisinamas? |
| AB-7 | − rankinės sąveikos (tik logit) | Ar sąveikos padeda? |
| AB-8 | Be 2020–2021 kohortų mokyme | Ar COVID režimas iškreipia? |

Kiekviena ablacija – vienas eksperimentas daugkartinių testų šeimoje. Ablacijos tik aiškina; pagal jas galutinis modelis **nekeičiamas**, nebent kaip nauja versija su nauju įrodymu.

## 5. Pogrupių testai

Validacijos protokolo 6 sk.:
- kainų buvimas;
- dydžio kvintiliai;
- sektorius;
- režimas (2012–16, 2017–19, 2020–21);
- istorijos ilgis;
- naujai listinguotos (< 3 m.);
- skaidytuvo kokybė.

Kiekvienam pogrupiui pateikiami: n, teigiamų skaičius, AUC / PR-AUC, Precision@K, PI ir imties žyma.

## 6. Eksperimentų biudžetas ir daugkartiniai testai

| Šeima | Tikslai | Algoritmai | Ablacijos | Etalonai | Palyginimų (Holm šeimoje) |
|---|---|---|---|---|---|
| A | 3 | 6 | 8 | ~4 | ≈ 3 × 6 × 4 = 72 pagrindiniai + 24 ablacijos |
| B | 4 | 6 | 8 | ~4 | ≈ 96 + 32 |
| C | 9 | 6 | 8 | ~6 | ≈ 324 + 72 |

- Holm taikomas kiekvienos šeimos viduje (ne tarp šeimų, nes jų sprendimai nepriklausomi).
- Biudžeto viršijimas – tik su nauju savininko patvirtinimu.
- Visi palyginimai registruojami žurnale, įskaitant nesėkmingus.

**Skaičiavimų sąnaudos:**
- GitHub Actions; ≈ 6 algoritmai × ≤ 8 konfig. × 8 testo metai × 16 tikslų;
- tikėtina 3–6 val. iš viso, padalijus į kelis paleidimus;
- mokamų API nėra.

## 7. Atkuriamumas

- Kiekvienas paleidimas registruoja:
  - kodo commit;
  - požymių ir tikslų versijas (SHA);
  - bibliotekų versijas;
  - sėklas;
  - konfigūraciją;
  - aplinką (`runner` OS).
- Išvestys saugomos `out_v6/<etapas>/` (naujas katalogas). V1–V5 rezultatai nekeičiami.
- Nedeterminizmo testas: tas pats eksperimentas du kartus → identiškos prognozės (arba skirtumas < 1e-9).

## 8. Kas NEdaroma

- Nėra mokymo šiame etape.
- Nėra galutinio holdout naudojimo derinimui.
- Nėra Financial Survival, 13F požymių ar AI sluoksnio įvesčių.
- Nėra viešų išvesčių, svetainės / Telegram pakeitimų, produkcijos ar `main` pakeitimų.
- Nėra tikimybių rodymo be kalibracijos įrodymo.
- Nėra modelio priėmimo vien pagal AUC.
