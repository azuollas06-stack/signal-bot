# InvestAI V4 – validavimo rezultatai

Paleidimas: 2026-12-04T20:20:58+00:00 · duomenų versija `v4-e4f9cb507f54bffe-597a3c42` · kodas `398b642` · registracija `cdc9ac091a2c979b` · būsena **ok**

## Sprendimas pagal iš anksto užregistruotus kriterijus (tiriamasis lygis, 2017–2021)

**Dydžiui neutralus pranašumas NEĮRODYTAS: neįvykdyti C3, C4, C6.**

| Kriterijus | Įvykdyta | Reikšmė |
|---|---|---|
| C1: SN_AUC skirtumas vs dydis, 95 % PI > 0 | ✅ | 0,094 [0,040; 0,143] |
| C2: WG_P30 skirtumas vs dydis, 95 % PI > 0 | ✅ | 7,6 % [2,0 %; 13,3 %] |
| C3: ≥ 4/5 metų geriau ir SN_AUC > 0,5 kasmet | ❌ | {'years_wg_p30_better': 2, 'sn_auc_by_year': {2017: 0.6795, 2018: 0.6275, 2019: 0.6576, 2020: 0.479, 2021: 0.5942}} |
| C4: Nuosmukis ≤ dydis − 10 p. p. ir ≤ IWM − 15 p. p. | ❌ | {'mdd_model': -0.6129, 'mdd_size': -0.4332, 'mdd_iwm': -0.3229} |
| C5: Grynoji CAGR > dydis ir > IWM | ✅ | {'cagr_model': 0.0468, 'cagr_size': 0.0147, 'cagr_iwm': 0.0403} |
| C6: Su likvidumo filtru vis dar geriau | ❌ | {'wg_p30_model': 0.12, 'wg_p30_size': 0.06, 'cagr_model': 0.0786, 'cagr_size': 0.0926} |

Šie metai jau buvo matyti V3 metu, todėl net teigiamas rezultatas čia yra tik tiriamasis. Patvirtinamasis testas – 2023-12-31 kohorta (vertinama po 2027-01-05).

## 3× per 36 mėn.

| Metodas | AUC | SN_AUC (dydžio grupių viduje) | P@30 | WG_P30 | WG_P10 | Top 10 % grupėje | Recall | ρ su dydžiu |
|---|---|---|---|---|---|---|---|---|
| Size-Neutral Ranker (HGB, B) – PIRMINIS | 0,582 | **0,601** | 7,3 % | 11,3 % | 14,0 % | 9,4 % | 15,5 % | -0,369 |
| Logit, B | 0,596 | **0,598** | 10,0 % | 10,0 % | 8,0 % | 8,5 % | 14,1 % | -0,226 |
| Random Forest, B | 0,635 | **0,641** | 12,0 % | 14,0 % | 12,0 % | 9,2 % | 15,2 % | -0,411 |
| XGBoost, B | 0,592 | **0,610** | 8,0 % | 9,3 % | 12,0 % | 10,3 % | 17,0 % | -0,387 |
| LightGBM, B | 0,563 | **0,614** | 10,0 % | 12,0 % | 12,0 % | 9,6 % | 15,9 % | -0,303 |
| CatBoost, B | 0,571 | **0,603** | 11,3 % | 11,3 % | 4,0 % | 9,4 % | 15,5 % | -0,345 |
| HGB, A (be log_mcap) | 0,601 | **0,596** | 10,7 % | 12,7 % | 16,0 % | 9,6 % | 15,9 % | -0,374 |
| Logit, A | 0,623 | **0,574** | 9,3 % | 8,7 % | 8,0 % | 7,0 % | 11,6 % | -0,338 |
| HGB, rezidualizuota | 0,613 | **0,618** | 10,0 % | 10,7 % | 16,0 % | 8,9 % | 14,6 % | -0,334 |
| Logit, rezidualizuota | 0,612 | **0,585** | 8,0 % | 11,3 % | 4,0 % | 8,0 % | 13,2 % | -0,164 |
| V3 HGB (su dydžiu) | 0,615 | **0,594** | 8,7 % | 12,7 % | 14,0 % | 9,1 % | 15,0 % | -0,455 |
| Dydžio taisyklė | 0,623 | **0,497** | 9,3 % | 4,7 % | 2,0 % | 6,0 % | 9,9 % | -1,000 |
| Momentum | 0,429 | **0,480** | 14,0 % | 9,3 % | 12,0 % | 9,4 % | 15,5 % | 0,210 |
| Kokybė | 0,430 | **0,459** | 5,3 % | 6,7 % | 8,0 % | 4,9 % | 8,1 % | 0,446 |
| Atsitiktinė | 0,494 | **0,501** | 11,3 % | 10,7 % | 8,0 % | 6,2 % | 10,3 % | – |

Teigiamų dažnis: 6,1 %; mokymas / testas: 2017: 2012–2014 (1464), 2018: 2012–2015 (1657), 2019: 2012–2016 (1803), 2020: 2012–2017 (1983), 2021: 2012–2018 (2235)

**Palyginimai (bootstrap 95 % PI, vienpusė p):**

| Palyginimas | SN_AUC skirtumas | WG_P30 skirtumas | P@30 skirtumas | Metai WG_P30 geriau |
|---|---|---|---|---|
| sn_hgb_B_vs_size | 0,094 [0,040; 0,143] (p=0,001) | 7,6 % [2,0 %; 13,3 %] | -0,7 % [-6,7 %; 5,3 %] | 2/5 |
| sn_logit_B_vs_size | 0,091 [0,037; 0,142] (p=0,000) | 5,8 % [0,0 %; 11,3 %] | 1,6 % [-4,7 %; 8,0 %] | 4/5 |
| sn_rf_B_vs_size | 0,134 [0,082; 0,181] (p=0,000) | 8,6 % [2,7 %; 15,3 %] | 3,0 % [-3,4 %; 9,3 %] | 4/5 |
| sn_xgb_B_vs_size | 0,102 [0,046; 0,151] (p=0,000) | 6,1 % [0,7 %; 11,3 %] | -0,6 % [-7,3 %; 6,0 %] | 2/5 |
| sn_lgbm_B_vs_size | 0,107 [0,051; 0,159] (p=0,001) | 9,2 % [3,3 %; 15,3 %] | 1,2 % [-5,3 %; 7,3 %] | 3/5 |
| sn_cat_B_vs_size | 0,096 [0,044; 0,148] (p=0,000) | 7,8 % [2,0 %; 14,0 %] | 2,7 % [-4,7 %; 8,7 %] | 3/5 |
| A_hgb_vs_size | 0,088 [0,034; 0,138] (p=0,001) | 8,5 % [2,7 %; 14,0 %] | 2,4 % [-4,0 %; 10,0 %] | 3/5 |
| A_logit_vs_size | 0,067 [0,014; 0,118] (p=0,008) | 4,9 % [-0,7 %; 10,0 %] | 0,8 % [-5,3 %; 6,7 %] | 3/5 |
| R_hgb_vs_size | 0,111 [0,056; 0,162] (p=0,000) | 7,8 % [2,0 %; 13,3 %] | 0,9 % [-5,3 %; 7,3 %] | 2/5 |
| R_logit_vs_size | 0,078 [0,022; 0,130] (p=0,005) | 5,3 % [0,0 %; 10,7 %] | 0,1 % [-5,3 %; 6,0 %] | 3/5 |
| v3_hgb_vs_size | 0,087 [0,033; 0,139] (p=0,001) | 8,2 % [2,7 %; 14,0 %] | 0,7 % [-6,0 %; 7,3 %] | 2/5 |
| momentum_vs_size | -0,018 [-0,074; 0,038] (p=0,723) | 6,5 % [1,3 %; 12,0 %] | 5,2 % [-1,3 %; 12,0 %] | 3/5 |
| quality_vs_size | -0,036 [-0,085; 0,017] (p=0,904) | 2,8 % [-2,0 %; 8,0 %] | -2,7 % [-8,7 %; 3,3 %] | 2/5 |
| random_vs_size | -0,004 [-0,057; 0,044] (p=0,529) | 6,4 % [1,3 %; 12,0 %] | 2,6 % [-4,0 %; 9,3 %] | 4/5 |
| sn_hgb_B_vs_momentum | 0,113 [0,064; 0,157] (p=0,000) | 1,0 % [-6,0 %; 7,3 %] | -6,0 % [-12,7 %; 0,7 %] | 2/5 |
| sn_hgb_B_vs_quality | 0,130 [0,069; 0,185] (p=0,000) | 4,8 % [-1,3 %; 11,3 %] | 2,0 % [-3,3 %; 8,0 %] | 2/5 |
| sn_hgb_B_vs_random | 0,098 [0,056; 0,136] (p=0,000) | 1,1 % [-5,3 %; 7,3 %] | -3,3 % [-10,0 %; 3,3 %] | 2/5 |

**Pirminis modelis pagal dydžio kvintilį** (0 = mažiausios):

| Kvintilis | n | Teigiamų | AUC | P@10 |
|---|---|---|---|---|
| 0 | 1832 | 9,1 % | 0,529 | 2,0 % |
| 1 | 1825 | 8,1 % | 0,522 | 12,0 % |
| 2 | 1828 | 6,2 % | 0,598 | 12,0 % |
| 3 | 1827 | 3,8 % | 0,582 | 12,0 % |
| 4 | 1830 | 3,1 % | 0,776 | 10,0 % |

**Pagal absoliutų dydį:**

| Grupė | n | Teigiamų | AUC | P@10 |
|---|---|---|---|---|
| < 100 mln. | 812 | 10,0 % | 0,533 | 8,0 % |
| 100–300 mln. | 1015 | 8,3 % | 0,511 | 8,0 % |
| 0,3–1 mlrd. | 1619 | 8,3 % | 0,527 | 12,0 % |
| 1–2 mlrd. | 1136 | 8,2 % | 0,571 | 14,0 % |
| 2–10 mlrd. | 2567 | 3,7 % | 0,605 | 12,0 % |
| > 10 mlrd. | 1993 | 3,3 % | 0,727 | 10,0 % |

**Pagal metus:**

| Metai | n | SN_AUC | WG_P30 | P@30 | Dydžio WG_P30 |
|---|---|---|---|---|---|
| 2017 | 1464 | 0,679 | 26,7 % | 23,3 % | 10,0 % |
| 2018 | 1657 | 0,627 | 26,7 % | 13,3 % | 0,0 % |
| 2019 | 1803 | 0,658 | 3,3 % | 0,0 % | 3,3 % |
| 2020 | 1983 | 0,479 | 0,0 % | 0,0 % | 6,7 % |
| 2021 | 2235 | 0,594 | 0,0 % | 0,0 % | 3,3 % |

## 5× per 36 mėn.

| Metodas | AUC | SN_AUC (dydžio grupių viduje) | P@30 | WG_P30 | WG_P10 | Top 10 % grupėje | Recall | ρ su dydžiu |
|---|---|---|---|---|---|---|---|---|
| Size-Neutral Ranker (HGB, B) – PIRMINIS | 0,573 | **0,660** | 6,7 % | 6,0 % | 0,0 % | 3,3 % | 18,2 % | -0,246 |
| Logit, B | 0,519 | **0,601** | 7,3 % | 7,3 % | 4,0 % | 3,9 % | 21,8 % | -0,069 |
| Random Forest, B | 0,691 | **0,704** | 6,7 % | 4,7 % | 6,0 % | 3,6 % | 20,0 % | -0,290 |
| XGBoost, B | 0,592 | **0,652** | 5,3 % | 6,0 % | 4,0 % | 3,8 % | 21,2 % | -0,294 |
| LightGBM, B | 0,623 | **0,666** | 6,7 % | 7,3 % | 2,0 % | 3,8 % | 21,2 % | -0,297 |
| CatBoost, B | 0,565 | **0,648** | 7,3 % | 6,0 % | 2,0 % | 3,7 % | 20,6 % | -0,249 |
| HGB, A (be log_mcap) | 0,598 | **0,659** | 6,7 % | 7,3 % | 8,0 % | 3,6 % | 20,0 % | -0,302 |
| Logit, A | 0,525 | **0,561** | 5,3 % | 2,7 % | 2,0 % | 3,2 % | 17,6 % | -0,176 |
| HGB, rezidualizuota | 0,583 | **0,697** | 8,0 % | 4,7 % | 6,0 % | 3,8 % | 21,2 % | -0,217 |
| Logit, rezidualizuota | 0,491 | **0,548** | 5,3 % | 2,7 % | 0,0 % | 3,2 % | 17,6 % | -0,064 |
| V3 HGB (su dydžiu) | 0,602 | **0,629** | 6,0 % | 4,0 % | 0,0 % | 3,3 % | 18,2 % | -0,331 |
| Dydžio taisyklė | 0,711 | **0,471** | 4,0 % | 0,7 % | 0,0 % | 1,6 % | 9,1 % | -1,000 |
| Momentum | 0,403 | **0,497** | 7,3 % | 5,3 % | 8,0 % | 3,3 % | 18,2 % | 0,210 |
| Kokybė | 0,320 | **0,380** | 0,0 % | 0,0 % | 0,0 % | 1,0 % | 5,5 % | 0,446 |
| Atsitiktinė | 0,526 | **0,512** | 4,0 % | 3,3 % | 2,0 % | 2,2 % | 12,1 % | – |

Teigiamų dažnis: 1,8 %; mokymas / testas: 2017: 2012–2014 (1464), 2018: 2012–2015 (1657), 2019: 2012–2016 (1803), 2020: 2012–2017 (1983), 2021: 2012–2018 (2235)

**Palyginimai (bootstrap 95 % PI, vienpusė p):**

| Palyginimas | SN_AUC skirtumas | WG_P30 skirtumas | P@30 skirtumas | Metai WG_P30 geriau |
|---|---|---|---|---|
| sn_hgb_B_vs_size | 0,151 [0,064; 0,228] (p=0,001) | 5,0 % [1,3 %; 8,7 %] | 2,3 % [-2,0 %; 7,3 %] | 2/5 |
| sn_logit_B_vs_size | 0,109 [0,028; 0,182] (p=0,003) | 5,7 % [2,0 %; 10,0 %] | 3,8 % [-0,7 %; 8,7 %] | 3/5 |
| sn_rf_B_vs_size | 0,194 [0,105; 0,271] (p=0,000) | 4,3 % [0,7 %; 8,0 %] | 3,1 % [-1,3 %; 8,0 %] | 2/5 |
| sn_xgb_B_vs_size | 0,147 [0,062; 0,224] (p=0,000) | 5,8 % [2,0 %; 10,0 %] | 2,4 % [-2,0 %; 7,3 %] | 2/5 |
| sn_lgbm_B_vs_size | 0,164 [0,083; 0,237] (p=0,000) | 5,6 % [2,0 %; 10,0 %] | 2,9 % [-1,3 %; 8,0 %] | 2/5 |
| sn_cat_B_vs_size | 0,145 [0,062; 0,215] (p=0,000) | 5,2 % [1,3 %; 9,3 %] | 3,2 % [-2,0 %; 8,7 %] | 3/5 |
| A_hgb_vs_size | 0,161 [0,083; 0,228] (p=0,000) | 6,1 % [2,0 %; 10,7 %] | 3,0 % [-2,0 %; 8,0 %] | 3/5 |
| A_logit_vs_size | 0,059 [-0,028; 0,130] (p=0,081) | 2,6 % [-0,0 %; 6,0 %] | 1,4 % [-3,3 %; 6,0 %] | 2/5 |
| R_hgb_vs_size | 0,190 [0,103; 0,266] (p=0,000) | 4,2 % [0,7 %; 8,7 %] | 3,5 % [-1,3 %; 8,7 %] | 2/5 |
| R_logit_vs_size | 0,049 [-0,035; 0,118] (p=0,105) | 2,7 % [-0,7 %; 6,0 %] | 1,7 % [-2,7 %; 6,7 %] | 2/5 |
| v3_hgb_vs_size | 0,134 [0,064; 0,203] (p=0,001) | 3,0 % [0,0 %; 6,7 %] | 2,5 % [-2,7 %; 7,3 %] | 3/5 |
| momentum_vs_size | -0,012 [-0,125; 0,083] (p=0,571) | 4,5 % [1,3 %; 8,7 %] | 3,5 % [-1,3 %; 8,7 %] | 3/5 |
| quality_vs_size | -0,091 [-0,169; -0,016] (p=0,992) | -0,6 % [-2,0 %; 0,0 %] | -3,6 % [-6,7 %; -0,7 %] | 0/5 |
| random_vs_size | 0,024 [-0,060; 0,103] (p=0,270) | 3,0 % [0,0 %; 6,7 %] | 0,5 % [-4,0 %; 5,3 %] | 2/5 |
| sn_hgb_B_vs_momentum | 0,162 [0,076; 0,246] (p=0,000) | 0,4 % [-4,0 %; 5,3 %] | -1,2 % [-6,7 %; 4,0 %] | 2/5 |
| sn_hgb_B_vs_quality | 0,242 [0,143; 0,330] (p=0,000) | 5,6 % [2,0 %; 9,3 %] | 5,9 % [2,7 %; 10,0 %] | 2/5 |
| sn_hgb_B_vs_random | 0,126 [0,052; 0,196] (p=0,001) | 1,9 % [-2,0 %; 6,0 %] | 1,8 % [-3,3 %; 6,7 %] | 2/5 |

**Pirminis modelis pagal dydžio kvintilį** (0 = mažiausios):

| Kvintilis | n | Teigiamų | AUC | P@10 |
|---|---|---|---|---|
| 0 | 1832 | 3,9 % | 0,605 | 2,0 % |
| 1 | 1825 | 2,4 % | 0,596 | 10,0 % |
| 2 | 1828 | 1,6 % | 0,607 | 4,0 % |
| 3 | 1827 | 0,7 % | 0,754 | 4,0 % |
| 4 | 1830 | 0,4 % | 0,895 | 4,0 % |

**Pagal absoliutų dydį:**

| Grupė | n | Teigiamų | AUC | P@10 |
|---|---|---|---|---|
| < 100 mln. | 812 | 4,4 % | 0,563 | 6,0 % |
| 100–300 mln. | 1015 | 3,5 % | 0,529 | 6,0 % |
| 0,3–1 mlrd. | 1619 | 2,7 % | 0,598 | 10,0 % |
| 1–2 mlrd. | 1136 | 2,0 % | 0,582 | 4,0 % |
| 2–10 mlrd. | 2567 | 0,7 % | 0,682 | 4,0 % |
| > 10 mlrd. | 1993 | 0,4 % | 0,824 | 4,0 % |

**Pagal metus:**

| Metai | n | SN_AUC | WG_P30 | P@30 | Dydžio WG_P30 |
|---|---|---|---|---|---|
| 2017 | 1464 | 0,770 | 16,7 % | 10,0 % | 0,0 % |
| 2018 | 1657 | 0,644 | 13,3 % | 16,7 % | 0,0 % |
| 2019 | 1803 | 0,758 | 0,0 % | 3,3 % | 3,3 % |
| 2020 | 1983 | 0,576 | 0,0 % | 0,0 % | 0,0 % |
| 2021 | 2235 | 0,582 | 0,0 % | 3,3 % | 0,0 % |

## 10× per 60 mėn.

| Metodas | AUC | SN_AUC (dydžio grupių viduje) | P@30 | WG_P30 | WG_P10 | Top 10 % grupėje | Recall | ρ su dydžiu |
|---|---|---|---|---|---|---|---|---|
| Size-Neutral Ranker (HGB, B) – PIRMINIS | 0,502 | **0,506** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -0,193 |
| Logit, B | 0,391 | **0,452** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -0,119 |
| Random Forest, B | 0,569 | **0,579** | 0,0 % | 0,0 % | 0,0 % | 0,5 % | 7,1 % | -0,297 |
| XGBoost, B | 0,431 | **0,406** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -0,233 |
| LightGBM, B | 0,500 | **0,499** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -0,273 |
| CatBoost, B | 0,429 | **0,390** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -0,171 |
| HGB, A (be log_mcap) | 0,408 | **0,382** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -0,185 |
| Logit, A | 0,403 | **0,348** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -0,107 |
| HGB, rezidualizuota | 0,520 | **0,504** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -0,117 |
| Logit, rezidualizuota | 0,402 | **0,349** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -0,084 |
| V3 HGB (su dydžiu) | 0,458 | **0,404** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -0,163 |
| Dydžio taisyklė | 0,683 | **0,412** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | -1,000 |
| Momentum | 0,409 | **0,545** | 0,0 % | 0,0 % | 0,0 % | 1,0 % | 14,3 % | 0,153 |
| Kokybė | 0,476 | **0,647** | 0,0 % | 0,0 % | 0,0 % | 0,5 % | 7,1 % | 0,456 |
| Atsitiktinė | 0,488 | **0,423** | 0,0 % | 0,0 % | 0,0 % | 0,0 % | 0,0 % | – |

Teigiamų dažnis: 0,7 %; mokymas / testas: 2020: 2012–2015 (1978)

**Palyginimai (bootstrap 95 % PI, vienpusė p):**

| Palyginimas | SN_AUC skirtumas | WG_P30 skirtumas | P@30 skirtumas | Metai WG_P30 geriau |
|---|---|---|---|---|
| sn_hgb_B_vs_size | 0,035 [-0,206; 0,209] (p=0,336) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| sn_logit_B_vs_size | -0,042 [-0,271; 0,133] (p=0,495) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| sn_rf_B_vs_size | 0,081 [-0,229; 0,317] (p=0,289) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| sn_xgb_B_vs_size | -0,057 [-0,332; 0,143] (p=0,674) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| sn_lgbm_B_vs_size | 0,009 [-0,302; 0,234] (p=0,397) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| sn_cat_B_vs_size | -0,066 [-0,295; 0,115] (p=0,730) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| A_hgb_vs_size | -0,087 [-0,392; 0,135] (p=0,734) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| A_logit_vs_size | -0,075 [-0,201; 0,037] (p=0,890) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| R_hgb_vs_size | 0,026 [-0,292; 0,265] (p=0,378) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| R_logit_vs_size | -0,080 [-0,219; 0,033] (p=0,907) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| v3_hgb_vs_size | -0,050 [-0,360; 0,169] (p=0,619) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| momentum_vs_size | 0,033 [-0,389; 0,339] (p=0,374) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| quality_vs_size | 0,168 [-0,097; 0,371] (p=0,120) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| random_vs_size | -0,006 [-0,249; 0,206] (p=0,498) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| sn_hgb_B_vs_momentum | -0,002 [-0,218; 0,240] (p=0,537) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| sn_hgb_B_vs_quality | -0,137 [-0,275; 0,001] (p=0,973) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |
| sn_hgb_B_vs_random | 0,038 [-0,192; 0,217] (p=0,329) | 0,0 % [0,0 %; 0,0 %] | 0,0 % [0,0 %; 0,0 %] | 0/1 |

**Pirminis modelis pagal dydžio kvintilį** (0 = mažiausios):

| Kvintilis | n | Teigiamų | AUC | P@10 |
|---|---|---|---|---|
| 0 | 397 | 1,5 % | 0,304 | 0,0 % |
| 1 | 393 | 0,8 % | 0,555 | 0,0 % |
| 2 | 396 | 1,0 % | 0,552 | 0,0 % |
| 3 | 395 | 0,0 % | – | 0,0 % |
| 4 | 397 | 0,2 % | 0,614 | 0,0 % |

**Pagal absoliutų dydį:**

| Grupė | n | Teigiamų | AUC | P@10 |
|---|---|---|---|---|
| < 100 mln. | 178 | 1,1 % | 0,241 | 0,0 % |
| 100–300 mln. | 231 | 1,7 % | 0,351 | 0,0 % |
| 0,3–1 mlrd. | 351 | 0,9 % | 0,545 | 0,0 % |
| 1–2 mlrd. | 220 | 1,4 % | 0,515 | 0,0 % |
| 2–10 mlrd. | 549 | 0,2 % | 0,714 | 0,0 % |
| > 10 mlrd. | 449 | 0,2 % | 0,609 | 0,0 % |

**Pagal metus:**

| Metai | n | SN_AUC | WG_P30 | P@30 | Dydžio WG_P30 |
|---|---|---|---|---|---|
| 2020 | 1978 | 0,506 | 0,0 % | 0,0 % | 0,0 % |

## Ar modelis „slapta“ atkuria dydį?

HGB regresorius bando atspėti log(kapitalizacija) iš modelio požymių (testo metai, R²):

- A_raw_be_log_mcap: vidutinis R² 0,915 (2017: 0,939, 2018: 0,931, 2019: 0,930, 2020: 0,873, 2021: 0,904)
- B_kvintilio_procentiliai: vidutinis R² -0,360 (2017: 0,356, 2018: -0,633, 2019: -0,689, 2020: -0,028, 2021: -0,804)

A metodas (be log_mcap) dydį atkuria beveik visiškai – todėl jis nėra dydžiui neutralus. B metodas (procentiliai grupės viduje) dydžio informaciją pašalina pagal konstrukciją.

## Antriniai palyginimai (Holm-Bonferroni, SN_AUC prieš dydį)

Iš 41 palyginimų reikšmingi po korekcijos: y3x36:sn_logit_B_vs_size:sn_auc, y3x36:sn_rf_B_vs_size:sn_auc, y3x36:sn_xgb_B_vs_size:sn_auc, y3x36:sn_cat_B_vs_size:sn_auc, y3x36:R_hgb_vs_size:sn_auc, y5x36:sn_rf_B_vs_size:sn_auc, y5x36:sn_xgb_B_vs_size:sn_auc, y5x36:sn_lgbm_B_vs_size:sn_auc, y5x36:sn_cat_B_vs_size:sn_auc, y5x36:A_hgb_vs_size:sn_auc, y5x36:R_hgb_vs_size:sn_auc, y3x36:sn_lgbm_B_vs_size:sn_auc, y3x36:A_hgb_vs_size:sn_auc, y3x36:v3_hgb_vs_size:sn_auc, y5x36:sn_hgb_B_vs_size:sn_auc, y5x36:v3_hgb_vs_size:sn_auc

## Rizikos koreguotas reitingas (atskiras nuo pirminio)

Vertinti metai: [2018, 2019, 2020, 2021]. λ kiekvieniems metams (parinkti tik iš mokymo duomenų): 2017: nevertinama – nėra vidinio fold'o su pakankamai mokymo duomenų; 2018: 0.0 / 0.0; 2019: 0.25 / 0.5; 2020: 0.0 / 0.0; 2021: 0.0 / 0.0

| Reitingas (WG top 30) | Naudingumas 1(3×) − 1(≤ 0,2×) | 3× dažnis | Sunkus nuostolis | Mediana r36 | Vidurkis r36 |
|---|---|---|---|---|---|
| p_riskadj | -0,025 | 7,5 % | 10,0 % | 0,963 | 1,403 |
| p_sn_hgb_B | -0,058 | 7,5 % | 13,3 % | 0,906 | 1,380 |
| p_size | -0,042 | 3,3 % | 7,5 % | 0,944 | 1,076 |
| p_momentum | -0,100 | 8,3 % | 18,3 % | 0,845 | 1,285 |
| p_random | 0,017 | 9,2 % | 7,5 % | 1,190 | 1,807 |

## Kombinuotas (submodelių) reitingas

SN_AUC 0,578, WG_P30 7,3 %, P@30 7,3 %. Svoriai pagal metus: 2017: gd 0,881, vm 0,694, fs -0,141, mom 0,342; 2018: gd 0,735, vm 0,803, fs 0,040, mom 0,252; 2019: gd 0,551, vm 1,287, fs -0,047, mom -0,222; 2020: gd 1,112, vm 1,873, fs 0,156, mom 0,247; 2021: gd 0,856, vm 1,696, fs -0,015, mom 0,006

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
- ✅ V4 snapshot'ai nekeičiami

## Patvirtinamasis testas (2023-12-31 kohorta)

Būsena: laukiama iki 2027-01-05 (36 mėn. langas dar nepasibaigęs)
