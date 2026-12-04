# INVESTAI V2 – DUOMENŲ KOKYBĖ

Automatiškai sugeneruota iš paleidimo (2026-12-04T14:27:25+00:00). Duomenų versija `e4f9cb507f54bffe-3a6189f9`, konfigūracija `704c070d3536354c`.

## 1. Šaltiniai ir versijos

| Šaltinis | Dydis | SHA-256 | Last-Modified / laikas |
|---|---|---|---|
| companyfacts | 1 429 902 097 | `066a1798bbe4973a` | Fri, 04 Dec 2026 04:52:07 GMT |
| submissions | 1 579 582 423 | `d111d7c2786d9712` | Fri, 04 Dec 2026 04:59:45 GMT |
| company_tickers_exchange | 519 514 | `d5bd684c242fa193` | Wed, 02 Dec 2026 22:07:24 GMT |
| yahoo_prices | 3767 | `3a6189f955b62ba9` | 2026-12-04T14:26:00+00:00 |

## 2. Istorinė visata (SEC Submissions)

| Rodiklis | Reikšmė |
|---|---|
| CIK, kada nors listinguotos nacionalinėje biržoje ir aktualios 2012–2022 | 9987 |
| Su XBRL finansinėmis ataskaitomis | 8266 |
| Su SIC sektoriumi | 9485 |
| Su dabartiniu tickeriu | 4846 |
| Su Yahoo kainų istorija | 3767 |
| CIK su keliomis biržoje listinguotomis klasėmis | 454 |
| Listingo intervalų | 12698 |

**Dabartinė būsena:** active_listed: 4572, acquired: 2302, delisted_other: 1168, active_unlisted: 1148, bankrupt: 409, went_private: 305, unknown: 83

**Uždarytų listingo intervalų išėjimo tipai:** delisted_other: 3980, acquired: 2966, bankrupt: 548, went_private: 371, unknown: 261

**Listingo pradžios patikimumas:** 8-A12B: 9265, inferred: 3433

**Listingo pabaigos patikimumas:** document: 7799, open: 4572, approx: 327

**Listingo pradžios patikra** (8-A12B data po 2012 m. vs pirmasis Yahoo kainos mėnuo, n = 1481): per 92 d. – 77,8 %, per 365 d. – 82,7 %, mediana 20 d.

Kainų istorija prasideda > 2 m. po listingo pradžios (galimas tickerio pasikeitimas / trūkstama istorija): 213 CIK.

## 3. Kohortų eilutės pagal metus

| Metai | Biržoje (PIT) | Be XBRL | Be kainos | Kaina vėliau | Be požymių | Atmesta < 30 mln./< 1 $ | Eilutės su kaina | Be kainų (jautrumui) | Tikslas pilnas | Išėjo per langą | Langas nepasibaigęs | 3× (n) | 3× dažnis | Senojoje visatoje |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2012 | 5084 | 798 | 2481 | 99 | 577 | 149 | 1079 | 333 | 1079 | 0 | 0 | 59 | 5,5 % | 98,6 % |
| 2013 | 5194 | 831 | 2442 | 98 | 611 | 121 | 1189 | 295 | 1189 | 0 | 0 | 14 | 1,2 % | 98,3 % |
| 2014 | 5379 | 863 | 2443 | 96 | 660 | 138 | 1275 | 281 | 1275 | 0 | 0 | 39 | 3,1 % | 98,5 % |
| 2015 | 5422 | 895 | 2311 | 87 | 718 | 156 | 1342 | 241 | 1342 | 0 | 0 | 47 | 3,5 % | 98,7 % |
| 2016 | 5276 | 903 | 2051 | 82 | 732 | 161 | 1429 | 213 | 1429 | 0 | 0 | 64 | 4,5 % | 98,6 % |
| 2017 | 5295 | 958 | 1886 | 90 | 822 | 172 | 1457 | 170 | 1457 | 0 | 0 | 103 | 7,1 % | 98,6 % |
| 2018 | 5363 | 1017 | 1727 | 85 | 765 | 238 | 1616 | 137 | 1616 | 0 | 0 | 207 | 12,8 % | 98,6 % |
| 2019 | 5369 | 1059 | 1562 | 85 | 691 | 227 | 1830 | 133 | 1830 | 0 | 0 | 61 | 3,3 % | 98,8 % |
| 2020 | 5704 | 1130 | 1576 | 90 | 822 | 154 | 2022 | 107 | 2022 | 0 | 0 | 90 | 4,5 % | 98,6 % |
| 2021 | 6636 | 1302 | 1919 | 80 | 970 | 166 | 2279 | 108 | 2271 | 0 | 0 | 87 | 3,8 % | 97,8 % |
| 2022 | 6488 | 1347 | 1564 | 54 | 1010 | 332 | 2235 | 97 | 2227 | 0 | 0 | 193 | 8,7 % | 98,6 % |

Iš viso eilučių su kainomis: **17753**, su pilnu tikslu: **17737**, unikalių CIK: **2648**, teigiamų: **964**, neigiamų: **16773**, pasikartojančių (CIK, t): **0**. Eilutės be kainų (tik jautrumo analizei): **2115**.

## 4. Praleistos reikšmės

| Požymis | Trūksta |
|---|---|
| log_mcap | 0,0 % |
| fcf_yield | 4,22 % |
| bm | 1,53 % |
| roa | 1,95 % |
| rev_g | 7,5 % |
| g0 | 2,86 % |
| g1 | 4,38 % |
| accel | 0,0 % |
| gm | 42,54 % |
| gm_up | 0,0 % |
| rs12 | 2,92 % |
| ret12 | 2,92 % |
| dist_low | 0,0 % |
| dilution | 4,6 % |
| ebitda_g | 37,71 % |
| asset_g | 3,32 % |
| rnd_int | 66,55 % |
| ps | 1,54 % |

## 5. Pasiskirstymas

**Pagal kapitalizaciją (eilutės su pilnu tikslu):**

| Dydis | n | 3× dažnis |
|---|---|---|
| <100M | 1672 | 9,0 % |
| 100-300M | 1993 | 8,2 % |
| 300M-1B | 3248 | 7,4 % |
| 1-2B | 2279 | 6,1 % |
| 2-10B | 4951 | 3,5 % |
| >10B | 3593 | 2,8 % |

**Pagal sektorių (SIC padalinys):**

| Sektorius | n | 3× dažnis |
|---|---|---|
| Gamyba | 8230 | 5,9 % |
| Finansai ir nekilnojamas turtas | 3085 | 2,4 % |
| Paslaugos | 2572 | 7,1 % |
| Transportas, ryšiai, komunalinės | 1337 | 3,6 % |
| Mažmeninė prekyba | 1069 | 5,0 % |
| Kasyba ir energetika | 584 | 8,9 % |
| Didmeninė prekyba | 546 | 5,9 % |
| Statyba | 263 | 13,7 % |
| Žemės ūkis | 48 | 0,0 % |
| Nežinoma | 3 | 0,0 % |

## 6. Kainų korekcija

Senoji versija kapitalizacijai naudojo dividendais pakoreguotą kainą. Santykis adjclose / close data t (1,0 = be iškraipymo):

| Metai | Mediana | 10-asis procentilis | n |
|---|---|---|---|
| 2012 | 0,873 | 0,578 | 400 |
| 2016 | 0,909 | 0,653 | 400 |
| 2021 | 1,000 | 0,813 | 400 |

## 7. Ar verta pereiti prie ketvirtinių pjūvių

Kiekvienam ketvirčio galui: kokia dalis biržoje esančių įmonių turi šviežius (≤ 135 d.) TTM ir ketvirčio duomenis.

| Data | Įmonių | Šviežias TTM | Šviežias ketvirtis | Duomenų amžiaus mediana, d. |
|---|---|---|---|---|
| 2013-03-31 | 4279 | 62,6 % | 61,8 % | 90.0 |
| 2013-06-30 | 4312 | 65,6 % | 65,6 % | 91.0 |
| 2013-09-30 | 4332 | 67,3 % | 66,5 % | 92.0 |
| 2013-12-31 | 4363 | 67,8 % | 67,3 % | 92.0 |
| 2014-03-31 | 4400 | 65,7 % | 63,9 % | 90.0 |
| 2014-06-30 | 4444 | 67,3 % | 68,0 % | 91.0 |
| 2014-09-30 | 4488 | 68,0 % | 68,2 % | 92.0 |
| 2014-12-31 | 4516 | 68,0 % | 68,0 % | 92.0 |
| 2015-03-31 | 4509 | 67,1 % | 65,5 % | 90.0 |
| 2015-06-30 | 4551 | 67,7 % | 68,1 % | 91.0 |
| 2015-09-30 | 4556 | 68,2 % | 68,4 % | 92.0 |
| 2015-12-31 | 4527 | 67,9 % | 68,2 % | 92.0 |
| 2016-03-31 | 4473 | 67,2 % | 65,7 % | 91.0 |
| 2016-06-30 | 4464 | 67,1 % | 67,8 % | 91.0 |
| 2016-09-30 | 4403 | 66,5 % | 67,2 % | 92.0 |
| 2016-12-31 | 4373 | 66,2 % | 66,0 % | 92.0 |
| 2017-03-31 | 4351 | 43,2 % | 59,1 % | 90.0 |
| 2017-06-30 | 4357 | 43,8 % | 43,3 % | 91.0 |
| 2017-09-30 | 4352 | 39,0 % | 35,3 % | 92.0 |
| 2017-12-31 | 4337 | 32,5 % | 31,3 % | 184.0 |
| 2018-03-31 | 4331 | 25,7 % | 30,6 % | 182.0 |
| 2018-06-30 | 4365 | 42,5 % | 43,7 % | 91.0 |
| 2018-09-30 | 4378 | 59,1 % | 59,2 % | 92.0 |
| 2018-12-31 | 4346 | 65,3 % | 66,0 % | 92.0 |
| 2019-03-31 | 4325 | 65,3 % | 63,6 % | 90.0 |
| 2019-06-30 | 4341 | 70,1 % | 70,7 % | 91.0 |
| 2019-09-30 | 4336 | 72,3 % | 72,0 % | 92.0 |
| 2019-12-31 | 4310 | 73,2 % | 73,5 % | 92.0 |
| 2020-03-31 | 4295 | 71,8 % | 70,6 % | 91.0 |
| 2020-06-30 | 4309 | 72,6 % | 73,2 % | 91.0 |
| 2020-09-30 | 4427 | 73,3 % | 73,5 % | 92.0 |
| 2020-12-31 | 4574 | 71,4 % | 71,9 % | 92.0 |
| 2021-03-31 | 4895 | 66,3 % | 64,8 % | 90.0 |
| 2021-06-30 | 5014 | 66,5 % | 67,4 % | 91.0 |
| 2021-09-30 | 5156 | 67,2 % | 68,0 % | 92.0 |
| 2021-12-31 | 5334 | 67,0 % | 67,7 % | 92.0 |
| 2022-03-31 | 5367 | 65,5 % | 62,8 % | 90.0 |
| 2022-06-30 | 5345 | 67,0 % | 67,8 % | 91.0 |
| 2022-09-30 | 5311 | 67,7 % | 68,3 % | 92.0 |
| 2022-12-31 | 5141 | 69,6 % | 70,4 % | 92.0 |

## 8. Apsaugos testai

| Testas | Rezultatas | Detalės |
|---|---|---|
| duomenų versija žinoma (SHA-256 visiems šaltiniams + kainų maiša) | ✅ | `{"companyfacts": "066a1798bbe4", "submissions": "d111d7c2786d", "company_tickers_exchange": "d5bd684c242f", "yahoo_prices": "3a6189f955b6", "prices": "3a6189f95` |
| kainose nėra nebaigto / ateities mėnesio | ✅ | `{"tickers_with_future_rows": [], "n": 0}` |
| skaidymai atstatyti teisingai (AAPL/NVDA/KO 2016-12 faktinė kaina) | ✅ | `{"AAPL": 115.82, "NVDA": 106.74, "KO": 41.46}` |
| mėnesinių kainų datų suderinimas (2016-12) | ✅ | `{"checked": ["AAPL", "MSFT", "KO", "JPM"], "mismatch": {}}` |
| nėra pasikartojančių įrašų (su kainomis, raktas cik+t) | ✅ | `{"duplicates": 0}` |
| nėra pasikartojančių įrašų (be kainų, raktas cik+t) | ✅ | `{"duplicates": 0}` |
| tikslas skaičiuojamas tik pasibaigusiems 36 mėn. langams | ✅ | `{"rows_with_open_window": 0, "cutoff": "2026-11-01"}` |
| nėra ateities finansinių duomenų (filed ≤ t) | ✅ | `{"checked": 400, "differences": 0}` |
| požymių kaina paimta ne vėliau nei t | ✅ | `{"checked": 300, "bad": 0}` |
| užtenka svarbių duomenų (kapitalizacija, kaina; ≥ 500 eilučių kasmet) | ✅ | `{"rows_per_year": {"2012": 1079, "2013": 1189, "2014": 1275, "2015": 1342, "2016": 1429, "2017": 1457, "2018": 1616, "2019": 1830, "2020": 2022, "2021": 2279, "` |
| modelis atkuriamas (du mokymai → identiškos prognozės) | ✅ | `{"max_abs_diff": 0.0}` |
| mokymas ir testas nepersidengia (embargo, testas 2015) | ✅ | `{"train_years": [2012], "max_train_label_end": "2015-12-01"}` |
| mokymas ir testas nepersidengia (embargo, testas 2016) | ✅ | `{"train_years": [2012, 2013], "max_train_label_end": "2016-12-01"}` |
| mokymas ir testas nepersidengia (embargo, testas 2017) | ✅ | `{"train_years": [2012, 2013, 2014], "max_train_label_end": "2017-12-01"}` |
| mokymas ir testas nepersidengia (embargo, testas 2018) | ✅ | `{"train_years": [2012, 2013, 2014, 2015], "max_train_label_end": "2018-12-01"}` |
| mokymas ir testas nepersidengia (embargo, testas 2019) | ✅ | `{"train_years": [2012, 2013, 2014, 2015, 2016], "max_train_label_end": "2019-12-01"}` |
| mokymas ir testas nepersidengia (embargo, testas 2020) | ✅ | `{"train_years": [2012, 2013, 2014, 2015, 2016, 2017], "max_train_label_end": "2020-12-01"}` |
| mokymas ir testas nepersidengia (embargo, testas 2021) | ✅ | `{"train_years": [2012, 2013, 2014, 2015, 2016, 2017, 2018], "max_train_label_end": "2021-12-01"}` |
| mokymas ir testas nepersidengia (group-purged, testas 2021) | ✅ | `{"train_years": [2012, 2013, 2014, 2015, 2016, 2017, 2018], "max_train_label_end": "2021-12-01"}` |
| holdout protokolas užregistruotas Git'e prieš paleidimą | ✅ | `{"protocol_sha": "7da7e448a76bd3f9", "committed_unix": 1796394001}` |
| holdout konfigūracija sutampa su protokolu | ✅ | `{"protocol": "704c070d3536354c", "current": "704c070d3536354c"}` |
| holdout neperleidžiamas su pakeistu protokolu | ✅ | `{"previous_runs": 0}` |
| mokymas ir testas nepersidengia (holdout-primary, testas 2022) | ✅ | `{"train_years": [2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019], "max_train_label_end": "2022-12-01"}` |
| mokymas ir testas nepersidengia (holdout-strict, testas 2022) | ✅ | `{"train_years": [2012, 2013, 2014, 2015, 2016], "max_train_label_end": "2019-12-01"}` |
