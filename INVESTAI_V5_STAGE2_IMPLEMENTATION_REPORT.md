# InvestAI V5 – 2 etapas: kiekybinio variklio įgyvendinimas

Paleidimas: 2026-12-05T12:20:21+00:00 · duomenų versija `v5s2-v4-d01cd16b41ff42ff-35f2f083` · kodas `59985ac` · būsena **ok**

## Santrauka (faktai)

- **r2x36** – Grąža ≥ 2× per 36 mėn.: pranašumas prieš baseline **NEĮRODYTAS (pirminis: size, stipriausias: valuation)**.
- **r5x60** – Grąža ≥ 5× per 60 mėn.: pranašumas prieš baseline **NEĮRODYTAS (pirminis: size, stipriausias: volatility)**.
- **r10x84** – Grąža ≥ 10× per 84 mėn.: pranašumas prieš baseline **nevertinta**.
- **severe36** – Sunkus nuostolis: ≤ 0,2× per 36 mėn.: pranašumas prieš baseline **ĮRODYTAS (hgb; prieš volatility)**.
- **bk36** – Bankrotas per 36 mėn.: pranašumas prieš baseline **ĮRODYTAS (hgb, l1; prieš runway_rule ir size)**. Atskirai grupėje „be kainų“ modelis hgb taip pat lenkia baseline (aprašomai, be PI). Grupėje „su kainomis“ per mažai teigiamų (< 10) – nevertinta (įmonės su kainomis beveik nebankrutuoja – išlikimo šališkumas).
- **distress36** – Žlugimas: bankrotas arba išbraukimas be įsigijimo per 36 mėn.: pranašumas prieš baseline **ĮRODYTAS (hgb, l1, logit; prieš runway_rule)**. Atskirai grupėje „be kainų, su kainomis“ modelis hgb taip pat lenkia baseline (aprašomai, be PI).
- **biz25** – Augimas: pajamos +25 % per 4 ketv.: pranašumas prieš baseline **ĮRODYTAS (hgb, l1, logit; prieš last_growth)**. Atskirai grupėje „be kainų, su kainomis“ modelis hgb taip pat lenkia baseline (aprašomai, be PI).
- **quality_next** – Kokybė: po 4 ketv. veiklos pelnas > 0 ir FCF > 0: pranašumas prieš baseline **ĮRODYTAS (hgb, l1, logit; prieš current_fcf_margin ir quality)**. Atskirai grupėje „be kainų, su kainomis“ modelis hgb taip pat lenkia baseline (aprašomai, be PI).

Ankstesnis paleidimas (2026-12-05T10:56:52+00:00, kodas `6dd5196`): AUC sutampa 70, skiriasi 2 (po jo pridėtos tik papildomos apsaugos ir atrankos diagnostika; modeliai, parametrai, tikslai ir taisyklė nekeisti). Skirtumai ≤ 0,0002 ir tik modeliuose su kainų požymiais: Yahoo kainos atsisiųstos iš naujo ir šiek tiek pasikeitė (kitokia kainų maiša).

Atrankos diagnostika: finansiniai požymiai atskiria įmones su kainomis nuo įmonių be kainų AUC = **0,736** (0,5 – neatskiria). Kuo aukštesnis, tuo labiau žlugimo / verslo modeliai visoje visatoje gali mokytis ir atrankos – todėl jų rezultatai pateikiami ir atskirai pagal grupę.

Iš anksto nustatyta taisyklė: modelis turi pranašumą, jei jis įveikia ABU: pirminį (iš anksto paskirtą) baseline IR stipriausią baseline (didžiausias testo AUC, be atsitiktinio). Kiekvienam palyginimui VISI: (1) AUC skirtumo bootstrap 95 % PI apatinė riba > 0; (2) reikšminga po Holm korekcijos (α = 0,05) visoje tikslų × modelių × baseline šeimoje; (3) PR-AUC skirtumo vidurkis > 0. Kitaip – pranašumas NEĮRODYTAS.

Modelio balai NĖRA tikimybės (išskyrus atskirai pažymėtą kalibraciją, kuri tik aprašoma, bet nepatvirtinta nepriklausomai). Jokių reitingų, rekomendacijų ar prekybos. „Jokio veiksmo“ lieka galimas rezultatas.

## Kas įgyvendinta

| Komponentas | Failas | Pastaba |
|---|---|---|
| FS&Notes klientų koncentracija | `v5/fsn_concentration.py` | pajamų ir gautinų sumų koncentracija atskirai; % arba suma (→ % iš tos pačios ataskaitos pajamų); keli klientai, dimensijos, be dvigubo skaičiavimo; trūksta ≠ 0 |
| 8-K įvykių požymiai | `v5/event_features.py` | pateikimo data; 90/365 d. skaičiai; dienos nuo įvykio; tipo euristika; 8-K/A neskaičiuojami |
| Požymių biblioteka | `v5/features_v5.py` | 107 aprašyti požymiai (apibrėžimas, formulė, šaltinis, PIT, trūkumo politika) |
| Tikslai | `v5/targets.py` | grąžos, sunkus nuostolis, bankrotas / žlugimas, verslo augimas ir kokybė; išėjimų tipai atskirai |
| Modeliai ir validacija | `v5/models_s2.py` | logit, L1 (C – chronologinis vidinis validavimas), HGB; walk-forward su embargo |
| Strategijų karkasas | `v5/strategies.py` | 4 strategijos – tik konfigūracija, reitingų nėra |
| Orkestravimas | `v5/run_stage2.py`, `.github/workflows/v5_stage2.yml` | determinuota; raw/processed kilmė `data_v5/` |
| Testai | `tests/test_v5_stage2.py` | PIT, trūkumai, dublikatai, etiketės, persidengiantys horizontai |

## Kas NEįgyvendinta (sąmoningai)

- AI tyrimų variklis, hibridinis sprendimų variklis, rekomendacijos, prekyba, V3 Telegram pakeitimai – ne šio etapo apimtis.
- Strategijų reitingai ir svoriai – nekuriami (tik karkasas).
- r10x84 (10× per 7 m.) vertinimas – negalimas: reikia kohortų iki 2012 m. ir pilnų 84 mėn. langų; etiketė aprašyta, bet modelis netestuotas.
- EODHD dalinis išbrauktų įmonių rinkinys – nenaudojamas (1 etape aprėptis 59,3 %, bankrotų 22,4 %).
- Jokių naujų mokamų duomenų; Sharadar nepirktas.

## Testai

`pytest`: **88 passed in 67.31s (0:01:07)**

## Apsaugos (PIT ir kt.)

| Apsauga | Rezultatas | Detalės |
|---|---|---|
| duomenų versija žinoma (SHA-256 visiems šaltiniams + kainų maiša) | ✅ | {"companyfacts": "ebcf4d3e32db", "submissions": "e6966b07d991", "company_tickers_exchange": "a64333df6113", "yahoo_prices": "35f2f083033f", "prices": "35f2f0830 |
| skaidymai atstatyti (faktinė kaina) ir dividendai įskaičiuoti tik į grąžą | ✅ | {"as_traded_2016_12": {"AAPL": 115.82, "NVDA": 106.74, "KO": 41.46}, "ko_total_return_gt_price_return": true} |
| 8-K požymiai nenaudoja vėliau pateiktų pranešimų | ✅ | {"sample": 300} |
| koncentracijos požymiai nenaudoja vėliau pateiktų ataskaitų | ✅ |  |
| trūkstama koncentracija niekada nėra 0 (reikšmės tik „disclosed“) | ✅ | {"violations": 0} |
| V5 XBRL požymiai nesikeičia pašalinus vėliau pateiktus faktus | ✅ | {"sample": 150, "diffs": 0} |
| visi V5 modelių V3/V4 požymiai nesikeičia pašalinus vėliau pateiktus faktus (su kainomis ir be) | ✅ | {"checked": 400, "differences": {}} |
| RADINYS: ne modelių požymiai, kurie NĖRA PIT (į V5 modelius neįtraukti) | ⚠ | {"checked": 400, "differences": {"acq_int": 52}} |
| kiekviena eilutė – tuo metu biržoje listinguota įmonė (PIT visata) | ✅ | {"checked": 500, "bad": 0} |
| kiekviena eilutė – tuo metu biržoje listinguota įmonė (PIT visata) | ✅ | {"checked": 500, "bad": 0} |
| tikslai nepatenka tarp požymių | ✅ | {"overlap": []} |
| nėra 2022+ kohortų | ✅ |  |
| nėra pasikartojančių (CIK, metai) stebėjimų | ✅ | {"duplicates": 0} |

## Radinys: V4 požymis, kuris nėra PIT

Nauja apsauga rado požymių, kurie pasikeičia pašalinus vėliau pateiktus faktus: {'acq_int': 52} (iš 400 patikrintų eilučių). `acq_int` (V4): kai įsigijimų reikšmės t metu nėra, V4 įrašo 0, jei įmonė KADA NORS (ir po t) naudojo įsigijimų žymą, kitaip – trūkstamą. Taip į NaN / 0 skirtumą patenka ateities informacija. V5 modeliuose `acq_int` nenaudojamas. V4 kodas ir rezultatai nekeisti (užšaldyti); poveikis V4 tikėtinai mažas (tik trūkumo / nulio skirtumas), bet V4 išvadose tai reikėtų turėti omenyje.

## Aprėptis (trumpai)

- Eilučių: su kainomis **15385**, be kainų **10684** (kohortos 2012–2021, 2022 holdout neliestas).
- Pašalinta be kapitalizacijos / neįtikėtina kapitalizacija: 0 / 9.
- Grąžų tikslai – tik įmonėms su Yahoo kainomis, kurios beveik vien išlikusios → **išlikimo šališkumas** (žr. tikslų dokumentą ir jautrumą).
- Bankroto / žlugimo tikslai – iš SEC, visai visatai (su kainomis ir be) – šis šališkumas jiems netaikomas.
- Išsamiau: `INVESTAI_V5_STAGE2_DATA_QUALITY.md`, `INVESTAI_V5_TARGETS.md`, `INVESTAI_V5_MODEL_VALIDATION.md`.

## Strategijų karkasas

| Raktas | Pavadinimas | Horizontas | Tikslai | Modeliai | Etalonai | Min. kandidatų |
|---|---|---|---|---|---|---|
| hg_short | Hidden Gems – 1–3 m. | 1–3 m. | r2x36, biz25 | growth, distress, severe_loss | IWM, atsitiktinė tos pačios dydžio grupės imtis, momentum | 0 |
| hg_long | Hidden Gems – 3–10 m. | 3–10 m. | r5x60, r10x84, biz25 | growth, quality, distress | IWM, atsitiktinė tos pačios dydžio grupės imtis | 0 |
| qv_short | Quality & Value – 1–3 m. | 1–3 m. | r2x36, quality_next | quality, distress, severe_loss | SPY, IWM, kokybės taisyklė | 0 |
| qv_long | Quality & Value – 3–10 m. | 3–10 m. | r5x60, quality_next | quality, distress | SPY, kokybės taisyklė | 0 |

## Neapibrėžtumas ir ribos

- Žlugimo ir verslo modeliai mokomi visoje visatoje (su kainomis ir be). Įmonė „be kainų“ dažniausiai todėl, kad VĖLIAU buvo išbraukta (tickeris imamas iš dabartinio sąrašo). Jei požymių trūkumai ar reikšmės skiriasi tarp grupių, modelis gali iš dalies mokytis atrankos. Žr. atrankos diagnostiką ir rezultatus pagal grupę.
- FS&Notes klientų koncentracija XBRL žymima tik nuo ~2012–2014 (2012 m. kohortoje atskleista 6 %, 2015 m. – 36 %, 2021 m. – 45 %). Ankstyvuose metuose „neatskleista“ dažniausiai reiškia „nežymėta“, todėl šie požymiai nestabilūs laike.
- severe36 skaičiuojamas tik įmonėms su pilna 36 mėn. kainų istorija – bankrutavusios dažniausiai neįtrauktos (įvertis per optimistinis).
- Kalibracija: logit su subalansuotais svoriais – BSS neigiamas daugeliui tikslų, todėl balai NĖRA tikimybės.
- Testo kohortų nedaug (5–8 metai), jos persidengia rinkos režimais; PI plačios mažiems tikslams (bankrotas, 5×).
- 8-K punktai rodo tik tipą; tonas – euristika, ne turinio vertinimas.
- FS&Notes koncentracija atskleidžiama ne visų įmonių; „neatskleista“ ≠ „nėra koncentracijos“.
- Verslo tikslai (biz25, quality_next) remiasi vėliau pateiktomis ataskaitomis – įmonės, nustojusios teikti, neturi etiketės (atrankos šališkumas).

## Rekomenduojami 3 etapo žingsniai (NEPRADĖTI)

1. Patvirtinti, kurie tikslai turi įrodytą pranašumą; tik juos naudoti tolesniame darbe.
2. AI tyrimų variklis – tik perspektyvinis vertinimas, su šaltiniais ir datomis (sprendimas Nr. 3).
3. Išbrauktų įmonių kainų problema lieka: grąžų tikslų išvados – tik su išlikimo šališkumo įspėjimu.
4. Iš anksto užregistruoti perspektyvinį (ateities) vertinimą, kaip V4 2023-12-31 snapshot.
