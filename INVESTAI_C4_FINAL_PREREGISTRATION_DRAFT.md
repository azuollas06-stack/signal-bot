> **PAKEISTA (2026-12-11):** šį juodraštį pakeitė `INVESTAI_C4_PREREGISTRATION_DRAFT.md` (v2, su S2-B, S8, S9, S13). Šis failas lieka tik istorijai.

# INVESTAI C4 – galutinės išankstinės registracijos JUODRAŠTIS

- **Data:** 2026-12-10.
- **Statusas: JUODRAŠTIS. NEREGISTRUOTA.**
  - Registracija – tik savininko sprendimu, atskiru commit'u su laiko žyma.
- **Pakeičia:** `INVESTAI_C4_PREREGISTRATION_DRAFT.md` (lieka istorijai). Įtraukti savininko 2026-12-10 sprendimai ir šio etapo įgyvendinimo faktai.

## 0. Esminiai teiginiai (privalomi)

1. **C4 – naujas tyrimas**, ne E2 pataisa ar tęsinys. E1 / E2 lieka užšaldyti; jų rezultatai žymimi „su žinomu PIT nutekėjimu“.
2. **C4 kūrimo rezultatai nėra nepriklausomas patvirtinimas.** Tyrėjas jau matė V6.5b rezultatus su tomis pačiomis kohortomis. Nepriklausomas patvirtinimas – tik perspektyvinis (V7.1 B tipas) arba neatvertas H1 su atskira registracija prieš atvėrimą.
3. **Tikslai:**
   - pirminis – `hg_biz_g12_v1`;
   - antrinis – `qv_q12_v1`;
   - `qv_deterioration36_v1` – tik aprašomasis;
   - akcijų grąžos tikslai – **blokuoti**, kol nepraeiti D1 vartai.
4. **H1** nenaudojamas požymiams, slenksčiams, hiperparametrams ar modeliams rinktis. H1 rezultatai neatveriami. E3 / E4 nevykdomi.

## 1. Patvirtinimų seka (kiekvienas – atskiras leidimas; vienas kito nepakeičia)

1. Šios registracijos patvirtinimas.
2. Duomenų rinkinio kūrimas iš privataus nekintamo šaltinių archyvo.
3. PIT vartų priėmimas tame rinkinyje.
4. Modelių mokymas.
5. Vertinimas.

## 2. Duomenys ir versijos

| Elementas | Apibrėžimas | Būklė |
|---|---|---|
| Šaltinių archyvas | Privatus, nekintamas: `companyfacts.zip`, `submissions.zip`, FS&Notes; SHA-256, gavimo laikas, manifestas | **BLOKUOTA:** privati saugykla nepaskirta (`INVESTAI_C4_SOURCE_ARCHIVE_MANIFEST.md`) |
| Duomenų versija | `c4src-<companyfacts SHA[:12]>-<submissions SHA[:12]>` (`v7_pit_clean/verify.py` `fetch`) | Generuojama |
| Požymių versija | `pit_clean_v1`; registras `v7_pit_clean/feature_registry.json` (115) – jo SHA-256 įrašomas registracijos metu | Įgyvendinta |
| Eilučių aibė | Užšaldyta V6.2 kūrimo aibė (26 073 eilutės, 2012–2021), panelės SHA `133511da…` | Paveldėta. Eilučių atranka V6.2 priklausė nuo Yahoo kainų – žinomas apribojimas (A1) |
| Etiketės | Užšaldytos V6.3 (`out_v6/stage3/targets_v6.csv.gz`, SHA `c78e7e56…`); perskaičiavimas – tik palyginimo ataskaita | Patikrinta (`INVESTAI_C4_LABEL_RECONCILIATION.md`) |
| Rinkos duomenys | Modelio požymiams nenaudojami (Yahoo nepanaudotas C4 požymiams; nepriklausomumas patikrintas) | Patikrinta |

## 3. PIT politika (savininko sprendimai 2026-12-10)

**Faktas tinkamas, jei:**
- `filed ≤ t`, `end ≤ t`;
- vienetas leidžiamas (us-gaap – USD, shares; dei – USD, shares, pure);
- yra `accn` ir `form`;
- laikotarpis teisingas.

Atmetimai įrašomi su priežastimi.

**Pataisymai:** `latest` – vėliausia versija, pateikta ≤ t. Vėlesni pataisymai niekada nenaudojami.

**`eq_issue_assets`:**
- tikras 0 lieka 0;
- nėra laikotarpio fakto ≤ t → NaN;
- ankstesnio laikotarpio raportavimas – tik jautrumo variantui `eq_issue_assets__prior0`.

**`n_quarters_hist`:** tik ketvirčiai, žinomi ≤ t; nėra → NaN.

**Tuščios serijos** pašalinamos. Joks požymis negali gauti 0 iš tuščios serijos.

**Pakeitimas, palyginti su V6.2:** ne-USD piniginės reikšmės atmetamos. Užšaldytas kūrėjas galėjo paimti, pvz., EUR. Poveikio kiekis – PIT patikros ataskaitoje (žingsnis F2 → F3).

## 4. Atviri semantikos sprendimai (BŪTINI prieš duomenų rinkinio kūrimą)

**16 požymių paveldi „trūksta → 0“ ar ribos taisykles** (`INVESTAI_C4_FEATURE_REGISTRY.md` 4 sk.):
- **capex** trūksta → 0 (FCF);
- **D&A** trūksta → 0 (EBITDA);
- skolos dalys, trumpalaikės investicijos, atsargos trūksta → 0;
- FS&Notes `no_data` → 0.

**Siūloma taisyklė (savininko sprendimui):**
- **(a) pirminis** – C4 griežta semantika: bet kuri trūkstama įvestis → NaN; FS&Notes `no_data` → NaN (`conc_disclosed__nan_nodata`);
- **(b) jautrumo** – užšaldyta semantika.

Jei pasirenkama (a), 15 faktų požymių griežtos versijos dar turi būti įgyvendintos ir patikrintos. Tai **blokatorius** duomenų rinkiniui.

**8-K šaltinis:**
- bulk submissions su EDGAR full-index nesutampa 0,54 % eilučių (2013–2021);
- 2012 Q2–Q4 EDGAR indeksas nepasiekiamas.

**Siūloma:** priimti kaip dokumentuotą šaltinio triukšmą **arba** atkurti 8-K skaičius iš kanoninio indekso. Sprendimas – prieš duomenų rinkinį.

## 5. Padalijimai, modeliai, derinimas (kaip V6.5b – nekeičiama)

| Elementas | Taisyklė |
|---|---|
| Testo metai | 2015–2021 (walk-forward). 2014 – tik jei mokymui pakanka duomenų |
| Embargo | Horizontas + 1 m. (g12 / q12: E = 2) |
| Valymas (purging) | `v6/validation_v64.split` (mokymo etiketės žinomos ir langai baigti iki testo datos) |
| Vidinė validacija | Y − E; vidinis mokymas ≤ Y − 2E |
| Modelių šeimos | logit, RF, HGB, XGBoost (**pirminis**), LightGBM, CatBoost |
| Hiperparametrai | V6.5b tinkleliai (`v6/experiments_v65b.GRIDS`), ankstyvas sustabdymas ≤ 2 000 / kantrybė 100, vidinės validacijos AUC |
| Sėklos | 0; 4 gijos; **dvi nepriklausomos kopijos** (E2 pamoka) – prognozės turi sutapti |
| Trūkstami duomenys | Medžiai – NaN; logit – V6.1 (winsorizavimas, mediana, leidžiami indikatoriai) |
| Ablacijos | AB-1 grupės (11), AB-2, AB-3, AB-5, AB-6, AB-8 – kaip V6.5b |

## 6. Etalonai

**Augimas:**
- `last_growth` (pirminis);
- `accel`;
- `size`;
- parsimoninis logit (7 požymiai, L2, C = 0,1);
- atsitiktinis.

**Kokybė:**
- `quality_rule`;
- `fcf_margin_rule`;
- Piotroski (7 iš 9);
- parsimoninis logit;
- atsitiktinis.

**Etalonų įvestys** – tie patys `pit_clean_v1` požymiai. Ženklai – tik iš mokymo duomenų.

## 7. Statistika ir priėmimas (ne silpniau nei V6.5b ir H1)

| Elementas | Taisyklė |
|---|---|
| Pirminis matas | Metų vidurkio AUC prieš stipriausią etaloną |
| Bootstrap | Kohortų blokinis (2 000); įmonių klasterių jautrumas (1 000) |
| Daugkartiniai testai | Holm per registruotą šeimą (V6.5b A variantas – metų t-testų p); BH – papildomai |
| Kriterijai | C1–C7 ir F – identiški V6.5b (P@10 % ir P@25 ≥ etalonas + 0,03; ΔAUC ≥ 0,02; ≥ 70 % metų; pogrupiai; `acquired_unknown` ribos; ablacijos; kalibracija) |
| Imties dydis | Testo metams ≥ 30 teig.; ≥ 4 tinkami testo metai |
| Nesėkmė | Bet kuris kriterijus nepraeina → PREDICTIVE VALUE NOT PROVEN; INSUFFICIENT EVIDENCE – kaip V6.4 |
| PIT vartai (prieš mokymą) | Visos 26 073 eilutės, visi 115 požymių: kelias A = kelias B (tikslus NaN ir 0 sutapimas), jokio fakto su `filed > t`, sąveikos sutampa, nepriklausomumas nuo kapitalizacijos. **Vienas nepaaiškintas skirtumas blokuoja mokymą** |
| Išlikimas | `acquired_unknown` 0 / 1 ribos; IPW – tik papildomai; prieinamumas pagal dydį, sektorių, išėjimo tipą |
| Nepriklausomas atkūrimas | Antras paleidimas iš to paties archyvo turi duoti identiškas lenteles (SHA) ir prognozes |
| Ataskaita | Palyginimas su V6.5b tais pačiais metais. Trys validumo tipai atskirai (statistinis / duomenų vientisumas / investicinė reikšmė). Jokio derinimo po rezultatų |

## 8. Atsakymai į 5 savininko sprendimus

| # | Sprendimas | Įgyvendinimas | Konfliktas su ankstesniu juodraščiu |
|---|---|---|---|
| 1 | Pataisymai – `latest` | `v7_pit_clean/asof.py` (abu keliai) | Nėra (juodraštyje rekomenduota `latest`) |
| 2 | `eq_issue_assets` – trūksta → NaN; prior0 – tik jautrumui | `v7_pit_clean/build.py` | Nėra |
| 3 | Etiketės – V6.3; palyginimas atskirai | `verify.py` (etiketės) | Nėra |
| 4 | H1 nenaudojamas | Jokio H1 kodo C4 kelyje; guard | Nėra |
| 5 | Privatus nekintamas archyvas | Procedūra ir manifestas; **saugykla nepaskirta** | Juodraštyje vieta buvo atvira – dabar privatus. **Blokatorius** |

**Nauji faktai iš dvigubos PIT patikros** (paleidimas 48640633158):
- **Kelias A = kelias B** visiems 115 požymių × 26 073 eilutėms. PIT vartų taisyklė (7 sk.) šiame šaltinio parsiuntime **įvykdyta**. Duomenų rinkinio kūrimo metu ją reikia pakartoti su archyvuotu šaltiniu.
- **V6.2 nutekėjimas platesnis:** 79 / 79 faktų modelio požymiai (F1 → F2, 62 426 langeliai). Ankstesnis 2 požymių įvertinimas per siauras. Todėl palyginimas su V6.5b (7 sk., „Ataskaita“) **nėra palyginimas su švariu etalonu** – V6.5b skaičiai žymimi kaip turintys žinomą nutekėjimą. C4 sėkmės kriterijai lyginami su etalonais, apskaičiuotais iš `pit_clean_v1`, ne su V6.5b.
- **`eq_issue_assets`** pagrindinėje versijoje NaN 76 % eilučių. Reikia patvirtinti, kad toks retas požymis paliekamas modelyje (alternatyva – išmesti; tai būtų požymių aibės pakeitimas prieš registraciją).
- **2018 m. aprėptis:** 306 eilutės be pajamų t metu (ASC 606 žymų perėjimas; V6.2 reikšmės rėmėsi vėliau pateiktais faktais). Sprendimas: priimti kaip NaN arba prieš registraciją apibrėžti žymų sujungimo taisyklę, naudojančią tik ≤ t faktus.

**Nauji neaiškumai** (iki registracijos):
- 4 sk. semantika (16 požymių);
- 8-K šaltinis;
- archyvo vieta;
- Yahoo įtaka V6.2 eilučių aibei (paveldima).
