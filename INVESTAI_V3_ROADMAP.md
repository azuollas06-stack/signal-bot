# InvestAI V3 – kelių žemėlapis

Prioritetai surikiuoti pagal tai, kiek kiekvienas žingsnis gali pakeisti **išvadą** (ar modelis turi pranašumą), o ne pagal tai, kiek jis pagerintų AUC. AUC 0,70 vaikytis neplanuojama.

## 0. Faktai, nuo kurių pradedama

- Didžiausia neišspręsta problema – **išbrauktų įmonių kainos**. Nemokamas šaltinis (Yahoo) jų beveik neturi, todėl dalis istorinių kohortų lieka be rezultato. Jautrumo analizė (`delisted_sensitivity.py`) parodo, kiek išvados priklauso nuo prielaidų apie šias įmones; tai **scenarijai, ne faktai**.
- 2022 m. holdout'as užšaldytas ir V3 nenaudojamas.
- Tikri prospektyvūs įrodymai atsiras tik 2027–2029 m. (žr. `future_validation_protocol.md`).

## 1. Duomenys (didžiausias poveikis)

| # | Darbas | Kodėl | Kaina | Sprendimo kriterijus |
|---|---|---|---|---|
| 1.1 | **EODHD „EOD Historical Data – All World“** prenumerata 1 mėn., vienkartinis išbrauktų JAV įmonių kainų atsisiuntimas į repo talpyklą (tik rezultatų skaičiavimui, ne viešinimui) | Turi išbrauktų JAV akcijų istoriją su split'ais ir dividendais; kaina telpa į ~20 € biudžetą | ~20 $ vienkartinai | Jei padengimas pakyla > 90 %, jautrumo scenarijai keičiami faktiniais rezultatais ir visa validacija perskaičiuojama. |
| 1.2 | Atsarginis variantas: Sharadar (Nasdaq Data Link) | Laikomas švariausiu be išlikimo šališkumo, bet brangesnis | 39 $/mėn. arba metinis | Tik jei 1.1 padengimas < 80 %. |
| 1.3 | Tiingo `supported_tickers` metaduomenys (nemokami) | Kryžminis tikrinimas, kurie tikeriai buvo perpanaudoti | 0 € | Naudoti `delisted_data_audit.py`. |
| 1.4 | SEC `Financial Statement Data Sets` ketvirtiniai archyvai | Antras XBRL šaltinis `filed` datoms patikrinti | 0 € | Neatitikimų dalis < 1 %. |

## 2. Validavimas

1. Po 1.1 – perskaičiuoti visą V3 validaciją tik su faktiniais duomenimis. Išvadą skelbti nepriklausomai nuo to, ar ji geresnė, ar blogesnė.
2. 2027-01: pirmasis 2023-12-31 kohortos (3×/36 mėn.) vertinimas pagal protokolą.
3. Kas mėnesį – `live` snapshot'as (jau automatizuota). Snapshot'ai niekada neperrašomi.

## 3. Modelis (tik jei 1–2 parodo pranašumą)

- Jei pranašumas prieš dydžio taisyklę **nepasitvirtina** – modelio nekomplikuoti. Svetainė toliau rodo reitingą kaip „idėjų sąrašą“, o pagrindinis rodiklis – komponentų balai (augimas, sveikata, vertinimas ir t. t.), kurie yra aiškūs ir patikrinami.
- Jei pasitvirtina – tik tada svarstyti: dydžiui neutralų mokymą (tikslas – laimėti prieš dydį, ne prieš atsitiktinumą), sektorių normalizavimą, monotoniškumo apribojimus.
- Tikimybių nerodyti, kol kalibracija nepasitvirtins bent dviejose ateities kohortose.

## 4. Produktas

- Svetainė: V3 kortelės (PR investai #8). Ateityje – filtras „tik pelningos“, „tik grynųjų pakanka > 2 m.“.
- Telegram: savaitinis V3 sąrašas tik su įjungtu `V3_TELEGRAM=1`; senas pranešimas automatiškai praleidžiamas, kai V3 šviežias.
- Ateities kohortų rezultatų lentelė svetainėje (kai atsiras pirmieji pilni rezultatai).

## 5. Rizikos, kurių pašalinti neįmanoma

- **Ateitis nėra praeitis.** Net statistiškai patvirtintas istorinis pranašumas gali išnykti (režimo pokytis, palūkanos, mažų įmonių rinkos struktūra).
- **Maža teigiamų atvejų imtis.** 10× per 5 m. įvyksta retai, todėl CI platūs; išvados apie 10× bus silpnos dar ilgai.
- **Modelio dizainas paveiktas istorijos.** Visi požymiai ir taisyklės sukurti jau matant 2012–2022 m.; tik `live` snapshot'ai nuo to visiškai apsaugoti.
- **Likvidumas ir kaštai.** Mažiausios įmonės, kuriose dažniausiai būna multibagger'iai, turi didžiausius spread'us; realus rezultatas gali būti blogesnis nei modeliuotas.
- **Duomenų klaidos šaltinyje.** SEC XBRL turi klaidingų žymų ir mastelio klaidų; V3 jas žymi, bet ne visas gali aptikti.
