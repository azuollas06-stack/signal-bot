# INVESTAI V2 – VALIDAVIMO REZULTATAI

Automatiškai sugeneruota (2026-12-04T14:16:57+00:00). Duomenų versija `e4f9cb507f54bffe-ff08c5e3`, konfigūracija `704c070d3536354c`, Git `2be41ea36ad6e351aa6ac16a0219e0d0410a871b`.

## 1. Walk-forward su 3 m. embargo (testas 2017–2021)

Kiekvieniems testo metams Y mokoma tik iš kohortų t ≤ Y−3 (jų 36 mėn. rezultatas pasibaigęs iki Y-12-31).

| Testo kohorta | Mokymo kohortos | Mokymo eilučių | Testo eilučių |
|---|---|---|---|
| 2015 | 2012–2012 | 1079 | 1342 |
| 2016 | 2012–2013 | 2268 | 1429 |
| 2017 | 2012–2014 | 3543 | 1457 |
| 2018 | 2012–2015 | 4885 | 1616 |
| 2019 | 2012–2016 | 6314 | 1831 |
| 2020 | 2012–2017 | 7771 | 2022 |
| 2021 | 2012–2018 | 9387 | 2271 |

| Modelis | AUC | PR-AUC | AUC dydžio viduje | P@10 | P@30 (95 % PI) | Top 10 % | Recall top 10 % | Top30 ≥5× (maks., 3 m.) | Top30 ≥10× (maks., 3 m.) | Top30 mediana r3 |
|---|---|---|---|---|---|---|---|---|---|---|
| GBM (dabartinis) | 0,618 | 0,082 | 0,582 | 12,0 % | 10,0 % (6,2 %–15,8 %) | 11,9 % | 19,9 % | 11,3 % | 0,7 % | 1,00 |
| Logistinė regresija | 0,621 | 0,093 | 0,530 | 6,0 % | 12,0 % (7,7 %–18,2 %) | 10,0 % | 16,8 % | 14,0 % | 2,7 % | 0,57 |
| Tik kapitalizacija (mažiausios) | 0,625 | 0,086 | 0,494 | 4,0 % | 8,0 % (4,6 %–13,5 %) | 9,5 % | 15,9 % | 9,3 % | 2,7 % | 0,91 |
| Atsitiktinė atranka | 0,491 | 0,058 | 0,497 | 4,0 % | 2,7 % (1,0 %–6,7 %) | 5,0 % | 8,4 % | 1,3 % | 0,7 % | 1,10 |

Atsitiktinės atrankos P@30 pasiskirstymas (2000 kartų): vidurkis 6,3 %, 95 % intervalas 2,7 %–10,0 %.

**GBM (dabartinis) − tik kapitalizacija:** AUC skirtumas -0,007 (95 % -0,033…0,019), P@30 skirtumas 1,9 % (95 % -4,7 %…8,7 %). Pastaba: bootstrap metų viduje neįvertina bendrų metų šokų – intervalai per siauri.

**Logistinė regresija − tik kapitalizacija:** AUC skirtumas -0,004 (95 % -0,032…0,022), P@30 skirtumas 3,9 % (95 % -2,7 %…10,7 %). Pastaba: bootstrap metų viduje neįvertina bendrų metų šokų – intervalai per siauri.

### Pagal metus

| Metai | Bazė | AUC GBM | AUC Logit | AUC dydis | P@30 GBM | P@30 Logit | P@30 dydis | P@30 atsitikt. |
|---|---|---|---|---|---|---|---|---|
| 2017 | 7,1 % | 0,738 | 0,732 | 0,631 | 16,7 % | 16,7 % | 13,3 % | 3,3 % |
| 2018 | 12,8 % | 0,653 | 0,601 | 0,575 | 20,0 % | 13,3 % | 13,3 % | 6,7 % |
| 2019 | 3,3 % | 0,710 | 0,609 | 0,715 | 3,3 % | 10,0 % | 6,7 % | 3,3 % |
| 2020 | 4,5 % | 0,531 | 0,437 | 0,645 | 3,3 % | 10,0 % | 3,3 % | 0,0 % |
| 2021 | 3,8 % | 0,543 | 0,544 | 0,634 | 6,7 % | 10,0 % | 3,3 % | 0,0 % |

### Portfelio palyginimas (vienodi svoriai, laikoma 3 m., be kaštų)

| Kohorta | Top30 GBM | Top30 Logit | Top30 dydis | Top30 atsitikt. | Visos akcijos (EW) | IWM | SPY |
|---|---|---|---|---|---|---|---|
| 2017 | 2,00 | 2,14 | 1,40 | 1,01 | 1,55 | 1,34 | 1,48 |
| 2018 | 2,27 | 1,74 | 2,60 | 1,83 | 2,00 | 1,72 | 2,00 |
| 2019 | 1,09 | 0,99 | 1,90 | 1,16 | 1,28 | 1,09 | 1,25 |
| 2020 | 0,73 | 0,80 | 0,98 | 1,16 | 1,22 | 1,06 | 1,33 |
| 2021 | 1,02 | 0,84 | 0,62 | 1,14 | 1,06 | 1,03 | 1,29 |
| mean | 1,42 | 1,30 | 1,50 | 1,26 | 1,42 | 1,25 | 1,47 |

Skaičiai – vidutinis grąžos daugiklis po 3 m. (1,00 = 0 %). Top 30 – kiekvienų metų 30 didžiausių balų.

## 2. Nutekėjimo diagnostika

| Testas | Testo įmonių mokyme | 3× buvo 3× mokyme | Ne 3× buvo 3× mokyme | Vėliausia mokymo lango pabaiga |
|---|---|---|---|---|
| 2017 | 81,7 % | 10,7 % | 5,5 % | 2017-12-01 |
| 2018 | 76,4 % | 9,7 % | 6,8 % | 2018-12-01 |
| 2019 | 74,8 % | 8,2 % | 8,6 % | 2019-12-01 |
| 2020 | 73,1 % | 6,7 % | 10,6 % | 2020-12-01 |
| 2021 | 74,2 % | 16,1 % | 14,8 % | 2021-12-01 |

| Variantas (GBM) | AUC | P@30 | n |
|---|---|---|---|
| v2: embargo, istorinė visata (pagrindinis) | 0,618 | 10,0 % | 9197 |
| v2 + be testo įmonių mokyme (group-purged) | 0,503 | 0,0 % | 2271 |
| Senieji padalijimai (be embargo) su v2 duomenimis | 0,652 | 23,3 % | 9197 |
| v2 embargo, tik senosios visatos įmonės | 0,620 | 10,0 % | 9052 |
| Senoji versija (auditas) | 0,643–0,654 | 17,3–21,3 % | 9581 |

## 3. Kalibracija – GBM

Tikimybės rodomos tik jei Brier skill score > 0.0 VISAIS testo metais

| Testas | Kalibracijos kohortos | Ankstesnė bazė | Testo bazė | Vid. prognozė | Brier | Brier (bazė) | BSS | Nuolydis |
|---|---|---|---|---|---|---|---|---|
| 2017 | nėra ankstesnių OOS duomenų | – | – | – | – | – | – | – |
| 2018 | 2015 | 3,5 % | 12,8 % | 4,0 % | 0,1179 | 0,1203 | 0,020 | 1,37 |
| 2019 | 2015,2016 | 4,0 % | 3,3 % | 4,6 % | 0,0319 | 0,0323 | 0,012 | 1,40 |
| 2020 | 2015,2016,2017 | 5,1 % | 4,5 % | 6,2 % | 0,0444 | 0,0426 | -0,043 | 0,14 |
| 2021 | 2015,2016,2017,2018 | 7,2 % | 3,8 % | 10,3 % | 0,0429 | 0,0380 | -0,130 | 0,28 |

**Ar rodyti tikimybes: NE – rodomas reitingo balas**

## 3. Kalibracija – Logistinė regresija

Tikimybės rodomos tik jei Brier skill score > 0.0 VISAIS testo metais

| Testas | Kalibracijos kohortos | Ankstesnė bazė | Testo bazė | Vid. prognozė | Brier | Brier (bazė) | BSS | Nuolydis |
|---|---|---|---|---|---|---|---|---|
| 2017 | nėra ankstesnių OOS duomenų | – | – | – | – | – | – | – |
| 2018 | 2015 | 3,5 % | 12,8 % | 3,5 % | 0,1196 | 0,1203 | 0,007 | 0,65 |
| 2019 | 2015,2016 | 4,0 % | 3,3 % | 3,0 % | 0,0320 | 0,0323 | 0,007 | 1,21 |
| 2020 | 2015,2016,2017 | 5,1 % | 4,5 % | 4,5 % | 0,0431 | 0,0426 | -0,011 | -0,67 |
| 2021 | 2015,2016,2017,2018 | 7,2 % | 3,8 % | 5,9 % | 0,0373 | 0,0380 | 0,017 | 0,56 |

**Ar rodyti tikimybes: NE – rodomas reitingo balas**

![Patikimumo diagrama](docs/v2/reliability_walk_forward.png)

![P@30 pagal metus](docs/v2/p_at_30_by_year.png)

## 4. Jautrumo analizė: biržoje buvusios įmonės be kainų istorijos

Šių įmonių grąžos NEŽINOMOS. Kapitalizacijai naudojama viešoji akcijų dalis (dei:EntityPublicFloat – apatinė riba), kainos požymiai – trūkstami. Scenarijai nėra faktai – tai ribos.

| Metai | Su kaina | Be kainos | Be kainos dalis | Iš jų išėjo per 3 m. | Išėjimo tipai |
|---|---|---|---|---|---|
| 2017 | 1457 | 170 | 10,4 % | 75 | acquired: 58, delisted_other: 8, bankrupt: 6, went_private: 3 |
| 2018 | 1616 | 137 | 7,8 % | 61 | acquired: 46, bankrupt: 6, went_private: 6, delisted_other: 3 |
| 2019 | 1831 | 133 | 6,8 % | 58 | acquired: 40, bankrupt: 8, went_private: 5, delisted_other: 4, unknown: 1 |
| 2020 | 2022 | 107 | 5,0 % | 58 | acquired: 43, bankrupt: 7, went_private: 5, delisted_other: 3 |
| 2021 | 2271 | 108 | 4,5 % | 65 | acquired: 40, bankrupt: 16, delisted_other: 6, went_private: 2, unknown: 1 |

| Scenarijus | AUC | P@30 | Be kainos įmonių top 30 |
|---|---|---|---|
| Pagrindinis (tik su kainomis) | 0,618 | 10,0 % | – |
| S1: visų be kainos y = 0 | 0,607 | 8,0 % | 13,3 % |
| S2: bazinis dažnis (išėjusių y = 0) | 0,608 (0,601…0,614) | 8,5 % | 13,3 % |
| S3: optimistinis modeliui | 0,646 | 14,0 % | 13,3 % |

## 5. 2022 m. nepriklausomas holdout

Šiame paleidime holdout nevykdytas (V2_HOLDOUT=0).
