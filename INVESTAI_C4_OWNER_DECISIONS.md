# INVESTAI C4 – savininko sprendimų registras (S1–S13)

- **Patvirtinta:** 2026-12-11 00:00 Vilniaus laiku (2026-12-10 22:00 UTC), pagal `INVESTAI_NEXT_PHASE_ROADMAP.md`.
- **Leidimo apimtis:** **tik 1 etapas – kodo užbaigimas** (griežtos formulės, rinkinio rašymo komanda, mokymo adapteris, testai).

**Kiekvienam iš šių veiksmų reikia atskiro patvirtinimo:**
- C4 registracija;
- SEC archyvas;
- rinkinio kūrimas;
- PIT vartų priėmimas;
- mokymas;
- vertinimas;
- H1.

**Draudžiama be atskiro leidimo:**
- `main`, produkcijos ir užšaldytų artefaktų keitimas;
- mokami duomenys ar paslaugos;
- kontaktai su tiekėjais.

## Sprendimai

| ID | Sprendimas | Įgyvendinimas / būsena |
|---|---|---|
| **S1** | SEC archyvas – privati savininko Google Drive saugykla, jei pakanka vietos. Prieš įkeliant patikrinti laisvą vietą ir pateikti saugaus archyvavimo instrukciją. Jokio viešo dalijimosi | **Instrukcija:** `INVESTAI_C4_ARCHIVE_INSTRUCTIONS.md`. Laisvos vietos Claude patikrinti negali (Drive jungtis neturi kvotos įrankio) – patikrina savininkas. Įkėlimas **nevykdytas** – archyvo etapas, atskiras leidimas |
| **S2** | Griežta semantika pagrindinė: trūksta → NaN. Paveldėta V6.2 semantika – tik jautrumo analizei | **Įgyvendinta:** `v7_pit_clean/strict.py`. Požymių versija `pit_clean_v2`. 13 faktų požymių + `runway_burn_y` + 2 sąveikos + `conc_disclosed`; užšaldyta semantika – `<požymis>__v62sem` |
| **S3** | 8-K: bulk šaltinis priimtas su dokumentuotu 0,54 % neatitikimu 2013–2021; 2012 – UNVERIFIABLE; jautrumo analizė be 8-K požymių | **Įrašyta registre.** Jautrumo analizė jau yra V6.5b protokole – AB-1 ablacija „8-K“ grupė (28 požymiai: 26 8-K + 2 NT). Įrašoma registracijoje |
| **S4** | `eq_issue_assets` – NaN; `__prior0` – tik jautrumo | Įgyvendinta (v1), registre pažymėta |
| **S5** | 2018 m. 306 eilutės be pajamų – NaN; naujo žymų sujungimo nekurti | Įgyvendinta (v1 elgsena nepakeista) |
| **S6** | Užšaldyta V6.2 eilučių aibė; Yahoo priklausomybę kiekybiškai įvertinti ir dokumentuoti; SEC-only visata – atskiras būsimas tyrimas | Rinkinio komanda tikrina eilučių aibę = V6.2. Yahoo priklausomybės skaičiavimas pridėtas į PIT patikrą (`yahoo_dependence`) |
| **S7** | H1 rezervuotas naujam C4 modeliui. E3 / E4 (E2 kelias) nutraukti ir dokumentuoti kaip nebetęsiami. E1 nekeičiamas, tik pažymimas nebetęsiamu. H1 neatidaromas be naujos registracijos ir atskiro leidimo | Dokumentuota šiame registre (žr. žemiau). E1 failai nekeisti |
| **S8** | Quality: P@25 – tik informacinis; pagrindinis C2 – Precision@top 10 % ≥ etalonas + 3 p. p. Įrašyti į naują C4 registraciją prieš rezultatus | **Įrašoma registracijoje** (2 etapas). Vertinimo kode V6.5b C2 tikrina abu K, todėl C4 vertinimo adapteris (q12: C2 tik pagal p10) – įgyvendinti ir testuoti prieš vertinimą (6 etapas) |
| **S9** | V6.5b poveikio auditas – diagnostinis eksperimentas C4 registracijoje. Atkūrimo su originaliais požymiais prognozės turi sutapti su išsaugotomis (\|Δ\| < 1e-9); tik tada palyginimas su švariais požymiais. Ne nepriklausomas validavimas | **Įgyvendinta:** `v7_pit_clean/train.py` `s9` (režimai `original` → `c4`; `c4` atsisako vykdyti be sėkmingo `original`). Išsaugotos prognozės – privati repo (iki 2027-03-10) |
| **S10** | 2026 snapshot'as praleidžiamas; pirmas B tipo – 2027-12-31 | Užfiksuota |
| **S11** | D1: 74 įmonių rankinė peržiūra – atskirai; jokių kontaktų su tiekėjais, jokių pirkimų | Užfiksuota. Lapas `out_c4/d1_manual_review_worksheet.csv` |
| **S12** | g12 – pagrindinis; g36 – tik aprašomasis; g60 – ne patvirtinto prognozavimo tikslas | Įrašoma registracijoje |
| **S13** | Visi apmokyti modeliai – privačioje saugykloje su SHA-256, konfigūracijomis, požymių sąrašais, versijomis ir mokymo duomenų identifikatoriais | **Įgyvendinta:** `train.run` išsaugo kiekvieną modelį (`.pkl.gz`) + manifestą (SHA-256, cfg, iteracijos, požymiai, praleidimo indikatoriai, bibliotekų versijos, sėkla, gijos, rinkinio SHA, mokymo eilučių raktų SHA-256). Saugykla – S1 Drive (įvertinimas – 4 sk. instrukcijoje) |

## S2 papildymas – variantas B (2026-12-11 12:26)

- **Savininko sprendimas:** S2 **variantas B** – **pagrindinė** semantika šešiems sudėtiniams požymiams: `roic`, `netdebt_ebitda`, `debt_equity`, `no_debt`, `debt_due12_to_cash`, `cash_runway_y`.
- **Pagrindas:** 1 etapo aprėpties diagnostika (ne rezultatai). Griežta A šiems požymiams pašalindavo 76–98 % reikšmių.
- **Taisyklės 1–5** (privalomi komponentai; 0 tik niekada nepateiktiems su įrodymais; anksčiau pateikti → NaN; neaišku → NaN; aiškus 0 lieka 0) – įgyvendinta `v7_pit_clean/semantics_b.py`, aprašyta `INVESTAI_C4_S2B_SEMANTICS.md`.
- **Jautrumo variantai:** griežta A – `<požymis>__strictA`; V6.2 – `<požymis>__v62sem`.
- **Kiti S2 požymiai** (capex, D&A, atsargos ir kt.) – **nekeisti**, lieka griežta A.
- **Požymių versija:** `pit_clean_v3`.
- **Leidimo apimtis:** tik įgyvendinimas, testai, dokumentacija ir PIT patikra. Rinkinys, mokymas, S9, registracija – **ne**.

## G1 – registracijos užšaldymas (2026-12-11 15:58)

- **Savininkas patvirtino:** U1–U13 (14:54) ir G1 (15:58).
- **Užšaldyta registracija:** `c4_registration/v1/INVESTAI_C4_REGISTRATION_v1.md`.
- **SHA manifestas:** `c4_registration/v1/C4_REGISTRATION_v1_MANIFEST.json`.
- **Git žyma:** `c4-registration-v1`.
- **Laikas:** 2026-12-11T14:06:00Z.
- **Pakeitimai:** bet koks metodikos pakeitimas – tik nauja registracijos versija (v2) su aiškiu savininko leidimu. Registracijos failai neperrašomi (tai tikrina `tests/test_c4_registration.py`).
- **Kiti vartai:** G2–G9 – **NO-GO**, kiekvienam reikia atskiro leidimo.
- **Registracijos commit'as:** `b80ecbd` (2026-12-11T14:10:53Z), šaka `investai-c4-impl`; užšaldytas kodas – `54d9b83`.
- **Git žyma:** `c4-registration-v1` sukurta lokaliai ant `b80ecbd`, bet jos įkėlimą sesijos git proxy atmetė (HTTP 403). Nekartota, neapeita. Žymą galima sukurti GitHub sąsajoje (Releases → „Choose a tag“ → `c4-registration-v1` → target `b80ecbd`). Registracijos nekintamumą užtikrina commit'as, manifestas (SHA `d0369ab5…d7ea`) ir `tests/test_c4_registration.py`.

## S7 – E2 / H1 kelio statusas

| Elementas | Statusas nuo 2026-12-11 |
|---|---|
| E1 (`INVESTAI_H1_E1_REGISTRATION.md`) | **Nebetęsiamas.** Failas nekeistas; šis įrašas – vienintelis pažymėjimas |
| E2 modeliai (`out_v6/h1_models/`, 17 failų) | Užšaldyti, nekeisti. Su žinomu PIT nutekėjimu (visi 79 faktų požymiai); H1 jiems nebus naudojamas |
| E3 (NO-GO 2026-12-10) | **Nutrauktas.** A1 / C1 pakeitimų variantai nebeaktualūs |
| E4 | **Nutrauktas** (niekada nevykdytas) |
| H1 (2023, 2024 kohortos) | **Užantspauduotas, rezervuotas C4.** Atidaromas tik po naujos C4 H1 registracijos ir atskiro leidimo |

## Pastaba dėl požymių versijos

- `pit_clean_v1` – v1 (2026-12-10). Jis buvo patikrintas dviem keliais, bet **rinkinys iš jo nesukurtas**.
- `pit_clean_v2` = v1 + S2–S5.
- `pit_clean_v3` = v2 + S2 variantas B šešiems požymiams (2026-12-11). Visi tolesni etapai naudoja v3.
- S9 sprendime minimas „palyginimas su `pit_clean_v1`“ reiškia švarius C4 požymius, t. y. `pit_clean_v2`.
