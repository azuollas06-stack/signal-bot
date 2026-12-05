# InvestAI V5 – 4.3 etapas: ketvirtiniai PIT finansiniai požymiai

Paleidimas: 2026-12-05T20:19:49.323731+00:00 → 2026-12-05T20:33:28.724693+00:00 · duomenų versija `v5s4-v4-d01cd16b41ff42ff-22206450` · būsena **ok**

## PIT ir duomenų taisyklės

- Šaltinis – SEC companyfacts per `v3.xbrl.company_series`: tik USD, 10-K / 10-Q (ir /A) formos; tam pačiam laikotarpiui – anksčiausiai pateikta versija (vėlesni pataisymai nenaudojami, kaip V3–V5).
- Ketvirčiai – iš 3 mėn. faktų arba YTD skirtumų (Q4 = metai − 9 mėn.); išvestinio ketvirčio pateikimo data – vėliausia iš naudotų.
- Datai t naudojamos tik reikšmės su pateikimo data ≤ t ir laikotarpiu ≤ t; naujausias ketvirtis senesnis nei 200 d. – požymis nežinomas.
- „Tas pats ketvirtis prieš metus“ – pabaiga ± 20 d. (skirtingi finansiniai metai, 52/53 sav.).
- Ketvirtiniai ir metiniai laikotarpiai nemaišomi; santykiai – tik tos pačios pabaigos reikšmėms.
- Trūkstama reikšmė – None (niekada 0); santykiai su vardikliu ≤ 0 – None.
- PIT apsauga: 400 atsitiktinių eilučių perskaičiuota iš faktų, nupjautų ties t – skirtumų **0**.
- Kilmė: kiekvienam požymiui saugoma (eilutė, laikotarpio pabaiga, pateikimo data, XBRL žyma).

## Požymiai ir aprėptis

| Požymis | Apibrėžimas | Formulė | Visa visata | Ne finansų įmonės | Su kainomis | Be kainų | p10 / mediana / p90 |
|---|---|---|---|---|---|---|---|
| `q_rev` | Naujausio ketvirčio pajamos | rev[q] | 97,6 % | 97,9 % | 98,0 % | 97,1 % | 5,8 / 175,1 / 2 297,8 mln. $ |
| `q_rev_yoy` | Ketvirčio pajamų metinis augimas | rev[q] / rev[q − 1 m.] − 1 (bazė > 0) | 95,6 % | 95,9 % | 96,1 % | 95,0 % | -0,214 / 0,054 / 0,508 |
| `q_rev_yoy_prev` | Ankstesnio ketvirčio metinis augimas | rev[q−1] / rev[q−1 − 1 m.] − 1 | 93,7 % | 93,9 % | 93,7 % | 93,6 % | -0,241 / 0,055 / 0,553 |
| `q_rev_accel_pp` | Pajamų augimo akceleracija (p. p.) | (q_rev_yoy − q_rev_yoy_prev) × 100 | 93,2 % | 93,4 % | 93,2 % | 93,1 % | -26,641 / -0,191 / 21,947 |
| `q_gm` | Ketvirčio bendroji marža | gp[q] / rev[q] (rev > 0) | 56,8 % | 64,8 % | 58,2 % | 54,8 % | 0,132 / 0,381 / 0,776 |
| `q_om` | Ketvirčio veiklos marža | opinc[q] / rev[q] | 82,3 % | 89,7 % | 81,5 % | 83,6 % | -0,790 / 0,068 / 0,278 |
| `q_nm` | Ketvirčio grynoji marža | ni[q] / rev[q] | 95,7 % | 96,0 % | 96,2 % | 95,0 % | -0,648 / 0,045 / 0,246 |
| `q_gm_chg_pp_yoy` | Bendrosios maržos pokytis per metus (p. p.) | (gm[q] − gm[q − 1 m.]) × 100 | 55,5 % | 63,5 % | 56,9 % | 53,5 % | -5,896 / 0,115 / 5,679 |
| `q_om_chg_pp_yoy` | Veiklos maržos pokytis per metus (p. p.) | (om[q] − om[q − 1 m.]) × 100 | 81,4 % | 88,7 % | 80,7 % | 82,5 % | -21,840 / 0,077 / 21,348 |
| `ttm_rev` | TTM pajamos | TTM rev | 97,6 % | 97,8 % | 98,0 % | 96,9 % | 23,8 / 682,1 / 8 815,2 mln. $ |
| `ttm_cfo` | TTM pinigų srautai iš veiklos | TTM cfo | 99,4 % | 99,4 % | 99,6 % | 99,1 % | -26,2 / 77,5 / 1 240,1 mln. $ |
| `ttm_capex` | TTM kapitalo investicijos | TTM capex | 86,4 % | 91,8 % | 87,0 % | 85,6 % | 0,7 / 23,4 / 429,0 mln. $ |
| `ttm_fcf` | TTM laisvasis pinigų srautas | TTM cfo − TTM capex (ta pati pabaiga) | 86,0 % | 91,4 % | 86,6 % | 85,2 % | -60,1 / 33,3 / 770,4 mln. $ |
| `ttm_fcf_margin` | TTM FCF marža | ttm_fcf / TTM rev (rev > 0, ta pati pabaiga) | 83,5 % | 89,0 % | 84,4 % | 82,3 % | -0,438 / 0,051 / 0,251 |
| `ttm_sbc` | TTM akcijomis atlyginta | TTM sbc | 88,9 % | 91,0 % | 87,7 % | 90,8 % | 1,0 / 9,4 / 71,5 mln. $ |
| `ttm_sbc_rev` | SBC / pajamos (TTM) | ttm_sbc / TTM rev | 85,9 % | 88,1 % | 85,0 % | 87,3 % | 0,003 / 0,012 / 0,156 |
| `q_cash` | Pinigai (ketvirčio pabaiga) | cash[q] | 96,5 % | 97,6 % | 96,4 % | 96,7 % | 6,4 / 83,7 / 970,6 mln. $ |
| `q_debt_lt` | Ilgalaikė skola (ketvirčio pabaiga) | debt[q] (LongTermDebt / LongTermDebtNoncurrent) | 54,0 % | 55,2 % | 54,6 % | 53,1 % | 9,3 / 510,3 / 5 334,0 mln. $ |
| `q_debt_lt_chg_yoy` | Ilgalaikės skolos pokytis per metus (USD) | debt[q] − debt[q − 1 m.] | 47,7 % | 48,7 % | 48,2 % | 46,9 % | -217,8 / 0,1 / 587,3 mln. $ |
| `q_current_ratio` | Einamojo likvidumo koeficientas | assets_cur[q] / liab_cur[q] | 84,9 % | 97,5 % | 83,9 % | 86,3 % | 0,861 / 2,022 / 6,269 |
| `q_cash_runway_y` | Pinigų rezervas metais (tik kai FCF < 0) | cash / −ttm_fcf | 25,7 % | 28,8 % | 22,1 % | 31,1 % | 0,165 / 1,320 / 11,075 |

## Aprėptis pagal metus (pasirinkti požymiai)

| Metai | q_rev | q_rev_yoy | q_rev_accel_pp | q_gm | ttm_fcf | q_current_ratio |
|---|---|---|---|---|---|---|
| 2012 | 98,2 % | 96,8 % | 93,3 % | 59,5 % | 87,5 % | 87,7 % |
| 2013 | 97,5 % | 96,3 % | 93,3 % | 58,4 % | 87,7 % | 87,2 % |
| 2014 | 97,2 % | 95,8 % | 93,8 % | 58,0 % | 87,6 % | 86,1 % |
| 2015 | 97,2 % | 95,1 % | 93,1 % | 56,5 % | 87,5 % | 86,0 % |
| 2016 | 96,4 % | 94,3 % | 92,6 % | 56,4 % | 87,5 % | 85,2 % |
| 2017 | 97,1 % | 94,9 % | 93,3 % | 59,0 % | 86,3 % | 85,8 % |
| 2018 | 98,8 % | 96,7 % | 92,9 % | 56,7 % | 86,2 % | 83,8 % |
| 2019 | 98,0 % | 95,9 % | 94,3 % | 55,6 % | 84,8 % | 82,1 % |
| 2020 | 97,9 % | 95,5 % | 93,7 % | 54,1 % | 83,0 % | 82,5 % |
| 2021 | 98,0 % | 95,2 % | 91,4 % | 54,9 % | 83,3 % | 83,6 % |

## Pagal finansų klasę

| Klasė | q_rev | q_gm | ttm_fcf | q_current_ratio |
|---|---|---|---|---|
| non_financial | 97,9 % | 64,8 % | 91,4 % | 97,5 % |
| insurer | 99,6 % | 6,8 % | 57,9 % | 8,9 % |
| other_financial | 96,8 % | 20,0 % | 51,3 % | 24,3 % |
| unknown | 66,7 % | 0,0 % | 55,6 % | 55,6 % |
| bank | 88,0 % | 0,5 % | 80,3 % | 0,2 % |

## Apribojimai

- Bendrasis pelnas žymimas ne visų įmonių (aprėptis mažesnė).
- Bankams ir draudikams bendroji marža, FCF ir einamasis likvidumas neprasmingi – strategijose jie neįtraukiami (D5).
- Anksčiausios versijos taisyklė: vėlesni pataisymai, žinomi t datai, nenaudojami (nuoseklumas su V5).
- `q_debt_lt` naudoja LongTermDebt / LongTermDebtNoncurrent (žymos gali skirtis tarp įmonių).
- Požymiai aprašomieji; modeliuose dar nenaudoti.

