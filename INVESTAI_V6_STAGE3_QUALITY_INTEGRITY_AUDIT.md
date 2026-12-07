# InvestAI V6.3 – tikslų kokybės ir vientisumo auditas

**Šaltinis:** `out_v6/stage3/results.json` → `checks`, `guards`. Paleidimas `47826282132`.

## 1. Nepriklausomi deterministiniai patikrinimai

| Patikra | Apimtis | Rezultatas |
|---|---|---|
| Etiketė perskaičiuota **tik iš išsaugotos kilmės**, atskira funkcija be faktų paieškos | 96 946 etiketės (visos `complete`) | **0 neatitikimų** |
| Ateities įrašų pabaiga > t; bazė ≤ t ir pateikta ≤ t | Visos etiketės | **0 pažeidimų** |
| Pašalinus faktus, pateiktus po t + horizontas + 120 d., etiketė ir būsena nesikeičia | 500 eil. × 7 tikslai | 0 skirtumų |
| Determinizmas (tas pats skaičiavimas du kartus) | 500 eil. × 7 | 0 skirtumų |
| Atkuriamumas tarp paleidimų su skirtingu SEC atsisiuntimu (duomenų versijos `…072e7c3c` ir `…cb8716c1`) | Visos etiketės | **Etikečių SHA-256 identiškas** (`99b1903a…f7f5`) |
| Tikslai nėra tarp V6.2 požymių | Visi rinkiniai | ✅ |
| V6.2 užšaldytas rinkinys nepakeistas | SHA-256 `b7ece3bd…c73c` | ✅ (perskaičiuotas) |
| V6.2 lentelė ta pati | SHA-256 `133511da…eefe9` | ✅ |
| Regresiniai testai (`tests/test_v6_stage3.py`) | 16 | ✅ |

## 2. Palyginimas su V5 (nepriklausomas ankstesnis įgyvendinimas)

| | `hg_biz_g12_v1` ↔ V5 `biz25` | `qv_q12_v1` ↔ V5 `quality_next` |
|---|---|---|
| Abu turi etiketę, sutampa | **21 341** | **19 004** |
| Abu turi etiketę, nesutampa | **1** | **0** |
| Tik V5 turi: V6 `excluded_financial` | 1 365 | 201 |
| Tik V5 turi: V6 `base_too_small` | 869 | – |
| Tik V5 turi: V6 `base_stale` | 176 | 296 |
| Tik V5 turi: V6 `data_missing` | 133 | **1 391** |
| Tik V5 turi: V6 `exit_in_window` | 4 | 39 |
| Tik V6 turi | 0 | 414 |
| Nė vienas | 2 184 | 4 728 |

**Skirtumų priežastys** (visos – specifikacijos taisyklės, ne klaidos):
1. **Finansų institucijos** V6 neįtraukiamos.
2. **Bazė ≤ 5 mln. $** – tik A šeima.
3. **`base_stale`:** V5 naudojo laikotarpį, pasibaigusį ≤ t, kaip „ateitį“. V6 to neleidžia.
4. **`qv_q12_v1` – `data_missing`:**
   - V5 trūkstamą capex pildė **0** (`capex or 0`), V6 – NaN;
   - V5 nerinko faktų pateikimo ribos.
5. **`qv_q12_v1` – tik V6 turi etiketę (414):** V6 trireikšmė logika duoda 0, kai veiklos pelnas ≤ 0, net jei trūksta CFO. V5 tokiu atveju grąžino NaN.

**Neišaiškinta:** 1 `biz25` eilutė nesutampa (0,005 %). Tikėtina, kad skiriasi pasirinktas faktas (artimiausia pabaiga ar pateikimo riba). Faktų lokaliai patikrinti negalima. Įtakos nevertinome – per maža.

## 3. Duomenų neatitikimai ir apribojimai

| Klausimas | Radinys |
|---|---|
| Istorinis ir dabartinis SIC finansų klasei | 26 eilutės (0,1 %) klasifikuojamos skirtingai; naudojamas istorinis (PIT) SIC |
| Akcijų skaičius (qv_q36/q60) | dei viršelio skaičius po metų pabaigos (≤ 150 d.), pakoreguotas skaidymams pagal Yahoo `split`. Atvirkštiniai ar nepastebėti skaidymai gali iškreipti |
| ROIC proxy (qv_q36/q60) | Reikia visų 4 balanso dalių abiem datoms kiekvienais metais – dažniausia `data_missing` priežastis (`qv_q36_v1` – 4 302) |
| Išėjimo tipai lange | Dominuoja įsigijimai (pvz., `hg_biz_g60_v1`: 4 071 iš 5 449). Ataskaitos įsigytoms įmonėms baigiasi, todėl etiketė nežinoma |
| Bankroto jautrumo scenarijus (bankrotas = 0 teigiamiems, 1 rizikos tikslui) | Prideda etikečių: g12 +130, g36 +492, g60 +683, q12 +140, blogėjimas +2. Pagrindinėje analizėje nenaudojama |
| Pirmasis paleidimas `47824293262` | C šeimos kainų būsenose 2021 m. 60 mėn. langas buvo `price_gap` vietoj `incomplete_window`. Pataisyta (+ testas), paleista iš naujo. A/B etiketės identiškos. Archyvas – `out_v6/stage3_run1_47824293262_defective/` (nenaudoti) |

## 4. Savininko 2026-12-07 sprendimai, pritaikyti prieš paleidimą

- **Akcijų prieaugis:** ≤ 5 % **kiekvienais** metais.
- **Kokybės blogėjimas:** tikrinamas **bet kuriuo metiniu tašku** t+12, t+24, t+36.

**Kitos interpretacijos** (iš esamų dokumentų, ne naujos taisyklės):
- **D4 dydžio riba:** PIT kapitalizacija; public float nenaudojamas (V5 D4 taisyklė).
- **Finansų institucijos:** pagal istorinį SIC.
- **Trireikšmė IR / ARBA logika** – kai viena sąlyga lemia rezultatą, trūkstami kiti faktai nebūtini.
