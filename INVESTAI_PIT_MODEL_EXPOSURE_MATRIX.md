# INVESTAI – modelių PIT poveikio matrica

- **Data:** 2026-12-10.
- **Užteršti modelio požymiai:**
  - `eq_issue_assets` (EQ) – 2 321 eilutė su ateities faktais + 992 eilutės, kur trūkstama reikšmė virto 0;
  - `n_quarters_hist` (NQ) – 53 eilutės su ateities faktais.
- **Ne modelio požymiai, bet naudoti senesniuose rinkiniuose:** `acq_int` (AQ), `eq_issue_mcap`.
- **Įrodymai:**
  - `INVESTAI_PIT_CONTAMINATION_IMPACT_REPORT.md`;
  - `out_audit/pit_rows/*`;
  - `out_audit/c1_model_equivalence*.json`;
  - požymių rinkiniai: `v4/features_v4.py` 21–25, `v5/features_v5.SETS`, `out_v6/stage2/feature_set_v6.json`, `out_v6/h1_models/feature_lists.json`.

**Poveikio klasės:**
- **Medžiaginė** – patvirtintas reikšmingas užterštumas;
- **Patvirtintas sąlytis, dydis nežinomas**;
- **Galimas sąlytis**;
- **Sąlyčio nerasta**;
- **Nepakanka įrodymų**.

| Modelis | Tikslas | Užteršti požymiai | Sąlytis (mokymas / validacija / testas; tiesioginis / netiesioginis) | Poveikio klasė |
|---|---|---|---|---|
| V4 modeliai (tyrimas, patvirtinamasis snapshot'as `prediction_snapshots/v4`) | V4 verslo / grąžos | EQ, AQ (V4 `ALL`) | Mokymas ir testas; tiesioginis. Eilučių skaičius V4 lentelėje nematuotas | Patvirtintas sąlytis, dydis nežinomas |
| V5 2 etapo modeliai | `biz25`, `quality_next`, `distress36`, `bk36`, `severe36`, `r2x36`, `r5x60` | EQ (`SETS["fund"]` ir `["all"]`) | Mokymas ir testas; tiesioginis | Patvirtintas sąlytis, dydis nežinomas |
| V6.5a zondai | g12 / q12 ir kt. | EQ, NQ (`fund_v6_tree`) | Mokymas ir testas | Patvirtintas sąlytis, dydis nežinomas |
| **V6.5b** pagrindinis: logit, RF, HGB, XGBoost, LightGBM, CatBoost | `hg_biz_g12_v1` | EQ, NQ (`fund_v6_tree` / `fund_v6_logit`) | Mokymas – visi metai (pilnų tinkamų eilučių 13,5 %); testas – 1 857 / 15 213 eilučių (2015–2021) | **Patvirtintas sąlytis, dydis nežinomas.** Testo AUC be užterštų eilučių nekrinta (Δ −0,0003…−0,0012). Mokymo poveikis neišmatuotas |
| V6.5b pagrindinis | `qv_q12_v1` | EQ, NQ | Testas – 1 745 / 13 870 | Kaip aukščiau (Δ −0,0007…−0,0010) |
| V6.5b AB-1 `praskiedimas` | g12 / q12 | NQ (be EQ) | Tiesioginis | Patvirtintas sąlytis (tik NQ, 0,2 %) |
| V6.5b AB-1 `istorija`, `new_v6` | g12 / q12 | EQ (be NQ) | Tiesioginis | Patvirtintas sąlytis, dydis nežinomas |
| V6.5b AB-6 parsimoninis (`PARS_SET`) | g12 / q12 | NQ (`v6/experiments_v65b.py` 95) | Tiesioginis | Patvirtintas sąlytis (0,2 %) |
| V6.5b AB-2 (`all_v6_*`) | g12 / q12 | EQ, NQ | Tiesioginis | Patvirtintas sąlytis, dydis nežinomas |
| V6.5b parsimoninis logit (etalonas) | g12 / q12 | – (7 požymiai be EQ / NQ) | – | **Sąlyčio nerasta** |
| V6.5b C4 pogrupiai (istorijos intervalai) | g12 / q12 | NQ (pogrupio priskyrimas) | Netiesioginis (53 eil. → „< 3 m.“) | Galimas sąlytis, nedidelis |
| V6.5b sutelktas (pooled) AUC (aprašomasis) | g12 / q12 | Kaip pagrindinis | Testas | Patvirtintas sąlytis, dydis nežinomas |
| **E2** XGBoost (pirminis) | g12 (H1) | EQ (18 skaidymų), NQ (79) | Mokymas ≤ 2021; H1 E3 požymiai skaičiuoti tuo pačiu kodu | Patvirtintas sąlytis, dydis nežinomas |
| E2 XGBoost ablacijos (10 su EQ, 9 su NQ) | g12 | EQ / NQ | Mokymas | Patvirtintas sąlytis, dydis nežinomas. `praskiedimas` – tik NQ; `istorija`, `new_v6` – tik EQ |
| E2 HGB | g12 | NQ (15 skaidymų); EQ – 0 skaidymų | Mokymas | Patvirtintas sąlytis (NQ); EQ – modelio nenaudojamas |
| E2 LightGBM | g12 | EQ (7), NQ (71) | Mokymas | Patvirtintas sąlytis, dydis nežinomas |
| E2 CatBoost | g12 | EQ, NQ įvestyje, bet 0 ribų (svarba 0) | – | **Sąlyčio nerasta** (požymiai modelio nenaudojami) |
| E2 parsimoninis logit | g12 | – | – | **Sąlyčio nerasta** |
| E2 IPW (tik jautrumui) | prieinamumas | EQ, NQ (`fund_v6_logit`) | Mokymas | Patvirtintas sąlytis, dydis nežinomas |
| V3 modeliai ir produkcijos radaras (V1 / V3) | V3 tikslai | – (V3 požymių aibėje EQ / NQ / AQ nėra) | – | Sąlyčio su šiais požymiais nerasta. **Kiti V3 požymiai šiame audite tikrinti tik per V3 `features_fin`** |
| H1 E3 registruotas kelias | g12 | EQ, NQ (tas pats kodas) | Būtų H1 įvestyse | Patvirtintas sąlytis (E3 nevykdytas) |

**Ką matrica reiškia:**
- Visi V6.5b ir E2 modeliai, kurie naudoja `fund_v6_*`, mokyti su požymiais, turinčiais ateities informacijos. Jų prognostinė galia **gali būti pervertinta** – dydis nežinomas.
- Turimas vienintelis be mokymo gaunamas įrodymas – testo AUC be užterštų eilučių – reikšmingo pervertinimo **nerodo**. Bet jis nematuoja to, ką modelis išmoko mokymo metu.
- Galutinis atsakymas – tik C4: švarūs požymiai, naujas mokymas, iš anksto registruota tvarka.
