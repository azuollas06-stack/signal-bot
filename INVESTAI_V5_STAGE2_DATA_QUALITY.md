# InvestAI V5 – 2 etapo duomenų kokybė

Paleidimas: 2026-12-05T12:20:21+00:00 · būsena **ok**

## Visata

- Su kainomis: **15385**; be kainų (viešoji dalis ≤ 600 d., ≥ 30 mln. $): **10684**.
- Įmonių be kainų dalis su viešosios dalies amžiumi > 500 d. (V3/V4 jas praleisdavo): **80,9 %**.
- 8-K pranešimų eilučių: 1002589.

## FS&Notes įvestys

| Metai | Eilučių (ataskaitų) | Failų OK | Klaidos |
|---|---|---|---|
| 2011 | 17872 | 4 | 0 |
| 2012 | 31332 | 4 | 0 |
| 2013 | 30217 | 4 | 0 |
| 2014 | 29675 | 4 | 0 |
| 2015 | 28599 | 4 | 0 |
| 2016 | 26523 | 4 | 0 |
| 2017 | 25407 | 4 | 0 |
| 2018 | 24621 | 4 | 0 |
| 2019 | 23822 | 4 | 0 |
| 2020 | 23253 | 4 | 0 |
| 2021 | 26585 | 4 | 0 |

## Klientų koncentracijos aprėptis (eilutės)

Būsenos: `disclosed` – atskleista klientų pajamų arba gautinų sumų koncentracija; `filed_no_disclosure` – ataskaita yra, atskleidimo nėra (≠ 0 % koncentracijos); `no_data` – nėra FS&Notes ataskaitos per 550 d.

| Metai | n | disclosed | filed_no_disclosure | no_data |
|---|---|---|---|---|
| 2012 | 2377 | 6,1 % | 93,9 % | 0,0 % |
| 2013 | 2413 | 19,7 % | 80,3 % | 0,0 % |
| 2014 | 2516 | 30,5 % | 69,5 % | 0,0 % |
| 2015 | 2564 | 36,3 % | 63,6 % | 0,0 % |
| 2016 | 2542 | 37,5 % | 62,4 % | 0,1 % |
| 2017 | 2456 | 38,4 % | 61,5 % | 0,1 % |
| 2018 | 2653 | 44,4 % | 55,5 % | 0,1 % |
| 2019 | 2744 | 45,1 % | 54,7 % | 0,1 % |
| 2020 | 2817 | 44,5 % | 55,4 % | 0,1 % |
| 2021 | 2987 | 45,1 % | 54,8 % | 0,1 % |

| Dydis | n | disclosed | filed_no_disclosure | no_data |
|---|---|---|---|---|
| 0,3–2 mlrd. | 8939 | 36,5 % | 63,5 % | 0,0 % |
| < 300 mln. | 7247 | 39,3 % | 60,7 % | 0,0 % |
| > 2 mlrd. | 9883 | 31,6 % | 68,2 % | 0,2 % |

| Sektorius | n | disclosed | filed_no_disclosure | no_data |
|---|---|---|---|---|
| Didmeninė prekyba | 809 | 29,4 % | 70,6 % | 0,0 % |
| Finansai ir nekilnojamas turtas | 4075 | 14,9 % | 84,6 % | 0,5 % |
| Gamyba | 11439 | 43,9 % | 56,1 % | 0,0 % |
| Kasyba ir energetika | 1222 | 47,0 % | 52,9 % | 0,0 % |
| Mažmeninė prekyba | 1691 | 10,6 % | 89,4 % | 0,0 % |
| Nežinoma | 9 | 22,2 % | 77,8 % | 0,0 % |
| Paslaugos | 4259 | 39,3 % | 60,7 % | 0,0 % |
| SPAC / tuščios bendrovės | 16 | 18,8 % | 81,2 % | 0,0 % |
| Statyba | 347 | 35,4 % | 64,5 % | 0,0 % |
| Transportas, ryšiai, komunalinės | 2112 | 36,6 % | 63,3 % | 0,0 % |
| Žemės ūkis | 90 | 40,0 % | 60,0 % | 0,0 % |

| Pateikimo metai | Periodinių ataskaitų | Su bet kokiu koncentracijos faktu | Su klientų pajamų atskleidimu |
|---|---|---|---|
| 2011 | 17872 | 0,4 % | 0,4 % |
| 2012 | 31332 | 3,7 % | 1,5 % |
| 2013 | 30217 | 14,4 % | 5,4 % |
| 2014 | 29675 | 21,6 % | 9,5 % |
| 2015 | 28599 | 24,0 % | 11,9 % |
| 2016 | 26523 | 25,8 % | 13,6 % |
| 2017 | 25407 | 26,4 % | 14,1 % |
| 2018 | 24621 | 31,3 % | 18,4 % |
| 2019 | 23822 | 33,9 % | 20,9 % |
| 2020 | 23253 | 34,3 % | 21,3 % |
| 2021 | 26585 | 30,6 % | 19,5 % |

## Trūkstamos reikšmės pagal požymių grupę

| Grupė | Iš viso | Blogiausi požymiai |
|---|---|---|
| augimas | 21,4 % | `rnd_g` 66,6 %, `gp_g` 47,6 %, `ni_g` 43,9 %, `ebitda_g` 38,2 %, `rev_cagr3` 29,7 % |
| kokybė | 23,7 % | `rnd_int` 65,3 %, `gm` 43,7 %, `fcf_conv` 37,2 %, `cash_conv` 35,1 %, `gm_up` 33,9 % |
| sveikata | 29,2 % | `lease_to_assets` 72,0 %, `debt_due12_to_cash` 60,9 %, `debt_g` 46,4 %, `int_cov` 46,3 %, `debt_equity` 38,3 % |
| praskiedimas | 18,9 % | `eq_issue_assets` 32,2 %, `acq_int` 23,9 %, `sbc_rev` 12,4 %, `dilution` 7,1 % |
| koncentracija | 56,7 % | `conc_rev_unnamed` 90,8 %, `conc_ar_top1` 84,3 %, `conc_rev_top1` 73,9 %, `conc_rev_n10` 73,9 %, `conc_rev_named_sum` 73,9 % |
| rinka | 26,9 % | `ps_hist_pct` 49,6 %, `rs_sector12` 44,2 %, `ret12` 43,0 %, `rs12` 43,0 %, `vol12` 42,0 % |
| 8-K | 11,8 % | `k8_days_since_bankruptcy` 97,6 %, `k8_days_since_obligation_accelerated` 87,5 %, `k8_days_since_non_reliance` 75,8 %, `k8_days_since_listing_deficiency` 66,3 %, `k8_days_since_auditor_change` 61,9 % |

Trūkstamos reikšmės niekada nepakeičiamos nuliu: HGB naudoja NaN, logistiniai modeliai – mokymo medianą + trūkumo žymę.
V3 požymiai `accel` ir `gm_up` V3 kode trūkstant duomenų gaudavo 0 – V5 jie paverčiami NaN (V3 kodas nekeistas).

## Etiketės

| Tikslas | Su etikete | Teigiamų | Dalis |
|---|---|---|---|
| biz25 | 23887 | 4691 | 19,64 % |
| quality_next | 20927 | 12200 | 58,30 % |
| distress36 | 26060 | 1524 | 5,85 % |
| bk36 | 26060 | 609 | 2,34 % |
| severe36 | 15377 | 863 | 5,61 % |
| r2x36 | 15377 | 2329 | 15,15 % |
| r5x60 | 13129 | 500 | 3,81 % |
| r10x84 | 9339 | 159 | 1,70 % |

## Išėjimai per 36 mėn. (SEC)

| Visata | none | acquired | went_private | bankrupt | delisted_other | unknown | n/a |
|---|---|---|---|---|---|---|---|
| be kainų | 5948 | 3418 | 296 | 601 | 412 | 9 | 0 |
| su kainomis | 14815 | 54 | 5 | 8 | 503 | 0 | 0 |

Įmonių be kainų išėjimų dalis daug didesnė – būtent jos trūksta grąžų tikslams (išlikimo šališkumas).
