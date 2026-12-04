# INVESTAI V3 – VALIDAVIMO REZULTATAI

Automatiškai sugeneruota 2026-12-04T16:19:46+00:00. Duomenų versija `v3-e4f9cb507f54bffe-dbf4588c`, konfigūracija `d756a89ee3648d41`. 2022 m. kohorta (V2 holdout) V3 vertinime NENAUDOJAMA.

**Iš anksto užregistruota pranašumo taisyklė:** Modelis turi pranašumą prieš baseline, jei VISI: (1) AUC skirtumo bootstrap 95 % PI apatinė riba > 0; (2) P@30 skirtumo bootstrap 95 % PI apatinė riba > 0; (3) P@30 didesnis bent 4 iš 5 testo metų (10x60: 3 iš 4).

## 3× per 36 mėn.

| Testo kohorta | Mokymo kohortos | Mokymo eil. | Testo eil. |
|---|---|---|---|
| 2017 | 2012–2014 | 3472 | 1465 |
| 2018 | 2012–2015 | 4798 | 1658 |
| 2019 | 2012–2016 | 6212 | 1804 |
| 2020 | 2012–2017 | 7677 | 1984 |
| 2021 | 2012–2018 | 9335 | 2236 |

| Modelis | AUC | PR-AUC | AUC dydžio viduje | P@10 | P@30 (95 % PI) | Top 10 % | Recall top 10 % |
|---|---|---|---|---|---|---|---|
| Logistinė regresija | 0,619 | 0,086 | 0,552 | 4,0 % | 10,7 % (6,7 %–16,6 %) | 8,6 % | 14,1 % |
| Random Forest | 0,649 | 0,083 | 0,637 | 10,0 % | 8,0 % (4,6 %–13,5 %) | 11,1 % | 18,2 % |
| XGBoost | 0,611 | 0,078 | 0,598 | 8,0 % | 8,7 % (5,1 %–14,3 %) | 9,4 % | 15,5 % |
| LightGBM | 0,592 | 0,074 | 0,599 | 8,0 % | 11,3 % (7,2 %–17,4 %) | 10,3 % | 17,0 % |
| CatBoost | 0,594 | 0,073 | 0,591 | 6,0 % | 10,7 % (6,7 %–16,6 %) | 10,1 % | 16,6 % |
| HGB (produkcinis) | 0,614 | 0,080 | 0,593 | 12,0 % | 10,0 % (6,2 %–15,8 %) | 9,9 % | 16,2 % |
| Baseline: mažiausios | 0,623 | 0,087 | 0,498 | 4,0 % | 9,3 % (5,6 %–15,1 %) | 9,4 % | 15,5 % |
| Baseline: momentum 12 mėn. | 0,429 | 0,057 | 0,480 | 8,0 % | 14,0 % (9,3 %–20,5 %) | 9,9 % | 16,2 % |
| Baseline: kokybė | 0,431 | 0,053 | 0,459 | 8,0 % | 5,3 % (2,7 %–10,2 %) | 4,4 % | 7,2 % |
| Atsitiktinė | 0,474 | 0,056 | 0,480 | 6,0 % | 6,7 % (3,7 %–11,8 %) | 4,8 % | 7,9 % |

Bazinis dažnis: 6,1 % (n = 9147, teigiamų 554). Atsitiktinės atrankos P@30: 6,4 % (95 % 2,7 %–10,7 %).

![P@30](docs/v3/p30_y3x36.png)

**Ar modelis pranoksta paprastus baseline'us?** (bootstrap metų viduje – tikrieji intervalai gali būti platesni)

| Palyginimas | AUC skirtumas (95 %) | P@30 skirtumas (95 %) | Metų, kai P@30 geresnis | Pranašumas įrodytas |
|---|---|---|---|---|
| logit vs size | -0,003 (-0,029…0,024) | 0,9 % (-5,3 %–7,3 %) | 2/5 | ❌ |
| logit vs momentum | 0,190 (0,151…0,224) | -4,2 % (-10,7 %–2,7 %) | 0/5 | ❌ |
| logit vs quality | 0,188 (0,154…0,225) | 3,5 % (-3,3 %–9,3 %) | 4/5 | ❌ |
| rf vs size | 0,026 (0,005…0,048) | -0,1 % (-6,0 %–6,7 %) | 1/5 | ❌ |
| rf vs momentum | 0,219 (0,185…0,251) | -5,1 % (-12,0 %–2,0 %) | 0/5 | ❌ |
| rf vs quality | 0,217 (0,185…0,255) | 2,6 % (-4,0 %–8,7 %) | 2/5 | ❌ |
| xgb vs size | -0,011 (-0,035…0,016) | 0,8 % (-5,3 %–8,0 %) | 1/5 | ❌ |
| xgb vs momentum | 0,182 (0,146…0,213) | -4,2 % (-11,3 %–2,4 %) | 1/5 | ❌ |
| xgb vs quality | 0,180 (0,152…0,213) | 3,5 % (-2,0 %–10,0 %) | 2/5 | ❌ |
| lgbm vs size | -0,030 (-0,056…-0,005) | 2,5 % (-4,3 %–9,7 %) | 1/5 | ❌ |
| lgbm vs momentum | 0,163 (0,129…0,195) | -2,5 % (-9,3 %–5,0 %) | 1/5 | ❌ |
| lgbm vs quality | 0,161 (0,129…0,191) | 5,2 % (-1,3 %–12,7 %) | 3/5 | ❌ |
| cat vs size | -0,028 (-0,052…-0,002) | 2,4 % (-3,3 %–8,7 %) | 2/5 | ❌ |
| cat vs momentum | 0,165 (0,132…0,195) | -2,7 % (-10,0 %–4,7 %) | 0/5 | ❌ |
| cat vs quality | 0,163 (0,134…0,196) | 5,0 % (-1,3 %–11,3 %) | 3/5 | ❌ |
| HGB vs size | -0,008 (-0,034…0,019) | 1,5 % (-4,7 %–8,0 %) | 2/5 | ❌ |
| HGB vs momentum | 0,185 (0,150…0,217) | -3,5 % (-10,7 %–4,0 %) | 1/5 | ❌ |
| HGB vs quality | 0,183 (0,153…0,218) | 4,2 % (-2,7 %–10,7 %) | 2/5 | ❌ |

**Portfelis: top 30 kasmet, vienodi svoriai, laikoma visą horizontą (vidurkis per kohortas):**

| Metodas | Vid. grąža (×) | Po kaštų | Mediana | Didž. nuosmukis | Apyvarta | Prieš sektoriaus ETF | Visos akcijos (EW) | SPY | IWM |
|---|---|---|---|---|---|---|---|---|---|
| Logistinė regresija | 1,25 | 1,23 | 0,73 | -51,5 % | 91,7 % | -0,31 | 1,43 | 1,47 | 1,25 |
| Random Forest | 1,26 | 1,24 | 0,82 | -51,0 % | 67,5 % | -0,32 | 1,43 | 1,47 | 1,25 |
| XGBoost | 1,31 | 1,29 | 0,96 | -44,6 % | 79,2 % | -0,24 | 1,43 | 1,47 | 1,25 |
| LightGBM | 1,49 | 1,47 | 0,91 | -43,5 % | 86,7 % | -0,01 | 1,43 | 1,47 | 1,25 |
| CatBoost | 1,61 | 1,59 | 1,06 | -41,6 % | 71,7 % | 0,05 | 1,43 | 1,47 | 1,25 |
| HGB (produkcinis) | 1,38 | 1,37 | 0,97 | -44,5 % | 79,2 % | -0,16 | 1,43 | 1,47 | 1,25 |
| Baseline: mažiausios | 1,56 | 1,53 | 0,89 | -41,1 % | 71,7 % | 0,01 | 1,43 | 1,47 | 1,25 |
| Baseline: momentum 12 mėn. | 1,66 | 1,63 | 0,78 | -39,3 % | 94,2 % | 0,15 | 1,43 | 1,47 | 1,25 |
| Baseline: kokybė | 1,39 | 1,38 | 1,21 | -25,0 % | 39,2 % | -0,10 | 1,43 | 1,47 | 1,25 |
| Atsitiktinė | 1,40 | 1,39 | 1,22 | -34,2 % | 98,3 % | -0,06 | 1,43 | 1,47 | 1,25 |

Kaštai (prielaida, round-trip): < 300 mln. $ – 2 %, 0,3–2 mlrd. – 1 %, > 2 mlrd. – 0,3 %. Su likvidumo filtru (≥ 1 mln. $ per dieną): HGB (produkcinis) 1,53×; Baseline: mažiausios 1,19×; Logistinė regresija 1,83×

**Kalibracija (HGB (produkcinis)):** 2020: BSS -0,151, 2021: BSS -0,309. Rodyti tikimybes: NE.

**Pagal metus (AUC / P@30):**

| Metai | HGB (produkcinis) | Logistinė regresija | LightGBM | Baseline: mažiausios | Baseline: momentum 12 mėn. | Baseline: kokybė |
|---|---|---|---|---|---|---|
| 2017 | 0,703 / 20,0 % | 0,647 / 10,0 % | 0,702 / 16,7 % | 0,631 / 16,7 % | 0,626 / 23,3 % | 0,368 / 3,3 % |
| 2018 | 0,654 / 20,0 % | 0,645 / 26,7 % | 0,671 / 23,3 % | 0,573 / 13,3 % | 0,485 / 30,0 % | 0,468 / 10,0 % |
| 2019 | 0,720 / 3,3 % | 0,671 / 6,7 % | 0,733 / 6,7 % | 0,716 / 6,7 % | 0,347 / 6,7 % | 0,361 / 3,3 % |
| 2020 | 0,537 / 0,0 % | 0,454 / 6,7 % | 0,523 / 3,3 % | 0,644 / 3,3 % | 0,370 / 6,7 % | 0,427 / 3,3 % |
| 2021 | 0,568 / 6,7 % | 0,546 / 3,3 % | 0,566 / 6,7 % | 0,634 / 6,7 % | 0,446 / 3,3 % | 0,462 / 6,7 % |

## 5× per 36 mėn.

| Testo kohorta | Mokymo kohortos | Mokymo eil. | Testo eil. |
|---|---|---|---|
| 2017 | 2012–2014 | 3472 | 1465 |
| 2018 | 2012–2015 | 4798 | 1658 |
| 2019 | 2012–2016 | 6212 | 1804 |
| 2020 | 2012–2017 | 7677 | 1984 |
| 2021 | 2012–2018 | 9335 | 2236 |

| Modelis | AUC | PR-AUC | AUC dydžio viduje | P@10 | P@30 (95 % PI) | Top 10 % | Recall top 10 % |
|---|---|---|---|---|---|---|---|
| Logistinė regresija | 0,566 | 0,028 | 0,608 | 8,0 % | 4,7 % (2,3 %–9,3 %) | 4,2 % | 23,0 % |
| Random Forest | 0,741 | 0,035 | 0,718 | 4,0 % | 8,7 % (5,1 %–14,3 %) | 5,9 % | 32,7 % |
| XGBoost | 0,628 | 0,024 | 0,661 | 8,0 % | 5,3 % (2,7 %–10,2 %) | 5,3 % | 29,1 % |
| LightGBM | 0,665 | 0,026 | 0,673 | 6,0 % | 4,0 % (1,8 %–8,5 %) | 5,0 % | 27,9 % |
| CatBoost | 0,565 | 0,021 | 0,615 | 6,0 % | 4,7 % (2,3 %–9,3 %) | 4,8 % | 26,7 % |
| HGB (produkcinis) | 0,591 | 0,023 | 0,654 | 2,0 % | 6,0 % (3,2 %–11,0 %) | 4,2 % | 23,0 % |
| Baseline: mažiausios | 0,711 | 0,036 | 0,472 | 2,0 % | 4,0 % (1,8 %–8,5 %) | 4,2 % | 23,0 % |
| Baseline: momentum 12 mėn. | 0,403 | 0,018 | 0,497 | 6,0 % | 7,3 % (4,1 %–12,7 %) | 3,7 % | 20,6 % |
| Baseline: kokybė | 0,320 | 0,012 | 0,380 | 0,0 % | 0,0 % (0,0 %–2,5 %) | 0,7 % | 3,6 % |
| Atsitiktinė | 0,498 | 0,018 | 0,485 | 2,0 % | 2,0 % (0,7 %–5,7 %) | 1,5 % | 8,5 % |

Bazinis dažnis: 1,8 % (n = 9147, teigiamų 165). Atsitiktinės atrankos P@30: 1,9 % (95 % 0,0 %–4,0 %).

![P@30](docs/v3/p30_y5x36.png)

**Ar modelis pranoksta paprastus baseline'us?** (bootstrap metų viduje – tikrieji intervalai gali būti platesni)

| Palyginimas | AUC skirtumas (95 %) | P@30 skirtumas (95 %) | Metų, kai P@30 geresnis | Pranašumas įrodytas |
|---|---|---|---|---|
| logit vs size | -0,144 (-0,201…-0,086) | 1,0 % (-3,3 %–4,7 %) | 2/5 | ❌ |
| logit vs momentum | 0,162 (0,087…0,235) | -2,5 % (-6,7 %–2,7 %) | 2/5 | ❌ |
| logit vs quality | 0,246 (0,181…0,310) | 4,6 % (1,3 %–8,0 %) | 2/5 | ❌ |
| rf vs size | 0,030 (-0,002…0,065) | 4,9 % (-0,7 %–10,3 %) | 2/5 | ❌ |
| rf vs momentum | 0,337 (0,277…0,393) | 1,4 % (-4,0 %–7,3 %) | 1/5 | ❌ |
| rf vs quality | 0,421 (0,358…0,478) | 8,5 % (4,3 %–13,0 %) | 4/5 | ✅ |
| xgb vs size | -0,082 (-0,128…-0,031) | 2,1 % (-2,7 %–7,3 %) | 2/5 | ❌ |
| xgb vs momentum | 0,225 (0,154…0,287) | -1,4 % (-7,3 %–4,0 %) | 1/5 | ❌ |
| xgb vs quality | 0,309 (0,248…0,365) | 5,6 % (2,7 %–10,0 %) | 3/5 | ❌ |
| lgbm vs size | -0,045 (-0,091…-0,000) | 0,9 % (-3,3 %–5,3 %) | 2/5 | ❌ |
| lgbm vs momentum | 0,262 (0,197…0,321) | -2,6 % (-8,0 %–2,7 %) | 1/5 | ❌ |
| lgbm vs quality | 0,345 (0,288…0,397) | 4,4 % (1,3 %–8,0 %) | 3/5 | ❌ |
| cat vs size | -0,145 (-0,194…-0,096) | 1,1 % (-3,3 %–6,0 %) | 2/5 | ❌ |
| cat vs momentum | 0,162 (0,099…0,230) | -2,4 % (-7,7 %–3,3 %) | 1/5 | ❌ |
| cat vs quality | 0,245 (0,186…0,304) | 4,7 % (1,3 %–8,7 %) | 3/5 | ❌ |
| HGB vs size | -0,118 (-0,172…-0,067) | 3,1 % (-2,0 %–8,0 %) | 3/5 | ❌ |
| HGB vs momentum | 0,189 (0,117…0,254) | -0,4 % (-6,3 %–5,7 %) | 2/5 | ❌ |
| HGB vs quality | 0,273 (0,211…0,331) | 6,7 % (2,7 %–10,7 %) | 3/5 | ❌ |

**Portfelis: top 30 kasmet, vienodi svoriai, laikoma visą horizontą (vidurkis per kohortas):**

| Metodas | Vid. grąža (×) | Po kaštų | Mediana | Didž. nuosmukis | Apyvarta | Prieš sektoriaus ETF | Visos akcijos (EW) | SPY | IWM |
|---|---|---|---|---|---|---|---|---|---|
| Logistinė regresija | 1,18 | 1,17 | 0,60 | -57,4 % | 82,5 % | -0,29 | 1,43 | 1,47 | 1,25 |
| Random Forest | 1,71 | 1,68 | 0,74 | -50,9 % | 67,5 % | 0,20 | 1,43 | 1,47 | 1,25 |
| XGBoost | 1,31 | 1,29 | 0,79 | -50,3 % | 80,8 % | -0,22 | 1,43 | 1,47 | 1,25 |
| LightGBM | 1,19 | 1,18 | 0,68 | -50,7 % | 83,3 % | -0,33 | 1,43 | 1,47 | 1,25 |
| CatBoost | 1,37 | 1,35 | 0,82 | -48,2 % | 79,2 % | -0,15 | 1,43 | 1,47 | 1,25 |
| HGB (produkcinis) | 1,45 | 1,43 | 0,75 | -53,8 % | 88,3 % | -0,08 | 1,43 | 1,47 | 1,25 |
| Baseline: mažiausios | 1,56 | 1,53 | 0,89 | -41,1 % | 71,7 % | 0,01 | 1,43 | 1,47 | 1,25 |
| Baseline: momentum 12 mėn. | 1,66 | 1,63 | 0,78 | -39,3 % | 94,2 % | 0,15 | 1,43 | 1,47 | 1,25 |
| Baseline: kokybė | 1,39 | 1,38 | 1,21 | -25,0 % | 39,2 % | -0,10 | 1,43 | 1,47 | 1,25 |
| Atsitiktinė | 1,40 | 1,39 | 1,22 | -34,2 % | 98,3 % | -0,06 | 1,43 | 1,47 | 1,25 |

Kaštai (prielaida, round-trip): < 300 mln. $ – 2 %, 0,3–2 mlrd. – 1 %, > 2 mlrd. – 0,3 %. Su likvidumo filtru (≥ 1 mln. $ per dieną): HGB (produkcinis) 1,39×; Baseline: mažiausios 1,19×; Logistinė regresija 1,29×

**Kalibracija (HGB (produkcinis)):** 2020: BSS -0,382, 2021: BSS -0,908. Rodyti tikimybes: NE.

**Pagal metus (AUC / P@30):**

| Metai | HGB (produkcinis) | Logistinė regresija | LightGBM | Baseline: mažiausios | Baseline: momentum 12 mėn. | Baseline: kokybė |
|---|---|---|---|---|---|---|
| 2017 | 0,679 / 6,7 % | 0,600 / 0,0 % | 0,820 / 10,0 % | 0,724 / 3,3 % | 0,587 / 20,0 % | 0,224 / 0,0 % |
| 2018 | 0,668 / 16,7 % | 0,651 / 16,7 % | 0,733 / 3,3 % | 0,665 / 10,0 % | 0,455 / 10,0 % | 0,350 / 0,0 % |
| 2019 | 0,751 / 6,7 % | 0,740 / 6,7 % | 0,809 / 6,7 % | 0,764 / 3,3 % | 0,318 / 3,3 % | 0,361 / 0,0 % |
| 2020 | 0,673 / 0,0 % | 0,543 / 0,0 % | 0,637 / 0,0 % | 0,765 / 3,3 % | 0,285 / 3,3 % | 0,355 / 0,0 % |
| 2021 | 0,660 / 0,0 % | 0,581 / 0,0 % | 0,664 / 0,0 % | 0,718 / 0,0 % | 0,374 / 0,0 % | 0,323 / 0,0 % |

## 10× per 60 mėn.

| Testo kohorta | Mokymo kohortos | Mokymo eil. | Testo eil. |
|---|---|---|---|
| 2020 | 2012–2015 | 4798 | 1979 |

Praleisti testo metai (per mažai teigiamų mokymui): {2017: {'train_pos': 6, 'test_n': 1465}, 2018: {'train_pos': 9, 'test_n': 1658}, 2019: {'train_pos': 16, 'test_n': 1799}}

| Modelis | AUC | PR-AUC | AUC dydžio viduje | P@10 | P@30 (95 % PI) | Top 10 % | Recall top 10 % |
|---|---|---|---|---|---|---|---|
| Logistinė regresija | 0,390 | 0,006 | 0,343 | 0,0 % | 0,0 % (0,0 %–11,3 %) | 0,5 % | 7,1 % |
| Random Forest | 0,626 | 0,010 | 0,588 | 0,0 % | 0,0 % (0,0 %–11,3 %) | 0,0 % | 0,0 % |
| XGBoost | 0,432 | 0,006 | 0,424 | 0,0 % | 0,0 % (0,0 %–11,3 %) | 0,0 % | 0,0 % |
| LightGBM | 0,576 | 0,009 | 0,595 | 0,0 % | 0,0 % (0,0 %–11,3 %) | 0,0 % | 0,0 % |
| CatBoost | 0,442 | 0,007 | 0,491 | 0,0 % | 0,0 % (0,0 %–11,3 %) | 0,0 % | 0,0 % |
| HGB (produkcinis) | 0,454 | 0,007 | 0,391 | 0,0 % | 0,0 % (0,0 %–11,3 %) | 0,0 % | 0,0 % |
| Baseline: mažiausios | 0,683 | 0,014 | 0,414 | 0,0 % | 0,0 % (0,0 %–11,3 %) | 1,0 % | 14,3 % |
| Baseline: momentum 12 mėn. | 0,409 | 0,008 | 0,545 | 0,0 % | 0,0 % (0,0 %–11,3 %) | 1,0 % | 14,3 % |
| Baseline: kokybė | 0,476 | 0,007 | 0,647 | 0,0 % | 0,0 % (0,0 %–11,3 %) | 0,5 % | 7,1 % |
| Atsitiktinė | 0,372 | 0,006 | 0,355 | 0,0 % | 0,0 % (0,0 %–11,3 %) | 0,0 % | 0,0 % |

Bazinis dažnis: 0,7 % (n = 1979, teigiamų 14). Atsitiktinės atrankos P@30: 0,7 % (95 % 0,0 %–3,3 %).

![P@30](docs/v3/p30_y10x60.png)

**Ar modelis pranoksta paprastus baseline'us?** (bootstrap metų viduje – tikrieji intervalai gali būti platesni)

| Palyginimas | AUC skirtumas (95 %) | P@30 skirtumas (95 %) | Metų, kai P@30 geresnis | Pranašumas įrodytas |
|---|---|---|---|---|
| logit vs size | -0,291 (-0,482…-0,118) | 0,0 % (0,0 %–0,0 %) | 0/1 | ❌ |
| logit vs momentum | -0,018 (-0,254…0,200) | 0,0 % (0,0 %–0,0 %) | 0/1 | ❌ |
| logit vs quality | -0,087 (-0,265…0,092) | 0,0 % (0,0 %–0,0 %) | 0/1 | ❌ |
| rf vs size | -0,057 (-0,208…0,105) | 0,0 % (0,0 %–0,0 %) | 0/1 | ❌ |
| rf vs momentum | 0,215 (-0,017…0,454) | 0,0 % (0,0 %–0,0 %) | 0/1 | ❌ |
| rf vs quality | 0,146 (-0,071…0,350) | 0,0 % (0,0 %–0,0 %) | 0/1 | ❌ |
| xgb vs size | -0,251 (-0,416…-0,078) | 0,0 % (0,0 %–0,0 %) | 0/1 | ❌ |
| xgb vs momentum | 0,022 (-0,186…0,233) | 0,0 % (0,0 %–0,0 %) | 0/1 | ❌ |
| xgb vs quality | -0,047 (-0,211…0,105) | 0,0 % (0,0 %–0,0 %) | 0/1 | ❌ |
| lgbm vs size | -0,106 (-0,283…0,097) | 0,0 % (0,0 %–0,0 %) | 0/1 | ❌ |
| lgbm vs momentum | 0,166 (-0,002…0,357) | 0,0 % (0,0 %–0,0 %) | 0/1 | ❌ |
| lgbm vs quality | 0,098 (-0,090…0,271) | 0,0 % (0,0 %–0,0 %) | 0/1 | ❌ |
| cat vs size | -0,242 (-0,455…-0,013) | 0,0 % (0,0 %–0,0 %) | 0/1 | ❌ |
| cat vs momentum | 0,030 (-0,168…0,216) | 0,0 % (0,0 %–0,0 %) | 0/1 | ❌ |
| cat vs quality | -0,039 (-0,220…0,126) | 0,0 % (0,0 %–0,0 %) | 0/1 | ❌ |
| HGB vs size | -0,230 (-0,425…-0,045) | 0,0 % (0,0 %–0,0 %) | 0/1 | ❌ |
| HGB vs momentum | 0,043 (-0,189…0,279) | 0,0 % (0,0 %–0,0 %) | 0/1 | ❌ |
| HGB vs quality | -0,026 (-0,239…0,172) | 0,0 % (0,0 %–0,0 %) | 0/1 | ❌ |

**Portfelis: top 30 kasmet, vienodi svoriai, laikoma visą horizontą (vidurkis per kohortas):**

| Metodas | Vid. grąža (×) | Po kaštų | Mediana | Didž. nuosmukis | Apyvarta | Prieš sektoriaus ETF | Visos akcijos (EW) | SPY | IWM |
|---|---|---|---|---|---|---|---|---|---|
| Logistinė regresija | 0,75 | 0,74 | 0,45 | -59,3 % | – | -0,98 | 1,54 | 1,95 | 1,34 |
| Random Forest | 0,99 | 0,97 | 0,54 | -65,6 % | – | -0,85 | 1,54 | 1,95 | 1,34 |
| XGBoost | 1,08 | 1,06 | 0,67 | -61,7 % | – | -0,90 | 1,54 | 1,95 | 1,34 |
| LightGBM | 0,84 | 0,83 | 0,33 | -61,8 % | – | -1,04 | 1,54 | 1,95 | 1,34 |
| CatBoost | 1,29 | 1,27 | 0,60 | -51,8 % | – | -0,66 | 1,54 | 1,95 | 1,34 |
| HGB (produkcinis) | 1,05 | 1,04 | 0,60 | -56,2 % | – | -0,87 | 1,54 | 1,95 | 1,34 |
| Baseline: mažiausios | 1,21 | 1,19 | 0,47 | -54,1 % | – | -0,61 | 1,54 | 1,95 | 1,34 |
| Baseline: momentum 12 mėn. | 0,54 | 0,53 | 0,16 | -66,4 % | – | -1,30 | 1,54 | 1,95 | 1,34 |
| Baseline: kokybė | 1,31 | 1,30 | 1,15 | -20,9 % | – | -0,45 | 1,54 | 1,95 | 1,34 |
| Atsitiktinė | 1,03 | 1,03 | 0,95 | -34,2 % | – | -0,75 | 1,54 | 1,95 | 1,34 |

Kaštai (prielaida, round-trip): < 300 mln. $ – 2 %, 0,3–2 mlrd. – 1 %, > 2 mlrd. – 0,3 %. Su likvidumo filtru (≥ 1 mln. $ per dieną): HGB (produkcinis) 1,20×; Baseline: mažiausios 0,42×; Logistinė regresija 0,92×

**Kalibracija (HGB (produkcinis)):** . Rodyti tikimybes: NE.

**Pagal metus (AUC / P@30):**

| Metai | HGB (produkcinis) | Logistinė regresija | LightGBM | Baseline: mažiausios | Baseline: momentum 12 mėn. | Baseline: kokybė |
|---|---|---|---|---|---|---|
| 2020 | 0,454 / 0,0 % | 0,390 / 0,0 % | 0,576 / 0,0 % | 0,683 / 0,0 % | 0,409 / 0,0 % | 0,476 / 0,0 % |

## V2 požymiai su V3 duomenimis (2017 m. klaidos pataisos poveikis, 3×)

| Modelis | AUC | AUC dydžio viduje | P@30 |
|---|---|---|---|
| HGB (produkcinis) | 0,621 | 0,596 | 15,3 % |
| Logistinė regresija | 0,629 | 0,539 | 10,7 % |

Palyginimui V2 (V2 duomenys, tas pats embargo): HGB AUC 0,618, P@30 10,0 %; logit AUC 0,621, P@30 12,0 %.

## Požymių analizė (tiriamoji – NE naudota modeliui parinkti)

**Ablation (3×, HGB ir logit, embargo walk-forward 2017–2021):**

| Rinkinys | HGB AUC | HGB AUC dydžio viduje | HGB P@30 | Logit AUC | Logit AUC dydžio viduje | Logit P@30 |
|---|---|---|---|---|---|---|
| base | 0,621 | 0,596 | 15,3 % | 0,629 | 0,539 | 10,7 % |
| full | 0,614 | 0,593 | 10,0 % | 0,619 | 0,552 | 10,7 % |
| base+growth | 0,614 | 0,594 | 14,0 % | 0,621 | 0,531 | 9,3 % |
| full-growth | 0,618 | 0,593 | 11,3 % | 0,626 | 0,558 | 8,0 % |
| base+health | 0,613 | 0,593 | 8,0 % | 0,620 | 0,528 | 10,7 % |
| full-health | 0,621 | 0,600 | 14,0 % | 0,632 | 0,569 | 9,3 % |
| base+dilution | 0,619 | 0,596 | 12,0 % | 0,632 | 0,541 | 12,0 % |
| full-dilution | 0,606 | 0,586 | 12,0 % | 0,622 | 0,556 | 10,0 % |
| base+valuation | 0,613 | 0,590 | 12,0 % | 0,628 | 0,541 | 10,7 % |
| full-valuation | 0,613 | 0,587 | 12,7 % | 0,619 | 0,549 | 8,7 % |
| base+momentum | 0,620 | 0,600 | 13,3 % | 0,635 | 0,558 | 10,7 % |
| full-momentum | 0,610 | 0,586 | 8,7 % | 0,618 | 0,546 | 10,0 % |
| base+quality | 0,622 | 0,599 | 12,0 % | 0,636 | 0,563 | 8,0 % |
| full-quality | 0,614 | 0,598 | 10,7 % | 0,617 | 0,537 | 8,7 % |

**Kiekvienas požymis atskirai (2017–2021, 3×):** AUC ir AUC dydžio kvintilių viduje (ar informacija ne vien dėl dydžio).

| Požymis | AUC | Kryptis | AUC dydžio viduje | Koreliacija su dydžiu | Trūksta |
|---|---|---|---|---|---|
| vol12 | 0,626 | + | 0,648 | -0,44 | 1,7 % |
| mdd12 | 0,382 | − | 0,394 | 0,43 | 1,2 % |
| liq | 0,416 | − | 0,597 | 0,93 | 0,3 % |
| ebitda_ev | 0,441 | − | 0,405 | 0,21 | 16,7 % |
| dist_low | 0,483 | − | 0,588 | 0,06 | 0,0 % |
| fcf_conv | 0,528 | + | 0,580 | 0,10 | 34,8 % |
| roa | 0,421 | − | 0,435 | 0,39 | 0,4 % |
| rev_cagr3 | 0,537 | + | 0,565 | 0,07 | 25,8 % |
| int_cov | 0,430 | − | 0,444 | 0,36 | 47,3 % |
| asset_turn | 0,571 | + | 0,554 | 0,01 | 0,1 % |
| gm_stab | 0,538 | + | 0,550 | -0,31 | 32,4 % |
| fcf_yield | 0,466 | − | 0,452 | 0,22 | 0,3 % |
| sbc_rev | 0,553 | + | 0,547 | -0,18 | 13,8 % |
| ps | 0,425 | − | 0,460 | 0,10 | 1,5 % |
| mom3 | 0,403 | − | 0,540 | 0,15 | 0,6 % |
| roic | 0,443 | − | 0,465 | 0,41 | 23,9 % |
| asset_g | 0,456 | − | 0,467 | 0,03 | 3,8 % |
| gm_up | 0,511 | + | 0,531 | 0,04 | 0,0 % |
| debt_g | 0,489 | − | 0,529 | 0,12 | 45,7 % |
| ev_sales | 0,431 | − | 0,472 | 0,16 | 2,2 % |
| rnd_int | 0,555 | + | 0,527 | -0,25 | 66,6 % |
| netdebt_ebitda | 0,456 | − | 0,474 | 0,12 | 34,8 % |
| cfo_pos_share | 0,435 | − | 0,475 | 0,50 | 2,1 % |
| gp_g | 0,517 | + | 0,524 | 0,07 | 46,9 % |
| dilution | 0,558 | + | 0,524 | -0,28 | 5,1 % |
| rs12 | 0,476 | − | 0,479 | 0,21 | 3,5 % |
| ret12 | 0,430 | − | 0,479 | 0,21 | 3,5 % |
| accel | 0,518 | + | 0,520 | -0,00 | 0,0 % |
| ebitda_g | 0,504 | + | 0,481 | 0,12 | 36,9 % |
| cash_runway_y | 0,465 | − | 0,482 | 0,35 | 3,2 % |
| current_ratio | 0,507 | + | 0,483 | -0,29 | 15,7 % |
| bm | 0,514 | + | 0,483 | -0,27 | 1,5 % |
| opmargin_chg | 0,510 | + | 0,512 | 0,04 | 23,1 % |
| rev_g | 0,509 | + | 0,512 | 0,06 | 7,6 % |
| ebitda_margin_chg | 0,509 | + | 0,510 | 0,04 | 23,1 % |
| g1 | 0,506 | + | 0,509 | 0,05 | 4,0 % |
| mom6 | 0,414 | − | 0,508 | 0,20 | 1,6 % |
| g0 | 0,509 | + | 0,495 | 0,04 | 2,5 % |
| gm | 0,509 | + | 0,504 | 0,14 | 42,4 % |
| rs_sector12 | 0,484 | − | 0,504 | 0,21 | 5,5 % |
| log_mcap | 0,377 | − | 0,502 | 1,00 | 0,0 % |

**Permutacinė svarba (HGB, testo metai, AUC kritimas):** log_mcap 0,0404, vol12 0,0207, ps 0,0183, sbc_rev 0,0126, rnd_int 0,0094, asset_turn 0,0070, asset_g 0,0037, mom6 0,0030, gm_stab 0,0030, fcf_yield 0,0024, mdd12 0,0023, netdebt_ebitda 0,0017

**Multikolinearumas:** stipriai koreliuotos poros (|ρ| ≥ 0,8): log_mcap–liq 0,94; roa–roic 0,84; rs12–ret12 0,95; rs12–rs_sector12 0,96; ret12–rs_sector12 0,92; ebitda_g–ebitda_margin_chg 0,80; rnd_int–sbc_rev 0,82; ps–ev_sales 0,95; ebitda_margin_chg–opmargin_chg 0,97. VIF > 10: rs12 45.05, ret12 25.62, ps 21.14, ebitda_margin_chg 64.41, opmargin_chg 65.71, ev_sales 17.4, rs_sector12 25.41

## Komponentų balai kaip atskiri reitingai (3×, 2017–2021)

| Komponentas | AUC | AUC dydžio viduje | P@30 | Top 10 % |
|---|---|---|---|---|
| growth | 0,529 | 0,530 | 11,3 % | 8,4 % |
| health | 0,487 | 0,481 | 8,0 % | 6,4 % |
| valuation | 0,489 | 0,477 | 14,0 % | 9,5 % |
| momentum | 0,469 | 0,509 | 9,3 % | 7,8 % |
| quality | 0,446 | 0,476 | 3,3 % | 5,1 % |
| risk | 0,365 | 0,398 | 0,7 % | 1,2 % |
| data_quality | 0,517 | 0,543 | 8,0 % | 5,6 % |

Rizikos balas vertintas apverstas (mažesnė rizika = aukščiau). Komponentai rodomi kaip aprašomieji signalai; bendras balas – tik modelio procentilis.

## Jautrumas: įmonės be kainų (3×, 2017–2021)

**REALŪS STEBĖJIMAI (tik įmonės su kainomis):**

| Metodas | AUC | P@30 | Top 10 % | Top 30 vid. grąža |
|---|---|---|---|---|
| HGB (produkcinis) | 0,614 | 10,0 % | 9,9 % | 1,38 |
| Logistinė regresija | 0,619 | 10,7 % | 8,6 % | 1,25 |
| Baseline: mažiausios | 0,623 | 9,3 % | 9,4 % | 1,56 |
| Baseline: momentum 12 mėn. | 0,429 | 14,0 % | 9,9 % | 1,66 |
| Baseline: kokybė | 0,430 | 5,3 % | 4,2 % | 1,38 |

**HIPOTETINIAI SCENARIJAI (priskirtos grąžos – prielaidos, ne faktai):**

*conservative* – prielaidos: {"bankrupt": 0.0, "delisted_other": 0.1, "unknown": 0.1, "acquired": 1.0, "went_private": 1.0, "no_exit": ["fixed", 0.8]}

| Metodas | AUC | P@30 | Top 10 % | Top 30 vid. grąža | Be kainų įmonių top 30 |
|---|---|---|---|---|---|
| HGB (produkcinis) | 0,607 | 7,3 % | 8,8 % | 1,24 | 10,0 % |
| Logistinė regresija | 0,604 | 9,3 % | 7,5 % | 1,21 | 4,7 % |
| Baseline: mažiausios | 0,611 | 6,0 % | 8,2 % | 1,33 | 14,0 % |
| Baseline: momentum 12 mėn. | 0,429 | 14,0 % | 10,1 % | 1,66 | 0,0 % |
| Baseline: kokybė | 0,434 | 5,3 % | 4,0 % | 1,36 | 6,0 % |

*base* – prielaidos: {"bankrupt": 0.05, "delisted_other": 0.3, "unknown": 0.3, "acquired": 1.3, "went_private": 1.25, "no_exit": ["bootstrap", 0.9]}

| Metodas | AUC | P@30 | Top 10 % | Top 30 vid. grąža | Be kainų įmonių top 30 |
|---|---|---|---|---|---|
| HGB (produkcinis) | 0,606 | 7,6 % | 9,1 % | 1,27 | 10,0 % |
| Logistinė regresija | 0,608 | 9,4 % | 7,9 % | 1,22 | 4,7 % |
| Baseline: mažiausios | 0,617 | 6,9 % | 8,8 % | 1,41 | 14,0 % |
| Baseline: momentum 12 mėn. | 0,428 | 14,0 % | 10,1 % | 1,66 | 0,0 % |
| Baseline: kokybė | 0,434 | 5,5 % | 4,2 % | 1,38 | 6,0 % |

*optimistic* – prielaidos: {"bankrupt": 0.1, "delisted_other": 0.5, "unknown": 0.5, "acquired": 1.5, "went_private": 1.4, "no_exit": ["bootstrap", 1.0]}

| Metodas | AUC | P@30 | Top 10 % | Top 30 vid. grąža | Be kainų įmonių top 30 |
|---|---|---|---|---|---|
| HGB (produkcinis) | 0,607 | 7,7 % | 9,2 % | 1,28 | 10,0 % |
| Logistinė regresija | 0,609 | 9,4 % | 8,0 % | 1,23 | 4,7 % |
| Baseline: mažiausios | 0,617 | 6,9 % | 8,9 % | 1,44 | 14,0 % |
| Baseline: momentum 12 mėn. | 0,428 | 14,0 % | 10,1 % | 1,66 | 0,0 % |
| Baseline: kokybė | 0,434 | 5,6 % | 4,2 % | 1,39 | 6,0 % |

Įmonių skaičius pagal metus: 2017: su kaina 1465, be kainos 173; 2018: su kaina 1658, be kainos 150; 2019: su kaina 1804, be kainos 135; 2020: su kaina 1984, be kainos 107; 2021: su kaina 2236, be kainos 108

## Ateities kohortų snapshot'ai

| Data | Tipas | Įmonių | Įrašytas šiame paleidime | Modeliai |
|---|---|---|---|---|
| 2023-12-31 | future_cohort | 2230 | jau buvo (nekeista) | y3x36_hgb, y3x36_logit, y5x36_hgb, y10x60_hgb |
| 2024-12-31 | future_cohort | 2330 | jau buvo (nekeista) | y3x36_hgb, y3x36_logit, y5x36_hgb, y10x60_hgb |
| 2025-12-31 | future_cohort | 2504 | jau buvo (nekeista) | y3x36_hgb, y3x36_logit, y5x36_hgb, y10x60_hgb |
| 2026-11-30 | live | 2460 | jau buvo (nekeista) | y3x36_hgb, y3x36_logit, y5x36_hgb, y10x60_hgb |
