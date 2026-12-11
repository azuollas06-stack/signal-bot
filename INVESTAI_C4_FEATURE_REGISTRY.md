# INVESTAI C4 – požymių registras (`pit_clean_v1`)

- **Data:** 2026-12-10.
- **Mašininis registras:** `v7_pit_clean/feature_registry.json` (generuoja `python -m v7_pit_clean.registry`).
- **Laukai kiekvienam požymiui:** formulė, šaltinis, modulis, XBRL sąvokos, vienetas, laikotarpis, pateikimo ir laikotarpio pabaigos taisyklės, pataisymų politika, trūkstamų reikšmių, nulio ir netaikymo semantika, priklausomybės, kilmė, testai, statusas.
- **Priklausomybės nustatytos dinamiškai:** sintetinėms įmonėms (pelningai ir deginančiai pinigus) po vieną pašalinama SEC serija ir žiūrima, kurie požymiai pasikeičia. Vadinasi, jos atspindi tikrą kodą, o ne rankinį aprašą.

## Atnaujinimas 2026-12-11 – `pit_clean_v3` (S2 variantas B)

| Semantika | Požymiai | Pagrindinis stulpelis | Jautrumo stulpeliai |
|---|---|---|---|
| **S2-B (savininko pasirinkta pagrindinė)** | `roic`, `netdebt_ebitda`, `debt_equity`, `no_debt`, `debt_due12_to_cash`, `cash_runway_y` | `<požymis>` | `__strictA` (griežta A), `__v62sem` (V6.2) |
| S2-A (griežta) | kiti 7 S2 faktų požymiai, `runway_burn_y`, 2 sąveikos, `conc_disclosed` | `<požymis>` | `__v62sem` |
| S4 | `eq_issue_assets` | `<požymis>` | `__prior0` |
| Užšaldyta PIT | kiti | `<požymis>` | – |

- Registro laukas `semantics` (`primary`, `sensitivity`) – kiekvienam požymiui.
- `s2_variant_b` – konceptai, alternatyvos, skolos įrodymai, būsenos, taisyklės.
- **Smulkiau:** `INVESTAI_C4_S2B_SEMANTICS.md`.
- Požymiai **nelaikomi prognozuojančiais ar patvirtintais**.

## Atnaujinimas 2026-12-11 – `pit_clean_v2` (savininko sprendimai S2–S5)

- **Visi 115 požymių – IMPLEMENTED.** Anksčiau DECISION_REQUIRED (42) – nuspręsti:
  - 16 – S2: griežta semantika pagrindinė, užšaldyta – `__v62sem`;
  - 26 8-K – S3.
- **Būtinos įvestys** kiekvienam griežtam požymiui – `v7_pit_clean/strict.py` `REQUIRED_INPUTS` ir registro laukas `missing`.
- **Invariantas:** griežta reikšmė = užšaldyta reikšmė arba NaN (testai `tests/test_c4_strict.py`; tikrinama PIT patikroje).
- **Sprendimų registras:** `INVESTAI_C4_OWNER_DECISIONS.md`. Žemiau – v1 būklė (istorijai).

## Suvestinė

| Statusas | Požymių |
|---|---|
| IMPLEMENTED | 73 |
| IMPLEMENTED_DECISION_REQUIRED | 42 |
| BLOCKED | 0 |

**Statusų reikšmė:**
- **IMPLEMENTED** – įgyvendinta; semantika nekelia klausimų;
- **IMPLEMENTED_DECISION_REQUIRED** – įgyvendinta, bet požymis paveldi užšaldyto kodo „trūksta → 0“ ar ribos taisyklę, arba šaltinio (8-K) tikslumas neišspręstas. **Prieš duomenų rinkinio kūrimą reikia savininko sprendimo** (6 sk.).

Neprivaloma C4 modelio požymis, bet pataisytas: `eq_issue_mcap` → NaN (reikia rinkos kapitalizacijos); `acq_int` → NaN, jei nėra laikotarpio fakto ≤ t.

**Variantai:**
- `eq_issue_assets__prior0` – jautrumas;
- `conc_disclosed__nan_nodata` – C4 variantas.

**Dinaminė PIT patikra** (paleidimas 48640633158, `INVESTAI_C4_PIT_VERIFICATION_REPORT.md`): visi 115 požymių, visos 26 073 kūrimo eilutės – kelias A = kelias B, 0 skirtumų, 0 kilmės pažeidimų. Šaltinio tikslumas UNVERIFIED tik 8-K 2012 m. (26 požymiai × 2 377 eilutės).

## Pagal grupę

| Modulis | Požymių | Pavyzdžiai |
|---|---|---|
| `v3.features.features_fin` | 26 | accel, asset_g, asset_turn, cash_runway_y… |
| `v5.event_features.compute + v7_pit_clean.build.k8_clean` | 26 | k8_agreement_365d, k8_agreement_abnormal, k8_any_3y, k8_auditor_change_365d… |
| `v6.features_v6.fund_features` | 20 | accruals, capex_to_dep, deferred_rev_g, dio_chg… |
| `v5.quarterly.features` | 16 | q_cash, q_cash_runway_y, q_debt_lt, q_debt_lt_chg_yoy… |
| `v4.features_v4.extra` | 12 | burn_to_cash, current_ratio_chg, debt_equity, eq_issue_assets… |
| `v5.features_v5.extra5` | 5 | cash_conv, debt_due12_to_cash, ni_g, no_debt… |
| `v5.fsn_concentration.features (fsn_clean)` | 5 | conc_ar_top1, conc_disclosed, conc_rev_n10, conc_rev_named_sum… |
| `v6.features_v6.interactions` | 3 | accruals_x_growth, burn_x_low_runway, growth_x_profitable… |
| `v6.nt_filings.features (nt_clean)` | 2 | nt_10k_365d, nt_any_365d… |

## Požymiai, kuriems reikia sprendimo

| Požymis | Modulis | Priežastis |
|---|---|---|
| `burn_to_cash` | `v4.features_v4.extra` | capex trūksta → 0 (94); FCF ≥ 0 → 0,0 (deginimo nėra – ekonomiškai apibrėžta); grynieji ≤ 0 → 10 (riba) (124) |
| `burn_x_low_runway` | `v6.features_v6.interactions` | paveldi `burn_to_cash` (capex → 0); `runway_burn_y`: trump. investicijos kitos datos → 0 (`v6/features_v6.py` 175); FCF ≥ 0 → 0 |
| `cash_runway_y` | `v3.features.features_fin` | FCF: capex → 0; grynieji: trump. investicijos → 0; FCF ≥ 0 → 10 (riba) (`v3/features.py` 138, 166, 176) |
| `conc_disclosed` | `v5.fsn_concentration.features (fsn_clean)` | FS&Notes `no_data` → 0 (V6.2). C4 variantas `conc_disclosed__nan_nodata` – NaN |
| `debt_due12_to_cash` | `v5.features_v5.extra5` | grynieji: trump. investicijos trūksta → 0 (`v3/features.py` 166); grynieji ≤ 0 → 50 (riba) |
| `debt_equity` | `v4.features_v4.extra` | skola = pateiktų dalių suma, trūkstamos dalys → 0 (`v3/features.py` 168–169; `v4/features_v4.py` 113–117) |
| `ebitda_g` | `v3.features.features_fin` | D&A trūksta → 0 (`v3/features.py` 145, 148) |
| `ebitda_margin_chg` | `v3.features.features_fin` | D&A trūksta → 0 (`v3/features.py` 145, 148) |
| `fcf_conv` | `v3.features.features_fin` | FCF: capex → 0; EBITDA: D&A → 0 (`v3/features.py` 138, 145) |
| `fcf_margin` | `v4.features_v4.extra` | capex trūksta → 0 (`v4/features_v4.py` 94) |
| `fcf_margin_chg` | `v4.features_v4.extra` | capex trūksta → 0 (`v4/features_v4.py` 94–95) |
| `growth_x_profitable` | `v6.features_v6.interactions` | paveldi `fcf_margin` (capex → 0) |
| `netdebt_ebitda` | `v3.features.features_fin` | skola / grynieji trūksta → 0; EBITDA: D&A → 0 (`v3/features.py` 145, 177) |
| `no_debt` | `v5.features_v5.extra5` | skola = pateiktų dalių suma, trūkstamos dalys → 0 (`v3/features.py` 168–169) |
| `quick_ratio` | `v4.features_v4.extra` | atsargos trūksta → 0 (`v4/features_v4.py` 107) |
| `roic` | `v3.features.features_fin` | investuotas kapitalas: nuosavybė / skola / grynieji trūksta → 0 (`v3/features.py` 195) |
| `k8_*` (26) | `v5.event_features` | 8-K šaltinis: bulk submissions vs EDGAR full-index (0,54 % neatitikimų 2013–2021; 2012 Q2–Q4 netikrinama) |

## Visi 115 požymių (santrauka)

| Požymis | Grupė | Priklausomybės (SEC serijos) | Statusas |
|---|---|---|---|
| `accel` | augimas | rev | IMPLEMENTED |
| `accruals` | kokybė | assets, cfo, ni, rev | IMPLEMENTED |
| `accruals_x_growth` | sąveika | accruals, rev_g | IMPLEMENTED |
| `asset_g` | augimas | assets, rev | IMPLEMENTED |
| `asset_turn` | kokybė | assets, rev | IMPLEMENTED |
| `burn_to_cash` | sveikata | capex, cash, cfo, rev, sti | IMPLEMENTED_DECISION_REQUIRED |
| `burn_x_low_runway` | sąveika | burn_to_cash, runway_burn_y, fcf_positive | IMPLEMENTED_DECISION_REQUIRED |
| `capex_to_dep` | kokybė | capex, da, rev | IMPLEMENTED |
| `cash_conv` | kokybė | cfo, ni, rev | IMPLEMENTED |
| `cash_runway_y` | sveikata | capex, cash, cfo, rev, sti | IMPLEMENTED_DECISION_REQUIRED |
| `cfo_pos_share` | kokybė | cfo, rev | IMPLEMENTED |
| `conc_ar_top1` | koncentracija | – | IMPLEMENTED |
| `conc_disclosed` | koncentracija | – | IMPLEMENTED_DECISION_REQUIRED |
| `conc_rev_n10` | koncentracija | – | IMPLEMENTED |
| `conc_rev_named_sum` | koncentracija | – | IMPLEMENTED |
| `conc_rev_top1` | koncentracija | – | IMPLEMENTED |
| `current_ratio` | sveikata | assets_cur, liab_cur, rev | IMPLEMENTED |
| `current_ratio_chg` | sveikata | assets_cur, liab_cur, rev | IMPLEMENTED |
| `debt_due12_to_cash` | sveikata | cash, debt_due_12m, rev, sti | IMPLEMENTED_DECISION_REQUIRED |
| `debt_equity` | sveikata | debt, debt_cur, equity, rev, st_borrow | IMPLEMENTED_DECISION_REQUIRED |
| `debt_g` | sveikata | debt, rev | IMPLEMENTED |
| `deferred_rev_g` | augimas | deferred_rev, rev | IMPLEMENTED |
| `dilution` | praskiedimas | rev, shares | IMPLEMENTED |
| `dio_chg` | kokybė | cogs, inventory, rev | IMPLEMENTED |
| `dso_chg` | kokybė | receivables, rev | IMPLEMENTED |
| `ebitda_g` | augimas | opinc, rev | IMPLEMENTED_DECISION_REQUIRED |
| `ebitda_margin_chg` | kokybė | opinc, rev | IMPLEMENTED_DECISION_REQUIRED |
| `eq_issue_assets` | praskiedimas | assets, eq_issue, rev | IMPLEMENTED |
| `fcf_conv` | kokybė | capex, cfo, da, opinc, rev | IMPLEMENTED_DECISION_REQUIRED |
| `fcf_margin` | kokybė | capex, cfo, rev | IMPLEMENTED_DECISION_REQUIRED |
| `fcf_margin_chg` | augimas | capex, cfo, rev | IMPLEMENTED_DECISION_REQUIRED |
| `fcf_minus_sbc_margin` | kokybė | capex, cfo, rev, sbc | IMPLEMENTED |
| `fcf_positive` | sveikata | capex, cfo, rev | IMPLEMENTED |
| `g0` | augimas | rev | IMPLEMENTED |
| `g1` | augimas | rev | IMPLEMENTED |
| `gm` | kokybė | gp, rev | IMPLEMENTED |
| `gm_stab` | kokybė | rev | IMPLEMENTED |
| `gm_up` | kokybė | rev | IMPLEMENTED |
| `gp_assets` | kokybė | assets, gp, rev | IMPLEMENTED |
| `gp_g` | augimas | gp, rev | IMPLEMENTED |
| `gp_per_share_g` | augimas | gp, rev, shares | IMPLEMENTED |
| `growth_x_profitable` | sąveika | rev_g, fcf_margin | IMPLEMENTED_DECISION_REQUIRED |
| `incremental_margin` | kokybė | opinc, rev | IMPLEMENTED |
| `int_cov` | sveikata | interest, opinc, rev | IMPLEMENTED |
| `k8_agreement_365d` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_agreement_abnormal` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_any_3y` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_auditor_change_365d` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_bankruptcy_365d` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_days_since_agreement` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_days_since_auditor_change` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_days_since_listing_deficiency` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_days_since_non_reliance` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_days_since_obligation_accelerated` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_days_since_unregistered_equity` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_dilutive_90d` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_listing_deficiency_365d` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_negative_moderate_365d` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_negative_moderate_90d` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_negative_severe_365d` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_negative_severe_90d` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_neutral_365d` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_neutral_90d` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_non_reliance_365d` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_obligation_accelerated_365d` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_officer_change_365d` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_positive_leaning_365d` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_positive_leaning_90d` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_total_365d` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `k8_unregistered_equity_365d` | 8-K | – | IMPLEMENTED_DECISION_REQUIRED |
| `liab_assets` | sveikata | assets, liab, rev | IMPLEMENTED |
| `log_public_float` | dydis | public_float, rev | IMPLEMENTED |
| `margin_stab_5y` | kokybė | opinc, rev | IMPLEMENTED |
| `n_quarters_hist` | istorija | rev | IMPLEMENTED |
| `neg_equity` | sveikata | equity, rev | IMPLEMENTED |
| `netdebt_ebitda` | sveikata | cash, da, debt, debt_cur, opinc, rev… | IMPLEMENTED_DECISION_REQUIRED |
| `ni_g` | augimas | ni, rev | IMPLEMENTED |
| `no_debt` | sveikata | rev | IMPLEMENTED_DECISION_REQUIRED |
| `nt_10k_365d` | 8-K | – | IMPLEMENTED |
| `nt_any_365d` | 8-K | – | IMPLEMENTED |
| `op_consistency` | kokybė | opinc, rev | IMPLEMENTED |
| `op_margin` | kokybė | opinc, rev | IMPLEMENTED |
| `opmargin_chg` | kokybė | opinc, rev | IMPLEMENTED |
| `organic_g_proxy` | augimas | acq, rev | IMPLEMENTED |
| `q_cash` | ketvirtiniai | cash, rev | IMPLEMENTED |
| `q_cash_runway_y` | ketvirtiniai | capex, cash, cfo, rev | IMPLEMENTED |
| `q_debt_lt` | ketvirtiniai | debt, rev | IMPLEMENTED |
| `q_debt_lt_chg_yoy` | ketvirtiniai | debt, rev | IMPLEMENTED |
| `q_gm` | ketvirtiniai | gp, rev | IMPLEMENTED |
| `q_gm_chg_pp_yoy` | ketvirtiniai | gp, rev | IMPLEMENTED |
| `q_nm` | ketvirtiniai | ni, rev | IMPLEMENTED |
| `q_om` | ketvirtiniai | opinc, rev | IMPLEMENTED |
| `q_om_chg_pp_yoy` | ketvirtiniai | opinc, rev | IMPLEMENTED |
| `q_rev` | ketvirtiniai | rev | IMPLEMENTED |
| `q_rev_accel_pp` | ketvirtiniai | rev | IMPLEMENTED |
| `quick_ratio` | sveikata | assets_cur, inventory, liab_cur, rev | IMPLEMENTED_DECISION_REQUIRED |
| `rev_cagr2` | augimas | rev | IMPLEMENTED |
| `rev_cagr3` | augimas | rev | IMPLEMENTED |
| `rev_cagr5` | augimas | rev | IMPLEMENTED |
| `rev_consistency` | augimas | rev | IMPLEMENTED |
| `rev_g` | augimas | rev | IMPLEMENTED |
| `rev_per_share_g` | augimas | rev, shares | IMPLEMENTED |
| `rnd_g` | augimas | rev, rnd | IMPLEMENTED |
| `rnd_int` | kokybė | rev, rnd | IMPLEMENTED |
| `roa` | kokybė | assets, ni, rev | IMPLEMENTED |
| `roe` | kokybė | equity, ni, rev | IMPLEMENTED |
| `roic` | kokybė | cash, debt, debt_cur, equity, opinc, rev… | IMPLEMENTED_DECISION_REQUIRED |
| `roic_proxy` | kokybė | cash, debt, debt_cur, equity, opinc, rev | IMPLEMENTED |
| `rule_of_40` | augimas | capex, cfo, rev | IMPLEMENTED |
| `sbc_rev` | praskiedimas | rev, sbc | IMPLEMENTED |
| `ttm_capex` | ketvirtiniai | capex, rev | IMPLEMENTED |
| `ttm_cfo` | ketvirtiniai | cfo, rev | IMPLEMENTED |
| `ttm_fcf` | ketvirtiniai | capex, cfo, rev | IMPLEMENTED |
| `ttm_rev` | ketvirtiniai | rev | IMPLEMENTED |
| `ttm_sbc` | ketvirtiniai | rev, sbc | IMPLEMENTED |

## Kaip skaičiuojama (visiems faktų požymiams)

1. `v7_pit_clean.asof.asof_cf` – faktai, pateikti ≤ t ir pasibaigę ≤ t. Leidžiami vienetai: us-gaap – USD, shares; dei – USD, shares, pure. Kiekvienam laikotarpiui imama vėliausia versija, pateikta ≤ t. Įrašomos atmetimo priežastys.
2. Užšaldytas `v3.xbrl.company_series` (su V4/V5/V6 žymų plėtiniais, kaip V6.2) skaičiuoja TTM, ketvirčius ir momentines reikšmes tik iš 1 žingsnio faktų.
3. `strict_cleanup` pašalina tuščias serijas.
4. Užšaldytos formulės taikomos su V6.2 pirmenybe ir maskavimais. Defektiniai požymiai pakeisti C4 versijomis.
5. Rinkos kapitalizacija (Yahoo) modelio požymiams nenaudojama. Nepriklausomumas tikrinamas su dviem skirtingomis fiksuotomis reikšmėmis (`model_features_independent_of_mcap`).

**Apribojimas:** formulės nėra iš naujo nepriklausomai perrašytos – jos paveldėtos iš užšaldyto kodo, kad išliktų ta pati ekonominė prasmė. Nepriklausomas yra PIT sluoksnis ir patikra. Bendros formulių klaidos (ne PIT) šiuo darbu neaudituojamos.
