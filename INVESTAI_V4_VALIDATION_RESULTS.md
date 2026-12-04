# InvestAI V4 – validavimo rezultatai

Paleidimas: 2026-12-04T19:43:22+00:00 · duomenų versija `v4-e4f9cb507f54bffe-bfd4e281` · kodas `6441e82` · registracija `cdc9ac091a2c979b` · būsena **ok**

## Sprendimas pagal iš anksto užregistruotus kriterijus (tiriamasis lygis, 2017–2021)

**Dydžiui neutralus pranašumas NEĮRODYTAS: neįvykdyti C2, C3, C4, C5, C6.**

| Kriterijus | Įvykdyta | Reikšmė |
|---|---|---|
| C1: SN_AUC skirtumas vs dydis, 95 % PI > 0 | ✅ | 0,092 [0,038; 0,141] |
| C2: WG_P30 skirtumas vs dydis, 95 % PI > 0 | ❌ | 5,5 % [0,0 %; 10,7 %] |
| C3: ≥ 4/5 metų geriau ir SN_AUC > 0,5 kasmet | ❌ | {'years_wg_p30_better': 2, 'sn_auc_by_year': {2017: 0.6736, 2018: 0.6193, 2019: 0.6669, 2020: 0.4765, 2021: 0.5949}} |
| C4: Nuosmukis ≤ dydis − 10 p. p. ir ≤ IWM − 15 p. p. | ❌ | {'mdd_model': -0.6361, 'mdd_size': -0.4411, 'mdd_iwm': -0.3229} |
| C5: Grynoji CAGR > dydis ir > IWM | ❌ | {'cagr_model': -0.0006, 'cagr_size': 0.0114, 'cagr_iwm': 0.0403} |
| C6: Su likvidumo filtru vis dar geriau | ❌ | {'wg_p30_model': 0.08, 'wg_p30_size': 0.06, 'cagr_model': 0.0414, 'cagr_size': 0.0892} |

Šie metai jau buvo matyti V3 metu, todėl net teigiamas rezultatas čia yra tik tiriamasis. Patvirtinamasis testas – 2023-12-31 kohorta (vertinama po 2027-01-05).

## 3× per 36 mėn.

| Metodas | AUC | SN_AUC (dydžio grupių viduje) | P@30 | WG_P30 | WG_P10 | Top 10 % grupėje | Recall | ρ su dydžiu |
|---|---|---|---|---|---|---|---|---|
| Size-Neutral Ranker (HGB, B) – PIRMINIS | 0,575 | **0,601** | 8,0 % | 8,0 % | 14,0 % | 9,3 % | 15,3 % | -0,339 |
| Logit, B | 0,595 | **0,597** | 10,0 % | 10,0 % | 8,0 % | 8,4 % | 13,9 % | -0,224 |
| Random Forest, B | 0,628 | **0,635** | 8,7 % | 10,0 % | 10,0 % | 9,3 % | 15,3 % | -0,400 |
| XGBoost, B | 0,594 | **0,608** | 8,0 % | 10,0 % | 10,0 % | 9,7 % | 16,1 % | -0,372 |
| LightGBM, B | 0,564 | **0,606** | 10,0 % | 10,7 % | 12,0 % | 9,1 % | 15,0 % | -0,299 |
| CatBoost, B | 0,576 | **0,613** | 12,0 % | 13,3 % | 14,0 % | 9,5 % | 15,7 % | -0,334 |
| HGB, A (be log_mcap) | 0,591 | **0,583** | 9,3 % | 10,0 % | 14,0 % | 9,7 % | 16,1 % | -0,378 |
| Logit, A | 0,622 | **0,575** | 10,0 % | 8,7 % | 6,0 % | 6,9 % | 11,4 % | -0,338 |
| HGB, rezidualizuota | 0,612 | **0,609** | 8,0 % | 12,7 % | 12,0 % | 9,1 % | 15,0 % | -0,333 |
| Logit, rezidualizuota | 0,611 | **0,586** | 8,7 % | 10,0 % | 6,0 % | 8,0 % | 13,2 % | -0,162 |
| V3 HGB (su dydžiu) | 0,615 | **0,593** | 12,0 % | 10,7 % | 14,0 % | 9,2 % | 15,2 % | -0,449 |
| Dydžio taisyklė | 0,623 | **0,498** | 9,3 % | 4,7 % | 2,0 % | 6,1 % | 10,1 % | -1,000 |
| Momentum | 0,429 | **0,480** | 14,0 % | 9,3 % | 12,0 % | 9,4 % | 15,5 % | 0,210 |
| Kokybė | 0,431 | **0,459** | 5,3 % | 6,7 % | 8,0 % | 4,9 % | 8,1 % | 0,445 |
| Atsitiktinė | 0,474 | **0,480** | 6,7 % | 5,3 % | 4,0 % | 4,9 % | 8,1 % | – |

Teigiamų dažnis: 6,1 %; mokymas / testas: 2017: 2012–2014 (1465), 2018: 2012–2015 (1658), 2019: 2012–2016 (1804), 2020: 2012–2017 (1984), 2021: 2012–2018 (2236)

**Palyginimai (bootstrap 95 % PI, vienpusė p):**

| Palyginimas | SN_AUC skirtumas | WG_P30 skirtumas | P@30 skirtumas | Metai WG_P30 geriau |
|---|---|---|---|---|
| sn_hgb_B_vs_size | 0,092 [0,038; 0,141] (p=0,001) | 5,5 % [0,0 %; 10,7 %] | -0,6 % [-6,7 %; 5,3 %] | 2/5 |
| sn_logit_B_vs_size | 0,089 [0,034; 0,141] (p=0,000) | 5,5 % [0,0 %; 11,3 %] | 1,7 % [-4,7 %; 8,0 %] | 4/5 |
| sn_rf_B_vs_size | 0,127 [0,077; 0,173] (p=0,000) | 6,4 % [0,7 %; 12,0 %] | 0,5 % [-6,0 %; 6,7 %] | 3/5 |
| sn_xgb_B_vs_size | 0,099 [0,045; 0,148] (p=0,000) | 6,2 % [0,7 %; 11,3 %] | 0,2 % [-6,0 %; 6,7 %] | 2/5 |
| sn_lgbm_B_vs_size | 0,097 [0,046; 0,145] (p=0,000) | 7,5 % [1,3 %; 13,3 %] | 0,9 % [-5,3 %; 8,0 %] | 2/5 |
| sn_cat_B_vs_size | 0,104 [0,050; 0,153] (p=0,000) | 9,3 % [3,3 %; 15,3 %] | 3,2 % [-4,0 %; 10,0 %] | 3/5 |
| A_hgb_vs_size | 0,074 [0,020; 0,127] (p=0,003) | 6,6 % [0,7 %; 12,0 %] | 0,8 % [-5,3 %; 7,3 %] | 1/5 |
| A_logit_vs_size | 0,067 [0,012; 0,118] (p=0,008) | 4,7 % [-0,7 %; 10,7 %] | 0,9 % [-5,3 %; 6,7 %] | 3/5 |
| R_hgb_vs_size | 0,101 [0,047; 0,154] (p=0,000) | 8,0 % [2,0 %; 13,3 %] | 0,0 % [-6,0 %; 6,0 %] | 2/5 |
| R_logit_vs_size | 0,077 [0,021; 0,131] (p=0,002) | 5,3 % [0,0 %; 10,7 %] | 0,2 % [-6,0 %; 6,0 %] | 3/5 |
| v3_hgb_vs_size | 0,085 [0,031; 0,135] (p=0,000) | 7,0 % [0,7 %; 12,7 %] | 2,3 % [-4,0 %; 9,3 %] | 2/5 |
| momentum_vs_size | -0,018 [-0,076; 0,040] (p=0,739) | 6,3 % [1,3 %; 11,3 %] | 5,2 % [-2,0 %; 11,3 %] | 3/5 |
| quality_vs_size | -0,036 [-0,093; 0,020] (p=0,898) | 2,8 % [-2,0 %; 8,0 %] | -2,7 % [-8,7 %; 3,3 %] | 2/5 |
| random_vs_size | -0,025 [-0,071; 0,023] (p=0,851) | 1,4 % [-3,3 %; 6,0 %] | -1,9 % [-8,7 %; 4,0 %] | 2/5 |
| sn_hgb_B_vs_momentum | 0,111 [0,064; 0,157] (p=0,000) | -0,8 % [-6,7 %; 5,3 %] | -5,8 % [-12,7 %; 1,3 %] | 2/5 |
| sn_hgb_B_vs_quality | 0,128 [0,066; 0,186] (p=0,000) | 2,8 % [-3,3 %; 8,7 %] | 2,0 % [-4,0 %; 8,0 %] | 2/5 |
| sn_hgb_B_vs_random | 0,116 [0,071; 0,164] (p=0,000) | 4,2 % [-1,3 %; 10,0 %] | 1,3 % [-4,7 %; 7,3 %] | 2/5 |

**Pirminis modelis pagal dydžio kvintilį** (0 = mažiausios):

| Kvintilis | n | Teigiamų | AUC | P@10 |
|---|---|---|---|---|
| 0 | 1832 | 9,1 % | 0,529 | 2,0 % |
| 1 | 1828 | 8,1 % | 0,528 | 14,0 % |
| 2 | 1827 | 6,2 % | 0,590 | 10,0 % |
| 3 | 1830 | 3,8 % | 0,591 | 12,0 % |
| 4 | 1830 | 3,1 % | 0,764 | 14,0 % |

**Pagal absoliutų dydį:**

| Grupė | n | Teigiamų | AUC | P@10 |
|---|---|---|---|---|
| < 100 mln. | 812 | 10,0 % | 0,527 | 4,0 % |
| 100–300 mln. | 1015 | 8,3 % | 0,523 | 4,0 % |
| 0,3–1 mlrd. | 1619 | 8,3 % | 0,526 | 14,0 % |
| 1–2 mlrd. | 1136 | 8,2 % | 0,567 | 12,0 % |
| 2–10 mlrd. | 2572 | 3,7 % | 0,602 | 8,0 % |
| > 10 mlrd. | 1993 | 3,3 % | 0,713 | 12,0 % |

**Pagal metus:**

| Metai | n | SN_AUC | WG_P30 | P@30 | Dydžio WG_P30 |
|---|---|---|---|---|---|
| 2017 | 1465 | 0,674 | 16,7 % | 16,7 % | 10,0 % |
| 2018 | 1658 | 0,619 | 23,3 % | 20,0 % | 0,0 % |
| 2019 | 1804 | 0,667 | 0,0 % | 0,0 % | 3,3 % |
| 2020 | 1984 | 0,476 | 0,0 % | 0,0 % | 6,7 % |
| 2021 | 2236 | 0,595 | 0,0 % | 3,3 % | 3,3 % |

## 5× per 36 mėn.

| Metodas | AUC | SN_AUC (dydžio grupių viduje) | P@30 | WG_P30 | WG_P10 | Top 10 % grupėje | Recall | ρ su dydžiu |
|---|---|---|---|---|---|---|---|---|
| Size-Neutral Ranker (HGB, B) – PIRMINIS | 0,572 | **0,667** | 4,7 % | 4,0 % | 8,0 % | 3,3 % | 18,2 % | -0,242 |
| Logit, B | 0,517 | **0,603** | 6,7 % | 6,0 % | 2,0 % | 4,0 % | 22,4 % | -0,067 |
| Random Forest, B | 0,686 | **0,701** | 5,3 % | 4,0 % | 4,0 % | 3,6 % | 20,0 % | -0,292 |
| XGBoost, B | 0,578 | **0,650** | 5,3 % | 6,0 % | 0,0 % | 3,7 % | 20,6 % | -0,298 |
| LightGBM, B | 0,607 | **0,669** | 6,0 % | 6,7 % | 2,0 % | 3,8 % | 21,2 % | -0,294 |
| CatBoost, B | 0,573 | **0,652** | 10,0 % | 7,3 % | 4,0 % | 3,5 % | 19,4 % | -0,240 |
| HGB, A (be log_mcap) | 0,609 | **0,672** | 7,3 % | 6,7 % | 6,0 % | 3,9 % | 21,8 % | -0,298 |
| Logit, A | 0,531 | **0,576** | 6,0 % | 2,7 % | 0,0 % | 3,2 % | 17,6 % | -0,184 |
| HGB, rezidualizuota | 0,579 | **0,711** | 6,7 % | 4,0 % | 8,0 % | 3,5 % | 19,4 % | -0,221 |
| Logit, rezidualizuota | 0,496 | **0,572** | 5,3 % | 2,7 % | 0,0 % | 3,1 % | 17,0 % | -0,060 |
| V3 HGB (su dydžiu) | 0,590 | **0,651** | 6,0 % | 2,7 % | 0,0 % | 3,1 % | 17,0 % | -0,334 |
| Dydžio taisyklė | 0,711 | **0,472** | 4,0 % | 0,7 % | 0,0 % | 1,6 % | 9,1 % | -1,000 |
| Momentum | 0,403 | **0,497** | 7,3 % | 5,3 % | 8,0 % | 3,3 % | 18,2 % | 0,210 |
| Kokybė | 0,320 | **0,380** | 0,0 % | 0,0 % | 0,0 % | 1,0 % | 5,5 % | 0,445 |
| Atsitiktinė | 0,498 | **0,485** | 2,0 % | 2,0 % | 2,0 % | 1,5 % | 8,5 % | – |

Teigiamų dažnis: 1,8 %; mokymas / testas: 2017: 2012–2014 (1465), 2018: 2012–2015 (1658), 2019: 2012–2016 (1804), 2020: 2012–2017 (1984), 2021: 2012–2018 (2236)

**Palyginimai (bootstrap 95 % PI, vienpusė p):**

| Palyginimas | SN_AUC skirtumas | WG_P30 skirtumas | P@30 skirtumas | Metai WG_P30 geriau |
|---|---|---|---|---|
| sn_hgb_B_vs_size | 0,156 [0,067; 0,233] (p=0,000) | 3,9 % [0,0 %; 8,0 %] | 1,2 % [-3,3 %; 5,3 %] | 2/5 |
| sn_logit_B_vs_size | 0,109 [0,024; 0,184] (p=0,005) | 4,8 % [1,3 %; 8,7 %] | 2,8 % [-2,7 %; 8,0 %] | 3/5 |
| sn_rf_B_vs_size | 0,190 [0,109; 0,267] (p=0,000) | 3,4 % [0,0 %; 7,3 %] | 1,5 % [-3,3 %; 6,7 %] | 2/5 |
| sn_xgb_B_vs_size | 0,145 [0,062; 0,218] (p=0,000) | 5,2 % [1,3 %; 9,3 %] | 2,0 % [-2,0 %; 6,7 %] | 2/5 |
| sn_lgbm_B_vs_size | 0,163 [0,077; 0,238] (p=0,000) | 5,2 % [1,3 %; 9,3 %] | 1,9 % [-2,7 %; 6,0 %] | 2/5 |
| sn_cat_B_vs_size | 0,147 [0,065; 0,224] (p=0,000) | 6,4 % [2,7 %; 10,7 %] | 6,1 % [0,7 %; 11,3 %] | 3/5 |
| A_hgb_vs_size | 0,169 [0,085; 0,236] (p=0,000) | 5,4 % [1,3 %; 9,3 %] | 3,4 % [-1,3 %; 8,7 %] | 3/5 |
| A_logit_vs_size | 0,069 [-0,022; 0,150] (p=0,062) | 1,5 % [-1,3 %; 4,0 %] | 1,5 % [-3,3 %; 6,0 %] | 2/5 |
| R_hgb_vs_size | 0,202 [0,115; 0,270] (p=0,000) | 3,8 % [0,7 %; 7,3 %] | 2,9 % [-2,0 %; 7,3 %] | 2/5 |
| R_logit_vs_size | 0,066 [-0,027; 0,145] (p=0,072) | 2,2 % [-0,7 %; 5,3 %] | 1,5 % [-3,3 %; 6,0 %] | 2/5 |
| v3_hgb_vs_size | 0,148 [0,066; 0,215] (p=0,000) | 2,2 % [-0,7 %; 5,3 %] | 2,7 % [-2,0 %; 8,0 %] | 2/5 |
| momentum_vs_size | -0,013 [-0,124; 0,081] (p=0,582) | 4,4 % [0,7 %; 8,0 %] | 3,5 % [-1,3 %; 8,7 %] | 3/5 |
| quality_vs_size | -0,093 [-0,169; -0,020] (p=0,992) | -0,7 % [-2,7 %; 0,0 %] | -3,7 % [-6,7 %; -1,3 %] | 0/5 |
| random_vs_size | -0,004 [-0,097; 0,077] (p=0,531) | 0,7 % [-1,3 %; 3,3 %] | -1,8 % [-5,3 %; 2,0 %] | 2/5 |
| sn_hgb_B_vs_momentum | 0,167 [0,086; 0,251] (p=0,000) | -0,5 % [-4,7 %; 4,0 %] | -2,3 % [-7,3 %; 2,7 %] | 1/5 |
| sn_hgb_B_vs_quality | 0,248 [0,150; 0,340] (p=0,000) | 4,6 % [1,3 %; 8,7 %] | 4,9 % [2,0 %; 8,7 %] | 2/5 |
| sn_hgb_B_vs_random | 0,160 [0,075; 0,237] (p=0,000) | 3,2 % [-0,7 %; 7,3 %] | 3,0 % [-0,7 %; 7,3 %] | 2/5 |

**Pirminis modelis pagal dydžio kvintilį** (0 = mažiausios):

| Kvintilis | n | Teigiamų | AUC | P@10 |
|---|---|---|---|---|
| 0 | 1832 | 3,9 % | 0,607 | 4,0 % |
| 1 | 1828 | 2,4 % | 0,597 | 10,0 % |
| 2 | 1827 | 1,6 % | 0,613 | 4,0 % |
| 3 | 1830 | 0,7 % | 0,784 | 4,0 % |
| 4 | 1830 | 0,4 % | 0,864 | 6,0 % |

**Pagal absoliutų dydį:**

| Grupė | n | Teigiamų | AUC | P@10 |
|---|---|---|---|---|
| < 100 mln. | 812 | 4,4 % | 0,536 | 2,0 % |
| 100–300 mln. | 1015 | 3,5 % | 0,559 | 6,0 % |
| 0,3–1 mlrd. | 1619 | 2,7 % | 0,598 | 8,0 % |
| 1–2 mlrd. | 1136 | 2,0 % | 0,588 | 4,0 % |
| 2–10 mlrd. | 2572 | 0,7 % | 0,669 | 2,0 % |
| > 10 mlrd. | 1993 | 0,4 % | 0,837 | 6,0 % |

**Pagal metus:**

| Metai | n | SN_AUC | WG_P30 | P@30 | Dydžio WG_P30 |
|---|---|---|---|---|---|
| 2017 | 1465 | 0,745 | 6,7 % | 10,0 % | 0,0 % |
| 2018 | 1658 | 0,665 | 13,3 % | 13,3 % | 0,0 % |
| 2019 | 1804 | 0,765 | 0,0 % | 0,0 % | 3,3 % |
| 2020 | 1984 | 0,607 | 0,0 % | 0,0 % | 0,0 % |
| 2021 | 2236 | 0,579 | 0,0 % | 0,0 % | 0,0 % |

## 10× per 60 mėn.

| Metodas | AUC | SN_AUC (dydžio grupių viduje) | P@30 | WG_P30 | WG_P10 | Top 10 % grupėje | Recall | ρ su dydžiu |
|---|---|---|---|---|---|---|---|---|
| Size-Neutral Ranker (HGB, B) – PIRMINIS | 0,522 | **0,529** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -0,190 |
| Logit, B | 0,389 | **0,451** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -0,118 |
| Random Forest, B | 0,566 | **0,573** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -0,315 |
| XGBoost, B | 0,450 | **0,407** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -0,215 |
| LightGBM, B | 0,482 | **0,441** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -0,222 |
| CatBoost, B | 0,461 | **0,471** | 0,0 % | 0,0 % | 0,0 % | 0,5 % | 7,1 % | -0,182 |
| HGB, A (be log_mcap) | 0,400 | **0,343** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -0,182 |
| Logit, A | 0,402 | **0,347** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -0,107 |
| HGB, rezidualizuota | 0,512 | **0,480** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -0,116 |
| Logit, rezidualizuota | 0,401 | **0,349** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -0,083 |
| V3 HGB (su dydžiu) | 0,443 | **0,385** | 0,0 % | 0,0 % | 0,0 % | 0,5 % | 7,1 % | -0,171 |
| Dydžio taisyklė | 0,683 | **0,413** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -1,000 |
| Momentum | 0,409 | **0,545** | 0,0 % | 0,0 % | 0,0 % | 1,0 % | 14,3 % | 0,153 |
| Kokybė | 0,476 | **0,647** | 0,0 % | 0,0 % | 0,0 % | 0,5 % | 7,1 % | 0,455 |
| Atsitiktinė | 0,372 | **0,355** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | – |

Teigiamų dažnis: 0,7 %; mokymas / testas: 2020: 2012–2015 (1979)

**Palyginimai (bootstrap 95 % PI, vienpusė p):**

| Palyginimas | SN_AUC skirtumas | WG_P30 skirtumas | P@30 skirtumas | Metai WG_P30 geriau |
|---|---|---|---|---|
| sn_hgb_B_vs_size | 0,058 [-0,182; 0,238] (p=0,296) | 0,0 % [0,0 %; 0,0 %] | -0,0 % [0,0 %; 0,0 %] | 0/1 |
| sn_logit_B_vs_size | -0,030 [-0,268; 0,139] (p=0,453) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| sn_rf_B_vs_size | 0,090 [-0,173; 0,300] (p=0,276) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| sn_xgb_B_vs_size | -0,044 [-0,292; 0,157] (p=0,622) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| sn_lgbm_B_vs_size | -0,015 [-0,232; 0,176] (p=0,517) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| sn_cat_B_vs_size | 0,002 [-0,256; 0,220] (p=0,463) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| A_hgb_vs_size | -0,107 [-0,355; 0,113] (p=0,814) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| A_logit_vs_size | -0,074 [-0,209; 0,045] (p=0,882) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| R_hgb_vs_size | 0,024 [-0,237; 0,239] (p=0,393) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| R_logit_vs_size | -0,078 [-0,217; 0,046] (p=0,888) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| v3_hgb_vs_size | -0,058 [-0,327; 0,149] (p=0,657) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| momentum_vs_size | 0,051 [-0,349; 0,341] (p=0,351) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| quality_vs_size | 0,179 [-0,080; 0,380] (p=0,090) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| random_vs_size | -0,079 [-0,310; 0,119] (p=0,784) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| sn_hgb_B_vs_momentum | 0,014 [-0,203; 0,256] (p=0,458) | -0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| sn_hgb_B_vs_quality | -0,116 [-0,253; 0,032] (p=0,948) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| sn_hgb_B_vs_random | 0,140 [-0,057; 0,307] (p=0,078) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |

**Pirminis modelis pagal dydžio kvintilį** (0 = mažiausios):

| Kvintilis | n | Teigiamų | AUC | P@10 |
|---|---|---|---|---|
| 0 | 397 | 1,5 % | 0,312 | 0,0 % |
| 1 | 394 | 0,8 % | 0,580 | 0,0 % |
| 2 | 395 | 1,0 % | 0,567 | 0,0 % |
| 3 | 396 | 0,0 % | – | 0,0 % |
| 4 | 397 | 0,2 % | 0,657 | 0,0 % |

**Pagal absoliutų dydį:**

| Grupė | n | Teigiamų | AUC | P@10 |
|---|---|---|---|---|
| < 100 mln. | 178 | 1,1 % | 0,261 | 0,0 % |
| 100–300 mln. | 231 | 1,7 % | 0,351 | 0,0 % |
| 0,3–1 mlrd. | 351 | 0,9 % | 0,569 | 0,0 % |
| 1–2 mlrd. | 220 | 1,4 % | 0,541 | 0,0 % |
| 2–10 mlrd. | 550 | 0,2 % | 0,732 | 0,0 % |
| > 10 mlrd. | 449 | 0,2 % | 0,656 | 0,0 % |

**Pagal metus:**

| Metai | n | SN_AUC | WG_P30 | P@30 | Dydžio WG_P30 |
|---|---|---|---|---|---|
| 2020 | 1979 | 0,529 | 0,0 % | 0,0 % | 0,0 % |

## Ar modelis „slapta“ atkuria dydį?

HGB regresorius bando atspėti log(kapitalizacija) iš modelio požymių (testo metai, R²):

- A_raw_be_log_mcap: vidutinis R² 0,916 (2017: 0,940, 2018: 0,930, 2019: 0,932, 2020: 0,874, 2021: 0,902)
- B_kvintilio_procentiliai: vidutinis R² -0,257 (2017: 0,299, 2018: -0,627, 2019: -0,686, 2020: -0,040, 2021: -0,233)

A metodas (be log_mcap) dydį atkuria beveik visiškai – todėl jis nėra dydžiui neutralus. B metodas (procentiliai grupės viduje) dydžio informaciją pašalina pagal konstrukciją.

## Antriniai palyginimai (Holm-Bonferroni, SN_AUC prieš dydį)

Iš 41 palyginimų reikšmingi po korekcijos: y3x36:sn_logit_B_vs_size:sn_auc, y3x36:sn_rf_B_vs_size:sn_auc, y3x36:sn_xgb_B_vs_size:sn_auc, y3x36:sn_lgbm_B_vs_size:sn_auc, y3x36:sn_cat_B_vs_size:sn_auc, y3x36:R_hgb_vs_size:sn_auc, y3x36:v3_hgb_vs_size:sn_auc, y5x36:sn_hgb_B_vs_size:sn_auc, y5x36:sn_rf_B_vs_size:sn_auc, y5x36:sn_xgb_B_vs_size:sn_auc, y5x36:sn_lgbm_B_vs_size:sn_auc, y5x36:sn_cat_B_vs_size:sn_auc, y5x36:A_hgb_vs_size:sn_auc, y5x36:R_hgb_vs_size:sn_auc, y5x36:v3_hgb_vs_size:sn_auc

## Rizikos koreguotas reitingas (atskiras nuo pirminio)

Vertinti metai: [2018, 2019, 2020, 2021]. λ kiekvieniems metams (parinkti tik iš mokymo duomenų): 2017: nevertinama – nėra vidinio fold'o su pakankamai mokymo duomenų; 2018: 0.25 / 0.0; 2019: 0.25 / 0.25; 2020: 0.0 / 0.25; 2021: 0.0 / 0.0

| Reitingas (WG top 30) | Naudingumas 1(3×) − 1(≤ 0,2×) | 3× dažnis | Sunkus nuostolis | Mediana r36 | Vidurkis r36 |
|---|---|---|---|---|---|
| p_riskadj | 0,008 | 7,5 % | 6,7 % | 1,141 | 1,425 |
| p_sn_hgb_B | -0,083 | 5,8 % | 14,2 % | 0,870 | 1,312 |
| p_size | -0,042 | 3,3 % | 7,5 % | 0,932 | 1,071 |
| p_momentum | -0,100 | 8,3 % | 18,3 % | 0,829 | 1,277 |
| p_random | 0,025 | 6,7 % | 4,2 % | 1,190 | 1,453 |

## Kombinuotas (submodelių) reitingas

SN_AUC 0,577, WG_P30 8,0 %, P@30 8,7 %. Svoriai pagal metus: 2017: gd 0,765, vm 0,760, fs -0,173, mom 0,404; 2018: gd 0,576, vm 0,846, fs -0,003, mom 0,278; 2019: gd 0,634, vm 1,227, fs -0,063, mom -0,188; 2020: gd 1,117, vm 1,766, fs 0,139, mom 0,285; 2021: gd 0,833, vm 1,724, fs -0,003, mom 0,010

## Apsaugos

- ✅ išankstinė registracija nepakeista nuo įregistravimo (SHA-256 = START.json)
- ✅ V3 snapshot'ai nepakeisti (SHA-256 = V4 pradžios būsena)
- ✅ prognozių snapshot'ai nekeičiami (SHA-256 sutampa su manifestu)
- ✅ V4 snapshot'ai nekeičiami
- ✅ pirminio modelio požymiuose nėra log_mcap ir liq
- ✅ tikslai (verslo augimas, išgyvenimas, grąža) nenaudojami kaip požymiai
- ✅ duomenų versija žinoma (SHA-256 visiems šaltiniams + kainų maiša)
- ✅ skaidymai atstatyti (faktinė kaina) ir dividendai įskaičiuoti tik į grąžą
- ✅ nėra pasikartojančių įmonės-datos įrašų (su kainomis)
- ✅ nėra tickerio pakartotinio naudojimo užteršimo (viešoji akcijų dalis / kapitalizacija tikrinta)
- ✅ trūkstami / išbraukimo rezultatai niekada nelaikomi sėkme; tikslas = slenkstis
- ✅ tikslo horizontas teisingas (36 / 60 mėn.)
- ✅ kiekviena eilutė – tuo metu biržoje listinguota įmonė (PIT visata)
- ✅ nėra ateities finansinių duomenų (V3, filed ≤ t)
- ✅ dydžio grupės skaičiuojamos kiekvienai datai atskirai, tik iš tos dienos kapitalizacijos
- ✅ B požymiai skaičiuojami tik iš tos pačios datos ir dydžio grupės
- ✅ išgyvenimo tikslas tik pasibaigusiems 36 mėn. langams
- ✅ 2022 m. V2 holdout nenaudojamas jokiame V4 vertinime
- ✅ embargo ir purging (y3x36, testas 2017)
- ✅ embargo ir purging (y3x36, testas 2018)
- ✅ embargo ir purging (y3x36, testas 2019)
- ✅ embargo ir purging (y3x36, testas 2020)
- ✅ embargo ir purging (y3x36, testas 2021)
- ✅ embargo ir purging (y5x36, testas 2017)
- ✅ embargo ir purging (y5x36, testas 2018)
- ✅ embargo ir purging (y5x36, testas 2019)
- ✅ embargo ir purging (y5x36, testas 2020)
- ✅ embargo ir purging (y5x36, testas 2021)
- ✅ embargo ir purging (y10x60, testas 2020)
- ✅ 2022 m. V2 holdout nenaudojamas jokiame V4 vertinime
- ✅ 2022 m. V2 holdout nenaudojamas jokiame V4 vertinime
- ✅ 2022 m. V2 holdout nenaudojamas jokiame V4 vertinime

## Patvirtinamasis testas (2023-12-31 kohorta)

Būsena: laukiama iki 2027-01-05 (36 mėn. langas dar nepasibaigęs)
