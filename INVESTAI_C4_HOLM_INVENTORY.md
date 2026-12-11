# INVESTAI C4 – Holm hipotezių inventorius (registruotas, preliminari aprėptis)

- **Data:** 2026-12-11.
- **Kodas:** `v7_pit_clean/evaluate.py` `inventory()`; mašininis failas – `out_c4/holm_inventory.json`.
- **Statusas:** registracijos juodraščio dalis (**NEUŽŠALDYTA**).
- **AB-5 no-op būsena** priklauso nuo C4 aprėpties. Galutinis inventorius perskaičiuojamas iš archyvuoto rinkinio (G3) prieš mokymą; m nesikeičia, kol inventorius ≤ 196.
- **Taisyklė:** algoritmai × {`main`, `fund_v5` (HGB, LightGBM, logit)} × 5 etalonai × {AUC, PR-AUC} + aktyvios registruotos ablacijos (AUC prieš stipriausią). **m = max(inventorius, 196)**.
- **Testas:** V6.5b sąlygomis taisyklė duoda lygiai V6.5b apskaičiuotą šeimą (196, identiški ID).

## 1. Dydis

| Tikslas | Registruota hipotezių | m (taikomas) | main | fund_v5 | ablacijos | Neįtraukti variantai |
|---|---|---|---|---|---|---|
| `hg_biz_g12_v1` | **191** | **196** | 60 | 30 | 101 | ab1_dydis (noop) × 1; ab2_all (not_applicable) × 6; ab8_no_2020_21 (noop) × 6 |
| `qv_q12_v1` | **191** | **196** | 60 | 30 | 101 | ab1_dydis (noop) × 1; ab2_all (not_applicable) × 6; ab8_no_2020_21 (noop) × 6 |

## 2. Neįtraukti variantai ir priežastys

| Tikslas | Algoritmas | Variantas | Būsena | Priežastis |
|---|---|---|---|---|
| `hg_biz_g12_v1` | logit | `ab1_dydis` | noop | požymiai ir parinktys = main |
| `hg_biz_g12_v1` | logit | `ab2_all` | not_applicable | U12: AB-2 reikalauja Yahoo rinkos požymių – C4 draudžiami |
| `hg_biz_g12_v1` | logit | `ab8_no_2020_21` | noop | išmetami metai [2020, 2021] niekada nepatenka į mokymą (E = 2) |
| `hg_biz_g12_v1` | rf | `ab2_all` | not_applicable | U12: AB-2 reikalauja Yahoo rinkos požymių – C4 draudžiami |
| `hg_biz_g12_v1` | rf | `ab8_no_2020_21` | noop | išmetami metai [2020, 2021] niekada nepatenka į mokymą (E = 2) |
| `hg_biz_g12_v1` | hgb | `ab2_all` | not_applicable | U12: AB-2 reikalauja Yahoo rinkos požymių – C4 draudžiami |
| `hg_biz_g12_v1` | hgb | `ab8_no_2020_21` | noop | išmetami metai [2020, 2021] niekada nepatenka į mokymą (E = 2) |
| `hg_biz_g12_v1` | xgb | `ab2_all` | not_applicable | U12: AB-2 reikalauja Yahoo rinkos požymių – C4 draudžiami |
| `hg_biz_g12_v1` | xgb | `ab8_no_2020_21` | noop | išmetami metai [2020, 2021] niekada nepatenka į mokymą (E = 2) |
| `hg_biz_g12_v1` | lgbm | `ab2_all` | not_applicable | U12: AB-2 reikalauja Yahoo rinkos požymių – C4 draudžiami |
| `hg_biz_g12_v1` | lgbm | `ab8_no_2020_21` | noop | išmetami metai [2020, 2021] niekada nepatenka į mokymą (E = 2) |
| `hg_biz_g12_v1` | cat | `ab2_all` | not_applicable | U12: AB-2 reikalauja Yahoo rinkos požymių – C4 draudžiami |
| `hg_biz_g12_v1` | cat | `ab8_no_2020_21` | noop | išmetami metai [2020, 2021] niekada nepatenka į mokymą (E = 2) |
| `qv_q12_v1` | logit | `ab1_dydis` | noop | požymiai ir parinktys = main |
| `qv_q12_v1` | logit | `ab2_all` | not_applicable | U12: AB-2 reikalauja Yahoo rinkos požymių – C4 draudžiami |
| `qv_q12_v1` | logit | `ab8_no_2020_21` | noop | išmetami metai [2020, 2021] niekada nepatenka į mokymą (E = 2) |
| `qv_q12_v1` | rf | `ab2_all` | not_applicable | U12: AB-2 reikalauja Yahoo rinkos požymių – C4 draudžiami |
| `qv_q12_v1` | rf | `ab8_no_2020_21` | noop | išmetami metai [2020, 2021] niekada nepatenka į mokymą (E = 2) |
| `qv_q12_v1` | hgb | `ab2_all` | not_applicable | U12: AB-2 reikalauja Yahoo rinkos požymių – C4 draudžiami |
| `qv_q12_v1` | hgb | `ab8_no_2020_21` | noop | išmetami metai [2020, 2021] niekada nepatenka į mokymą (E = 2) |
| `qv_q12_v1` | xgb | `ab2_all` | not_applicable | U12: AB-2 reikalauja Yahoo rinkos požymių – C4 draudžiami |
| `qv_q12_v1` | xgb | `ab8_no_2020_21` | noop | išmetami metai [2020, 2021] niekada nepatenka į mokymą (E = 2) |
| `qv_q12_v1` | lgbm | `ab2_all` | not_applicable | U12: AB-2 reikalauja Yahoo rinkos požymių – C4 draudžiami |
| `qv_q12_v1` | lgbm | `ab8_no_2020_21` | noop | išmetami metai [2020, 2021] niekada nepatenka į mokymą (E = 2) |
| `qv_q12_v1` | cat | `ab2_all` | not_applicable | U12: AB-2 reikalauja Yahoo rinkos požymių – C4 draudžiami |
| `qv_q12_v1` | cat | `ab8_no_2020_21` | noop | išmetami metai [2020, 2021] niekada nepatenka į mokymą (E = 2) |

## 3. Hipotezės

ID formatas: `algoritmas|variantas|etalonas|metrika`. Ablacijų etalonas – `@strongest_auc` (nustatomas vertinant). Testas – vienpusis porinis t testas per testo metus; PI – metų blokinis bootstrap 2 000. Vaidmuo: C1 / C6 – kriterijai; „family“ – tik šeimoje.

### `hg_biz_g12_v1` (191)

| # | ID | Vaidmuo |
|---|---|---|
| 1 | `logit|main|last_growth|auc` | C1 |
| 2 | `logit|main|last_growth|prauc` | C1 |
| 3 | `logit|main|accel|auc` | C1 |
| 4 | `logit|main|accel|prauc` | C1 |
| 5 | `logit|main|size|auc` | C1 |
| 6 | `logit|main|size|prauc` | C1 |
| 7 | `logit|main|pars_logit|auc` | C1 |
| 8 | `logit|main|pars_logit|prauc` | C1 |
| 9 | `logit|main|random|auc` | C1 |
| 10 | `logit|main|random|prauc` | C1 |
| 11 | `logit|fund_v5|last_growth|auc` | family |
| 12 | `logit|fund_v5|last_growth|prauc` | family |
| 13 | `logit|fund_v5|accel|auc` | family |
| 14 | `logit|fund_v5|accel|prauc` | family |
| 15 | `logit|fund_v5|size|auc` | family |
| 16 | `logit|fund_v5|size|prauc` | family |
| 17 | `logit|fund_v5|pars_logit|auc` | family |
| 18 | `logit|fund_v5|pars_logit|prauc` | family |
| 19 | `logit|fund_v5|random|auc` | family |
| 20 | `logit|fund_v5|random|prauc` | family |
| 21 | `logit|ab1_augimas|@strongest_auc|auc` | C6 |
| 22 | `logit|ab1_kokybė|@strongest_auc|auc` | C6 |
| 23 | `logit|ab1_sveikata|@strongest_auc|auc` | C6 |
| 24 | `logit|ab1_praskiedimas|@strongest_auc|auc` | C6 |
| 25 | `logit|ab1_koncentracija|@strongest_auc|auc` | C6 |
| 26 | `logit|ab1_8-K|@strongest_auc|auc` | C6 |
| 27 | `logit|ab1_ketvirtiniai|@strongest_auc|auc` | C6 |
| 28 | `logit|ab1_sąveika|@strongest_auc|auc` | C6 |
| 29 | `logit|ab1_istorija|@strongest_auc|auc` | C6 |
| 30 | `logit|ab1_new_v6|@strongest_auc|auc` | C6 |
| 31 | `logit|ab3_no_missing|@strongest_auc|auc` | family |
| 32 | `logit|ab4_size_neutral|@strongest_auc|auc` | family |
| 33 | `logit|ab5_cov40|@strongest_auc|auc` | family |
| 34 | `logit|ab6_parsimonious|@strongest_auc|auc` | family |
| 35 | `logit|ab8b_no_covid_label_windows|@strongest_auc|auc` | family |
| 36 | `logit|abf1_no_f1|@strongest_auc|auc` | family |
| 37 | `rf|main|last_growth|auc` | C1 |
| 38 | `rf|main|last_growth|prauc` | C1 |
| 39 | `rf|main|accel|auc` | C1 |
| 40 | `rf|main|accel|prauc` | C1 |
| 41 | `rf|main|size|auc` | C1 |
| 42 | `rf|main|size|prauc` | C1 |
| 43 | `rf|main|pars_logit|auc` | C1 |
| 44 | `rf|main|pars_logit|prauc` | C1 |
| 45 | `rf|main|random|auc` | C1 |
| 46 | `rf|main|random|prauc` | C1 |
| 47 | `rf|ab1_augimas|@strongest_auc|auc` | C6 |
| 48 | `rf|ab1_kokybė|@strongest_auc|auc` | C6 |
| 49 | `rf|ab1_sveikata|@strongest_auc|auc` | C6 |
| 50 | `rf|ab1_praskiedimas|@strongest_auc|auc` | C6 |
| 51 | `rf|ab1_koncentracija|@strongest_auc|auc` | C6 |
| 52 | `rf|ab1_8-K|@strongest_auc|auc` | C6 |
| 53 | `rf|ab1_ketvirtiniai|@strongest_auc|auc` | C6 |
| 54 | `rf|ab1_sąveika|@strongest_auc|auc` | C6 |
| 55 | `rf|ab1_dydis|@strongest_auc|auc` | C6 |
| 56 | `rf|ab1_istorija|@strongest_auc|auc` | C6 |
| 57 | `rf|ab1_new_v6|@strongest_auc|auc` | C6 |
| 58 | `rf|ab3_no_missing|@strongest_auc|auc` | family |
| 59 | `rf|ab4_size_neutral|@strongest_auc|auc` | family |
| 60 | `rf|ab5_cov40|@strongest_auc|auc` | family |
| 61 | `rf|ab6_parsimonious|@strongest_auc|auc` | family |
| 62 | `rf|ab8b_no_covid_label_windows|@strongest_auc|auc` | family |
| 63 | `rf|abf1_no_f1|@strongest_auc|auc` | family |
| 64 | `hgb|main|last_growth|auc` | C1 |
| 65 | `hgb|main|last_growth|prauc` | C1 |
| 66 | `hgb|main|accel|auc` | C1 |
| 67 | `hgb|main|accel|prauc` | C1 |
| 68 | `hgb|main|size|auc` | C1 |
| 69 | `hgb|main|size|prauc` | C1 |
| 70 | `hgb|main|pars_logit|auc` | C1 |
| 71 | `hgb|main|pars_logit|prauc` | C1 |
| 72 | `hgb|main|random|auc` | C1 |
| 73 | `hgb|main|random|prauc` | C1 |
| 74 | `hgb|fund_v5|last_growth|auc` | family |
| 75 | `hgb|fund_v5|last_growth|prauc` | family |
| 76 | `hgb|fund_v5|accel|auc` | family |
| 77 | `hgb|fund_v5|accel|prauc` | family |
| 78 | `hgb|fund_v5|size|auc` | family |
| 79 | `hgb|fund_v5|size|prauc` | family |
| 80 | `hgb|fund_v5|pars_logit|auc` | family |
| 81 | `hgb|fund_v5|pars_logit|prauc` | family |
| 82 | `hgb|fund_v5|random|auc` | family |
| 83 | `hgb|fund_v5|random|prauc` | family |
| 84 | `hgb|ab1_augimas|@strongest_auc|auc` | C6 |
| 85 | `hgb|ab1_kokybė|@strongest_auc|auc` | C6 |
| 86 | `hgb|ab1_sveikata|@strongest_auc|auc` | C6 |
| 87 | `hgb|ab1_praskiedimas|@strongest_auc|auc` | C6 |
| 88 | `hgb|ab1_koncentracija|@strongest_auc|auc` | C6 |
| 89 | `hgb|ab1_8-K|@strongest_auc|auc` | C6 |
| 90 | `hgb|ab1_ketvirtiniai|@strongest_auc|auc` | C6 |
| 91 | `hgb|ab1_sąveika|@strongest_auc|auc` | C6 |
| 92 | `hgb|ab1_dydis|@strongest_auc|auc` | C6 |
| 93 | `hgb|ab1_istorija|@strongest_auc|auc` | C6 |
| 94 | `hgb|ab1_new_v6|@strongest_auc|auc` | C6 |
| 95 | `hgb|ab3_no_missing|@strongest_auc|auc` | family |
| 96 | `hgb|ab4_size_neutral|@strongest_auc|auc` | family |
| 97 | `hgb|ab5_cov40|@strongest_auc|auc` | family |
| 98 | `hgb|ab6_parsimonious|@strongest_auc|auc` | family |
| 99 | `hgb|ab8b_no_covid_label_windows|@strongest_auc|auc` | family |
| 100 | `hgb|abf1_no_f1|@strongest_auc|auc` | family |
| 101 | `xgb|main|last_growth|auc` | C1 |
| 102 | `xgb|main|last_growth|prauc` | C1 |
| 103 | `xgb|main|accel|auc` | C1 |
| 104 | `xgb|main|accel|prauc` | C1 |
| 105 | `xgb|main|size|auc` | C1 |
| 106 | `xgb|main|size|prauc` | C1 |
| 107 | `xgb|main|pars_logit|auc` | C1 |
| 108 | `xgb|main|pars_logit|prauc` | C1 |
| 109 | `xgb|main|random|auc` | C1 |
| 110 | `xgb|main|random|prauc` | C1 |
| 111 | `xgb|ab1_augimas|@strongest_auc|auc` | C6 |
| 112 | `xgb|ab1_kokybė|@strongest_auc|auc` | C6 |
| 113 | `xgb|ab1_sveikata|@strongest_auc|auc` | C6 |
| 114 | `xgb|ab1_praskiedimas|@strongest_auc|auc` | C6 |
| 115 | `xgb|ab1_koncentracija|@strongest_auc|auc` | C6 |
| 116 | `xgb|ab1_8-K|@strongest_auc|auc` | C6 |
| 117 | `xgb|ab1_ketvirtiniai|@strongest_auc|auc` | C6 |
| 118 | `xgb|ab1_sąveika|@strongest_auc|auc` | C6 |
| 119 | `xgb|ab1_dydis|@strongest_auc|auc` | C6 |
| 120 | `xgb|ab1_istorija|@strongest_auc|auc` | C6 |
| 121 | `xgb|ab1_new_v6|@strongest_auc|auc` | C6 |
| 122 | `xgb|ab3_no_missing|@strongest_auc|auc` | family |
| 123 | `xgb|ab4_size_neutral|@strongest_auc|auc` | family |
| 124 | `xgb|ab5_cov40|@strongest_auc|auc` | family |
| 125 | `xgb|ab6_parsimonious|@strongest_auc|auc` | family |
| 126 | `xgb|ab8b_no_covid_label_windows|@strongest_auc|auc` | family |
| 127 | `xgb|abf1_no_f1|@strongest_auc|auc` | family |
| 128 | `lgbm|main|last_growth|auc` | C1 |
| 129 | `lgbm|main|last_growth|prauc` | C1 |
| 130 | `lgbm|main|accel|auc` | C1 |
| 131 | `lgbm|main|accel|prauc` | C1 |
| 132 | `lgbm|main|size|auc` | C1 |
| 133 | `lgbm|main|size|prauc` | C1 |
| 134 | `lgbm|main|pars_logit|auc` | C1 |
| 135 | `lgbm|main|pars_logit|prauc` | C1 |
| 136 | `lgbm|main|random|auc` | C1 |
| 137 | `lgbm|main|random|prauc` | C1 |
| 138 | `lgbm|fund_v5|last_growth|auc` | family |
| 139 | `lgbm|fund_v5|last_growth|prauc` | family |
| 140 | `lgbm|fund_v5|accel|auc` | family |
| 141 | `lgbm|fund_v5|accel|prauc` | family |
| 142 | `lgbm|fund_v5|size|auc` | family |
| 143 | `lgbm|fund_v5|size|prauc` | family |
| 144 | `lgbm|fund_v5|pars_logit|auc` | family |
| 145 | `lgbm|fund_v5|pars_logit|prauc` | family |
| 146 | `lgbm|fund_v5|random|auc` | family |
| 147 | `lgbm|fund_v5|random|prauc` | family |
| 148 | `lgbm|ab1_augimas|@strongest_auc|auc` | C6 |
| 149 | `lgbm|ab1_kokybė|@strongest_auc|auc` | C6 |
| 150 | `lgbm|ab1_sveikata|@strongest_auc|auc` | C6 |
| 151 | `lgbm|ab1_praskiedimas|@strongest_auc|auc` | C6 |
| 152 | `lgbm|ab1_koncentracija|@strongest_auc|auc` | C6 |
| 153 | `lgbm|ab1_8-K|@strongest_auc|auc` | C6 |
| 154 | `lgbm|ab1_ketvirtiniai|@strongest_auc|auc` | C6 |
| 155 | `lgbm|ab1_sąveika|@strongest_auc|auc` | C6 |
| 156 | `lgbm|ab1_dydis|@strongest_auc|auc` | C6 |
| 157 | `lgbm|ab1_istorija|@strongest_auc|auc` | C6 |
| 158 | `lgbm|ab1_new_v6|@strongest_auc|auc` | C6 |
| 159 | `lgbm|ab3_no_missing|@strongest_auc|auc` | family |
| 160 | `lgbm|ab4_size_neutral|@strongest_auc|auc` | family |
| 161 | `lgbm|ab5_cov40|@strongest_auc|auc` | family |
| 162 | `lgbm|ab6_parsimonious|@strongest_auc|auc` | family |
| 163 | `lgbm|ab8b_no_covid_label_windows|@strongest_auc|auc` | family |
| 164 | `lgbm|abf1_no_f1|@strongest_auc|auc` | family |
| 165 | `cat|main|last_growth|auc` | C1 |
| 166 | `cat|main|last_growth|prauc` | C1 |
| 167 | `cat|main|accel|auc` | C1 |
| 168 | `cat|main|accel|prauc` | C1 |
| 169 | `cat|main|size|auc` | C1 |
| 170 | `cat|main|size|prauc` | C1 |
| 171 | `cat|main|pars_logit|auc` | C1 |
| 172 | `cat|main|pars_logit|prauc` | C1 |
| 173 | `cat|main|random|auc` | C1 |
| 174 | `cat|main|random|prauc` | C1 |
| 175 | `cat|ab1_augimas|@strongest_auc|auc` | C6 |
| 176 | `cat|ab1_kokybė|@strongest_auc|auc` | C6 |
| 177 | `cat|ab1_sveikata|@strongest_auc|auc` | C6 |
| 178 | `cat|ab1_praskiedimas|@strongest_auc|auc` | C6 |
| 179 | `cat|ab1_koncentracija|@strongest_auc|auc` | C6 |
| 180 | `cat|ab1_8-K|@strongest_auc|auc` | C6 |
| 181 | `cat|ab1_ketvirtiniai|@strongest_auc|auc` | C6 |
| 182 | `cat|ab1_sąveika|@strongest_auc|auc` | C6 |
| 183 | `cat|ab1_dydis|@strongest_auc|auc` | C6 |
| 184 | `cat|ab1_istorija|@strongest_auc|auc` | C6 |
| 185 | `cat|ab1_new_v6|@strongest_auc|auc` | C6 |
| 186 | `cat|ab3_no_missing|@strongest_auc|auc` | family |
| 187 | `cat|ab4_size_neutral|@strongest_auc|auc` | family |
| 188 | `cat|ab5_cov40|@strongest_auc|auc` | family |
| 189 | `cat|ab6_parsimonious|@strongest_auc|auc` | family |
| 190 | `cat|ab8b_no_covid_label_windows|@strongest_auc|auc` | family |
| 191 | `cat|abf1_no_f1|@strongest_auc|auc` | family |

### `qv_q12_v1` (191)

| # | ID | Vaidmuo |
|---|---|---|
| 1 | `logit|main|quality_rule|auc` | C1 |
| 2 | `logit|main|quality_rule|prauc` | C1 |
| 3 | `logit|main|fcf_margin_rule|auc` | C1 |
| 4 | `logit|main|fcf_margin_rule|prauc` | C1 |
| 5 | `logit|main|piotroski|auc` | C1 |
| 6 | `logit|main|piotroski|prauc` | C1 |
| 7 | `logit|main|pars_logit|auc` | C1 |
| 8 | `logit|main|pars_logit|prauc` | C1 |
| 9 | `logit|main|random|auc` | C1 |
| 10 | `logit|main|random|prauc` | C1 |
| 11 | `logit|fund_v5|quality_rule|auc` | family |
| 12 | `logit|fund_v5|quality_rule|prauc` | family |
| 13 | `logit|fund_v5|fcf_margin_rule|auc` | family |
| 14 | `logit|fund_v5|fcf_margin_rule|prauc` | family |
| 15 | `logit|fund_v5|piotroski|auc` | family |
| 16 | `logit|fund_v5|piotroski|prauc` | family |
| 17 | `logit|fund_v5|pars_logit|auc` | family |
| 18 | `logit|fund_v5|pars_logit|prauc` | family |
| 19 | `logit|fund_v5|random|auc` | family |
| 20 | `logit|fund_v5|random|prauc` | family |
| 21 | `logit|ab1_augimas|@strongest_auc|auc` | C6 |
| 22 | `logit|ab1_kokybė|@strongest_auc|auc` | C6 |
| 23 | `logit|ab1_sveikata|@strongest_auc|auc` | C6 |
| 24 | `logit|ab1_praskiedimas|@strongest_auc|auc` | C6 |
| 25 | `logit|ab1_koncentracija|@strongest_auc|auc` | C6 |
| 26 | `logit|ab1_8-K|@strongest_auc|auc` | C6 |
| 27 | `logit|ab1_ketvirtiniai|@strongest_auc|auc` | C6 |
| 28 | `logit|ab1_sąveika|@strongest_auc|auc` | C6 |
| 29 | `logit|ab1_istorija|@strongest_auc|auc` | C6 |
| 30 | `logit|ab1_new_v6|@strongest_auc|auc` | C6 |
| 31 | `logit|ab3_no_missing|@strongest_auc|auc` | family |
| 32 | `logit|ab4_size_neutral|@strongest_auc|auc` | family |
| 33 | `logit|ab5_cov40|@strongest_auc|auc` | family |
| 34 | `logit|ab6_parsimonious|@strongest_auc|auc` | family |
| 35 | `logit|ab8b_no_covid_label_windows|@strongest_auc|auc` | family |
| 36 | `logit|abf1_no_f1|@strongest_auc|auc` | family |
| 37 | `rf|main|quality_rule|auc` | C1 |
| 38 | `rf|main|quality_rule|prauc` | C1 |
| 39 | `rf|main|fcf_margin_rule|auc` | C1 |
| 40 | `rf|main|fcf_margin_rule|prauc` | C1 |
| 41 | `rf|main|piotroski|auc` | C1 |
| 42 | `rf|main|piotroski|prauc` | C1 |
| 43 | `rf|main|pars_logit|auc` | C1 |
| 44 | `rf|main|pars_logit|prauc` | C1 |
| 45 | `rf|main|random|auc` | C1 |
| 46 | `rf|main|random|prauc` | C1 |
| 47 | `rf|ab1_augimas|@strongest_auc|auc` | C6 |
| 48 | `rf|ab1_kokybė|@strongest_auc|auc` | C6 |
| 49 | `rf|ab1_sveikata|@strongest_auc|auc` | C6 |
| 50 | `rf|ab1_praskiedimas|@strongest_auc|auc` | C6 |
| 51 | `rf|ab1_koncentracija|@strongest_auc|auc` | C6 |
| 52 | `rf|ab1_8-K|@strongest_auc|auc` | C6 |
| 53 | `rf|ab1_ketvirtiniai|@strongest_auc|auc` | C6 |
| 54 | `rf|ab1_sąveika|@strongest_auc|auc` | C6 |
| 55 | `rf|ab1_dydis|@strongest_auc|auc` | C6 |
| 56 | `rf|ab1_istorija|@strongest_auc|auc` | C6 |
| 57 | `rf|ab1_new_v6|@strongest_auc|auc` | C6 |
| 58 | `rf|ab3_no_missing|@strongest_auc|auc` | family |
| 59 | `rf|ab4_size_neutral|@strongest_auc|auc` | family |
| 60 | `rf|ab5_cov40|@strongest_auc|auc` | family |
| 61 | `rf|ab6_parsimonious|@strongest_auc|auc` | family |
| 62 | `rf|ab8b_no_covid_label_windows|@strongest_auc|auc` | family |
| 63 | `rf|abf1_no_f1|@strongest_auc|auc` | family |
| 64 | `hgb|main|quality_rule|auc` | C1 |
| 65 | `hgb|main|quality_rule|prauc` | C1 |
| 66 | `hgb|main|fcf_margin_rule|auc` | C1 |
| 67 | `hgb|main|fcf_margin_rule|prauc` | C1 |
| 68 | `hgb|main|piotroski|auc` | C1 |
| 69 | `hgb|main|piotroski|prauc` | C1 |
| 70 | `hgb|main|pars_logit|auc` | C1 |
| 71 | `hgb|main|pars_logit|prauc` | C1 |
| 72 | `hgb|main|random|auc` | C1 |
| 73 | `hgb|main|random|prauc` | C1 |
| 74 | `hgb|fund_v5|quality_rule|auc` | family |
| 75 | `hgb|fund_v5|quality_rule|prauc` | family |
| 76 | `hgb|fund_v5|fcf_margin_rule|auc` | family |
| 77 | `hgb|fund_v5|fcf_margin_rule|prauc` | family |
| 78 | `hgb|fund_v5|piotroski|auc` | family |
| 79 | `hgb|fund_v5|piotroski|prauc` | family |
| 80 | `hgb|fund_v5|pars_logit|auc` | family |
| 81 | `hgb|fund_v5|pars_logit|prauc` | family |
| 82 | `hgb|fund_v5|random|auc` | family |
| 83 | `hgb|fund_v5|random|prauc` | family |
| 84 | `hgb|ab1_augimas|@strongest_auc|auc` | C6 |
| 85 | `hgb|ab1_kokybė|@strongest_auc|auc` | C6 |
| 86 | `hgb|ab1_sveikata|@strongest_auc|auc` | C6 |
| 87 | `hgb|ab1_praskiedimas|@strongest_auc|auc` | C6 |
| 88 | `hgb|ab1_koncentracija|@strongest_auc|auc` | C6 |
| 89 | `hgb|ab1_8-K|@strongest_auc|auc` | C6 |
| 90 | `hgb|ab1_ketvirtiniai|@strongest_auc|auc` | C6 |
| 91 | `hgb|ab1_sąveika|@strongest_auc|auc` | C6 |
| 92 | `hgb|ab1_dydis|@strongest_auc|auc` | C6 |
| 93 | `hgb|ab1_istorija|@strongest_auc|auc` | C6 |
| 94 | `hgb|ab1_new_v6|@strongest_auc|auc` | C6 |
| 95 | `hgb|ab3_no_missing|@strongest_auc|auc` | family |
| 96 | `hgb|ab4_size_neutral|@strongest_auc|auc` | family |
| 97 | `hgb|ab5_cov40|@strongest_auc|auc` | family |
| 98 | `hgb|ab6_parsimonious|@strongest_auc|auc` | family |
| 99 | `hgb|ab8b_no_covid_label_windows|@strongest_auc|auc` | family |
| 100 | `hgb|abf1_no_f1|@strongest_auc|auc` | family |
| 101 | `xgb|main|quality_rule|auc` | C1 |
| 102 | `xgb|main|quality_rule|prauc` | C1 |
| 103 | `xgb|main|fcf_margin_rule|auc` | C1 |
| 104 | `xgb|main|fcf_margin_rule|prauc` | C1 |
| 105 | `xgb|main|piotroski|auc` | C1 |
| 106 | `xgb|main|piotroski|prauc` | C1 |
| 107 | `xgb|main|pars_logit|auc` | C1 |
| 108 | `xgb|main|pars_logit|prauc` | C1 |
| 109 | `xgb|main|random|auc` | C1 |
| 110 | `xgb|main|random|prauc` | C1 |
| 111 | `xgb|ab1_augimas|@strongest_auc|auc` | C6 |
| 112 | `xgb|ab1_kokybė|@strongest_auc|auc` | C6 |
| 113 | `xgb|ab1_sveikata|@strongest_auc|auc` | C6 |
| 114 | `xgb|ab1_praskiedimas|@strongest_auc|auc` | C6 |
| 115 | `xgb|ab1_koncentracija|@strongest_auc|auc` | C6 |
| 116 | `xgb|ab1_8-K|@strongest_auc|auc` | C6 |
| 117 | `xgb|ab1_ketvirtiniai|@strongest_auc|auc` | C6 |
| 118 | `xgb|ab1_sąveika|@strongest_auc|auc` | C6 |
| 119 | `xgb|ab1_dydis|@strongest_auc|auc` | C6 |
| 120 | `xgb|ab1_istorija|@strongest_auc|auc` | C6 |
| 121 | `xgb|ab1_new_v6|@strongest_auc|auc` | C6 |
| 122 | `xgb|ab3_no_missing|@strongest_auc|auc` | family |
| 123 | `xgb|ab4_size_neutral|@strongest_auc|auc` | family |
| 124 | `xgb|ab5_cov40|@strongest_auc|auc` | family |
| 125 | `xgb|ab6_parsimonious|@strongest_auc|auc` | family |
| 126 | `xgb|ab8b_no_covid_label_windows|@strongest_auc|auc` | family |
| 127 | `xgb|abf1_no_f1|@strongest_auc|auc` | family |
| 128 | `lgbm|main|quality_rule|auc` | C1 |
| 129 | `lgbm|main|quality_rule|prauc` | C1 |
| 130 | `lgbm|main|fcf_margin_rule|auc` | C1 |
| 131 | `lgbm|main|fcf_margin_rule|prauc` | C1 |
| 132 | `lgbm|main|piotroski|auc` | C1 |
| 133 | `lgbm|main|piotroski|prauc` | C1 |
| 134 | `lgbm|main|pars_logit|auc` | C1 |
| 135 | `lgbm|main|pars_logit|prauc` | C1 |
| 136 | `lgbm|main|random|auc` | C1 |
| 137 | `lgbm|main|random|prauc` | C1 |
| 138 | `lgbm|fund_v5|quality_rule|auc` | family |
| 139 | `lgbm|fund_v5|quality_rule|prauc` | family |
| 140 | `lgbm|fund_v5|fcf_margin_rule|auc` | family |
| 141 | `lgbm|fund_v5|fcf_margin_rule|prauc` | family |
| 142 | `lgbm|fund_v5|piotroski|auc` | family |
| 143 | `lgbm|fund_v5|piotroski|prauc` | family |
| 144 | `lgbm|fund_v5|pars_logit|auc` | family |
| 145 | `lgbm|fund_v5|pars_logit|prauc` | family |
| 146 | `lgbm|fund_v5|random|auc` | family |
| 147 | `lgbm|fund_v5|random|prauc` | family |
| 148 | `lgbm|ab1_augimas|@strongest_auc|auc` | C6 |
| 149 | `lgbm|ab1_kokybė|@strongest_auc|auc` | C6 |
| 150 | `lgbm|ab1_sveikata|@strongest_auc|auc` | C6 |
| 151 | `lgbm|ab1_praskiedimas|@strongest_auc|auc` | C6 |
| 152 | `lgbm|ab1_koncentracija|@strongest_auc|auc` | C6 |
| 153 | `lgbm|ab1_8-K|@strongest_auc|auc` | C6 |
| 154 | `lgbm|ab1_ketvirtiniai|@strongest_auc|auc` | C6 |
| 155 | `lgbm|ab1_sąveika|@strongest_auc|auc` | C6 |
| 156 | `lgbm|ab1_dydis|@strongest_auc|auc` | C6 |
| 157 | `lgbm|ab1_istorija|@strongest_auc|auc` | C6 |
| 158 | `lgbm|ab1_new_v6|@strongest_auc|auc` | C6 |
| 159 | `lgbm|ab3_no_missing|@strongest_auc|auc` | family |
| 160 | `lgbm|ab4_size_neutral|@strongest_auc|auc` | family |
| 161 | `lgbm|ab5_cov40|@strongest_auc|auc` | family |
| 162 | `lgbm|ab6_parsimonious|@strongest_auc|auc` | family |
| 163 | `lgbm|ab8b_no_covid_label_windows|@strongest_auc|auc` | family |
| 164 | `lgbm|abf1_no_f1|@strongest_auc|auc` | family |
| 165 | `cat|main|quality_rule|auc` | C1 |
| 166 | `cat|main|quality_rule|prauc` | C1 |
| 167 | `cat|main|fcf_margin_rule|auc` | C1 |
| 168 | `cat|main|fcf_margin_rule|prauc` | C1 |
| 169 | `cat|main|piotroski|auc` | C1 |
| 170 | `cat|main|piotroski|prauc` | C1 |
| 171 | `cat|main|pars_logit|auc` | C1 |
| 172 | `cat|main|pars_logit|prauc` | C1 |
| 173 | `cat|main|random|auc` | C1 |
| 174 | `cat|main|random|prauc` | C1 |
| 175 | `cat|ab1_augimas|@strongest_auc|auc` | C6 |
| 176 | `cat|ab1_kokybė|@strongest_auc|auc` | C6 |
| 177 | `cat|ab1_sveikata|@strongest_auc|auc` | C6 |
| 178 | `cat|ab1_praskiedimas|@strongest_auc|auc` | C6 |
| 179 | `cat|ab1_koncentracija|@strongest_auc|auc` | C6 |
| 180 | `cat|ab1_8-K|@strongest_auc|auc` | C6 |
| 181 | `cat|ab1_ketvirtiniai|@strongest_auc|auc` | C6 |
| 182 | `cat|ab1_sąveika|@strongest_auc|auc` | C6 |
| 183 | `cat|ab1_dydis|@strongest_auc|auc` | C6 |
| 184 | `cat|ab1_istorija|@strongest_auc|auc` | C6 |
| 185 | `cat|ab1_new_v6|@strongest_auc|auc` | C6 |
| 186 | `cat|ab3_no_missing|@strongest_auc|auc` | family |
| 187 | `cat|ab4_size_neutral|@strongest_auc|auc` | family |
| 188 | `cat|ab5_cov40|@strongest_auc|auc` | family |
| 189 | `cat|ab6_parsimonious|@strongest_auc|auc` | family |
| 190 | `cat|ab8b_no_covid_label_windows|@strongest_auc|auc` | family |
| 191 | `cat|abf1_no_f1|@strongest_auc|auc` | family |

