# InvestAI V5 – tikslai (etiketės)

V5 tikslai (tyrimo etiketės, ne pažadėti rezultatai).

GRĄŽOS (tik įmonėms su patvirtinta kainų istorija – Yahoo, beveik vien išlikusios; EODHD dalinis rinkinys NENAUDOJAMAS):
  r2x36  – bendra grąža (su dividendais) po 36 mėn. ≥ 2×
  r5x60  – po 60 mėn. ≥ 5×
  r10x84 – po 84 mėn. ≥ 10×
  severe36 – po 36 mėn. ≤ 0,2× (prarasta ≥ 80 %)
  Būsenos: complete / incomplete_window / exit_in_window (SEC išbraukimas lange, kainos nėra) / price_gap.
  Etiketė tik „complete“; kitos – NaN ir skaičiuojamos aprėpties lentelėje (niekada tyliai nepraleidžiamos).
SEC IŠĖJIMAI (visa listinguota visata – su kainomis ir be; nepriklauso nuo kainų, todėl be išlikimo šališkumo):
  exit36_type – bankrupt / acquired / went_private / delisted_other / unknown / none
  bk36 – bankrotas per 36 mėn. (SEC 8-K 1.03 ir kt. V2 klasifikacija)
  distress36 – bankrotas ARBA išbraukimas be įsigijimo (delisted_other). delisted_other ≠ bankrotas (gali būti
               savanoriškas išregistravimas ar perėjimas į OTC) – todėl bk36 ir distress36 vertinami atskirai.
  Įsigijimai ir privatizavimai – atskiri indikatoriai, niekada nelaikomi žlugimu.
VERSLO (iš vėliau pateiktų ataskaitų – tik etiketės, niekada požymiai):
  biz25 – TTM pajamos po 4 ketv. ≥ 1,25 × dabartinės
  quality_next – po 4 ketv. TTM veiklos pelnas > 0 IR TTM laisvasis pinigų srautas > 0

## Horizontai ir embargo

| Tikslas | Horizontas (m.) | Embargo (m.) | Visata | Testo kohortos |
|---|---|---|---|---|
| biz25 | 2 | 2 | visos | 2014–2021 |
| quality_next | 2 | 2 | visos | 2014–2021 |
| distress36 | 3 | 3 | visos | 2015–2021 |
| bk36 | 3 | 3 | visos | 2015–2021 |
| severe36 | 3 | 3 | su kainomis | 2015–2021 |
| r2x36 | 3 | 3 | su kainomis | 2015–2021 |
| r5x60 | 5 | 5 | su kainomis | 2017–2020 |
| r10x84 | 7 | 7 | su kainomis | nėra (negalima) |

## Aprėptis pagal metus

Kiekvienai kohortai: tinkamos įmonės, grąžos etiketės būsenos (tik su kainomis) ir išėjimai.

| Metai | Tinkamų | Su kainomis | Be kainų | r2x36 complete | r2x36 exit_in_window | r2x36 price_gap | Dalis su etikete iš visų tinkamų | Be kainų: išėjo per 36 mėn. | Su kainomis: išėjo per 36 mėn. |
|---|---|---|---|---|---|---|---|---|---|
| 2012 | 2382 | 1051 | 1331 | 1051 | 0 | 0 | 44,1 % | 442 | 51 |
| 2013 | 2413 | 1168 | 1245 | 1168 | 0 | 0 | 48,4 % | 466 | 46 |
| 2014 | 2516 | 1258 | 1258 | 1258 | 0 | 0 | 50,0 % | 524 | 51 |
| 2015 | 2564 | 1328 | 1236 | 1328 | 0 | 0 | 51,8 % | 524 | 44 |
| 2016 | 2543 | 1416 | 1127 | 1416 | 0 | 0 | 55,7 % | 478 | 68 |
| 2017 | 2456 | 1467 | 989 | 1467 | 0 | 0 | 59,7 % | 428 | 63 |
| 2018 | 2655 | 1660 | 995 | 1660 | 0 | 0 | 62,5 % | 455 | 68 |
| 2019 | 2745 | 1806 | 939 | 1806 | 0 | 0 | 65,8 % | 465 | 56 |
| 2020 | 2817 | 1986 | 831 | 1986 | 0 | 0 | 70,5 % | 476 | 60 |
| 2021 | 2987 | 2246 | 741 | 2238 | 0 | 8 | 74,9 % | 479 | 63 |

## Ribos

- Grąžų tikslai (r2x36, r5x60, r10x84, severe36): įmonės, išbrauktos lange, neturi kainos – etiketė NaN su būsena `exit_in_window`. Jos niekada nelaikomos nei sėkme, nei nesėkme pagrindiniuose rezultatuose. Tai reiškia išlikimo šališkumą (ypač severe36 – bankrutavusios įmonės dažniausiai neįtrauktos).
- Įmonės su kainomis, kurios SEC duomenimis išbrauktos lange, dažniausiai toliau prekiaujamos OTC tuo pačiu (to paties CIK) tickeriu – jų grąža skaičiuojama iš tų kainų. Įsigytos ir bankrutavusios įmonės be tickerio į grąžų etiketes nepatenka.
- Jautrumas: r2x36 papildomai vertinamas su dviem scenarijais įmonėms be kainų (konservatyvus: visi išėjimai = 0; optimistinis: įsigijimai ir privatizavimai = 1). Scenarijai – NE faktai.
- r10x84: pilnų langų iki 2026-11 turi tik 2012–2019 kohortos; su 7 m. embargo testas neįmanomas. Etiketė saugoma, modelis netestuotas.
- delisted_other ≠ bankrotas; unknown išėjimo tipas → NaN (ne 0).
