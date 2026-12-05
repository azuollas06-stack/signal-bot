# InvestAI V5 – 4.4 etapas: Financial Survival išlikimo ir atrankos šališkumo auditas

Duomenys: `out_v5/stage44/results.json` (paleidimas 47577517385). Pirmojo paleidimo (47570537667) rezultatai – `results_run1_47570537667.json`. Survival skaičiai abiejuose paleidimuose sutampa.

> Modelis prognozuoja **36 mėn. žlugimo etiketę (S2)**, ne akcijų grąžą. Bendras AUC 0,694 **nėra patikimas bendro bankroto ar žlugimo prognozavimo įrodymas** – žr. 2 ir 4 skyrius. Nauji modeliai nekurti. Walk-forward vertinimas: testo metai 2015–2021, 3 m. embargo, ta pati V4 požymių specifikacija. Jokių reitingų ar signalų.

## 1. Eilučių suderinimas (1.1)

| Eilutės | Skaičius |
|---|---|
| Įmonių-metų (2012–2021), dublikatų (cik, metai) – 0 | 26 068 (5 017 įmonių) |
| – su kainomis | 15 385 |
| – be kainų | 10 683 |
| S2 etiketė yra | 26 059 |
| S2 etiketės nėra | 9 (visos be kainų) |
| Walk-forward testo eilutės (2015–2021, su etikete) | 18 757 (be kainų 6 849, su kainomis 11 908) |
| Tik mokymui (2012–2014) | 7 302 |
| V4 specifikacijos testas (2017–2021) | 13 653 |

**Visos 9 eilutės be etiketės:** išėjimo tipas „unknown“ (`sec36_status = unknown_exit_type`). Listingo pabaiga nustatyta apytiksliai (be išbraukimo dokumento), įrodymų apie priežastį nėra, todėl etiketė nepriskirta – nei 0, nei 1.
- Įmonės: SunGame (3 eilutės), ProText Mobility, U.S. Rare Earths, Principal Solar, Toga, Innovation Pharmaceuticals, Kandi Technologies (2021 m., tikėtina – persikėlimas į naują CIK).
- Jos neįtraukiamos į jokį vertinimą ir dukart neskaičiuojamos.

## 2. Kas yra „su kainomis“: išlikusios šiandien (1.4, svarbiausia išvada)

| Kintamasis (ne modelio požymis) | AUC kainų buvimui |
|---|---|
| Įmonė šiandien listinguota (SEC submissions) | **0,982** |
| Bet koks išėjimas per 36 mėn. | 0,297 (atvirkštinis ryšys) |

- Iš šiandien listinguotų eilučių kainas turi 98,5 %; iš nebelistinguotų – 2 %.
- **Kainų buvimas praktiškai reiškia „įmonė vis dar listinguota šiandien“.** Yahoo turi kainas beveik tik išlikusioms įmonėms.
- Taigi „be kainų“ grupė – daugiausia įmonės, kurios vėliau išnyko.
- Kainų buvimą lemia ateities informacija (išlikimas iki šiandien), o ne įmonės savybės datai t.

Ką žino modelio požymiai:

| Požymis | Vieno kintamojo AUC kainų buvimui |
|---|---|
| Dydis (log; su kainomis – kapitalizacija, be kainų – public float) | 0,669 |
| ROA | 0,606 |
| Istorijos ilgis (metai nuo pirmo pateikimo) | 0,606 |
| Palūkanų padengimas | 0,599 |
| Pradžia „inferred“ | 0,538 |
| Požymių kiekis (aprėptis) | 0,519 |
| Ketvirtinių ataskaitų skaičius per 400 d. | 0,467 |

Visų trūkumo indikatorių AUC – 0,46–0,53.

- Visų 24 požymių HGB zondas (mokymas ≤ 2016, testas 2017–2021): AUC **0,707**.
- Dydžio matai abiejose grupėse skirtingi: rinkos kapitalizacija ir public float. Vien dėl to dydis dalinai „žino“ grupę.

Sektorių kainų dalys: kasyba ir energetika 41 %, paslaugos 51 %, statyba 67 %, gamyba 63 %.

## 3. S2 etiketės semantika (1.2)

Originali S2 = bankrotas ∪ `delisted_other` per 36 mėn. – **nekeista**. Nauja aprašomoji klasifikacija `exit_detail_v2` (`v5/exit_semantics.py`) nustatoma iš SEC formų ir 8-K punktų. Pirmumo tvarka:
1. bankrotas (8-K 1.03);
2. privatizavimas (SC 13E3);
3. įsigijimas;
4. biržos pakeitimas (8-A12B ±90 d.);
5. išbraukimas dėl sunkumų (8-K 3.01 iki išbraukimo);
6. savanoriškas (emitento Form 25);
7. biržos išbraukimas be priežasties (25-NSE);
8. nežinoma.

S2 = 1 eilutės:

| Kategorija | Be kainų | Su kainomis | Iš viso |
|---|---|---|---|
| Bankrotas | 601 | 8 | 609 |
| Išbraukimas dėl sunkumų (8-K 3.01) | 293 | 58 | 351 |
| Biržos išbraukimas be nurodytos priežasties | 50 | 243 | 293 |
| Biržos pakeitimas (8-A12B ±90 d.) | 40 | 191 | 231 |
| Savanoriškas (Form 25) | 6 | 5 | 11 |
| Nežinoma | 23 | 6 | 29 |
| **Iš viso** | **1 013** | **511** | **1 524** |

Įmonės būklė šiandien:
- Iš 511 S2 teigiamų eilučių su kainomis **485 (95 %) – įmonė šiandien listinguota**; 466 – vėliau vėl registruota biržoje (8-A12B).
- Iš 1 013 be kainų – tik 40 listinguotos šiandien.

S2 teigiamos su kainomis pagal kapitalizacijos kvintilį:
- Didžiausių įmonių kvintilyje (Q4) 298 iš 303 – biržos išbraukimai be priežasties arba biržos pakeitimai. Tikėtina, kad tai biržos keitimai (pvz., NYSE ↔ Nasdaq) arba kitos vertybinių popierių klasės (privilegijuotųjų akcijų, obligacijų, warrantų) išbraukimai, kai paprastosios akcijos lieka listinguotos.
- Mažiausių kvintilyje (Q0) daugiausia tikri išbraukimai dėl sunkumų (39 iš 67).

**Išvados:**
- **S2 įmonėms su kainomis daugiausia nėra finansinis žlugimas.**
- Ar „biržos išbraukimas be priežasties“ yra vertybinių popierių klasės išbraukimas, iš SEC submissions nustatyti negalima – lieka „exchange_removal“ (nežinoma priežastis), nespėjama.
- Nustatyta V2 universumo logikos problema: biržos pakeitimas, kai 8-A12B pateikiama prieš senosios biržos Form 25, uždaro listingo intervalą kaip „delisted_other“. **V2 logika nekeista** (užšaldyta); problema dokumentuota.

**Naujas aprašomasis tikslas `distress36_v2_desc`** (versijuotas; S2 nekeičiamas):
- 1 = bankrotas arba 8-K 3.01 prieš išbraukimą;
- 0 = S2 = 0;
- kitos S2 = 1 eilutės nepriskiriamos (564).
- Teigiamų 960: be kainų 894, su kainomis 66.

## 4. Pogrupių metrikos (1.3)

Sprendimo taisyklė tikslumui, atgaminimui ir F1: kasmet pažymima viršutinė 10 % balų dalis (ta pati kaip 2–4 etapuose). Kalibracija nevertinta – balai nėra tikimybės. Imties žyma:
- „per maža“ – < 10 teigiamų arba neigiamų;
- „ribota“ – < 30 teigiamų;
- PI (bootstrap, 500 kartų) – tik kai ≥ 20 teigiamų ir ≥ 20 neigiamų.

### 4.1 Žlugimas (S2 = distress36), HGB, pagal kainų buvimą

| Grupė | n | Teig. | Dažnis | AUC [95 % PI] | PR-AUC | Tikslumas | Atgaminimas | F1 | TP/FP/FN/TN | Imtis |
|---|---|---|---|---|---|---|---|---|---|---|
| Visi | 18 757 | 1 114 | 5,9 % | 0,694 [0,675; 0,711] | 0,139 | 19,0 % | 32,0 % | 0,238 | 357/1523/757/16120 | pakankama |
| Be kainų | 6 849 | 737 | 10,8 % | 0,732 [0,713; 0,749] | 0,249 | 31,6 % | 29,4 % | 0,305 | 217/470/520/5642 | pakankama |
| Su kainomis | 11 908 | 377 | 3,2 % | 0,612 [0,581; 0,642] | 0,049 | 7,5 % | 23,9 % | 0,115 | 90/1103/287/10428 | pakankama |

Baseline'ai (visi / be kainų / su kainomis):

| Baseline | Visi | Be kainų | Su kainomis |
|---|---|---|---|
| Pinigų rezervo taisyklė | 0,593 | 0,627 | 0,489 |
| Dydis | 0,559 | 0,650 | **0,267** |
| L1 | 0,696 | 0,709 | 0,623 |

Dydžio AUC 0,267 įmonėms su kainomis: didžiausios įmonės turi daugiausia „S2“ – tai biržų keitimų artefaktas (3 skyrius).

Atsitiktinis baseline'as su fiksuota sėkla: 0,468. 20 kitų sėklų: vidurkis 0,501, intervalas 0,488–0,515. Fiksuotos sėklos reikšmė yra už 20 sėklų intervalo. Priežastis neištirta – **neaišku**. Palyginimams naudotina 0,50.

### 4.2 Pagal metus (HGB, S2)

| Metai | n | Teig. | AUC [95 % PI] | PR-AUC | F1 |
|---|---|---|---|---|---|
| 2015 | 2 562 | 149 | 0,726 [0,682; 0,769] | 0,177 | 0,256 |
| 2016 | 2 542 | 158 | 0,688 [0,647; 0,730] | 0,154 | 0,218 |
| 2017 | 2 456 | 155 | 0,715 [0,676; 0,754] | 0,135 | 0,195 |
| 2018 | 2 653 | 162 | 0,758 [0,719; 0,795] | 0,179 | 0,266 |
| 2019 | 2 743 | 155 | 0,790 [0,752; 0,831] | 0,221 | 0,316 |
| 2020 | 2 816 | 142 | 0,724 [0,683; 0,761] | 0,122 | 0,184 |
| 2021 | 2 985 | 193 | 0,705 [0,665; 0,742] | 0,154 | 0,232 |

### 4.3 Pagal dydį (kvintiliai kiekvienais metais atskirai kiekvienoje grupėje)

| Grupė | n | Teig. | Dažnis | AUC [95 % PI] | Imtis |
|---|---|---|---|---|---|
| Su kainomis Q0 (mažiausios) | 2 385 | 50 | 2,1 % | 0,597 [0,528; 0,667] | pakankama |
| Su kainomis Q1 | 2 380 | 33 | 1,4 % | 0,430 [0,330; 0,533] | pakankama |
| Su kainomis Q2 | 2 381 | 24 | 1,0 % | 0,567 [0,441; 0,703] | ribota |
| Su kainomis Q3 | 2 380 | 32 | 1,3 % | 0,648 [0,548; 0,734] | pakankama |
| Su kainomis Q4 (didžiausios) | 2 382 | 238 | 10,0 % | 0,629 [0,586; 0,666] | pakankama |
| Be kainų Q0 (public float) | 1 371 | 252 | 18,4 % | 0,685 [0,650; 0,721] | pakankama |
| Be kainų Q1 | 1 367 | 194 | 14,2 % | 0,736 [0,694; 0,772] | pakankama |
| Be kainų Q2 | 1 370 | 131 | 9,6 % | 0,726 [0,682; 0,769] | pakankama |
| Be kainų Q3 | 1 369 | 89 | 6,5 % | 0,734 [0,681; 0,784] | pakankama |
| Be kainų Q4 | 1 372 | 71 | 5,2 % | 0,739 [0,674; 0,797] | pakankama |

### 4.4 Pagal sektorių (HGB, S2)

| Sektorius | n | Teig. | AUC [95 % PI] | Imtis |
|---|---|---|---|---|
| Gamyba | 8 155 | 405 | 0,701 [0,670; 0,727] | pakankama |
| Paslaugos | 3 116 | 119 | 0,745 [0,696; 0,792] | pakankama |
| Finansai ir NT | 3 086 | 215 | 0,609 [0,571; 0,648] | pakankama |
| Transportas, ryšiai, komunalinės | 1 498 | 125 | 0,595 [0,544; 0,652] | pakankama |
| Mažmeninė prekyba | 1 160 | 83 | 0,762 [0,698; 0,819] | pakankama |
| Kasyba ir energetika | 835 | 134 | 0,627 [0,580; 0,676] | pakankama |
| Didmeninė prekyba | 568 | 18 | 0,696 (be PI) | ribota |
| Statyba, žemės ūkis, SPAC, nežinoma | ≤ 261 | ≤ 6 | – | per maža |

### 4.5 Pagal etiketės kategoriją (kiekviena kategorija prieš visus S2 = 0; HGB balai)

| Kategorija | Visi: teig. / AUC [PI] | Be kainų: teig. / AUC [PI] | Su kainomis: teig. / AUC [PI] |
|---|---|---|---|
| Bankrotas | 452 / 0,774 [0,753; 0,797] | 447 / 0,769 [0,747; 0,790] | **5 / 0,739 – per maža imtis** |
| Išbraukimas dėl sunkumų (8-K 3.01) | 254 / 0,658 [0,625; 0,694] | 210 / 0,683 [0,649; 0,716] | 44 / 0,521 [0,428; 0,617] |
| Biržos išbraukimas be priežasties | 202 / 0,639 [0,602; 0,674] | 33 / 0,719 [0,610; 0,810] | 169 / 0,624 [0,579; 0,665] |
| Biržos pakeitimas | 178 / 0,618 [0,568; 0,663] | 24 / 0,578 [0,445; 0,711] (ribota) | 154 / 0,624 [0,572; 0,673] |
| Nežinoma | 24 / 0,607 (ribota) | 19 (ribota) | 5 (per maža) |
| Savanoriškas | 4 (per maža) | 4 (per maža) | 0 |

`distress36_v2_desc` su esamais HGB balais (be permokymo):

| Grupė | Teig. | AUC [95 % PI] |
|---|---|---|
| Visi | 706 | 0,733 [0,713; 0,752] |
| Be kainų | 657 | 0,742 [0,719; 0,761] |
| Su kainomis | 49 | **0,543 [0,447; 0,630]** |

### 4.6 Bankrotas (S1 = bk36), HGB

| Grupė | Teig. | AUC [95 % PI] |
|---|---|---|
| Visi | 452 | 0,804 [0,781; 0,825] |
| Be kainų | 447 | 0,790 [0,770; 0,811] |
| **Su kainomis** | **5** | **0,805 – per maža imtis, išvados negalimos** |

Dydžio baseline'as bankrotui: 0,731.

**Įmonių su kainomis bankrotų imtis (5 teigiamos teste, 8 visoje visatoje) per maža jokiai patikimai išvadai.**

## 5. Požymių ablacija (1.4)

Ta pati walk-forward schema, HGB, S2. Požymių rinkiniai nustatyti pagal trūkumą visoje visatoje, ne pagal testo rezultatus.

| Rinkinys | Požymių | AUC visi [PI] | Su kainomis [PI] | Be kainų [PI] | Kainų zondo AUC |
|---|---|---|---|---|---|
| 1. Visi (V4 specifikacija) | 24 | 0,694 [0,675; 0,711] | 0,612 [0,581; 0,643] | 0,732 [0,713; 0,749] | 0,707 |
| 2. Prieinami abiejose grupėse (< 10 % trūksta) | 8 | 0,648 [0,629; 0,665] | 0,577 [0,546; 0,607] | 0,677 [0,655; 0,695] | 0,648 |
| 3. Be didelių trūkumo skirtumų (< 5 p. p.) | 19 | 0,699 [0,681; 0,715] | 0,622 [0,593; 0,651] | 0,731 [0,713; 0,749] | 0,680 |
| 4. Tik dydis | – | 0,559 [0,539; 0,579] | 0,267 [0,236; 0,296] | 0,650 [0,629; 0,671] | – |
| 5. Pinigų rezervo taisyklė | – | 0,593 [0,576; 0,607] | 0,489 [0,470; 0,510] | 0,627 [0,606; 0,649] | – |
| 6. Atsitiktinis (20 sėklų) | – | 0,501 (0,488–0,515) | – | – | – |
| 7. Visi požymiai, mokymas ir testas tik su kainomis | 24 | – | 0,684 [0,653; 0,713] | – | – |

**Interpretacija:**
- Trūkumo skirtumų pašalinimas (3) rezultato nekeičia, o zondo AUC sumažėja nedaug (0,707 → 0,680). Atrankos signalą neša ne trūkumai, o pačios reikšmės (dydis, pelningumas, istorijos ilgis).
- Su 8 visada prieinamais požymiais (2) zondas krenta iki 0,648, bet krenta ir žlugimo AUC.
- 7 variantas pagerina AUC įmonėms su kainomis (0,684), tačiau ten S2 daugiausia yra biržų keitimai. Tai **nėra** žlugimo prognozavimo įrodymas.

## 6. Išvadų klasifikacija (1.5)

| Teiginys | Klasė | Pagrindas |
|---|---|---|
| Kainų buvimas ≈ išlikimas iki šiandien (atranka pagal ateitį) | **Patikima (Robust)** | AUC 0,982; 98,5 % / 2 % |
| S2 įmonėms su kainomis daugiausia ne finansinis žlugimas | **Patikima** | 95 % – listinguotos šiandien; 434 iš 511 – biržų keitimai ar išbraukimai be priežasties |
| Modelis rikiuoja žlugimą (bankrotas ar 8-K 3.01) įmonėse, kurios vėliau išnyko | **Tikėtina (Suggestive)** | AUC 0,742 [0,719; 0,761]; tačiau visa grupė išrinkta pagal ateities išnykimą, todėl negalima apibendrinti realiai prospektyviai visatai |
| Modelis rikiuoja bankrotą (be kainų) | **Tikėtina** | AUC 0,790; ta pati atrankos išlyga; dydžio baseline'as 0,731 |
| Modelis prognozuoja žlugimą išlikusiose (su kainomis) įmonėse | **Nepasitvirtino (Failed)** | `distress36_v2_desc` AUC 0,543 [0,447; 0,630] (49 teig.); išbraukimai dėl 8-K 3.01 – 0,521 |
| Modelis prognozuoja bankrotą išlikusiose įmonėse | **Neaišku (Inconclusive)** | 5 teigiamos – per maža imtis |
| Bendras AUC 0,694 – bendro žlugimo prognozavimo įrodymas | **Nepasitvirtino** | Mišinys iš dviejų pagal ateitį atrinktų grupių su skirtinga etikečių prasme |
| Modelis prognozuoja išbraukimą iš biržos (bet kokį) | **Neaišku** | Išbraukimai be priežasties ir biržos pakeitimai: AUC 0,62–0,64, bet tai ne finansinė būklė |
| Modelis prognozuoja akcijų grąžą | **Nevertinta / netaikoma** | Grąžos tikslai šiame vertinime nenaudoti; žlugimo AUC negali būti grąžos įrodymas |

## 7. Ką saugu naudoti

- **Nenaudoti** bendro Financial Survival AUC kaip modelio kokybės rodiklio.
- **Nenaudoti** S2 įmonėms su kainomis kaip žlugimo etiketės.
- Įmonėms be kainų žlugimo ir bankroto etiketės yra prasmingos, bet visa grupė yra atrinkta pagal ateitį.
- Patikimam vertinimui reikia kainų šaltinio be išlikimo šališkumo. Tai licencijavimo klausimas (D1) – 4.4 etape nespręstas.
- Galima tobulinti nemokamai (kitas etapas, reikia patvirtinimo): S2 versija be biržų keitimų ir be išbraukimų be priežasties. V2 listingo logikoje 8-A12B prieš Form 25 turėtų būti laikoma tęstiniu listingu.
