# InvestAI V4 – portfelių rezultatai

Paleidimas: 2026-12-04T19:43:22+00:00 · duomenų versija `v4-e4f9cb507f54bffe-bfd4e281` · kodas `6441e82` · registracija `cdc9ac091a2c979b` · būsena **ok**

Vienodi svoriai. WG = po lygiai iš kiekvieno dydžio kvintilio; Visi = top N iš visos visatos. Kaštai: round-trip 2 % (< 300 mln.), 1 % (< 2 mlrd.), 0,3 %. **Visata – tik įmonės su kainomis (beveik vien išlikusios), todėl visos grąžos yra optimistinės.**

## Metinis perbalansavimas (gruodžio 31 d., laikoma 12 mėn.)

| Strategija | Režimas | Grynoji CAGR | Iš viso | Didž. nuosmukis | Blogiausi m. | Mediana m. | Geriausi m. | Apyvarta |
|---|---|---|---|---|---|---|---|---|
| Size-Neutral Ranker (pirminis) | wg_top30 | -0,1 % | -0,3 % | -63,6 % | -48,9 % | -10,1 % | 75,3 % | 80,8 % |
| Size-Neutral Ranker (pirminis) | all_top30 | -7,3 % | -31,6 % | -65,9 % | -50,5 % | -12,0 % | 54,2 % | 80,8 % |
| Size-Neutral Ranker (pirminis) | wg_top10 | 1,4 % | 7,0 % | -71,4 % | -55,6 % | -11,1 % | 80,8 % | 87,5 % |
| Size-Neutral Ranker (pirminis) | wg_top50 | 1,2 % | 6,4 % | -60,3 % | -45,7 % | -8,0 % | 81,5 % | 76,0 % |
| A: be log_mcap | wg_top30 | 12,5 % | 80,4 % | -54,8 % | -38,8 % | -1,2 % | 128,8 % | 85,0 % |
| A: be log_mcap | all_top30 | 15,5 % | 105,9 % | -57,4 % | -38,0 % | 3,3 % | 148,6 % | 80,0 % |
| A: be log_mcap | wg_top10 | 14,8 % | 99,8 % | -65,5 % | -52,9 % | -2,6 % | 203,9 % | 90,0 % |
| A: be log_mcap | wg_top50 | 16,3 % | 113,1 % | -47,7 % | -36,0 % | 12,8 % | 119,0 % | 79,5 % |
| V3 HGB | wg_top30 | 14,4 % | 96,0 % | -50,7 % | -34,6 % | 7,4 % | 125,9 % | 81,7 % |
| V3 HGB | all_top30 | 16,5 % | 114,4 % | -52,6 % | -26,5 % | -0,2 % | 131,8 % | 84,2 % |
| V3 HGB | wg_top10 | 28,3 % | 247,2 % | -32,2 % | -12,4 % | 16,1 % | 94,8 % | 92,5 % |
| V3 HGB | wg_top50 | 13,6 % | 89,0 % | -47,7 % | -30,4 % | 4,4 % | 108,9 % | 79,0 % |
| Financial Survival (saugiausi) | wg_top30 | 6,9 % | 39,5 % | -38,8 % | -21,6 % | 0,1 % | 39,6 % | 78,3 % |
| Financial Survival (saugiausi) | all_top30 | 6,4 % | 36,6 % | -38,8 % | -21,3 % | 0,4 % | 51,2 % | 81,7 % |
| Financial Survival (saugiausi) | wg_top10 | -0,3 % | -1,5 % | -42,3 % | -16,9 % | -2,0 % | 19,9 % | 92,5 % |
| Financial Survival (saugiausi) | wg_top50 | 6,9 % | 39,8 % | -33,8 % | -23,2 % | 2,9 % | 50,8 % | 72,5 % |
| Kombinuotas | wg_top30 | 7,5 % | 43,6 % | -59,2 % | -34,0 % | -3,7 % | 128,5 % | 80,8 % |
| Kombinuotas | all_top30 | 11,2 % | 70,1 % | -46,4 % | -33,3 % | 2,4 % | 125,1 % | 78,3 % |
| Kombinuotas | wg_top10 | 12,2 % | 77,8 % | -56,6 % | -37,2 % | 2,9 % | 173,3 % | 90,0 % |
| Kombinuotas | wg_top50 | 13,2 % | 86,2 % | -48,7 % | -20,3 % | 5,1 % | 97,9 % | 77,0 % |
| Rizikos koreguotas | wg_top30 | 7,6 % | 34,0 % | -53,8 % | -49,0 % | 26,6 % | 70,7 % | 84,4 % |
| Rizikos koreguotas | all_top30 | 10,2 % | 47,5 % | -52,0 % | -49,0 % | 32,7 % | 68,2 % | 84,4 % |
| Rizikos koreguotas | wg_top10 | 3,8 % | 16,2 % | -62,6 % | -55,6 % | 10,5 % | 123,1 % | 93,3 % |
| Rizikos koreguotas | wg_top50 | 2,5 % | 10,3 % | -54,3 % | -45,7 % | 15,2 % | 58,2 % | 79,3 % |
| Dydžio taisyklė | wg_top30 | 1,1 % | 5,8 % | -44,1 % | -20,5 % | 9,8 % | 13,8 % | 96,7 % |
| Dydžio taisyklė | all_top30 | -3,2 % | -15,0 % | -55,0 % | -32,7 % | 4,8 % | 38,0 % | 71,7 % |
| Dydžio taisyklė | wg_top10 | -0,4 % | -2,2 % | -46,5 % | -27,2 % | 4,1 % | 16,9 % | 100,0 % |
| Dydžio taisyklė | wg_top50 | 0,6 % | 3,1 % | -41,7 % | -18,0 % | 7,6 % | 13,6 % | 94,0 % |
| Momentum | wg_top30 | 20,9 % | 158,5 % | -40,6 % | -16,9 % | 3,2 % | 117,7 % | 91,7 % |
| Momentum | all_top30 | 21,3 % | 162,6 % | -44,4 % | -6,6 % | -4,0 % | 124,8 % | 94,2 % |
| Momentum | wg_top10 | 18,3 % | 132,1 % | -45,0 % | -34,3 % | 6,5 % | 125,9 % | 95,0 % |
| Momentum | wg_top50 | 18,7 % | 135,9 % | -40,1 % | -10,4 % | -0,9 % | 102,4 % | 90,0 % |
| Kokybė | wg_top30 | 8,1 % | 47,8 % | -26,8 % | -17,2 % | 16,8 % | 28,2 % | 47,5 % |
| Kokybė | all_top30 | 10,3 % | 63,0 % | -28,0 % | -18,8 % | 23,6 % | 29,5 % | 39,2 % |
| Kokybė | wg_top10 | 5,7 % | 32,0 % | -35,9 % | -31,1 % | 15,1 % | 42,1 % | 65,0 % |
| Kokybė | wg_top50 | 6,0 % | 33,9 % | -28,7 % | -21,2 % | 18,5 % | 24,6 % | 44,0 % |
| Atsitiktinė | wg_top30 | 15,6 % | 106,5 % | -30,1 % | -19,6 % | 12,2 % | 99,1 % | 97,5 % |
| Atsitiktinė | all_top30 | 14,5 % | 97,0 % | -29,1 % | -16,6 % | 6,0 % | 108,2 % | 98,3 % |
| Atsitiktinė | wg_top10 | 28,0 % | 243,0 % | -33,8 % | -15,3 % | 9,4 % | 288,8 % | 100,0 % |
| Atsitiktinė | wg_top50 | 13,4 % | 87,3 % | -27,7 % | -13,2 % | 17,4 % | 63,8 % | 97,0 % |
| SPY | – | 9,3 % | 56,1 % | -23,9 % | -18,2 % | – | 31,2 % | – |
| IWM | – | 4,0 % | 21,8 % | -32,3 % | -20,5 % | – | 25,4 % | – |

## Su likvidumo filtru (≥ 1 mln. $ per dieną), WG top 30

| Strategija | Grynoji CAGR | Nuosmukis | WG_P30 (3×) |
|---|---|---|---|
| Size-Neutral Ranker (pirminis) | 4,1 % | -59,6 % | 8,0 % |
| A: be log_mcap | 13,7 % | -56,7 % | 12,0 % |
| V3 HGB | 17,4 % | -50,0 % | 11,3 % |
| Financial Survival (saugiausi) | 2,8 % | -45,1 % | 5,3 % |
| Kombinuotas | 23,1 % | -52,1 % | 9,3 % |
| Rizikos koreguotas | 9,4 % | -54,5 % | 7,5 % |
| Dydžio taisyklė | 8,9 % | -44,3 % | 6,0 % |
| Momentum | 19,4 % | -39,8 % | 10,0 % |
| Kokybė | 5,6 % | -33,4 % | 5,3 % |
| Atsitiktinė | 20,2 % | -32,2 % | 4,0 % |

## Kohortos buy & hold 36 mėn. (WG top 30)

| Strategija | Vid. grynoji | Kohortų mediana | Blogiausia | Geriausia | 3× dažnis | ≤ 0,2× dažnis | Blogiausias nuosmukis |
|---|---|---|---|---|---|---|---|
| Size-Neutral Ranker (pirminis) | 1,388× | 1,092× | 0,562× | 2,782× | 8,0 % | 12,0 % | -63,0 % |
| A: be log_mcap | 1,502× | 1,212× | 0,689× | 2,979× | 10,0 % | 10,0 % | -55,5 % |
| V3 HGB | 1,494× | 1,050× | 0,779× | 2,588× | 10,7 % | 10,7 % | -59,7 % |
| Financial Survival (saugiausi) | 1,355× | 1,257× | 0,878× | 2,165× | 5,3 % | 8,7 % | -42,2 % |
| Kombinuotas | 1,339× | 1,079× | 0,446× | 2,208× | 8,0 % | 18,7 % | -69,8 % |
| Rizikos koreguotas | 1,417× | 1,075× | 0,780× | 2,736× | 7,5 % | 6,7 % | -49,7 % |
| Dydžio taisyklė | 1,164× | 1,086× | 0,994× | 1,572× | 4,7 % | 6,7 % | -48,8 % |
| Momentum | 1,351× | 1,306× | 0,712× | 2,169× | 9,3 % | 16,0 % | -60,9 % |
| Kokybė | 1,309× | 1,257× | 1,076× | 1,692× | 6,7 % | 4,7 % | -35,3 % |
| Atsitiktinė | 1,361× | 1,176× | 1,030× | 1,954× | 5,3 % | 4,0 % | -56,0 % |
| SPY | 1,469× | – | – | – | – | – | – |
| IWM | 1,251× | – | – | – | – | – | – |

- Growth Detector: portfelis neskaičiuotas (submodelio balas atskirame walk-forward – žr. FEATURE_ANALYSIS)
- Valuation: portfelis neskaičiuotas (submodelio balas atskirame walk-forward – žr. FEATURE_ANALYSIS)

Mėnesinis perbalansavimas nevertintas: požymiai skaičiuojami tik metų pabaigai.
