# INVESTAI V3 – DUOMENŲ KOKYBĖ

Automatiškai sugeneruota 2026-12-04T16:19:46+00:00. Duomenų versija `v3-e4f9cb507f54bffe-dbf4588c`, konfigūracija `d756a89ee3648d41`, Git `bb89d11ac8e34115f6ee052ccd3d02dd972cdf45`. V2 failai nekeisti.

## 1. Aprėptis

| Rodiklis | Reikšmė |
|---|---|
| CIK istorinėje visatoje (2012+) | 11593 |
| Su V3 XBRL eilutėmis | 9305 |
| Su kainomis | 4344 |
| Kohortų eilučių (2012–2021) | 15367 |
| Unikalių CIK | 2525 |
| Eilučių be kainų (tik jautrumui) | 2037 |
| Senojoje visatoje | 98,6 % |
| Tapatybės patikra (viešoji dalis / kapitalizacija) | ok: 14332, no_public_float: 1035 |

| Metai | Biržoje (PIT) | Be XBRL | Be kainos | Tapatybės neatitikimas (atmesta) | Be požymių | < 30 mln. / < 1 $ | Su kaina | Be kainos (jautrumui) | Pasenę duomenys (> 200 d.) |
|---|---|---|---|---|---|---|---|---|---|
| 2012 | 5084 | 798 | 2481 | 37 | 577 | 141 | 1050 | 334 | 19 |
| 2013 | 5194 | 831 | 2442 | 31 | 610 | 114 | 1166 | 295 | 29 |
| 2014 | 5379 | 863 | 2442 | 24 | 661 | 133 | 1256 | 281 | 34 |
| 2015 | 5422 | 895 | 2310 | 23 | 718 | 150 | 1326 | 241 | 28 |
| 2016 | 5276 | 903 | 2050 | 23 | 731 | 155 | 1414 | 213 | 42 |
| 2017 | 5295 | 958 | 1885 | 25 | 791 | 171 | 1465 | 173 | 40 |
| 2018 | 5363 | 1017 | 1726 | 38 | 698 | 226 | 1658 | 150 | 17 |
| 2019 | 5369 | 1059 | 1561 | 46 | 683 | 216 | 1804 | 135 | 26 |
| 2020 | 5704 | 1130 | 1575 | 58 | 815 | 142 | 1984 | 107 | 31 |
| 2021 | 6636 | 1302 | 1918 | 52 | 963 | 157 | 2244 | 108 | 41 |

## 2. Tikslai

| Tikslas | Pažymėta | Teigiamų | Būsenos |
|---|---|---|---|
| 3× per 36 mėn. | 15359 | 772 | complete: 15359, price_gap: 8 |
| 5× per 36 mėn. | 15359 | 214 | complete: 15359, price_gap: 8 |
| 10× per 60 mėn. | 13113 | 96 | complete: 13113, incomplete_window: 2244, price_gap: 10 |

| Metai | 3× per 36 mėn. | 5× per 36 mėn. | 10× per 60 mėn. |
|---|---|---|---|
| 2012 | 5,3 % | 1,2 % | 0,6 % |
| 2013 | 1,1 % | 0,2 % | 0,3 % |
| 2014 | 3,1 % | 0,8 % | 0,6 % |
| 2015 | 3,5 % | 0,5 % | 1,4 % |
| 2016 | 4,5 % | 1,2 % | 1,6 % |
| 2017 | 7,1 % | 2,9 % | 0,4 % |
| 2018 | 13,0 % | 4,0 % | 0,5 % |
| 2019 | 3,3 % | 0,9 % | 0,6 % |
| 2020 | 4,5 % | 1,1 % | 0,7 % |
| 2021 | 3,9 % | 0,9 % | – |

**Trumpalaikis pikas ≠ realus rezultatas:** 612 atvejų per 36 mėn. kaina buvo pasiekusi 3×, bet pabaigoje buvo < 3× (realiai 3× pabaigoje – 772). 10× per 60 mėn.: pikas be galutinio rezultato – 122, galutinis – 96. V3 tikslai naudoja tik galutinę grąžą.

## 3. XBRL žymos ir 2017 m. problema (D5)

| Sąvoka | Laikotarpių | V2 naudojo vėliau pateiktą reikšmę | Dalis | Iš jų skiriasi reikšmė | Paveiktų įmonių | Daugiausia (laikotarpio metai) |
|---|---|---|---|---|---|---|
| rev | 433308 | 25718 | 5,9 % | 4481 | 3277 | 2017: 10845, 2018: 5248, 2016: 1831 |
| ni | 554293 | 10261 | 1,8 % | 2373 | 2033 | 2011: 1043, 2013: 983, 2016: 910 |
| cfo | 343068 | 12317 | 3,6 % | 1380 | 2868 | 2017: 4597, 2016: 3313, 2018: 1230 |
| gp | 220283 | 0 | 0,0 % | 0 | 0 |  |
| opinc | 420318 | 0 | 0,0 % | 0 | 0 |  |

Laikotarpių, kur yra ir „Revenues“, ir ASC 606 žyma: 37703; iš jų reikšmė skiriasi > 1 % (bendros vs veiklos pajamos): 14656. V3 tokiu atveju ima anksčiausiai pateiktą; tą pačią dieną – prioritetinę (ASC 606).

## 4. Duomenų šviežumas: V2 vs V3

![Šviežumas](docs/v3/freshness_v2_v3.png)

| Data | Įmonių | V2: šviežių dalis | V3: šviežių dalis | V2: amžiaus mediana | V3: amžiaus mediana |
|---|---|---|---|---|---|
| 2013-03-31 | 4279 | 62,6 % | 65,1 % | 90.0 | 90.0 |
| 2013-06-30 | 4312 | 65,6 % | 68,3 % | 91.0 | 91.0 |
| 2013-09-30 | 4332 | 67,3 % | 69,0 % | 92.0 | 92.0 |
| 2013-12-31 | 4363 | 67,8 % | 68,9 % | 92.0 | 92.0 |
| 2014-03-31 | 4400 | 65,7 % | 67,1 % | 90.0 | 90.0 |
| 2014-06-30 | 4444 | 67,3 % | 68,7 % | 91.0 | 91.0 |
| 2014-09-30 | 4488 | 68,0 % | 69,1 % | 92.0 | 92.0 |
| 2014-12-31 | 4516 | 68,0 % | 69,0 % | 92.0 | 92.0 |
| 2015-03-31 | 4509 | 67,1 % | 68,1 % | 90.0 | 90.0 |
| 2015-06-30 | 4551 | 67,7 % | 68,9 % | 91.0 | 91.0 |
| 2015-09-30 | 4556 | 68,2 % | 69,1 % | 92.0 | 92.0 |
| 2015-12-31 | 4527 | 67,9 % | 68,6 % | 92.0 | 92.0 |
| 2016-03-31 | 4473 | 67,2 % | 68,2 % | 91.0 | 91.0 |
| 2016-06-30 | 4464 | 67,1 % | 68,9 % | 91.0 | 91.0 |
| 2016-09-30 | 4403 | 66,5 % | 69,0 % | 92.0 | 92.0 |
| 2016-12-31 | 4373 | 66,2 % | 69,3 % | 92.0 | 92.0 |
| 2017-03-31 | 4351 | 43,2 % | 68,2 % | 90.0 | 90.0 |
| 2017-06-30 | 4357 | 43,8 % | 68,8 % | 91.0 | 91.0 |
| 2017-09-30 | 4352 | 39,0 % | 68,8 % | 92.0 | 92.0 |
| 2017-12-31 | 4337 | 32,5 % | 68,6 % | 184.0 | 92.0 |
| 2018-03-31 | 4331 | 25,7 % | 65,2 % | 182.0 | 90.0 |
| 2018-06-30 | 4365 | 42,5 % | 71,0 % | 91.0 | 91.0 |
| 2018-09-30 | 4378 | 59,1 % | 74,8 % | 92.0 | 92.0 |
| 2018-12-31 | 4346 | 65,3 % | 76,3 % | 92.0 | 92.0 |
| 2019-03-31 | 4325 | 65,3 % | 73,1 % | 90.0 | 90.0 |
| 2019-06-30 | 4341 | 70,1 % | 76,4 % | 91.0 | 91.0 |
| 2019-09-30 | 4336 | 72,3 % | 76,9 % | 92.0 | 92.0 |
| 2019-12-31 | 4310 | 73,2 % | 77,0 % | 92.0 | 92.0 |
| 2020-03-31 | 4295 | 71,8 % | 74,9 % | 91.0 | 91.0 |
| 2020-06-30 | 4309 | 72,6 % | 75,6 % | 91.0 | 91.0 |
| 2020-09-30 | 4427 | 73,3 % | 75,2 % | 92.0 | 92.0 |
| 2020-12-31 | 4574 | 71,4 % | 73,2 % | 92.0 | 92.0 |
| 2021-03-31 | 4895 | 66,3 % | 68,4 % | 90.0 | 90.0 |
| 2021-06-30 | 5014 | 66,5 % | 68,0 % | 91.0 | 91.0 |
| 2021-09-30 | 5156 | 67,2 % | 68,4 % | 92.0 | 92.0 |
| 2021-12-31 | 5334 | 67,0 % | 68,2 % | 92.0 | 92.0 |
| 2022-03-31 | 5367 | 65,5 % | 67,1 % | 90.0 | 90.0 |
| 2022-06-30 | 5345 | 67,0 % | 68,1 % | 91.0 | 91.0 |
| 2022-09-30 | 5311 | 67,7 % | 68,8 % | 92.0 | 92.0 |
| 2022-12-31 | 5141 | 69,6 % | 71,0 % | 92.0 | 92.0 |

## 5. Finansinių duomenų auditas

Pajamų pataisymai: {'periods': 433357, 'multi_value': 93163, 'share': 0.215, 'policy': 'V3 naudoja ANKSČIAUSIAI pateiktą (originalią) reikšmę – vėlesni pataisymai ankstesnėms prognozėms nenaudojami'}

**Finansinių metų pabaigos mėnuo (įmonių):** 1: 253, 2: 55, 3: 220, 4: 75, 5: 42, 6: 303, 7: 58, 8: 63, 9: 259, 10: 85, 11: 35, 12: 5499

**Pateikimo vėlavimas (dienos nuo laikotarpio pabaigos):**

| Laikotarpio metai | Mediana | 90 % | n |
|---|---|---|---|
| 2010 | 403.0 | 440.0 | 18848 |
| 2011 | 45.0 | 423.0 | 24989 |
| 2012 | 40.0 | 349.40000000000146 | 26547 |
| 2013 | 41.0 | 364.70000000000437 | 26632 |
| 2014 | 41.0 | 105.0 | 26238 |
| 2015 | 40.0 | 89.0 | 25716 |
| 2016 | 40.0 | 95.0 | 25474 |
| 2017 | 40.0 | 403.0 | 26811 |
| 2018 | 40.0 | 85.0 | 26557 |
| 2019 | 39.0 | 72.0 | 25292 |
| 2020 | 39.0 | 74.0 | 23879 |
| 2021 | 39.0 | 64.0 | 22145 |
| 2022 | 39.0 | 62.0 | 21109 |
| 2023 | 39.0 | 61.0 | 20000 |
| 2024 | 38.0 | 61.0 | 18848 |
| 2025 | 38.0 | 58.0 | 17655 |

**Duomenų amžius prognozės dieną:**

| Kohorta | Mediana, d. | Pasenę (> 200 d.) |
|---|---|---|
| 2012 | 92.0 | 1,8 % |
| 2013 | 92.0 | 2,5 % |
| 2014 | 92.0 | 2,7 % |
| 2015 | 92.0 | 2,1 % |
| 2016 | 92.0 | 3,0 % |
| 2017 | 92.0 | 2,7 % |
| 2018 | 92.0 | 1,0 % |
| 2019 | 92.0 | 1,4 % |
| 2020 | 92.0 | 1,6 % |
| 2021 | 92.0 | 1,8 % |

**Naudotos pajamų žymos:** Revenues: 6331, RevenueFromContractWithCustomerExcludingAssessedTax: 4404, SalesRevenueNet: 3092, SalesRevenueGoodsNet: 767, RevenueFromContractWithCustomerIncludingAssessedTax: 737, RevenuesNetOfInterestExpense: 36

## 6. Praleistos reikšmės

| Požymis | Grupė | Trūksta |
|---|---|---|
| log_mcap | base | 0,0 % |
| fcf_yield | base | 0,31 % |
| bm | base | 1,53 % |
| roa | base | 0,37 % |
| rev_g | base | 7,56 % |
| g0 | base | 2,55 % |
| g1 | base | 4,02 % |
| accel | base | 0,0 % |
| gm | base | 42,45 % |
| gm_up | base | 0,0 % |
| rs12 | base | 3,45 % |
| ret12 | base | 3,45 % |
| dist_low | base | 0,0 % |
| dilution | base | 5,1 % |
| ebitda_g | base | 36,93 % |
| asset_g | base | 3,8 % |
| rnd_int | base | 66,64 % |
| ps | base | 1,49 % |
| rev_cagr3 | growth | 25,83 % |
| gp_g | growth | 46,85 % |
| ebitda_margin_chg | growth | 23,09 % |
| opmargin_chg | growth | 23,09 % |
| cash_runway_y | health | 3,21 % |
| netdebt_ebitda | health | 34,81 % |
| fcf_conv | health | 34,76 % |
| int_cov | health | 47,33 % |
| debt_g | health | 45,68 % |
| current_ratio | health | 15,71 % |
| sbc_rev | dilution | 13,75 % |
| ev_sales | valuation | 2,16 % |
| ebitda_ev | valuation | 16,71 % |
| mom3 | momentum | 0,62 % |
| mom6 | momentum | 1,63 % |
| rs_sector12 | momentum | 5,52 % |
| vol12 | momentum | 1,69 % |
| mdd12 | momentum | 1,16 % |
| liq | momentum | 0,33 % |
| gm_stab | quality | 32,36 % |
| roic | quality | 23,9 % |
| asset_turn | quality | 0,09 % |
| cfo_pos_share | quality | 2,08 % |

## 7. Apsaugos testai

| Testas | Rezultatas | Detalės |
|---|---|---|
| duomenų versija žinoma (SHA-256 visiems šaltiniams + kainų maiša) | ✅ | `{"companyfacts": "066a1798bbe4", "submissions": "d111d7c2786d", "company_tickers_exchange": "d5bd684c242f", "yahoo_prices": "dbf4588c5e43", "prices": ` |
| mėnesinių kainų datų suderinimas (2016-12) | ✅ | `{"checked": ["AAPL", "MSFT", "KO", "XOM", "JPM"], "mismatch": {}}` |
| skaidymai atstatyti (faktinė kaina) ir dividendai įskaičiuoti tik į grąžą | ✅ | `{"as_traded_2016_12": {"AAPL": 115.82, "NVDA": 106.74, "KO": 41.46}, "ko_total_return_gt_price_return": true}` |
| nėra pasikartojančių įmonės-datos įrašų (su kainomis) | ✅ | `{"duplicates": 0}` |
| nėra pasikartojančių įmonės-datos įrašų (be kainų) | ✅ | `{"duplicates": 0}` |
| nėra tickerio pakartotinio naudojimo užteršimo (viešoji akcijų dalis / kapitalizacija tikrinta) | ✅ | `{"mismatch_rows_in_data": 0, "share_unchecked_no_public_float": 0.0674}` |
| trūkstami / išbraukimo rezultatai niekada nelaikomi sėkme; tikslas = slenkstis | ✅ | `{"violations": 0}` |
| tikslo horizontas teisingas (36 / 60 mėn.) | ✅ | `{"bad": 0}` |
| kiekviena eilutė – tuo metu biržoje listinguota įmonė (PIT visata) | ✅ | `{"checked": 500, "bad": 0}` |
| nėra ateities finansinių duomenų (V3, filed ≤ t) | ✅ | `{"checked": 300, "differences": 0}` |
| nėra ateities kainų (mėnuo ≤ t; be nebaigto mėnesio) | ✅ | `{"future_rows_tickers": 0, "bad_rows": 0}` |
| deterministinis mokymas (du kartus → identiškos prognozės) | ✅ | `{"logit": 0.0, "rf": 0.0, "xgb": 0.0, "lgbm": 0.0, "cat": 0.0, "hgb": 0.0}` |
| embargo ir purging (y3x36, testas 2017) | ✅ | `{"train_years": [2012, 2013, 2014], "max_label_end": "2017-12-01"}` |
| embargo ir purging (y3x36, testas 2018) | ✅ | `{"train_years": [2012, 2013, 2014, 2015], "max_label_end": "2018-12-01"}` |
| embargo ir purging (y3x36, testas 2019) | ✅ | `{"train_years": [2012, 2013, 2014, 2015, 2016], "max_label_end": "2019-12-01"}` |
| embargo ir purging (y3x36, testas 2020) | ✅ | `{"train_years": [2012, 2013, 2014, 2015, 2016, 2017], "max_label_end": "2020-12-01"}` |
| embargo ir purging (y3x36, testas 2021) | ✅ | `{"train_years": [2012, 2013, 2014, 2015, 2016, 2017, 2018], "max_label_end": "2021-12-01"}` |
| 2022 m. holdout nenaudojamas V3 mokymui / vertinimui / pasirinkimui | ✅ | `{"years_used": [2017, 2018, 2019, 2020, 2021]}` |
| embargo ir purging (y5x36, testas 2017) | ✅ | `{"train_years": [2012, 2013, 2014], "max_label_end": "2017-12-01"}` |
| embargo ir purging (y5x36, testas 2018) | ✅ | `{"train_years": [2012, 2013, 2014, 2015], "max_label_end": "2018-12-01"}` |
| embargo ir purging (y5x36, testas 2019) | ✅ | `{"train_years": [2012, 2013, 2014, 2015, 2016], "max_label_end": "2019-12-01"}` |
| embargo ir purging (y5x36, testas 2020) | ✅ | `{"train_years": [2012, 2013, 2014, 2015, 2016, 2017], "max_label_end": "2020-12-01"}` |
| embargo ir purging (y5x36, testas 2021) | ✅ | `{"train_years": [2012, 2013, 2014, 2015, 2016, 2017, 2018], "max_label_end": "2021-12-01"}` |
| 2022 m. holdout nenaudojamas V3 mokymui / vertinimui / pasirinkimui | ✅ | `{"years_used": [2017, 2018, 2019, 2020, 2021]}` |
| embargo ir purging (y10x60, testas 2020) | ✅ | `{"train_years": [2012, 2013, 2014, 2015], "max_label_end": "2020-12-01"}` |
| 2022 m. holdout nenaudojamas V3 mokymui / vertinimui / pasirinkimui | ✅ | `{"years_used": [2020]}` |
| embargo ir purging (y3x36, testas 2017) | ✅ | `{"train_years": [2012, 2013, 2014], "max_label_end": "2017-12-01"}` |
| embargo ir purging (y3x36, testas 2018) | ✅ | `{"train_years": [2012, 2013, 2014, 2015], "max_label_end": "2018-12-01"}` |
| embargo ir purging (y3x36, testas 2019) | ✅ | `{"train_years": [2012, 2013, 2014, 2015, 2016], "max_label_end": "2019-12-01"}` |
| embargo ir purging (y3x36, testas 2020) | ✅ | `{"train_years": [2012, 2013, 2014, 2015, 2016, 2017], "max_label_end": "2020-12-01"}` |
| embargo ir purging (y3x36, testas 2021) | ✅ | `{"train_years": [2012, 2013, 2014, 2015, 2016, 2017, 2018], "max_label_end": "2021-12-01"}` |
| balai normalizuoti 0–100 | ✅ | `{"score_growth": 0, "score_health": 0, "score_valuation": 0, "score_momentum": 0, "score_quality": 0, "score_risk": 0, "score_data_quality": 0}` |
| balai normalizuoti 0–100 | ✅ | `{"score_growth": 0, "score_health": 0, "score_valuation": 0, "score_momentum": 0, "score_quality": 0, "score_risk": 0, "score_data_quality": 0}` |
| balai normalizuoti 0–100 | ✅ | `{"score_growth": 0, "score_health": 0, "score_valuation": 0, "score_momentum": 0, "score_quality": 0, "score_risk": 0, "score_data_quality": 0}` |
| balai normalizuoti 0–100 | ✅ | `{"score_growth": 0, "score_health": 0, "score_valuation": 0, "score_momentum": 0, "score_quality": 0, "score_risk": 0, "score_data_quality": 0}` |
| prognozių snapshot'ai nekeičiami (SHA-256 sutampa su manifestu) | ✅ | `{"files": 8, "changed_or_missing": []}` |
