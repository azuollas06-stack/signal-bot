# INVESTAI C4 – S2 variantas B: aprėpties ir semantikos diagnostika

- **Data:** 2026-12-11.
- **Šaka:** `investai-c4-impl`.
- **Požymių versija:** `pit_clean_v3`.
- **Patikros paleidimas:** 48773822498.
- **Šaltinis:** `c4src-8117020d609b-3b32ffff696c` (SEC failai, `Last-Modified` Fri, 11 Dec 2026 05:52:47 GMT).
- **Tai tik duomenų semantikos ir aprėpties diagnostika.** Modelio rezultatai, balai ar baigtys nenaudoti ir neraportuojami; semantikos taisyklės jais nepasirinktos.
- **Imtis:** visos 26 073 kūrimo eilutės patikrintos. Aprėptis skaičiuojama „ok“ eilutėse – tose, kuriose t metu yra pajamų serija.

## 1. Suvestinė (A – griežta, B – pagrindinė, V6.2 – užšaldyta)

**Stulpelių paaiškinimas:**
- **Išvestas 0** – B reikšmė, kurioje bent vienas neprivalomas komponentas yra `never_reported_zero`;
- **Aiškus 0** – bent vienas komponentas aiškiai pateiktas kaip 0;
- **Nežinoma (B NaN)** – trūksta neprivalomo komponento (`missing_unknown`);
- **Iš jų anksčiau pateikta** – `reported_le_t_not_current`;
- **Trūksta privalomo** – B NaN dėl privalomo komponento;
- **Formulė** – B NaN dėl vardiklio sąlygos (EBITDA ≤ 0, investuotas kapitalas ≤ 0, `_div`).

| Požymis | Tinkamos eilutės | A ne NaN | B ne NaN | V6.2 ne NaN | Aprėpties pokytis A→B | Išvestas 0 | Aiškus 0 | Nežinoma (B NaN) | Iš jų anksčiau pateikta | Trūksta privalomo | Formulė (NaN) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `roic` | 24 666 | 285 (1.2 %) | 5 468 (22.2 %) | 18 839 (76.4 %) | +21.0 p. p. | 5 183 | 669 | 14 298 | 6 005 | 4 499 | 401 |
| `netdebt_ebitda` | 24 666 | 250 (1.0 %) | 4 572 (18.5 %) | 15 550 (63.0 %) | +17.5 p. p. | 4 322 | 555 | 10 279 | 4 355 | 4 799 | 5 016 |
| `debt_equity` | 24 666 | 1 667 (6.8 %) | 7 946 (32.2 %) | 15 268 (61.9 %) | +25.5 p. p. | 6 279 | 800 | 14 804 | 5 166 | 558 | 1 358 |
| `no_debt` | 24 666 | 1 774 (7.2 %) | 8 736 (35.4 %) | 16 724 (67.8 %) | +28.2 p. p. | 6 962 | 887 | 15 930 | 5 548 | 0 | 0 |
| `debt_due12_to_cash` | 24 666 | 1 857 (7.5 %) | 7 600 (30.8 %) | 9 711 (39.4 %) | +23.3 p. p. | 5 743 | 193 | 2 111 | 879 | 14 955 | 0 |
| `cash_runway_y` | 24 666 | 5 814 (23.6 %) | 16 003 (64.9 %) | 23 882 (96.8 %) | +41.3 p. p. | 10 189 | 478 | 4 671 | 2 013 | 3 992 | 0 |

## 2. Kodėl B lieka NaN (`missing_unknown` priežastys, eilučių skaičius)

Viena eilutė gali turėti kelias priežastis, todėl sumos gali viršyti „Nežinoma“.

| Požymis | `alternative_concept_reported` | `debt_evidence_elsewhere` | `no_balance_sheet_anchor` | `reported_le_t_not_current` | `unit_mismatch` |
|---|---|---|---|---|---|
| `roic` | 10 236 | 1 147 | 0 | 6 005 | 20 |
| `netdebt_ebitda` | 7 418 | 649 | 0 | 4 355 | 18 |
| `debt_equity` | 10 365 | 1 328 | 0 | 5 166 | 5 |
| `no_debt` | 11 201 | 1 382 | 5 | 5 548 | 12 |
| `debt_due12_to_cash` | 1 224 | 0 | 0 | 879 | 8 |
| `cash_runway_y` | 2 650 | 0 | 0 | 2 013 | 8 |

Dažniausia priežastis – `alternative_concept_reported`: įmonė skolą ar investicijas žymi kitu konceptu, todėl 0 neišvedamas (4 taisyklė). Tai sąmoningai konservatyvu: teisingumas svarbiau už aprėptį.

## 3. Pagal metus (B ne NaN / A ne NaN / išvestas 0)

| Metai | `roic` | `netdebt_ebitda` | `debt_equity` | `no_debt` | `debt_due12_to_cash` | `cash_runway_y` |
|---|---|---|---|---|---|---|
| 2012 | 773 / 35 / 738 | 681 / 32 / 649 | 1 007 / 164 / 843 | 1 079 / 171 / 908 | 525 / 132 / 393 | 1 650 / 560 / 1 090 |
| 2013 | 670 / 24 / 646 | 584 / 21 / 563 | 939 / 158 / 781 | 1 007 / 167 / 840 | 746 / 171 / 575 | 1 594 / 535 / 1 059 |
| 2014 | 597 / 22 / 575 | 521 / 21 / 500 | 872 / 163 / 709 | 940 / 170 / 770 | 770 / 172 / 598 | 1 607 / 556 / 1 051 |
| 2015 | 545 / 26 / 519 | 461 / 23 / 438 | 778 / 162 / 616 | 870 / 174 / 696 | 776 / 176 / 600 | 1 624 / 554 / 1 070 |
| 2016 | 489 / 25 / 464 | 414 / 24 / 390 | 703 / 145 / 558 | 796 / 154 / 642 | 770 / 170 / 600 | 1 574 / 541 / 1 033 |
| 2017 | 489 / 32 / 457 | 423 / 31 / 392 | 686 / 168 / 518 | 766 / 178 / 588 | 739 / 173 / 566 | 1 511 / 536 / 975 |
| 2018 | 458 / 33 / 425 | 380 / 29 / 351 | 646 / 160 / 486 | 713 / 168 / 545 | 743 / 192 / 551 | 1 499 / 566 / 933 |
| 2019 | 491 / 24 / 467 | 393 / 23 / 370 | 760 / 170 / 590 | 843 / 183 / 660 | 808 / 203 / 605 | 1 674 / 652 / 1 022 |
| 2020 | 492 / 30 / 462 | 355 / 21 / 334 | 789 / 192 / 597 | 880 / 209 / 671 | 852 / 227 / 625 | 1 624 / 652 / 972 |
| 2021 | 464 / 34 / 430 | 360 / 25 / 335 | 766 / 185 / 581 | 842 / 200 / 642 | 871 / 241 / 630 | 1 646 / 662 / 984 |

## 4. Pagal įmones

Pilna lentelė – `out_c4/s2b_coverage_by_company.csv` (CIK × požymis: tinkamos eilutės, A ne NaN, B ne NaN, išvesti 0).

| Požymis | Įmonių | Įmonių, kurių aprėptis padidėjo | Įmonių su išvestu 0 | Įmonių, kuriose visos B reikšmės – išvesti 0 | Išvesto 0 eilučių vienai įmonei (mediana / maks.) |
|---|---|---|---|---|---|
| `roic` | 4 781 | 1 638 | 1 638 | 1 610 | 2 / 10 |
| `netdebt_ebitda` | 4 781 | 1 347 | 1 347 | 1 323 | 2 / 10 |
| `debt_equity` | 4 781 | 1 921 | 1 921 | 1 820 | 2 / 10 |
| `no_debt` | 4 781 | 2 067 | 2 067 | 1 958 | 2 / 10 |
| `debt_due12_to_cash` | 4 781 | 1 447 | 1 447 | 1 372 | 3 / 10 |
| `cash_runway_y` | 4 781 | 2 313 | 2 313 | 2 081 | 4 / 10 |

## 5. Įrodymų kokybė ir patikra

| Patikra | Rezultatas |
|---|---|
| Kiekvienas išvestas 0 turi įrodymų įrašą: nėra registruoto ar alternatyvaus fakto ≤ t, yra balanso inkaras, yra faktų ≤ t; visai nulinei skolai – nėra nenulinio skolos įrodymo | ✅ (0 pažeidimų) |
| Įrodymų keliai A (Python) ir B (pandas) sutampa | ✅ (0) |
| A ≠ NaN ⇒ B = A | ✅ (0) |
| B ir V6.2 ≠ NaN ⇒ B = V6.2 | ✅ (0) |
| B reikšmė, kai V6.2 = NaN (visa skola – išvestas 0; aprašomoji) | {"debt_equity": 910, "no_debt": 979} |
| `__strictA` = v2 griežta (regresija) | ✅ (0) |
| Kiti požymiai nepakito (palyginti su `semantics="A"`) | ✅  |

