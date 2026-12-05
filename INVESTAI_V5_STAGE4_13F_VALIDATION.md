# InvestAI V5 – 4.3 etapas: SEC 13F institucinių turėtojų skaičius (validacija)

Paleidimas: 2026-12-05T20:19:49.323731+00:00 → 2026-12-05T20:33:28.724693+00:00 · duomenų versija `v5s4-v4-d01cd16b41ff42ff-22206450` · būsena **ok**

> **Institucinių turėtojų skaičius NĖRA analitikų aprėptis** ir nėra įrodytas grąžos prognozuotojas. Tai eksperimentinis, aprašomasis „dėmesio“ proxy (sprendimas D3). Hidden Gems atrankoje nenaudojamas, kol nepatvirtintas nepriklausomai.

## Šaltinis ir apimtis

- SEC Form 13F duomenų rinkiniai: 54 ZIP (pateikimai nuo 2013-05 iki 2026-08-31); klaidų: 0. Kiekvieno failo SHA-256 – `out_v5/stage4/diag_13f.json`.
- Naudotų 13F-HR / 13F-HR/A pateikimų: 322 955; tipai: {'original': 307237, 'restatement': 10578, 'new_holdings': 5137, 'unknown': 3}.
- SEC užklausos: {'requests': 55, 'cache_hits': 0, 'retries': 0} (≤ 8 užklausos/s, deklaruotas User-Agent, pakartojimai su pauze, talpykla).

## PIT taisyklė

1. Datai t naudojamas ataskaitinis ketvirtis q*, kuriam q* + 45 d. ≤ t (ne mažiau 45 d. vėlavimas).
2. Tik pateikimai su FILING_DATE ≤ t (vėliau pateikti originalai ir pataisos – neįtraukiami, jų skaičius rodomas).
3. Valdytojui: bazė – vėliausias originalas (dublikatai); RESTATEMENT pataisa ≤ t pakeičia bazę; NEW HOLDINGS ≤ t prideda; nežinomo tipo pataisos – neįtraukiamos.
4. Turėtojas – valdytojas, kurio galutinėse pozicijose yra emitento CUSIP6 su > 0 akcijų (SH; be opcionų, obligacijų, privilegijuotųjų, warrantų).
5. Iki 2013-09-30 – duomenų nėra (None, ne 0).

PIT patikros: 45 d. pažeidimų – **0**; perskaičiavimas tik su ≤ t pateikimais: 2023-09-30 ✅, 2015-06-30 ✅, 2013-12-31 ✅, 2025-06-30 ✅.

## Datos (ketvirčių pabaigos)

| t | q* | valdytojų | pateikimų | vėluojantys (neįtraukti) | dublikatai | RESTATEMENT | NEW HOLDINGS | nežinomos pataisos |
|---|---|---|---|---|---|---|---|---|
| 2013-09-30 | 2013-06-30 | 3372 | 3386 | 180 | 2 | 160 | 14 | 0 |
| 2013-12-31 | 2013-09-30 | 3402 | 3424 | 169 | 1 | 120 | 22 | 0 |
| 2014-03-31 | 2013-12-31 | 3704 | 3733 | 217 | 3 | 142 | 29 | 0 |
| 2014-06-30 | 2014-03-31 | 3719 | 3738 | 226 | 0 | 109 | 19 | 0 |
| 2014-09-30 | 2014-06-30 | 3755 | 3784 | 216 | 1 | 125 | 29 | 0 |
| 2014-12-31 | 2014-09-30 | 3749 | 3775 | 212 | 0 | 99 | 26 | 0 |
| 2015-03-31 | 2014-12-31 | 4037 | 4071 | 301 | 0 | 129 | 34 | 0 |
| 2015-06-30 | 2015-03-31 | 4053 | 4071 | 262 | 0 | 122 | 18 | 0 |
| 2015-09-30 | 2015-06-30 | 4068 | 4099 | 254 | 0 | 114 | 31 | 0 |
| 2015-12-31 | 2015-09-30 | 4062 | 4083 | 210 | 0 | 93 | 21 | 0 |
| 2016-03-31 | 2015-12-31 | 4230 | 4245 | 261 | 1 | 93 | 15 | 1 |
| 2016-06-30 | 2016-03-31 | 4195 | 4212 | 254 | 0 | 100 | 17 | 0 |
| 2016-09-30 | 2016-06-30 | 4203 | 4226 | 242 | 0 | 95 | 23 | 0 |
| 2016-12-31 | 2016-09-30 | 4178 | 4202 | 222 | 1 | 83 | 24 | 0 |
| 2017-03-31 | 2016-12-31 | 4349 | 4377 | 289 | 0 | 101 | 28 | 0 |
| 2017-06-30 | 2017-03-31 | 4340 | 4360 | 262 | 0 | 92 | 20 | 0 |
| 2017-09-30 | 2017-06-30 | 4348 | 4364 | 244 | 1 | 104 | 16 | 0 |
| 2017-12-31 | 2017-09-30 | 4331 | 4358 | 230 | 0 | 87 | 27 | 0 |
| 2018-03-31 | 2017-12-31 | 4679 | 4704 | 331 | 0 | 121 | 25 | 0 |
| 2018-06-30 | 2018-03-31 | 4688 | 4709 | 288 | 1 | 111 | 21 | 0 |
| 2018-09-30 | 2018-06-30 | 4693 | 4714 | 270 | 0 | 107 | 21 | 0 |
| 2018-12-31 | 2018-09-30 | 4705 | 4729 | 245 | 2 | 93 | 24 | 0 |
| 2019-03-31 | 2018-12-31 | 5030 | 5053 | 319 | 3 | 111 | 23 | 0 |
| 2019-06-30 | 2019-03-31 | 5019 | 5049 | 308 | 0 | 112 | 30 | 0 |
| 2019-09-30 | 2019-06-30 | 4994 | 5026 | 286 | 0 | 86 | 32 | 0 |
| 2019-12-31 | 2019-09-30 | 4989 | 5005 | 258 | 0 | 81 | 16 | 0 |
| 2020-03-31 | 2019-12-31 | 5398 | 5418 | 325 | 0 | 101 | 20 | 0 |
| 2020-06-30 | 2020-03-31 | 5360 | 5384 | 311 | 0 | 94 | 24 | 0 |
| 2020-09-30 | 2020-06-30 | 5359 | 5385 | 309 | 1 | 99 | 26 | 0 |
| 2020-12-31 | 2020-09-30 | 5354 | 5373 | 289 | 0 | 95 | 19 | 1 |
| 2021-03-31 | 2020-12-31 | 5873 | 5902 | 397 | 2 | 123 | 29 | 1 |
| 2021-06-30 | 2021-03-31 | 5911 | 5940 | 392 | 3 | 87 | 29 | 0 |
| 2021-09-30 | 2021-06-30 | 5949 | 5976 | 372 | 0 | 131 | 27 | 0 |
| 2021-12-31 | 2021-09-30 | 5953 | 5971 | 340 | 0 | 132 | 18 | 0 |
| 2022-03-31 | 2021-12-31 | 6707 | 6734 | 501 | 1 | 105 | 27 | 0 |
| 2022-06-30 | 2022-03-31 | 6727 | 6757 | 460 | 1 | 143 | 30 | 0 |
| 2022-09-30 | 2022-06-30 | 6738 | 6760 | 397 | 2 | 107 | 22 | 0 |
| 2022-12-31 | 2022-09-30 | 6724 | 6733 | 380 | 1 | 141 | 9 | 0 |
| 2023-03-31 | 2022-12-31 | 6923 | 6935 | 501 | 5 | 218 | 12 | 0 |
| 2023-06-30 | 2023-03-31 | 6854 | 6873 | 466 | 0 | 113 | 19 | 0 |
| 2023-09-30 | 2023-06-30 | 6913 | 6939 | 412 | 1 | 97 | 26 | 0 |
| 2023-12-31 | 2023-09-30 | 6946 | 6967 | 380 | 0 | 88 | 21 | 0 |
| 2024-03-31 | 2023-12-31 | 7243 | 7270 | 498 | 0 | 174 | 27 | 0 |
| 2024-06-30 | 2024-03-31 | 7256 | 7271 | 440 | 0 | 96 | 15 | 0 |
| 2024-09-30 | 2024-06-30 | 7313 | 7335 | 366 | 0 | 93 | 22 | 0 |
| 2024-12-31 | 2024-09-30 | 7383 | 7394 | 295 | 0 | 85 | 11 | 0 |
| 2025-03-31 | 2024-12-31 | 8017 | 8040 | 387 | 0 | 115 | 23 | 0 |
| 2025-06-30 | 2025-03-31 | 8027 | 8045 | 321 | 1 | 109 | 18 | 0 |
| 2025-09-30 | 2025-06-30 | 8083 | 8100 | 265 | 0 | 108 | 17 | 0 |
| 2025-12-31 | 2025-09-30 | 8084 | 8113 | 222 | 2 | 82 | 29 | 0 |
| 2026-03-31 | 2025-12-31 | 8719 | 8739 | 277 | 0 | 125 | 20 | 0 |
| 2026-06-30 | 2026-03-31 | 8794 | 8824 | 133 | 0 | 121 | 30 | 0 |

## CUSIP6 ↔ CIK susiejimas

Nemokamo oficialaus CUSIP–CIK susiejimo nėra. Susiejama pagal emitento pavadinimą 13F duomenyse ir SEC pavadinimus (dabartinį ir buvusius): tikslus normalizuotas atitikmuo, kitaip – „branduolys“ be teisinių priesagų; tik vienareikšmiai (vienas CIK). Dviprasmiški – nesusiejami (trūksta, ne klaidingas CIK). Be to, atitinkantis pavadinimas turi sudaryti ≥ 50 % to CUSIP6 įrašų – kitaip („minority“) tai greičiausiai valdytojo klaida svetimame CUSIP ir nesusiejama.

- CUSIP6 su ≥ 2 pavadinimo pasikartojimais: 40836; būsenos: {'minority': 5266, 'none': 28461, 'core': 619, 'ambiguous': 172, 'exact': 6318}.
- Susietų įmonių: 4133; su keliais CUSIP6: 1509 (imama didžiausia turėtojų reikšmė – be dvigubo skaičiavimo).

Patikros pavyzdžiai (tikėtini CUSIP6 – iš viešų šaltinių, pipeline'e nepatvirtinti):

| Tickeris | CIK | Susieti CUSIP6 | Tikėtinas | 13F pavadinimai |
|---|---|---|---|---|
| AAPL | 320193 | 003783, 037833, 03785D, 137833, 378331, 378339, 408015, 551007, 633816 | 037833 (exact, susietas) | APPLE INC (249959); APPLE INC COM (14155); APPLE INC. (7284) |
| MSFT | 789019 | 059418, 059491, 408713, 584918, 594910, 594918, 595000, 949181, US5949 | 594918 (exact, susietas) | MICROSOFT CORP (252064); MICROSOFT CORP COM (15510); MICROSOFT (10596) |
| JPM | 19617 | 012271, 16161A, 46615H, 46625H, 46627B, 46634E, 46634X, 466625, 48125V, 48125X, 48127H, 551237, 616880 | 46625H (exact, susietas) | JPMORGAN CHASE & CO (148159); JPMORGAN CHASE & CO. (34844); JP MORGAN CHASE & CO (11042) |
| MO | 764180 | 00209S, 002209, 02208S, 022095, 02209S, 220591, 220951, 220961, 2209S1, 718154 | 02209S (exact, susietas) | ALTRIA GROUP INC (113423); ALTRIA GROUP INC COM (9135); ALTRIA GROUP (3491) |
| PLUG | 1093691 | 27919P, 72919P | 72919P (exact, susietas) | PLUG POWER INC (19632); PLUG PWR INC (1231); PLUG POWER INC COM NEW (1076) |
| AXON | 1069183 | 04564C, 05464C, 087651, 87651B | 05464C (exact, susietas) | AXON ENTERPRISE INC (28890); AXON ENTERPRISE INC COM (1805); AXON ENTERPRISE (481) |

## Aprėptis V5 visatoje (2013–2021 metų pabaigos)

- Būsenos (eilutės): {'ok': 19282, 'unmapped': 4313, 'suspicious_ownership_gt_150pct': 96}.
- Pagal kainų buvimą: {'0': {'ok': 7643, 'unmapped': 1653, 'suspicious_ownership_gt_150pct': 61}, '1': {'ok': 11639, 'unmapped': 2660, 'suspicious_ownership_gt_150pct': 35}}.
- 0 turėtojų (susieta, niekas neturi): 1314; trūksta: 4313.
- Institucinė dalis (akcijos / apyvartinės akcijos) kvantiliai: {'0.1': 0.0324, '0.5': 0.7356, '0.9': 0.987, '0.99': 1.2497}; > 150 % (įtartinas susiejimas): 96.
- Turėtojų skaičius pagal grupę (eilučių su reikšme, mediana, dalis su 0): be kainų [7704, 110.0, 0.0539]; su kainomis [11674, 162.0, 0.0565].

Tik įmonės su kainomis (dydis = PIT rinkos kapitalizacija; 0 – mažiausios):

| Dydžio kvintilis | eilučių su reikšme | turėtojų mediana | dalis su 0 |
|---|---|---|---|
| 0 | 1689 | 29.0 | 6,2 % |
| 1 | 1870 | 87.0 | 4,8 % |
| 2 | 2134 | 145.0 | 6,3 % |
| 3 | 2583 | 227.0 | 5,6 % |
| 4 | 3398 | 515.0 | 5,5 % |

Įmonės be kainų (dydis = public float, ne kapitalizacija; tik orientacinis):

| Dydžio kvintilis | eilučių su reikšme | turėtojų mediana | dalis su 0 |
|---|---|---|---|
| 0 | 2187 | 41.0 | 6,8 % |
| 1 | 1970 | 99.0 | 4,1 % |
| 2 | 1596 | 156.0 | 4,5 % |
| 3 | 1215 | 234.0 | 5,7 % |
| 4 | 736 | 444.0 | 6,0 % |

| Metai | Būsenos |
|---|---|
| 2012 | {'before_13f_data': 2377} |
| 2013 | {'ok': 1943, 'unmapped': 445, 'suspicious_ownership_gt_150pct': 25} |
| 2014 | {'ok': 2027, 'unmapped': 463, 'suspicious_ownership_gt_150pct': 26} |
| 2015 | {'ok': 2081, 'unmapped': 471, 'suspicious_ownership_gt_150pct': 12} |
| 2016 | {'ok': 2062, 'unmapped': 471, 'suspicious_ownership_gt_150pct': 9} |
| 2017 | {'ok': 1992, 'unmapped': 456, 'suspicious_ownership_gt_150pct': 8} |
| 2018 | {'ok': 2143, 'unmapped': 506, 'suspicious_ownership_gt_150pct': 4} |
| 2019 | {'ok': 2233, 'unmapped': 508, 'suspicious_ownership_gt_150pct': 3} |
| 2020 | {'ok': 2310, 'unmapped': 501, 'suspicious_ownership_gt_150pct': 5} |
| 2021 | {'ok': 2491, 'unmapped': 492, 'suspicious_ownership_gt_150pct': 4} |

## Susiejimo patikrinimo istorija (šis etapas)

1. Pirmasis variantas (pavadinimų aibės, tik vienareikšmiai): tikri didelių įmonių CUSIP6 (pvz., Apple 037833) tapdavo „dviprasmiški“, nes tarp tūkstančių įrašų pasitaikydavo kitos įmonės pavadinimas; įmonė buvo susiejama tik su klaidingais (įvedimo klaidų) CUSIP6 – didžiausių įmonių turėtojų mediana buvo neįtikėtinai maža (7). Rezultatas atmestas.
2. Antrasis (≥ 50 % dominavimas, bet bet koks kitos įmonės pavadinimas – dviprasmybė): tikri CUSIP6 vis dar atmetami; turėtojų mediana daugelyje dydžio grupių – 0. Atmestas.
3. Galutinis: kiekvienam CIK sumuojami jį atitinkančių pavadinimų pasikartojimai; susiejama, jei vienas CIK turi ≥ 50 % CUSIP6 įrašų. Visų 6 patikros įmonių tikėtini CUSIP6 susieti teisingai; turėtojų mediana auga su dydžiu (žr. lentelę). Įvedimo klaidų CUSIP6, kuriuose vyrauja tos pačios įmonės pavadinimas, taip pat susiejami – dėl didžiausios reikšmės taisyklės jie rezultato nedidina.

## Žinomi apribojimai

- Susiejimas pagal pavadinimą: dalis emitentų nesusieta arba dviprasmiški; galimos retos klaidos (tikrinama institucinės dalies tikėtinumu).
- Keli CUSIP6 vienai įmonei: turėtojų skaičius – didžiausias, ne sąjunga (galimas nedidelis neįvertinimas).
- 13F apima tik valdytojus, turinčius ≥ 100 mln. $ 13F vertybinių popierių; mažų įmonių turėtojai gali būti nepilni.
- Duomenys „kaip pateikta“ (SEC įspėjimas): galimi pasikartojimai ir neatitikimai.
- Pateikimai po paskutinio rinkinio pabaigos (vėluojantys) – nežinomi naujausioms datoms.
- Rodiklis nevaliduotas kaip grąžos prognozuotojas – tik aprašomasis.

