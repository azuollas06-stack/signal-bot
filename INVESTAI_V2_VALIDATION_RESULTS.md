# INVESTAI V2 – VALIDAVIMO REZULTATAI

Automatiškai sugeneruota (2026-12-04T14:27:25+00:00). Duomenų versija `e4f9cb507f54bffe-3a6189f9`, konfigūracija `704c070d3536354c`, Git `72d006a0f3c4459c38939f9e25dc171a32e9c67e`.

## 1. Walk-forward su 3 m. embargo (testas 2017–2021)

Kiekvieniems testo metams Y mokoma tik iš kohortų t ≤ Y−3 (jų 36 mėn. rezultatas pasibaigęs iki Y-12-31).

| Testo kohorta | Mokymo kohortos | Mokymo eilučių | Testo eilučių |
|---|---|---|---|
| 2015 | 2012–2012 | 1079 | 1342 |
| 2016 | 2012–2013 | 2268 | 1429 |
| 2017 | 2012–2014 | 3543 | 1457 |
| 2018 | 2012–2015 | 4885 | 1616 |
| 2019 | 2012–2016 | 6314 | 1830 |
| 2020 | 2012–2017 | 7771 | 2022 |
| 2021 | 2012–2018 | 9387 | 2271 |

| Modelis | AUC | PR-AUC | AUC dydžio viduje | P@10 | P@30 (95 % PI) | Top 10 % | Recall top 10 % | Top30 ≥5× (maks., 3 m.) | Top30 ≥10× (maks., 3 m.) | Top30 mediana r3 |
|---|---|---|---|---|---|---|---|---|---|---|
| GBM (dabartinis) | 0,618 | 0,082 | 0,582 | 12,0 % | 10,0 % (6,2 %–15,8 %) | 11,9 % | 19,9 % | 11,3 % | 0,7 % | 1,00 |
| Logistinė regresija | 0,621 | 0,093 | 0,530 | 6,0 % | 12,0 % (7,7 %–18,2 %) | 10,0 % | 16,8 % | 14,0 % | 2,7 % | 0,57 |
| Tik kapitalizacija (mažiausios) | 0,625 | 0,086 | 0,494 | 4,0 % | 8,0 % (4,6 %–13,5 %) | 9,5 % | 15,9 % | 9,3 % | 2,7 % | 0,91 |
| Atsitiktinė atranka | 0,497 | 0,058 | 0,531 | 4,0 % | 2,7 % (1,0 %–6,7 %) | 5,1 % | 8,6 % | 0,7 % | 0,7 % | 1,13 |

Atsitiktinės atrankos P@30 pasiskirstymas (2000 kartų): vidurkis 6,2 %, 95 % intervalas 2,7 %–10,0 %.

**GBM (dabartinis) − tik kapitalizacija:** AUC skirtumas -0,007 (95 % -0,034…0,020), P@30 skirtumas 1,9 % (95 % -4,7 %…8,0 %). Pastaba: bootstrap metų viduje neįvertina bendrų metų šokų – intervalai per siauri.

**Logistinė regresija − tik kapitalizacija:** AUC skirtumas -0,004 (95 % -0,031…0,023), P@30 skirtumas 3,8 % (95 % -2,0 %…10,0 %). Pastaba: bootstrap metų viduje neįvertina bendrų metų šokų – intervalai per siauri.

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
| 2019 | 1,09 | 0,99 | 1,90 | 1,14 | 1,28 | 1,09 | 1,25 |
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
| v2: embargo, istorinė visata (pagrindinis) | 0,618 | 10,0 % | 9196 |
| v2 + be testo įmonių mokyme (group-purged) | 0,503 | 0,0 % | 2271 |
| Senieji padalijimai (be embargo) su v2 duomenimis | 0,652 | 23,3 % | 9196 |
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
| 2019 | 1830 | 133 | 6,8 % | 58 | acquired: 40, bankrupt: 8, went_private: 5, delisted_other: 4, unknown: 1 |
| 2020 | 2022 | 107 | 5,0 % | 58 | acquired: 43, bankrupt: 7, went_private: 5, delisted_other: 3 |
| 2021 | 2271 | 108 | 4,5 % | 65 | acquired: 40, bankrupt: 16, delisted_other: 6, went_private: 2, unknown: 1 |

| Scenarijus | AUC | P@30 | Be kainos įmonių top 30 |
|---|---|---|---|
| Pagrindinis (tik su kainomis) | 0,618 | 10,0 % | – |
| S1: visų be kainos y = 0 | 0,607 | 8,0 % | 13,3 % |
| S2: bazinis dažnis (išėjusių y = 0) | 0,608 (0,601…0,614) | 8,5 % | 13,3 % |
| S3: optimistinis modeliui | 0,646 | 14,0 % | 13,3 % |

## 5. 2022 m. nepriklausomas holdout

Protokolas `v2/holdout_protocol.json` (SHA `7da7e448a76bd3f9`), užregistruotas Git'e prieš paleidimą.

**Iš anksto užregistruotos sprendimo taisyklės (pagrindinis variantas):**

| Kriterijus | Rezultatas |
|---|---|
| GBM AUC > dydžio AUC (bootstrap 95 % PI > 0) | ❌ ne |
| GBM AUC dydžio kvintilių viduje ≥ 0,55 | ✅ taip |
| GBM P@30 > atsitiktinės atrankos 97,5 procentilio | ❌ ne |
| **Modelis prideda vertės virš dydžio efekto** | **❌ ne** |
| Rodyti tikimybes (BSS > 0 holdout ir walk-forward) | ❌ ne |

### Pagrindinis: mokymas kohortomis ≤ 2019 (mokymas 2012–2019, testas 2022-12-31 → 2025-12-31)

| Modelis | AUC | PR-AUC | AUC dydžio viduje | P@10 | P@30 (95 % PI) | Top 10 % | Recall top 10 % | Top30 ≥5× (maks., 3 m.) | Top30 ≥10× (maks., 3 m.) | Top30 mediana r3 |
|---|---|---|---|---|---|---|---|---|---|---|
| GBM (dabartinis) | 0,620 | 0,137 | 0,583 | 30,0 % | 20,0 % (9,5 %–37,3 %) | 15,3 % | 17,6 % | 13,3 % | 6,7 % | 1,24 |
| Logistinė regresija | 0,636 | 0,140 | 0,606 | 30,0 % | 13,3 % (5,3 %–29,7 %) | 16,2 % | 18,6 % | 13,3 % | 3,3 % | 0,35 |
| Tik kapitalizacija (mažiausios) | 0,599 | 0,128 | 0,495 | 20,0 % | 13,3 % (5,3 %–29,7 %) | 14,4 % | 16,6 % | 13,3 % | 6,7 % | 0,76 |
| Atsitiktinė atranka | 0,482 | 0,082 | 0,482 | 10,0 % | 3,3 % (0,6 %–16,7 %) | 7,2 % | 8,3 % | 3,3 % | 0,0 % | 1,08 |

Atsitiktinės atrankos P@30: 8,7 % (95 % 0,0 %–20,0 %). 5 m. rodikliai negalimi (2027 m.), todėl 5× ir 10× – kaip maksimumas per 3 m.

Portfelis (3 m. grąžos daugiklis): Top30 GBM 2,04, Logit 1,30, dydis 1,57, atsitikt. 1,21, visos akcijos EW 1,55, IWM 1,47, SPY 1,85.

**Pagal kapitalizaciją (GBM):**

| Grupė | n | 3× (n) | Bazė | AUC GBM | AUC dydis | Top30 GBM 3× |
|---|---|---|---|---|---|---|
| < 300 mln. $ | 481 | 61 | 12,7 % | 0,569 | 0,589 | 20,0 % |
| 0,3–2 mlrd. $ | 685 | 67 | 9,8 % | 0,565 | 0,564 | 13,3 % |
| 2–10 mlrd. $ | 604 | 39 | 6,5 % | 0,555 | 0,453 | 16,7 % |
| > 10 mlrd. $ | 457 | 26 | 5,7 % | 0,667 | 0,423 | 13,3 % |

**Pagal sektorių (GBM):**

| Grupė | n | 3× (n) | Bazė | AUC GBM | AUC dydis | Top30 GBM 3× |
|---|---|---|---|---|---|---|
| Didmeninė prekyba | 54 | 3 | 5,6 % | 0,562 | 0,804 | 10,0 % |
| Finansai ir nekilnojamas turtas | 407 | 17 | 4,2 % | 0,822 | 0,672 | 26,7 % |
| Gamyba | 978 | 109 | 11,2 % | 0,541 | 0,560 | 23,3 % |
| Kasyba ir energetika | 80 | 7 | 8,8 % | 0,571 | 0,691 | 13,3 % |
| Mažmeninė prekyba | 120 | 7 | 5,8 % | 0,752 | 0,700 | 13,3 % |
| Paslaugos | 381 | 28 | 7,3 % | 0,680 | 0,595 | 10,0 % |
| Statyba | 31 | 11 | 35,5 % | 0,545 | 0,723 | 36,7 % |
| Transportas, ryšiai, komunalinės | 169 | 11 | 6,5 % | 0,641 | 0,579 | 13,3 % |
| Žemės ūkis | 7 | 0 | 0,0 % | – | – | 0,0 % |

Kalibracija (Platt iš 2015–2019 OOS): Brier 0,0784 vs bazė 0,0797, BSS 0,017, vid. prognozė 10,6 %, faktinis 8,7 %.

GBM − dydis: AUC 0,021 (95 % -0,017…0,061), P@30 5,0 % (95 % -10,0 %…20,0 %).

Jautrumas (be kainų įmonės): S1 AUC 0,618 / P@30 20,0 %; S2 AUC 0,616 / P@30 20,0 %; S3 AUC 0,622 / P@30 20,0 %.

### Griežtas: mokymas kohortomis ≤ 2016 (mokymas 2012–2016, testas 2022-12-31 → 2025-12-31)

| Modelis | AUC | PR-AUC | AUC dydžio viduje | P@10 | P@30 (95 % PI) | Top 10 % | Recall top 10 % | Top30 ≥5× (maks., 3 m.) | Top30 ≥10× (maks., 3 m.) | Top30 mediana r3 |
|---|---|---|---|---|---|---|---|---|---|---|
| GBM (dabartinis) | 0,604 | 0,130 | 0,558 | 10,0 % | 10,0 % (3,5 %–25,6 %) | 15,8 % | 18,1 % | 13,3 % | 3,3 % | 0,77 |
| Logistinė regresija | 0,620 | 0,142 | 0,579 | 20,0 % | 20,0 % (9,5 %–37,3 %) | 16,2 % | 18,6 % | 23,3 % | 10,0 % | 0,82 |
| Tik kapitalizacija (mažiausios) | 0,599 | 0,128 | 0,495 | 20,0 % | 13,3 % (5,3 %–29,7 %) | 14,4 % | 16,6 % | 13,3 % | 6,7 % | 0,76 |
| Atsitiktinė atranka | 0,482 | 0,082 | 0,482 | 10,0 % | 3,3 % (0,6 %–16,7 %) | 7,2 % | 8,3 % | 3,3 % | 0,0 % | 1,08 |

Atsitiktinės atrankos P@30: 8,7 % (95 % 0,0 %–20,0 %). 5 m. rodikliai negalimi (2027 m.), todėl 5× ir 10× – kaip maksimumas per 3 m.

Portfelis (3 m. grąžos daugiklis): Top30 GBM 1,66, Logit 2,06, dydis 1,57, atsitikt. 1,21, visos akcijos EW 1,55, IWM 1,47, SPY 1,85.

**Pagal kapitalizaciją (GBM):**

| Grupė | n | 3× (n) | Bazė | AUC GBM | AUC dydis | Top30 GBM 3× |
|---|---|---|---|---|---|---|
| < 300 mln. $ | 481 | 61 | 12,7 % | 0,563 | 0,589 | 23,3 % |
| 0,3–2 mlrd. $ | 685 | 67 | 9,8 % | 0,562 | 0,564 | 16,7 % |
| 2–10 mlrd. $ | 604 | 39 | 6,5 % | 0,535 | 0,453 | 16,7 % |
| > 10 mlrd. $ | 457 | 26 | 5,7 % | 0,614 | 0,423 | 6,7 % |

**Pagal sektorių (GBM):**

| Grupė | n | 3× (n) | Bazė | AUC GBM | AUC dydis | Top30 GBM 3× |
|---|---|---|---|---|---|---|
| Didmeninė prekyba | 54 | 3 | 5,6 % | 0,706 | 0,804 | 10,0 % |
| Finansai ir nekilnojamas turtas | 407 | 17 | 4,2 % | 0,741 | 0,672 | 13,3 % |
| Gamyba | 978 | 109 | 11,2 % | 0,549 | 0,560 | 13,3 % |
| Kasyba ir energetika | 80 | 7 | 8,8 % | 0,468 | 0,691 | 10,0 % |
| Mažmeninė prekyba | 120 | 7 | 5,8 % | 0,685 | 0,700 | 13,3 % |
| Paslaugos | 381 | 28 | 7,3 % | 0,654 | 0,595 | 23,3 % |
| Statyba | 31 | 11 | 35,5 % | 0,764 | 0,723 | 36,7 % |
| Transportas, ryšiai, komunalinės | 169 | 11 | 6,5 % | 0,545 | 0,579 | 6,7 % |
| Žemės ūkis | 7 | 0 | 0,0 % | – | – | 0,0 % |
