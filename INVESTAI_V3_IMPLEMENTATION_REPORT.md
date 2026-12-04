# InvestAI V3 – įgyvendinimo ataskaita

Šaka `investai-v3-multibagger` · pirmasis pilnas paleidimas: GitHub Actions run **47363878242** (2026-12-04), duomenų versija `v3-e4f9cb507f54bffe-1dfd3873`, kodas `8d7e404`. Visi skaičiai žemiau paimti iš `INVESTAI_V3_VALIDATION_RESULTS.md` ir `INVESTAI_V3_DATA_QUALITY.md`, kuriuos sugeneravo tas paleidimas. V2 failai ir 2022 m. holdout'o rezultatai nepakeisti.

Žymėjimas: **[faktas]** – išmatuota su realiais duomenimis; **[prielaida]** – mūsų pasirinkta reikšmė; **[scenarijus]** – hipotetinis skaičiavimas.

---

## Svarbiausia išvada

**Modelis nepranoksta paprastos taisyklės „rinkis mažiausias įmones“. Nė viename iš trijų tikslų.** [faktas]

| Tikslas | HGB (gamybinis) AUC | Dydžio taisyklė AUC | HGB P@30 | Dydžio P@30 | Pranašumas pagal iš anksto užregistruotą taisyklę |
|---|---|---|---|---|---|
| 3× per 36 mėn. | 0,612 | 0,623 | 12,0 % | 9,3 % | ❌ (AUC skirtumas −0,010, PI −0,036…0,016) |
| 5× per 36 mėn. | 0,591 | 0,711 | 6,0 % | 4,0 % | ❌ (AUC skirtumas −0,118, PI −0,170…−0,066) |
| 10× per 60 mėn. | 0,453 | 0,683 | 0,0 % | 0,0 % | ❌ (tik 1 testo kohorta, 14 teigiamų) |

Nė vienas iš 6 modelių (logit, RF, XGBoost, LightGBM, CatBoost, HGB) neįrodė pranašumo prieš dydžio taisyklę. Vienintelis „✅“ visoje lentelėje – Random Forest prieš kokybės taisyklę 5× tiksle; tai nieko nereiškia, nes kokybės taisyklė pati blogesnė už atsitiktinumą (AUC 0,32).

Todėl: svetainė ir Telegram rodo balą kaip **vietą reitinge (procentilį), ne tikimybę**, o virš sąrašo aiškiai parašyta, kad pranašumas neįrodytas.

---

## 1. V2 analizė (prieš pradedant)

Pateikta atskiru pranešimu prieš įgyvendinimą. Svarbiausi V2 faktai, nuo kurių pradėta: embargo walk-forward HGB AUC 0,618 ≈ dydžio taisyklė 0,625; 2022 holdout'e pranašumas neįrodytas; tikimybių kalibracija nepavyko (BSS < 0); 98,6 % eilučių su kainomis – įmonės, kurios vis dar turi dabartinį tickerį (išlikimo šališkumas); 2017–2018 m. finansiniai duomenys pasenę dėl ASC 606 žymų (D5).

## 2. Išbrauktų įmonių duomenys

- `v3/delisted_data_audit.py` → `delisted_coverage_report.md`. **[faktas]** Kiekvienais metais 2012–2021 m. 1 561–2 481 biržoje buvusių įmonių neturi kainų; iš jų pakankamo dydžio (viešoji dalis ≥ 30 mln. $) – 107–334 per metus. Iš tinkamų be kainų įmonių per 36 mėn. 655 buvo įsigytos, 87 bankrutavo, 43 tapo privačios.
- **Nemokamų šaltinių patikra šiame paleidime neįvyko**: web.archive.org negrąžino archyvuotų SEC tickerių sąrašų, todėl nebuvo ką tikrinti Yahoo / Stooq. Ataskaitoje tai parašyta kaip „NEĮVYKDYTA“, o ne „0 %“. Kodas dabar bando 4 kartus ir užrašo HTTP klaidą; kitas paleidimas bandys vėl.
- `v3/delisted_sensitivity.py` – trys scenarijai **[scenarijus]** su aiškiomis prielaidomis apie išėjusių įmonių grąžą:

| 3× tikslas, 2017–2021 | Tik realūs stebėjimai | Konservatyvus | Bazinis | Optimistinis |
|---|---|---|---|---|
| HGB AUC / P@30 | 0,612 / 12,0 % | 0,605 / 9,3 % | 0,604 / 9,5 % | 0,605 / 9,6 % |
| Dydžio taisyklė AUC / P@30 | 0,623 / 9,3 % | 0,611 / 6,0 % | 0,617 / 6,9 % | 0,617 / 6,9 % |
| HGB top 30 vid. grąža | 1,53× | 1,36× | 1,39× | 1,40× |

Pridėjus išbrauktas įmones, P@30 krenta 2–3 p. p. visiems metodams, bet **santykis tarp modelio ir dydžio taisyklės nesikeičia**. Išvada atspari šioms prielaidoms.

- **Rekomenduojamas šaltinis:** EODHD „All World“ (~20 $/mėn., turi išbrauktas JAV akcijas su split'ais ir dividendais) – vieno mėnesio užtenka istorijai atsisiųsti. Atsarginis – Sharadar per Nasdaq Data Link (brangesnis). Žr. `INVESTAI_V3_ROADMAP.md`.

## 3. Finansiniai duomenys ir 2017 m. problema

- `v3/xbrl.py`: kiekvienai reikšmei saugoma (laikotarpio pabaiga, reikšmė, **pateikimo data**, žyma). Imama **anksčiausiai pateikta** reikšmė; tą pačią dieną – prioritetinė žyma (ASC 606). Taip vėlesni pataisymai nenaudojami ankstesnėms prognozėms.
- **2017 m. klaida pataisyta [faktas]:** šviežių duomenų dalis 2017-12-31 – V2 32,5 %, V3 68,6 %; 2018-03-31 – V2 25,7 %, V3 65,2 %. Duomenų amžiaus mediana grįžo nuo 184 iki 92 d.
- Poveikis modeliui: V2 požymiai su V3 duomenimis – HGB AUC 0,621, P@30 15,3 % (V2: 0,618 / 10,0 %). AUC beveik nesikeitė, todėl 2017 m. klaida nebuvo pagrindinė V2 silpnumo priežastis.
- `xbrl_tag_validation.py`: 14 656 laikotarpių, kur „Revenues“ ir ASC 606 žymos skiriasi > 1 %. `financial_data_audit.py`: 21,5 % pajamų laikotarpių turi kelias versijas (pataisymus). `data_freshness_report.py`: duomenys > 200 d. žymimi `stale` (1,0–3,0 % kohortos).
- Tapatybės patikra (viešoji akcijų dalis vs kaina × akcijos): atmesta 23–58 eilučių per metus.

## 4. Tikslai

`v3/dataset.py` – trys tikslai, visi pagal **pabaigos** grąžą (ne piką), su dividendais: 3×/36 mėn., 5×/36 mėn., 10×/60 mėn. Neišsamūs langai ir kainų spragos – NaN, niekada „sėkmė“.

**[faktas]** Teigiamų: 3× – 772 (5,0 %), 5× – 214 (1,4 %), 10× – 96 (0,7 %). Jei būtų naudojamas pikas, 3× atvejų būtų 612 daugiau – V3 jų neskaičiuoja.

## 5. Požymiai

18 V2 požymių + 6 naujos grupės (augimas, sveikata, praskiedimas, vertinimas, momentum, kokybė) = 41 požymis, kiekvienam – šaltinis ir pateikimo data.

- **Ablation [faktas]:** nė viena nauja grupė patikimai nepagerino. Geriausias HGB rezultatas – su **V2 požymiais** (AUC 0,621, P@30 15,3 %); visi požymiai – 0,612 / 12,0 %.
- **Dydžio informacija:** permutacinė svarba – `log_mcap` pirmoje vietoje (0,040), toliau `vol12` (0,022) ir `ps` (0,019). Modelis daugiausia mokosi „mažas ir svyruojantis“.
- Vienintelis požymis su AUC > 0,6 dydžio kvintilių viduje – `vol12` (0,648).
- Multikolinearumas: 9 poros |ρ| ≥ 0,8 (pvz., `ps`–`ev_sales` 0,95), 7 požymiai su VIF > 10. Medžių modeliams tai netrukdo, bet aiškinant reikia atsargumo.

## 6. Modeliai ir baseline'ai

6 modeliai (logit, RF, XGBoost, LightGBM, CatBoost, HGB) + 4 baseline'ai (mažiausios, momentum 12 mėn., kokybė, atsitiktinė). Embargo pagal horizontą: 3 m. (3×, 5×), 5 m. (10×). Gamybinis modelis (HGB) užfiksuotas iš anksto ir nekeičiamas pagal rezultatus.

**Portfelis, 3× tikslas (top 30 kasmet, vienodi svoriai, laikoma 36 mėn.) [faktas, su kaštų prielaida]:**

| Metodas | Grąža po kaštų | Didž. nuosmukis | Prieš sektoriaus ETF |
|---|---|---|---|
| HGB | 1,51× | −43 % | −0,03 |
| Dydžio taisyklė | 1,53× | −41 % | +0,01 |
| Momentum | 1,63× | −39 % | +0,12 |
| Atsitiktinė | 1,39× | −34 % | −0,05 |
| SPY / IWM | 1,47× / 1,25× | | |

Su likvidumo filtru (≥ 1 mln. $ per dieną) HGB – 1,63×, dydžio taisyklė – 1,19×. Tai **tiriamasis** pastebėjimas, iš anksto neužregistruotas, todėl išvadai nenaudojamas.

Kalibracija: BSS 2020 m. −0,155, 2021 m. −0,324 → tikimybės nerodomos.

## 7. Validavimas ir sekimas

- `validation_v3.py`, `leakage_tests.py` (13 apsaugų; visos ✅ realiame paleidime), `model_registry_v3.json` (modelių SHA-256), `INVESTAI_V3_EXPERIMENT_LOG.json` (30 eksperimentų su duomenų versija, commit, hiperparametrais, seed, laikotarpiais, tikslu, požymiais, metrikomis ir modelio hash'u).
- Determinizmas: kiekvienas modelis treniruotas du kartus – skirtumas 0,0.
- **Pastaba:** pirmasis paleidimas (47359841584) nutrūko jautrumo etape; jis paliktas žurnale su `status: error`. Antrajame kainų duomenų versija kitokia (Yahoo atnaujino duomenis), todėl 3× rezultatai skiriasi trečiame skaitmenyje (pvz., HGB AUC 0,614 → 0,612). Išvada nepasikeitė.

## 8. Holdout ir ateities kohortos

- 2022 m. kohorta V3 nenaudojama nei mokymui, nei vertinimui, nei modelio parinkimui (testas `no_holdout_leakage`).
- `prediction_snapshots/`: 2023-12-31 (2 230 įmonių), 2024-12-31 (2 330), 2025-12-31 (2 504) – **retrospektyvūs PIT**, ir 2026-11-30 (2 460) – **tikras prospektyvus**. Visi įrašyti vieną kartą, SHA-256 manifeste.
- `future_validation_protocol.md` – vertinimo taisyklės užrašytos iš anksto. Pirmasis pilnas rezultatas – 2027-01.

## 9. Balai

`v3/scores.py`: bendras balas (HGB procentilis) + 7 komponentai 0–100 (augimas, sveikata, vertinimas, momentum, kokybė, rizika, duomenų kokybė). Tikimybių nėra.

**[faktas]** Nė vienas komponentas atskirai neprognozuoja 3× geriau nei atsitiktinumas (AUC 0,45–0,53). Rizikos komponentas turi AUC 0,365: **rizikingesnės įmonės dažniau tampa 3×** (bet ir dažniau žlunga). Todėl komponentai rodomi kaip aprašymas, ne kaip prognozė.

## 10. Svetainė ir Telegram

- investai PR #8: radaras pirmiausia įkelia `radar_v3.enc.json`; rodo validavimo kortelę (AUC prieš dydžio taisyklę kiekvienam tikslui ir „pranašumas neįrodytas“), kandidato kortelę su komponentais, rodikliais, „kodėl įdomi“ (tik iš skaičių), rizikomis, trūkstamais duomenimis, palyginimu su dydžio taisykle ir privalomu įspėjimu. 5×/10× reitingai slepiami, kol jų modelio AUC ≤ 0,5 (dabar 10× – paslėptas).
- Telegram V3 pranešimas siunčiamas tik su `V3_TELEGRAM=1` (dabar išjungta). Senas V2 pranešimas automatiškai praleidžiamas, kai V3 duomenys švieži (< 8 d.).
- Įspėjimas: „Modelio reitingas nėra garantija ar investavimo rekomendacija. Istoriniai rezultatai negarantuoja ateities grąžos.“

## 11. Testai

`tests/test_v3.py` – 15 testų (PIT XBRL, ateities duomenų nebuvimas, split'ai, dividendai, tikslo horizontas, trūkstami ≠ sėkmė, tickerių perpanaudojimas, PIT visata, embargo, 2022 holdout, determinizmas, balų normalizavimas, snapshot'ų nekeičiamumas, paaiškinimai tik iš skaičių). Kartu su V2 – 30 testų; visi praeina CI.

## 12. Atsakymas į pagrindinį klausimą

Ar V3 rado multibagger'ių signalą, kurio nėra paprastoje taisyklėje? **Ne.** Su švaresniais duomenimis, trimis tikslais, šešiais modeliais ir griežta validacija modelis pakartoja dydžio taisyklę (AUC 0,61 vs 0,62) ir neįrodo pranašumo. 5× ir 10× tiksluose jis dar silpnesnis už dydžio taisyklę. Tai – sąžiningas neigiamas rezultatas.

Kas vis dėlto pagerėjo: duomenys (2017 m. klaida pataisyta, provenance, tapatybės patikra), validacija (embargo pagal horizontą, 30 testų, eksperimentų žurnalas), nekeičiami prospektyvūs snapshot'ai ir sąžiningas pateikimas vartotojui.

## 13. Neišsprendžiamos rizikos

Išbrauktų įmonių kainų trūkumas (sprendžiamas tik mokamu šaltiniu), maža teigiamų atvejų imtis (ypač 10×), modelio dizainas sukurtas jau matant istoriją, likvidumas ir kaštai mažiausiose įmonėse, klaidos pačiame SEC XBRL. Plačiau – `INVESTAI_V3_ROADMAP.md`.
