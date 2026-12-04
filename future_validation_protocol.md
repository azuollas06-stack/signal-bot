# InvestAI V3 – ateities kohortų validavimo protokolas

Šis dokumentas užrašytas **prieš** bet kurios ateities kohortos rezultatų paaiškėjimą. Jo keisti po rezultatų negalima: bet koks pakeitimas daromas tik nauju commit'u su data ir priežastimi, o seni snapshot'ai vertinami pagal tą protokolo versiją, kuri galiojo jų sukūrimo dieną.

## 1. Kas yra snapshot'as

Snapshot'as – tai visų tą dieną JAV biržose kotiruotų įmonių sąrašas su modelio ir baseline balais. Jis įrašomas į `prediction_snapshots/` kaip CSV, kartu su `.meta.json` (duomenų versija, kodo commit, modelių hash'ai, mokymo metai) ir SHA-256 įrašu `manifest.json`.

- Failas rašomas **vieną kartą** (`_write_once`). Jei failas jau yra, jis neperrašomas.
- Testas `snapshots_immutable` (leakage_tests.py) kiekvieno paleidimo metu tikrina, kad visų failų SHA-256 sutampa su manifestu. Nesutapimas – paleidimas sustabdomas.
- Modeliai mokomi **tik** kohortomis, kurių tikslo laikotarpis baigėsi iki snapshot datos.

## 2. Dvi snapshot'ų rūšys – svarbu nesupainioti

| Rūšis | Datos | Kas tai yra | Kiek jais pasitikėti |
|---|---|---|---|
| `future_cohort` | 2023-12-31, 2024-12-31, 2025-12-31 | **Retrospektyvūs PIT** snapshot'ai: sukurti 2026 m., bet naudojant tik tuos SEC duomenis, kurių `filed` data ≤ snapshot data, ir tik iki tos dienos kainas. | Geriau nei įprastas backtest'as (modelis ir taisyklės užšaldyti prieš rezultatus), bet **ne tikras prospektyvus testas**: modelio dizainas sukurtas jau žinant 2012–2022 m. rezultatus, o kainos imamos iš šaltinio, kuriame trūksta dalies išbrauktų įmonių. |
| `live` | paskutinė pilno mėnesio pabaiga | **Tikras prospektyvus** snapshot'as: įrašomas tą dieną, kai ateitis dar nežinoma. | Vienintelis visiškai švarus įrodymas. Pirmieji 3× per 36 mėn. rezultatai – ne anksčiau kaip po 3 metų. |

## 3. Kada ir kaip vertinama

- Vertinama tik tada, kai pilnai baigėsi tikslo langas: 3×/5× – 36 mėn., 10× – 60 mėn. Tarpinių „kaip sekasi“ rezultatų sprendimams nenaudojame.
- Rezultatas = grąža nuo snapshot dienos iki lango pabaigos (pabaigos kaina, **ne** piko kaina), su dividendais (adjclose).
- Įmonė, išbraukta lango metu, vertinama pagal faktinę išėjimo vertę, jei ji žinoma. Jei nežinoma – ji įrašoma į `unknown_outcome_share`, ir rezultatai pateikiami trimis scenarijais (konservatyvus / bazinis / optimistinis, kaip `delisted_sensitivity.py`).
- Jei `unknown_outcome_share` > 10 %, išvada žymima „nepatikima dėl duomenų“.

## 4. Metrikos (fiksuotos iš anksto)

Kiekvienam tikslui ir kiekvienam modeliui (gamybinis `hgb`, `logit`) bei baseline'ams (`size`, `momentum`, `quality`, `random`):

1. AUC ir dydžiui neutralus AUC.
2. P@10, P@30, Top 10 % tikslumas ir recall.
3. 95 % CI (bootstrap, 2000 kartų, seed 42).
4. Top 30 portfelio grąža po kaštų ir likvidumo filtro, palyginta su SPY, IWM ir sektorių ETF.

## 5. Sprendimo taisyklė

Modelio pranašumas prieš dydžio taisyklę skelbiamas **tik** jei vienoje kohortoje tenkinamos abi sąlygos:

- AUC skirtumo (modelis − dydis) 95 % CI yra virš 0;
- P@30 skirtumo 95 % CI yra virš 0.

Vienos kohortos laimėjimas laikomas silpnu įrodymu. „Patvirtintu“ pranašumas vadinamas tik jei jis pasikartoja **bent 2 iš 3** retrospektyvių kohortų ir pirmoje `live` kohortoje. Pralaimėjimas ar neapibrėžtas rezultatas skelbiamas taip pat aiškiai kaip ir laimėjimas.

## 6. Ko daryti negalima

- Negalima perrašyti, ištrinti ar „pataisyti“ snapshot'o po jo įrašymo.
- Negalima keisti modelio, požymių ar slenksčių ir tada pakartotinai vertinti tos pačios kohortos.
- Negalima rinktis „geriausio“ modelio pagal ateities kohortos rezultatą. Gamybinis modelis (`hgb`) užfiksuotas `v3/settings.py`.
- 2022 m. holdout'as (V2) lieka nepaliestas: V3 jo nenaudoja nei mokymui, nei vertinimui (`no_holdout_leakage` testas).
- Rodyti tikimybes draudžiama, kol kalibracija (Brier skill score > 0) nepasitvirtina bent dviejose ateities kohortose.

## 7. Įvykdymas

`v3/future_cohort_2023.py::evaluate_snapshot(csv, outcomes)` – vertina snapshot'ą, kai rezultatai pilni. Rezultatai rašomi į `INVESTAI_V3_EXPERIMENT_LOG.json` su nuoroda į snapshot'o SHA-256.

Pirmieji pilni rezultatai: 2023-12-31 kohorta (3×/36 mėn.) – **2027-01** mėn.; 2024-12-31 – 2028-01; 2025-12-31 – 2029-01; 10×/60 mėn. – nuo 2029-01.
