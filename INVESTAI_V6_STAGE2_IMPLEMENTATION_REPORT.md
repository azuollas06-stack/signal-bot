# InvestAI V6.2 – įgyvendinimo ataskaita (požymių profiliavimas, be mokymo)

**Būsena:** baigta, laukiama savininko patvirtinimo. V6.3 nepradėtas.

| | |
|---|---|
| Savininko patvirtinimas | „OWNER APPROVAL — INVESTAI V6.2 FEATURE PROFILING“, 2026-12-06 13:01 |
| Šaka | `investai-v5-hybrid-intelligence` |
| Kodas | `23e36a2`, `a561ca1`, `aaabbad` – taisyklės ir ribos užfiksuotos **prieš** paleidimą |
| Paleidimas | GitHub Actions `47643988739` (2026-12-06 11:28–12:05 UTC), rezultatų commit `7fa49a3` |
| Duomenų versija | `v6s2-v4-4dd707e2041306f1-41ae2acf`; lentelės SHA-256 `133511da…eefe9` |
| Testai | 225 / 225 (V2–V5 199 + V6.2 26) |

## 1. Ribų laikymasis

| Reikalavimas | Būsena |
|---|---|
| Joks modelių mokymas, hiperparametrų derinimas | Nėra. Zondai – tik vienmačiai rangų AUC; daugiamatis zondas sąmoningai nedarytas |
| H1 tikslų neskaičiuoti | Neskaičiuoti. V4 `biz_label` (būsimų pajamų etiketė) šiame procese išjungtas. Apsauga: lentelėje nėra jokių tikslų stulpelių; tik 2012–2021 kohortos |
| Reitingų, signalų, rekomendacijų, kainų tikslų | Nėra |
| Mokamų API ar duomenų | Nėra (SEC, FRED – nemokami; Yahoo – esama grandinė) |
| Produkcija, `main`, svetainė, Telegram | Nekeista |
| Užšaldyti V1–V5 rezultatai, `research_registry` | Nekeista. Nauji failai tik `out_v6/stage2/`, `v6/`, `INVESTAI_V6_STAGE2_*` |
| Financial Survival | Išjungtas – nenaudojamas jokiame V6 rinkinyje |
| 13F | Nėra tarp požymių (testas) |
| NO ACTION | Nepaveikta (strategijų sluoksnis nekeistas) |
| Fiksuotos tikslų ribos | ROIC ≥ 8 %, akcijų prieaugis ≤ 5 %/m., Hidden Gems marža blogėja ≤ 5 p. p., kokybės blogėjimas > 10 p. p. – užregistruota; V6.2 jų nenaudoja ir nekeičia |

## 2. Kas sukurta

| Failas | Paskirtis |
|---|---|
| `v6/formulas.py` | Vienas formulių šaltinis (DM ribiniai atvejai) |
| `v6/dm_check.py` | V6 formulių ir DM variklio suderinamumas |
| `v6/features_v6.py` | 22 nauji finansiniai, 12 rinkos, 2 skerspjūvio požymiai ir 4 sąveikos; istorinis SIC; V6 XBRL žymos (supirkimai, dividendai, gautinos sumos, atidėtosios pajamos, RPO) |
| `v6/nt_filings.py` | NT 10-K / 10-Q pranešimai (SEC submissions) |
| `v6/form4.py` | SEC Form 3/4/5 – atsisiuntimas su kilme ir SHA-256, PIT požymiai |
| `v6/fred.py` | FRED / ALFRED: teisių žymos, vintažai kiekvienai kohortos datai, PIT reikšmės |
| `v6/profile.py` | Aprėptis, PSI ir lūžiai, Spearman klasteriai, atrankos zondai, **iš anksto užregistruotos užšaldymo taisyklės** |
| `v6/registry.py`, `v6/data_sources_v6.json` | Pilnas 183 požymių ir V6 šaltinių registras |
| `v6/h1_audit.py` | 2023/2024 holdout kandidatų auditas be rezultatų |
| `v6/run_v62.py`, `v6/report_v62.py` | Paleidimas ir lentelės |
| `.github/workflows/v6_stage2.yml` | FS&Notes (11 m.), Form 4, FRED, profiliavimas |
| `tests/test_v6_stage2.py` | 26 testai |

**Rezultatai** (`out_v6/stage2/`):
- `results.json`;
- `feature_registry_v6.json`;
- **`feature_set_v6.json` + `.sha256`**;
- `h1_audit.json`;
- `form345_provenance.json`, `fred_meta.json`;
- `pytest.txt`, `tables/`.

## 3. Užšaldytas požymių rinkinys

`out_v6/stage2/feature_set_v6.json`:

| | |
|---|---|
| SHA-256 (kanoninis JSON be `sha256` lauko) | **`b7ece3bd206ec3fbadf46411f97cd7a399b7108da371327f28af9e6c6a9bc73c`** (patikrinta perskaičiuojant) |
| Registro požymių SHA-256 | `a90ccdfa7e8923d675d8f49c1b59adfcd18f53f0d2b4a19e3744ad94c1681f75` |
| Užšaldyta | 2026-12-06 12:05 UTC; failas neperrašomas (paleidimas atsisako, jei jau yra – testas) |

| Rinkinys | Požymių | Iš jų nauji V6 | Paskirtis |
|---|---|---|---|
| `fund_v6_tree` | 115 | 25 | A, B šeimos – medžiai (įmonės su kainomis ir be) |
| `fund_v6_logit` | 72 | 12 | A, B – logit / parsimoniniai |
| `all_v6_tree` | 146 | 39 | C šeima – medžiai (tik su kainomis) |
| `all_v6_logit` | 89 | 17 | C – logit |
| `profiling_only` | 13 | – | Form 4 (8) ir FRED (5) – ne modelio požymiai |
| Pašalinta | 24 | 3 | Žr. žemiau |

**Statusai iš 183:** kandidatai 146, profiling_only 13, pašalinta 24.

**Pašalinta (24):**

| Taisyklė | Požymiai |
|---|---|
| E1 (PIT) | `ps_own_hist20` – žr. PIT ataskaitą; tikėtina, testo konstrukcijos efektas |
| E3 (ankstesni sprendimai) | `acq_int`; 9 V5 nenaudoti 8-K požymiai |
| E4 (aprėptis < 10 %) | `conc_rev_unnamed`, `k8_days_since_bankruptcy`, `rpo_to_rev` |
| E5 (tik po lūžio) | `lease_to_assets` |
| E7 (dublikatai) | `q_rev_yoy`, `q_rev_yoy_prev`, `ttm_fcf_margin`, `ttm_sbc_rev`, `q_current_ratio`, `runway_burn_y`, `conc_no_disclosure`, `eq_issue_mcap`, `k8_dilutive_365d` |

**Žymos kandidatams:**

| Žyma | Kiekis | Reikšmė |
|---|---|---|
| R1 | 34 | Aprėptis < 60 % |
| R2 | 22 | Klasterio ne atstovas |
| R3 | 9 | Aprėpties šuolis |
| F1 | 55 | Atrankos rizika |
| F2 | 33 | Didelis dreifas |

Neleidžiami trūkumo indikatoriai – 23 požymiai.

**Rinkinys – tik kandidatų sąrašas V6.3+ eksperimentams.** Jis nereiškia, kad požymiai naudingi: naudingumas nevertintas, nes tam reikėtų mokymo.

## 4. Pagrindiniai radiniai

1. **Lentelė:** 26 073 eilutės (15 390 su kainomis), 5 017 įmonių. Nuo 4.3 skiriasi +5 eilutėmis dėl naujesnio atsisiuntimo.
2. **Aprėptis:** finansiniai požymiai stabilūs per metus (~69–72 %). Bankų ir draudikų aprėptis 47–52 %; jie A/B šeimose vis tiek neįtraukiami. → `INVESTAI_V6_STAGE2_FEATURE_COVERAGE.md`
3. **Dreifas:** 33 požymiai su dideliu dreifu. Priežastys: rinkos režimas (momentum, volatilumas), COVID 2021 bazė (augimas), XBRL istorijos pradžia (kelių metų požymiai), ASC 842 / 606, `downside_beta36` apibrėžimas. → `INVESTAI_V6_STAGE2_PSI_CORRELATION.md`
4. **Koreliacijos:** 23 klasteriai; 9 tikslūs dublikatai (dažniausiai 4.3 ketvirtiniai = V3 tas pats skaičiavimas).
5. **Atranka:**
   - kainuotos įmonės šiandien listinguotos 98,8 %, nekainuotos – 2,25 %;
   - tarp kainuotų dydis, pelningumas ir volatilumas stabiliai atskiria vėliau išnykusias (AUC 0,66–0,82);
   - mišrus dydžio matas prideda signalo (0,667 prieš 0,616 vienodam matui). → `INVESTAI_V6_STAGE2_SELECTION_BIAS.md`
6. **PIT ir formulės:**
   - visi nauji požymiai, išskyrus `ps_own_hist20`, – 0 skirtumų;
   - V6 formulės ir DM variklis sutampa 2 000 / 2 000 kiekvienam iš 12 rodiklių;
   - esami V3 rodikliai sutampa su DM 100 %, kai abu turi reikšmę.

   → `INVESTAI_V6_STAGE2_PIT_VALIDATION.md`
7. **Form 4:** 48 / 48 ketvirčiai, 1,30 mln. sandorių, aprėptis 99,5 %.
8. **FRED:** 3 serijos, visos „Public Domain“; ALFRED vintažai 10 / 10 datų; PIT pažeidimų 0. → `INVESTAI_V6_STAGE2_FORM4_FRED_SOURCES.md`

## 5. H1 holdout kandidatų auditas (2023-12-31, 2024-12-31)

**Metodas:** `v6/h1_audit.py` → `out_v6/stage2/h1_audit.json`.
- H1 tikslai **neskaičiuoti**, rezultatai **neskaityti**.
- Iš snapshot'ų CSV skaitytos tik antraštės.
- Tikrinta: manifestai, metaduomenys, SHA-256, kodas, žurnalai, rezultatų failai ir visų šakų git istorija.

### 5.1 Esami snapshot'ai

| Failas | Sukurta | Mokymo metai | SHA-256 | Rezultatų stulpelių |
|---|---|---|---|---|
| `prediction_snapshots/2023-12-31_future_cohort.csv` (V3, 2 230) | 2026-12-04 | 2012–2020 (y10x60: 2012–2018) | Atitinka | Nėra (tik `p_*`, `pct_*`) |
| `prediction_snapshots/2024-12-31_future_cohort.csv` (V3, 2 330) | 2026-12-04 | 2012–2021 (y10x60: 2012–2019) | Atitinka | Nėra |
| `prediction_snapshots/v4/2023-12-31_confirmatory.csv` (V4, 2 229) | 2026-12-04 | 2012–2020 | Atitinka | Nėra |

**Visi H1 snapshot'ai yra retrospektyvūs.** Jie sukurti 2026-12-04, kai 12 mėn. langai jau buvo pasibaigę. Prognozės naudojo tik PIT duomenis, bet sukurtos turint 2026 m. duomenų atsisiuntimą.

### 5.2 Ar rezultatai buvo peržiūrėti ar naudoti sprendimams

| Patikra | Radinys |
|---|---|
| V4 patvirtinamojo vertinimo failas (`INVESTAI_V4_CONFIRMATORY_RESULT.json`) | **Neegzistuoja** |
| `out_v4/v4_results.json` → `confirmatory` | Tik būsena „laukiama iki 2027-01-05“ |
| `evaluate_snapshot()` (V3) | Niekur nekviečiama (tik apibrėžta) |
| `evaluate_confirmatory()` (V4) | Kviečiama `v4/run_v4.py:133, 240`; grąžino „laukiama“ – rezultatai neskaičiuoti |
| Eksperimentų žurnalai V2–V5 | 0 paminėjimų 2023-12-31 / 2024-12-31 |
| Rezultatų JSON su H1 datomis | Tik 13F ketvirčių datos (`f13/grid_dates`), 10-K ataskaitų datos (4.4.1 imtis), snapshot'ų SHA (`v4_results.start_state`) – ne rezultatai |
| Git (visos šakos) | Tik 2 commit'ai, kuriantys snapshot'us (2026-12-04); nė vieno commit'o pranešimo apie H1 vertinimą |

**Išvada:** įrašų, kad realizuoti 2023 ar 2024 m. kohortų rezultatai buvo apskaičiuoti, peržiūrėti ar panaudoti modelių sprendimams, **nerasta**.

**Bet kohortos nelaikomos švariomis.** Kitos ekspozicijos:
1. **Snapshot'ai retrospektyvūs** – sukurti po rezultatų paaiškėjimo.
2. **Kūrimo etikečių langai persidengia su H1 kalendoriumi.** 2017–2021 kohortų 36–60 mėn. tikslai naudojo 2023–2026 m. kainas ir ataskaitas. 2023–2026 rinkos režimas matytas, nors ir ne H1 kohortų lygiu.
3. **3 etapo AI tyrimų ataskaitos** (MO, SNOW, JPM, PLUG, AXON) rodė 2024–2025 m. finansinius faktus. Tai 5 įmonių verslo rezultatai po 2023-12-31. Modelių sprendimams nenaudota.
4. **V1 produkcinis botas** kasdien naudoja einamąsias kainas, todėl 2023–2026 rinkos rezultatai savininkui bendrai matomi.
5. **Tyrimo autorius (Claude) turi bendrų žinių** apie 2023 – 2026 m. vidurio rinkos įvykius. Projektavimo prasme retrospektyvus holdout nėra „aklas“.

### 5.3 Tinkamumas pagal tikslą (šiandien 2026-12-06)

| Tikslas | 2023-12-31 | 2024-12-31 |
|---|---|---|
| `hg_biz_g12_v1`, `qv_q12_v1` (verslo, 12 mėn. + 120 d.) | Kandidatas, nesertifikuotas (langas baigėsi 2025-04-30) | Kandidatas, nesertifikuotas (2026-04-30) |
| `ret_rel_spy_12_v1`, `top_q_rel_spy_12_v1`, `ret_rel_sector_12_v1`, `mdd50_12_v1` (kainos, 12 mėn.) | Kandidatas, nesertifikuotas (2024-12-31) | Kandidatas, nesertifikuotas (2025-12-31) |
| Visi 36 mėn. kainų tikslai (`ret_rel_*_36`, `top_q_*_36`, `r2x36`, `severe36`, `underperf_severe_36`) | **Netinka** – langas baigsis 2026-12-31 | **Netinka** – 2027-12-31 |
| Visi 36 mėn. verslo tikslai (`hg_biz_g36`, `hg_biz_ps_g36`, `qv_q36`, `qv_deterioration36`) | **Netinka** – 2027-04-30 | **Netinka** – 2028-04-29 |
| Visi 60 mėn. tikslai | **Netinka** – 2028-12-31 / 2029-04-30 | **Netinka** – 2029-12-31 / 2030-04-30 |

**Siūlymas savininkui:**
- 12 mėn. tikslams 2023–2024 kohortas galima naudoti tik kaip **„retrospektyvų holdout su žinomomis ekspozicijomis“** – antrinį įrodymą, ne patvirtinimą.
- Patvirtinamasis įrodymas – tik perspektyvūs snapshot'ai (nuo patvirtinimo datos).

## 6. Apsaugos (guards)

| Apsauga | Rezultatas |
|---|---|
| Duomenų versija žinoma (SHA-256 visiems šaltiniams + kainų maiša) | ✅ |
| Skaidymai ir dividendai (V3 testas) | ✅ |
| V6 šaltinių registras nuoseklus | ✅ |
| Tikslai neskaičiuoti / nepalikti | ✅ |
| Tik 2012–2021 kohortos | ✅ |
| Nėra pasikartojančių (CIK, metai) | ✅ |
| V6 nauji požymiai PIT | ❌ `ps_own_hist20` (nelemianti; pašalintas E1) |
| V6 formulės = DM | ✅ |

## 7. Klaidos ir pataisymai šio etapo metu

1. **Pirmasis paleidimas (`47643748195`) atšauktas po kelių sekundžių:** `.gitignore` taisyklė `*.json` praleido `v6/data_sources_v6.json`. Failas pridėtas (`a561ca1`).
2. **Antrasis paleidimas (`47643805552`) atšauktas** prieš profiliavimą, kad FRED gautų tikrus ALFRED vintažus kiekvienai kohortos datai (`aaabbad`). Vintažas priimamas tik jei paskutinis stebėjimas ≤ vintažo data.
3. **Prieš paleidimą** einamojo laikotarpio įvesčių tolerancija pakeista iš ± 5 d. į tikslų sutapimą, kad atitiktų DM variklį.
4. **Prieš paleidimą** atrankos zondo AUC tapo krypties neturintis **kiekvienais metais** (ne po vidurkinimo). Kitaip ryšys, keičiantis kryptį tarp metų, būtų paslėptas.

Pakeitimai 3 ir 4 padaryti po sintetinių testų, **prieš** realų paleidimą. Rezultatų taisyklės ir ribos po paleidimo nekeistos.

## 8. Neišspręstos rizikos

1. **D1 (didžiausia):** kainų visata – beveik vien išlikusios įmonės. C šeimos rezultatai bus šališki, kol nėra kainų šaltinio su delistinguotomis įmonėmis.
2. **H1 nėra švarus:** retrospektyvūs snapshot'ai, kalendoriaus persidengimas, autoriaus žinios. 36 ir 60 mėn. tikslams tinkamų H1 kohortų nėra.
3. **`ps_own_hist20` pašalintas** dėl, tikėtina, testo artefakto. Ta pati skaidymų atkūrimo logika naudojama V3 `mcap` ir V4 `ps_hist_pct`. Reikalingas pataisytas testas (nauja versija).
4. **Mechaninių taisyklių šalutiniai efektai** (užregistruota, nekeista):
   - `k8_days_since_*` NaN = „niekada“ baudžiamas aprėpties taisyklėmis;
   - rinkos požymių trūkumo indikatoriai žymimi trivialiai;
   - `downside_beta36` apibrėžimas 2018–2019 m. duoda NaN.
5. **Daugiamatis atrankos zondas** su V6 požymiais nepadarytas (reikia mokymo).
6. **Didelis rinkos požymių dreifas:** C šeimos modeliams būtina skerspjūvio normalizacija (rangai datos viduje).
7. **2021 m. kohorta** augimo požymiuose netipinė (COVID bazė).
8. **FRED teisių žyma** nustatyta iš puslapio teksto (be API rakto). Ateičiai rekomenduojamas nemokamas `FRED_API_KEY`. Makro požymiai – konstanta skerspjūvyje, tik 10 datų.
9. **Form 4:**
   - tik direktoriai ir vadovai;
   - pataisymų sandoriai neįtraukti;
   - rinkinio failai paskelbti 2022-09-02 – galimi SEC pataisymai;
   - licencija tik vidiniams tyrimams.
10. **Istorinis SIC:** 426 eilutės (1,6 %) be 10-K antraštės ≤ t – naudotas dabartinis SIC; 1 303 eilutės (5 %) skiriasi nuo dabartinio.
11. **Nauji 2023–2026 m. duomenys** nenaudoti (kohortos tik iki 2021). Holdout požymių lentelės dar nėra.

## 9. Toliau – tik su patvirtinimu

V6.3 (tikslų skaičiavimas kūrimo kohortoms) **nepradėtas**. Prieš jį savininkui siūloma nuspręsti:
1. Ar patvirtinti `feature_set_v6.json` (SHA `b7ece3bd…c73c`) kaip V6.3+ kandidatų rinkinį.
2. Ar 2023–2024 m. 12 mėn. tikslams naudoti kaip „retrospektyvų holdout su ekspozicijomis“ (antrinis įrodymas).
3. Ar Form 4 požymiai gali tapti kandidatais (dabar `profiling_only`).
4. Ar `ps_own_hist20` testą taisyti nauja versija.
