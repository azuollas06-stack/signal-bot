# InvestAI V4 – portfelių rezultatai

Paleidimas: 2026-12-04T20:20:58+00:00 · duomenų versija `v4-e4f9cb507f54bffe-597a3c42` · kodas `398b642` · registracija `cdc9ac091a2c979b` · būsena **ok**

Vienodi svoriai. WG = po lygiai iš kiekvieno dydžio kvintilio; Visi = top N iš visos visatos. Kaštai: round-trip 2 % (< 300 mln.), 1 % (< 2 mlrd.), 0,3 %. **Visata – tik įmonės su kainomis (beveik vien išlikusios), todėl visos grąžos yra optimistinės.**

## Metinis perbalansavimas (gruodžio 31 d., laikoma 12 mėn.)

| Strategija | Režimas | Grynoji CAGR | Iš viso | Didž. nuosmukis | Blogiausi m. | Mediana m. | Geriausi m. | Apyvarta |
|---|---|---|---|---|---|---|---|---|
| Size-Neutral Ranker (pirminis) | wg_top30 | 4,7 % | 25,7 % | -61,3 % | -47,8 % | -1,6 % | 94,3 % | 79,2 % |
| Size-Neutral Ranker (pirminis) | all_top30 | -2,5 % | -11,7 % | -62,9 % | -49,2 % | -2,9 % | 66,7 % | 81,7 % |
| Size-Neutral Ranker (pirminis) | wg_top10 | 3,8 % | 20,7 % | -71,3 % | -53,5 % | -0,9 % | 99,6 % | 90,0 % |
| Size-Neutral Ranker (pirminis) | wg_top50 | 4,5 % | 24,3 % | -56,1 % | -43,4 % | -2,8 % | 82,6 % | 76,0 % |
| A: be log_mcap | wg_top30 | 17,2 % | 121,6 % | -50,7 % | -33,0 % | 4,1 % | 117,3 % | 80,8 % |
| A: be log_mcap | all_top30 | 17,2 % | 120,9 % | -49,3 % | -32,8 % | 7,0 % | 149,3 % | 79,2 % |
| A: be log_mcap | wg_top10 | 20,2 % | 151,4 % | -51,4 % | -38,0 % | 13,8 % | 117,8 % | 95,0 % |
| A: be log_mcap | wg_top50 | 12,8 % | 82,4 % | -51,1 % | -38,1 % | 5,9 % | 108,4 % | 78,0 % |
| V3 HGB | wg_top30 | 13,5 % | 88,6 % | -47,0 % | -33,0 % | 13,5 % | 71,0 % | 81,7 % |
| V3 HGB | all_top30 | 9,8 % | 59,9 % | -47,9 % | -28,9 % | 14,4 % | 76,3 % | 79,2 % |
| V3 HGB | wg_top10 | 16,8 % | 116,9 % | -57,1 % | -51,3 % | 16,7 % | 84,3 % | 92,5 % |
| V3 HGB | wg_top50 | 11,8 % | 74,6 % | -47,7 % | -32,4 % | 10,2 % | 82,5 % | 77,5 % |
| Financial Survival (saugiausi) | wg_top30 | 6,2 % | 35,0 % | -43,1 % | -30,7 % | 1,7 % | 64,1 % | 80,0 % |
| Financial Survival (saugiausi) | all_top30 | 1,3 % | 6,9 % | -45,4 % | -34,3 % | 4,7 % | 48,4 % | 80,8 % |
| Financial Survival (saugiausi) | wg_top10 | 10,6 % | 65,8 % | -54,8 % | -43,7 % | 8,9 % | 113,3 % | 85,0 % |
| Financial Survival (saugiausi) | wg_top50 | 3,8 % | 20,3 % | -43,2 % | -34,8 % | 3,1 % | 65,5 % | 78,5 % |
| Kombinuotas | wg_top30 | 4,3 % | 23,3 % | -63,0 % | -47,9 % | 6,6 % | 126,5 % | 81,7 % |
| Kombinuotas | all_top30 | 4,4 % | 24,0 % | -56,8 % | -46,9 % | -1,8 % | 134,7 % | 75,8 % |
| Kombinuotas | wg_top10 | -3,4 % | -16,0 % | -68,8 % | -47,0 % | 0,2 % | 90,2 % | 87,5 % |
| Kombinuotas | wg_top50 | 17,5 % | 124,4 % | -46,5 % | -29,3 % | 5,0 % | 158,7 % | 79,5 % |
| Rizikos koreguotas | wg_top30 | -1,9 % | -7,5 % | -61,3 % | -47,8 % | 13,9 % | 41,1 % | 88,9 % |
| Rizikos koreguotas | all_top30 | 0,7 % | 2,7 % | -61,3 % | -47,8 % | 13,9 % | 56,6 % | 87,8 % |
| Rizikos koreguotas | wg_top10 | -4,9 % | -18,3 % | -71,3 % | -53,5 % | 12,8 % | 43,4 % | 93,3 % |
| Rizikos koreguotas | wg_top50 | 0,6 % | 2,5 % | -56,1 % | -43,4 % | 13,0 % | 44,8 % | 86,0 % |
| Dydžio taisyklė | wg_top30 | 1,5 % | 7,6 % | -43,3 % | -19,9 % | 9,5 % | 13,8 % | 95,8 % |
| Dydžio taisyklė | all_top30 | -3,2 % | -15,0 % | -55,0 % | -32,7 % | 4,8 % | 38,0 % | 71,7 % |
| Dydžio taisyklė | wg_top10 | 0,5 % | 2,6 % | -43,6 % | -25,5 % | 3,8 % | 17,8 % | 100,0 % |
| Dydžio taisyklė | wg_top50 | 1,1 % | 5,5 % | -40,7 % | -16,1 % | 7,2 % | 13,6 % | 93,5 % |
| Momentum | wg_top30 | 20,8 % | 157,8 % | -40,6 % | -16,9 % | 3,2 % | 117,0 % | 91,7 % |
| Momentum | all_top30 | 21,3 % | 162,6 % | -44,4 % | -6,6 % | -4,0 % | 124,8 % | 94,2 % |
| Momentum | wg_top10 | 18,3 % | 132,1 % | -45,0 % | -34,3 % | 6,5 % | 125,9 % | 95,0 % |
| Momentum | wg_top50 | 18,8 % | 136,4 % | -40,1 % | -10,4 % | -0,9 % | 102,9 % | 90,0 % |
| Kokybė | wg_top30 | 8,1 % | 47,8 % | -26,8 % | -17,2 % | 16,8 % | 28,2 % | 47,5 % |
| Kokybė | all_top30 | 10,3 % | 63,0 % | -28,0 % | -18,8 % | 23,6 % | 29,5 % | 39,2 % |
| Kokybė | wg_top10 | 5,7 % | 32,0 % | -35,9 % | -31,1 % | 15,1 % | 42,1 % | 65,0 % |
| Kokybė | wg_top50 | 6,0 % | 33,9 % | -28,7 % | -21,2 % | 18,5 % | 24,6 % | 44,0 % |
| Atsitiktinė | wg_top30 | 19,4 % | 143,1 % | -27,6 % | -16,6 % | 25,4 % | 98,4 % | 98,3 % |
| Atsitiktinė | all_top30 | 18,8 % | 136,2 % | -30,5 % | -22,4 % | 27,9 % | 101,2 % | 97,5 % |
| Atsitiktinė | wg_top10 | 34,9 % | 347,5 % | -34,5 % | -24,4 % | 19,3 % | 288,9 % | 100,0 % |
| Atsitiktinė | wg_top50 | 11,9 % | 75,9 % | -33,0 % | -21,7 % | 22,3 % | 59,2 % | 96,5 % |
| SPY | – | 9,3 % | 56,1 % | -23,9 % | -18,2 % | – | 31,2 % | – |
| IWM | – | 4,0 % | 21,8 % | -32,3 % | -20,5 % | – | 25,4 % | – |

## Su likvidumo filtru (≥ 1 mln. $ per dieną), WG top 30

| Strategija | Grynoji CAGR | Nuosmukis | WG_P30 (3×) |
|---|---|---|---|
| Size-Neutral Ranker (pirminis) | 7,9 % | -60,8 % | 12,0 % |
| A: be log_mcap | 13,8 % | -56,6 % | 13,3 % |
| V3 HGB | 22,1 % | -50,6 % | 13,3 % |
| Financial Survival (saugiausi) | -1,7 % | -47,5 % | 4,7 % |
| Kombinuotas | 31,1 % | -48,0 % | 8,7 % |
| Rizikos koreguotas | 2,6 % | -60,8 % | 8,3 % |
| Dydžio taisyklė | 9,3 % | -43,6 % | 6,0 % |
| Momentum | 19,4 % | -39,8 % | 10,0 % |
| Kokybė | 5,6 % | -33,4 % | 5,3 % |
| Atsitiktinė | 25,0 % | -26,2 % | 9,3 % |

## Kohortos buy & hold 36 mėn. (WG top 30)

| Strategija | Vid. grynoji | Kohortų mediana | Blogiausia | Geriausia | 3× dažnis | ≤ 0,2× dažnis | Blogiausias nuosmukis |
|---|---|---|---|---|---|---|---|
| Size-Neutral Ranker (pirminis) | 1,581× | 1,134× | 0,536× | 3,071× | 11,3 % | 11,3 % | -63,2 % |
| A: be log_mcap | 1,721× | 1,135× | 0,724× | 3,055× | 12,7 % | 10,0 % | -56,2 % |
| V3 HGB | 1,696× | 1,095× | 0,864× | 3,077× | 12,7 % | 9,3 % | -48,8 % |
| Financial Survival (saugiausi) | 1,235× | 1,145× | 0,686× | 2,043× | 4,7 % | 11,3 % | -46,1 % |
| Kombinuotas | 1,430× | 1,080× | 0,485× | 2,696× | 7,3 % | 20,0 % | -66,8 % |
| Rizikos koreguotas | 1,394× | 0,985× | 0,536× | 3,071× | 7,5 % | 10,0 % | -63,2 % |
| Dydžio taisyklė | 1,175× | 1,086× | 1,001× | 1,610× | 4,7 % | 6,7 % | -46,6 % |
| Momentum | 1,357× | 1,337× | 0,712× | 2,169× | 9,3 % | 16,0 % | -60,9 % |
| Kokybė | 1,309× | 1,257× | 1,076× | 1,692× | 6,7 % | 4,7 % | -35,3 % |
| Atsitiktinė | 1,846× | 1,567× | 0,965× | 3,286× | 10,7 % | 6,7 % | -53,7 % |
| SPY | 1,469× | – | – | – | – | – | – |
| IWM | 1,251× | – | – | – | – | – | – |

- Growth Detector: portfelis neskaičiuotas (submodelio balas atskirame walk-forward – žr. FEATURE_ANALYSIS)
- Valuation: portfelis neskaičiuotas (submodelio balas atskirame walk-forward – žr. FEATURE_ANALYSIS)

Mėnesinis perbalansavimas nevertintas: požymiai skaičiuojami tik metų pabaigai.
