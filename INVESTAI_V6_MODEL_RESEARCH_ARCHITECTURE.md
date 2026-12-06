# InvestAI V6 – 1 etapas: modelių tyrimo architektūra

Būsena: **projektas, laukia savininko patvirtinimo.** Nieko nemokyta, jokių rezultatų, reitingų ar signalų. Dokumentas parengtas peržiūrėjus kodą (`v5/`, `v4/`, `v3/`) ir ataskaitas V5 2 – 4.4.1.

Susiję dokumentai:
- `INVESTAI_V6_FEATURE_GAP_ANALYSIS.md` – požymiai;
- `INVESTAI_V6_TARGET_SPECIFICATION.md` – tikslai;
- `INVESTAI_V6_VALIDATION_PROTOCOL.md` – validacija;
- `INVESTAI_V6_MODEL_EXPERIMENT_PLAN.md` – eksperimentai.

## 1. Atspirties taškas (patvirtinti faktai)

| Faktas | Šaltinis | Pasekmė V6 |
|---|---|---|
| Augimas (`biz25`) – HGB AUC 0,829, baseline `last_growth` 0,601 | V5 2 etapas | Verslo augimo prognozė turi realų signalą. Tai pagrindas Hidden Gems verslo sluoksniui |
| Kokybė (`quality_next`) – HGB 0,902, bet paprasta kokybės taisyklė 0,836, FCF maržos taisyklė 0,819 | V5 2 etapas | Modelio prieaugis prieš paprastas taisykles nedidelis (+0,066). V6 privalo lyginti su stipriomis paprastomis taisyklėmis ir parsimoniniais modeliais |
| Financial Survival neveikia įmonėms su kainomis; „su kainomis“ ≈ „išliko iki šiandien“ (AUC 0,982) | 4.4, 4.4.1 | Survival lieka **išjungtas**. `distress36_clean_v1` – tik aprašomasis |
| Grąžos prognozė (r2x36 0,533, r5x60 0,594) nenugalėjo stiprių paprastų taisyklių (vertinimas 0,564, volatilumas 0,629) | V5 2 etapas | Stock Prediction šeima pradeda nuo nulinės hipotezės: „pranašumo nėra“ |
| Severe36 HGB 0,861 prieš volatilumą 0,818 (įrodyta, bet išlikimo šališkumas) | V5 2 etapas | Rizikos (nuostolio) tikslai – atskirai nuo grąžos tikslų |
| Atsitiktinis baseline'as teisingas, bet viena sėkla gali nukrypti (z = −2,74) | 4.4.1 | Atsitiktinis etalonas – tik pasiskirstymas (≥ 1 000 sėklų arba analitinė nulinė hipotezė) |
| 10-K skaidytuvas: 93/100 automatiškai, 5 registruoti defektai | 4.4.1 | 10-K teksto požymiai – tik su `confidence = ok` ir defektų žyma |
| SIC 6324 – draudikai, neįtraukiami; bankai ir draudikai neįtraukiami į 4 strategijas | 4.3, 4.4.1 | Galioja visoms V6 šeimoms |
| 13F – tik aprašomasis | D3, 4.4 | **Ne atrankos požymis** jokioje šeimoje |

## 2. Principai

1. **Trys nepriklausomos modelių šeimos:** atskiri tikslai, požymių rinkiniai, mokymas, validacija ir sprendimai. Šeimos nesudaromos į vieną bendrą balą.
2. **Verslo tikslai ≠ grąžos tikslai.** Verslo modelis (augimas, kokybė) niekada nevertinamas grąžos metrika kaip savo įrodymas, ir atvirkščiai. Strategijos sluoksnyje jie gali būti derinami tik iš anksto registruota taisykle.
3. **Kokybė ≠ vertinimas.** Q&V šeimoje verslo kokybės modelis ir vertinimo (kainos) komponentas yra atskiri. Vertinimas nėra mokomas modelis – tai iš anksto apibrėžtas skaičiavimas (4 sk.).
4. **NO ACTION visada leidžiamas.** Kiekviena šeima ir strategija gali grąžinti „nėra kandidatų“. Tai vertinama kaip „pinigai etalone“, ne praleidžiama.
5. **Jokio modelio priėmimo vien pagal AUC** (validacijos protokolas, 7 sk.).
6. **Išlikimo šališkumas žymimas visur, kur yra kainos.** Kol nėra licencijuoto kainų šaltinio su delistinguotomis įmonėmis (D1), visi grąžos rezultatai yra tiriamieji ir sprendimo galios neturi.
7. **Išjungta:**
   - Financial Survival;
   - `distress36_clean_v1` kaip reitingo įvestis;
   - 13F kaip atrankos požymis;
   - AI tyrimų sluoksnis kaip modelio įvestis.

   Šių sąlygų V6 nekeičia.
8. **Nieko viešai:** jokių išvesčių svetainėje, Telegram ar `main` šakoje. Visi rezultatai – tik V5/V6 šakoje.

## 3. Bendras konvejeris (visoms šeimoms)

```
SEC companyfacts / submissions / 8-K / FSN / 10-K (PIT)  ─┐
Yahoo kainos (tik su kainomis, tiriamieji)               ─┤
                                                          ▼
 [1] Visata datai t (listinguota t; finansų institucijos ir 6324 – neįtrauktos; tinkamumas D4)
 [2] Požymių saugykla (PIT: filed ≤ t; versijuota; kilmė; trūksta ≠ 0)
 [3] Tikslų saugykla (versijuoti tikslai; būsenos complete / incomplete / exit / gap; kilmė)
 [4] Šeimos modeliai (A, B, C) – walk-forward, embargo, užšaldytas holdout
 [5] Kalibracija (tik jei rodoma tikimybė; atskirai nuo rikiavimo)
 [6] Strategijos sluoksnis (tik po patvirtinimo; iš anksto registruotos taisyklės; NO ACTION)
 [7] Write-once snapshot'ai (perspektyvus įrodymas; SHA manifestas)
```

Šiame etape aprašomi [2]–[5]. [6] ir [7] – tik architektūra, neįgyvendinama.

## 4. A. Hidden Gems AI

**Paskirtis:** rasti mažas ir vidutines įmones (D4: 50 mln. – 2 mlrd. $), kurių verslas greitai ir tvariai auga. Grąžos tikimybė vertinama atskirai.

| Komponentas | 1–3 m. (`hg_short`) | 3–10 m. (`hg_long`) |
|---|---|---|
| Verslo tikslai | `hg_biz_g12` (= `biz25`, +25 % TTM pajamų per 4 ketv.); `hg_biz_g36` (TTM pajamos ×1,75 per 36 mėn. ir veiklos marža nepablogėjo > 5 p. p.) | `hg_biz_g60` (TTM pajamos ×2,5 per 60 mėn. ir TTM veiklos pelnas > 0 pabaigoje) |
| Grąžos tikslai (atskirai, Stock Prediction šeimos apibrėžimai) | `ret_rel_iwm_36`, `r2x36` | `ret_rel_iwm_60`, `r5x60` |
| Rizikos filtrai (ne modelis) | Pinigų rezervas < 1 m. be finansavimo; 8-K 1.03 / 2.04 / 4.02 per 365 d.; neigiamas kapitalas su deginimu | Tie patys + praskiedimas > 15 % per metus |
| Požymiai | Augimas, ketvirtiniai (akceleracija), marža, praskiedimas, koncentracija, 8-K; rinkos – tik grąžos modeliuose | Tie patys + ilgesni langai (3–5 m. CAGR, maržų trajektorija) |
| Perbalansavimas | Ketvirtį | Metus |
| Visata | Su kainomis ir be kainų (verslo tikslai); tik su kainomis (grąžos tikslai) | Tas pats |

**Horizontas 3–10 m.:**
- 2012–2021 m. duomenyse matomas tik **5 m.** horizontas (60 mėn. langai baigėsi tik 2012–2020 m. kohortoms).
- 7–10 m. tikslai neišmatuojami. `hg_long` vertinamas 60 mėn. tikslais kaip proxy, o ilgesnis horizontas – tik perspektyviai.
- Tai neišspręstas apribojimas.

## 5. B. Quality & Value AI

**Paskirtis:** rasti kokybiškas įmones (≥ 300 mln. $), kurių kaina nėra per didelė.

| Komponentas | 1–3 m. (`qv_short`) | 3–10 m. (`qv_long`) |
|---|---|---|
| Kokybės (verslo) tikslai | `qv_q12` (= `quality_next`); `qv_q36` – kiekvienais iš 3 metų TTM veiklos pelnas > 0 ir FCF > 0, ROIC proxy ≥ 8 %, praskiedimas ≤ 5 %/m. | `qv_q60` – tas pats 5 metus iš eilės |
| Vertinimo komponentas (ne mokomas) | `val_rank`: sektoriaus ir metų viduje procentilis iš EV/EBIT, FCF yield, EV/sales, P/B; ir nuosava istorija (5 m. procentilis). Svoriai lygūs, fiksuoti iš anksto | Tas pats, normalizuotas pelnas (3–5 m. vidurkis) |
| Derinimas | Tik strategijos sluoksnyje: kokybės modelio viršutinė dalis ∩ vertinimo ne viršutinis kvintilis (pigu arba vidutiniškai), iš anksto registruota taisyklė. Jokio bendro modelio | Tas pats |
| Grąžos ir rizikos vertinimas | `ret_rel_spy_12`, `ret_rel_spy_36`, MDD | `ret_rel_spy_60`, MDD |
| Perbalansavimas | Ketvirtį | Metus |

Kodėl vertinimas nemokomas:
- Kokybės modelis prognozuoja verslo rezultatą, o vertinimas – tai kaina, kurią sumokame.
- Sujungus juos į vieną mokomą modelį su grąžos tikslu, gautume dar vieną grąžos modelį, kuris iki šiol nepasitvirtino.

**Kritinė sąlyga:** kokybės modelis turi nugalėti ne tik atsitiktinį, bet ir paprastą kokybės taisyklę (0,836), FCF maržos taisyklę (0,819) ir parsimoninį logit (5–8 požymiai). Prieaugis turi būti ekonomiškai reikšmingas (Precision@K), o ne vien statistiškai.

## 6. C. Stock Prediction AI

**Paskirtis:** patikrinti, ar galima prognozuoti santykinę grąžą ir nuostolio riziką geriau už stiprias paprastas taisykles. Pradinė pozicija: **ne**.

| Tikslų grupė | Tikslai | Visata |
|---|---|---|
| Etalonui santykinė grąža | `ret_rel_spy_12`, `ret_rel_spy_36` (tolydi perteklinė bendra grąža) ir `top_q_rel_spy_*` (viršutinis kohortos kvintilis) | Su kainomis |
| Sektoriui santykinė grąža | `ret_rel_sector_12`, `ret_rel_sector_36` (prieš sektoriaus ETF) | Su kainomis |
| Retos didelės grąžos | `r2x36`, `r5x60` (esami V5 apibrėžimai) | Su kainomis |
| Nuostolio rizika | `severe36` (≤ 0,2×), `mdd50_12` (kainos nuosmukis ≥ 50 % per 12 mėn.), `underperf_severe_36` (≤ −50 % prieš SPY) | Su kainomis |

**Etalonai:**
- dydis, vertinimas, momentum, volatilumas, kokybės taisyklė, atsitiktiniai portfeliai (≥ 1 000);
- tos pačios dydžio grupės ir sektoriaus lygiavertis portfelis;
- IWM / SPY / sektoriaus ETF.

**Būtinos sąlygos:**
- grąžos rezultatai – tik tiriamieji, kol neišspręstas D1 (delistinguotų kainos);
- išėjimų scenarijai (bazinis / konservatyvus / optimistinis, kaip 4 etapo plane);
- išvada, kuri skiriasi tarp scenarijų, laikoma nepatikima.

## 7. Modelių algoritmai (bendri visoms šeimoms)

Logistinė regresija (L2 ir L1), Random Forest, HistGradientBoosting, XGBoost, LightGBM, CatBoost. Versijos užfiksuotos `requirements-v3.txt`: xgboost 3.4.1, lightgbm 4.7.0, catboost 1.2.10, scikit-learn 1.9.1; visos įdiegtos ir importuojamos.

Kiekvienas algoritmas vertinamas tais pačiais walk-forward langais, požymiais ir sėklomis. Hiperparametrai parenkami tik mokymo duomenyse – žr. eksperimentų planą.

## 8. Ką šis etapas sukuria ir ko nekuria

| Sukuriama | Nekuriama |
|---|---|
| 5 projektiniai dokumentai | Jokio modelio mokymo |
| Tikslų, požymių, validacijos ir eksperimentų specifikacija | Jokių reitingų, signalų, kainų tikslų, rekomendacijų |
| Atvirų rizikų sąrašas | Jokių pakeitimų produkcijoje, `main` šakoje, svetainėje, Telegram ar užšaldytuose V1–V4 rezultatuose |

## 9. Įgyvendinimo seka (kiekvienas žingsnis – tik su savininko patvirtinimu)

1. **V6.2 – požymių profiliavimas (be mokymo):** aprėptis, stabilumas (PSI), koreliacijų klasteriai, atrankos zondas kiekvienam požymiui. Tik mokymo metų duomenys.
2. **V6.3 – tikslų saugykla:** naujų tikslų skaičiavimas, kilmė ir aprėptis, PIT ir nuotėkio testai. Visatos pratęsimas 2022–2025 m. kohortoms (holdout'ui).
3. **V6.4 – holdout'o užšaldymas:** manifestas su SHA iki bet kokio modelio paleidimo.
4. **V6.5 – A ir B šeimų walk-forward eksperimentai** pagal planą (tik kūrimo kohortos).
5. **V6.6 – C šeimos eksperimentai** (tiriamieji).
6. **V6.7 – vienkartinis holdout vertinimas** iš anksto pasirinktais modeliais.
7. **V6.8 – strategijų sluoksnis ir perspektyvūs snapshot'ai** – tik po atskiro patvirtinimo.
