# InvestAI V6 – požymių auditas ir trūkumų analizė

Būsena: **projektas.** Auditas paremtas:
- požymių žodynu (`INVESTAI_V5_FEATURE_DICTIONARY.md`);
- kodu (`v5/features_v5.py`, `v3/features.py`, `v4/features_v4.py`, `v5/quarterly.py`, `v5/research/derived.py`);
- V5 2 etapo trūkumų statistika (`out_v5/stage2_results.json`) ir 4.3–4.4.1 auditais.

Nauji skaičiavimai neatlikti. Statistiniai požymių matai (koreliacijos, PSI, zondai) numatyti V6.2 žingsnyje, žr. 6 sk.

## 1. Esami 107 požymiai

| Grupė | Požymių | Naudojama modeliuose | Vid. trūkumas | Blogiausi (trūkumas) |
|---|---|---|---|---|
| Augimas | 13 | `fund` | 21,4 % | `rnd_g` 66,6 %, `gp_g` 47,7 %, `ni_g` 43,9 %, `ebitda_g` 38,2 %, `rev_cagr3` 29,7 % |
| Kokybė | 14 | `fund` | 23,7 % | `rnd_int` 65,3 %, `gm` 43,7 %, `fcf_conv` 37,2 %, `cash_conv` 35,2 %, `gm_up` 33,9 % |
| Sveikata | 14 | `fund` | 29,2 % | `lease_to_assets` 72,0 %, `debt_due12_to_cash` 60,9 %, `debt_g` 46,4 %, `int_cov` 46,3 % |
| Praskiedimas | 4 | `fund` (be `acq_int`) | 18,9 % | `eq_issue_assets` 32,2 %; `acq_int` neįtrauktas (V4 pildė 0) |
| Koncentracija | 7 | `fund` | 56,7 % | `conc_rev_unnamed` 90,8 %, `conc_ar_top1` 84,3 %, `conc_rev_top1` 73,9 % |
| Rinka | 18 | `all` (tik su kainomis) | 26,9 % | `ps_hist_pct` 49,6 %, `rs_sector12` 44,2 %, `ret12` 43,0 % (įmonės be kainų) |
| 8-K | 37 (modeliuose 28) | `fund` ir `all` | 11,9 % | `k8_days_since_*` 62–98 % (NaN = „niekada nebuvo“) |
| **Iš viso** | **107** | `fund` 79, `all` 97 | | |

Papildomai 4.3 etape paruošti 21 ketvirtiniai PIT požymiai (`v5/quarterly.py`), kurie modeliuose dar nenaudoti:
- aprėptis: `q_rev` 97,6 %, `q_rev_accel_pp` 93,1 %, `ttm_fcf` 86,0 %, `q_gm` 56,8 %, `q_debt_lt` 54,0 %, `q_cash_runway_y` 25,7 %;
- PIT perskaičiavimo skirtumų – 0.

Išvestinių rodiklių variklis (`derived.py`, 3–4.3 etapai) yra tyrimų ataskaitų sluoksnis, ne modelio požymiai. Jame yra `roic_proxy`, `cash_conversion`, `fcf_conversion`, `capex_to_cfo`, `sbc_to_revenue`, `capital_deployed_to_cfo`, maržų pokyčiai p. p. ir kt.

## 2. Esamų požymių problemos

### 2.1 Pertekliniai (dubliuojantys)

| Pora / grupė | Problema | Siūlymas |
|---|---|---|
| `ret12` ir `rs12` (= `ret12` − SPY `ret12`) | Toje pačioje kohortoje SPY grąža vienoda visoms įmonėms – skerspjūvyje rangai identiški. Modelyje skiriasi tik tarp metų (tai režimo informacija, galimas laiko nuotėkis) | Palikti tik vieną: `rs12` grąžos šeimai, kohortos viduje normalizuotą |
| `mom3`, `mom6`, `ret12` | Persidengiantys langai, stipri koreliacija | Pakeisti nepersidengiančiais: 1–3, 3–6, 6–12 mėn. (praleidžiant paskutinį mėnesį) |
| `ps` ir `ev_sales` | Skiriasi tik grynąja skola | Palikti `ev_sales` |
| `current_ratio` ir `quick_ratio` | Labai koreliuoti | Patikrinti V6.2; tikėtina palikti vieną |
| `debt_equity`, `liab_assets`, `neg_equity` | `debt_equity` – NaN, kai kapitalas ≤ 0, o `neg_equity` tai koduoja | Palikti `liab_assets` + `neg_equity` |
| 8-K punktų skaičiai ir kategorijų sumos (`k8_negative_severe_*` = 1.03 + 2.04 + 3.01 + 4.02) | Kategorijos yra tiesinės punktų sumos | Rinktis vieną lygmenį (kategorijas) – mažiau laisvės laipsnių |
| `rev_g` (TTM) ir ketvirtinis `q_rev_yoy` | Beveik tas pats signalas | Palikti abu tik jei V6.2 rodo papildomą informaciją (akceleraciją) |
| `gm` ir `q_gm`; `fcf_margin` ir `ttm_fcf_margin` | Dubliuoja | Vienas šaltinis – `quarterly.py` (naujesnis, su kilme) |

### 2.2 Nestabilūs (struktūriniai lūžiai ar nestacionari aprėptis)

| Požymis | Problema | Įrodymas | Siūlymas |
|---|---|---|---|
| `lease_to_assets` | ASC 842 nuo 2019 m. – iki tol iš esmės nėra | 72 % trūksta | Nenaudoti iki 2019 m. arba tik su laiko žyma; kitaip modelis išmoksta laikotarpį |
| Koncentracijos grupė | Atskleidimų dalis augo nuo 6 % (2012) iki 45 % (2021) | V5 duomenų kokybė | `conc_no_disclosure` koduoja metus. Naudoti tik `conc_disclosed` ir reikšmes, ne būsenos žymes |
| `rnd_g`, `rnd_int` | R&D žymimas tik daliai įmonių (66 % trūksta) | V5 | Trūkumas = „neatskleidžia“, ne 0. Laikyti tik su indikatoriumi |
| `cash_runway_y` | Dirbtinė riba 10, kai FCF ≥ 0 – sumaišytos dvi skirtingos būsenos | Kodas | Išskaidyti: `fcf_positive` (0/1) + `runway_y` tik deginančioms |
| `burn_to_cash` | 0, kai FCF ≥ 0 – sumaišo „nedegina“ ir „mažai degina“ | Kodas | Kaip aukščiau |
| Rinkos požymiai | 2012 m. 36 % trūksta, 2021 m. 18 % | V5 | Aprėptis priklauso nuo išlikimo (kainos ≈ išlikę) |
| Bankų pajamos | Žymos neišsamios (4.4) | 4.4 SIC auditas | Bankai neįtraukiami; jokių pajamų požymių bankams |

### 2.3 Galimas nuotėkis ir atrankos kodavimas

| Rizika | Kur | Pobūdis | Siūlymas |
|---|---|---|---|
| **Kainų buvimas ≈ išlikimas** (AUC 0,982) | Visi `all` rinkinio požymiai | Rinkos požymiai yra tik išlikusioms įmonėms | Verslo tikslams naudoti tik `fund` rinkinį; grąžos tikslams – tik tiriamieji rezultatai |
| Dydžio matas skiriasi pagal grupę | `log_mcap` / `mcap` (su kainomis – kapitalizacija, be kainų – public float) | Dydis koduoja grupę (4.4: dydžio AUC kainų buvimui 0,669) | Verslo modeliuose dydžio požymis – public float **abiem grupėms** (vienodas matas) arba visai be dydžio |
| Istorijos ilgis ir „pastovumo“ požymiai (`rev_consistency`, `op_consistency`, `cfo_pos_share` per ≤ 8 ketv.) | Naujos įmonės turi mažiau ketvirčių | Istorijos ilgis koduoja išlikimą (AUC 0,606) | Normalizuoti pagal ketvirčių skaičių ir pridėti `n_quarters` kaip atskirą, stebimą požymį |
| Dabartinis SIC istorinėms datoms | `sector`, `rs_sector12`, `fin_class` | ~7 % įmonių-metų SIC kitas (4.4) | Naudoti antraštės SIC, galiojusį datai t (4.4 duomenys yra) |
| Yahoo `adjclose` | Grąžos | Atgaliniai koregavimai vienodai keičia abu galus – santykiui įtakos nėra | Palikti; testas, kad kainos ≤ t |
| `quality` baseline užpildo trūkstamus 0,5 | `v3/validation_v3.baseline_score` | Paslėptas užpildymas (ne požymis) | Dokumentuoti; V6 baseline'ams – atskira versija su trūkumo traktavimu |
| 13F | – | Nenaudojama | Lieka neįtraukta (D3) |
| Tikslas tarp požymių | – | Esami PIT testai tai tikrina | Išlaikyti testus |

### 2.4 Nepakankama istorinė aprėptis (≥ 60 % trūksta)

`lease_to_assets` (72 %), `rnd_g` (67 %), `rnd_int` (65 %), `debt_due12_to_cash` (61 %), `conc_rev_unnamed` (91 %), `conc_ar_top1` (84 %), `conc_rev_top1` / `n10` / `named_sum` (74 %), `k8_days_since_*` (62–98 %; NaN = niekada – tai informacija, ne trūkumas), `q_cash_runway_y` (74 %).

**Siūlymas:**
- palikti tik su trūkumo indikatoriumi;
- logit modeliuose – tik požymiai su ≥ 60 % aprėptimi;
- medžių modeliuose leisti, bet vertinti ablacija.

## 3. Trūkstami požymiai (siūlomi)

Visi siūlomi požymiai – PIT (`filed ≤ t`, anksčiausia pateikta versija), trūkstama reikšmė = NaN (niekada 0), su kilme (XBRL žyma, laikotarpis, pateikimo data). Aprėptis – įvertis iš žinomų XBRL praktikų; tiksliai bus matuojama V6.2.

### 3.1 Kokybė ir pelningumas (B šeima, A – antraeiliai)

| Požymis | Formulė | Ekonominis pagrindas | Istorinis prieinamumas | Laukiamas trūkumas | Kilmė | Apribojimai |
|---|---|---|---|---|---|---|
| `gp_assets` | TTM bendrasis pelnas / vid. turtas | Bendrojo pelningumo premija (Novy-Marx 2013) | 2009+ (companyfacts) | ~45 % (kaip `gm`) | `GrossProfit` arba pajamos − savikaina; `Assets` | Daug paslaugų įmonių nežymi GP |
| `accruals` | (TTM NI − TTM CFO) / vid. turtas | Pelno kokybė; didelius kaupimus seka silpnesni rezultatai (Sloan 1996) | 2009+ | ~10 % | `NetIncomeLoss`, `NetCashProvidedByOperatingActivities`, `Assets` | Įsigijimai iškreipia |
| `roic_proxy` (perkelti iš DM) | Veiklos pelnas / vid.(IC_t, IC_t−1); IC = kapitalas + skola − pinigai | Kapitalo grąža – kokybės branduolys | 2009+ | ~25 % | DM variklio formulė (viena formulė abiem sluoksniams) | Prieš mokesčius; IC ≤ 0 → NaN; bankams netaikoma |
| `roe` | TTM NI / vid. kapitalas (kai > 0) | Klasikinis pelningumas | 2009+ | ~15 % | `StockholdersEquity` | Neigiamas kapitalas → NaN |
| `margin_stab_5y` | Metinių veiklos maržų SD per 5 m. | Pastovumas = kokybė (konkurencinis pranašumas) | Reikia 5 m. istorijos → 2014+ | ~40 % | Metiniai 10-K faktai | Jaunos įmonės – NaN (koduoja istorijos ilgį) |
| `incremental_margin` | Δ TTM veiklos pelnas / Δ TTM pajamos (tik kai Δ pajamų > 5 %) | Veiklos svertas, mastelio ekonomija | 2009+ | ~40 % | Kaip aukščiau | Nestabilus, kai Δ maža – riba |
| `capex_to_dep` | TTM capex / TTM nusidėvėjimas | Reinvestavimas prieš palaikymą | 2009+ | ~30 % | `PaymentsToAcquirePropertyPlantAndEquipment`, `DepreciationDepletionAndAmortization` | Žymos skiriasi |
| `fcf_minus_sbc_margin` | (FCF − SBC) / pajamos | SBC – tikra išlaida | 2009+ | ~20 % | DM formulė | – |
| `dso_chg`, `dio_chg` | Gautinų sumų / atsargų dienų pokytis per metus | Ankstyvas pajamų kokybės įspėjimas | 2009+ | 20–50 % | `AccountsReceivableNetCurrent`, `InventoryNet` | Paslaugų įmonės neturi atsargų |
| `deferred_rev_g` | Atidėtųjų pajamų metinis augimas | Ateities pajamų rodiklis (prenumeratos) | 2009+; ASC 606 pakeitė žymas 2018 | ~70 % | `ContractWithCustomerLiability` / `DeferredRevenue` | Struktūrinis lūžis 2018 |
| `rpo_to_rev` | Likę įsipareigojimai (RPO) / TTM pajamos | Užsakymų portfelis | **Tik nuo 2018** (ASC 606) | ~80 % | `RevenueRemainingPerformanceObligation` | Neprieinama 2012–2017 – nenaudoti mokyme, kol nėra pakankamai metų |

### 3.2 Augimas (A šeima)

| Požymis | Formulė | Pagrindas | Prieinamumas | Trūkumas | Kilmė | Apribojimai |
|---|---|---|---|---|---|---|
| `q_rev_accel_pp` (perkelti iš 4.3) | Ketvirtinio metinio augimo pokytis p. p. | Akceleracija – stipriausias trumpo augimo signalas | 2010+ | ~7 % | `quarterly.py` | Sezoniškumas – tik metai prieš metus |
| `rev_per_share_g` | (pajamos / akcijos) metinis augimas | Augimas be praskiedimo | 2009+ | ~10 % | Pajamos ir `dei:EntityCommonStockSharesOutstanding` | Akcijų skaičiaus datos nesutampa su laikotarpiu |
| `rule_of_40` | Pajamų augimas + FCF marža | Augimo ir pelningumo kompromisas (SaaS praktika) | 2009+ | ~15 % | Iš esamų | Netinka cikliniams sektoriams |
| `organic_g_proxy` | Pajamų augimas − (įsigijimų išlaidos / pajamos) | Atskirti organinį augimą | 2009+ | ~25 % | `PaymentsToAcquireBusinessesNetOfCashAcquired` | Grubus proxy; V4 `acq_int` buvo 0 pildomas – naujas skaičiavimas su NaN |
| `rev_cagr5` | 5 m. pajamų CAGR | Ilgalaikis augimas (`hg_long`) | 2014+ (5 m. istorija) | ~40 % | Metiniai faktai | Koduoja istorijos ilgį |
| `gross_profit_g` per akciją | GP / akcijos – augimas | Kokybiškas augimas | 2009+ | ~45 % | – | GP aprėptis |

### 3.3 Vertinimas (B šeima – tik vertinimo komponente; C šeima)

| Požymis | Formulė | Pagrindas | Prieinamumas | Trūkumas | Kilmė | Apribojimai |
|---|---|---|---|---|---|---|
| `ev_ebit` | EV / TTM veiklos pelnas (tik > 0) | Vertinimas be kapitalo struktūros iškraipymo | Su kainomis | ~35 % | Kainos (Yahoo) + XBRL | Licencija: kainos – tik vidiniai tyrimai (D2) |
| `fcf_yield_norm` | 3 m. vidutinis FCF / kapitalizacija | Mažesnis vienų metų triukšmas | Su kainomis, 2012+ | ~35 % | – | Koduoja istorijos ilgį |
| `shareholder_yield` | (dividendai + supirkimai − akcijų išleidimas) / kapitalizacija | Kapitalo grąžinimas | Su kainomis | ~25 % | DM `shareholder_returns` | – |
| `val_sector_pct` | Vertinimo procentilis sektoriaus ir metų viduje | Santykinis pigumas | Su kainomis | Kaip pagrindinio | Skerspjūvis datai t (tik įmonės su `filed ≤ t`) | Sektorius – istorinis SIC |
| `val_own_hist_pct` | P/S arba EV/EBIT procentilis tarp 20 praeities ketvirčių | Pigumas savo istorijos atžvilgiu | Su kainomis, 5 m. istorija | ~50 % | Esamas `ps_hist_pct` (12 ketv.) pratęstas | Koduoja istorijos ilgį |

### 3.4 Rizika ir rinka (C šeima)

| Požymis | Formulė | Pagrindas | Prieinamumas | Trūkumas | Kilmė | Apribojimai |
|---|---|---|---|---|---|---|
| `idio_vol36` | Mėnesinių grąžų regresijos prieš SPY liekanų SD (36 mėn.) | Idiosinkratinio volatilumo anomalija; nuostolio rizika | Su kainomis | ~40 % | Yahoo mėnesinės kainos | Reikia 24+ mėn. istorijos |
| `beta36`, `downside_beta36` | Regresija prieš SPY (visi / tik neigiami mėnesiai) | Sisteminė rizika | Su kainomis | ~40 % | – | Triukšminga mažoms įmonėms |
| `mdd36` | Maksimalus nuosmukis per 36 mėn. | Rizikos istorija | Su kainomis | ~40 % | – | – |
| `amihud_illiq` | Vid. |grąža| / $ apyvarta | Nelikvidumo premija ir sandorių kaštai | Su kainomis (dienos duomenys) | ~30 % | Yahoo dienos kainos (jau naudojamos `liq`) | Licencija (D2) |
| `mom_12_1` | Grąža t−12 … t−1 mėn. | Standartinis momentum (be trumpalaikio atšokimo) | Su kainomis | ~45 % | – | Dubliuoja `ret12` – pakeisti, ne pridėti |

### 3.5 Įvykiai, valdymas ir tekstas (visos šeimos; nauji SEC šaltiniai)

| Požymis | Formulė | Pagrindas | Prieinamumas | Trūkumas | Kilmė | Apribojimai |
|---|---|---|---|---|---|---|
| `going_concern` | 1, jei 10-K auditoriaus išvadoje / pastabose yra „substantial doubt … going concern“ | Stiprus žlugimo ir praskiedimo signalas | 10-K tekstas (`filed ≤ t`) | Reikia skaidytuvo (93/100) | 10-K HTML (SEC) | Teksto paieškos klaidos; skaidytuvo defektai → `insufficient_data` |
| `insider_net_buy_12m` | Atvirų rinkos pirkimų − pardavimų (Form 4, kodai P / S) skaičius ir suma per 12 mėn. | Vidinės informacijos signalas (Lakonishok & Lee 2001; Cohen, Malloy, Pomorski 2012) | SEC Insider Transactions Data Sets (nuo 2006 m., ketvirtiniai) | Mažoms įmonėms dažnai 0 (tikras nulis) | SEC (nemokamai; licencijų registras – naujas įrašas) | Reikia CIK susiejimo (emitento CIK yra) ir išankstinio PIT testo |
| `auditor_change`, `restatement` | Jau yra (8-K 4.01, 4.02) | – | – | – | – | – |
| `risk_factor_len_chg` | 1A teksto ilgio metinis pokytis | Naujos rizikos | 10-K tekstas | Skaidytuvo kokybė | 10-K | Silpnas signalas; tik ablacijoje |
| `late_filing` | NT 10-K / NT 10-Q per 365 d. | Apskaitos problemos | SEC submissions | Tikras nulis | `NT 10-K` formos | – |

### 3.6 Makro ir režimas (tik C šeimai)

| Požymis | Formulė | Pagrindas | Prieinamumas | Kilmė | Apribojimai |
|---|---|---|---|---|---|
| `term_spread`, `rate_level` | 10 m. − 3 mėn. iždo pajamingumas; 10 m. lygis | Rinkos režimas | FRED (vieši) | Naujas šaltinis → licencijų registro įrašas (REQUIRES_REVIEW) | Visoms įmonėms vienodas skerspjūvyje – naudingas tik sąveikose; perdėto pritaikymo rizika |
| `mkt_drawdown` | SPY nuosmukis nuo 12 mėn. maksimumo | Režimas | Yahoo | – | Tas pats |

## 4. Galimai naudingos sąveikos (tikrinamos tik ablacija, ne rankiniu atrinkimu pagal testą)

| Sąveika | Formulė | Hipotezė |
|---|---|---|
| Augimas × pelningumas | `rev_g` × 1(`fcf_margin` > 0) arba `rule_of_40` | Pelningas augimas tvaresnis |
| Augimas × praskiedimas | `rev_g` − `dilution` (`rev_per_share_g`) | Augimas, finansuotas akcijomis, mažiau vertingas akcininkui |
| Augimas × vertinimas | `ev_sales` / (1 + `rev_g`) | Brangumas, pakoreguotas augimui |
| Kokybė × vertinimas | Kokybės rangas − vertinimo rangas | QARP; **tik strategijos sluoksnyje**, ne kokybės modelyje |
| Deginimas × rezervas | `burn_to_cash` × 1(`runway_y` < 1,5) | Finansavimo poreikis → praskiedimas |
| Kaupimai × augimas | `accruals` × `rev_g` | Agresyvi apskaita augančiose įmonėse |
| Momentum × kokybė | `mom_12_1` × kokybės rangas | Momentum kokybiškose įmonėse patikimesnis |
| Dydis × augimas | Augimo požymiai dydžio grupės viduje (procentiliai) | Dydžiui neutralūs signalai |

Medžių modeliai sąveikas randa patys, todėl rankinės sąveikos tikrinamos tik logit ir parsimoniniuose modeliuose. Visos pridėtos sąveikos skaičiuojamos į daugkartinių testų šeimą.

## 5. Išvestinių rodiklių variklio (DM) integracija

- **Problema:** tie patys rodikliai (FCF, maržos, ROIC proxy) skaičiuojami dviejose vietose: `features_v5` (modeliai) ir `derived.py` (ataskaitos). Galimi neatitikimai.
- **Siūlymas:** vienas formulių modulis (`v6/formulas.py`), naudojamas ir požymių saugyklos, ir DM variklio. Kiekvienas rodiklis turi:
  - ID ir formulę;
  - įvestis su XBRL žymomis;
  - laikotarpio taisykles (330–400 d. metams, palyginami laikotarpiai);
  - trūkumo taisyklę (NaN, ne 0);
  - ribinius atvejus (neigiama bazė, ženklo pokytis, IC ≤ 0);
  - nesuderinamumą su finansų institucijomis.
- **Testas:** kiekvienos įmonės ir datos tos pačios formulės reikšmė abiejuose sluoksniuose sutampa.

## 6. V6.2 profiliavimo užduotys (prieš bet kokį mokymą; tik kūrimo kohortos)

1. Aprėptis pagal metus, kainų buvimą, dydį, sektorių (kiekvienam esamam ir naujam požymiui).
2. Stabilumas: PSI tarp gretimų metų; struktūrinių lūžių paieška (2018 ASC 606, 2019 ASC 842).
3. Koreliacijų klasteriai (Spearman |ρ| > 0,9) → po vieną atstovą iš klasterio logit modeliams.
4. Atrankos zondas: kiekvieno požymio ir jo trūkumo indikatoriaus AUC kainų buvimui (4.4 metodas). Požymiai su AUC > 0,65 žymimi.
5. PIT testai naujiems požymiams: perskaičiavimas iš faktų, nupjautų ties t, turi duoti tą pačią reikšmę.
6. Formulių atitikimo testas (DM ↔ požymių saugykla).

Rezultatas – užšaldytas požymių sąrašas (`feature_set_v6.json` su SHA) prieš eksperimentus. Vėliau pridėti požymiai – tik nauja versija ir nauji eksperimentai daugkartinių testų šeimoje.
