# INVESTAI V3 – VALIDAVIMO REZULTATAI

Automatiškai sugeneruota x. Duomenų versija `t`, konfigūracija `h`. 2022 m. kohorta (V2 holdout) V3 vertinime NENAUDOJAMA.

**Iš anksto užregistruota pranašumo taisyklė:** Modelis turi pranašumą prieš baseline, jei VISI: (1) AUC skirtumo bootstrap 95 % PI apatinė riba > 0; (2) P@30 skirtumo bootstrap 95 % PI apatinė riba > 0; (3) P@30 didesnis bent 4 iš 5 testo metų (10x60: 3 iš 4).

## 3× per 36 mėn.

| Testo kohorta | Mokymo kohortos | Mokymo eil. | Testo eil. |
|---|---|---|---|
| 2017 | 2012–2014 | 1200 | 400 |
| 2018 | 2012–2015 | 1600 | 400 |
| 2019 | 2012–2016 | 2000 | 400 |
| 2020 | 2012–2017 | 2400 | 400 |
| 2021 | 2012–2018 | 2800 | 400 |

| Modelis | AUC | PR-AUC | AUC dydžio viduje | P@10 | P@30 (95 % PI) | Top 10 % | Recall top 10 % |
|---|---|---|---|---|---|---|---|
| Logistinė regresija | 0,736 | 0,273 | 0,715 | 40,0 % | 35,3 % (28,1 %–43,3 %) | 34,5 % | 34,8 % |
| Random Forest | 0,724 | 0,245 | 0,708 | 40,0 % | 30,7 % (23,8 %–38,5 %) | 32,0 % | 32,3 % |
| XGBoost | 0,692 | 0,241 | 0,681 | 28,0 % | 29,3 % (22,6 %–37,1 %) | 29,0 % | 29,3 % |
| LightGBM | 0,704 | 0,245 | 0,694 | 32,0 % | 32,0 % (25,1 %–39,8 %) | 30,5 % | 30,8 % |
| CatBoost | 0,709 | 0,235 | 0,709 | 34,0 % | 32,0 % (25,1 %–39,8 %) | 31,0 % | 31,3 % |
| HGB (produkcinis) | 0,687 | 0,222 | 0,679 | 38,0 % | 28,0 % (21,4 %–35,7 %) | 26,5 % | 26,8 % |
| Baseline: mažiausios | 0,605 | 0,138 | 0,519 | 14,0 % | 16,0 % (11,0 %–22,7 %) | 15,5 % | 15,7 % |
| Baseline: momentum 12 mėn. | 0,497 | 0,100 | 0,511 | 10,0 % | 9,3 % (5,6 %–15,1 %) | 9,0 % | 9,1 % |
| Baseline: kokybė | 0,477 | 0,097 | 0,494 | 4,0 % | 11,3 % (7,2 %–17,4 %) | 10,5 % | 10,6 % |
| Atsitiktinė | 0,526 | 0,112 | 0,533 | 12,0 % | 11,3 % (7,2 %–17,4 %) | 12,0 % | 12,1 % |

Bazinis dažnis: 9,9 % (n = 2000, teigiamų 198). Atsitiktinės atrankos P@30: 9,6 % (95 % 6,0 %–14,7 %).

![P@30](docs/v3/p30_y3x36.png)

**Ar modelis pranoksta paprastus baseline'us?** (bootstrap metų viduje – intervalai per siauri)

| Palyginimas | AUC skirtumas (95 %) | P@30 skirtumas (95 %) | Metų, kai P@30 geresnis | Pranašumas įrodytas |
|---|---|---|---|---|
| logit vs size | 0,133 (0,089…0,178) | 18,6 % (5,3 %–27,4 %) | 4/5 | ✅ |
| logit vs momentum | 0,234 (0,191…0,282) | 25,7 % (16,9 %–32,7 %) | 5/5 | ✅ |
| logit vs quality | 0,264 (0,204…0,314) | 25,1 % (17,3 %–33,0 %) | 4/5 | ✅ |
| rf vs size | 0,123 (0,078…0,173) | 15,0 % (6,2 %–20,4 %) | 4/5 | ✅ |
| rf vs momentum | 0,224 (0,178…0,274) | 22,0 % (18,0 %–26,7 %) | 5/5 | ✅ |
| rf vs quality | 0,254 (0,193…0,316) | 21,4 % (14,6 %–26,0 %) | 5/5 | ✅ |
| xgb vs size | 0,090 (0,038…0,145) | 12,8 % (0,9 %–18,0 %) | 4/5 | ✅ |
| xgb vs momentum | 0,191 (0,132…0,235) | 19,8 % (12,9 %–24,7 %) | 5/5 | ✅ |
| xgb vs quality | 0,221 (0,145…0,284) | 19,3 % (13,0 %–23,0 %) | 4/5 | ✅ |
| lgbm vs size | 0,101 (0,057…0,152) | 15,0 % (4,2 %–20,7 %) | 4/5 | ✅ |
| lgbm vs momentum | 0,202 (0,152…0,249) | 22,1 % (13,9 %–28,3 %) | 5/5 | ✅ |
| lgbm vs quality | 0,232 (0,166…0,294) | 21,5 % (13,0 %–27,4 %) | 5/5 | ✅ |
| cat vs size | 0,105 (0,051…0,152) | 15,4 % (3,9 %–25,1 %) | 3/5 | ❌ |
| cat vs momentum | 0,206 (0,154…0,255) | 22,4 % (16,0 %–28,4 %) | 5/5 | ✅ |
| cat vs quality | 0,237 (0,163…0,293) | 21,9 % (12,3 %–29,4 %) | 5/5 | ✅ |
| HGB vs size | 0,088 (0,027…0,143) | 12,3 % (1,8 %–18,0 %) | 4/5 | ✅ |
| HGB vs momentum | 0,189 (0,139…0,235) | 19,3 % (14,6 %–23,0 %) | 5/5 | ✅ |
| HGB vs quality | 0,220 (0,142…0,283) | 18,7 % (11,3 %–24,0 %) | 4/5 | ✅ |

**Portfelis: top 30 kasmet, vienodi svoriai, laikoma visą horizontą (vidurkis per kohortas):**

| Metodas | Vid. grąža (×) | Po kaštų | Mediana | Didž. nuosmukis | Apyvarta | Prieš sektoriaus ETF | Visos akcijos (EW) | SPY | IWM |
|---|---|---|---|---|---|---|---|---|---|
| Logistinė regresija | 1,88 | 1,85 | 1,50 | 0,0 % | 88,3 % | 0,45 | 1,25 | 1,43 | 1,43 |
| Random Forest | 1,77 | 1,74 | 1,00 | 0,0 % | 90,8 % | 0,34 | 1,25 | 1,43 | 1,43 |
| XGBoost | 1,73 | 1,71 | 1,00 | 0,0 % | 93,3 % | 0,30 | 1,25 | 1,43 | 1,43 |
| LightGBM | 1,80 | 1,77 | 1,00 | 0,0 % | 90,0 % | 0,37 | 1,25 | 1,43 | 1,43 |
| CatBoost | 1,80 | 1,77 | 1,00 | 0,0 % | 91,7 % | 0,37 | 1,25 | 1,43 | 1,43 |
| HGB (produkcinis) | 1,70 | 1,67 | 1,00 | 0,0 % | 89,2 % | 0,27 | 1,25 | 1,43 | 1,43 |
| Baseline: mažiausios | 1,40 | 1,37 | 1,00 | 0,0 % | 93,3 % | -0,03 | 1,25 | 1,43 | 1,43 |
| Baseline: momentum 12 mėn. | 1,23 | 1,22 | 1,00 | 0,0 % | 95,0 % | -0,20 | 1,25 | 1,43 | 1,43 |
| Baseline: kokybė | 1,28 | 1,27 | 1,00 | 0,0 % | 95,8 % | -0,15 | 1,25 | 1,43 | 1,43 |
| Atsitiktinė | 1,28 | 1,27 | 1,00 | 0,0 % | 94,2 % | -0,15 | 1,25 | 1,43 | 1,43 |

Kaštai (prielaida, round-trip): < 300 mln. $ – 2 %, 0,3–2 mlrd. – 1 %, > 2 mlrd. – 0,3 %. Su likvidumo filtru (≥ 1 mln. $ per dieną): HGB (produkcinis) 1,70×; Baseline: mažiausios 1,40×

**Kalibracija (HGB (produkcinis)):** 2020: BSS 0,012, 2021: BSS 0,076. Rodyti tikimybes: TAIP.

**Pagal metus (AUC / P@30):**

| Metai | HGB (produkcinis) | Logistinė regresija | LightGBM | Baseline: mažiausios | Baseline: momentum 12 mėn. | Baseline: kokybė |
|---|---|---|---|---|---|---|
| 2017 | 0,664 / 20,0 % | 0,694 / 23,3 % | 0,643 / 26,7 % | 0,575 / 16,7 % | 0,477 / 6,7 % | 0,490 / 10,0 % |
| 2018 | 0,727 / 36,7 % | 0,779 / 60,0 % | 0,776 / 43,3 % | 0,596 / 6,7 % | 0,502 / 6,7 % | 0,464 / 20,0 % |
| 2019 | 0,698 / 36,7 % | 0,742 / 33,3 % | 0,741 / 33,3 % | 0,630 / 20,0 % | 0,463 / 16,7 % | 0,509 / 6,7 % |
| 2020 | 0,623 / 16,7 % | 0,676 / 13,3 % | 0,652 / 20,0 % | 0,586 / 20,0 % | 0,562 / 10,0 % | 0,498 / 16,7 % |
| 2021 | 0,727 / 30,0 % | 0,775 / 46,7 % | 0,704 / 36,7 % | 0,634 / 16,7 % | 0,481 / 6,7 % | 0,422 / 3,3 % |

## 10× per 60 mėn.

| Testo kohorta | Mokymo kohortos | Mokymo eil. | Testo eil. |
|---|---|---|---|
| 2017 | 2012–2012 | 400 | 400 |
| 2018 | 2012–2013 | 800 | 400 |
| 2019 | 2012–2014 | 1200 | 400 |
| 2020 | 2012–2015 | 1600 | 400 |

| Modelis | AUC | PR-AUC | AUC dydžio viduje | P@10 | P@30 (95 % PI) | Top 10 % | Recall top 10 % |
|---|---|---|---|---|---|---|---|
| Logistinė regresija | 0,541 | 0,067 | 0,546 | 2,5 % | 7,5 % (4,0 %–13,6 %) | 7,5 % | 13,2 % |
| Random Forest | 0,497 | 0,059 | 0,479 | 7,5 % | 5,0 % (2,3 %–10,5 %) | 3,8 % | 6,6 % |
| XGBoost | 0,478 | 0,058 | 0,503 | 7,5 % | 7,5 % (4,0 %–13,6 %) | 6,2 % | 11,0 % |
| LightGBM | 0,526 | 0,067 | 0,523 | 7,5 % | 5,0 % (2,3 %–10,5 %) | 5,6 % | 9,9 % |
| CatBoost | 0,447 | 0,052 | 0,473 | 5,0 % | 6,7 % (3,4 %–12,6 %) | 6,9 % | 12,1 % |
| HGB (produkcinis) | 0,507 | 0,063 | 0,523 | 7,5 % | 7,5 % (4,0 %–13,6 %) | 6,9 % | 12,1 % |
| Baseline: mažiausios | 0,454 | 0,051 | 0,435 | 2,5 % | 3,3 % (1,3 %–8,3 %) | 2,5 % | 4,4 % |
| Baseline: momentum 12 mėn. | 0,519 | 0,081 | 0,508 | 10,0 % | 10,8 % (6,4 %–17,7 %) | 8,8 % | 15,4 % |
| Baseline: kokybė | 0,500 | 0,065 | 0,522 | 7,5 % | 10,8 % (6,4 %–17,7 %) | 9,4 % | 16,5 % |
| Atsitiktinė | 0,476 | 0,051 | 0,489 | 0,0 % | 1,7 % (0,5 %–5,9 %) | 4,4 % | 7,7 % |

Bazinis dažnis: 5,7 % (n = 1600, teigiamų 91). Atsitiktinės atrankos P@30: 5,7 % (95 % 2,5 %–10,0 %).

![P@30](docs/v3/p30_y10x60.png)

**Ar modelis pranoksta paprastus baseline'us?** (bootstrap metų viduje – intervalai per siauri)

| Palyginimas | AUC skirtumas (95 %) | P@30 skirtumas (95 %) | Metų, kai P@30 geresnis | Pranašumas įrodytas |
|---|---|---|---|---|
| logit vs size | 0,092 (0,040…0,140) | 3,6 % (-0,9 %–8,8 %) | 3/4 | ❌ |
| logit vs momentum | 0,020 (-0,047…0,080) | -3,0 % (-6,7 %–2,9 %) | 1/4 | ❌ |
| logit vs quality | 0,037 (-0,005…0,109) | -3,1 % (-8,3 %–5,0 %) | 1/4 | ❌ |
| rf vs size | 0,048 (-0,011…0,107) | 2,6 % (-1,3 %–5,0 %) | 3/4 | ❌ |
| rf vs momentum | -0,024 (-0,074…0,037) | -4,0 % (-8,4 %–1,3 %) | 1/4 | ❌ |
| rf vs quality | -0,007 (-0,086…0,070) | -4,1 % (-7,1 %–0,5 %) | 1/4 | ❌ |
| xgb vs size | 0,033 (-0,001…0,067) | 4,6 % (0,8 %–8,8 %) | 3/4 | ❌ |
| xgb vs momentum | -0,039 (-0,107…0,019) | -2,0 % (-6,7 %–3,8 %) | 1/4 | ❌ |
| xgb vs quality | -0,022 (-0,064…0,022) | -2,1 % (-7,1 %–2,5 %) | 0/4 | ❌ |
| lgbm vs size | 0,075 (0,026…0,136) | 2,0 % (-1,3 %–4,6 %) | 2/4 | ❌ |
| lgbm vs momentum | 0,003 (-0,053…0,065) | -4,6 % (-8,8 %–0,9 %) | 0/4 | ❌ |
| lgbm vs quality | 0,021 (-0,049…0,106) | -4,8 % (-9,6 %–0,0 %) | 0/4 | ❌ |
| cat vs size | 0,001 (-0,059…0,053) | 3,3 % (-0,8 %–6,7 %) | 3/4 | ❌ |
| cat vs momentum | -0,071 (-0,163…0,001) | -3,3 % (-8,0 %–0,8 %) | 1/4 | ❌ |
| cat vs quality | -0,054 (-0,112…-0,007) | -3,4 % (-7,1 %–1,7 %) | 1/4 | ❌ |
| HGB vs size | 0,055 (0,016…0,097) | 3,9 % (-1,3 %–7,9 %) | 3/4 | ❌ |
| HGB vs momentum | -0,017 (-0,092…0,049) | -2,7 % (-7,9 %–2,5 %) | 1/4 | ❌ |
| HGB vs quality | 0,001 (-0,048…0,054) | -2,8 % (-7,6 %–2,5 %) | 0/4 | ❌ |

**Portfelis: top 30 kasmet, vienodi svoriai, laikoma visą horizontą (vidurkis per kohortas):**

| Metodas | Vid. grąža (×) | Po kaštų | Mediana | Didž. nuosmukis | Apyvarta | Prieš sektoriaus ETF | Visos akcijos (EW) | SPY | IWM |
|---|---|---|---|---|---|---|---|---|---|
| Logistinė regresija | 2,00 | 1,97 | 2,00 | 0,0 % | 92,2 % | 0,18 | 2,00 | 1,82 | 1,82 |
| Random Forest | 2,00 | 1,97 | 2,00 | 0,0 % | 91,1 % | 0,18 | 2,00 | 1,82 | 1,82 |
| XGBoost | 2,00 | 1,98 | 2,00 | 0,0 % | 94,5 % | 0,18 | 2,00 | 1,82 | 1,82 |
| LightGBM | 2,00 | 1,98 | 2,00 | 0,0 % | 92,2 % | 0,18 | 2,00 | 1,82 | 1,82 |
| CatBoost | 2,00 | 1,98 | 2,00 | 0,0 % | 91,1 % | 0,18 | 2,00 | 1,82 | 1,82 |
| HGB (produkcinis) | 2,00 | 1,98 | 2,00 | 0,0 % | 93,3 % | 0,18 | 2,00 | 1,82 | 1,82 |
| Baseline: mažiausios | 2,00 | 1,96 | 2,00 | 0,0 % | 92,2 % | 0,18 | 2,00 | 1,82 | 1,82 |
| Baseline: momentum 12 mėn. | 2,00 | 1,98 | 2,00 | 0,0 % | 95,6 % | 0,18 | 2,00 | 1,82 | 1,82 |
| Baseline: kokybė | 2,00 | 1,98 | 2,00 | 0,0 % | 94,4 % | 0,18 | 2,00 | 1,82 | 1,82 |
| Atsitiktinė | 2,00 | 1,98 | 2,00 | 0,0 % | 94,4 % | 0,18 | 2,00 | 1,82 | 1,82 |

Kaštai (prielaida, round-trip): < 300 mln. $ – 2 %, 0,3–2 mlrd. – 1 %, > 2 mlrd. – 0,3 %. Su likvidumo filtru (≥ 1 mln. $ per dieną): HGB (produkcinis) 2,00×; Baseline: mažiausios 2,00×

**Kalibracija (HGB (produkcinis)):** . Rodyti tikimybes: NE.

**Pagal metus (AUC / P@30):**

| Metai | HGB (produkcinis) | Logistinė regresija | LightGBM | Baseline: mažiausios | Baseline: momentum 12 mėn. | Baseline: kokybė |
|---|---|---|---|---|---|---|
| 2017 | 0,530 / 13,3 % | 0,557 / 6,7 % | 0,519 / 10,0 % | 0,373 / 0,0 % | 0,529 / 20,0 % | 0,470 / 13,3 % |
| 2018 | 0,594 / 3,3 % | 0,564 / 6,7 % | 0,558 / 0,0 % | 0,560 / 6,7 % | 0,569 / 10,0 % | 0,528 / 6,7 % |
| 2019 | 0,488 / 10,0 % | 0,565 / 13,3 % | 0,550 / 3,3 % | 0,472 / 6,7 % | 0,501 / 3,3 % | 0,578 / 10,0 % |
| 2020 | 0,445 / 3,3 % | 0,506 / 3,3 % | 0,451 / 6,7 % | 0,462 / 0,0 % | 0,484 / 10,0 % | 0,427 / 13,3 % |

## Požymių analizė (tiriamoji – NE naudota modeliui parinkti)

**Ablation (3×, HGB ir logit, embargo walk-forward 2017–2021):**

| Rinkinys | HGB AUC | HGB AUC dydžio viduje | HGB P@30 | Logit AUC | Logit AUC dydžio viduje | Logit P@30 |
|---|---|---|---|---|---|---|
| base | 0,600 | 0,550 | 10,0 % | 0,600 | 0,550 | 10,0 % |

**Kiekvienas požymis atskirai (2017–2021, 3×):** AUC ir AUC dydžio kvintilių viduje (ar informacija ne vien dėl dydžio).

| Požymis | AUC | Kryptis | AUC dydžio viduje | Koreliacija su dydžiu | Trūksta |
|---|---|---|---|---|---|
| rev_g | 0,747 | + | 0,747 | -0,02 | 0,0 % |
| ps | 0,441 | − | 0,440 | -0,00 | 0,0 % |
| gm_stab | 0,539 | + | 0,551 | 0,03 | 0,0 % |
| rs12 | 0,464 | − | 0,451 | -0,01 | 0,0 % |
| roic | 0,476 | − | 0,453 | 0,02 | 0,0 % |
| opmargin_chg | 0,469 | − | 0,456 | -0,02 | 0,0 % |
| cash_runway_y | 0,460 | − | 0,457 | -0,01 | 0,0 % |
| rev_cagr3 | 0,480 | − | 0,461 | -0,05 | 0,0 % |
| gp_g | 0,484 | − | 0,464 | 0,01 | 0,0 % |
| asset_turn | 0,469 | − | 0,465 | -0,06 | 0,0 % |
| g0 | 0,527 | + | 0,532 | -0,02 | 0,0 % |
| int_cov | 0,511 | + | 0,530 | -0,01 | 0,0 % |
| netdebt_ebitda | 0,519 | + | 0,529 | 0,04 | 0,0 % |
| ev_sales | 0,517 | + | 0,527 | -0,01 | 0,0 % |
| current_ratio | 0,469 | − | 0,473 | -0,00 | 0,0 % |
| rs_sector12 | 0,521 | + | 0,523 | -0,00 | 0,0 % |
| vol12 | 0,515 | + | 0,522 | 0,00 | 0,0 % |
| asset_g | 0,511 | + | 0,480 | -0,01 | 0,0 % |
| log_mcap | 0,395 | − | 0,481 | 1,00 | 0,0 % |
| rnd_int | 0,476 | − | 0,481 | 0,01 | 0,0 % |
| mom3 | 0,545 | + | 0,518 | -0,04 | 0,0 % |
| dist_low | 0,488 | − | 0,483 | 0,01 | 0,0 % |
| cfo_pos_share | 0,492 | − | 0,517 | -0,01 | 0,0 % |
| ebitda_g | 0,513 | + | 0,515 | 0,00 | 0,0 % |
| accel | 0,495 | − | 0,487 | 0,01 | 0,0 % |
| ret12 | 0,497 | − | 0,511 | 0,01 | 0,0 % |
| liq | 0,498 | − | 0,511 | 0,03 | 0,0 % |
| mdd12 | 0,492 | − | 0,489 | -0,01 | 0,0 % |
| roa | 0,498 | − | 0,508 | 0,03 | 0,0 % |
| gm_up | 0,494 | − | 0,507 | -0,01 | 0,0 % |
| fcf_yield | 0,512 | + | 0,507 | -0,01 | 0,0 % |
| ebitda_margin_chg | 0,492 | − | 0,504 | 0,03 | 0,0 % |
| dilution | 0,495 | − | 0,504 | 0,02 | 0,0 % |
| ebitda_ev | 0,496 | − | 0,502 | 0,02 | 0,0 % |
| g1 | 0,504 | + | 0,498 | 0,01 | 0,0 % |
| mom6 | 0,510 | + | 0,502 | -0,01 | 0,0 % |
| fcf_conv | 0,505 | + | 0,502 | -0,02 | 0,0 % |
| sbc_rev | 0,495 | − | 0,499 | 0,00 | 0,0 % |
| gm | 0,502 | + | 0,501 | 0,02 | 0,0 % |
| debt_g | 0,507 | + | 0,501 | -0,03 | 0,0 % |
| bm | 0,500 | − | 0,500 | 0,00 | 0,0 % |

**Permutacinė svarba (HGB, testo metai, AUC kritimas):** rev_g 0,1389, log_mcap 0,0730, mom6 0,0181, sbc_rev 0,0095, dilution 0,0077, rnd_int 0,0075, accel 0,0066, current_ratio 0,0057, fcf_yield 0,0053, gp_g 0,0042, asset_g 0,0023, ebitda_g 0,0018

**Multikolinearumas:** stipriai koreliuotos poros (|ρ| ≥ 0,8): nėra. VIF > 10: nėra

## Komponentų balai kaip atskiri reitingai (3×, 2017–2021)

| Komponentas | AUC | AUC dydžio viduje | P@30 | Top 10 % |
|---|---|---|---|---|
| growth | 0,600 | 0,550 | 10,0 % | 10,0 % |

Rizikos balas vertintas apverstas (mažesnė rizika = aukščiau). Komponentai rodomi kaip aprašomieji signalai; bendras balas – tik modelio procentilis.

## Jautrumas: įmonės be kainų (3×, 2017–2021)

**REALŪS STEBĖJIMAI (tik įmonės su kainomis):**

| Metodas | AUC | P@30 | Top 10 % | Top 30 vid. grąža |
|---|---|---|---|---|
| HGB (produkcinis) | 0,687 | 28,0 % | 26,5 % | 1,70 |
| Logistinė regresija | 0,736 | 35,3 % | 34,5 % | 1,88 |
| Baseline: mažiausios | 0,605 | 16,0 % | 15,5 % | 1,40 |
| Baseline: momentum 12 mėn. | 0,497 | 9,3 % | 9,0 % | 1,23 |
| Baseline: kokybė | 0,477 | 10,7 % | 10,5 % | 1,27 |

**HIPOTETINIAI SCENARIJAI (priskirtos grąžos – prielaidos, ne faktai):**

*conservative* – prielaidos: {"bankrupt": 0.0, "delisted_other": 0.1, "unknown": 0.1, "acquired": 1.0, "went_private": 1.0, "no_exit": ["fixed", 0.8]}

| Metodas | AUC | P@30 | Top 10 % | Top 30 vid. grąža | Be kainų įmonių top 30 |
|---|---|---|---|---|---|
| HGB (produkcinis) | 0,685 | 26,0 % | 23,9 % | 1,64 | 10,7 % |
| Logistinė regresija | 0,734 | 32,7 % | 29,1 % | 1,80 | 11,3 % |
| Baseline: mažiausios | 0,608 | 14,7 % | 14,8 % | 1,35 | 12,0 % |
| Baseline: momentum 12 mėn. | 0,493 | 9,3 % | 10,0 % | 1,23 | 0,0 % |
| Baseline: kokybė | 0,482 | 7,3 % | 9,6 % | 1,17 | 10,7 % |

*base* – prielaidos: {"bankrupt": 0.05, "delisted_other": 0.3, "unknown": 0.3, "acquired": 1.3, "went_private": 1.25, "no_exit": ["bootstrap", 0.9]}

| Metodas | AUC | P@30 | Top 10 % | Top 30 vid. grąža | Be kainų įmonių top 30 |
|---|---|---|---|---|---|
| HGB (produkcinis) | 0,673 | 27,5 % | 25,1 % | 1,69 | 10,7 % |
| Logistinė regresija | 0,718 | 33,9 % | 30,8 % | 1,85 | 11,3 % |
| Baseline: mažiausios | 0,603 | 15,1 % | 15,2 % | 1,39 | 12,0 % |
| Baseline: momentum 12 mėn. | 0,493 | 9,3 % | 10,0 % | 1,23 | 0,0 % |
| Baseline: kokybė | 0,487 | 8,3 % | 10,3 % | 1,21 | 10,7 % |

*optimistic* – prielaidos: {"bankrupt": 0.1, "delisted_other": 0.5, "unknown": 0.5, "acquired": 1.5, "went_private": 1.4, "no_exit": ["bootstrap", 1.0]}

| Metodas | AUC | P@30 | Top 10 % | Top 30 vid. grąža | Be kainų įmonių top 30 |
|---|---|---|---|---|---|
| HGB (produkcinis) | 0,673 | 26,8 % | 24,6 % | 1,69 | 10,7 % |
| Logistinė regresija | 0,717 | 33,1 % | 30,1 % | 1,85 | 11,3 % |
| Baseline: mažiausios | 0,605 | 15,2 % | 15,5 % | 1,41 | 12,0 % |
| Baseline: momentum 12 mėn. | 0,493 | 9,3 % | 10,0 % | 1,23 | 0,0 % |
| Baseline: kokybė | 0,488 | 8,7 % | 10,5 % | 1,23 | 10,7 % |

Įmonių skaičius pagal metus: 2017: su kaina 400, be kainos 60; 2018: su kaina 400, be kainos 60; 2019: su kaina 400, be kainos 60; 2020: su kaina 400, be kainos 60; 2021: su kaina 400, be kainos 60
