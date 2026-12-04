# InvestAI V4 – duomenų kokybė

Paleidimas: 2026-12-04T19:43:22+00:00 · duomenų versija `v4-e4f9cb507f54bffe-bfd4e281` · kodas `6441e82` · registracija `cdc9ac091a2c979b` · būsena **ok**

## Visata ir išlikimo šališkumas

Eilučių su kainomis: 15366; be kainų (tik finansiniai duomenys): 2037. Pašalinta eilučių be baigtinės kapitalizacijos: 0; su neįtikėtina kapitalizacija (> 6 trln. $, duomenų klaida): 1 – pavyzdžiai: [{'cik': 1041061, 'tic': 'YUM', 't': '2016-12-31', 'mcap': 2.324245968363716e+16}]. V3 šias eilutes naudojo.
Eilučių su kainomis dalis, kurių įmonė išbraukta per 36 mėn.: **3,71 %** – t. y. multibagger vertinimas praktiškai apima tik išlikusias įmones (V3 tai minėjo; V4 patikrino kode: tickeris imamas iš dabartinio SEC sąrašo).

| Metai | Biržoje | Su kainomis | Be kainų | Tapatybės neatitikimai |
|---|---|---|---|---|
| 2012 | 5084 | 1050 | 334 | 37 |
| 2013 | 5194 | 1166 | 295 | 31 |
| 2014 | 5379 | 1256 | 281 | 24 |
| 2015 | 5422 | 1326 | 241 | 23 |
| 2016 | 5276 | 1414 | 213 | 23 |
| 2017 | 5295 | 1465 | 173 | 25 |
| 2018 | 5363 | 1658 | 150 | 38 |
| 2019 | 5369 | 1804 | 135 | 46 |
| 2020 | 5704 | 1984 | 107 | 58 |
| 2021 | 6636 | 2244 | 108 | 52 |

## Dydžio grupės

Kvintilių apatinės ribos (mln. $) kiekvienais metais:

| Metai | K0 | K1 | K2 | K3 | K4 |
|---|---|---|---|---|---|
| 2012 | 30 | 257 | 859 | 2 449 | 6 986 |
| 2013 | 30 | 319 | 1 074 | 2 984 | 8 580 |
| 2014 | 31 | 300 | 1 091 | 2 983 | 9 532 |
| 2015 | 30 | 261 | 926 | 2 537 | 8 928 |
| 2016 | 30 | 296 | 1 069 | 2 958 | 9 818 |
| 2017 | 30 | 318 | 1 189 | 3 397 | 11 496 |
| 2018 | 30 | 305 | 1 086 | 2 868 | 9 781 |
| 2019 | 30 | 298 | 1 213 | 3 427 | 11 572 |
| 2020 | 30 | 290 | 1 129 | 3 569 | 12 375 |
| 2021 | 30 | 304 | 1 219 | 3 697 | 12 196 |

Eilutės pagal absoliutų dydį: < 100 mln.: 1424, 100–300 mln.: 1692, 0,3–1 mlrd.: 2816, 1–2 mlrd.: 1987, 2–10 mlrd.: 4323, > 10 mlrd.: 3124

## Tikslai pagal dydžio kvintilį

| Tikslas | Teigiamų | Su etikete | K0 | K1 | K2 | K3 | K4 |
|---|---|---|---|---|---|---|---|
| y3x36 | 772 | 15358 | 7,9 % | 7,0 % | 5,0 % | 3,0 % | 2,3 % |
| y5x36 | 214 | 15358 | 3,0 % | 1,9 % | 1,3 % | 0,5 % | 0,3 % |
| y10x60 | 96 | 13112 | 1,5 % | 1,0 % | 0,6 % | 0,1 % | 0,5 % |
| biz25 | 2963 | 14922 | 25,3 % | 24,1 % | 20,1 % | 16,8 % | 13,3 % |
| S3 | 859 | 15358 | 15,0 % | 6,7 % | 3,8 % | 1,7 % | 0,7 % |

## Išgyvenimo tikslas (visa listinguota visata)

Eilučių: 17396, iš jų su kainomis 88,3 %.
S1 (bankrotas) – be kainų 4,29 %, su kainomis 0,05 %; S2 (bankrotas ar išbraukimas be įsigijimo) – be kainų 7,39 %, su kainomis 3,33 %.
Išėjimų tipai per 36 mėn.: acquired: 709, delisted_other: 566, bankrupt: 95, went_private: 48, unknown: 6

## Naujų šaltinių aprėptis

- SEC insider (Form 3/4/5): ketvirčių gauta 61, nepavyko 3; įrašų 2815494; eilučių su insider pranešimais per 12 mėn.: 98,8 %
- Darbuotojų skaičius (dei:EntityNumberOfEmployees) – augimas apskaičiuojamas 0,9 % eilučių
- Įsigijimų išlaidos (organinio augimo atskyrimui) – 79,3 % eilučių
- Pasenę finansiniai duomenys (> 200 d.): 2,0 %

## Trūkstamos V4 požymių reikšmės (%)

| Požymis | Trūksta |
|---|---|
| emp_g | 99,050 |
| rnd_g | 68,593 |
| rnd_int | 66,634 |
| int_cov | 47,325 |
| gp_g | 46,850 |
| gm_chg | 46,661 |
| debt_g | 45,679 |
| gm | 42,451 |
| ebitda_g | 36,932 |
| ps_to_growth | 36,320 |
| debt_equity | 35,338 |
| netdebt_ebitda | 34,811 |
| fcf_conv | 34,759 |
| eq_issue_assets | 32,676 |
| eq_issue_mcap | 32,630 |
| gm_stab | 32,357 |
| rev_cagr3 | 25,830 |
| liab_assets | 24,333 |
| roic | 23,890 |
| opmargin_chg | 23,096 |
| ebitda_margin_chg | 23,096 |
| acq_int | 20,675 |
| current_ratio_chg | 19,218 |
| ebitda_ev | 16,712 |
| rev_cagr2 | 15,847 |
| current_ratio | 15,710 |
| quick_ratio | 15,710 |
| ps_hist_pct | 14,649 |
| sbc_rev | 13,751 |
| fcf_margin_chg | 8,681 |
| rev_g | 7,556 |
| rev_g_sector_pct | 7,556 |
| rev_consistency | 7,504 |
| rs_sector12 | 5,525 |
| dilution | 5,102 |
| g1 | 4,015 |
| asset_g | 3,801 |
| ret12 | 3,449 |
| rs12 | 3,449 |
| cash_runway_y | 3,208 |
| g0 | 2,551 |
| ev_sales | 2,161 |
| ev_sales_sector_pct | 2,161 |
| cfo_pos_share | 2,076 |
| fcf_margin | 1,783 |
| vol12 | 1,685 |
| mom6 | 1,627 |
| neg_equity | 1,529 |
| bm | 1,529 |
| ps | 1,490 |
| ps_sector_pct | 1,490 |
| mdd12 | 1,158 |
| mom3 | 0,625 |
| roa | 0,371 |
| liq | 0,325 |
| burn_to_cash | 0,306 |
| fcf_yield | 0,306 |
| earn_yield | 0,280 |
| asset_turn | 0,091 |
| accel | 0,000 |
| dist_low | 0,000 |
| ins_buyers12 | 0,000 |
| ins_buy_val12_mcap | 0,000 |
| ins_net_val12_mcap | 0,000 |
| ins_any_buy6 | 0,000 |
| gm_up | 0,000 |
| log_mcap | 0,000 |
