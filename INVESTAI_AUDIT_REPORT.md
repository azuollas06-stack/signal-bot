# INVESTAI — MULTIBAGGER MODELIO AUDITO ATASKAITA

**Data:** 2026-12-04
**Auditas:** „Multibagger radaras“ (signal-bot repozitorija, `main` šaka, commit `cadea11`)
**Taisyklė:** tik auditas. Esamas kodas, modelio parametrai ir duomenų failai **nepakeisti**.
**Įrodymai:** visi skaičiai, pažymėti ✅, perskaičiuoti audito metu su tikrais duomenimis (SEC companyfacts.zip 1,43 GB, Yahoo Finance). GitHub Actions paleidimas `47341179794`, šaka `audit`, skriptas `audit/audit_run.py`. Skriptas importuoja esamus modulius nepakeistus. Šaka `audit` turi tik naujus failus.

> **Interesų konfliktas.** Šį modelį sukūrė tas pats AI asistentas, kuris atliko auditą. Todėl tyčia pateikiu tik tai, ką galima patikrinti skaičiais, o išvadas formuluoju griežtai. Rekomenduoju, kad prieš priimant investicinius sprendimus išvadas peržiūrėtų nepriklausomas žmogus.

---

## A. SANTRAUKA IR PAGRINDINĖS IŠVADOS

**Trumpai:** AUC 0,65 šiuose duomenyse **atkuriamas**: perskaičiavus gauta 0,643–0,654. Tačiau jis **nėra patikimas būsimų rezultatų įvertis**. Radau dvi kritines problemas ir keturias aukšto rimtumo problemas.

| # | Radinys | Rimtumas | Įrodymas ✅ |
|---|---|---|---|
| 1 | **Išgyvenusiųjų šališkumas.** Visata imama iš šiandien listinguojamų įmonių. | KRITINĖ | Iš 4 738 įmonių, kurios 2012–2016 m. teikė 10-K su ≥ 10 mln. $ pajamų, **3 014 (63,6 %) teste nėra**. Iš jų 2 670 nustojo teikti ataskaitas iki 2025 m. |
| 2 | **Mokymo ir testo ateities laikotarpiai persidengia** (testo laikotarpio rezultatai nutenka į mokymą). | KRITINĖ | Su teisingu 3 m. „embargo“ AUC krenta **0,644 → 0,606** (GBM), o Top 30 tikslumas **20,0 % → 14,7 %**. |
| 3 | **Modelis vos geresnis už paprasčiausią taisyklę „pirk mažiausias įmones“.** | AUKŠTA | Vien rinkos kapitalizacijos AUC testo metais yra **0,634**. Modelis be nutekėjimo pasiekia 0,606–0,626, t. y. **mažiau**. |
| 4 | **Rezultatą lemia beveik vieni metai.** | AUKŠTA | 2017 m. kohortoje Top 30 pataikė 17 iš 30 (56,7 %), o 2018–2021 m. tik **13 iš 120 (10,8 %)**. |
| 5 | **Rodomos tikimybės nekalibruotos.** | AUKŠTA | Neapdorotų tikimybių Brier 0,176, o vien bazinio dažnio – 0,057. Kalibruotos tikimybės vėlesniu laikotarpiu yra **blogesnės už bazinį dažnį** (0,0526 vs 0,0419). |
| 6 | **Testo laikotarpis naudotas kuriant modelį**, o modelis pasirinktas pagal testo rezultatą. | AUKŠTA | `mb_run.py:194`; kūrimo istorija (žr. E dalį). |
| 7 | **Rezultatai nedeterministiniai.** | VIDUTINĖ | Su tais pačiais duomenimis 12 paleidimų: AUC **0,643–0,654**, Top 30 **17,3–21,3 %**. Deklaruoti 19,3 % / 13,8 % – vieno paleidimo rezultatas. |
| 8 | **Istorinė kapitalizacija skaičiuojama iš dividendais pakoreguotos kainos** (dalinis ateities duomenų naudojimas). | VIDUTINĖ | 2012 m. kaina sumažinta medianiškai **12,6 %**, o 10 % akcijų – **≥ 40 %**. |

**Kas patikrinta ir tvarkoje:**
- Finansinių ataskaitų duomenys naudojami pagal pateikimo datą: 262 eilutės perskaičiuotos tik iš iki datos t pateiktų faktų, ir **skirtumų nėra** ✅.
- Mėnesinė kaina neturi ateities duomenų: gruodžio eilutė lygi gruodžio 30 d. uždarymo kainai ✅.
- Pasikartojančių įrašų nėra ✅.

**Atsakymas į pagrindinį klausimą:** **NE.** Dabartiniu AUC 0,65 ir „19,3 % Top 30“ pasitikėti negalima (išsamiai – pabaigoje).

---

## B. DABARTINĖS SISTEMOS ARCHITEKTŪRA

**Kalba ir bibliotekos:** Python 3.12, pandas, NumPy, scikit-learn (audito metu GitHub serveryje 1.9.1, versija neužfiksuota `requirements.txt`), yfinance, requests. Paleidžiama per GitHub Actions (`.github/workflows/radar.yml`), sekmadieniais 03:17 UTC.

**Duomenų šaltiniai ir API:**

| Šaltinis | Kas imama | Kodo vieta |
|---|---|---|
| SEC `company_tickers_exchange.json` | Įmonių sąrašas (tik **dabartinės** Nasdaq/NYSE) | `mb_data.py:168–182` |
| SEC `companyfacts.zip` (XBRL, ~1,43 GB) | Finansinės ataskaitos su pateikimo data | `mb_data.py:185–214` |
| Yahoo Finance (`yfinance`) | Mėnesinės kainos, `auto_adjust=True`, ir akcijų skaidymai | `mb_data.py:217–241` |
| SPY (Yahoo) | Rinkos lyginamasis indeksas `rs12` požymiui | `mb_run.py:183–184` |
| InvestAI AI serveris (`/thesis`) | Tik tekstiniai debatai, prognozėms įtakos neturi | `mb_run.py:228–237` |

**Procesas nuo duomenų iki reitingo:**
1. **Visata** (`mb_data.universe`): 6 011 šiandien listinguojamų įmonių (Nasdaq 3 438, NYSE 2 573), po vieną akcijų klasę kiekvienai CIK ✅.
2. **XBRL eilutės** (`mb_data.company_series`): iš 4 469 įmonių duomenų sudaromos TTM, ketvirčių ir momentinės (balanso) eilutės. Kiekvienai reikšmei saugoma **pirmojo pateikimo data** (`_collect`, `mb_data.py:53–79`).
3. **Kainos**: 4 125 įmonės turi Yahoo istoriją ✅.
4. **Istoriniai pjūviai**: kiekvienų metų gruodžio 31 d. nuo 2012 iki 2021 m. (`mb_run.py:23`). Kiekvienai įmonei skaičiuojami požymiai (`mb_score.features`) tik iš iki tos dienos pateiktų duomenų.
5. **Tikslas**: `y3 = 1`, jei kaina (su dividendais) po 36 mėn. ≥ 3× (`mb_run.py:26–34, 191`).
6. **Filtrai**: kaina ≥ 1 $, kapitalizacija ≥ 30 mln. $ (`mb_run.py:50`).
7. **Modeliai** (`mb_model.py:41–50`):
   - logistinė regresija (`C=0.3`, `class_weight="balanced"`);
   - `HistGradientBoostingClassifier` (`max_depth=3`, `lr=0.05`, `max_iter=250`, `min_samples_leaf=60`, `l2=1.0`, `class_weight="balanced"`, **be `random_state`**).
8. **Vertinimas** (`mb_model.walk_forward`, `:53–79`): du padalijimai – mokymas 2012–2016 → testas 2017–2018 ir mokymas 2012–2018 → testas 2019–2021. Skaičiuojami AUC, Top 10 %, Top 30 (kiekvienais metais po 30, sujungta).
9. **Modelio pasirinkimas**: tas, kurio testo `lift10` didesnis (`mb_run.py:194`).
10. **Galutinis modelis** (`fit_final`, `:82–98`): apmokomas su visais 2012–2021 m. Izotoninė kalibracija daroma ant 2016–2021 m. „OOS“ prognozių.
11. **Dabartinis reitingas** (`mb_run.current`, `:105–150`): šiandienos požymiai → modelis → izotoninė tikimybė → Top 40. Atskirai veikia dvi taisyklių šakos: „vertės“ (`score_value`) ir „augimo“ (`score_growth`).
12. **Publikavimas**: užšifruotas `public/radar.enc.json`, kurį rodo svetainė, ir Telegram suvestinė.

---

## C. DUOMENŲ KOKYBĖS ĮVERTINIMAS

| Rodiklis | Reikšmė ✅ |
|---|---|
| Dabartinė visata | 6 011 įmonių |
| Su XBRL eilutėmis | 4 469 |
| Su kainomis | 4 125 |
| **Istorinių stebėjimų (įmonė × metai)** | **16 477** |
| Unikalių įmonių stebėjimuose | 2 529 |
| Požymių vienam stebėjimui | 24 (18 rodiklių + 6 „trūksta“ žymos) |
| Teigiamų (≥ 3× per 3 m.) | **809 (4,91 %)** |
| Neigiamų | 15 668 |
| Pasikartojančių (metai, ticker) | **0** |
| Sektorių duomenys | **Nėra.** Kode sektoriaus (SIC) nėra, todėl pasiskirstymo pagal sektorius **nustatyti nepavyko** |
| Bankrutavusių įmonių | **Nustatyti nepavyko**: duomenyse nėra bankroto požymio. Netiesioginis rodiklis – tik **2,78 %** stebėjimų prarado > 90 % per 3 m. Tai neįtikėtinai mažai mažų įmonių visumai ir atitinka išgyvenusiųjų šališkumą |

**Stebėjimai pagal metus ✅:**

| Metai | N | 3× per 3 m. | Dažnis | Max ≥ 5× per 5 m. | Max ≥ 10× per 5 m. | Mediana r3 |
|---|---|---|---|---|---|---|
| 2012 | 1 207 | 59 | 4,9 % | 76 | 11 | 1,43 |
| 2013 | 1 320 | 14 | 1,1 % | 33 | 7 | 1,23 |
| 2014 | 1 405 | 44 | 3,1 % | 48 | 8 | 1,28 |
| 2015 | 1 448 | 46 | 3,2 % | 120 | 24 | 1,24 |
| 2016 | 1 516 | 68 | 4,5 % | 155 | 43 | 1,29 |
| 2017 | 1 539 | 105 | 6,8 % | 111 | 33 | 1,18 |
| 2018 | 1 701 | 221 | **13,0 %** | 161 | 36 | 1,58 |
| 2019 | 1 926 | 66 | 3,4 % | 156 | 40 | 1,10 |
| 2020 | 2 094 | 95 | 4,5 % | 127 | 35 | 1,10 |
| 2021 | 2 321 | 91 | 3,9 % | 139 | 35 | 0,93 |

Bazinis dažnis svyruoja nuo 1,1 % iki 13 %, priklausomai nuo rinkos režimo. 2018 m. kohortos laikotarpis apima 2020–2021 m. „burbulą“.

**Pagal dydį ✅:** < 100 mln. $ – 1 564 stebėjimai (3×: 8,6 %); 100–300 mln. – 1 934 (7,4 %); 0,3–1 mlrd. – 3 097 (6,7 %); 1–2 mlrd. – 2 097 (5,3 %); 2–10 mlrd. – 4 606 (3,1 %); > 10 mlrd. – 3 177 (2,2 %). **Dydis yra stipriausias vienas signalas.**

**Praleistos reikšmės ✅:**

| Požymis | Trūksta | Požymis | Trūksta |
|---|---|---|---|
| `rnd_int` | **67,6 %** | `g1` | 4,2 % |
| `gm` | **42,2 %** | `asset_g` | 3,4 % |
| `ebitda_g` | **36,8 %** | `rs12`, `ret12` | 3,0 % |
| `rev_g` | 7,4 % | `g0` | 2,7 % |
| `fcf_yield` | 4,7 % (2016 m. **19 %**) | `roa` | 2,1 % |
| `dilution` | 4,6 % | `bm`, `ps` | 1,5 %, 1,4 % |

**Trūkstami istoriniai laikotarpiai:**
- Pjūviai tik kartą per metus (gruodžio 31 d.).
- Iki 2012 m. duomenų nėra (XBRL prasidėjo 2009–2011 m.).
- Testuojami tik 5 metai (2017–2021), t. y. viena kilimo rinka su COVID ir 2021 m. burbulu. 2000 ir 2008 m. krizių režimų nėra.
- 2022 m. kohorta (3 m. rezultatas žinomas nuo 2025-12) **nenaudojama**, nors galėtų būti švarus kontrolinis rinkinys (holdout).

**Įmonių atsiradimas pagal metus ✅:** 1 207 įmonės atsiranda 2012 m., o 1 322 vėliau (2018 m. +225, 2021 m. +257 – IPO ir SPAC banga).

### Išgyvenusiųjų šališkumas (Survivorship Bias) – PATVIRTINTAS ✅

Patikrinau visas 20 636 įmones `companyfacts.zip` faile:
- **4 738** įmonės 2012–2016 m. pateikė 10-K su metinėmis pajamomis ≥ 10 mln. $.
- Iš jų tik **1 724** yra dabartinėje visatoje. **3 014 (63,6 %) – nėra.**
- Iš trūkstamųjų **2 670 nustojo teikti ataskaitas iki 2025 m.** (įsigytos, bankrutavusios, tapusios privačiomis ar išregistruotos). Dar 344 vis dar teikia ataskaitas, bet nebėra Nasdaq/NYSE.
- Paskutinės ataskaitos metai: 2012 – 248, 2013 – 275, 2014 – 242, 2015 – 314, 2016 – 281, 2017 – 244, 2018 – 207, 2019 – 192, 2020 – 160, 2021 – 127, vėliau – 724.

**Išlyga:** dalis šių 3 014 įmonių galėjo niekada nebūti Nasdaq/NYSE (pvz., OTC). Todėl 63,6 % yra viršutinė iš biržos išbrauktų įmonių dalies riba. Kiek iš jų bankrutavo, o kiek buvo įsigytos, iš šių duomenų **nustatyti nepavyko**. Bet kuriuo atveju tūkstančiai tuo metu veikusių įmonių į istorinį testą nepatenka, nes `universe()` ima tik šiandien gyvas įmones, o Yahoo neturi išbrauktų įmonių kainų.

---

## D. APTIKTOS DUOMENŲ NUTEKĖJIMO PROBLEMOS

### D1. Išgyvenusiųjų šališkumas – **KRITINĖ**
- **Kur:** `mb_data.py:168–182` (`universe()` – dabartinis SEC sąrašas), `mb_data.py:217–241` (Yahoo tik su dabartiniais tickeriais), `mb_run.py:54–57` (eilutė atmetama, jei nėra 36 mėn. kainų).
- **Problema:** kiekviename istoriniame pjūvyje „matomos“ tik įmonės, kurios išgyveno iki 2026 m. gruodžio. Bankrutavusios, išbrauktos ar įsigytos įmonės (žr. C dalį) neįtrauktos.
- **Poveikis:**
  - Bazinis 3× dažnis ir grąžos išpūsti, o didelių nuostolių per mažai (tik 2,78 % stebėjimų −90 %).
  - Modelio stipriausias signalas yra mažas dydis, o būtent mažos įmonės dažniausiai žlunga ar išbraukiamos. Todėl jo Top sąrašų tikslumas realybėje greičiausiai **mažesnis**.
  - AUC kryptis be duomenų apie išbrauktas įmones tiksliai neįvertinama, bet tikėtina, kad jis išpūstas.
  - Svetainės tekstas „tikri rezultatai būtų **kiek** prastesni“ (`investai/assets/radar.js:85, 110`) šią problemą sumenkina.

### D2. Ateities laikotarpių persidengimas (Target Leakage) – **KRITINĖ**
- **Kur:** `mb_model.py:57` (`splits`) ir `mb_model.py:88–95` (`fit_final` kalibracija).
- **Problema:** tikslas – 3 metų grąža. 2016 m. kohortos rezultatas paaiškėja tik 2019-12. Vis dėlto jis naudojamas mokymui, kai testuojama 2017-12 ir 2018-12 kohortos.
  - Mokymo ir testo laikotarpiai iš dalies tie patys, todėl modelis išmoksta, kurios įmonės ir kokio profilio akcijos kilo **būtent testo metais**.
  - Antrame padalijime 2017–2018 m. kohortų rezultatai (iki 2021-12) persidengia su 2019–2021 m. testu.
- **Įrodymai ✅:**
  - Testo 3× įmonių **24,9 %** buvo 3× ir persidengiančiose mokymo kohortose; neigiamų – tik **3,4 %**. Tai 7× skirtumas: ta pati kainos banga skaičiuojama du kartus.
  - Pertestavus tą patį modelį su tais pačiais parametrais, bet mokantis tik iš kohortų, kurių 3 m. rezultatas jau žinomas („embargo“), rezultatai krenta:

| | Originalus padalijimas | Su 3 m. embargo |
|---|---|---|
| GBM AUC (5 paleidimai) | 0,644–0,654 | **0,597–0,610** |
| GBM Top 30 tikslumas | 20,0 % (95 % PI 14,4–27,1 %) | **14,7 % (9,9–21,2 %)** |
| Logit AUC | 0,652 | **0,626** |
| GBM PR-AUC | 0,103 | 0,083 |

- **Poveikis:** AUC išpūstas apie 0,04, o Top 30 – apie 5 procentiniais punktais. Svetainėje rašoma „modelis buvo tikrinamas su metais, kurių jis **nematė**“ (`radar.js:80`), o Telegram – „Tikrinant su nematytais metais“ (`mb_run.py:260`). Tai netikslu.

### D3. Ateities dividendų naudojimas istorinėje kapitalizacijoje – **VIDUTINĖ**
- **Kur:** `mb_data.py:225` (`auto_adjust=True`), `mb_score.py:50–63, 74`.
- **Problema:** kaina pakoreguota ir skaidymais, ir **visais vėlesniais dividendais**. Kodas atstato tik skaidymus. Todėl istorinė kaina ir kapitalizacija būna per mažos tuo labiau, kuo daugiau dividendų įmonė išmokės **ateityje**.
- **Įrodymai ✅** (150 akcijų imtis, pakoreguotos ir tikros kainos santykis):
  - 2012-12: mediana 0,874, 10-asis procentilis **0,598**;
  - 2016-12: 0,937 ir 0,684;
  - 2021-12: 1,000 ir 0,803.
- **Poveikis:** iškreipiami `log_mcap`, `bm`, `fcf_yield`, `ps` ir filtrai (≥ 30 mln. $, ≥ 1 $). Būsimi dividendų mokėtojai atrodo „pigesni“, todėl į požymius nedideliu mastu nuteka ateities informacija.

### D4. Testo rinkinys naudotas kūrimo metu; modelis pasirinktas pagal testą – **AUKŠTA**
- **Kur:** `mb_run.py:194` (`best = max(wf, key=lift10)`) ir kūrimo eiga.
  - Taisyklių šakų slenksčiai (pvz., „akceleracija + 0,01“, „sustained hypergrowth“) ir sprendimas pridėti GBM priimti **pamačius 2017–2021 m. rezultatus** (vertės šaka nedavė pranašumo).
- **Poveikis:** 2017–2021 m. nebėra nepriklausomas testas. Pasirinkimas iš 2 modelių pagal testą rezultatą papildomai šiek tiek išpučia.

### D5. Finansinių ataskaitų paskelbimo datos ir vėlesni pataisymai – **ŽEMA (patikrinta)**
- **Kur:** `mb_data.py:53–79`, `mb_score.py:20–43`.
- **Patikrinimas ✅:** 262 atsitiktinės eilutės perskaičiuotos iš duomenų, kuriuose palikti tik faktai su `filed ≤ t`. **0 skirtumų.** Vėlesnių pataisymų naudojimo nerasta, nes paliekamas pirmasis pateikimas.
- **Smulki pastaba:** jei vėliau atsiranda aukštesnio prioriteto XBRL žyma (pvz., „RevenueFromContract…“ po ASC 606), ankstesnė reikšmė pakeičiama vėliau pateikta (`mb_data.py:77`). Ateities duomenys dėl to nenaudojami (data taip pat vėlesnė), bet dalis istorinių reikšmių **prarandama**.

### D6. Datų suderinimas (mėnesinės kainos) – **TVARKOJE (patikrinta)**
- ✅ SPY mėnesinė eilutė `2016-12-01` = 192,0187 = gruodžio 30 d. dienos uždarymo kaina, o ne sausio. `price_at` (`mb_score.py:50–63`) ateities kainos nenaudoja.
- **Pastaba:** 2021 m. kohortos 5 m. rodikliams naudojamas **nebaigto** 2026-12 mėnesio kainos taškas (`_fwd`, `mb_run.py:30`). Rimtumas – žemas.

### D7. Bankrutavusių ir išbrauktų įmonių apdorojimas – **KRITINĖ (D1 dalis)**
Specialaus apdorojimo nėra. Išbrauktos įmonės į duomenis nepatenka, todėl neigiamų baigčių (−100 %) teste beveik nėra.

### D8. Tos pačios įmonės skirtinguose rinkiniuose – **AUKŠTA (kartu su D2)**
✅ 89,6 % (1 padalijimas) ir 84,0 % (2 padalijimas) testo stebėjimų priklauso įmonėms, kurios buvo ir mokyme. Paneliniuose duomenyse tai savaime normalu. Tačiau kartu su persidengiančiais rezultatų laikotarpiais (D2) tai tampa nutekėjimo kanalu.

### D9. Nedeterministinis modelis – **VIDUTINĖ**
- **Kur:** `mb_model.py:48–49` – nėra `random_state`.
- **Priežastis:** scikit-learn `HistGradientBoostingClassifier` automatiškai įjungia ankstyvą stabdymą su atsitiktine validacijos imtimi, kai mokymo eilučių > 10 000. 2 padalijime jų ✅ 10 136, todėl kiekvienas paleidimas skiriasi.
- **Įrodymai ✅:** šiandienos paleidimai su identiškais duomenimis: `47302768656` – AUC 0,6522, Top 30 19,3 %, Top 10 % 13,8 % (deklaruoti skaičiai); `47334919516` – 0,6458, 20,0 %, 13,1 %. Audito 10 paleidimų AUC – 0,643–0,654, Top 30 – 17,3–21,3 %.
- **Poveikis:** deklaruoti skaičiai – vienas atsitiktinis rezultatas iš intervalo. Galutinis modelis ir šiandienos kandidatai irgi kiekvieną savaitę šiek tiek skiriasi.

---

## E. TESTAVIMO METODOLOGIJA

| Klausimas | Atsakymas |
|---|---|
| Ar duomenys atskirti chronologiškai? | **Iš dalies.** Pjūvių metai atskirti, bet 3 m. rezultatų langai persidengia (D2) |
| Ar testuojama su nematytais duomenimis? | **Ne visai.** Požymiai nematyti, bet testo laikotarpio kainų judėjimas „matytas“ per persidengiančias mokymo kohortas |
| Ar tos pačios įmonės sukelia nutekėjimą? | **Taip**, kartu su D2: 24,9 % vs 3,4 % |
| Ar testo laikotarpis naudotas kūrimo metu? | **Taip** (D4) |
| Ar parametrai derinti pagal testą? | Hiperparametrų paieškos kode nėra; parametrai parinkti rankiniu būdu. Bet modelio tipas (`mb_run.py:194`) ir taisyklių slenksčiai pasirinkti pamačius testą |
| Ar testas atspindi realias investavimo sąlygas? | **Ne:** be išbrauktų įmonių, be sandorių kaštų ir likvidumo ribų (tik ≥ 30 mln. $ ir ≥ 1 $), perbalansavimas kartą per metus, lyginamojo indekso nėra |

**Kaip tiksliai apskaičiuotas AUC 0,65 (`mb_model.py:53–79`):**
- OOS prognozės iš dviejų padalijimų (2017–2018 ir 2019–2021) sujungiamos į vieną 9 581 eilučių rinkinį, ir iš jo skaičiuojamas vienas `roc_auc_score`.
- „Top 30“ – kiekvienų testo metų 30 didžiausių tikimybių, sujungta (150 atvejų).
- „Top 10 %“ – kiekvienų metų 10 % didžiausių tikimybių (956 atvejai).
- „Bazė 6,0 %“ – 3× dažnis tik 2017–2021 m. kohortose. Viso laikotarpio bazė yra 4,9 %.

---

## F. NAUDOJAMŲ POŽYMIŲ KOKYBĖ

Vienmatis AUC – kiek vienas požymis atskiria 3× akcijas. 0,5 reiškia jokios naudos; < 0,5 reiškia atvirkštinį ryšį. ✅ = perskaičiuota.

| Požymis | Ką matuoja | Šaltinis | Prieinamas dieną t? | Trūksta | AUC 2012–16 | AUC 2017–21 | Nutekėjimo rizika |
|---|---|---|---|---|---|---|---|
| `log_mcap` | Kapitalizacijos log10 | Akcijų sk. (SEC dei) × kaina | Taip, bet kaina be dividendų (D3) | 0 % | **0,339** | **0,366** | Vidutinė (D3) |
| `fcf_yield` | (CFO − capex) / kapitalizacija | SEC TTM | Taip | 4,7 % | 0,357 | 0,449 | Vidutinė (D3) |
| `bm` | Nuosavas kapitalas / kapitalizacija | SEC | Taip | 1,5 % | 0,380 | **0,502** | Vidutinė (D3) |
| `roa` | Grynasis pelnas / turtas | SEC | Taip | 2,1 % | 0,384 | 0,414 | Žema |
| `rev_g` | Metinis pajamų augimas (TTM) | SEC | Taip | 7,4 % | 0,606 | **0,515** | Žema |
| `g0`, `g1` | Paskutinių 2 ketvirčių pajamų augimas (YoY) | SEC | Taip | 2,7 / 4,2 % | 0,590 / 0,589 | 0,512 / 0,507 | Žema |
| `accel` | Kiek ketvirčių iš eilės augimas greitėja | SEC | Taip | 0 % | 0,488 | 0,513 | Žema |
| `gm`, `gm_up` | Bendroji marža, jos kilimas | SEC | Taip | 42,2 % / 0 % | 0,575 / 0,526 | 0,502 / 0,501 | Žema |
| `rs12`, `ret12` | 12 mėn. grąža ir grąža, palyginti su SPY | Yahoo | Taip (D6) | 3,0 % | 0,457 / 0,446 | 0,473 / 0,428 | Žema |
| `dist_low` | Atstumas nuo 12 mėn. žemumos | Yahoo | Taip | 0,01 % | 0,511 | 0,478 | Žema |
| `dilution` | Akcijų skaičiaus augimas | SEC dei | Taip | 4,6 % | 0,595 | 0,564 | Žema |
| `ebitda_g`, `asset_g` | EBITDA ir turto augimas | SEC | Taip | 36,8 / 3,4 % | 0,545 / 0,466 | 0,502 / 0,456 | Žema |
| `rnd_int` | R&D / pajamos | SEC | Taip | **67,6 %** | 0,613 | 0,564 | Žema |
| `ps` | Kapitalizacija / pajamos | SEC + kaina | Taip | 1,4 % | 0,559 | **0,431** | Vidutinė (D3) |
| `*_na` (6 žymos) | Ar reikšmė trūksta | – | Taip | – | – | – | Žema |

**Išvados:**
- Vienintelis stabilus stiprus signalas – **mažas dydis** (`log_mcap`; kryptis „kuo mažesnė, tuo geriau“ abiem laikotarpiais).
- Augimo ir vertės požymiai (`rev_g`, `g0`, `gm`, `bm`, `ebitda_g`) 2017–2021 m. beveik prarado vertę (AUC ≈ 0,50–0,52).
- `ps` net apsivertė (0,559 → 0,431).
- Permutacinis svarbumas (paleidimas `47334919516`) taip pat rodo `log_mcap` kaip svarbiausią.

**Svarbūs trūkstami požymiai:**
- **Jau surinkti, bet nenaudojami:** `debt` ir `cash` (`mb_data.py:35–40`), t. y. skolos lygis ir grynieji pinigai.
- Sektorius / pramonės šaka (SIC).
- Likvidumas (apyvarta doleriais), kintamumas.
- Insiderių nuosavybė ir sandoriai (bote yra Form 4 modulis, bet modelyje nenaudojamas).
- Institucinė nuosavybė, analitikų padengimas ir prognozių pokyčiai, pelno staigmenos (SUE).
- Short interest, akcijų supirkimai, kaupimai (accruals), Piotroski F / Altman Z.
- 6 mėn. momentumas, įmonės amžius nuo IPO, rinkos režimo požymiai.

---

## G. MODELIO REZULTATŲ PATIKIMUMAS

Visi skaičiai – testo kohortos 2017–2021 (n = 9 581, teigiamų 578, bazė 6,03 %) ✅. Šalia pateikti deklaruoti skaičiai.

| Rodiklis | **Deklaruota** | GBM, originalus padalijimas ✅ | GBM, 3 m. embargo ✅ | Logit, embargo ✅ |
|---|---|---|---|---|
| ROC-AUC | 0,65 | 0,644 (10 paleidimų: 0,643–0,654) | **0,606** (0,597–0,610) | 0,626 |
| PR-AUC | – | 0,103 | 0,083 | 0,095 |
| Precision@10 (kasmet top 10) | – | 12,0 % (6/50; PI 5,6–23,8 %) | 18,0 % (9/50; 9,8–30,8 %) | 8,0 % |
| Precision@30 (kasmet top 30) | **19,3 %** | 20,0 % (30/150; PI 14,4–27,1 %); 17,3–21,3 % per paleidimus | **14,7 %** (22/150; 9,9–21,2 %) | 10,7 % |
| Top 10 % tikslumas | **13,8 %** | 13,5 % (paleidimai 13,0–13,9 %) | 10,8 % | 10,5 % |
| Recall (Top 10 % sugauta visų 3×) | – | 22,3 % | 17,8 % | 17,3 % |
| Brier (neapdorotos tikimybės) | – | 0,176 (vien bazės dažnis: 0,057) | 0,158 | 0,183 |
| Brier, kalibruota pagal 2017–18, tikrinta 2019–21 | – | **0,0526** (bazės dažnis: 0,0419) | 0,0509 | 0,0421 |
| Bazė | 6,0 % | 6,03 % | 6,03 % | 6,03 % |
| **Vien „mažiausios įmonės“ AUC** | – | **0,634** | **0,634** | **0,634** |

**3×, 5×, 10× sėkmės dažnis ✅** (Max – didžiausia kaina per 5 m., ne pabaigos):

| Grupė | n | 3× per 3 m. | Max ≥ 5× per 5 m. | Pabaigoje ≥ 5× po 5 m. | Max ≥ 10× per 5 m. | Mediana r3 | Prarado ≥ 50 % per 3 m. |
|---|---|---|---|---|---|---|---|
| Visos testo akcijos | 9 581 | 6,0 % | 7,3 % | 3,1 % | 1,9 % | 1,14 | 15,8 % |
| GBM Top 30 (originalus) | 150 | 20,0 % | 22,0 % | 6,7 % | 7,3 % | 1,30 | 23,3 % |
| GBM Top 30 (embargo) | 150 | 14,7 % | 16,7 % | 4,7 % | 8,0 % | **0,98** | **30,0 %** |
| GBM Top 10 % (originalus) | 956 | 13,5 % | 15,7 % | 5,3 % | 5,1 % | **0,93** | 31,0 % |
| Taisyklių „vertės“ šaka, Top 30 (2012–21) | 300 | **4,7 %** (bazė 4,9 %) | 5,0 % | 2,3 % | 0,3 % | 1,23 | 8,0 % |
| Taisyklių „augimo“ šaka, Top 30 (2012–21) | 300 | 8,0 % (PI 5,4–11,6 %) | 12,7 % | 8,0 % | 3,0 % | 1,14 | 17,0 % |

**Rezultatai pagal metus (GBM, originalus padalijimas) ✅:**

| Kohorta | Bazė | AUC | Precision@30 |
|---|---|---|---|
| 2017 | 6,8 % | 0,828 | **56,7 %** |
| 2018 | 13,0 % | 0,689 | 20,0 % |
| 2019 | 3,4 % | 0,720 | 10,0 % |
| 2020 | 4,5 % | 0,565 | 3,3 % |
| 2021 | 3,9 % | 0,556 | 10,0 % |

Be 2017 m. Top 30 tikslumas – **10,8 %** (13/120). Taip pat ✅ matyti, kad **AUC su laiku mažėja**: nuo 0,83 (2017 m.) iki 0,56 (2021 m.).

**Tikimybių kalibravimas ✅:**
- Dėl `class_weight="balanced"` neapdorotos tikimybės išpūstos apie 6 kartus: aukščiausias dešimtadalis prognozuoja 74 %, o iš tikrųjų pasiekiama 12 %.
- Izotoninė kalibracija, apmokyta 2017–2018 m., 2019–2021 m. prognozuoja 5–31 %, nors iš tikrųjų būna 2–6 %. Taip yra todėl, kad bazinis dažnis tarp režimų kito nuo ~10 % iki ~4 %.
- Svetainės „X % tikimybė 3× per 3 m.“ kalibruota panašiu būdu (`mb_model.py:88–95`, su persidengimu). Todėl **tikėtina, kad ji smarkiai išpūsta.** Tiesiogiai patikrinti svetainės skaičių negalėjau: failas užšifruotas, o šio audito apimtis jo neapima.

### Patikrinta ir nepatvirtinta

| Deklaruota | Būsena |
|---|---|
| AUC 0,65 | ✅ Atkuriama (0,643–0,654), **bet išpūsta nutekėjimo**. Be jo – 0,606 (GBM) / 0,626 (logit) |
| Top 30 – 19,3 % | ✅ Atkuriama kaip vieno paleidimo rezultatas (intervalas 17,3–21,3 %). Be nutekėjimo – **14,7 %** (PI 9,9–21,2 %). Daugiausia lemia 2017 m. |
| Top 10 % – 13,8 % | ✅ Vieno paleidimo rezultatas (13,0–13,9 %). Be nutekėjimo – 10,8 % |
| Bazė 6,0 % | ✅ Teisinga, bet tik išgyvenusioms įmonėms |
| Testavimas 2017–2021 | ✅ Teisinga, bet persidengia su mokymo rezultatais |
| „Tikrinta su nematytais metais“ (svetainė, Telegram) | ❌ **Nepatvirtinta** (D2, D4) |
| „Tikri rezultatai būtų kiek prastesni“ (svetainė) | ❌ **Sumenkinta.** 63,6 % tuo metu veikusių įmonių neįtraukta |

---

## H. KRITINĖS PROBLEMOS

1. **Išgyvenusiųjų šališkumas** (D1, D7): istoriniame teste nėra didžiosios dalies žlugusių, išbrauktų ir įsigytų įmonių.
2. **Ateities laikotarpių persidengimas** (D2): AUC ir Top 30 išpūsti. Švariai AUC 0,61–0,63, ir tai **mažiau nei paprasta „mažiausių įmonių“ taisyklė (0,634).** Kol tai neištaisyta, įrodymo, kad modelis duoda daugiau nei dydžio efektas, **nėra**.
3. **Nekalibruotos tikimybės rodomos vartotojui** (G): procentai svetainėje negali būti interpretuojami kaip tikra tikimybė.
4. **Rezultatai priklauso nuo vienos kohortos** (2017) ir nuo rinkos režimo. AUC su laiku mažėja: nuo 0,83 (2017 m.) iki 0,56 (2021 m.).

---

## I. TRŪKSTAMI DUOMENYS IR INFRASTRUKTŪRA

- **Išbrauktų įmonių kainos ir išbraukimo grąžos** (pvz., CRSP, Sharadar, Norgate, EODHD – visi mokami). Nemokamo patikimo šaltinio nėra.
- **Istorinė (point-in-time) visata**: kurios įmonės kiekvieną dieną buvo listinguojamos. Ją galima iš dalies atkurti iš SEC `submissions` ir visų CIK `companyfacts.zip` faile.
- **Nepakoreguotos (be dividendų) istorinės kainos** kapitalizacijai (`auto_adjust=False` + skaidymai).
- **Sektorių duomenys** (SIC iš SEC `submissions`).
- **Versijų fiksavimas:** nėra `random_state`, `requirements.txt` neužfiksuotos versijos, nesaugoma, kuri `companyfacts.zip` versija naudota. Dabar rezultatų atkurti tiksliai neįmanoma.
- **Rezultatų registras:** kiekvieno paleidimo metrikos nesaugomos, matomas tik paskutinis.
- **Likvidumo ir apyvartos duomenys**, sandorių kaštų modelis, lyginamieji indeksai (IWM, SPY).
- **Švarus kontrolinis rinkinys:** 2022 m. kohorta (rezultatas žinomas nuo 2025-12) dar niekur nenaudota.

---

## J. REKOMENDUOJAMI PATOBULINIMAI (neįgyvendinti – tik rekomendacijos)

1. Visas metrikas skaičiuoti su **3 m. embargo** walk-forward (mokymas tik iš kohortų t ≤ T−3). Kalibraciją – tik iš embargo OOS.
2. Atkurti **istorinę visatą** ir modeliuoti išbrauktų įmonių baigtis bent jautrumo intervalais. Pavyzdžiui: nustojo teikti ataskaitas ir nebuvo įsigyta → −100 %, įsigyta → paskutinė žinoma kaina. Pateikti rezultatų ribas.
3. Kiekvieną modelį lyginti su **„tik dydis“ taisykle** ir paprastais faktorių modeliais. Rodyti tik tai, kas duoda papildomos vertės.
4. Užfiksuoti `random_state` ir priklausomybių versijas. Rezultatus rodyti kaip vidurkį ± standartinį nuokrypį per kelis paleidimus.
5. Iki ištaisymo **pataisyti tekstus svetainėje ir Telegram** (`radar.js:80, 83, 85, 110`, `mb_run.py:260`): pašalinti „nematė“, rodyti pasikliautinuosius intervalus, nerodyti % tikimybių kaip kalibruotų.

---

## 8. PRIORITETŲ PLANAS

**1 PRIORITETAS – kritinės problemos (be jų rezultatai nepatikimi)**
1. Embargo walk-forward vietoje `mb_model.py:57` padalijimų; embargo ir `fit_final` kalibracijai.
2. Istorinė visata: įtraukti visas tuo metu ataskaitas teikusias Nasdaq/NYSE įmones. Išbrauktoms – baigties taisyklė ir jautrumo analizė.
3. Vieną kartą įvertinti užšaldytą modelį su **2022 m. kohorta**, mokant tik iš ≤ 2019 m. kohortų. Iš anksto užrašyti, kas laikoma sėkme.
4. `random_state` ir fiksuotos versijos; rezultatų registras (JSON kiekvienam paleidimui).
5. Iki tol svetainėje ir Telegram rodyti perspėjimą, o ne „tikrinta su nematytais metais“ ir tikimybių procentus.

**2 PRIORITETAS – duomenų kokybė**
1. Nepakoreguotos kainos kapitalizacijai (D3).
2. Akcijų skaičius visoms klasėms; ketvirtiniai pjūviai vietoj metinių (4× daugiau stebėjimų).
3. SIC sektoriai, likvidumo filtras (vidutinė apyvarta), delisting grąžos.
4. Išsaugoti XBRL žymų istoriją, kad aukštesnio prioriteto žyma neištrintų ankstesnės reikšmės (D5).

**3 PRIORITETAS – nauji požymiai**
Skola / grynieji (jau surinkta), insiderių pirkimai (Form 4), institucinė nuosavybė (13F), pelno staigmenos ir prognozių pokyčiai, Piotroski F, kaupimai, supirkimai, kintamumas, 6 mėn. momentumas, IPO amžius, sektoriaus santykiniai rodikliai, rinkos režimas.

**4 PRIORITETAS – modelio architektūra**
Ranžavimo tikslo funkcija (pvz., LambdaRank) vietoj klasifikacijos; monotoniškumo apribojimai; sektoriui neutralus ranžavimas; kalibracija pagal režimą (bazinio dažnio korekcija); ansambliai. **Tik po 1 prioriteto.**

**5 PRIORITETAS – testavimo patikimumas**
Purged/embargoed CV (López de Prado); blokinis bootstrap pagal metus pasikliautiniesiems intervalams; portfelio simuliacija su kaštais ir likvidumu prieš IWM/SPY; keli horizontai (1, 3, 5 m.); visų paleidimų registras (be „geriausio“ rinkimosi); nepriklausoma peržiūra.

---

## KAS NEPAVYKO PATIKRINTI

- Pasiskirstymas pagal **sektorius**: sektorių duomenų sistemoje nėra.
- Tikslus **bankrutavusių ir įsigytų** įmonių skaičius: duomenyse nėra bankroto ar susijungimo požymio.
- Išbrauktų įmonių **grąžos**: Yahoo jų neturi, todėl išgyvenusiųjų šališkumo poveikio AUC **kiekybiškai įvertinti nepavyko**.
- Svetainėje rodomų dabartinių kandidatų tikimybės (užšifruotas failas, ne šio audito apimtis).
- Deklaruoti 19,3 % / 13,8 % sutampa su paleidimu `47302768656`, bet tiksliai to paties atsitiktinio rezultato atkurti neįmanoma (D9).

---

## AR DABARTINIU 0,65 AUC GALIMA PASITIKĖTI?

**Ne.**

1. **Tai nėra švarus įvertis.** Dėl persidengiančių 3 metų rezultatų langų modelis „matė“ testo laikotarpio kainų judėjimą. Pašalinus šį nutekėjimo kanalą, tas pats modelis su tais pačiais parametrais pasiekia **AUC 0,61** (GBM) arba **0,63** (logit), o Top 30 – **14,7 %** (95 % PI 9,9–21,2 %), ne 19,3 %.
2. **Net 0,61–0,63 nėra pranašumas.** Paprasta taisyklė „rinkis mažiausias įmones“ tuose pačiuose duomenyse pasiekia **AUC 0,634**. Įrodymo, kad modelis prideda vertės virš dydžio efekto, šiuo metu nėra.
3. **Visi skaičiai apskaičiuoti tik iš išgyvenusių įmonių.** Teste nėra 63,6 % (viršutinė riba) 2012–2016 m. ataskaitas teikusių įmonių. Žlugusios mažos įmonės, kurias modelis linkęs rinktis, neįtrauktos. Realus rezultatas tikėtinai dar prastesnis. Kiek – be išbrauktų įmonių duomenų įvertinti nepavyko.
4. **Rezultatas nestabilus.**
   - Jį lemia viena kohorta: 2017 m. Top 30 pataikė 56,7 %, kitais metais – 10,8 %.
   - AUC su laiku mažėja: nuo 0,83 (2017 m.) iki 0,56 (2021 m.).
   - Kiekvienas paleidimas duoda kitokį skaičių (0,643–0,654).
5. **Tikimybės nekalibruotos.** Procentai, rodomi vartotojui, nėra tikros tikimybės.

**Sąžininga dabartinės būklės formuluotė:** modelis su išgyvenusiomis JAV įmonėmis 2017–2021 m. atskiria būsimas 3× akcijas šiek tiek geriau nei atsitiktinai (AUC ~0,61–0,63 be nutekėjimo). Taip yra daugiausia todėl, kad renkasi mažas įmones. Įrodymų, kad jis geresnis už paprastą dydžio taisyklę arba kad tai veiks ateityje, kol kas nėra. Prieš tolesnį modelio tobulinimą reikia įgyvendinti 1 prioriteto darbus.

---

### Priedas: audito įrodymų šaltiniai
- Audito skriptas: `signal-bot/audit/audit_run.py` (šaka `audit`). Jis tik matuoja ir importuoja `mb_data`, `mb_score`, `mb_model`, `mb_run` be pakeitimų.
- Paleidimas: GitHub Actions `47341179794` („Modelio auditas“), trukmė 589 s, žurnale – pilnas JSON (`AUDIT_JSON`).
- Palyginimo paleidimai: radar.yml `47302768656` (deklaruoti skaičiai) ir `47334919516` (tie patys duomenys, kitas rezultatas).
- Aplinka: Python 3.12.16, scikit-learn 1.9.1, pandas 3.1.2; SEC `companyfacts.zip` 1,43 GB (2026-12-04).
