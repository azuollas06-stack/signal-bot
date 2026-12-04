# V3 architektūra ir patikra prieš V4 (0 etapas)

Pradžios būsena: `v4/START.json` (pradinis commit, V3 duomenų versija `v3-e4f9cb507f54bffe-1dfd3873`, V3 snapshot'ų ir 2022 holdout protokolo SHA-256, registracijos maiša).

## Duomenų grandinė (nepakeista, V4 ja naudojasi)

1. **SEC šaltiniai** (`v2/sources.py`): companyfacts.zip, submissions.zip, company_tickers_exchange.json, kiekvienas su SHA-256.
2. **Visata** (`v2/universe.py`): listingo intervalai iš 8-A12B / 25 / 25-NSE / 15-12B; išėjimo tipai bankrupt / acquired / went_private / delisted_other / unknown.
3. **XBRL** (`v3/xbrl.py`): kiekvienai reikšmei – anksčiausiai pateikta versija; saugoma (pabaiga, reikšmė, pateikimo data, žyma).
4. **Kainos** (`v2/prices.py`): Yahoo mėnesinės, split-adjusted close + adjclose (dividendai).
5. **Eilutės** (`v3/dataset.py::build_rows`): kiekvienai gruodžio 31 d. – įmonės su kainomis (požymiai + tikslai) ir be kainų (tik finansiniai požymiai, kapitalizacijos vietoje – viešoji akcijų dalis).
6. **Validavimas** (`v3/validation_v3.py`): walk-forward, embargo 3 / 5 m., 2022 m. neįtraukiama; bootstrap; portfelis; kalibracija.
7. **Snapshot'ai** (`v3/future_cohort_2023.py`): write-once + manifestas.
8. **Produktas**: `public/model_validation_v3.json`, `public/radar_v3.enc.json`, Telegram (`V3_TELEGRAM`).

## Ką patikrinau kode (ne pagal ataskaitas)

| Teiginys V3 ataskaitose | Patikra | Rezultatas |
|---|---|---|
| PIT finansiniai duomenys | `features.known` reikalauja `filed ≤ t` ir `end ≤ t`; `collect_pit` ima anksčiausią `filed` | ✅ teisinga |
| Embargo pagal horizontą, 2022 neįtraukta | `train_rows`: `year ≤ Y − embargo` ir `year != 2022` | ✅ teisinga |
| Snapshot'ai nekeičiami | Perskaičiuotos SHA-256 visiems 8 failams – sutampa su manifestu | ✅ teisinga |
| Dydžiui neutralus AUC | `size_neutral_auc`: kvintiliai pagal `log_mcap` kiekvienais metais | ✅ teisinga, bet tik kaip metrika – modelis pats naudojo dydį |
| Išbrauktos įmonės „neįtrauktos“ | `pick_ticker` ima tickerį iš **dabartinio** SEC submissions sąrašo. Išbrauktos įmonės dažniausiai jo neturi, todėl eilutės su kainomis – beveik vien išlikusios. | ⚠️ Teisinga, bet poveikis didesnis, nei atrodo: V4 duomenų kokybės ataskaita matuoja, kokia dalis eilučių su kainomis išbraukiama per 36 mėn. |
| Bootstrap PI | Įmonės persirenkamos metų viduje; bendri metų šokai neįvertinami | ⚠️ PI per siauri. V4 papildomai reikalauja pastovumo per metus (C3). |
| Portfelio nuosmukis | Skaičiuojamas tik pozicijoms su pilna 36 mėn. kainų istorija | ⚠️ Optimistiška. V4 metiniame perbalansavime nutrūkusi pozicija laikoma grynaisiais ir skaičiuojama. |
| Kaštai | `r × (1 − c)` – kaštai proporcingi galutinei vertei | ⚠️ Netikslu. V4: `r − c` (nuo pradinės sumos), o perbalansuojant – nuo apyvartos. |
| „V3 Telegram išjungtas“ | Workflow: `V3_TELEGRAM = 1`, kai šaka = main | ⚠️ **Mano ankstesnis teiginys netikslus**: sujungus V3 į main, savaitinis V3 Telegram pranešimas įsijungs (su „pranašumas neįrodytas“ įspėjimu). |
| Istorinės ataskaitos nekeičiamos | Savaitinis V3 paleidimas perrašydavo `INVESTAI_V3_*.md` ir `delisted_coverage_report.md` | ⚠️ Pataisyta V4 šakoje: suplanuoti paleidimai rašo į `reports/v3_runs/<data>/`. |
| Tapatybės patikra | 6,7 % eilučių neturi viešosios dalies duomenų – nepatikrintos | ⚠️ Lieka; V4 jų neatmeta, bet žymi. |

## Ką V4 keičia ir ko nekeičia

- Nekeičia: V2 ir V3 rezultatų failų, 2022 holdout, V3 snapshot'ų (tikrina `leakage_v4.v3_snapshots_unchanged`), svetainės ir Telegram.
- V3 procese naudojamos XBRL žymos papildomos tik V4 procese (`features_v4.extend_xbrl`).
- V4 kodas – `v4/`, testai – `tests/test_v4.py`, workflow – `.github/workflows/v4.yml`.
