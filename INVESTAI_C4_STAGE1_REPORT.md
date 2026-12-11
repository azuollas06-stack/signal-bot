# INVESTAI C4 – 1 etapo (kodo užbaigimo) ataskaita

- **Data:** 2026-12-11.
- **Šaka:** `investai-c4-impl`.
- **Leidimas:** savininko sprendimai S1–S13 (`INVESTAI_C4_OWNER_DECISIONS.md`) – tik 1 etapas.
- **Ko nedaryta:**
  - rinkinys nesukurtas;
  - mokymo, prognozių, H1, E3 / E4 nėra;
  - registracija nekeista;
  - SEC archyvas nesukurtas.

## 1. Santrauka

| Darbas | Būklė |
|---|---|
| S2 griežtos formulės (`pit_clean_v2`) | ✅ `v7_pit_clean/strict.py`; užšaldyta semantika – `__v62sem` |
| Rinkinio rašymo komanda | ✅ `v7_pit_clean/dataset.py` (tikrais duomenimis **nevykdyta**) |
| Mokymo adapteris su modelių išsaugojimu (S13) ir S9 diagnostika | ✅ `v7_pit_clean/train.py` (tikrais duomenimis **nevykdyta**) |
| Testai | ✅ **425 passed** (lokaliai ir CI); +44 nauji |
| Gyva PIT patikra su `pit_clean_v2` | ✅ **PASS** – paleidimas 48673238294, `b666134` |
| Sprendimų registras, archyvo instrukcija (S1) | ✅ |
| **Naujas radinys savininkui** | ⚠ S2 griežta semantika beveik ištuština 6 požymius (3 sk.) |

## 2. Gyva PIT patikra (`pit_clean_v2`)

- **Šaltinis:** tas pats SEC failas kaip v1 (`c4src-9a094b21d2d5-91489a97e308`, `companyfacts.zip` SHA `9a094b21…`, `Last-Modified` 2026-12-10 06:00 GMT). v1 ir v2 palyginimai remiasi tais pačiais baitais.

| Vartai | Rezultatas |
|---|---|
| Visi metai 2012–2021; 26 073 eilutės | ✅ |
| Faktų aibės A = B; požymiai A = B (tikslus NaN / 0) | ✅ 0 skirtumų |
| Kilmė: jokio `filed > t` / `end > t` | ✅ 0 |
| Sąveikos A = B; įvykiai A = B | ✅ |
| Modelio požymiai nepriklauso nuo kapitalizacijos | ✅ |
| **S2 invariantas:** griežta = užšaldyta arba NaN (faktai ir sąveikos) | ✅ 0 pažeidimų |
| V6.3 etiketės | 40 760 / 40 760 sutampa |
| V6.2 → C4 grandinė: F3 → F4 (semantika) | Tik S2 ir S4 požymiai (14) – numatyta |
| FS&Notes vs V6.2 | `conc_disclosed` skiriasi 19 eilučių (no_data → NaN, S2) – numatyta |

**Pastaba:** `out_c4/` dabar saugo v2 rezultatus. v1 rezultatai – commit'e `ffe1034`.

## 3. ⚠ S2 aprėpties poveikis (sprendimas prieš registraciją)

Skaičiuota tik `ok` eilutėse (24 666). Tai aprėptis (kiek reikšmių lieka), **ne rezultatai**. Ją galima vertinti nešališkai.

| Požymis | Reikšmių su V6.2 semantika | Su griežta | Prarasta |
|---|---|---|---|
| `roic` | 18 839 | **285** | **98,5 %** |
| `netdebt_ebitda` | 15 550 | **250** | **98,4 %** |
| `no_debt` | 16 724 | 1 774 | 89,4 % |
| `debt_equity` | 15 268 | 1 667 | 89,1 % |
| `debt_due12_to_cash` | 9 711 | 1 857 | 80,9 % |
| `cash_runway_y` | 23 882 | 5 814 | 75,7 % |
| `burn_to_cash` | 24 513 | 16 791 | 31,5 % |
| `quick_ratio` | 21 113 | 14 761 | 30,1 % |
| `burn_x_low_runway` | 20 938 | 16 497 | 21,2 % |
| `fcf_margin`, `fcf_margin_chg`, `growth_x_profitable` | ~23 500 | ~20 500 | 13–14 % |
| `fcf_conv` | 15 558 | 13 605 | 12,6 % |
| `ebitda_g`, `ebitda_margin_chg` | ~15 600 / 20 100 | | ~4 % |

**Priežastis – sudėtiniai dydžiai:**
- **Skola** = ilgalaikė + einamoji ilgalaikės dalis + trumpalaikės paskolos. Griežtai reikia visų trijų žymų.
- **Grynieji** = pinigai + trumpalaikės investicijos. Griežtai reikia abiejų.

XBRL įmonės dažniausiai **nežymi** eilučių, kurių neturi. Todėl griežta taisyklė čia pašalina daugiausia tikrus „nėra tokios eilutės“ atvejus, ne trūkstamus duomenis.

**Galimybės (S2 papildymas; savininko sprendimas):**

| # | Esmė | Pasekmė |
|---|---|---|
| A | Palikti kaip patvirtinta | 6 požymiai praktiškai tušti; medžiai juos ignoruos. AB-5 variante (aprėptis ≥ 40 %) jie bus pašalinti |
| **B (rekomenduoju)** | Tik sudėtiniams dydžiams (skola, grynieji) – įrodymais pagrįsta taisyklė. Pagrindinis komponentas (ilgalaikė skola / pinigai) **privalomas**. Papildomas komponentas: jei įmonė šią žymą **kada nors pateikė ≤ t**, bet nėra tos datos → NaN; jei **niekada nepateikė ≤ t** → struktūriškai 0. Viena kapitalo eilutė (capex, D&A, atsargos) – lieka griežta | Atkuria didžiąją dalį aprėpties be automatinio „trūksta → 0“. Griežtas (A) ir V6.2 – du jautrumo variantai. Reikia įgyvendinti, testuoti ir pakartoti PIT patikrą (~1 val. darbo + patikros paleidimas) |
| C | Iš pagrindinio rinkinio išmesti požymius, kurių aprėptis < nustatytos ribos | Keičia požymių aibę (registruojama iš anksto) |

## 4. S6 – eilučių įtraukimo priklausomybė nuo Yahoo (aprašomoji)

| | Eilutės |
|---|---|
| V6.2 įtraukta per Yahoo kainas (`priced`) | 15 390 |
| …iš jų atitiktų ir SEC taisyklę (viešoji akcijų dalis ≤ t, ≤ 600 d., ≥ MIN_MCAP) | 13 769 |
| **…tik per Yahoo (SEC taisyklė neįtrauktų)** | **1 621 (6,2 % visų eilučių)**; per metus 95–314 |
| Įtraukta be kainų (SEC taisyklė) | 10 683 (pagal C4 PIT serijas 10 629 atitinka; 54 – ne) |
| Eilutės, kurias Yahoo filtrai **išmetė** | **Neįvertinama** be pradinės kandidatų visatos |

**Siūlymas registracijai:** jautrumo analizė be 1 621 „tik Yahoo“ eilučių (aprašomoji, ne kriterijus).

## 5. Kas įgyvendinta (failai)

| Failas | Paskirtis |
|---|---|
| `v7_pit_clean/strict.py` | S2 griežtos formulės; `REQUIRED_INPUTS`; `apply_fact`, `apply_interactions` |
| `v7_pit_clean/build.py` | `pit_clean_v2`; griežta semantika pagrindinė, `__v62sem` variantai; FS&Notes `conc_disclosed` no_data → NaN |
| `v7_pit_clean/registry.py`, `feature_registry.json` | Visi 115 – IMPLEMENTED su savininko sprendimais ir jautrumo variantais |
| `v7_pit_clean/dataset.py` | Rinkinys tik iš archyvuoto šaltinio (SHA patikra; `NOT_ARCHIVED` atmetamas); A / B vartai kiekvienai eilutei; tik leidžiami stulpeliai (be kapitalizacijos); manifestas su rinkinio, registro, panelės ir šaltinio SHA bei kodo commit'u |
| `v7_pit_clean/train.py` | Užšaldytas V6.5b kodas nekeičiamas. Kiekvienas modelis išsaugomas (`.pkl.gz` + SHA, cfg, iteracijos, požymiai, versijos, rinkinio SHA, mokymo raktų SHA). S9 (`original` → `c4` tik po sėkmės). Dvi kopijos |
| `v7_pit_clean/verify.py` | + S2 invariantas, aprėptis, S6 Yahoo priklausomybė |
| `.github/workflows/c4_pit_verify.yml` | Dalių izoliacija; dalys įrašomos tik po sėkmingos suvestinės |

**Testai:**
- `test_c4_strict.py` (31) – invariantas, kiekvienos įvesties pašalinimas, sąveikos;
- `test_c4_dataset.py` (5) – pilnas srautas su sintetiniu archyvu, nearchyvuoto šaltinio ir neteisingo SHA atmetimas, H1 metų atmetimas;
- `test_c4_train.py` (8) – kiekvienas išsaugotas modelis tiksliai atkuria `run_job` prognozes; S9 atkūrimas < 1e-9; kopijų palyginimas;
- `test_c4_pipeline.py` – vienas testas atnaujintas pagal S2: tikrinamos abi semantikos, testas nesusilpnintas.

## 6. Klaidos ir nukrypimai

1. **3 ir 4 patikros paleidimai** (48660411204, 48666782736) – suvestinė nepavyko. Kiekvieno darbo artefakte buvo ir užkomituotos senos dalys, todėl jas sujungiant failai susidurdavo.
   - Ištaisyta (`47ce43c`). 5 paleidimas – PASS.
   - 3 paleidimas užkomitino sugadintas dalis (`1c93a38`). 5 paleidimas jas perrašė. Dabar dalys įrašomos tik po sėkmingos suvestinės.
2. **S1:** laisvos Drive vietos Claude patikrinti negali (jungtis neturi kvotos įrankio) – tikrina savininkas.

## 7. Kas liko iki kitų etapų

| Kas | Kada |
|---|---|
| **S2 aprėpties sprendimas (3 sk.)** | Prieš registraciją |
| S8: vertinimo adapteris (q12 C2 tik pagal p10; p25 – informacija) + testai | Prieš 6 etapą (vertinimą) |
| AB-5 (aprėptis ≥ 40 %) – aprėptį imti iš C4 rinkinio (ne V6.2 registro); AB-2 (rinkos požymiai) C4 netaikoma; S3 = AB-1 „8-K“ grupė (28 požymiai) | Registracijoje |
| Archyvo, rinkinio ir mokymo workflow privačioje repo (`rclone`, Drive) | Atitinkamo etapo leidimu |
| `RCLONE_CONF` paslaptis ir Drive vietos patikra | Savininkas, prieš archyvo etapą |

## 8. Apsauga, testai, Git

| Elementas | Būklė |
|---|---|
| Testai | `python -m pytest -q tests/` – **425 passed** (lokaliai; CI – `out_c4/pytest.txt`) |
| Užšaldyti SHA | `v6.h1_e3 sha` – **OK**. E1, E2, V6.2–V6.5b nekeisti |
| H1 | `out_v6/h1`, `work_h1` neegzistuoja; užantspauduotų failų neatverta |
| `main` | `56969ff` (nekeistas nuo 2026-12-06) |
| Pakeitimų apimtis | Tik C4 failai (`v7_pit_clean/`, `tests/test_c4_*`, `out_c4/`, C4 dokumentai, C4 workflow) |
| Commit'ai | `9f25c0a` (1 etapas), `d5c37e6`, `47ce43c` (workflow pataisos), `b666134` (patikra), šios ataskaitos commit'as |

## 9. Sprendimas

| Etapas | GO / NO-GO |
|---|---|
| 1 – kodo užbaigimas | ✅ **Užbaigta** |
| 2 – registracija | **NO-GO** iki S2 aprėpties sprendimo (3 sk.) ir jūsų patvirtinimo |
| 3 – archyvas | **NO-GO** iki Drive vietos, `RCLONE_CONF` ir leidimo |
| 4–7 | **NO-GO** |
