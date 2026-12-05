# InvestAI V5 – modelių validacija (2 etapas)

Iš anksto nustatyta taisyklė: modelis turi pranašumą, jei jis įveikia ABU: pirminį (iš anksto paskirtą) baseline IR stipriausią baseline (didžiausias testo AUC, be atsitiktinio). Kiekvienam palyginimui VISI: (1) AUC skirtumo bootstrap 95 % PI apatinė riba > 0; (2) reikšminga po Holm korekcijos (α = 0,05) visoje tikslų × modelių × baseline šeimoje; (3) PR-AUC skirtumo vidurkis > 0. Kitaip – pranašumas NEĮRODYTAS.

Walk-forward: kiekvieniems testo metams Y mokoma tik su kohortomis ≤ Y − embargo (embargo = tikslo horizontas). Parametrai fiksuoti iš anksto; L1 C parenkamas tik mokymo duomenyse. Testo duomenys derinimui nenaudoti.

AUC/PR-AUC – rikiavimo kokybė, ne tikimybės. Kalibracija (logit) pateikiama tik informacijai – nepriklausomai nepatvirtinta.

## biz25 – Augimas: pajamos +25 % per 4 ketv.

Modelis: augimo potencialas · visata: visos · požymių: 79 · pirminis baseline: `last_growth` · stipriausias: `last_growth` · verdiktas: **ĮRODYTAS (hgb, l1, logit; prieš last_growth)**

| Metai | Mokymas | n mok. | teig. mok. | n test. | teig. test. | L1 C | L1 ne-nulinių |
|---|---|---|---|---|---|---|---|
| 2014 | 2012–2012 | 2191 | 311 | 2293 | 382 | 0.1 | 62 |
| 2015 | 2012–2013 | 4439 | 682 | 2296 | 319 | 0.1 | 92 |
| 2016 | 2012–2014 | 6732 | 1064 | 2310 | 426 | 0.03 | 64 |
| 2017 | 2012–2015 | 9028 | 1383 | 2273 | 453 | 0.03 | 71 |
| 2018 | 2012–2016 | 11338 | 1809 | 2442 | 383 | 0.3 | 118 |
| 2019 | 2012–2017 | 13611 | 2262 | 2513 | 349 | 0.03 | 92 |
| 2020 | 2012–2018 | 16053 | 2645 | 2577 | 791 | 1.0 | 127 |
| 2021 | 2012–2019 | 18566 | 2994 | 2744 | 906 | 0.03 | 91 |

| Modelis / baseline | n | teig. | AUC | PR-AUC | bazinė dalis | top 10 % tikslumas | top 10 % atšaukimas | lift | TP/FP/FN/TN |
|---|---|---|---|---|---|---|---|---|---|
| logit | 19448 | 4009 | 0,771 | 0,488 | 20,61 % | 59,1 % | 28,7 % | 2,865 | 1151/798/2858/14641 |
| l1 | 19448 | 4009 | 0,770 | 0,497 | 20,61 % | 60,3 % | 29,3 % | 2,927 | 1176/773/2833/14666 |
| hgb | 19448 | 4009 | 0,829 | 0,544 | 20,61 % | 63,4 % | 30,8 % | 3,074 | 1235/714/2774/14725 |
| size | 19448 | 4009 | 0,565 | 0,241 | 20,61 % | 25,6 % | 12,4 % | 1,242 | 499/1450/3510/13989 |
| random | 19448 | 4009 | 0,496 | 0,204 | 20,61 % | 20,5 % | 10,0 % | 0,996 | 400/1549/3609/13890 |
| quality | 19448 | 4009 | 0,339 | 0,153 | 20,61 % | 11,8 % | 5,7 % | 0,570 | 229/1720/3780/13719 |
| last_growth | 19448 | 4009 | 0,601 | 0,330 | 20,61 % | 46,5 % | 22,6 % | 2,255 | 906/1043/3103/14396 |
| current_fcf_margin | 19448 | 4009 | 0,397 | 0,191 | 20,61 % | 23,4 % | 11,4 % | 1,135 | 456/1493/3553/13946 |
| runway_rule | 19448 | 4009 | 0,593 | 0,249 | 20,61 % | 30,8 % | 15,0 % | 1,496 | 601/1348/3408/14091 |

**Palyginimai (bootstrap metų viduje, 1000 kartų): AUC ir PR-AUC skirtumas [95 % PI], vienpusė p**

| Palyginimas | ΔAUC | p | ΔPR-AUC | Holm |
|---|---|---|---|---|
| hgb_vs_last_growth | 0,228 [0,216; 0,239] | 0,000 | 0,214 [0,197; 0,231] | reikšminga |
| hgb_vs_random | 0,332 [0,320; 0,344] | 0,000 | 0,340 [0,322; 0,356] | – |
| l1_vs_last_growth | 0,170 [0,157; 0,182] | 0,000 | 0,167 [0,150; 0,183] | reikšminga |
| l1_vs_random | 0,274 [0,261; 0,287] | 0,000 | 0,292 [0,277; 0,307] | – |
| logit_vs_last_growth | 0,170 [0,158; 0,182] | 0,000 | 0,158 [0,142; 0,174] | reikšminga |
| logit_vs_random | 0,275 [0,261; 0,288] | 0,000 | 0,284 [0,269; 0,299] | – |

Kalibracija (logit, class_weight=balanced → sistemingai per didelės): Brier 0,174, BSS -0,065. Decilių prognozė → stebėta: 0,050→0,060; 0,100→0,065; 0,142→0,073; 0,189→0,098; 0,245→0,107; 0,319→0,155; 0,420→0,203; 0,560→0,276; 0,743→0,425; 0,934→0,600

Stipriausio baseline (`last_growth`) AUC pagal dydžio kvintilius: 0: 0,568; 1: 0,587; 2: 0,609; 3: 0,633; 4: 0,629

**HGB pagal segmentus (AUC)**

Dydžio kvintiliai (0 – mažiausi): 0: 0,789 (n=3636, teig.=920); 1: 0,805 (n=3812, teig.=932); 2: 0,822 (n=3917, teig.=834); 3: 0,851 (n=3988, teig.=724); 4: 0,860 (n=4095, teig.=599)

Režimai: 2012–2016: 0,850 (n=6899); 2017–2019: 0,844 (n=7228); 2020–2021: 0,776 (n=5321)

Metai: 2014: 0,849; 2015: 0,863; 2016: 0,856; 2017: 0,844; 2018: 0,858; 2019: 0,868; 2020: 0,741; 2021: 0,804

Sektoriai: Didmeninė prekyba: 0,829 (n=613); Finansai ir nekilnojamas turtas: 0,830 (n=3127); Gamyba: 0,815 (n=8492); Kasyba ir energetika: 0,711 (n=822); Mažmeninė prekyba: 0,887 (n=1255); Paslaugos: 0,859 (n=3228); Statyba: 0,836 (n=278); Transportas, ryšiai, komunalinės: 0,830 (n=1557); Žemės ūkis: 0,848 (n=69)

Klaidos (HGB, iliustracija – ne rekomendacijos): klaidingai teigiamų pavyzdžių 8, klaidingai neigiamų 8. FP: AGIO 2015, KPTIQ 2015, CIK 1113481 2014, OCUL 2015, CIK 1583107 2015, CHRS 2015, MTDR 2014, CIK 1117480 2015. FN: SJM 2014, CIK 1004673 2014, CIK 814549 2014, CIK 708819 2014, TAYD 2014, CSL 2014, AMN 2014, HDSN 2014.

**Atskirai pagal grupę (atrankos patikra): AUC / PR-AUC**

| Grupė | n | teig. | hgb | l1 | logit | last_growth |
|---|---|---|---|---|---|---|
| be kainų | 6679 | 1352 | 0,820 / 0,521 | 0,772 / 0,484 | 0,768 / 0,470 | 0,597 / 0,323 |
| su kainomis | 12769 | 2657 | 0,834 / 0,560 | 0,771 / 0,508 | 0,774 / 0,502 | 0,602 / 0,334 |

## quality_next – Kokybė: po 4 ketv. veiklos pelnas > 0 ir FCF > 0

Modelis: verslo kokybė · visata: visos · požymių: 79 · pirminis baseline: `current_fcf_margin` · stipriausias: `quality` · verdiktas: **ĮRODYTAS (hgb, l1, logit; prieš current_fcf_margin ir quality)**

| Metai | Mokymas | n mok. | teig. mok. | n test. | teig. test. | L1 C | L1 ne-nulinių |
|---|---|---|---|---|---|---|---|
| 2014 | 2012–2012 | 1940 | 1255 | 2049 | 1258 | 0.1 | 64 |
| 2015 | 2012–2013 | 3934 | 2524 | 2053 | 1224 | 0.1 | 77 |
| 2016 | 2012–2014 | 5983 | 3782 | 2057 | 1237 | 0.03 | 53 |
| 2017 | 2012–2015 | 8036 | 5006 | 2014 | 1231 | 0.03 | 61 |
| 2018 | 2012–2016 | 10093 | 6243 | 2103 | 1243 | 0.1 | 90 |
| 2019 | 2012–2017 | 12107 | 7474 | 2135 | 1134 | 0.03 | 69 |
| 2020 | 2012–2018 | 14210 | 8717 | 2202 | 1238 | 0.03 | 69 |
| 2021 | 2012–2019 | 16345 | 9851 | 2380 | 1111 | 1.0 | 125 |

| Modelis / baseline | n | teig. | AUC | PR-AUC | bazinė dalis | top 10 % tikslumas | top 10 % atšaukimas | lift | TP/FP/FN/TN |
|---|---|---|---|---|---|---|---|---|---|
| logit | 16993 | 9676 | 0,886 | 0,889 | 56,94 % | 95,1 % | 16,7 % | 1,671 | 1620/83/8056/7234 |
| l1 | 16993 | 9676 | 0,894 | 0,900 | 56,94 % | 95,8 % | 16,9 % | 1,683 | 1632/71/8044/7246 |
| hgb | 16993 | 9676 | 0,902 | 0,912 | 56,94 % | 97,6 % | 17,2 % | 1,714 | 1662/41/8014/7276 |
| size | 16993 | 9676 | 0,264 | 0,430 | 56,94 % | 25,7 % | 4,5 % | 0,451 | 437/1266/9239/6051 |
| random | 16993 | 9676 | 0,500 | 0,570 | 56,94 % | 57,2 % | 10,1 % | 1,006 | 975/728/8701/6589 |
| quality | 16993 | 9676 | 0,836 | 0,847 | 56,94 % | 91,8 % | 16,2 % | 1,612 | 1563/140/8113/7177 |
| last_growth | 16993 | 9676 | 0,505 | 0,532 | 56,94 % | 33,9 % | 6,0 % | 0,596 | 578/1125/9098/6192 |
| current_fcf_margin | 16993 | 9676 | 0,819 | 0,790 | 56,94 % | 79,5 % | 14,0 % | 1,396 | 1354/349/8322/6968 |
| runway_rule | 16993 | 9676 | 0,259 | 0,542 | 56,94 % | 14,9 % | 2,6 % | 0,261 | 253/1450/9423/5867 |

**Palyginimai (bootstrap metų viduje, 1000 kartų): AUC ir PR-AUC skirtumas [95 % PI], vienpusė p**

| Palyginimas | ΔAUC | p | ΔPR-AUC | Holm |
|---|---|---|---|---|
| hgb_vs_current_fcf_margin | 0,083 [0,077; 0,089] | 0,000 | 0,121 [0,112; 0,131] | reikšminga |
| hgb_vs_quality | 0,066 [0,061; 0,071] | 0,000 | 0,065 [0,058; 0,071] | reikšminga |
| hgb_vs_random | 0,402 [0,393; 0,412] | 0,000 | 0,342 [0,331; 0,352] | – |
| l1_vs_current_fcf_margin | 0,075 [0,069; 0,082] | 0,000 | 0,109 [0,100; 0,119] | reikšminga |
| l1_vs_quality | 0,058 [0,053; 0,063] | 0,000 | 0,053 [0,046; 0,059] | reikšminga |
| l1_vs_random | 0,394 [0,384; 0,403] | 0,000 | 0,329 [0,320; 0,340] | – |
| logit_vs_current_fcf_margin | 0,067 [0,061; 0,073] | 0,000 | 0,099 [0,089; 0,108] | reikšminga |
| logit_vs_quality | 0,050 [0,045; 0,055] | 0,000 | 0,042 [0,036; 0,049] | reikšminga |
| logit_vs_random | 0,386 [0,376; 0,395] | 0,000 | 0,319 [0,309; 0,330] | – |

Kalibracija (logit, class_weight=balanced → sistemingai per didelės): Brier 0,134, BSS 0,453. Decilių prognozė → stebėta: 0,002→0,024; 0,018→0,078; 0,111→0,214; 0,320→0,433; 0,538→0,631; 0,694→0,746; 0,785→0,825; 0,847→0,886; 0,894→0,920; 0,945→0,939

Stipriausio baseline (`quality`) AUC pagal dydžio kvintilius: 0: 0,848; 1: 0,807; 2: 0,786; 3: 0,742; 4: 0,791

**HGB pagal segmentus (AUC)**

Dydžio kvintiliai (0 – mažiausi): 0: 0,882 (n=3482, teig.=970); 1: 0,870 (n=3451, teig.=1448); 2: 0,865 (n=3394, teig.=2071); 3: 0,860 (n=3355, teig.=2426); 4: 0,906 (n=3311, teig.=2761)

Režimai: 2012–2016: 0,895 (n=6159); 2017–2019: 0,906 (n=6252); 2020–2021: 0,906 (n=4582)

Metai: 2014: 0,877; 2015: 0,910; 2016: 0,914; 2017: 0,925; 2018: 0,913; 2019: 0,885; 2020: 0,917; 2021: 0,904

Sektoriai: Didmeninė prekyba: 0,756 (n=584); Finansai ir nekilnojamas turtas: 0,898 (n=1387); Gamyba: 0,925 (n=8254); Kasyba ir energetika: 0,714 (n=733); Mažmeninė prekyba: 0,855 (n=1163); Paslaugos: 0,921 (n=3076); Statyba: 0,787 (n=198); Transportas, ryšiai, komunalinės: 0,854 (n=1525); Žemės ūkis: 0,766 (n=64)

Klaidos (HGB, iliustracija – ne rekomendacijos): klaidingai teigiamų pavyzdžių 8, klaidingai neigiamų 8. FP: CIK 1396033 2014, FN 2014, TECH 2014, UHT 2015, CIK 1305168 2015, ICUI 2016, DRI 2019, CBRL 2019. FN: MBOT 2016, CIK 910267 2015, NBIX 2017, CIK 75208 2014, EFOI 2014, CIK 885074 2015, CIK 1367920 2016, CIK 1477246 2014.

**Atskirai pagal grupę (atrankos patikra): AUC / PR-AUC**

| Grupė | n | teig. | hgb | l1 | logit | current_fcf_margin | quality |
|---|---|---|---|---|---|---|---|
| be kainų | 5980 | 2774 | 0,890 / 0,858 | 0,884 / 0,851 | 0,876 / 0,835 | 0,815 / 0,712 | 0,822 / 0,770 |
| su kainomis | 11013 | 6902 | 0,905 / 0,931 | 0,893 / 0,916 | 0,886 / 0,909 | 0,819 / 0,827 | 0,837 / 0,875 |

## distress36 – Žlugimas: bankrotas arba išbraukimas be įsigijimo per 36 mėn.

Modelis: finansinis žlugimas · visata: visos · požymių: 79 · pirminis baseline: `runway_rule` · stipriausias: `runway_rule` · verdiktas: **ĮRODYTAS (hgb, l1, logit; prieš runway_rule)**

| Metai | Mokymas | n mok. | teig. mok. | n test. | teig. test. | L1 C | L1 ne-nulinių |
|---|---|---|---|---|---|---|---|
| 2015 | 2012–2012 | 2376 | 128 | 2562 | 149 | 0.1 | 81 |
| 2016 | 2012–2013 | 4787 | 257 | 2542 | 158 | 0.1 | 101 |
| 2017 | 2012–2014 | 7302 | 410 | 2456 | 155 | 0.1 | 110 |
| 2018 | 2012–2015 | 9864 | 559 | 2653 | 162 | 0.03 | 85 |
| 2019 | 2012–2016 | 12406 | 717 | 2743 | 155 | 0.03 | 90 |
| 2020 | 2012–2017 | 14862 | 872 | 2817 | 142 | 0.03 | 95 |
| 2021 | 2012–2018 | 17515 | 1034 | 2985 | 193 | 0.03 | 95 |

| Modelis / baseline | n | teig. | AUC | PR-AUC | bazinė dalis | top 10 % tikslumas | top 10 % atšaukimas | lift | TP/FP/FN/TN |
|---|---|---|---|---|---|---|---|---|---|
| logit | 18758 | 1114 | 0,661 | 0,145 | 5,94 % | 15,7 % | 26,6 % | 2,651 | 296/1584/818/16060 |
| l1 | 18758 | 1114 | 0,721 | 0,179 | 5,94 % | 19,1 % | 32,2 % | 3,215 | 359/1521/755/16123 |
| hgb | 18758 | 1114 | 0,696 | 0,160 | 5,94 % | 20,3 % | 34,3 % | 3,421 | 382/1498/732/16146 |
| size | 18758 | 1114 | 0,559 | 0,087 | 5,94 % | 11,2 % | 18,9 % | 1,890 | 211/1669/903/15975 |
| random | 18758 | 1114 | 0,468 | 0,054 | 5,94 % | 5,1 % | 8,5 % | 0,851 | 95/1785/1019/15859 |
| quality | 18758 | 1114 | 0,385 | 0,045 | 5,94 % | 3,6 % | 6,1 % | 0,609 | 68/1812/1046/15832 |
| last_growth | 18758 | 1114 | 0,444 | 0,055 | 5,94 % | 5,6 % | 9,5 % | 0,949 | 106/1774/1008/15870 |
| current_fcf_margin | 18758 | 1114 | 0,438 | 0,055 | 5,94 % | 6,1 % | 10,2 % | 1,021 | 114/1766/1000/15878 |
| runway_rule | 18758 | 1114 | 0,593 | 0,085 | 5,94 % | 13,3 % | 22,4 % | 2,239 | 250/1630/864/16014 |

**Palyginimai (bootstrap metų viduje, 1000 kartų): AUC ir PR-AUC skirtumas [95 % PI], vienpusė p**

| Palyginimas | ΔAUC | p | ΔPR-AUC | Holm |
|---|---|---|---|---|
| hgb_vs_runway_rule | 0,103 [0,084; 0,123] | 0,000 | 0,076 [0,059; 0,097] | reikšminga |
| hgb_vs_random | 0,228 [0,201; 0,253] | 0,000 | 0,107 [0,090; 0,127] | – |
| l1_vs_runway_rule | 0,129 [0,110; 0,148] | 0,000 | 0,095 [0,076; 0,116] | reikšminga |
| l1_vs_random | 0,253 [0,230; 0,277] | 0,000 | 0,126 [0,106; 0,148] | – |
| logit_vs_runway_rule | 0,069 [0,046; 0,091] | 0,000 | 0,061 [0,047; 0,079] | reikšminga |
| logit_vs_random | 0,193 [0,170; 0,219] | 0,000 | 0,093 [0,076; 0,112] | – |

Kalibracija (logit, class_weight=balanced → sistemingai per didelės): Brier 0,187, BSS -2,345. Decilių prognozė → stebėta: 0,001→0,034; 0,016→0,050; 0,080→0,019; 0,151→0,035; 0,226→0,043; 0,317→0,040; 0,420→0,051; 0,538→0,068; 0,675→0,097; 0,869→0,158

Stipriausio baseline (`runway_rule`) AUC pagal dydžio kvintilius: 0: 0,601; 1: 0,600; 2: 0,570; 3: 0,561; 4: 0,528

**HGB pagal segmentus (AUC)**

Dydžio kvintiliai (0 – mažiausi): 0: 0,706 (n=3752, teig.=395); 1: 0,700 (n=3750, teig.=216); 2: 0,659 (n=3750, teig.=138); 3: 0,682 (n=3751, teig.=65); 4: 0,651 (n=3755, teig.=300)

Režimai: 2012–2016: 0,741 (n=5104); 2017–2019: 0,720 (n=7852); 2020–2021: 0,705 (n=5802)

Metai: 2015: 0,773; 2016: 0,708; 2017: 0,729; 2018: 0,761; 2019: 0,802; 2020: 0,736; 2021: 0,694

Sektoriai: Didmeninė prekyba: 0,666 (n=568); Finansai ir nekilnojamas turtas: 0,576 (n=3086); Gamyba: 0,714 (n=8155); Kasyba ir energetika: 0,664 (n=835); Mažmeninė prekyba: 0,754 (n=1160); Paslaugos: 0,748 (n=3116); Statyba: 0,431 (n=261); Transportas, ryšiai, komunalinės: 0,601 (n=1499)

Klaidos (HGB, iliustracija – ne rekomendacijos): klaidingai teigiamų pavyzdžių 8, klaidingai neigiamų 8. FP: CIK 1344413 2015, FTFT 2018, CIK 1054274 2016, CIK 18172 2016, CIK 857737 2017, CRC 2020, CIK 1365916 2018, PHUN 2020. FN: IESC 2015, CIK 813828 2015, SWK 2015, SMCI 2016, CIK 2034 2016, AME 2015, CIK 1104188 2015, ABBV 2016.

**Atskirai pagal grupę (atrankos patikra): AUC / PR-AUC**

| Grupė | n | teig. | hgb | l1 | logit | runway_rule |
|---|---|---|---|---|---|---|
| be kainų | 6850 | 737 | 0,739 / 0,287 | 0,732 / 0,290 | 0,653 / 0,236 | 0,627 / 0,161 |
| su kainomis | 11908 | 377 | 0,610 / 0,046 | 0,649 / 0,057 | 0,632 / 0,052 | 0,489 / 0,033 |

## bk36 – Bankrotas per 36 mėn.

Modelis: bankrotas · visata: visos · požymių: 79 · pirminis baseline: `runway_rule` · stipriausias: `size` · verdiktas: **ĮRODYTAS (hgb, l1; prieš runway_rule ir size)**

| Metai | Mokymas | n mok. | teig. mok. | n test. | teig. test. | L1 C | L1 ne-nulinių |
|---|---|---|---|---|---|---|---|
| 2015 | 2012–2012 | 2376 | 44 | 2562 | 59 | 0.1 | 69 |
| 2016 | 2012–2013 | 4787 | 96 | 2542 | 44 | 0.1 | 96 |
| 2017 | 2012–2014 | 7302 | 157 | 2456 | 57 | 0.1 | 105 |
| 2018 | 2012–2015 | 9864 | 216 | 2653 | 72 | 0.03 | 83 |
| 2019 | 2012–2016 | 12406 | 260 | 2743 | 80 | 0.03 | 86 |
| 2020 | 2012–2017 | 14862 | 317 | 2817 | 54 | 0.03 | 89 |
| 2021 | 2012–2018 | 17515 | 389 | 2985 | 86 | 0.03 | 91 |

| Modelis / baseline | n | teig. | AUC | PR-AUC | bazinė dalis | top 10 % tikslumas | top 10 % atšaukimas | lift | TP/FP/FN/TN |
|---|---|---|---|---|---|---|---|---|---|
| logit | 18758 | 452 | 0,753 | 0,115 | 2,41 % | 10,7 % | 44,7 % | 4,459 | 202/1678/250/16628 |
| l1 | 18758 | 452 | 0,842 | 0,159 | 2,41 % | 12,9 % | 53,8 % | 5,364 | 243/1637/209/16669 |
| hgb | 18758 | 452 | 0,822 | 0,163 | 2,41 % | 14,7 % | 61,1 % | 6,093 | 276/1604/176/16702 |
| size | 18758 | 452 | 0,731 | 0,049 | 2,41 % | 5,2 % | 21,7 % | 2,163 | 98/1782/354/16524 |
| random | 18758 | 452 | 0,468 | 0,021 | 2,41 % | 1,8 % | 7,5 % | 0,750 | 34/1846/418/16460 |
| quality | 18758 | 452 | 0,269 | 0,015 | 2,41 % | 0,1 % | 0,4 % | 0,044 | 2/1878/450/16428 |
| last_growth | 18758 | 452 | 0,411 | 0,022 | 2,41 % | 2,6 % | 10,8 % | 1,082 | 49/1831/403/16475 |
| current_fcf_margin | 18758 | 452 | 0,343 | 0,018 | 2,41 % | 1,8 % | 7,5 % | 0,750 | 34/1846/418/16460 |
| runway_rule | 18758 | 452 | 0,675 | 0,049 | 2,41 % | 7,2 % | 29,9 % | 2,980 | 135/1745/317/16561 |

**Palyginimai (bootstrap metų viduje, 1000 kartų): AUC ir PR-AUC skirtumas [95 % PI], vienpusė p**

| Palyginimas | ΔAUC | p | ΔPR-AUC | Holm |
|---|---|---|---|---|
| hgb_vs_runway_rule | 0,147 [0,117; 0,176] | 0,000 | 0,116 [0,086; 0,151] | reikšminga |
| hgb_vs_size | 0,090 [0,063; 0,116] | 0,000 | 0,116 [0,085; 0,149] | reikšminga |
| hgb_vs_random | 0,353 [0,321; 0,386] | 0,000 | 0,144 [0,112; 0,177] | – |
| l1_vs_runway_rule | 0,167 [0,139; 0,196] | 0,000 | 0,112 [0,086; 0,142] | reikšminga |
| l1_vs_size | 0,111 [0,086; 0,135] | 0,000 | 0,112 [0,085; 0,141] | reikšminga |
| l1_vs_random | 0,374 [0,341; 0,405] | 0,000 | 0,140 [0,113; 0,172] | – |
| logit_vs_runway_rule | 0,079 [0,044; 0,116] | 0,000 | 0,068 [0,048; 0,089] | reikšminga |
| logit_vs_size | 0,023 [-0,007; 0,053] | 0,078 | 0,067 [0,048; 0,089] | nereikšminga |
| logit_vs_random | 0,285 [0,247; 0,323] | 0,000 | 0,095 [0,076; 0,118] | – |

Kalibracija (logit, class_weight=balanced → sistemingai per didelės): Brier 0,075, BSS -2,205. Decilių prognozė → stebėta: 0,000→0,006; 0,000→0,010; 0,000→0,010; 0,000→0,014; 0,001→0,013; 0,005→0,011; 0,016→0,011; 0,056→0,024; 0,242→0,031; 0,789→0,111

Stipriausio baseline (`size`) AUC pagal dydžio kvintilius: 0: 0,496; 1: 0,509; 2: 0,567; 3: 0,670; 4: 0,325

**HGB pagal segmentus (AUC)**

Dydžio kvintiliai (0 – mažiausi): 0: 0,774 (n=3752, teig.=202); 1: 0,822 (n=3750, teig.=138); 2: 0,754 (n=3750, teig.=84); 3: 0,802 (n=3751, teig.=17); 4: 0,881 (n=3755, teig.=11)

Režimai: 2012–2016: 0,883 (n=5104); 2017–2019: 0,858 (n=7852); 2020–2021: 0,814 (n=5802)

Metai: 2015: 0,889; 2016: 0,883; 2017: 0,855; 2018: 0,890; 2019: 0,918; 2020: 0,849; 2021: 0,785

Sektoriai: Didmeninė prekyba: 0,541 (n=568); Finansai ir nekilnojamas turtas: 0,726 (n=3086); Gamyba: 0,831 (n=8155); Kasyba ir energetika: 0,716 (n=835); Mažmeninė prekyba: 0,848 (n=1160); Paslaugos: 0,761 (n=3116); Transportas, ryšiai, komunalinės: 0,842 (n=1499)

Klaidos (HGB, iliustracija – ne rekomendacijos): klaidingai teigiamų pavyzdžių 8, klaidingai neigiamų 8. FP: CIK 857737 2017, CIK 844143 2015, CIK 1365916 2017, WTI 2016, CIK 1504747 2015, CIK 1409269 2019, CHRD 2020, CIK 1211759 2017. FN: CIK 904979 2017, CIK 2034 2016, CIK 1385228 2015, CIK 1385544 2015, CIK 1040719 2016, CIK 2034 2017, CIK 1577095 2015, CIK 708819 2017.

**Atskirai pagal grupę (atrankos patikra): AUC / PR-AUC**

| Grupė | n | teig. | hgb | l1 | logit | runway_rule | size |
|---|---|---|---|---|---|---|---|
| be kainų | 6850 | 447 | 0,809 / 0,263 | 0,796 / 0,246 | 0,714 / 0,188 | 0,647 / 0,105 | 0,647 / 0,096 |

## severe36 – Sunkus nuostolis: ≤ 0,2× per 36 mėn.

Modelis: sunkus nuostolis · visata: su kainomis · požymių: 97 · pirminis baseline: `volatility` · stipriausias: `volatility` · verdiktas: **ĮRODYTAS (hgb; prieš volatility)**

| Metai | Mokymas | n mok. | teig. mok. | n test. | teig. test. | L1 C | L1 ne-nulinių |
|---|---|---|---|---|---|---|---|
| 2015 | 2012–2012 | 1051 | 27 | 1328 | 58 | 0.1 | 51 |
| 2016 | 2012–2013 | 2219 | 76 | 1415 | 63 | 0.1 | 83 |
| 2017 | 2012–2014 | 3477 | 117 | 1467 | 46 | 0.1 | 107 |
| 2018 | 2012–2015 | 4805 | 175 | 1660 | 34 | 0.03 | 72 |
| 2019 | 2012–2016 | 6220 | 238 | 1806 | 81 | 0.03 | 81 |
| 2020 | 2012–2017 | 7687 | 284 | 1986 | 182 | 0.03 | 86 |
| 2021 | 2012–2018 | 9347 | 318 | 2238 | 282 | 0.03 | 95 |

| Modelis / baseline | n | teig. | AUC | PR-AUC | bazinė dalis | top 10 % tikslumas | top 10 % atšaukimas | lift | TP/FP/FN/TN |
|---|---|---|---|---|---|---|---|---|---|
| logit | 11900 | 746 | 0,654 | 0,133 | 6,27 % | 19,6 % | 31,4 % | 3,131 | 234/958/512/10196 |
| l1 | 11900 | 746 | 0,822 | 0,256 | 6,27 % | 29,0 % | 46,4 % | 4,630 | 346/846/400/10308 |
| hgb | 11900 | 746 | 0,861 | 0,324 | 6,27 % | 29,4 % | 47,0 % | 4,697 | 351/841/395/10313 |
| size | 11900 | 746 | 0,759 | 0,158 | 6,27 % | 19,0 % | 30,4 % | 3,038 | 227/965/519/10189 |
| random | 11900 | 746 | 0,498 | 0,062 | 6,27 % | 5,9 % | 9,4 % | 0,937 | 70/1122/676/10032 |
| quality | 11900 | 746 | 0,174 | 0,036 | 6,27 % | 1,7 % | 2,7 % | 0,267 | 20/1173/726/9981 |
| momentum | 11900 | 746 | 0,422 | 0,096 | 6,27 % | 9,6 % | 15,3 % | 1,526 | 114/1078/632/10076 |
| volatility | 11900 | 746 | 0,818 | 0,235 | 6,27 % | 24,3 % | 38,9 % | 3,881 | 290/902/456/10252 |
| valuation | 11900 | 746 | 0,284 | 0,041 | 6,27 % | 2,4 % | 3,9 % | 0,388 | 29/1163/717/9991 |
| last_growth | 11900 | 746 | 0,550 | 0,114 | 6,27 % | 15,2 % | 24,3 % | 2,422 | 181/1011/565/10143 |
| current_fcf_margin | 11900 | 746 | 0,220 | 0,038 | 6,27 % | 2,0 % | 3,2 % | 0,321 | 24/1168/722/9986 |
| runway_rule | 11900 | 746 | 0,747 | 0,145 | 6,27 % | 17,9 % | 28,7 % | 2,864 | 214/978/532/10176 |

**Palyginimai (bootstrap metų viduje, 1000 kartų): AUC ir PR-AUC skirtumas [95 % PI], vienpusė p**

| Palyginimas | ΔAUC | p | ΔPR-AUC | Holm |
|---|---|---|---|---|
| hgb_vs_volatility | 0,044 [0,029; 0,057] | 0,000 | 0,088 [0,059; 0,120] | reikšminga |
| hgb_vs_random | 0,363 [0,339; 0,390] | 0,000 | 0,263 [0,233; 0,296] | – |
| l1_vs_volatility | 0,004 [-0,011; 0,018] | 0,295 | 0,020 [-0,006; 0,045] | nereikšminga |
| l1_vs_random | 0,324 [0,296; 0,350] | 0,000 | 0,195 [0,170; 0,224] | – |
| logit_vs_volatility | -0,164 [-0,186; -0,142] | 1,000 | -0,104 [-0,131; -0,083] | nereikšminga |
| logit_vs_random | 0,157 [0,125; 0,187] | 0,000 | 0,071 [0,057; 0,085] | – |

Kalibracija (logit, class_weight=balanced → sistemingai per didelės): Brier 0,141, BSS -1,394. Decilių prognozė → stebėta: 0,000→0,023; 0,000→0,034; 0,000→0,069; 0,001→0,066; 0,004→0,047; 0,015→0,025; 0,051→0,022; 0,167→0,033; 0,556→0,102; 0,971→0,207

Stipriausio baseline (`volatility`) AUC pagal dydžio kvintilius: 0: 0,722; 1: 0,724; 2: 0,740; 3: 0,801; 4: 0,928

**HGB pagal segmentus (AUC)**

Dydžio kvintiliai (0 – mažiausi): 0: 0,788 (n=1802, teig.=313); 1: 0,792 (n=2005, teig.=212); 2: 0,812 (n=2274, teig.=117); 3: 0,799 (n=2671, teig.=77); 4: 0,945 (n=3148, teig.=27)

Režimai: 2012–2016: 0,826 (n=2743); 2017–2019: 0,860 (n=4933); 2020–2021: 0,866 (n=4224)

Metai: 2015: 0,808; 2016: 0,842; 2017: 0,868; 2018: 0,887; 2019: 0,859; 2020: 0,859; 2021: 0,871

Sektoriai: Didmeninė prekyba: 0,773 (n=367); Finansai ir nekilnojamas turtas: 0,846 (n=2102); Gamyba: 0,871 (n=5479); Kasyba ir energetika: 0,466 (n=384); Mažmeninė prekyba: 0,921 (n=710); Paslaugos: 0,835 (n=1755); Transportas, ryšiai, komunalinės: 0,877 (n=889)

Klaidos (HGB, iliustracija – ne rekomendacijos): klaidingai teigiamų pavyzdžių 8, klaidingai neigiamų 8. FP: SENS 2016, FATE 2016, TLPH 2018, RNAC 2017, FTFT 2018, XENE 2017, BNGO 2018, VUZI 2016. FN: ACCH 2015, UNFI 2016, ACCH 2016, SNDA 2016, JAKK 2015, CLRO 2016, CMT 2016, BW 2015.

## r2x36 – Grąža ≥ 2× per 36 mėn.

Modelis: grąža 2× / 3 m. · visata: su kainomis · požymių: 97 · pirminis baseline: `size` · stipriausias: `valuation` · verdiktas: **NEĮRODYTAS (pirminis: size, stipriausias: valuation)**

| Metai | Mokymas | n mok. | teig. mok. | n test. | teig. test. | L1 C | L1 ne-nulinių |
|---|---|---|---|---|---|---|---|
| 2015 | 2012–2012 | 1051 | 222 | 1328 | 156 | 0.1 | 73 |
| 2016 | 2012–2013 | 2219 | 310 | 1415 | 248 | 0.1 | 100 |
| 2017 | 2012–2014 | 3477 | 481 | 1467 | 236 | 0.1 | 112 |
| 2018 | 2012–2015 | 4805 | 637 | 1660 | 552 | 0.3 | 137 |
| 2019 | 2012–2016 | 6220 | 885 | 1806 | 187 | 0.1 | 118 |
| 2020 | 2012–2017 | 7687 | 1121 | 1986 | 249 | 0.03 | 81 |
| 2021 | 2012–2018 | 9347 | 1673 | 2238 | 220 | 0.03 | 84 |

| Modelis / baseline | n | teig. | AUC | PR-AUC | bazinė dalis | top 10 % tikslumas | top 10 % atšaukimas | lift | TP/FP/FN/TN |
|---|---|---|---|---|---|---|---|---|---|
| logit | 11900 | 1848 | 0,531 | 0,159 | 15,53 % | 18,5 % | 12,7 % | 1,190 | 235/1037/1613/9015 |
| l1 | 11900 | 1848 | 0,527 | 0,158 | 15,53 % | 19,4 % | 12,5 % | 1,248 | 231/961/1617/9091 |
| hgb | 11900 | 1848 | 0,533 | 0,163 | 15,53 % | 17,4 % | 11,2 % | 1,118 | 207/985/1641/9067 |
| size | 11900 | 1848 | 0,540 | 0,169 | 15,53 % | 17,3 % | 11,2 % | 1,113 | 206/986/1642/9066 |
| random | 11900 | 1848 | 0,499 | 0,155 | 15,53 % | 15,2 % | 9,8 % | 0,978 | 181/1011/1667/9041 |
| quality | 11900 | 1848 | 0,495 | 0,154 | 15,53 % | 15,3 % | 9,8 % | 0,982 | 182/1011/1666/9041 |
| momentum | 11900 | 1848 | 0,450 | 0,142 | 15,53 % | 18,0 % | 11,6 % | 1,161 | 215/977/1633/9075 |
| volatility | 11900 | 1848 | 0,557 | 0,172 | 15,53 % | 18,2 % | 11,7 % | 1,172 | 217/975/1631/9077 |
| valuation | 11900 | 1848 | 0,564 | 0,204 | 15,53 % | 25,4 % | 16,4 % | 1,637 | 303/889/1545/9163 |
| last_growth | 11900 | 1848 | 0,533 | 0,163 | 15,53 % | 16,8 % | 10,8 % | 1,080 | 200/992/1648/9060 |
| current_fcf_margin | 11900 | 1848 | 0,476 | 0,140 | 15,53 % | 10,2 % | 6,6 % | 0,659 | 122/1070/1726/8982 |
| runway_rule | 11900 | 1848 | 0,492 | 0,152 | 15,53 % | 14,0 % | 9,0 % | 0,902 | 167/1025/1681/9027 |

**Palyginimai (bootstrap metų viduje, 1000 kartų): AUC ir PR-AUC skirtumas [95 % PI], vienpusė p**

| Palyginimas | ΔAUC | p | ΔPR-AUC | Holm |
|---|---|---|---|---|
| hgb_vs_size | -0,006 [-0,024; 0,012] | 0,756 | -0,006 [-0,016; 0,003] | nereikšminga |
| hgb_vs_valuation | -0,030 [-0,049; -0,012] | 0,999 | -0,042 [-0,055; -0,029] | nereikšminga |
| hgb_vs_random | 0,034 [0,015; 0,054] | 0,000 | 0,008 [-0,001; 0,017] | – |
| l1_vs_size | -0,012 [-0,029; 0,007] | 0,903 | -0,011 [-0,020; -0,002] | nereikšminga |
| l1_vs_valuation | -0,036 [-0,055; -0,018] | 1,000 | -0,046 [-0,059; -0,034] | nereikšminga |
| l1_vs_random | 0,029 [0,010; 0,048] | 0,001 | 0,004 [-0,005; 0,012] | – |
| logit_vs_size | -0,008 [-0,026; 0,011] | 0,797 | -0,010 [-0,019; -0,002] | nereikšminga |
| logit_vs_valuation | -0,032 [-0,051; -0,014] | 0,999 | -0,046 [-0,059; -0,033] | nereikšminga |
| logit_vs_random | 0,033 [0,014; 0,052] | 0,000 | 0,004 [-0,005; 0,012] | – |

Kalibracija (logit, class_weight=balanced → sistemingai per didelės): Brier 0,323, BSS -1,461. Decilių prognozė → stebėta: 0,039→0,117; 0,174→0,127; 0,277→0,135; 0,365→0,156; 0,446→0,161; 0,526→0,193; 0,612→0,170; 0,712→0,182; 0,840→0,185; 0,991→0,127

Stipriausio baseline (`valuation`) AUC pagal dydžio kvintilius: 0: 0,636; 1: 0,599; 2: 0,537; 3: 0,549; 4: 0,490

**HGB pagal segmentus (AUC)**

Dydžio kvintiliai (0 – mažiausi): 0: 0,544 (n=1802, teig.=309); 1: 0,525 (n=2005, teig.=341); 2: 0,515 (n=2274, teig.=399); 3: 0,505 (n=2671, teig.=371); 4: 0,555 (n=3148, teig.=428)

Režimai: 2012–2016: 0,571 (n=2743); 2017–2019: 0,568 (n=4933); 2020–2021: 0,475 (n=4224)

Metai: 2015: 0,596; 2016: 0,553; 2017: 0,590; 2018: 0,573; 2019: 0,580; 2020: 0,467; 2021: 0,498

Sektoriai: Didmeninė prekyba: 0,551 (n=367); Finansai ir nekilnojamas turtas: 0,532 (n=2102); Gamyba: 0,510 (n=5479); Kasyba ir energetika: 0,598 (n=384); Mažmeninė prekyba: 0,487 (n=710); Paslaugos: 0,459 (n=1755); Statyba: 0,576 (n=181); Transportas, ryšiai, komunalinės: 0,607 (n=889)

Klaidos (HGB, iliustracija – ne rekomendacijos): klaidingai teigiamų pavyzdžių 8, klaidingai neigiamų 8. FP: KYNB 2015, MCFT 2015, ERII 2015, ALRM 2019, LAB 2015, STIM 2018, TLPH 2015, STIM 2019. FN: KWR 2015, BRT 2016, CAT 2015, HAE 2015, HASI 2016, MPT 2016, AWR 2016, SUI 2016.

**Jautrumas: įmonės be kainų pagal scenarijų (ne faktai; tik finansiniai požymiai)**

| Scenarijus | n | pridėta be kainų | bazinė dalis | HGB AUC | dydžio AUC |
|---|---|---|---|---|---|
| konservatyvus | 15204 | 3304 | 12,15 % | 0,517 | 0,498 |
| optimistinis | 15204 | 3304 | 29,01 % | 0,519 | 0,574 |

## r5x60 – Grąža ≥ 5× per 60 mėn.

Modelis: grąža 5× / 5 m. · visata: su kainomis · požymių: 97 · pirminis baseline: `size` · stipriausias: `volatility` · verdiktas: **NEĮRODYTAS (pirminis: size, stipriausias: volatility)**

| Metai | Mokymas | n mok. | teig. mok. | n test. | teig. test. | L1 C | L1 ne-nulinių |
|---|---|---|---|---|---|---|---|
| 2017 | 2012–2012 | 1051 | 45 | 1467 | 31 | 0.1 | 80 |
| 2018 | 2012–2013 | 2219 | 58 | 1660 | 72 | 0.1 | 96 |
| 2019 | 2012–2014 | 3477 | 81 | 1801 | 51 | 0.1 | 116 |
| 2020 | 2012–2015 | 4805 | 167 | 1981 | 69 | 0.1 | 124 |

| Modelis / baseline | n | teig. | AUC | PR-AUC | bazinė dalis | top 10 % tikslumas | top 10 % atšaukimas | lift | TP/FP/FN/TN |
|---|---|---|---|---|---|---|---|---|---|
| logit | 6909 | 223 | 0,525 | 0,037 | 3,23 % | 3,8 % | 11,7 % | 1,162 | 26/667/197/6019 |
| l1 | 6909 | 223 | 0,554 | 0,040 | 3,23 % | 4,8 % | 14,8 % | 1,475 | 33/660/190/6026 |
| hgb | 6909 | 223 | 0,594 | 0,044 | 3,23 % | 5,2 % | 16,1 % | 1,609 | 36/657/187/6029 |
| size | 6909 | 223 | 0,625 | 0,051 | 3,23 % | 5,6 % | 17,5 % | 1,744 | 39/654/184/6032 |
| random | 6909 | 223 | 0,529 | 0,035 | 3,23 % | 3,3 % | 10,3 % | 1,028 | 23/670/200/6016 |
| quality | 6909 | 223 | 0,440 | 0,028 | 3,23 % | 2,5 % | 7,6 % | 0,760 | 17/676/206/6010 |
| momentum | 6909 | 223 | 0,424 | 0,030 | 3,23 % | 4,2 % | 13,0 % | 1,296 | 29/664/194/6022 |
| volatility | 6909 | 223 | 0,629 | 0,046 | 3,23 % | 5,6 % | 17,5 % | 1,744 | 39/654/184/6032 |
| valuation | 6909 | 223 | 0,624 | 0,080 | 3,23 % | 8,7 % | 26,9 % | 2,682 | 60/633/163/6053 |
| last_growth | 6909 | 223 | 0,488 | 0,033 | 3,23 % | 3,3 % | 10,3 % | 1,028 | 23/670/200/6016 |
| current_fcf_margin | 6909 | 223 | 0,441 | 0,028 | 3,23 % | 1,9 % | 5,8 % | 0,581 | 13/680/210/6006 |
| runway_rule | 6909 | 223 | 0,512 | 0,034 | 3,23 % | 3,8 % | 11,7 % | 1,162 | 26/667/197/6019 |

**Palyginimai (bootstrap metų viduje, 1000 kartų): AUC ir PR-AUC skirtumas [95 % PI], vienpusė p**

| Palyginimas | ΔAUC | p | ΔPR-AUC | Holm |
|---|---|---|---|---|
| hgb_vs_size | -0,030 [-0,084; 0,021] | 0,874 | -0,006 [-0,019; 0,005] | nereikšminga |
| hgb_vs_volatility | -0,035 [-0,074; 0,004] | 0,958 | -0,002 [-0,013; 0,008] | nereikšminga |
| hgb_vs_random | 0,066 [0,010; 0,122] | 0,013 | 0,009 [0,000; 0,019] | – |
| l1_vs_size | -0,070 [-0,117; -0,021] | 0,997 | -0,011 [-0,021; -0,002] | nereikšminga |
| l1_vs_volatility | -0,075 [-0,123; -0,026] | 1,000 | -0,006 [-0,017; 0,004] | nereikšminga |
| l1_vs_random | 0,026 [-0,026; 0,078] | 0,169 | 0,005 [-0,003; 0,014] | – |
| logit_vs_size | -0,100 [-0,154; -0,046] | 1,000 | -0,013 [-0,025; -0,002] | nereikšminga |
| logit_vs_volatility | -0,104 [-0,153; -0,057] | 1,000 | -0,009 [-0,020; 0,003] | nereikšminga |
| logit_vs_random | -0,003 [-0,051; 0,049] | 0,555 | 0,003 [-0,006; 0,013] | – |

Kalibracija (logit, class_weight=balanced → sistemingai per didelės): Brier 0,137, BSS -3,396. Decilių prognozė → stebėta: 0,000→0,029; 0,000→0,035; 0,002→0,032; 0,008→0,020; 0,022→0,032; 0,051→0,029; 0,114→0,041; 0,246→0,029; 0,532→0,039; 0,897→0,038

Stipriausio baseline (`volatility`) AUC pagal dydžio kvintilius: 0: 0,553; 1: 0,506; 2: 0,563; 3: 0,577; 4: 0,743

**HGB pagal segmentus (AUC)**

Dydžio kvintiliai (0 – mažiausi): 0: 0,584 (n=1026, teig.=59); 1: 0,467 (n=1179, teig.=54); 2: 0,537 (n=1325, teig.=51); 3: 0,576 (n=1539, teig.=24); 4: 0,712 (n=1840, teig.=35)

Režimai: 2017–2019: 0,613 (n=4928); 2020–2021: 0,540 (n=1981)

Metai: 2017: 0,691; 2018: 0,614; 2019: 0,596; 2020: 0,540

Sektoriai: Didmeninė prekyba: 0,744 (n=211); Finansai ir nekilnojamas turtas: 0,598 (n=1253); Gamyba: 0,591 (n=3146); Kasyba ir energetika: 0,586 (n=227); Mažmeninė prekyba: 0,514 (n=399); Paslaugos: 0,541 (n=1026); Statyba: 0,414 (n=103); Transportas, ryšiai, komunalinės: 0,623 (n=526)

Klaidos (HGB, iliustracija – ne rekomendacijos): klaidingai teigiamų pavyzdžių 8, klaidingai neigiamų 8. FP: ONT 2020, TXMD 2017, PDFS 2018, XGN 2020, TMDX 2019, VERX 2020, ACAD 2017, INCY 2020. FN: UFPT 2018, DECK 2019, NRP 2019, WSM 2019, MHO 2018, CDNS 2018, ELF 2019, MEDP 2018.

## r10x84 – Grąža ≥ 10× per 84 mėn.

Modelis: grąža 10× / 7 m. · visata: su kainomis · požymių: 97 · pirminis baseline: `size` · stipriausias: `None` · verdiktas: **nevertinta**

Būsena: nevertinta – nepakanka mokymo duomenų (žr. folds)

```
{}
```

## Holm korekcija (visa šeima)

| Hipotezė | p | slenkstis | reikšminga |
|---|---|---|---|
| biz25:hgb_vs_last_growth | 0,000 | 0.00152 | taip |
| biz25:l1_vs_last_growth | 0,000 | 0.00156 | taip |
| biz25:logit_vs_last_growth | 0,000 | 0.00161 | taip |
| quality_next:hgb_vs_current_fcf_margin | 0,000 | 0.00167 | taip |
| quality_next:hgb_vs_quality | 0,000 | 0.00172 | taip |
| quality_next:l1_vs_current_fcf_margin | 0,000 | 0.00179 | taip |
| quality_next:l1_vs_quality | 0,000 | 0.00185 | taip |
| quality_next:logit_vs_current_fcf_margin | 0,000 | 0.00192 | taip |
| quality_next:logit_vs_quality | 0,000 | 0.002 | taip |
| distress36:hgb_vs_runway_rule | 0,000 | 0.00208 | taip |
| distress36:l1_vs_runway_rule | 0,000 | 0.00217 | taip |
| distress36:logit_vs_runway_rule | 0,000 | 0.00227 | taip |
| bk36:hgb_vs_runway_rule | 0,000 | 0.00238 | taip |
| bk36:hgb_vs_size | 0,000 | 0.0025 | taip |
| bk36:l1_vs_runway_rule | 0,000 | 0.00263 | taip |
| bk36:l1_vs_size | 0,000 | 0.00278 | taip |
| bk36:logit_vs_runway_rule | 0,000 | 0.00294 | taip |
| severe36:hgb_vs_volatility | 0,000 | 0.00313 | taip |
| bk36:logit_vs_size | 0,078 | 0.00333 | ne |
| severe36:l1_vs_volatility | 0,295 | 0.00357 | ne |
| r2x36:hgb_vs_size | 0,756 | 0.00385 | ne |
| r2x36:logit_vs_size | 0,797 | 0.00417 | ne |
| r5x60:hgb_vs_size | 0,874 | 0.00455 | ne |
| r2x36:l1_vs_size | 0,903 | 0.005 | ne |
| r5x60:hgb_vs_volatility | 0,958 | 0.00556 | ne |
| r5x60:l1_vs_size | 0,997 | 0.00625 | ne |
| r2x36:hgb_vs_valuation | 0,999 | 0.00714 | ne |
| r2x36:logit_vs_valuation | 0,999 | 0.00833 | ne |
| severe36:logit_vs_volatility | 1,000 | 0.01 | ne |
| r2x36:l1_vs_valuation | 1,000 | 0.0125 | ne |
| r5x60:l1_vs_volatility | 1,000 | 0.01667 | ne |
| r5x60:logit_vs_size | 1,000 | 0.025 | ne |
| r5x60:logit_vs_volatility | 1,000 | 0.05 | ne |

Pastaba: bootstrap p su 1000 kartojimų negali būti < 0,001; hipotezių šeimoje 33, todėl griežčiausias Holm slenkstis ≈ 0,05 / n.
