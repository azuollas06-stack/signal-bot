# InvestAI V6 – tikslų specifikacija

Būsena: **projektas.** Tikslai – tyrimo etiketės, ne pažadai. Kiekvienas tikslas versijuojamas (`<id>_v1`). Kiekvienai etiketei saugoma kilmė:
- šaltinio faktai (XBRL žyma, laikotarpis, pateikimo data) arba kainų įrašai;
- būsena;
- versija.

Esami V5 tikslai **nekeičiami**. Nauji tikslai yra nauji ID.

## 1. Bendros taisyklės

| Taisyklė | Aprašas |
|---|---|
| Kohortos data t | Metų pabaiga (pagrindinė); ketvirčių pabaigos – jautrumo analizei (ketvirtinės strategijos) |
| Požymiai | Tik `filed ≤ t`; tikslai skaičiuojami tik iš duomenų po t |
| Būsenos | `complete`, `incomplete_window`, `exit_in_window`, `price_gap`, `data_missing`. Etiketė tik `complete`; kitos – NaN ir skaičiuojamos aprėpties lentelėje |
| Išėjimai lange | Verslo tikslams – išėjimas reiškia, kad ataskaitų nebėra → `exit_in_window`, etiketė NaN. Jautrumo scenarijus: bankrotas = 0, įsigijimas = nežinoma. Grąžos tikslams – 4 etapo plano išėjimų scenarijai |
| Verslo tikslų laikas | Pasibaigusio laikotarpio duomenys imami iš ataskaitų, pateiktų iki horizonto + 120 d. (anksčiausia versija) |
| Finansų institucijos | Bankai ir draudikai (įskaitant 6324) neįtraukiami į A ir B šeimų tikslus; C šeimoje – atskiras pogrupis, tik aprašomasis |
| Embargo | ≥ horizonto ilgis (žr. validacijos protokolą) |

## 2. A. Hidden Gems – verslo augimo tikslai

| ID | Apibrėžimas | Horizontas | Visata | Aprėptis (įvertis) | Pastabos |
|---|---|---|---|---|---|
| `hg_biz_g12_v1` | = V5 `biz25`: TTM pajamos po 4 ketv. ≥ 1,25 × TTM t | 12 mėn. | Visos (su ir be kainų) | Kaip V5 (~19 500 testo eilučių) | Jau įrodytas (HGB 0,829 prieš 0,601) – V6 atkartoja su naujais algoritmais |
| `hg_biz_g36_v1` | TTM pajamos t+36 ≥ 1,75 × TTM t (CAGR ≈ 20,5 %) **ir** TTM veiklos marža t+36 ≥ marža t − 5 p. p. | 36 mėn. | Visos | Kohortos 2012–2022 | Augimas be pelningumo griūties |
| `hg_biz_g60_v1` | TTM pajamos t+60 ≥ 2,5 × TTM t (CAGR ≈ 20 %) **ir** TTM veiklos pelnas t+60 > 0 | 60 mėn. | Visos | Kohortos 2012–2020 | `hg_long` proxy; 7–10 m. neišmatuojami |
| `hg_biz_ps_g36_v1` | Pajamos vienai akcijai t+36 ≥ 1,6 × t | 36 mėn. | Visos | Kaip `g36` | Augimas be praskiedimo; aprašomasis antrinis |

Pajamų bazė: TTM pajamos t > 5 mln. $. Kitaip etiketė NaN (`base_too_small`) – mažos bazės augimas nelyginamas.

## 3. B. Quality & Value – verslo kokybės tikslai

| ID | Apibrėžimas | Horizontas | Visata |
|---|---|---|---|
| `qv_q12_v1` | = V5 `quality_next`: po 4 ketv. TTM veiklos pelnas > 0 ir TTM FCF > 0 | 12 mėn. | Visos |
| `qv_q36_v1` | Kiekvienais iš 3 metinių laikotarpių po t: veiklos pelnas > 0 ir FCF > 0; **ir** 3 m. vid. ROIC proxy ≥ 8 %; **ir** akcijų skaičiaus augimas ≤ 5 % per metus | 36 mėn. | Visos, ≥ 300 mln. $ (D4) |
| `qv_q60_v1` | Tas pats 5 metus | 60 mėn. | Tas pats |
| `qv_deterioration36_v1` (rizikos) | Veiklos marža per 36 mėn. sumažėja > 10 p. p. arba TTM veiklos pelnas tampa < 0 | 36 mėn. | Tas pats |

Ribos (8 %, 5 %, 10 p. p.) fiksuojamos šiuo dokumentu prieš bet kokį skaičiavimą. Jų keisti pagal rezultatus negalima – tik nauja versija.

**Vertinimas** nėra tikslas. `val_rank` – deterministinis skaičiavimas datai t (žr. architektūrą, 5 sk.). Jo kokybė vertinama tik strategijos lygiu (grąžos ir rizikos metrikos).

## 4. C. Stock Prediction – grąžos ir rizikos tikslai

Visi tikslai – tik įmonėms su kainomis; **tik tiriamieji**, kol neišspręstas D1. Grąža – bendra (su dividendais), skaičiuojama iš mėnesinių kainų nuo t mėnesio pabaigos.

| ID | Apibrėžimas | Horizontas | Tipas |
|---|---|---|---|
| `ret_rel_spy_12_v1`, `_36_v1`, `_60_v1` | Bendra grąža − SPY bendra grąža | 12 / 36 / 60 mėn. | Tolydus |
| `top_q_rel_spy_12_v1`, `_36_v1` | 1, jei `ret_rel_spy` kohortos viršutiniame kvintilyje | 12 / 36 mėn. | Dvejetainis |
| `ret_rel_sector_12_v1`, `_36_v1` | Bendra grąža − sektoriaus SPDR ETF grąža (istorinis SIC → sektorius) | 12 / 36 mėn. | Tolydus |
| `ret_rel_iwm_36_v1`, `_60_v1` | Prieš IWM (Hidden Gems etalonas) | 36 / 60 mėn. | Tolydus |
| `r2x36` (V5, nekeistas) | Grąža ≥ 2× per 36 mėn. | 36 mėn. | Dvejetainis |
| `r5x60` (V5, nekeistas) | ≥ 5× per 60 mėn. | 60 mėn. | Dvejetainis |
| `severe36` (V5, nekeistas) | ≤ 0,2× per 36 mėn. | 36 mėn. | Dvejetainis (rizika) |
| `mdd50_12_v1` | Mėnesinių kainų maksimalus nuosmukis nuo t ≥ 50 % per 12 mėn. | 12 mėn. | Dvejetainis (rizika) |
| `underperf_severe_36_v1` | `ret_rel_spy_36` ≤ −50 % | 36 mėn. | Dvejetainis (rizika) |

**Išėjimai lange:**

| Scenarijus | Įsigijimas / privatizavimas | Bankrotas | Kitoks išėjimas |
|---|---|---|---|
| Bazinis | Paskutinė kaina | −100 % | Paskutinė OTC kaina arba −50 % |
| Konservatyvus | Paskutinė kaina − 10 % | −100 % | −100 % |
| Optimistinis | Paskutinė kaina | Paskutinė kaina − 90 % | Paskutinė kaina |

- Etiketės su scenarijais saugomos atskirai, su žyma `scenario`.
- Pagrindinė analizė – tik `complete`. Jei išvada skiriasi tarp scenarijų – NEPATIKIMA.

## 5. Neįtraukti tikslai

| Tikslas | Kodėl |
|---|---|
| `distress36`, `bk36`, `distress36_clean_v1` | Financial Survival išjungtas; tik aprašomieji |
| `r10x84` | Nepakanka kohortų (V5) |
| 7–10 m. tikslai | Neišmatuojami su 2012+ duomenimis |

## 6. Prieinamumas pagal kohortas (šiandien – 2026-12-06)

| Horizontas | Kūrimo kohortos su pilnu langu | Holdout kandidatai (žr. validacijos protokolą) |
|---|---|---|
| 12 mėn. | 2012–2021 | 2023, 2024 (2025 – nuo 2027-01) |
| 36 mėn. | 2012–2021 | 2022 (pusiau holdout, naudotas V2); 2023 – nuo 2027-01 |
| 60 mėn. | 2012–2020 (2021 – nuo 2027-01) | Nėra – tik perspektyviai |

## 7. Testai (įgyvendinant V6.3)

- Tikslas niekada nėra tarp požymių.
- Tikslas naudoja tik duomenis po t.
- Būsenų ir trūkumo traktavimas: NaN ≠ 0.
- Kilmė yra kiekvienai teigiamai etiketei.
- Versijos nekintamos: perskaičiavus su tais pačiais duomenimis, etiketės identiškos.
- Finansų institucijos ir 6324 neįtraukiami į A ir B šeimas.
