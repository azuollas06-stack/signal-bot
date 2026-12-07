# InvestAI V6.4 – išlikimo ir tikslų šališkumo tyrimas

**Įvestys:**
- užšaldyti V6.3 tikslai (SHA-256 `c78e7e56…dedd`);
- V6.2 lentelė (`133511da…eefe9`) – dydis, sektorius, listingas šiandien ir 115 `fund_v6_tree` požymių.

**Paleidimas:** GitHub Actions `47831876655`. Rezultatai: `out_v6/stage4/survivorship.json`; išvestinės būsenos – `targets_v6_states_v64.csv.gz` (SHA-256 `cd363aa6…b8d9`).

**Ribos:**
- modeliai nemokyti;
- zondai – tik vienmačiai metų viduje AUC (kryptis nesvarbi);
- V6.3 etiketės nekeistos.

**Išvestinė būsena `status_v64`:** `exit_in_window` išskaidyta į `acquired_unknown`, `bankrupt_exit`, `private_exit`, `delisted_other_exit`, `unknown_exit` (savininko sprendimas 3).

## 1. Įsigijimų poveikis etiketėms

„Tinkamos“ eilutės – be finansų, be dydžio ir bazės filtrų, langas pasibaigęs.

| Tikslas | Tinkamų | `acquired_unknown` | Iš jų be kainų | Etiketė be kainų / su kainomis | Etiketės buvimo AUC „listinguota šiandien“ |
|---|---|---|---|---|---|
| `hg_biz_g12_v1` | 23 178 | 4,1 % (954) | 10,0 % | 83,8 % / 97,9 % | 0,571 |
| `hg_biz_g36_v1` | 23 178 | 12,7 % (2 946) | 30,7 % | 56,6 % / 96,3 % | 0,700 |
| `hg_biz_g60_v1` | 20 599 | **19,8 % (4 071)** | **45,4 %** | **38,0 %** / 97,6 % | **0,800** |
| `qv_q12_v1` | 24 553 | 4,1 % (1 017) | 10,0 % | 73,3 % / 83,2 % | 0,548 |
| `qv_q36_v1` | 11 437 | 0,1 % | – (D4: tik kainuotos) | – / 59,8 % | 0,612 |
| `qv_q60_v1` | 9 759 | 0,1 % | – | – / 65,2 % | 0,613 |
| `qv_deterioration36_v1` | 11 437 | 0,1 % | – | – / 84,7 % | 0,566 |

**Pilnos etiketės palankios išlikusioms** – listinguotų šiandien dalis tarp tinkamų ir tarp turinčių etiketę:
- `hg_biz_g12_v1`: 59,0 % → 62,7 %;
- `hg_biz_g36_v1`: 59,0 % → 71,0 %;
- `hg_biz_g60_v1`: 56,9 % → **77,4 %**.

## 2. Jautrumas (atskirai, niekada nesujungiama su pirminiu rinkiniu)

Teigiamų dalis tarp tinkamų, kai nežinomos būsenos priskiriamos 0 arba 1 (Manski ribos):

| Tikslas | Tik pilnos | `acquired_unknown` = 0 … 1 | Visos nežinomos = 0 … 1 | Bankrotas = 0 (rizikai = 1) |
|---|---|---|---|---|
| `hg_biz_g12_v1` | 18,7 % | 17,9 – 22,1 % | 17,2 – 25,1 % | 18,5 % |
| `hg_biz_g36_v1` | 10,8 % | 9,4 – 23,1 % | 8,7 – 28,8 % | 10,6 % |
| `hg_biz_g60_v1` | 6,6 % | **5,1 – 26,7 %** | 4,7 – 33,0 % | 6,3 % |
| `qv_q12_v1` | 54,9 % | 52,1 – 57,1 % | 43,4 – 64,3 % | 54,5 % |
| `qv_q36_v1` | 15,8 % | 15,7 – 15,9 % | 9,4 – 49,6 % | 15,8 % |
| `qv_q60_v1` | 10,3 % | 10,3 – 10,5 % | 6,7 – 41,5 % | 10,3 % |
| `qv_deterioration36_v1` | 35,7 % | 35,7 – 35,8 % | 30,3 – 45,6 % | 35,7 % |

**Įmonės be kainų – `hg_biz_g60_v1` ribos 2,5 – 56,9 %.** Šiai grupei etiketė praktiškai neinformatyvi.

## 3. Ar etiketės buvimas nuspėjamas iš istorinių požymių (vienmačiai, metų viduje)

| Tikslas | Požymių > 0,65 | > 0,60 | Stipriausi |
|---|---|---|---|
| `hg_biz_g12_v1` | 0 | 6 | `k8_days_since_listing_deficiency` 0,64, `int_cov`, `roa`, `roic_proxy` ~0,60 |
| `hg_biz_g36_v1` | 0 | 6 | `roic_proxy` 0,63, `roe`, `int_cov`, `roa` ~0,61 |
| `hg_biz_g60_v1` | 0 | 7 | `roic_proxy` 0,63, `roe`, `roa`, `roic` ~0,62 |
| `qv_q12_v1` | 14 | 34 | `q_om` 0,71, `ttm_fcf` 0,70, `fcf_positive` 0,69 |
| `qv_q36_v1` | 12 | 29 | `roic` 0,72, `roa` 0,71, `fcf_minus_sbc_margin` 0,70 |
| `qv_q60_v1` | 11 | 30 | `roa` 0,71, `roic` 0,71, `ttm_fcf` 0,70 |
| `qv_deterioration36_v1` | 22 | 33 | `q_om` 0,91, `op_margin` 0,91, `opmargin_chg` 0,88 |

**Interpretacija:**
- **A šeima:** etiketės buvimą silpnai lemia pelningumas – pelningos įmonės dažniau išlieka ir pateikia ataskaitas. Vienmatis ryšys < 0,65, bet daugiamatis bus stipresnis (V5: 0,736), o etikečių buvimo AUC pagal išlikimą iki 0,80.
- **B šeima:** didelė dalis yra **mechaninis trūkumas**. Etiketei reikia veiklos pelno ir maržos baziniame laikotarpyje (blogėjimas) arba visų ROIC balanso dalių (q36/q60). Tie patys laukai yra požymiai, todėl jų trūkumas nulemia etiketės trūkumą.
- **B šeima – dydis:** qv_q36/q60 etiketė dažniau trūksta **didelėms** įmonėms (PF Q5 – 46 % / 50 % prieš Q1 – 78 % / 84 %). Tai sudėtingesnės balanso struktūros problema, ne išlikimas.
- **Pasekmė:** modeliuojant būtina atskirti „etiketė nežinoma dėl duomenų“ nuo „dėl išėjimo“. Etikečių buvimo kontrolė (inverse probability weighting arba bent jautrumo analizė) – privaloma.

## 4. Su kainomis ir be kainų

| Tikslas | Teigiamų dalis: be kainų / su kainomis | Ribos be kainų (`acquired` 0 … 1) |
|---|---|---|
| `hg_biz_g12_v1` | 17,8 % / 19,2 % | 15,9 – 26,6 % |
| `hg_biz_g36_v1` | 9,9 % / 11,3 % | 6,4 – 41,6 % |
| `hg_biz_g60_v1` | 5,5 % / 6,9 % | 2,5 – 56,9 % |
| `qv_q12_v1` | 45,2 % / 60,9 % | 39,8 – 51,7 % |

Kainuotų įmonių grupėje `acquired_unknown` beveik nėra (0–0,1 %), nes Yahoo turi tik išlikusias. Jų etiketės nėra „pilnesnės“ – jos atrinktos.

## 5. Metai, dydis, sektorius

**COVID 2020–2021** – teigiamų dalis, standartizuota pagal 2012–2019 m. dydžio × sektoriaus sudėtį:

| Tikslas | 2012–2019 | 2020–2021 | 2020–2021 standartizuota |
|---|---|---|---|
| `hg_biz_g12_v1` | 15,0 % | 31,7 % | **31,3 %** |
| `hg_biz_g36_v1` | 9,6 % | 15,3 % | 15,0 % |
| `hg_biz_g60_v1` (tik 2020) | 6,4 % | 7,4 % | 7,5 % |
| `qv_q12_v1` | 56,9 % | 47,7 % | 49,2 % |
| `qv_q36_v1` | 17,1 % | 12,8 % | 14,9 % |
| `qv_q60_v1` (tik 2020) | 10,4 % | 9,5 % | 10,4 % |
| `qv_deterioration36_v1` | 33,1 % | 42,6 % | 38,3 % |

- **Efektas ne sudėties:** standartizavus pagal dydį ir sektorių, `hg_biz_g12_v1` lieka 31 %. Tai tikras režimo (bazės) efektas.
- **Pasekmė modeliams:** 2020–2021 m. kohortos turi būti atskiras režimo pogrupis. Ablacija „be 2020–2021“ privaloma, o metų viduje rangavimo metrikos turi pirmenybę prieš sujungtas.
- **Dydis:** `hg_biz_g60_v1` `acquired_unknown` didžiausias vidutinėms įmonėms (PF Q2–Q3: 24–25 %).
- **Sektoriai:** žr. `survivorship.json` → `by_sector_hist`.

## 6. Tikslų klasifikacija

Kriterijai nustatyti po V6.3 audito, todėl tai **ekspertinis vertinimas, ne iš anksto užregistruota taisyklė**.

| Tikslas | Klasė | Pagrindimas | Privalomos kontrolės |
|---|---|---|---|
| `hg_biz_g12_v1` | **Galimai naudotinas su kontrolėmis** | Įsigijimai 4 %, etiketės buvimo AUC 0,57, ribos siauros (17,9–22,1 %) | Embargo 2 m.; pogrupiai su / be kainų; COVID režimas atskirai; `acquired` jautrumas; etiketės buvimo svoriai arba jautrumas |
| `qv_q12_v1` | **Galimai naudotinas su kontrolėmis** | Įsigijimai 4 %, AUC 0,55; trūkumas daugiausia mechaninis (14 % `data_missing`) | Tas pats; trūkumo mechanizmą atskirti nuo išėjimo |
| `hg_biz_g36_v1` | **Tik eksperimentinis** | Be kainų 31 % įsigyta, AUC 0,70, ribos 9,4–23,1 % | Tik kaip antrinis; rezultatus pateikti su ribomis |
| `hg_biz_g60_v1` | **Netinkamas nešališkam vertinimui** | Be kainų tik 38 % etikečių, AUC 0,80, ribos 5,1–26,7 % (be kainų – 2,5–56,9 %) | Nenaudoti priėmimo sprendimams, kol nėra išėjimų rezultatų (D1 + įsigijimų kainos) |
| `qv_q36_v1`, `qv_q60_v1`, `qv_deterioration36_v1` | **Tik eksperimentinis** (nešališka versija **blokuota iki D1**) | D4 visata – tik kainuotos ≥ 300 mln. $ = išlikusieji (99,2 % listinguotos šiandien). Įmonėms be kainų PIT kapitalizacijos nėra, nes trūksta išbrauktų įmonių kainų | Išvados galioja tik „išlikusių kainuotų“ visatai |
| 11 C šeimos tikslų | **Blokuota iki duomenų atkūrimo** (D1) | Išbrauktų kainų aprėptis 10–12 % (bankrutavusių 1–2 %) < 90 % / 80 % | – |

## 7. Neišspręsta

1. **D1:** be išbrauktų įmonių kainų ilgi tikslai ir B ilgi tikslai lieka šališki.
2. **Įsigijimai:** rezultatas akcininkui (premija) nežinomas. Tai kainų, ne verslo duomenų problema – D1 tiekėjas su galutine kaina ją iš dalies spręstų.
3. **Daugiamatis etiketės buvimo zondas** reikalautų modelio mokymo – nedarytas, laukia patvirtinimo.
