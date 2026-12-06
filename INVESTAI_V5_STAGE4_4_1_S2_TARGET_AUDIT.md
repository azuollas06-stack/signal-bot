# InvestAI V5 – 4.4.1 etapas: švaresnis aprašomasis žlugimo tikslas `distress36_clean_v1`

Paleidimas 47636195450.

| Failas | Turinys |
|---|---|
| `out_v5/stage441/results.json` | Rezultatai |
| `out_v5/stage441/target_provenance.csv.gz` | Kiekvienos eilutės etiketė ir kilmė |

Pirmasis paleidimas (47634630054) turėjo klaidą: pandas tuščias listingo pabaigas pavertė NaN, ir jos buvo laikomos „išėjimu“, todėl neigiamų klasių nebuvo. Paleidimas pažymėtas kaip klaidingas ir išsaugotas `out_v5/stage441/run1_47634630054_defective/`. Pataisa padengta regresiniu testu.

> **Aprašomasis tikslas, reitingams išjungtas.** Originali S2 (`distress36`) nekeista (apsauga: S2 stulpelio maiša prieš ir po sutampa). Tai ne grąžos tikslas.

## 1. Apibrėžimas (versija `distress36_clean_v1`, išėjimų klasifikacija `exit_detail_v2`)

| Klasė | Taisyklė |
|---|---|
| **1** | Per 36 mėn. listingas baigėsi, ir yra patvirtintas bankrotas (8-K 1.03 lange [pabaiga − 540 d.; pabaiga + 180 d.]) arba išbraukimas dėl sunkumų (8-K 3.01 iki pabaigos + 30 d.) |
| **0** | Per 36 mėn. listingas nesibaigė, o stebėjimo langas pilnas (originali S2 etiketė yra) |
| **Nepriskirta** | Biržos pakeitimas, išbraukimas be priežasties, savanoriškas išbraukimas, įsigijimas, privatizavimas, nežinoma priežastis, nepilnas langas / nežinomas išėjimo tipas |

- Nežinoma niekada nepaverčiama 0; tai tikrina apsauga paleidime.
- Kiekvienai eilutei įrašyta: CIK, data, originali S2 ir jos tipas, listingo pabaiga, išėjimo kategorija, **įrodymai** (pateikimo data | forma | 8-K punktai), priežastis, etiketė ir versijos.
- Visi 960 teigiamų turi bent vieną įrodymą.

## 2. Klasių skaičiai

Visata: 26 072 įmonės-metų eilutės, 2012–2021 m. (4.4 – 26 068). Skirtumas atsirado, nes Yahoo kainų duomenys parsiųsti iš naujo.

| | Be kainų | Su kainomis | Iš viso |
|---|---|---|---|
| **1** | 894 (bankrotas 601, 8-K 3.01 – 293) | 66 (8-K 3.01 – 58, bankrotas 8) | 960 |
| **0** | 5 949 | 14 817 | 20 766 |
| **Nepriskirta** | 3 842 | 504 | 4 346 |
| – įsigijimas | 3 418 | 54 | 3 472 |
| – privatizavimas | 296 | 5 | 301 |
| – biržos išbraukimas be priežasties | 50 | 243 | 293 |
| – biržos pakeitimas | 40 | 191 | 231 |
| – nežinoma | 23 | 6 | 29 |
| – savanoriškas | 6 | 5 | 11 |
| – nepilnas langas / nežinomas tipas | 9 | 0 | 9 |

Palyginimas su originalia S2:

| Originali S2 | Nauja etiketė |
|---|---|
| S2 = 1 (1 524) | 960 → 1; 564 → nepriskirta |
| S2 = 0 (24 539) | 20 766 → 0; 3 773 → nepriskirta (įsigijimai ir privatizavimai, kurie S2 laikomi 0) |
| S2 nėra (9) | → nepriskirta |

Teigiamų pagal metus: 75–102 per metus 2012–2020 m., 148 – 2021 m.

## 3. Vertinimas (walk-forward, testas 2015–2021, embargo 3 m., tie patys 24 V4 požymiai)

Sprendimo taisyklė: kasmet viršutiniai 10 %. Balai nekalibruoti – tai ne tikimybės.

### 3.1 Bendrai

| Modelis / baseline | n | Teig. | AUC [95 % PI] | PR-AUC | Tikslumas | Atgaminimas | F1 |
|---|---|---|---|---|---|---|---|
| HGB | 15 746 | 706 | 0,765 [0,744; 0,785] | 0,169 | 20,9 % | 46,7 % | 0,289 |
| L1 | 15 746 | 706 | 0,760 [0,741; 0,777] | 0,143 | 16,6 % | 37,0 % | 0,229 |
| Logit | 15 746 | 706 | 0,750 [0,732; 0,767] | 0,136 | 16,0 % | 35,8 % | 0,222 |
| **Tik dydis** | 15 746 | 706 | **0,750 [0,734; 0,766]** | 0,106 | 12,1 % | 27,1 % | 0,167 |
| Pinigų rezervo taisyklė | 15 746 | 706 | 0,666 [0,646; 0,684] | 0,088 | 13,6 % | 30,4 % | 0,188 |
| Atsitiktinis (fiksuota sėkla) | 15 746 | 706 | 0,488 | 0,044 | – | – | – |
| S2 modelio balai šiam tikslui | 15 746 | 706 | 0,733 [0,712; 0,753] | 0,138 | 17,4 % | 38,8 % | 0,240 |

### 3.2 Pagal kainų buvimą

| Grupė | Modelis | n | Teig. | AUC [95 % PI] | PR-AUC | F1 |
|---|---|---|---|---|---|---|
| Be kainų | HGB | 4 209 | 657 | **0,772 [0,753; 0,791]** | 0,370 | 0,342 |
| Be kainų | Dydis | 4 209 | 657 | 0,652 [0,630; 0,672] | 0,234 | 0,196 |
| Be kainų | Rezervo taisyklė | 4 209 | 657 | 0,626 [0,604; 0,648] | 0,220 | 0,233 |
| Su kainomis | HGB | 11 537 | 49 | **0,559 [0,470; 0,654]** | 0,009 | 0,025 |
| Su kainomis | Dydis | 11 537 | 49 | **0,751 [0,677; 0,818]** | 0,014 | 0,032 |
| Su kainomis | Rezervo taisyklė | 11 537 | 49 | 0,663 [0,588; 0,732] | 0,011 | 0,030 |
| Su kainomis | L1 | 11 537 | 49 | 0,591 [0,492; 0,683] | 0,012 | 0,022 |

Pagal metus (HGB): 0,772–0,854, visi metai turi ≥ 84 teigiamų.

### 3.3 Pagal priežastį (kiekviena prieš visus 0)

| Priežastis | Visi: teig. / AUC [PI] | Be kainų | Su kainomis |
|---|---|---|---|
| Bankrotas | 452 / 0,805 [0,782; 0,827] | 447 / 0,798 [0,775; 0,822] | **5 / 0,717 – per maža imtis** |
| 8-K 3.01 | 254 / 0,693 [0,659; 0,729] | 210 / 0,718 [0,687; 0,750] | 44 / 0,541 [0,440; 0,639] |

## 4. Išvados

| Teiginys | Klasė |
|---|---|
| Naujas tikslas švaresnis: be biržų keitimų ir išbraukimų be priežasties, įsigijimai neberodomi kaip 0, kiekviena etiketė turi įrodymą | **Patikima** |
| Modelis rikiuoja žlugimą įmonėse, kurių kainų nėra (dažniausiai vėliau išnykusiose): HGB 0,772, gerokai virš dydžio (0,652) ir rezervo taisyklės (0,626) | **Tikėtina** – grupė atrinkta pagal ateitį (žr. 5 sk.) |
| Bendras AUC 0,765 rodo bendrą žlugimo prognozavimą | **Nepasitvirtino** – vien dydis duoda 0,750, nes dydis atskiria grupes su labai skirtingu dažniu (15,6 % ir 0,4 %) |
| Modelis rikiuoja žlugimą įmonėse su kainomis | **Nepasitvirtino** – HGB 0,559 [0,470; 0,654], 49 teigiamos; dydžio baseline'as geresnis (0,751) |
| Bankroto prognozė įmonėms su kainomis | **Neaišku** – 5 teigiamos, per maža imtis |
| Grąžos prognozavimas | **Netaikoma** – tikslas ne grąžos |

## 5. Apribojimai

- **Trūksta delistinguotų įmonių kainų istorijos.** Įmonės be kainų dažniausiai vėliau išnyko, o įmonės su kainomis – išliko iki šiandien (4.4: AUC 0,982). Naujas tikslas šios atrankos nepanaikina. Patikimam vertinimui reikia kainų šaltinio be išlikimo šališkumo (licencijavimas, D1).
- **8-K 3.01 apima ir „listingo perkėlimą“** (Transfer of Listing), ne tik neatitikimą ar išbraukimą. Dalis 58 teigiamų įmonių su kainomis gali būti perkėlimai į žemesnę biržos pakopą arba išspręsti neatitikimai. Neatskirta, nes tam reikėtų skaityti 8-K tekstą.
- **Bankrotas nustatomas tik iš 8-K 1.03.** Bankrotai be 8-K (pvz., įmonė nustojo teikti ataskaitas) lieka „nežinoma“ arba „be priežasties“ – nepriskirta.
- Įsigijimai ir privatizavimai nepriskirti (3 773 eilutės). Neigiama klasė – tik įmonės, kurių listingas 36 mėn. nesibaigė.
- V2 listingo intervalų logika nekeista; biržos keitimas su 8-A12B prieš Form 25 atpažįstamas tik `exit_detail_v2` lygmeniu.
- Tikslas aprašomasis ir **išjungtas reitingams**. Jokių signalų ar rekomendacijų.
