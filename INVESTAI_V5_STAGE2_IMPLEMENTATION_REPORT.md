# InvestAI V5 – 2 etapas: kiekybinio variklio įgyvendinimas

Paleidimas: 2026-12-05T11:30:21+00:00 · duomenų versija `v5s2-v4-d01cd16b41ff42ff-4df91c5d` · kodas `0cffac9` · būsena **error**

**Klaida:** `GuardError: APSAUGOS TESTAS NEPAVYKO: visi V3/V4 požymiai nesikeičia pašalinus vėliau pateiktus faktus (su kainomis ir be) – {'checked': 400, 'rows_with_differences': 52, 'features': ['acq_int']}`

## Santrauka (faktai)

- **r2x36** – Grąža ≥ 2× per 36 mėn.: pranašumas prieš baseline **nevertinta**.
- **r5x60** – Grąža ≥ 5× per 60 mėn.: pranašumas prieš baseline **nevertinta**.
- **r10x84** – Grąža ≥ 10× per 84 mėn.: pranašumas prieš baseline **nevertinta**.
- **severe36** – Sunkus nuostolis: ≤ 0,2× per 36 mėn.: pranašumas prieš baseline **nevertinta**.
- **bk36** – Bankrotas per 36 mėn.: pranašumas prieš baseline **nevertinta**.
- **distress36** – Žlugimas: bankrotas arba išbraukimas be įsigijimo per 36 mėn.: pranašumas prieš baseline **nevertinta**.
- **biz25** – Augimas: pajamos +25 % per 4 ketv.: pranašumas prieš baseline **nevertinta**.
- **quality_next** – Kokybė: po 4 ketv. veiklos pelnas > 0 ir FCF > 0: pranašumas prieš baseline **nevertinta**.

Ankstesnis paleidimas (2026-12-05T10:56:52+00:00, kodas `6dd5196`): AUC sutampa 0, skiriasi 0 (po jo pridėtos tik papildomos apsaugos ir atrankos diagnostika; modeliai, parametrai, tikslai ir taisyklė nekeisti).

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

`pytest`: **88 passed in 66.63s (0:01:06)**

## Apsaugos (PIT ir kt.)

| Apsauga | Rezultatas | Detalės |
|---|---|---|
| duomenų versija žinoma (SHA-256 visiems šaltiniams + kainų maiša) | ✅ | {"companyfacts": "ebcf4d3e32db", "submissions": "e6966b07d991", "company_tickers_exchange": "a64333df6113", "yahoo_prices": "4df91c5dae33", "prices": "4df91c5da |
| skaidymai atstatyti (faktinė kaina) ir dividendai įskaičiuoti tik į grąžą | ✅ | {"as_traded_2016_12": {"AAPL": 115.82, "NVDA": 106.74, "KO": 41.46}, "ko_total_return_gt_price_return": true} |
| 8-K požymiai nenaudoja vėliau pateiktų pranešimų | ✅ | {"sample": 300} |
| koncentracijos požymiai nenaudoja vėliau pateiktų ataskaitų | ✅ |  |
| trūkstama koncentracija niekada nėra 0 (reikšmės tik „disclosed“) | ✅ | {"violations": 0} |
| V5 XBRL požymiai nesikeičia pašalinus vėliau pateiktus faktus | ✅ | {"sample": 150, "diffs": 0} |
| visi V3/V4 požymiai nesikeičia pašalinus vėliau pateiktus faktus (su kainomis ir be) | ❌ | {"checked": 400, "rows_with_differences": 52, "features": ["acq_int"]} |

## Aprėptis (trumpai)

- Eilučių: su kainomis **None**, be kainų **None** (kohortos 2012–2021, 2022 holdout neliestas).
- Pašalinta be kapitalizacijos / neįtikėtina kapitalizacija: None / None.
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
