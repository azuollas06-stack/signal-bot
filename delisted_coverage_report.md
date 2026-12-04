# Išbrauktų įmonių duomenų aprėptis (delisted_coverage_report)

Sugeneruota 2026-12-04T15:48+00:00. Tai empirinis nemokamų šaltinių patikrinimas, NE pataisytas vertinimas.

## 1. Kas trūksta (tuo metu biržoje, bet be kainų)

| Metai | Biržoje | Be kainos | Iš jų tinkamos (viešoji dalis ≥ 30 mln. $) | Su kainomis |
|---|---|---|---|---|
| 2012 | 5084 | 2481 | 334 | 1050 |
| 2013 | 5194 | 2442 | 295 | 1166 |
| 2014 | 5379 | 2442 | 281 | 1256 |
| 2015 | 5422 | 2310 | 241 | 1326 |
| 2016 | 5276 | 2050 | 213 | 1414 |
| 2017 | 5295 | 1885 | 173 | 1465 |
| 2018 | 5363 | 1726 | 150 | 1658 |
| 2019 | 5369 | 1561 | 135 | 1804 |
| 2020 | 5704 | 1575 | 107 | 1984 |
| 2021 | 6636 | 1918 | 108 | 2244 |

Tinkamos be kainų (2012–2021), išėjusios per 36 mėn.: {'acquired': 655, 'bankrupt': 87, 'delisted_other': 63, 'went_private': 43, 'unknown': 6}; neišėjusios: 1183.
Dabartinė būsena: {'acquired': 1251, 'active_unlisted': 360, 'bankrupt': 204, 'went_private': 102, 'delisted_other': 84, 'active_listed': 30, 'unknown': 6}. Dydis pagal viešąją akcijų dalį: {'<300M': 847, '0.3-2B': 694, '>2B': 496}.

## 2. Istoriniai tickeriai (archyvuoti SEC company_tickers.json)

Archyvo momentai: nepavyko gauti. CIK archyve: 0.
Įmonių be kainų: 592; turi istorinį SEC tickerį: 0 (0.0 %). Archyvas prasideda ~2016 m., todėl anksčiau išbrauktos įmonės dažniausiai neaprėptos.

## 3. Kainų šaltinių patikra (atsitiktinė imtis)

| Šaltinis | Rasta | Baigiasi prie SEC išbraukimo (±120 d.) | Tęsiasi > 180 d. po išbraukimo (kita įmonė) |
|---|---|---|---|
| Yahoo | 0/0 | 0 | 0 |
| Stooq | 0/0 | 0 | 0 |

Tiingo metaduomenyse tickeris su atitinkančia pabaigos data: 0/0 (kainoms reikia API rakto; nemokamas planas ribotas). Tiingo JAV akcijų tickerių: 49424, iš jų baigėsi iki 2026: 17795.
Tapatybė patvirtinta viešąja akcijų dalimi: 0.

## 4. Išvada

Šiame paleidime patikra NEĮVYKDYTA: archyvuotų SEC tickerių sąrašų (web.archive.org) gauti nepavyko, todėl nebuvo ką tikrinti Yahoo / Stooq šaltiniuose. Tai ne įrodymas, kad nemokami šaltiniai netinka, o duomenų trūkumas – bus bandoma kitame paleidime. Iki tol išbrauktos įmonės į pagrindinį vertinimą neįtraukiamos; poveikis vertinamas delisted_sensitivity.py scenarijais.

Rekomendacija: EODHD „EOD Historical Data – All World“ (~20 $/mėn.; išbraukti tickeriai, skaidymai, dividendai) arba Sharadar SEP + TICKERS (Nasdaq Data Link; turi išbraukimo datas ir lengviau susiejama su SEC). Užtenka vieno mėnesio prenumeratos istorijai atsisiųsti (asmeniniam naudojimui).
