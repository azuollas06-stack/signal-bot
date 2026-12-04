# INVESTAI V2 – ĮGYVENDINIMO ATASKAITA (DATA & VALIDATION REBUILD)

**Data:** 2026-12-04 · **Šaka:** `investai-v2-data-validation` (signal-bot) ir `v2-honest` (investai svetainė)
**Paleidimai:** GitHub Actions `47350661831` (walk-forward) ir `47352863373` (walk-forward ir vienkartinis 2022 m. holdout).
**Galutinė duomenų versija:** `e4f9cb507f54bffe-3a6189f9` · **Konfigūracija:** `704c070d3536354c`

Skaičiai šioje ataskaitoje paimti iš automatiškai sugeneruotų failų:
- `INVESTAI_V2_VALIDATION_RESULTS.md`
- `INVESTAI_V2_DATA_QUALITY.md`
- `INVESTAI_V2_EXPERIMENT_LOG.json`

---

## 0. Santrauka

**Pagrindinė išvada.** Patikimas testavimo pagrindas sukurtas, bet jis parodė, kad **dabartinis modelis neprideda įrodytos vertės, palyginti su paprasta taisykle „rinkis mažiausias įmones“.**

**Walk-forward 2017–2021 su 3 m. embargo:**

| Modelis | AUC | Top 30 dalis, pakilusi 3× |
|---|---|---|
| GBM | 0,618 | 10,0 % (95 % PI 6,2–15,8 %) |
| Logistinė regresija | 0,621 | 12,0 % |
| Tik kapitalizacija | 0,625 | 8,0 % |
| Atsitiktinė atranka | 0,497 | vidutiniškai 6,3 % |

**2022 m. holdout** (iš anksto užregistruotas, paleistas vieną kartą):
- GBM AUC 0,620, logistinė regresija 0,636, tik dydis 0,599.
- GBM Top 30 – 20,0 % (PI 9,5–37,3 %), bazė 8,7 %.
- Iš anksto užregistruotos taisyklės: **pranašumas prieš dydžio taisyklę neįrodytas.**
  - AUC skirtumo 95 % PI: −0,017…0,061.
  - Top 30 tikslumas (20,0 %) nepranoko atsitiktinės atrankos 97,5-ojo procentilio (20,0 %).

**Kas pasikeitė, palyginti su senąja versija:**
- Senoji metodika su v2 duomenimis duoda AUC 0,652 ir Top 30 23,3 %. Su embargo – 0,618 ir 10,0 %. Taip patvirtinta, kad ankstesni 0,65 / 19,3 % buvo išpūsti duomenų nutekėjimo.
- Tikimybės kalibruotos tik iš ankstesnių duomenų ir patikrintos. Jos **nepatikimos**: 2020 ir 2021 m. Brier skill score neigiamas. Todėl svetainėje ir Telegram dabar rodomas **reitingo balas**, o ne tikimybė.
- Modelis dabar deterministinis: du mokymai su tais pačiais duomenimis duoda identiškas prognozes (`max_abs_diff = 0,0`).
- Kiekvienas paleidimas užregistruotas su duomenų versija, parametrais ir laikotarpiais.

**Didžiausias likęs apribojimas – kainos.** SEC duomenimis atkurta tikra istorinė visata: 9 987 įmonės, kurios 2012–2022 m. buvo JAV nacionalinėje biržoje, su išėjimo tipais. Bet nemokamų kainų turime tik toms įmonėms, kurios vis dar prekiaujamos. Todėl įvertinimo eilutėse:
- 98,6 % vis dar yra senojoje visatoje;
- nė viena įmonė su kaina nebuvo išbraukta per 3 metų laikotarpį.

Išgyvenusiųjų šališkumas **neišspręstas, tik išmatuotas.** Jautrumo analizė rodo, kad tinkamos įmonės be kainų sudaro 4,5–10,4 % kiekvienų metų visatos. Įtraukus jas pagal skirtingus scenarijus, AUC svyruoja nuo 0,607 iki 0,646.

---

## 1. Kodo auditas prieš pakeitimus

Esama architektūra aprašyta `INVESTAI_AUDIT_REPORT.md` (šaka `audit`). Joje nustatytos problemos ir kaip v2 jas sprendžia:

| Audito problema | v2 sprendimas | Būsena |
|---|---|---|
| D1 Visata – tik šiandien listinguojamos įmonės | `v2/universe.py`: istoriniai listingo intervalai iš SEC Submissions | ✅ Visata atkurta. ⚠️ Kainos išbrauktoms įmonėms nepasiekiamos |
| D2 Persidengiantys 3 m. langai | `v2/validate.py`: mokymas kohortomis t ≤ Y−3 + `guards.split_is_clean` | ✅ |
| D3 Kapitalizacija iš dividendais pakoreguotos kainos | `v2/prices.py`: `close` (tik skaidymai) kapitalizacijai, `adjclose` tik grąžai | ✅ |
| D4 Modelis pasirinktas pagal testą | `mb_run.py`: GBM pasirenkamas iš anksto; holdout – pagal protokolą | ✅ |
| D5 Aukštesnio prioriteto XBRL žyma ištrina ankstesnę reikšmę | Rasta, kad 2017-12-31 tai realiai pasendina duomenis (žr. 6 sk.) | ⚠️ Neištaisyta (paaiškinta) |
| D9 Nėra `random_state` | `mb_model.py`: `random_state=42`; atkuriamumo apsaugos testas | ✅ |
| Nekalibruotos tikimybės | Platt kalibracija tik iš ankstesnių OOS; tikimybių nerodoma | ✅ |
| Klaidinantys teiginiai svetainėje ir Telegram | `radar.js`, `mb_run.publish` | ✅ |

Senoji sistema išsaugota. `mb_data.py`, `mb_score.py` ir `radar.yml` nepakeisti. Pakeitimai buvo daromi tik šiuose failuose:
- `mb_model.py`: pridėtas `random_state`.
- `mb_run.py`: reitingo balas vietoj tikimybės, modelis pasirenkamas iš anksto, nauji Telegram tekstai, į svetainės duomenis įdedama v2 patikra.

Abiejuose v2 paleidimuose senasis `mb_run.py --limit 150` baigėsi sėkmingai (išėjimo kodas 0).

## 2. Kas sukurta (failai)

| Failas | Paskirtis |
|---|---|
| `v2/settings.py` | Iš anksto užfiksuoti nustatymai: seed 42, embargo 3 m., metai, filtrai |
| `v2/sources.py` | SEC atsisiuntimai, SHA-256 manifestas, duomenų versijos ID |
| `v2/universe.py` | Listingo intervalai (8-A12B → 25 / 25-NSE / 15-12B) ir išėjimo tipai |
| `v2/prices.py` | Kainos, dividendai, skaidymai atskirai; faktinė kaina; pilnų langų tikrinimas |
| `v2/dataset.py` | Kohortų eilutės (požymiai skaičiuojami esama `mb_score.features`), tikslai, ketvirtinių pjūvių įvertinimas |
| `v2/validate.py` | Embargo walk-forward, palyginimai, bootstrap, kalibracija, jautrumo analizė, holdout |
| `v2/guards.py` | 12 automatinių testų, kurie nepavykę sustabdo paleidimą |
| `v2/registry.py` | Aplinka (`pip freeze`), parametrai, konfigūracijos maiša, eksperimentų žurnalas |
| `v2/report.py` | Automatinės ataskaitos ir grafikai (`docs/v2/`) |
| `v2/run_v2.py` | Visas paleidimas |
| `v2/holdout_protocol.json` | Iš anksto užregistruotas 2022 m. testas |
| `tests/test_v2.py` | 15 automatinių testų su sintetiniais duomenimis, paleidžiami prieš kiekvieną paleidimą |
| `requirements-v2.txt` | Užfiksuotos versijos: numpy 2.5.3, pandas 3.1.2, scikit-learn 1.9.1, yfinance 1.8.0 ir kt. |
| `.github/workflows/v2.yml` | CI: testai → v2 → senosios sistemos testas → rezultatų įrašymas |
| `public/model_validation.json` | Agreguota santrauka svetainei |

## 3. Prioritetas 1 – walk-forward su embargo

- Testo metams Y mokymo kohortos yra t ≤ Y−3, t. y. jų 36 mėn. rezultatas pasibaigė iki Y-12-31. Pavyzdžiui: testas 2020 → mokymas 2012–2017. Visi 7 padalijimai praėjo apsaugos testą (`max_train_label_end ≤ testo data`).
- **Purging:** nė vienos mokymo eilutės rezultato langas nepersidengia su testo langu (tai tikrina `guards.split_is_clean`).
- **Atskyrimas:**
  - mokymas: t ≤ Y−3;
  - validavimas: tik kalibracijai, ankstesnių kohortų OOS prognozės (2015–2016 – tik kalibracijai);
  - testas: 2017–2021;
  - galutinis holdout: 2022 m.
  - Hiperparametrai nebuvo derinami.
- **Tos pačios įmonės:** 73–82 % testo įmonių buvo ir mokyme (`company_overlap`). Su embargo tai nebėra nutekėjimas, nes jų rezultatų langai nepersidengia. Tačiau papildomas „group-purged“ variantas (mokyme nėra testo metų įmonių) davė AUC 0,503 ir Top 30 – 0 %. Šis skaičius pagrįstas tik 2021 m. (2 271 eilutė), nes kitiems metams neliko pakankamai mokymo duomenų. Todėl jis tik orientacinis. Vis dėlto jis rodo, kad modelio signalas, kiek jo yra, priklauso nuo pasikartojančių įmonių savybių.

## 4. Prioritetas 2 – istorinė visata

**Šaltinis:** SEC `submissions.zip` (1,58 GB) ir `companyfacts.zip` (1,43 GB). Abu atsisiųsti 2026-12-04, jų SHA-256 įrašyti manifeste.

| | Skaičius |
|---|---|
| CIK, turinčių XBRL ataskaitas | 20 636 |
| Kada nors listinguotos nacionalinėje biržoje | 12 249 |
| Aktualios 2012–2022 m. | 9 987 |
| Biržoje tam tikrais metais (PIT) | 5 084 (2012) – 6 636 (2021) |

**Dabartinė būsena:**

| Būsena | Įmonių |
|---|---|
| Aktyvi biržoje | 4 572 |
| Įsigyta | 2 302 |
| Išbraukta (kita priežastis) | 1 168 |
| Aktyvi ne biržoje (vis dar teikia ataskaitas) | 1 148 |
| Bankrutavusi | 409 |
| Tapo privačia | 305 |
| Nežinoma | 83 |

Uždarytų listingo intervalų išėjimo tipai:

| Išėjimo tipas | Intervalų |
|---|---|
| Išbraukta (kita priežastis) | 3 980 |
| Įsigyta | 2 966 |
| Bankrutavo | 548 |
| Tapo privačia | 371 |
| Nežinoma | 261 |

**Klasifikavimo taisyklės:**

| Tipas | Kas laikoma įrodymu |
|---|---|
| Bankrotas | Tik 8-K 1.03 punktas ±18 mėn. aplink išbraukimą |
| Įsigijimas | 8-K 5.01, DEFM14A / PREM14A, SC TO-T, SC 14D9 |
| Tapo privačia | SC 13E3 |
| Išbraukta (kita priežastis) | Yra 25 / 25-NSE / 15-12B, bet nėra kitų įrodymų |
| Nežinoma | Nėra išbraukimo dokumento; pabaiga = paskutinė ataskaita + 120 d. |

Įmonė, nustojusi teikti ataskaitas, **nelaikoma bankrutavusia**, ir −100 % grąža niekam nepriskiriama.

**Patikra:** iš 1 481 įmonės, kurių listingo pradžia nustatyta pagal 8-A12B po 2012 m., 77,8 % pirmąjį Yahoo kainos mėnesį turi per 92 d. nuo tos datos (mediana – 20 d.).

**Apribojimai:**
1. Istoriškai biržos pavadinimo SEC neturi, todėl visata – visos JAV nacionalinės biržos (Nasdaq, NYSE, NYSE American ir kt.), o ne tik Nasdaq/NYSE.
2. 3 433 intervalų pradžia **numanoma**. Tai įmonės, listinguotos iki elektroninio EDGAR (nėra 8-A12B); pradžia laikoma jų pirmoji EDGAR ataskaita.
3. **Kainos išbrauktoms įmonėms nepasiekiamos.** Yahoo turi tik dabartinius tickerius, o mokami šaltiniai (CRSP, Sharadar, Norgate) neprijungti. Senų tickerių neieškojau tyčia: Yahoo tą patį tickerį gali būti priskyręs **kitai** įmonei, o tai būtų duomenų falsifikavimas.

   Todėl visos išbrauktos įmonės lieka „be kainos“. Jų grąžos pažymėtos kaip nežinomos ir naudojamos tik jautrumo analizėje, kur scenarijai S1 / S2 / S3 nėra faktai.

## 5. Prioritetas 3 – kainos

- **Kapitalizacija:**
  - imama Yahoo `Close` (pakoreguota tik skaidymams);
  - padauginama iš visų vėlesnių skaidymų = faktinė to meto kaina;
  - ši kaina dauginama iš to meto akcijų skaičiaus (SEC dei).
- **Dividendai** naudojami tik grąžai (`adjclose`). Kaina, dividendai, skaidymai ir apyvarta saugomi atskirai.
- **Patikra su žinomais faktais ✅:** 2016-12 faktinės kainos – AAPL 115,82 $, NVDA 106,74 $, KO 41,46 $.
- **Datų suderinimas ✅:** 2016-12 mėnesio eilutė = paskutinės gruodžio prekybos dienos uždarymas (AAPL, MSFT, KO, JPM). Nebaigtas mėnuo pašalinamas.
- **Senosios versijos iškraipymas buvo didelis:** 2012 m. dividendais pakoreguota kaina buvo medianiškai 12,7 % mažesnė (santykis 0,873), o 10 % akcijų – bent 42 % mažesnė (santykis 0,578 ar mažiau).
- **Klasės ir tickeriai:**
  - 454 CIK turi kelias biržoje listinguotas klases;
  - pasirenkama pirmoji nacionalinės biržos klasė (SEC eilės tvarka);
  - 213 CIK kainų istorija prasideda > 2 m. po listingo. Tai galimas tickerio pasikeitimas; tokie atvejai tais metais laikomi „be kainos“.

## 6. Prioritetas 4 – infrastruktūra

**Kas įgyvendinta:**
- SIC sektoriai (9 485 iš 9 987 CIK).
- Istorinė būsena.
- Versijų registras (manifestas + `data_version`).
- Šaltinių atnaujinimo datos (Last-Modified).
- Kokybės ir trūkstamų duomenų ataskaitos (`INVESTAI_V2_DATA_QUALITY.md`).
- Unikalumas pagal CIK.
- Validavimo testai.

**Ar pereiti prie ketvirtinių pjūvių: kol kas NE.** Dažniausiai 62–73 % įmonių turi šviežius (≤ 135 d.) duomenis visais ketvirčiais, t. y. ketvirtiniai pjūviai iš esmės įmanomi. Bet nuo **2017 m. I ketv. iki 2018 m. II ketv.** šviežių TTM duomenų dalis krenta iki 26–44 %, o 2017-12-31 duomenų amžiaus mediana – 184 d. (įprastai 92 d.).

**Priežastis – audito problema D5:**
- 2018 m. įmonės perėjo prie naujos pajamų žymos (ASC 606).
- `mb_data._collect` tada pakeičia 2017 m. reikšmes jų vėlesniu pateikimu.
- Todėl 2017-12-31 dalis tuo metu jau paskelbtų duomenų laikoma „nežinoma“.

Tai **ne** ateities duomenų naudojimas, o pasenę duomenys vienai kohortai.

Ištaisyti nusprendžiau **ne dabar**: 2022 m. holdout jau įvykdytas, o duomenų pakeitimas pakeistų mokymo duomenis. Tai pirmas darbas kitame etape (žr. 12 sk.). Po pataisymo holdout rezultatas turi būti žymimas kaip „post-hoc“.

## 7. Prioritetas 5 – atkuriamumas

- `random_state=42`. Apsaugos testas `reproducible`: du GBM mokymai → identiškos prognozės.
- Versijos užfiksuotos `requirements-v2.txt`; kiekvieno paleidimo `pip freeze` saugomas žurnale.
- **Žurnale** (`INVESTAI_V2_EXPERIMENT_LOG.json`) kiekvienam paleidimui saugoma:
  - duomenų versija ir manifestas;
  - visi modelio parametrai;
  - konfigūracijos maiša;
  - mokymo ir testo laikotarpiai;
  - požymiai;
  - apsaugos testų rezultatai;
  - metrikos.
- **Pastebėjimas:** du paleidimai su tais pačiais SEC failais turėjo skirtingą kainų versiją. Yahoo kartą grąžino 3 769, kitą kartą 3 767 tickerius (`ff08c5e3` → `3a6189f9`). Metrikos skyrėsi tik 4-uoju skaitmeniu po kablelio (GBM AUC 0,6179 → 0,6180).

  Modelis duomenims deterministinis, bet Yahoo – ne. Visiškam atkuriamumui reikia saugoti kainų failą: jis saugomas kaip Actions artefaktas 30 d.

## 8. Prioritetas 6 – 2022 m. holdout

- Protokolas užregistruotas atskiru commit'u (`8ea0c36`, `[skip ci]`) **prieš** paleidimą (`72d006a`). SHA `7da7e448a76bd3f9`.
- Apsaugos testas neleidžia paleisti holdout su pakeistu protokolu ar konfigūracija.
- Mokymas – kohortos ≤ 2019 (pagrindinis variantas); papildomai – ≤ 2016 (griežtas). Požymiai – tik duomenys iki 2022-12-31.

| Modelis (pagrindinis variantas) | AUC | AUC dydžio viduje | P@10 | P@30 (95 % PI) |
|---|---|---|---|---|
| GBM | 0,620 | 0,583 | 30 % | 20,0 % (9,5–37,3 %) |
| Logistinė regresija | 0,636 | 0,606 | 30 % | 13,3 % |
| Tik dydis | 0,599 | 0,495 | 20 % | 13,3 % |
| Atsitiktinė | 0,482 | 0,482 | 10 % | 3,3 % (atsitiktinės atrankos vidurkis – 8,7 %) |

- **Portfelio grąža per 3 m.** (vienodi svoriai, be kaštų, 1,00 = 0 %):

  | Portfelis | Grąžos daugiklis |
  |---|---|
  | GBM Top 30 | 2,04 |
  | Tik dydis | 1,57 |
  | Visos akcijos (vienodi svoriai) | 1,55 |
  | IWM | 1,47 |
  | SPY | 1,85 |

  Tai **vienų metų, 30 akcijų** rezultatas, statistiškai neįrodantis pranašumo.
- **Pagal dydį ir sektorių:** visi skaičiai yra `INVESTAI_V2_VALIDATION_RESULTS.md` 5 skyriuje. Kai kurios grupės mažos (n < 60), todėl jų AUC labai triukšmingas.
- **Sprendimas pagal iš anksto užregistruotas taisykles:** modelis **neprideda įrodytos vertės** virš dydžio efekto, ir tikimybės **nerodomos**.
- **Nepriklausomumo apribojimai:**
  - modelis sukurtas matant 2017–2021 m. rezultatus;
  - kūrėjas turi bendrų žinių apie 2023–2025 m. rinką;
  - testas atliktas tik su išlikusiomis įmonėmis.

## 9. Privalomi palyginimai

Visi palyginimai yra `INVESTAI_V2_VALIDATION_RESULTS.md`:

| Palyginimas | Kur rasti |
|---|---|
| Atsitiktinė atranka | 2 000 imčių pasiskirstymas |
| Tik kapitalizacija | Atskiras modelis lentelėse |
| Logistinė regresija | Atskiras modelis lentelėse |
| GBM | Atskiras modelis lentelėse |
| Vienodo svorio rinka | Visos tos kohortos akcijos |
| IWM ir SPY | 3 m. bendra grąža |

Pagrindinis papildomos vertės matas – **AUC dydžio kvintilių viduje**: GBM – 0,582 (walk-forward) ir 0,583 (holdout), dydžio taisyklė – ~0,49.

- **Ką tai rodo:** kai įmonės panašaus dydžio, modelis jas atskiria šiek tiek geriau nei atsitiktinai.
- **Ko tai neįrodo:** bendras AUC nėra didesnis už paprastos dydžio taisyklės, o Top 30 skirtumas statistiškai nereikšmingas.
- **Portfelio grąža walk-forward** (vidutinis 3 m. daugiklis):

  | Portfelis | Daugiklis |
  |---|---|
  | GBM Top 30 | 1,42 |
  | Tik dydis | 1,50 |
  | Visos akcijos (EW) | 1,42 |
  | IWM | 1,25 |
  | SPY | 1,47 |

## 10. Kalibracija

- Platt kalibracija kiekvieniems testo metams taikoma tik iš ankstesnių OOS kohortų (c ≤ Y−3).
- 2017 m. kalibruoti neįmanoma, nes nėra ankstesnių OOS duomenų.
- **GBM BSS pagal metus:** 2018 m. 0,020, 2019 m. 0,012, 2020 m. **−0,043**, 2021 m. **−0,130**.
- Bazinis dažnis tarp režimų kinta nuo 3,3 % iki 12,8 %. Todėl tikimybės nėra stabilios.
- Patikimumo diagrama: `docs/v2/reliability_walk_forward.png`.
- **Išvada:** rodomas tik reitingo balas (procentilis 0–100), aiškiai pažymėtas „ne tikimybė“.

## 11. Automatiniai testai (stabdantys paleidimą)

| Reikalavimas | Testas | Rezultatas |
|---|---|---|
| Ateities duomenų naudojimas | `point_in_time` (400 eilučių perskaičiuota tik su filed ≤ t), `price_index_before_t`, `price_not_future` | ✅ 0 skirtumų |
| Mokymo ir testo persidengimas | `split_is_clean` (kiekvienam padalijimui) | ✅ |
| Nepasibaigę rezultatų langai | `label_windows_closed` | ✅ 0 |
| Dubliuoti įrašai | `no_duplicates` (CIK + t) | ✅ 0 |
| Trūksta svarbių duomenų | `missing_critical` (≥ 500 eilučių kasmet, kapitalizacija / kaina be spragų) | ✅ |
| Nežinoma duomenų versija | `data_version_known` (SHA-256 visiems šaltiniams) | ✅ |
| Neatkuriamas paleidimas | `reproducible` | ✅ |
| Skaidymų tvarkymas | `price_reference` (AAPL / NVDA / KO) | ✅ |
| Datų suderinimas | `monthly_alignment` | ✅ |
| Holdout taisyklės | `holdout_protocol` | ✅ |

Taip pat `tests/test_v2.py` – 15 testų su sintetiniais duomenimis (bankrotas tik su įrodymu, warrant'ų išbraukimas, perėjimas iš OTC į biržą, skaidymai, langų pilnumas, embargo ir kt.). Jie paleidžiami prieš kiekvieną v2 paleidimą.

## 12. Svetainė ir Telegram

| Kur | Kas pakeista |
|---|---|
| `investai/assets/radar.js` (šaka `v2-honest`) | Pašalintas teiginys „modelis buvo tikrinamas su metais, kurių jis nematė“. Rodomas balas (vieta reitinge), o ne „% tikimybė“. Patikros kortelė: embargo rezultatai, palyginimas su dydžio taisykle ir atsitiktine atranka, 2022 m. holdout, duomenų apribojimai. Teiginys „kiek prastesni“ pakeistas aiškiu įspėjimu apie išgyvenusiųjų šališkumą |
| `mb_run.py` | Telegram be „nematytų metų“; rodomi AUC prieš dydžio taisyklę ir sprendimas; „balas 97/100“ vietoj „35 %“ |
| Dizainas | Išsaugotas (išbandyta telefono ekrane) |

## 13. Apribojimai (visi)

1. Išbrauktų įmonių kainų nėra, todėl pagrindinis vertinimas apima tik išlikusias įmones (98,6 % eilučių – senosios visatos įmonės). Poveikis tik apribotas scenarijais.
2. Biržos pavadinimas istoriškai nežinomas. 3 433 listingo pradžios numanomos. 327 pabaigos apytikslės.
3. D5: 2017-12-31 kohortos finansiniai duomenys dalinai pasenę.
4. Yahoo atsakymai nedeterministiniai (±2 tickeriai), todėl kainų failas saugomas kaip artefaktas.
5. Visos kohortos – gruodžio 31 d. Testo metų tik 5, o holdout – 1, todėl pasikliautinieji intervalai platūs. Bootstrap metų viduje neįvertina bendrų rinkos šokų.
6. 2022 m. holdout nėra visiškai „aklas“ (žr. 8 sk.). 5 m. rodikliai 2022 m. kohortai bus žinomi tik 2027 m.
7. Sektorius – dabartinis SIC (ne istorinis).
8. Sandorių kaštai ir likvidumas portfelio palyginime neįvertinti.

## 14. Kiti žingsniai (prioriteto tvarka)

1. **Ištaisyti D5** (kiekvienam laikotarpiui imti anksčiausiai pateiktą reikšmę iš visų žymų), perskaičiuoti walk-forward. Holdout pažymėti kaip „post-hoc“.
2. **Išbrauktų įmonių kainos:**
   - prijungti mokamą šaltinį (pvz., Sharadar ~ 30–50 $/mėn.);
   - arba vartotojui priimti, kad vertinimas galioja tik išlikusioms įmonėms.
3. **Tik tada – požymiai:**
   - skola / grynieji (jau renkami, bet nenaudojami);
   - insiderių pirkimai, institucinė nuosavybė, pelno staigmenos, likvidumas.
4. **Modelio tobulinimas** – tik pagal walk-forward rezultatus. Holdout jau įvykdytas, todėl kitam švariam testui reikės **2023 m. kohortos** (rezultatas žinomas nuo 2027-01).
