# INVESTAI C4 – AB-5 aprėpties ataskaita (preliminari)

- **Data:** 2026-12-11.
- **Požymių versija:** `pit_clean_v3` (pagrindinė semantika, S2-B).
- **Šaltinis:** PIT patikros paleidimas 48788793974, SEC `c4src-8117020d609b-3b32ffff696c`.
- **Eilutės:** visos 26 073 kūrimo eilutės (be pajamų – NaN).
- **Etiketės ir modelio rezultatai nenaudoti.**
- **Statusas: PRELIMINARI.** Oficialus AB-5 sąrašas apskaičiuojamas ta pačia funkcija (`evaluate.ab5_report`) iš **archyvuoto** C4 rinkinio (G3) prieš mokymą. Skirtumai įmanomi, nes SEC failas gyvas.
- **Taisyklė:** `coverage ≥ 0,40` – įtraukiama (užšaldyta V6.5b). Aprėptis – `v6.profile.coverage` (ne NaN dalis, 4 ženklai).
- **Ataskaitos SHA-256:** `9a8d888326c177bc24aaec8536f64c94103e4311f8928e1c65180c5d60791e4f`.

## 1. Suvestinė pagal tikslą ir rinkinį

A ir B naudoja tuos pačius bazinius rinkinius, todėl AB-5 abiem tikslams vienodas.

| Tikslas | Rinkinys | Požymių | Įtraukta | Pašalinta | AB-5 no-op? |
|---|---|---|---|---|---|
| `hg_biz_g12_v1` | `tree` | 115 | 95 | 20 | ne |
| `hg_biz_g12_v1` | `logit` | 72 | 67 | 5 | ne |
| `qv_q12_v1` | `tree` | 115 | 95 | 20 | ne |
| `qv_q12_v1` | `logit` | 72 | 67 | 5 | ne |

## 2. Pašalinami požymiai (aprėptis < 40 %)

| Požymis | C4 aprėptis | V6.2 aprėptis | Medžiai | Logit |
|---|---|---|---|---|
| `k8_days_since_obligation_accelerated` | 12,4 % | 12,5 % | ✓ |  |
| `conc_ar_top1` | 15,7 % | 15,7 % | ✓ |  |
| `netdebt_ebitda` | 17,5 % | 62,7 % | ✓ | ✓ |
| `roic` | 21,0 % | 76,3 % | ✓ | ✓ |
| `roic_proxy` | 22,2 % | 23,0 % | ✓ |  |
| `eq_issue_assets` | 22,7 % | 67,8 % | ✓ | ✓ |
| `q_cash_runway_y` | 23,6 % | 25,8 % | ✓ |  |
| `k8_days_since_non_reliance` | 24,2 % | 24,2 % | ✓ |  |
| `conc_rev_top1` | 26,1 % | 26,1 % | ✓ |  |
| `conc_rev_n10` | 26,1 % | 26,1 % | ✓ |  |
| `conc_rev_named_sum` | 26,1 % | 26,1 % | ✓ |  |
| `organic_g_proxy` | 26,5 % | 29,6 % | ✓ |  |
| `debt_due12_to_cash` | 29,1 % | 39,1 % | ✓ |  |
| `deferred_rev_g` | 29,9 % | 30,6 % | ✓ |  |
| `debt_equity` | 30,5 % | 61,7 % | ✓ | ✓ |
| `rnd_g` | 32,7 % | 33,5 % | ✓ |  |
| `rnd_int` | 32,7 % | 34,7 % | ✓ |  |
| `no_debt` | 33,5 % | 67,8 % | ✓ | ✓ |
| `k8_days_since_listing_deficiency` | 33,7 % | 33,7 % | ✓ |  |
| `k8_days_since_auditor_change` | 38,1 % | 38,1 % | ✓ |  |

## 3. Visi požymiai

| Požymis | C4 aprėptis | V6.2 aprėptis | AB-5 | Medžiai | Logit |
|---|---|---|---|---|---|
| `accel` | 91,5 % | 95,5 % | įtraukta | ✓ | ✓ |
| `accruals` | 92,9 % | 96,8 % | įtraukta | ✓ | ✓ |
| `accruals_x_growth` | 90,1 % | 92,3 % | įtraukta | ✓ | ✓ |
| `asset_g` | 93,7 % | 97,3 % | įtraukta | ✓ | ✓ |
| `asset_turn` | 94,5 % | 99,9 % | įtraukta | ✓ | ✓ |
| `burn_to_cash` | 64,4 % | 99,7 % | įtraukta | ✓ | ✓ |
| `burn_x_low_runway` | 63,3 % | 85,4 % | įtraukta | ✓ | ✓ |
| `capex_to_dep` | 77,9 % | 82,8 % | įtraukta | ✓ | ✓ |
| `cash_conv` | 61,7 % | 64,8 % | įtraukta | ✓ | ✓ |
| `cash_runway_y` | 61,4 % | 97,0 % | įtraukta | ✓ |  |
| `cfo_pos_share` | 94,5 % | 98,7 % | įtraukta | ✓ | ✓ |
| `conc_ar_top1` | 15,7 % | 15,7 % | **pašalinta** | ✓ |  |
| `conc_disclosed` | 99,9 % | 100,0 % | įtraukta | ✓ | ✓ |
| `conc_rev_n10` | 26,1 % | 26,1 % | **pašalinta** | ✓ |  |
| `conc_rev_named_sum` | 26,1 % | 26,1 % | **pašalinta** | ✓ |  |
| `conc_rev_top1` | 26,1 % | 26,1 % | **pašalinta** | ✓ |  |
| `current_ratio` | 81,0 % | 85,4 % | įtraukta | ✓ | ✓ |
| `current_ratio_chg` | 80,2 % | 82,9 % | įtraukta | ✓ | ✓ |
| `debt_due12_to_cash` | 29,1 % | 39,1 % | **pašalinta** | ✓ |  |
| `debt_equity` | 30,5 % | 61,7 % | **pašalinta** | ✓ | ✓ |
| `debt_g` | 51,5 % | 53,6 % | įtraukta | ✓ |  |
| `deferred_rev_g` | 29,9 % | 30,6 % | **pašalinta** | ✓ |  |
| `dilution` | 89,7 % | 92,8 % | įtraukta | ✓ | ✓ |
| `dio_chg` | 44,1 % | 45,0 % | įtraukta | ✓ |  |
| `dso_chg` | 59,1 % | 60,2 % | įtraukta | ✓ | ✓ |
| `ebitda_g` | 57,5 % | 61,8 % | įtraukta | ✓ | ✓ |
| `ebitda_margin_chg` | 73,9 % | 78,9 % | įtraukta | ✓ |  |
| `eq_issue_assets` | 22,7 % | 67,8 % | **pašalinta** | ✓ | ✓ |
| `fcf_conv` | 52,2 % | 62,8 % | įtraukta | ✓ | ✓ |
| `fcf_margin` | 80,3 % | 98,2 % | įtraukta | ✓ | ✓ |
| `fcf_margin_chg` | 77,9 % | 92,1 % | įtraukta | ✓ | ✓ |
| `fcf_minus_sbc_margin` | 72,6 % | 77,3 % | įtraukta | ✓ |  |
| `fcf_positive` | 81,2 % | 86,3 % | įtraukta | ✓ |  |
| `g0` | 92,2 % | 97,2 % | įtraukta | ✓ | ✓ |
| `g1` | 92,1 % | 96,2 % | įtraukta | ✓ | ✓ |
| `gm` | 54,4 % | 56,3 % | įtraukta | ✓ |  |
| `gm_stab` | 65,6 % | 66,1 % | įtraukta | ✓ | ✓ |
| `gm_up` | 65,6 % | 66,1 % | įtraukta | ✓ | ✓ |
| `gp_assets` | 54,1 % | 55,1 % | įtraukta | ✓ |  |
| `gp_g` | 52,6 % | 52,3 % | įtraukta | ✓ |  |
| `gp_per_share_g` | 50,7 % | 50,6 % | įtraukta | ✓ |  |
| `growth_x_profitable` | 78,8 % | 92,5 % | įtraukta | ✓ | ✓ |
| `incremental_margin` | 42,3 % | 41,2 % | įtraukta | ✓ |  |
| `int_cov` | 49,8 % | 53,7 % | įtraukta | ✓ |  |
| `k8_agreement_365d` | 100,0 % | 100,0 % | įtraukta | ✓ | ✓ |
| `k8_agreement_abnormal` | 100,0 % | 100,0 % | įtraukta | ✓ |  |
| `k8_any_3y` | 100,0 % | 100,0 % | įtraukta | ✓ | ✓ |
| `k8_auditor_change_365d` | 100,0 % | 100,0 % | įtraukta | ✓ | ✓ |
| `k8_bankruptcy_365d` | 100,0 % | 100,0 % | įtraukta | ✓ | ✓ |
| `k8_days_since_agreement` | 97,9 % | 97,8 % | įtraukta | ✓ | ✓ |
| `k8_days_since_auditor_change` | 38,1 % | 38,1 % | **pašalinta** | ✓ |  |
| `k8_days_since_listing_deficiency` | 33,7 % | 33,7 % | **pašalinta** | ✓ |  |
| `k8_days_since_non_reliance` | 24,2 % | 24,2 % | **pašalinta** | ✓ |  |
| `k8_days_since_obligation_accelerated` | 12,4 % | 12,5 % | **pašalinta** | ✓ |  |
| `k8_days_since_unregistered_equity` | 52,8 % | 52,8 % | įtraukta | ✓ |  |
| `k8_dilutive_90d` | 100,0 % | 100,0 % | įtraukta | ✓ | ✓ |
| `k8_listing_deficiency_365d` | 100,0 % | 100,0 % | įtraukta | ✓ | ✓ |
| `k8_negative_moderate_365d` | 100,0 % | 100,0 % | įtraukta | ✓ | ✓ |
| `k8_negative_moderate_90d` | 100,0 % | 100,0 % | įtraukta | ✓ | ✓ |
| `k8_negative_severe_365d` | 100,0 % | 100,0 % | įtraukta | ✓ | ✓ |
| `k8_negative_severe_90d` | 100,0 % | 100,0 % | įtraukta | ✓ | ✓ |
| `k8_neutral_365d` | 100,0 % | 100,0 % | įtraukta | ✓ | ✓ |
| `k8_neutral_90d` | 100,0 % | 100,0 % | įtraukta | ✓ | ✓ |
| `k8_non_reliance_365d` | 100,0 % | 100,0 % | įtraukta | ✓ | ✓ |
| `k8_obligation_accelerated_365d` | 100,0 % | 100,0 % | įtraukta | ✓ | ✓ |
| `k8_officer_change_365d` | 100,0 % | 100,0 % | įtraukta | ✓ | ✓ |
| `k8_positive_leaning_365d` | 100,0 % | 100,0 % | įtraukta | ✓ |  |
| `k8_positive_leaning_90d` | 100,0 % | 100,0 % | įtraukta | ✓ | ✓ |
| `k8_total_365d` | 100,0 % | 100,0 % | įtraukta | ✓ | ✓ |
| `k8_unregistered_equity_365d` | 100,0 % | 100,0 % | įtraukta | ✓ | ✓ |
| `liab_assets` | 72,5 % | 76,9 % | įtraukta | ✓ | ✓ |
| `log_public_float` | 93,1 % | 96,7 % | įtraukta | ✓ |  |
| `margin_stab_5y` | 44,6 % | 47,8 % | įtraukta | ✓ |  |
| `n_quarters_hist` | 94,3 % | 99,9 % | įtraukta | ✓ | ✓ |
| `neg_equity` | 92,5 % | 97,6 % | įtraukta | ✓ | ✓ |
| `netdebt_ebitda` | 17,5 % | 62,7 % | **pašalinta** | ✓ | ✓ |
| `ni_g` | 54,3 % | 56,1 % | įtraukta | ✓ |  |
| `no_debt` | 33,5 % | 67,8 % | **pašalinta** | ✓ | ✓ |
| `nt_10k_365d` | 100,0 % | 100,0 % | įtraukta | ✓ | ✓ |
| `nt_any_365d` | 100,0 % | 100,0 % | įtraukta | ✓ | ✓ |
| `op_consistency` | 83,1 % | 87,1 % | įtraukta | ✓ | ✓ |
| `op_margin` | 79,2 % | 84,0 % | įtraukta | ✓ | ✓ |
| `opmargin_chg` | 77,2 % | 78,9 % | įtraukta | ✓ | ✓ |
| `organic_g_proxy` | 26,5 % | 29,6 % | **pašalinta** | ✓ |  |
| `q_cash` | 91,4 % | 96,5 % | įtraukta | ✓ | ✓ |
| `q_cash_runway_y` | 23,6 % | 25,8 % | **pašalinta** | ✓ |  |
| `q_debt_lt` | 50,9 % | 54,0 % | įtraukta | ✓ |  |
| `q_debt_lt_chg_yoy` | 45,9 % | 47,6 % | įtraukta | ✓ |  |
| `q_gm` | 55,3 % | 56,8 % | įtraukta | ✓ |  |
| `q_gm_chg_pp_yoy` | 54,8 % | 55,5 % | įtraukta | ✓ |  |
| `q_nm` | 90,8 % | 95,7 % | įtraukta | ✓ | ✓ |
| `q_om` | 78,3 % | 82,3 % | įtraukta | ✓ | ✓ |
| `q_om_chg_pp_yoy` | 77,6 % | 81,4 % | įtraukta | ✓ | ✓ |
| `q_rev` | 92,5 % | 97,6 % | įtraukta | ✓ | ✓ |
| `q_rev_accel_pp` | 89,8 % | 93,2 % | įtraukta | ✓ | ✓ |
| `quick_ratio` | 56,6 % | 85,4 % | įtraukta | ✓ |  |
| `rev_cagr2` | 80,7 % | 82,5 % | įtraukta | ✓ |  |
| `rev_cagr3` | 67,7 % | 70,3 % | įtraukta | ✓ |  |
| `rev_cagr5` | 46,0 % | 47,9 % | įtraukta | ✓ |  |
| `rev_consistency` | 91,4 % | 93,2 % | įtraukta | ✓ | ✓ |
| `rev_g` | 91,5 % | 93,3 % | įtraukta | ✓ | ✓ |
| `rev_per_share_g` | 87,2 % | 89,1 % | įtraukta | ✓ | ✓ |
| `rnd_g` | 32,7 % | 33,5 % | **pašalinta** | ✓ |  |
| `rnd_int` | 32,7 % | 34,7 % | **pašalinta** | ✓ |  |
| `roa` | 94,0 % | 99,5 % | įtraukta | ✓ | ✓ |
| `roe` | 84,8 % | 88,5 % | įtraukta | ✓ |  |
| `roic` | 21,0 % | 76,3 % | **pašalinta** | ✓ | ✓ |
| `roic_proxy` | 22,2 % | 23,0 % | **pašalinta** | ✓ |  |
| `rule_of_40` | 78,8 % | 80,7 % | įtraukta | ✓ | ✓ |
| `sbc_rev` | 82,5 % | 87,6 % | įtraukta | ✓ | ✓ |
| `ttm_capex` | 81,2 % | 86,4 % | įtraukta | ✓ | ✓ |
| `ttm_cfo` | 93,6 % | 99,4 % | įtraukta | ✓ | ✓ |
| `ttm_fcf` | 80,9 % | 86,0 % | įtraukta | ✓ | ✓ |
| `ttm_rev` | 92,0 % | 97,6 % | įtraukta | ✓ |  |
| `ttm_sbc` | 83,5 % | 88,9 % | įtraukta | ✓ | ✓ |
