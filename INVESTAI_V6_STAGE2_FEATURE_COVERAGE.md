# InvestAI V6.2 – požymių aprėpties ataskaita

**Šaltinis:** `out_v6/stage2/results.json` → `coverage`. Paleidimas `47643988739`, kodas `aaabbad`.

**Lentelė:**
- kūrimo kohortos 2012–2021: **26 073 eilutės**, 15 390 su kainomis, 10 683 be kainų, 5 017 įmonių;
- 4.3 etapo lentelė turėjo 26 068 eilutes – +5 dėl naujesnio SEC / Yahoo atsisiuntimo;
- registre **183 požymiai**: 107 V5 + 21 ketvirtinis (4.3) + 55 nauji V6.

Aprėptis – eilučių dalis, kuriose požymis žinomas. Trūkumas niekada nepaverčiamas 0.

## 1. Santrauka pagal grupes (vidutinė požymių aprėptis)

| Grupė | Požymių | Visos | Su kainomis | Be kainų |
|---|---|---|---|---|
| Augimas | 20 | 67,9 % | 68,9 % | 66,5 % |
| Kokybė | 25 | 70,8 % | 71,2 % | 70,2 % |
| Sveikata | 16 | 69,0 % | 69,4 % | 68,4 % |
| Praskiedimas | 4 | 81,1 % | 82,0 % | 79,9 % |
| Koncentracija | 7 | 43,3 % | 43,4 % | 43,2 % |
| Rinka | 32 | 86,5 %* | 86,5 % | 23,2 %** |
| 8-K ir NT | 39 | 88,8 % | 88,5 % | 89,2 % |
| Ketvirtiniai (4.3) | 21 | 80,4 % | 80,4 % | 80,5 % |
| Dydis (public float), istorija | 2 | 96,7 %, 99,9 % | 94,3 %, 99,9 % | 100 %, 99,9 % |
| Sąveikos | 4 | 90,3 % | 90,0 % | 90,7 % |
| Insider (Form 4) | 8 | 99,0 % | 98,8 % | 99,3 % |
| Makro (FRED) | 5 | 100 % | 100 % | 100 % |

\* Rinkos požymių kūrimo aprėptis taisyklėms skaičiuota tik tarp kainuotų eilučių.
\** Įmonėms be kainų V5 rinkos grupėje kai kurie požymiai (`log_mcap`, `ps`, `ev_sales` ir pan.) skaičiuojami iš public float. Tai mišrus matas – žr. atrankos ataskaitą.

**Finansiniai ir ketvirtiniai požymiai** (vidurkis per 98 požymius):

| Pjūvis | Aprėptis |
|---|---|
| Metai 2012 → 2021 | 69,2 % → 71,5 % (stabilu; 2016–2017 maks. 72,6 %) |
| Public float kvintiliai Q1 → Q5 | 69,7 % → 74,1 %; be public float (873 eil.) – 55,5 % |
| Ne finansinės / kitos finansinės / draudikai / bankai | 74,6 % / 58,3 % / 52,1 % / 46,7 % |
| Sektoriai (istorinis SIC) | Gamyba 76,1 %, Paslaugos 74,1 %, Mažmeninė 74,9 %, Didmeninė 78,0 %, Kasyba ir energetika 66,8 %, Finansai ir NT 54,8 %, SPAC 46,9 % |

## 2. Nepakankama aprėptis

**Kūrimo aprėptis < 10 % – pašalinta pagal E4:**
- `k8_days_since_bankruptcy` – 2,4 %;
- `rpo_to_rev` – 8,1 %; RPO žyma tik nuo ASC 606 (2018);
- `conc_rev_unnamed` – 9,2 %.

**Aprėptis 10–60 % – tik medžių modeliams (R1), su trūkumo indikatoriumi.** Iš viso 36 požymiai turi 10–60 % aprėptį; 34 iš jų – kandidatai su R1 žyma (kiti 2 pašalinti dėl kitų taisyklių). Svarbiausi nauji V6:

| Požymis | Aprėptis | Kodėl maža |
|---|---|---|
| `roic_proxy` | 23,0 % | Reikia keturių balanso dalių abiem datoms (DM taisyklė); trumpalaikės skolos žyma dažnai nenurodoma |
| `ev_ebit`, `ev_ebit_sector_pct` | 25,4 % (kainuotos) | Ta pati skolos sąlyga + veiklos pelnas > 0 |
| `organic_g_proxy` | 29,6 % | Įsigijimų žyma dažnai nenurodoma (be žymos – NaN, ne 0) |
| `sh_return_yield` | 29,8 % (kainuotos) | Reikia ir dividendų, ir supirkimų žymų |
| `deferred_rev_g` | 30,6 % | Tik dalis įmonių turi atidėtųjų pajamų |
| `dio_chg` | 45,0 % | Paslaugų įmonės neturi atsargų |
| `margin_stab_5y`, `rev_cagr5` | 47,8 %, 47,9 % | Reikia 5 m. XBRL istorijos – iki 2014–2016 beveik nėra |
| `gp_per_share_g`, `gp_assets` | 50,6 %, 55,1 % | Bendrojo pelno žyma |

**Pastaba dėl `k8_days_since_*`:** NaN reiškia „įvykio niekada nebuvo“ (informacija), ne duomenų trūkumą. Šiems požymiams aprėpties taisyklė (E4, R1) yra griežtesnė, nei reikėtų. Rezultatas: `k8_days_since_bankruptcy` pašalintas, kiti – tik medžiams. Taisyklė užregistruota iš anksto, todėl nekeičiama. Siūlymas naujai versijai – atskiras indikatorius „niekada“.

## 3. Struktūriniai aprėpties pokyčiai

Aprėpties šuoliai ≥ 20 p. p. tarp gretimų metų (R3):

| Požymis | Šuolis | Priežastis |
|---|---|---|
| `lease_to_assets` | 2019: +81,9 p. p. | ASC 842 – **pašalintas (E5, tik po lūžio)** |
| `rev_cagr2`, `rev_cagr3`, `rev_cagr5`, `margin_stab_5y` | 2013–2016 | XBRL istorija prasideda 2009–2010 – kelių metų požymiai atsiranda vėliau |
| `ps_hist_pct`, `ps_own_hist20`, `fcf_yield_3y`, `fcf_yield_sector_pct` | 2013: +36–42 p. p. | Tas pats (istorijos ilgis) |
| `incremental_margin` | 2021: +22,9 p. p. | 2021 m. daugumos įmonių pajamos augo > 5 % (sąlyga) – ekonominis, ne duomenų pokytis |
| `downside_beta36` | 2018: −90,9; 2020: +94,6 p. p. | Reikia ≥ 8 mėn. su neigiama SPY grąža per 36 mėn. 2016–2019 m. tokių mėnesių buvo per mažai – požymis tų metų kohortoms nežinomas. **Apibrėžimo trūkumas** – tinka tik medžiams; siūloma peržiūrėti naujoje versijoje |

## 4. Lentelės

Pilnos lentelės (kiekvienas požymis): bendra, pagal metus, pagal dydį (public float kvintiliai – vienodas matas abiem grupėms; mišrus V4 kvintilis – kapitalizacija arba public float), pagal sektorių (10-K antraštės SIC datai t). Lentelių šaltinis – `out_v6/stage2/tables/`.

### 4.1 Bendra aprėptis ir statusas

| Požymis | Kilmė | Grupė | Tipas | Visos | Su kainomis | Be kainų | Ne finansinės | Statusas |
|---|---|---|---|---|---|---|---|---|
| `rev_g` | v5 | augimas | fund | 93,3 | 92,4 | 94,5 | 93,7 | candidate |
| `g0` | v5 | augimas | fund | 97,2 | 97,4 | 97,0 | 97,3 | candidate |
| `g1` | v5 | augimas | fund | 96,2 | 96,0 | 96,5 | 96,3 | candidate |
| `accel` | v5 | augimas | fund | 95,5 | 95,4 | 95,8 | 95,7 | candidate |
| `rev_cagr2` | v5 | augimas | fund | 82,5 | 84,2 | 80,2 | 83,2 | candidate |
| `rev_cagr3` | v5 | augimas | fund | 70,3 | 74,2 | 64,7 | 71,0 | candidate |
| `gp_g` | v5 | augimas | fund | 52,3 | 53,2 | 51,2 | 60,2 | candidate |
| `ebitda_g` | v5 | augimas | fund | 61,8 | 63,0 | 60,0 | 66,5 | candidate |
| `ni_g` | v5 | augimas | fund | 56,1 | 63,2 | 45,8 | 53,1 | candidate |
| `fcf_margin_chg` | v5 | augimas | fund | 92,1 | 91,3 | 93,2 | 92,5 | candidate |
| `rev_consistency` | v5 | augimas | fund | 93,2 | 92,5 | 94,2 | 93,6 | candidate |
| `asset_g` | v5 | augimas | fund | 97,3 | 96,2 | 98,9 | 97,2 | candidate |
| `rnd_g` | v5 | augimas | fund | 33,5 | 31,4 | 36,4 | 39,1 | candidate |
| `gm_up` | v5 | kokybė | fund | 66,1 | 67,6 | 64,0 | 75,2 | candidate |
| `gm` | v5 | kokybė | fund | 56,3 | 57,6 | 54,5 | 64,4 | candidate |
| `gm_stab` | v5 | kokybė | fund | 66,1 | 67,6 | 64,0 | 75,2 | candidate |
| `opmargin_chg` | v5 | kokybė | fund | 78,9 | 76,9 | 81,7 | 86,1 | candidate |
| `ebitda_margin_chg` | v5 | kokybė | fund | 78,9 | 76,9 | 81,7 | 86,1 | candidate |
| `roa` | v5 | kokybė | fund | 99,5 | 99,6 | 99,4 | 99,6 | candidate |
| `roic` | v5 | kokybė | fund | 76,3 | 76,1 | 76,5 | 82,9 | candidate |
| `asset_turn` | v5 | kokybė | fund | 99,9 | 99,9 | 99,8 | 99,9 | candidate |
| `cfo_pos_share` | v5 | kokybė | fund | 98,7 | 97,9 | 99,8 | 98,7 | candidate |
| `fcf_margin` | v5 | kokybė | fund | 98,2 | 98,2 | 98,1 | 98,2 | candidate |
| `fcf_conv` | v5 | kokybė | fund | 62,8 | 65,2 | 59,4 | 67,4 | candidate |
| `cash_conv` | v5 | kokybė | fund | 64,8 | 71,7 | 55,0 | 61,9 | candidate |
| `op_consistency` | v5 | kokybė | fund | 87,1 | 85,7 | 89,1 | 93,8 | candidate |
| `rnd_int` | v5 | kokybė | fund | 34,7 | 33,4 | 36,7 | 40,6 | candidate |
| `cash_runway_y` | v5 | sveikata | fund | 97,0 | 96,8 | 97,4 | 98,0 | candidate |
| `current_ratio` | v5 | sveikata | fund | 85,4 | 84,3 | 86,9 | 98,0 | candidate |
| `quick_ratio` | v5 | sveikata | fund | 85,4 | 84,3 | 86,9 | 98,0 | candidate |
| `current_ratio_chg` | v5 | sveikata | fund | 82,9 | 80,8 | 85,9 | 95,2 | candidate |
| `netdebt_ebitda` | v5 | sveikata | fund | 62,7 | 65,1 | 59,2 | 67,3 | candidate |
| `debt_equity` | v5 | sveikata | fund | 61,7 | 64,6 | 57,6 | 62,1 | candidate |
| `neg_equity` | v5 | sveikata | fund | 97,6 | 98,5 | 96,4 | 97,6 | candidate |
| `liab_assets` | v5 | sveikata | fund | 76,9 | 75,7 | 78,7 | 73,1 | candidate |
| `int_cov` | v5 | sveikata | fund | 53,7 | 52,7 | 55,1 | 57,5 | candidate |
| `debt_g` | v5 | sveikata | fund | 53,6 | 54,3 | 52,6 | 54,1 | candidate |
| `burn_to_cash` | v5 | sveikata | fund | 99,7 | 99,7 | 99,7 | 99,7 | candidate |
| `debt_due12_to_cash` | v5 | sveikata | fund | 39,1 | 41,8 | 35,1 | 39,2 | candidate |
| `no_debt` | v5 | sveikata | fund | 67,8 | 69,1 | 66,0 | 69,0 | candidate |
| `lease_to_assets` | v5 | sveikata | fund | 28,0 | 33,2 | 20,6 | 27,6 | excluded |
| `dilution` | v5 | praskiedimas | fund | 92,8 | 94,9 | 89,9 | 92,8 | candidate |
| `sbc_rev` | v5 | praskiedimas | fund | 87,6 | 86,3 | 89,6 | 89,5 | candidate |
| `eq_issue_assets` | v5 | praskiedimas | fund | 67,8 | 67,4 | 68,5 | 66,2 | candidate |
| `acq_int` | v5 | praskiedimas | fund | 76,1 | 79,3 | 71,6 | 78,3 | excluded |
| `conc_rev_top1` | v5 | koncentracija | fund | 26,1 | 26,9 | 24,9 | 29,2 | candidate |
| `conc_rev_n10` | v5 | koncentracija | fund | 26,1 | 26,9 | 24,9 | 29,2 | candidate |
| `conc_rev_named_sum` | v5 | koncentracija | fund | 26,1 | 26,9 | 24,9 | 29,2 | candidate |
| `conc_rev_unnamed` | v5 | koncentracija | fund | 9,2 | 8,6 | 10,1 | 10,0 | excluded |
| `conc_ar_top1` | v5 | koncentracija | fund | 15,7 | 14,7 | 17,2 | 18,0 | candidate |
| `conc_disclosed` | v5 | koncentracija | fund | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `conc_no_disclosure` | v5 | koncentracija | fund | 100,0 | 100,0 | 100,0 | 100,0 | excluded |
| `log_mcap` | v5 | rinka | market | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `liq` | v5 | rinka | market | 58,8 | 99,7 | 0,0 | 57,8 | candidate |
| `ret12` | v5 | rinka | market | 57,0 | 96,5 | 0,0 | 55,9 | candidate |
| `mom3` | v5 | rinka | market | 58,7 | 99,4 | 0,0 | 57,6 | candidate |
| `mom6` | v5 | rinka | market | 58,1 | 98,4 | 0,0 | 57,0 | candidate |
| `rs12` | v5 | rinka | market | 57,0 | 96,5 | 0,0 | 55,9 | candidate |
| `rs_sector12` | v5 | rinka | market | 55,8 | 94,5 | 0,0 | 55,4 | candidate |
| `vol12` | v5 | rinka | market | 58,0 | 98,3 | 0,0 | 57,0 | candidate |
| `mdd12` | v5 | rinka | market | 58,3 | 98,8 | 0,0 | 57,3 | candidate |
| `dist_low` | v5 | rinka | market | 59,0 | 100,0 | 0,0 | 58,0 | candidate |
| `ps` | v5 | rinka | market | 98,5 | 98,5 | 98,4 | 98,5 | candidate |
| `ev_sales` | v5 | rinka | market | 97,0 | 97,8 | 95,9 | 97,4 | candidate |
| `ebitda_ev` | v5 | rinka | market | 84,1 | 83,3 | 85,2 | 91,7 | candidate |
| `fcf_yield` | v5 | rinka | market | 99,7 | 99,7 | 99,7 | 99,7 | candidate |
| `bm` | v5 | rinka | market | 97,6 | 98,5 | 96,4 | 97,6 | candidate |
| `earn_yield` | v5 | rinka | market | 99,6 | 99,7 | 99,5 | 99,7 | candidate |
| `ps_hist_pct` | v5 | rinka | market | 50,4 | 85,4 | 0,0 | 49,8 | candidate |
| `eq_issue_mcap` | v5 | rinka | market | 67,9 | 67,4 | 68,6 | 66,2 | excluded |
| `k8_agreement_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `k8_agreement_termination_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | excluded |
| `k8_bankruptcy_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `k8_cyber_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | excluded |
| `k8_acquisition_completed_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | excluded |
| `k8_debt_obligation_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | excluded |
| `k8_obligation_accelerated_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `k8_exit_costs_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | excluded |
| `k8_impairment_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | excluded |
| `k8_listing_deficiency_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `k8_unregistered_equity_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `k8_auditor_change_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `k8_non_reliance_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `k8_control_change_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | excluded |
| `k8_officer_change_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `k8_reg_fd_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | excluded |
| `k8_other_event_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | excluded |
| `k8_negative_severe_90d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `k8_negative_severe_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `k8_negative_moderate_90d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `k8_negative_moderate_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `k8_dilutive_90d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `k8_dilutive_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | excluded |
| `k8_positive_leaning_90d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `k8_positive_leaning_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `k8_neutral_90d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `k8_neutral_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `k8_days_since_bankruptcy` | v5 | 8-K | event | 2,4 | 2,0 | 3,0 | 2,6 | excluded |
| `k8_days_since_obligation_accelerated` | v5 | 8-K | event | 12,5 | 11,5 | 13,8 | 13,3 | candidate |
| `k8_days_since_listing_deficiency` | v5 | 8-K | event | 33,7 | 31,0 | 37,5 | 34,5 | candidate |
| `k8_days_since_auditor_change` | v5 | 8-K | event | 38,1 | 37,0 | 39,7 | 38,4 | candidate |
| `k8_days_since_non_reliance` | v5 | 8-K | event | 24,2 | 22,7 | 26,3 | 24,7 | candidate |
| `k8_days_since_unregistered_equity` | v5 | 8-K | event | 52,8 | 48,1 | 59,6 | 52,0 | candidate |
| `k8_days_since_agreement` | v5 | 8-K | event | 97,8 | 97,5 | 98,3 | 98,1 | candidate |
| `k8_agreement_abnormal` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `k8_any_3y` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `k8_total_365d` | v5 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `q_rev` | v5_stage43_quarterly | ketvirtiniai | quarterly | 97,6 | 98,0 | 97,1 | 97,9 | candidate |
| `q_rev_yoy` | v5_stage43_quarterly | ketvirtiniai | quarterly | 95,6 | 96,1 | 95,0 | 95,9 | excluded |
| `q_rev_yoy_prev` | v5_stage43_quarterly | ketvirtiniai | quarterly | 93,7 | 93,7 | 93,6 | 93,9 | excluded |
| `q_rev_accel_pp` | v5_stage43_quarterly | ketvirtiniai | quarterly | 93,2 | 93,2 | 93,1 | 93,4 | candidate |
| `q_gm` | v5_stage43_quarterly | ketvirtiniai | quarterly | 56,8 | 58,2 | 54,8 | 64,8 | candidate |
| `q_om` | v5_stage43_quarterly | ketvirtiniai | quarterly | 82,3 | 81,5 | 83,6 | 89,7 | candidate |
| `q_nm` | v5_stage43_quarterly | ketvirtiniai | quarterly | 95,7 | 96,2 | 95,0 | 95,9 | candidate |
| `q_gm_chg_pp_yoy` | v5_stage43_quarterly | ketvirtiniai | quarterly | 55,5 | 56,9 | 53,5 | 63,5 | candidate |
| `q_om_chg_pp_yoy` | v5_stage43_quarterly | ketvirtiniai | quarterly | 81,4 | 80,7 | 82,5 | 88,7 | candidate |
| `ttm_rev` | v5_stage43_quarterly | ketvirtiniai | quarterly | 97,6 | 98,0 | 96,9 | 97,8 | candidate |
| `ttm_cfo` | v5_stage43_quarterly | ketvirtiniai | quarterly | 99,4 | 99,6 | 99,1 | 99,4 | candidate |
| `ttm_capex` | v5_stage43_quarterly | ketvirtiniai | quarterly | 86,4 | 87,0 | 85,6 | 91,8 | candidate |
| `ttm_fcf` | v5_stage43_quarterly | ketvirtiniai | quarterly | 86,0 | 86,6 | 85,2 | 91,4 | candidate |
| `ttm_fcf_margin` | v5_stage43_quarterly | ketvirtiniai | quarterly | 83,5 | 84,4 | 82,3 | 88,9 | excluded |
| `ttm_sbc` | v5_stage43_quarterly | ketvirtiniai | quarterly | 88,9 | 87,7 | 90,8 | 91,0 | candidate |
| `ttm_sbc_rev` | v5_stage43_quarterly | ketvirtiniai | quarterly | 85,9 | 85,0 | 87,3 | 88,1 | excluded |
| `q_cash` | v5_stage43_quarterly | ketvirtiniai | quarterly | 96,5 | 96,4 | 96,7 | 97,6 | candidate |
| `q_debt_lt` | v5_stage43_quarterly | ketvirtiniai | quarterly | 54,0 | 54,6 | 53,1 | 55,2 | candidate |
| `q_debt_lt_chg_yoy` | v5_stage43_quarterly | ketvirtiniai | quarterly | 47,6 | 48,2 | 46,9 | 48,6 | candidate |
| `q_current_ratio` | v5_stage43_quarterly | ketvirtiniai | quarterly | 84,9 | 83,9 | 86,3 | 97,5 | excluded |
| `q_cash_runway_y` | v5_stage43_quarterly | ketvirtiniai | quarterly | 25,8 | 22,1 | 31,1 | 28,8 | candidate |
| `gp_assets` | v6 | kokybė | fund | 55,1 | 55,7 | 54,2 | 62,9 | candidate |
| `accruals` | v6 | kokybė | fund | 96,8 | 95,7 | 98,3 | 96,7 | candidate |
| `roic_proxy` | v6 | kokybė | fund | 23,0 | 24,4 | 21,1 | 26,3 | candidate |
| `roe` | v6 | kokybė | fund | 88,5 | 89,7 | 86,8 | 87,5 | candidate |
| `op_margin` | v6 | kokybė | fund | 84,0 | 82,7 | 85,8 | 91,5 | candidate |
| `margin_stab_5y` | v6 | kokybė | fund | 47,8 | 51,6 | 42,2 | 52,2 | candidate |
| `incremental_margin` | v6 | kokybė | fund | 41,2 | 41,4 | 40,8 | 44,6 | candidate |
| `capex_to_dep` | v6 | kokybė | fund | 82,8 | 83,0 | 82,4 | 89,1 | candidate |
| `fcf_minus_sbc_margin` | v6 | kokybė | fund | 77,3 | 76,8 | 78,0 | 82,8 | candidate |
| `dso_chg` | v6 | kokybė | fund | 60,2 | 58,1 | 63,2 | 69,3 | candidate |
| `dio_chg` | v6 | kokybė | fund | 45,0 | 47,5 | 41,5 | 53,0 | candidate |
| `deferred_rev_g` | v6 | augimas | fund | 30,6 | 27,7 | 34,9 | 33,0 | candidate |
| `rpo_to_rev` | v6 | augimas | fund | 8,1 | 9,2 | 6,5 | 9,2 | excluded |
| `rev_per_share_g` | v6 | augimas | fund | 89,1 | 91,3 | 85,9 | 89,6 | candidate |
| `gp_per_share_g` | v6 | augimas | fund | 50,6 | 52,5 | 48,0 | 58,2 | candidate |
| `rule_of_40` | v6 | augimas | fund | 80,7 | 80,4 | 81,2 | 86,0 | candidate |
| `organic_g_proxy` | v6 | augimas | fund | 29,6 | 31,2 | 27,2 | 31,6 | candidate |
| `rev_cagr5` | v6 | augimas | fund | 47,9 | 54,7 | 38,1 | 48,5 | candidate |
| `fcf_positive` | v6 | sveikata | fund | 86,3 | 86,8 | 85,7 | 91,8 | candidate |
| `runway_burn_y` | v6 | sveikata | fund | 25,8 | 22,1 | 31,2 | 28,9 | excluded |
| `log_public_float` | v6 | dydis | fund | 96,7 | 94,3 | 100,0 | 96,5 | candidate |
| `n_quarters_hist` | v6 | istorija | fund | 99,9 | 99,9 | 99,9 | 100,0 | candidate |
| `ev_ebit` | v6 | rinka | market | 15,0 | 25,4 | 0,0 | 16,9 | candidate |
| `fcf_yield_3y` | v6 | rinka | market | 44,5 | 75,4 | 0,0 | 47,0 | candidate |
| `sh_return_yield` | v6 | rinka | market | 17,6 | 29,8 | 0,0 | 16,2 | candidate |
| `ps_own_hist20` | v6 | rinka | market | 50,3 | 85,2 | 0,0 | 49,8 | excluded |
| `idio_vol36` | v6 | rinka | market | 54,9 | 93,0 | 0,0 | 53,8 | candidate |
| `beta36` | v6 | rinka | market | 54,9 | 93,0 | 0,0 | 53,8 | candidate |
| `downside_beta36` | v6 | rinka | market | 42,1 | 71,3 | 0,0 | 41,5 | candidate |
| `mdd36` | v6 | rinka | market | 54,9 | 93,0 | 0,0 | 53,8 | candidate |
| `mom_12_1` | v6 | rinka | market | 57,0 | 96,5 | 0,0 | 55,9 | candidate |
| `mom_6_12` | v6 | rinka | market | 57,0 | 96,5 | 0,0 | 55,9 | candidate |
| `mom_3_6` | v6 | rinka | market | 57,0 | 96,5 | 0,0 | 55,9 | candidate |
| `amihud12` | v6 | rinka | market | 57,8 | 97,9 | 0,0 | 56,8 | candidate |
| `ev_ebit_sector_pct` | v6 | rinka | market | 15,0 | 25,4 | 0,0 | 16,9 | candidate |
| `fcf_yield_sector_pct` | v6 | rinka | market | 44,5 | 75,4 | 0,0 | 47,0 | candidate |
| `growth_x_profitable` | v6 | sąveika | fund | 92,5 | 91,7 | 93,7 | 93,0 | candidate |
| `ev_sales_growth_adj` | v6 | sąveika | market | 91,0 | 91,0 | 91,1 | 91,8 | candidate |
| `burn_x_low_runway` | v6 | sąveika | fund | 85,4 | 85,9 | 84,6 | 90,8 | candidate |
| `accruals_x_growth` | v6 | sąveika | fund | 92,3 | 91,5 | 93,3 | 92,7 | candidate |
| `nt_10k_365d` | v6 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `nt_any_365d` | v6 | 8-K | event | 100,0 | 100,0 | 100,0 | 100,0 | candidate |
| `f4_buyers_12m` | v6 | insider | insider | 99,5 | 99,6 | 99,3 | 99,6 | profiling_only |
| `f4_sellers_12m` | v6 | insider | insider | 99,5 | 99,6 | 99,3 | 99,6 | profiling_only |
| `f4_buy_n_12m` | v6 | insider | insider | 99,5 | 99,6 | 99,3 | 99,6 | profiling_only |
| `f4_sell_n_12m` | v6 | insider | insider | 99,5 | 99,6 | 99,3 | 99,6 | profiling_only |
| `f4_net_n_12m` | v6 | insider | insider | 99,5 | 99,6 | 99,3 | 99,6 | profiling_only |
| `f4_net_value_pf_12m` | v6 | insider | insider | 96,1 | 93,9 | 99,3 | 96,2 | profiling_only |
| `f4_any_buy_6m` | v6 | insider | insider | 99,5 | 99,6 | 99,3 | 99,6 | profiling_only |
| `f4_filings_12m` | v6 | insider | insider | 99,5 | 99,6 | 99,3 | 99,6 | profiling_only |
| `macro_rate10` | v6 | makro | macro | 100,0 | 100,0 | 100,0 | 100,0 | profiling_only |
| `macro_rate3m` | v6 | makro | macro | 100,0 | 100,0 | 100,0 | 100,0 | profiling_only |
| `macro_term_spread` | v6 | makro | macro | 100,0 | 100,0 | 100,0 | 100,0 | profiling_only |
| `macro_unrate` | v6 | makro | macro | 100,0 | 100,0 | 100,0 | 100,0 | profiling_only |
| `macro_unrate_chg12` | v6 | makro | macro | 100,0 | 100,0 | 100,0 | 100,0 | profiling_only |

### 4.2 Pagal metus (%)

| Požymis | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|---|---|---|---|---|
| `rev_g` | 95 | 96 | 95 | 95 | 95 | 95 | 86 | 94 | 94 | 89 |
| `g0` | 98 | 98 | 98 | 97 | 97 | 97 | 97 | 97 | 97 | 96 |
| `g1` | 98 | 97 | 97 | 96 | 97 | 96 | 95 | 97 | 96 | 94 |
| `accel` | 97 | 97 | 97 | 96 | 96 | 96 | 94 | 96 | 95 | 93 |
| `rev_cagr2` | 42 | 90 | 89 | 88 | 89 | 90 | 82 | 80 | 88 | 84 |
| `rev_cagr3` | 16 | 40 | 82 | 82 | 82 | 85 | 78 | 75 | 76 | 79 |
| `gp_g` | 56 | 56 | 55 | 54 | 54 | 54 | 49 | 51 | 50 | 47 |
| `ebitda_g` | 71 | 70 | 66 | 65 | 63 | 62 | 62 | 59 | 56 | 48 |
| `ni_g` | 64 | 63 | 61 | 59 | 56 | 57 | 57 | 56 | 47 | 45 |
| `fcf_margin_chg` | 94 | 95 | 93 | 93 | 93 | 94 | 85 | 92 | 93 | 88 |
| `rev_consistency` | 94 | 96 | 94 | 95 | 95 | 95 | 87 | 93 | 95 | 89 |
| `asset_g` | 98 | 98 | 97 | 98 | 98 | 98 | 97 | 97 | 98 | 95 |
| `rnd_g` | 32 | 33 | 32 | 33 | 34 | 35 | 33 | 33 | 34 | 34 |
| `gm_up` | 64 | 66 | 66 | 66 | 66 | 67 | 65 | 67 | 67 | 66 |
| `gm` | 59 | 58 | 58 | 57 | 57 | 57 | 55 | 55 | 54 | 54 |
| `gm_stab` | 64 | 66 | 66 | 66 | 66 | 67 | 65 | 67 | 67 | 66 |
| `opmargin_chg` | 82 | 83 | 80 | 81 | 81 | 82 | 74 | 77 | 77 | 73 |
| `ebitda_margin_chg` | 82 | 83 | 80 | 81 | 81 | 82 | 74 | 77 | 77 | 73 |
| `roa` | 99 | 99 | 99 | 99 | 99 | 100 | 100 | 100 | 100 | 100 |
| `roic` | 80 | 80 | 80 | 79 | 78 | 77 | 76 | 72 | 71 | 71 |
| `asset_turn` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `cfo_pos_share` | 99 | 99 | 99 | 99 | 99 | 99 | 99 | 99 | 99 | 97 |
| `fcf_margin` | 99 | 99 | 98 | 98 | 98 | 98 | 98 | 98 | 98 | 98 |
| `fcf_conv` | 71 | 69 | 68 | 65 | 63 | 65 | 64 | 59 | 52 | 55 |
| `cash_conv` | 72 | 70 | 70 | 66 | 63 | 66 | 66 | 64 | 54 | 61 |
| `op_consistency` | 88 | 87 | 87 | 87 | 88 | 88 | 87 | 86 | 86 | 86 |
| `rnd_int` | 33 | 33 | 34 | 34 | 35 | 35 | 34 | 34 | 35 | 38 |
| `cash_runway_y` | 97 | 97 | 96 | 96 | 96 | 96 | 97 | 98 | 98 | 98 |
| `current_ratio` | 88 | 88 | 87 | 87 | 86 | 86 | 84 | 83 | 83 | 84 |
| `quick_ratio` | 88 | 88 | 87 | 87 | 86 | 86 | 84 | 83 | 83 | 84 |
| `current_ratio_chg` | 87 | 86 | 84 | 84 | 84 | 84 | 82 | 81 | 81 | 79 |
| `netdebt_ebitda` | 71 | 69 | 68 | 65 | 63 | 65 | 64 | 59 | 52 | 55 |
| `debt_equity` | 59 | 60 | 61 | 61 | 61 | 62 | 62 | 63 | 64 | 63 |
| `neg_equity` | 98 | 98 | 98 | 97 | 97 | 97 | 98 | 98 | 98 | 98 |
| `liab_assets` | 71 | 72 | 73 | 74 | 76 | 76 | 79 | 81 | 82 | 83 |
| `int_cov` | 57 | 57 | 56 | 55 | 55 | 54 | 53 | 51 | 50 | 51 |
| `debt_g` | 45 | 51 | 53 | 54 | 55 | 56 | 57 | 56 | 56 | 53 |
| `burn_to_cash` | 100 | 100 | 100 | 100 | 99 | 100 | 100 | 100 | 100 | 100 |
| `debt_due12_to_cash` | 28 | 40 | 40 | 40 | 39 | 39 | 40 | 40 | 42 | 42 |
| `no_debt` | 64 | 65 | 66 | 67 | 68 | 69 | 68 | 70 | 71 | 69 |
| `lease_to_assets` | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 83 | 89 | 84 |
| `dilution` | 92 | 94 | 92 | 93 | 93 | 93 | 93 | 93 | 94 | 90 |
| `sbc_rev` | 88 | 88 | 88 | 88 | 88 | 88 | 88 | 87 | 87 | 88 |
| `eq_issue_assets` | 61 | 63 | 65 | 66 | 67 | 68 | 70 | 71 | 72 | 73 |
| `acq_int` | 77 | 77 | 78 | 77 | 77 | 77 | 76 | 75 | 75 | 73 |
| `conc_rev_top1` | 4 | 13 | 22 | 24 | 26 | 28 | 34 | 34 | 34 | 36 |
| `conc_rev_n10` | 4 | 13 | 22 | 24 | 26 | 28 | 34 | 34 | 34 | 36 |
| `conc_rev_named_sum` | 4 | 13 | 22 | 24 | 26 | 28 | 34 | 34 | 34 | 36 |
| `conc_rev_unnamed` | 1 | 5 | 8 | 12 | 13 | 12 | 11 | 11 | 10 | 8 |
| `conc_ar_top1` | 3 | 10 | 15 | 18 | 18 | 18 | 17 | 18 | 18 | 20 |
| `conc_disclosed` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `conc_no_disclosure` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `log_mcap` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `liq` | 44 | 48 | 50 | 52 | 55 | 59 | 62 | 66 | 70 | 75 |
| `ret12` | 43 | 47 | 48 | 50 | 54 | 58 | 60 | 64 | 69 | 71 |
| `mom3` | 44 | 48 | 50 | 52 | 55 | 59 | 62 | 66 | 70 | 74 |
| `mom6` | 44 | 47 | 49 | 51 | 55 | 59 | 62 | 65 | 69 | 73 |
| `rs12` | 43 | 47 | 48 | 50 | 54 | 58 | 60 | 64 | 69 | 71 |
| `rs_sector12` | 41 | 44 | 45 | 47 | 54 | 57 | 60 | 64 | 69 | 71 |
| `vol12` | 44 | 47 | 49 | 51 | 55 | 59 | 62 | 65 | 69 | 73 |
| `mdd12` | 44 | 48 | 50 | 51 | 55 | 59 | 62 | 65 | 69 | 74 |
| `dist_low` | 44 | 48 | 50 | 52 | 56 | 60 | 63 | 66 | 71 | 75 |
| `ps` | 99 | 99 | 99 | 98 | 98 | 99 | 99 | 98 | 98 | 98 |
| `ev_sales` | 98 | 98 | 98 | 97 | 97 | 97 | 97 | 97 | 96 | 95 |
| `ebitda_ev` | 86 | 86 | 86 | 86 | 85 | 86 | 84 | 82 | 81 | 81 |
| `fcf_yield` | 100 | 100 | 100 | 100 | 99 | 100 | 100 | 100 | 100 | 100 |
| `bm` | 98 | 98 | 98 | 97 | 97 | 97 | 98 | 98 | 98 | 98 |
| `earn_yield` | 99 | 99 | 100 | 100 | 99 | 100 | 100 | 100 | 100 | 100 |
| `ps_hist_pct` | 22 | 44 | 44 | 47 | 50 | 54 | 52 | 56 | 64 | 64 |
| `eq_issue_mcap` | 61 | 63 | 65 | 66 | 67 | 68 | 70 | 71 | 72 | 73 |
| `k8_agreement_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_agreement_termination_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_bankruptcy_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_cyber_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_acquisition_completed_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_debt_obligation_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_obligation_accelerated_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_exit_costs_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_impairment_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_listing_deficiency_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_unregistered_equity_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_auditor_change_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_non_reliance_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_control_change_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_officer_change_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_reg_fd_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_other_event_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_negative_severe_90d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_negative_severe_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_negative_moderate_90d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_negative_moderate_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_dilutive_90d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_dilutive_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_positive_leaning_90d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_positive_leaning_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_neutral_90d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_neutral_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_days_since_bankruptcy` | 2 | 2 | 2 | 2 | 3 | 2 | 3 | 3 | 3 | 3 |
| `k8_days_since_obligation_accelerated` | 12 | 12 | 13 | 13 | 12 | 12 | 12 | 12 | 12 | 13 |
| `k8_days_since_listing_deficiency` | 32 | 32 | 32 | 33 | 33 | 33 | 32 | 35 | 37 | 36 |
| `k8_days_since_auditor_change` | 32 | 34 | 35 | 38 | 37 | 37 | 39 | 41 | 42 | 43 |
| `k8_days_since_non_reliance` | 25 | 26 | 25 | 24 | 24 | 23 | 23 | 23 | 23 | 25 |
| `k8_days_since_unregistered_equity` | 46 | 48 | 49 | 50 | 51 | 52 | 54 | 55 | 59 | 61 |
| `k8_days_since_agreement` | 98 | 98 | 98 | 98 | 98 | 98 | 98 | 98 | 98 | 98 |
| `k8_agreement_abnormal` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_any_3y` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_total_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `q_rev` | 98 | 97 | 97 | 97 | 96 | 97 | 99 | 98 | 98 | 98 |
| `q_rev_yoy` | 97 | 96 | 96 | 95 | 94 | 95 | 97 | 96 | 96 | 95 |
| `q_rev_yoy_prev` | 94 | 94 | 94 | 93 | 93 | 94 | 93 | 95 | 94 | 92 |
| `q_rev_accel_pp` | 93 | 93 | 94 | 93 | 93 | 93 | 93 | 94 | 94 | 91 |
| `q_gm` | 60 | 58 | 58 | 57 | 56 | 59 | 57 | 56 | 54 | 55 |
| `q_om` | 85 | 84 | 83 | 83 | 83 | 83 | 83 | 80 | 79 | 81 |
| `q_nm` | 97 | 96 | 95 | 95 | 94 | 95 | 97 | 96 | 96 | 96 |
| `q_gm_chg_pp_yoy` | 59 | 58 | 57 | 56 | 55 | 56 | 54 | 55 | 53 | 54 |
| `q_om_chg_pp_yoy` | 84 | 83 | 83 | 82 | 82 | 82 | 82 | 79 | 79 | 79 |
| `ttm_rev` | 98 | 98 | 97 | 97 | 97 | 97 | 99 | 98 | 98 | 98 |
| `ttm_cfo` | 99 | 99 | 99 | 99 | 99 | 99 | 100 | 99 | 100 | 99 |
| `ttm_capex` | 88 | 88 | 88 | 88 | 88 | 87 | 86 | 85 | 83 | 84 |
| `ttm_fcf` | 88 | 88 | 88 | 87 | 88 | 86 | 86 | 85 | 83 | 83 |
| `ttm_fcf_margin` | 86 | 85 | 85 | 84 | 84 | 84 | 84 | 83 | 81 | 81 |
| `ttm_sbc` | 89 | 89 | 89 | 89 | 89 | 89 | 89 | 89 | 89 | 89 |
| `ttm_sbc_rev` | 87 | 86 | 86 | 86 | 85 | 85 | 87 | 86 | 86 | 86 |
| `q_cash` | 96 | 96 | 96 | 96 | 95 | 96 | 97 | 98 | 98 | 98 |
| `q_debt_lt` | 51 | 51 | 52 | 54 | 54 | 56 | 55 | 56 | 56 | 54 |
| `q_debt_lt_chg_yoy` | 42 | 45 | 46 | 48 | 49 | 50 | 51 | 50 | 49 | 46 |
| `q_current_ratio` | 88 | 87 | 86 | 86 | 85 | 86 | 84 | 82 | 82 | 84 |
| `q_cash_runway_y` | 24 | 24 | 28 | 26 | 24 | 24 | 25 | 27 | 26 | 30 |
| `gp_assets` | 58 | 58 | 57 | 56 | 56 | 56 | 54 | 54 | 52 | 51 |
| `accruals` | 97 | 98 | 96 | 97 | 97 | 97 | 97 | 97 | 97 | 95 |
| `roic_proxy` | 21 | 23 | 23 | 24 | 25 | 25 | 24 | 23 | 22 | 21 |
| `roe` | 90 | 91 | 89 | 88 | 87 | 87 | 88 | 89 | 89 | 87 |
| `op_margin` | 86 | 86 | 85 | 85 | 85 | 86 | 84 | 81 | 81 | 82 |
| `margin_stab_5y` | 2 | 12 | 30 | 64 | 63 | 64 | 60 | 58 | 59 | 57 |
| `incremental_margin` | 43 | 43 | 45 | 38 | 35 | 44 | 48 | 36 | 28 | 51 |
| `capex_to_dep` | 85 | 84 | 85 | 84 | 85 | 84 | 83 | 81 | 79 | 79 |
| `fcf_minus_sbc_margin` | 79 | 79 | 78 | 79 | 78 | 78 | 77 | 76 | 75 | 75 |
| `dso_chg` | 63 | 63 | 62 | 62 | 62 | 62 | 56 | 59 | 59 | 57 |
| `dio_chg` | 50 | 50 | 48 | 47 | 47 | 48 | 41 | 41 | 41 | 38 |
| `deferred_rev_g` | 31 | 33 | 33 | 34 | 33 | 33 | 24 | 29 | 29 | 28 |
| `rpo_to_rev` | 0 | 0 | 0 | 0 | 0 | 0 | 20 | 17 | 19 | 19 |
| `rev_per_share_g` | 90 | 92 | 90 | 90 | 90 | 91 | 82 | 90 | 91 | 87 |
| `gp_per_share_g` | 54 | 55 | 53 | 52 | 52 | 52 | 47 | 49 | 49 | 46 |
| `rule_of_40` | 84 | 85 | 83 | 83 | 83 | 83 | 75 | 80 | 79 | 75 |
| `organic_g_proxy` | 28 | 29 | 31 | 33 | 32 | 32 | 29 | 31 | 27 | 25 |
| `rev_cagr5` | 1 | 3 | 15 | 35 | 71 | 73 | 68 | 68 | 68 | 65 |
| `fcf_positive` | 88 | 88 | 88 | 88 | 88 | 87 | 86 | 85 | 83 | 84 |
| `runway_burn_y` | 24 | 24 | 27 | 26 | 24 | 24 | 25 | 26 | 26 | 30 |
| `log_public_float` | 98 | 98 | 96 | 97 | 97 | 97 | 97 | 97 | 97 | 94 |
| `n_quarters_hist` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `ev_ebit` | 13 | 13 | 13 | 14 | 15 | 16 | 16 | 17 | 16 | 18 |
| `fcf_yield_3y` | 19 | 39 | 39 | 40 | 45 | 48 | 50 | 51 | 54 | 54 |
| `sh_return_yield` | 12 | 14 | 15 | 17 | 18 | 18 | 19 | 21 | 21 | 20 |
| `ps_own_hist20` | 22 | 44 | 44 | 46 | 50 | 54 | 53 | 56 | 64 | 64 |
| `idio_vol36` | 42 | 45 | 46 | 47 | 52 | 56 | 59 | 62 | 67 | 67 |
| `beta36` | 42 | 45 | 46 | 47 | 52 | 56 | 59 | 62 | 67 | 67 |
| `downside_beta36` | 42 | 45 | 45 | 47 | 52 | 54 | 0 | 0 | 67 | 67 |
| `mdd36` | 42 | 45 | 46 | 47 | 52 | 56 | 59 | 62 | 67 | 67 |
| `mom_12_1` | 43 | 47 | 48 | 50 | 54 | 58 | 60 | 64 | 69 | 71 |
| `mom_6_12` | 43 | 47 | 48 | 50 | 54 | 58 | 60 | 64 | 69 | 71 |
| `mom_3_6` | 43 | 47 | 48 | 50 | 54 | 58 | 60 | 64 | 69 | 71 |
| `amihud12` | 44 | 47 | 49 | 51 | 54 | 59 | 62 | 65 | 69 | 73 |
| `ev_ebit_sector_pct` | 13 | 13 | 13 | 14 | 15 | 16 | 16 | 17 | 16 | 18 |
| `fcf_yield_sector_pct` | 19 | 39 | 39 | 40 | 45 | 48 | 50 | 51 | 54 | 54 |
| `growth_x_profitable` | 95 | 95 | 94 | 94 | 94 | 95 | 86 | 92 | 94 | 89 |
| `ev_sales_growth_adj` | 93 | 94 | 92 | 93 | 93 | 93 | 85 | 91 | 91 | 86 |
| `burn_x_low_runway` | 87 | 87 | 87 | 87 | 86 | 85 | 85 | 85 | 83 | 83 |
| `accruals_x_growth` | 94 | 95 | 93 | 94 | 93 | 94 | 86 | 92 | 93 | 89 |
| `nt_10k_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `nt_any_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `f4_buyers_12m` | 99 | 99 | 100 | 100 | 99 | 100 | 100 | 99 | 100 | 99 |
| `f4_sellers_12m` | 99 | 99 | 100 | 100 | 99 | 100 | 100 | 99 | 100 | 99 |
| `f4_buy_n_12m` | 99 | 99 | 100 | 100 | 99 | 100 | 100 | 99 | 100 | 99 |
| `f4_sell_n_12m` | 99 | 99 | 100 | 100 | 99 | 100 | 100 | 99 | 100 | 99 |
| `f4_net_n_12m` | 99 | 99 | 100 | 100 | 99 | 100 | 100 | 99 | 100 | 99 |
| `f4_net_value_pf_12m` | 97 | 97 | 96 | 96 | 97 | 96 | 96 | 96 | 96 | 94 |
| `f4_any_buy_6m` | 99 | 99 | 100 | 100 | 99 | 100 | 100 | 99 | 100 | 99 |
| `f4_filings_12m` | 99 | 99 | 100 | 100 | 99 | 100 | 100 | 99 | 100 | 99 |
| `macro_rate10` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `macro_rate3m` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `macro_term_spread` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `macro_unrate` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `macro_unrate_chg12` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |

### 4.3 Pagal dydį (%)

| Požymis | PF Q1 | PF Q2 | PF Q3 | PF Q4 | PF Q5 | PF nėra | Mišrus Q1 | Mišrus Q2 | Mišrus Q3 | Mišrus Q4 | Mišrus Q5 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `rev_g` | 91 | 93 | 96 | 97 | 98 | 39 | 90 | 91 | 94 | 94 | 97 |
| `g0` | 94 | 97 | 98 | 99 | 99 | 94 | 94 | 96 | 98 | 99 | 99 |
| `g1` | 94 | 95 | 98 | 98 | 99 | 77 | 93 | 95 | 97 | 97 | 99 |
| `accel` | 92 | 95 | 97 | 98 | 99 | 75 | 92 | 94 | 96 | 97 | 98 |
| `rev_cagr2` | 76 | 77 | 84 | 91 | 95 | 23 | 75 | 75 | 82 | 87 | 93 |
| `rev_cagr3` | 63 | 62 | 70 | 78 | 88 | 17 | 61 | 61 | 68 | 75 | 86 |
| `gp_g` | 55 | 53 | 55 | 54 | 51 | 23 | 53 | 52 | 54 | 52 | 50 |
| `ebitda_g` | 44 | 55 | 68 | 74 | 75 | 23 | 43 | 54 | 66 | 72 | 74 |
| `ni_g` | 31 | 42 | 58 | 72 | 84 | 21 | 29 | 42 | 56 | 70 | 83 |
| `fcf_margin_chg` | 90 | 92 | 95 | 96 | 97 | 37 | 88 | 90 | 93 | 93 | 96 |
| `rev_consistency` | 91 | 93 | 96 | 97 | 98 | 38 | 90 | 91 | 94 | 95 | 97 |
| `asset_g` | 98 | 99 | 99 | 99 | 100 | 45 | 97 | 97 | 97 | 97 | 98 |
| `rnd_g` | 43 | 37 | 34 | 28 | 27 | 15 | 43 | 36 | 33 | 28 | 27 |
| `gm_up` | 67 | 65 | 67 | 66 | 69 | 49 | 66 | 64 | 67 | 65 | 68 |
| `gm` | 60 | 56 | 57 | 55 | 52 | 59 | 59 | 57 | 58 | 55 | 53 |
| `gm_stab` | 67 | 65 | 67 | 66 | 69 | 49 | 66 | 64 | 67 | 65 | 68 |
| `opmargin_chg` | 81 | 81 | 82 | 81 | 78 | 32 | 79 | 79 | 80 | 79 | 77 |
| `ebitda_margin_chg` | 81 | 81 | 82 | 81 | 78 | 32 | 79 | 79 | 80 | 79 | 77 |
| `roa` | 99 | 100 | 100 | 99 | 100 | 99 | 99 | 100 | 99 | 99 | 100 |
| `roic` | 75 | 75 | 78 | 79 | 76 | 69 | 74 | 75 | 78 | 79 | 76 |
| `asset_turn` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `cfo_pos_share` | 100 | 100 | 100 | 100 | 100 | 65 | 99 | 99 | 98 | 99 | 99 |
| `fcf_margin` | 96 | 98 | 99 | 99 | 99 | 97 | 96 | 98 | 99 | 99 | 99 |
| `fcf_conv` | 45 | 56 | 67 | 74 | 75 | 48 | 43 | 56 | 67 | 73 | 75 |
| `cash_conv` | 41 | 53 | 67 | 79 | 88 | 49 | 39 | 52 | 66 | 79 | 88 |
| `op_consistency` | 91 | 89 | 88 | 87 | 83 | 73 | 90 | 89 | 88 | 86 | 83 |
| `rnd_int` | 43 | 38 | 35 | 29 | 28 | 46 | 43 | 37 | 35 | 30 | 28 |
| `cash_runway_y` | 96 | 97 | 98 | 98 | 97 | 96 | 96 | 97 | 98 | 98 | 97 |
| `current_ratio` | 90 | 86 | 83 | 82 | 85 | 89 | 89 | 87 | 83 | 82 | 85 |
| `quick_ratio` | 90 | 86 | 83 | 82 | 85 | 89 | 89 | 87 | 83 | 82 | 85 |
| `current_ratio_chg` | 88 | 85 | 83 | 81 | 85 | 38 | 86 | 84 | 81 | 80 | 84 |
| `netdebt_ebitda` | 45 | 56 | 67 | 74 | 75 | 48 | 43 | 56 | 67 | 73 | 75 |
| `debt_equity` | 49 | 53 | 60 | 69 | 79 | 55 | 48 | 53 | 61 | 69 | 78 |
| `neg_equity` | 98 | 97 | 97 | 97 | 99 | 99 | 98 | 97 | 97 | 98 | 99 |
| `liab_assets` | 83 | 81 | 78 | 74 | 67 | 86 | 84 | 82 | 78 | 74 | 68 |
| `int_cov` | 48 | 51 | 55 | 58 | 57 | 50 | 48 | 52 | 54 | 57 | 57 |
| `debt_g` | 40 | 46 | 54 | 63 | 70 | 22 | 39 | 46 | 53 | 61 | 69 |
| `burn_to_cash` | 100 | 100 | 100 | 100 | 100 | 99 | 100 | 100 | 100 | 100 | 100 |
| `debt_due12_to_cash` | 25 | 29 | 38 | 50 | 57 | 21 | 25 | 28 | 37 | 49 | 56 |
| `no_debt` | 56 | 60 | 66 | 74 | 83 | 63 | 56 | 61 | 67 | 74 | 82 |
| `lease_to_assets` | 26 | 27 | 29 | 30 | 30 | 19 | 26 | 26 | 29 | 29 | 30 |
| `dilution` | 94 | 92 | 94 | 96 | 97 | 39 | 92 | 91 | 91 | 94 | 96 |
| `sbc_rev` | 84 | 90 | 90 | 90 | 84 | 84 | 84 | 89 | 91 | 89 | 84 |
| `eq_issue_assets` | 78 | 70 | 65 | 65 | 60 | 72 | 78 | 70 | 67 | 64 | 60 |
| `acq_int` | 61 | 70 | 80 | 84 | 87 | 67 | 60 | 70 | 80 | 84 | 87 |
| `conc_rev_top1` | 28 | 28 | 27 | 24 | 22 | 23 | 29 | 28 | 27 | 24 | 22 |
| `conc_rev_n10` | 28 | 28 | 27 | 25 | 22 | 23 | 29 | 28 | 27 | 24 | 22 |
| `conc_rev_named_sum` | 28 | 28 | 27 | 25 | 22 | 23 | 29 | 28 | 27 | 24 | 22 |
| `conc_rev_unnamed` | 12 | 10 | 10 | 8 | 5 | 8 | 12 | 10 | 10 | 8 | 6 |
| `conc_ar_top1` | 22 | 19 | 17 | 12 | 8 | 19 | 23 | 18 | 17 | 12 | 9 |
| `conc_disclosed` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `conc_no_disclosure` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `log_mcap` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `liq` | 50 | 46 | 54 | 61 | 76 | 99 | 43 | 48 | 56 | 67 | 80 |
| `ret12` | 50 | 46 | 54 | 61 | 76 | 46 | 41 | 46 | 54 | 65 | 79 |
| `mom3` | 50 | 46 | 54 | 61 | 76 | 90 | 43 | 47 | 56 | 67 | 80 |
| `mom6` | 50 | 46 | 54 | 61 | 76 | 73 | 43 | 47 | 55 | 66 | 80 |
| `rs12` | 50 | 46 | 54 | 61 | 76 | 46 | 41 | 46 | 54 | 65 | 79 |
| `rs_sector12` | 49 | 45 | 52 | 60 | 75 | 45 | 41 | 45 | 52 | 63 | 78 |
| `vol12` | 50 | 46 | 54 | 61 | 76 | 73 | 42 | 47 | 55 | 66 | 80 |
| `mdd12` | 50 | 46 | 54 | 61 | 76 | 81 | 43 | 47 | 55 | 66 | 80 |
| `dist_low` | 50 | 46 | 54 | 61 | 76 | 100 | 43 | 48 | 57 | 67 | 80 |
| `ps` | 97 | 98 | 99 | 99 | 100 | 98 | 97 | 98 | 99 | 99 | 99 |
| `ev_sales` | 93 | 96 | 98 | 99 | 99 | 97 | 92 | 96 | 98 | 99 | 99 |
| `ebitda_ev` | 86 | 86 | 85 | 84 | 80 | 86 | 85 | 87 | 85 | 84 | 80 |
| `fcf_yield` | 100 | 100 | 100 | 100 | 100 | 99 | 100 | 100 | 100 | 100 | 100 |
| `bm` | 98 | 97 | 97 | 97 | 99 | 99 | 98 | 97 | 97 | 98 | 99 |
| `earn_yield` | 100 | 100 | 100 | 100 | 100 | 99 | 100 | 100 | 100 | 100 | 100 |
| `ps_hist_pct` | 41 | 38 | 47 | 57 | 74 | 20 | 34 | 37 | 46 | 59 | 76 |
| `eq_issue_mcap` | 78 | 70 | 65 | 65 | 60 | 72 | 78 | 70 | 67 | 64 | 60 |
| `k8_agreement_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_agreement_termination_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_bankruptcy_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_cyber_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_acquisition_completed_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_debt_obligation_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_obligation_accelerated_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_exit_costs_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_impairment_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_listing_deficiency_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_unregistered_equity_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_auditor_change_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_non_reliance_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_control_change_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_officer_change_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_reg_fd_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_other_event_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_negative_severe_90d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_negative_severe_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_negative_moderate_90d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_negative_moderate_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_dilutive_90d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_dilutive_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_positive_leaning_90d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_positive_leaning_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_neutral_90d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_neutral_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_days_since_bankruptcy` | 4 | 3 | 2 | 2 | 2 | 1 | 4 | 3 | 2 | 2 | 2 |
| `k8_days_since_obligation_accelerated` | 13 | 12 | 12 | 14 | 14 | 4 | 12 | 12 | 11 | 13 | 14 |
| `k8_days_since_listing_deficiency` | 55 | 38 | 32 | 24 | 23 | 13 | 53 | 38 | 31 | 24 | 23 |
| `k8_days_since_auditor_change` | 63 | 46 | 36 | 27 | 22 | 19 | 60 | 45 | 35 | 28 | 22 |
| `k8_days_since_non_reliance` | 31 | 26 | 24 | 24 | 19 | 8 | 30 | 25 | 24 | 23 | 19 |
| `k8_days_since_unregistered_equity` | 66 | 57 | 52 | 51 | 41 | 32 | 65 | 57 | 52 | 49 | 41 |
| `k8_days_since_agreement` | 98 | 98 | 99 | 99 | 99 | 77 | 98 | 97 | 97 | 98 | 99 |
| `k8_agreement_abnormal` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_any_3y` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_total_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `q_rev` | 96 | 97 | 98 | 99 | 99 | 97 | 96 | 97 | 98 | 99 | 99 |
| `q_rev_yoy` | 92 | 95 | 96 | 98 | 98 | 93 | 92 | 94 | 96 | 98 | 98 |
| `q_rev_yoy_prev` | 90 | 92 | 95 | 97 | 97 | 74 | 90 | 92 | 94 | 96 | 97 |
| `q_rev_accel_pp` | 89 | 92 | 95 | 96 | 97 | 73 | 89 | 91 | 94 | 95 | 97 |
| `q_gm` | 60 | 56 | 58 | 57 | 54 | 59 | 59 | 57 | 58 | 57 | 54 |
| `q_om` | 83 | 84 | 83 | 83 | 79 | 82 | 82 | 84 | 84 | 83 | 79 |
| `q_nm` | 92 | 95 | 96 | 98 | 98 | 94 | 92 | 95 | 96 | 98 | 98 |
| `q_gm_chg_pp_yoy` | 58 | 55 | 56 | 55 | 52 | 57 | 57 | 56 | 57 | 55 | 53 |
| `q_om_chg_pp_yoy` | 81 | 83 | 83 | 82 | 79 | 80 | 80 | 83 | 83 | 82 | 79 |
| `ttm_rev` | 96 | 97 | 98 | 99 | 99 | 97 | 96 | 97 | 98 | 99 | 99 |
| `ttm_cfo` | 99 | 99 | 100 | 99 | 100 | 99 | 99 | 100 | 99 | 99 | 100 |
| `ttm_capex` | 85 | 88 | 87 | 84 | 87 | 88 | 85 | 88 | 87 | 85 | 87 |
| `ttm_fcf` | 85 | 87 | 87 | 84 | 87 | 88 | 84 | 88 | 86 | 85 | 87 |
| `ttm_fcf_margin` | 81 | 84 | 85 | 83 | 86 | 85 | 80 | 84 | 84 | 83 | 86 |
| `ttm_sbc` | 87 | 92 | 91 | 90 | 85 | 86 | 87 | 91 | 91 | 90 | 85 |
| `ttm_sbc_rev` | 81 | 88 | 89 | 89 | 84 | 83 | 82 | 87 | 89 | 88 | 84 |
| `q_cash` | 94 | 97 | 97 | 98 | 97 | 96 | 95 | 96 | 98 | 97 | 97 |
| `q_debt_lt` | 43 | 48 | 53 | 60 | 65 | 52 | 43 | 49 | 53 | 60 | 65 |
| `q_debt_lt_chg_yoy` | 35 | 41 | 48 | 56 | 62 | 20 | 35 | 41 | 47 | 54 | 61 |
| `q_current_ratio` | 89 | 86 | 83 | 81 | 85 | 88 | 88 | 86 | 83 | 82 | 85 |
| `q_cash_runway_y` | 44 | 35 | 23 | 15 | 10 | 41 | 45 | 36 | 23 | 15 | 10 |
| `gp_assets` | 60 | 56 | 57 | 55 | 52 | 27 | 58 | 55 | 56 | 54 | 52 |
| `accruals` | 98 | 98 | 99 | 99 | 99 | 44 | 96 | 97 | 96 | 97 | 98 |
| `roic_proxy` | 17 | 20 | 23 | 27 | 31 | 9 | 17 | 20 | 22 | 27 | 30 |
| `roe` | 85 | 88 | 90 | 92 | 94 | 49 | 84 | 86 | 89 | 91 | 93 |
| `op_margin` | 86 | 86 | 85 | 83 | 79 | 84 | 86 | 86 | 85 | 83 | 80 |
| `margin_stab_5y` | 43 | 42 | 48 | 53 | 59 | 11 | 42 | 42 | 46 | 51 | 58 |
| `incremental_margin` | 39 | 41 | 44 | 45 | 40 | 18 | 37 | 40 | 43 | 44 | 42 |
| `capex_to_dep` | 82 | 84 | 83 | 81 | 83 | 84 | 82 | 84 | 83 | 82 | 83 |
| `fcf_minus_sbc_margin` | 74 | 81 | 80 | 77 | 75 | 77 | 74 | 80 | 80 | 78 | 76 |
| `dso_chg` | 64 | 64 | 62 | 58 | 58 | 24 | 64 | 63 | 61 | 57 | 58 |
| `dio_chg` | 47 | 44 | 46 | 45 | 48 | 21 | 45 | 43 | 46 | 44 | 47 |
| `deferred_rev_g` | 32 | 32 | 32 | 31 | 29 | 14 | 31 | 32 | 30 | 30 | 29 |
| `rpo_to_rev` | 5 | 7 | 8 | 9 | 11 | 10 | 5 | 7 | 9 | 9 | 11 |
| `rev_per_share_g` | 87 | 87 | 91 | 93 | 96 | 35 | 85 | 86 | 89 | 91 | 95 |
| `gp_per_share_g` | 53 | 51 | 53 | 52 | 50 | 20 | 51 | 50 | 52 | 51 | 50 |
| `rule_of_40` | 78 | 82 | 84 | 82 | 85 | 34 | 77 | 80 | 81 | 80 | 85 |
| `organic_g_proxy` | 10 | 20 | 32 | 42 | 47 | 10 | 10 | 19 | 32 | 41 | 46 |
| `rev_cagr5` | 40 | 39 | 47 | 53 | 67 | 13 | 38 | 39 | 45 | 51 | 65 |
| `fcf_positive` | 85 | 88 | 87 | 84 | 87 | 88 | 85 | 88 | 87 | 85 | 87 |
| `runway_burn_y` | 44 | 35 | 23 | 14 | 10 | 41 | 45 | 36 | 23 | 15 | 10 |
| `log_public_float` | 100 | 100 | 100 | 100 | 100 | 0 | 97 | 96 | 96 | 96 | 98 |
| `n_quarters_hist` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `ev_ebit` | 7 | 9 | 13 | 19 | 27 | 19 | 5 | 9 | 13 | 21 | 28 |
| `fcf_yield_3y` | 36 | 35 | 42 | 49 | 65 | 19 | 30 | 34 | 41 | 51 | 66 |
| `sh_return_yield` | 4 | 6 | 14 | 23 | 42 | 10 | 3 | 7 | 12 | 23 | 42 |
| `ps_own_hist20` | 41 | 38 | 47 | 57 | 74 | 20 | 34 | 37 | 46 | 59 | 76 |
| `idio_vol36` | 48 | 43 | 52 | 60 | 76 | 27 | 40 | 43 | 51 | 62 | 78 |
| `beta36` | 48 | 43 | 52 | 60 | 76 | 27 | 40 | 43 | 51 | 62 | 78 |
| `downside_beta36` | 37 | 32 | 40 | 46 | 59 | 21 | 30 | 32 | 39 | 48 | 61 |
| `mdd36` | 48 | 43 | 52 | 60 | 76 | 27 | 40 | 43 | 51 | 62 | 78 |
| `mom_12_1` | 49 | 46 | 54 | 61 | 76 | 46 | 41 | 46 | 54 | 65 | 79 |
| `mom_6_12` | 49 | 46 | 54 | 61 | 76 | 46 | 41 | 46 | 54 | 65 | 79 |
| `mom_3_6` | 49 | 46 | 54 | 61 | 76 | 46 | 41 | 46 | 54 | 65 | 79 |
| `amihud12` | 49 | 46 | 54 | 61 | 76 | 72 | 42 | 47 | 55 | 66 | 80 |
| `ev_ebit_sector_pct` | 7 | 9 | 13 | 19 | 27 | 19 | 5 | 9 | 13 | 21 | 28 |
| `fcf_yield_sector_pct` | 36 | 35 | 42 | 49 | 65 | 19 | 30 | 34 | 41 | 51 | 66 |
| `growth_x_profitable` | 90 | 92 | 96 | 96 | 98 | 38 | 89 | 90 | 93 | 94 | 97 |
| `ev_sales_growth_adj` | 86 | 90 | 95 | 96 | 97 | 38 | 84 | 89 | 93 | 93 | 96 |
| `burn_x_low_runway` | 83 | 86 | 87 | 84 | 87 | 86 | 82 | 87 | 86 | 85 | 87 |
| `accruals_x_growth` | 90 | 92 | 95 | 96 | 97 | 37 | 89 | 90 | 93 | 93 | 96 |
| `nt_10k_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `nt_any_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `f4_buyers_12m` | 99 | 100 | 100 | 100 | 99 | 99 | 99 | 100 | 100 | 100 | 99 |
| `f4_sellers_12m` | 99 | 100 | 100 | 100 | 99 | 99 | 99 | 100 | 100 | 100 | 99 |
| `f4_buy_n_12m` | 99 | 100 | 100 | 100 | 99 | 99 | 99 | 100 | 100 | 100 | 99 |
| `f4_sell_n_12m` | 99 | 100 | 100 | 100 | 99 | 99 | 99 | 100 | 100 | 100 | 99 |
| `f4_net_n_12m` | 99 | 100 | 100 | 100 | 99 | 99 | 99 | 100 | 100 | 100 | 99 |
| `f4_net_value_pf_12m` | 99 | 100 | 100 | 100 | 99 | 0 | 96 | 96 | 96 | 96 | 97 |
| `f4_any_buy_6m` | 99 | 100 | 100 | 100 | 99 | 99 | 99 | 100 | 100 | 100 | 99 |
| `f4_filings_12m` | 99 | 100 | 100 | 100 | 99 | 99 | 99 | 100 | 100 | 100 | 99 |
| `macro_rate10` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `macro_rate3m` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `macro_term_spread` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `macro_unrate` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `macro_unrate_chg12` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |

### 4.4 Pagal sektorių (%; istorinis SIC)

| Požymis | Gamyba (n=11491) | Paslaugos (n=4290) | Finansai ir nekilnojamas turtas (n=3979) | Transportas, ryšiai, komunalinės (n=2042) | Mažmeninė prekyba (n=1718) | Kasyba ir energetika (n=1244) | Didmeninė prekyba (n=807) | Statyba (n=337) | Žemės ūkis (n=95) | SPAC / tuščios bendrovės (n=68) | Nežinoma (n=2) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `rev_g` | 94 | 93 | 91 | 95 | 96 | 91 | 97 | 96 | 95 | 16 | 100 |
| `g0` | 96 | 99 | 97 | 98 | 99 | 96 | 99 | 99 | 96 | 69 | 100 |
| `g1` | 95 | 98 | 96 | 98 | 98 | 95 | 98 | 99 | 99 | 31 | 100 |
| `accel` | 95 | 97 | 95 | 98 | 98 | 94 | 98 | 98 | 96 | 31 | 100 |
| `rev_cagr2` | 83 | 80 | 79 | 86 | 89 | 78 | 90 | 87 | 83 | 10 | 50 |
| `rev_cagr3` | 72 | 66 | 66 | 73 | 77 | 65 | 79 | 74 | 67 | 7 | 50 |
| `gp_g` | 69 | 55 | 10 | 24 | 71 | 23 | 81 | 55 | 89 | 13 | 0 |
| `ebitda_g` | 61 | 66 | 37 | 84 | 80 | 62 | 83 | 62 | 76 | 7 | 0 |
| `ni_g` | 50 | 50 | 73 | 65 | 71 | 33 | 63 | 74 | 53 | 3 | 0 |
| `fcf_margin_chg` | 92 | 92 | 90 | 94 | 95 | 90 | 96 | 95 | 95 | 16 | 100 |
| `rev_consistency` | 93 | 93 | 91 | 95 | 97 | 92 | 97 | 96 | 91 | 13 | 100 |
| `asset_g` | 97 | 96 | 98 | 98 | 98 | 98 | 99 | 99 | 96 | 90 | 100 |
| `rnd_g` | 59 | 38 | 2 | 6 | 1 | 5 | 8 | 1 | 17 | 7 | 0 |
| `gm_up` | 84 | 70 | 16 | 41 | 86 | 38 | 92 | 81 | 98 | 19 | 0 |
| `gm` | 73 | 60 | 12 | 28 | 74 | 28 | 83 | 58 | 96 | 51 | 0 |
| `gm_stab` | 84 | 70 | 16 | 41 | 86 | 38 | 92 | 81 | 98 | 19 | 0 |
| `opmargin_chg` | 86 | 87 | 39 | 91 | 88 | 78 | 91 | 65 | 92 | 15 | 0 |
| `ebitda_margin_chg` | 86 | 87 | 39 | 91 | 88 | 78 | 91 | 65 | 92 | 15 | 0 |
| `roa` | 100 | 100 | 99 | 99 | 100 | 100 | 99 | 100 | 100 | 100 | 0 |
| `roic` | 81 | 82 | 40 | 91 | 88 | 84 | 89 | 69 | 94 | 71 | 0 |
| `asset_turn` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `cfo_pos_share` | 99 | 98 | 99 | 99 | 98 | 100 | 99 | 99 | 98 | 81 | 100 |
| `fcf_margin` | 98 | 99 | 98 | 99 | 99 | 98 | 99 | 100 | 100 | 76 | 100 |
| `fcf_conv` | 62 | 68 | 38 | 85 | 82 | 60 | 85 | 64 | 77 | 24 | 0 |
| `cash_conv` | 59 | 59 | 82 | 74 | 78 | 46 | 74 | 82 | 64 | 19 | 0 |
| `op_consistency` | 94 | 95 | 50 | 96 | 92 | 88 | 98 | 78 | 95 | 85 | 0 |
| `rnd_int` | 60 | 41 | 2 | 6 | 1 | 5 | 9 | 1 | 21 | 35 | 0 |
| `cash_runway_y` | 98 | 99 | 92 | 98 | 96 | 99 | 96 | 100 | 93 | 96 | 100 |
| `current_ratio` | 99 | 96 | 16 | 99 | 99 | 100 | 99 | 63 | 98 | 96 | 0 |
| `quick_ratio` | 99 | 96 | 16 | 99 | 99 | 100 | 99 | 63 | 98 | 96 | 0 |
| `current_ratio_chg` | 96 | 92 | 15 | 97 | 97 | 98 | 96 | 62 | 94 | 65 | 0 |
| `netdebt_ebitda` | 62 | 68 | 38 | 85 | 81 | 60 | 85 | 64 | 77 | 24 | 0 |
| `debt_equity` | 61 | 55 | 60 | 70 | 61 | 68 | 73 | 69 | 86 | 47 | 0 |
| `neg_equity` | 100 | 100 | 98 | 88 | 98 | 90 | 94 | 100 | 92 | 100 | 50 |
| `liab_assets` | 73 | 84 | 97 | 57 | 67 | 66 | 75 | 80 | 78 | 100 | 100 |
| `int_cov` | 55 | 57 | 33 | 69 | 54 | 62 | 69 | 50 | 76 | 37 | 0 |
| `debt_g` | 51 | 46 | 52 | 70 | 56 | 73 | 65 | 60 | 74 | 12 | 0 |
| `burn_to_cash` | 100 | 100 | 100 | 100 | 99 | 100 | 100 | 100 | 100 | 100 | 100 |
| `debt_due12_to_cash` | 37 | 33 | 38 | 56 | 43 | 36 | 46 | 56 | 57 | 21 | 0 |
| `no_debt` | 66 | 62 | 62 | 84 | 70 | 85 | 80 | 69 | 95 | 62 | 0 |
| `lease_to_assets` | 28 | 30 | 31 | 25 | 25 | 25 | 27 | 28 | 23 | 15 | 0 |
| `dilution` | 95 | 90 | 93 | 88 | 94 | 91 | 94 | 95 | 92 | 60 | 100 |
| `sbc_rev` | 90 | 96 | 77 | 77 | 91 | 83 | 91 | 88 | 84 | 56 | 0 |
| `eq_issue_assets` | 68 | 65 | 76 | 69 | 49 | 81 | 53 | 63 | 61 | 93 | 100 |
| `acq_int` | 76 | 90 | 64 | 75 | 71 | 66 | 90 | 89 | 74 | 47 | 0 |
| `conc_rev_top1` | 34 | 24 | 9 | 30 | 8 | 39 | 20 | 26 | 26 | 22 | 0 |
| `conc_rev_n10` | 34 | 25 | 9 | 30 | 8 | 39 | 20 | 26 | 26 | 22 | 0 |
| `conc_rev_named_sum` | 34 | 25 | 9 | 30 | 8 | 39 | 20 | 26 | 26 | 22 | 0 |
| `conc_rev_unnamed` | 11 | 11 | 5 | 7 | 2 | 12 | 10 | 10 | 13 | 6 | 0 |
| `conc_ar_top1` | 22 | 21 | 3 | 10 | 4 | 13 | 11 | 11 | 16 | 18 | 0 |
| `conc_disclosed` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `conc_no_disclosure` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `log_mcap` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `liq` | 63 | 52 | 64 | 53 | 57 | 41 | 61 | 66 | 54 | 38 | 100 |
| `ret12` | 61 | 49 | 63 | 53 | 54 | 40 | 60 | 65 | 48 | 31 | 100 |
| `mom3` | 63 | 51 | 64 | 53 | 56 | 41 | 61 | 66 | 54 | 38 | 100 |
| `mom6` | 62 | 50 | 64 | 53 | 55 | 41 | 60 | 66 | 54 | 37 | 100 |
| `rs12` | 61 | 49 | 63 | 53 | 54 | 40 | 60 | 65 | 48 | 31 | 100 |
| `rs_sector12` | 61 | 49 | 58 | 48 | 54 | 40 | 60 | 65 | 48 | 31 | 0 |
| `vol12` | 62 | 50 | 64 | 53 | 55 | 41 | 60 | 66 | 54 | 37 | 100 |
| `mdd12` | 62 | 51 | 64 | 53 | 55 | 41 | 60 | 66 | 54 | 37 | 100 |
| `dist_low` | 63 | 52 | 64 | 53 | 57 | 41 | 61 | 66 | 54 | 38 | 100 |
| `ps` | 98 | 100 | 98 | 99 | 100 | 98 | 100 | 100 | 100 | 76 | 100 |
| `ev_sales` | 96 | 99 | 95 | 99 | 99 | 97 | 99 | 99 | 99 | 74 | 100 |
| `ebitda_ev` | 92 | 93 | 42 | 95 | 92 | 86 | 94 | 70 | 94 | 87 | 0 |
| `fcf_yield` | 100 | 100 | 100 | 100 | 99 | 100 | 100 | 100 | 100 | 100 | 100 |
| `bm` | 100 | 100 | 98 | 88 | 98 | 90 | 94 | 100 | 92 | 100 | 50 |
| `earn_yield` | 100 | 100 | 100 | 99 | 100 | 100 | 99 | 100 | 100 | 100 | 0 |
| `ps_hist_pct` | 54 | 43 | 53 | 47 | 50 | 35 | 55 | 59 | 42 | 1 | 50 |
| `eq_issue_mcap` | 68 | 65 | 76 | 69 | 49 | 81 | 53 | 63 | 61 | 93 | 100 |
| `k8_agreement_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_agreement_termination_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_bankruptcy_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_cyber_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_acquisition_completed_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_debt_obligation_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_obligation_accelerated_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_exit_costs_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_impairment_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_listing_deficiency_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_unregistered_equity_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_auditor_change_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_non_reliance_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_control_change_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_officer_change_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_reg_fd_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_other_event_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_negative_severe_90d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_negative_severe_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_negative_moderate_90d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_negative_moderate_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_dilutive_90d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_dilutive_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_positive_leaning_90d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_positive_leaning_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_neutral_90d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_neutral_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_days_since_bankruptcy` | 2 | 1 | 1 | 7 | 1 | 9 | 3 | 2 | 0 | 1 | 0 |
| `k8_days_since_obligation_accelerated` | 14 | 10 | 8 | 14 | 11 | 20 | 16 | 26 | 0 | 3 | 0 |
| `k8_days_since_listing_deficiency` | 35 | 32 | 29 | 38 | 26 | 41 | 34 | 27 | 35 | 54 | 100 |
| `k8_days_since_auditor_change` | 41 | 34 | 35 | 38 | 30 | 41 | 38 | 31 | 43 | 76 | 100 |
| `k8_days_since_non_reliance` | 24 | 25 | 21 | 21 | 33 | 23 | 29 | 24 | 20 | 37 | 100 |
| `k8_days_since_unregistered_equity` | 52 | 57 | 56 | 53 | 33 | 73 | 36 | 44 | 38 | 85 | 0 |
| `k8_days_since_agreement` | 98 | 97 | 97 | 99 | 98 | 99 | 100 | 100 | 97 | 94 | 100 |
| `k8_agreement_abnormal` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_any_3y` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `k8_total_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `q_rev` | 98 | 98 | 96 | 98 | 99 | 98 | 98 | 94 | 100 | 97 | 50 |
| `q_rev_yoy` | 95 | 97 | 94 | 97 | 99 | 95 | 98 | 94 | 96 | 69 | 50 |
| `q_rev_yoy_prev` | 93 | 95 | 93 | 95 | 95 | 92 | 97 | 93 | 99 | 31 | 50 |
| `q_rev_accel_pp` | 93 | 95 | 92 | 95 | 95 | 92 | 96 | 92 | 96 | 31 | 50 |
| `q_gm` | 74 | 60 | 13 | 29 | 74 | 29 | 83 | 55 | 94 | 51 | 0 |
| `q_om` | 89 | 92 | 42 | 93 | 91 | 82 | 94 | 69 | 93 | 66 | 0 |
| `q_nm` | 95 | 97 | 95 | 96 | 98 | 94 | 96 | 94 | 98 | 75 | 0 |
| `q_gm_chg_pp_yoy` | 73 | 59 | 12 | 27 | 74 | 27 | 82 | 54 | 91 | 49 | 0 |
| `q_om_chg_pp_yoy` | 88 | 91 | 41 | 93 | 91 | 82 | 93 | 69 | 89 | 62 | 0 |
| `ttm_rev` | 98 | 98 | 96 | 98 | 99 | 96 | 99 | 93 | 100 | 96 | 50 |
| `ttm_cfo` | 100 | 100 | 99 | 99 | 99 | 99 | 100 | 100 | 100 | 99 | 50 |
| `ttm_capex` | 94 | 94 | 57 | 90 | 96 | 61 | 95 | 90 | 86 | 59 | 0 |
| `ttm_fcf` | 94 | 93 | 56 | 89 | 96 | 60 | 95 | 90 | 86 | 59 | 0 |
| `ttm_fcf_margin` | 91 | 91 | 54 | 87 | 95 | 58 | 94 | 86 | 86 | 56 | 0 |
| `ttm_sbc` | 92 | 96 | 77 | 77 | 92 | 85 | 92 | 88 | 85 | 57 | 0 |
| `ttm_sbc_rev` | 89 | 94 | 74 | 75 | 91 | 81 | 90 | 82 | 85 | 56 | 0 |
| `q_cash` | 98 | 98 | 91 | 97 | 96 | 98 | 96 | 99 | 92 | 93 | 50 |
| `q_debt_lt` | 52 | 48 | 48 | 68 | 58 | 76 | 63 | 54 | 64 | 57 | 0 |
| `q_debt_lt_chg_yoy` | 46 | 40 | 43 | 63 | 52 | 70 | 58 | 49 | 59 | 12 | 0 |
| `q_current_ratio` | 99 | 95 | 15 | 98 | 99 | 100 | 98 | 62 | 98 | 94 | 0 |
| `q_cash_runway_y` | 33 | 23 | 8 | 33 | 18 | 27 | 20 | 29 | 31 | 41 | 0 |
| `gp_assets` | 72 | 58 | 12 | 28 | 73 | 27 | 82 | 57 | 92 | 46 | 0 |
| `accruals` | 97 | 96 | 97 | 97 | 97 | 97 | 97 | 99 | 96 | 90 | 0 |
| `roic_proxy` | 26 | 23 | 5 | 35 | 26 | 23 | 36 | 23 | 41 | 7 | 0 |
| `roe` | 90 | 87 | 94 | 79 | 86 | 78 | 86 | 98 | 88 | 75 | 0 |
| `op_margin` | 91 | 94 | 42 | 95 | 92 | 85 | 95 | 70 | 95 | 66 | 0 |
| `margin_stab_5y` | 54 | 49 | 23 | 56 | 57 | 39 | 61 | 39 | 55 | 3 | 0 |
| `incremental_margin` | 44 | 52 | 22 | 43 | 41 | 37 | 44 | 39 | 49 | 4 | 0 |
| `capex_to_dep` | 92 | 91 | 48 | 87 | 93 | 56 | 92 | 89 | 82 | 56 | 0 |
| `fcf_minus_sbc_margin` | 85 | 90 | 46 | 69 | 88 | 50 | 88 | 78 | 72 | 47 | 0 |
| `dso_chg` | 71 | 74 | 10 | 72 | 48 | 71 | 72 | 39 | 88 | 12 | 0 |
| `dio_chg` | 74 | 17 | 2 | 16 | 61 | 20 | 78 | 28 | 68 | 4 | 0 |
| `deferred_rev_g` | 31 | 54 | 17 | 30 | 26 | 14 | 14 | 14 | 23 | 9 | 0 |
| `rpo_to_rev` | 7 | 17 | 2 | 11 | 3 | 6 | 4 | 18 | 8 | 16 | 0 |
| `rev_per_share_g` | 91 | 87 | 86 | 85 | 93 | 86 | 93 | 92 | 92 | 13 | 100 |
| `gp_per_share_g` | 68 | 52 | 9 | 22 | 69 | 22 | 78 | 53 | 86 | 13 | 0 |
| `rule_of_40` | 88 | 87 | 51 | 86 | 93 | 56 | 92 | 86 | 81 | 12 | 0 |
| `organic_g_proxy` | 30 | 41 | 18 | 28 | 24 | 17 | 47 | 44 | 33 | 1 | 0 |
| `rev_cagr5` | 50 | 43 | 45 | 49 | 53 | 43 | 57 | 51 | 44 | 0 | 0 |
| `fcf_positive` | 94 | 94 | 56 | 90 | 96 | 61 | 96 | 90 | 86 | 59 | 0 |
| `runway_burn_y` | 33 | 23 | 8 | 33 | 18 | 28 | 20 | 30 | 31 | 41 | 0 |
| `log_public_float` | 96 | 96 | 97 | 98 | 96 | 98 | 97 | 98 | 85 | 88 | 100 |
| `n_quarters_hist` | 100 | 100 | 99 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `ev_ebit` | 17 | 14 | 4 | 23 | 16 | 10 | 23 | 19 | 18 | 7 | 0 |
| `fcf_yield_3y` | 52 | 40 | 31 | 43 | 48 | 25 | 54 | 55 | 40 | 0 | 0 |
| `sh_return_yield` | 17 | 11 | 26 | 17 | 23 | 7 | 24 | 28 | 27 | 0 | 0 |
| `ps_own_hist20` | 54 | 43 | 53 | 47 | 50 | 34 | 55 | 59 | 42 | 1 | 50 |
| `idio_vol36` | 59 | 46 | 61 | 52 | 52 | 39 | 58 | 64 | 42 | 15 | 100 |
| `beta36` | 59 | 46 | 61 | 52 | 52 | 39 | 58 | 64 | 42 | 15 | 100 |
| `downside_beta36` | 46 | 35 | 45 | 39 | 40 | 30 | 45 | 49 | 33 | 7 | 100 |
| `mdd36` | 59 | 46 | 61 | 52 | 52 | 39 | 58 | 64 | 42 | 15 | 100 |
| `mom_12_1` | 61 | 49 | 63 | 52 | 54 | 40 | 60 | 65 | 48 | 31 | 100 |
| `mom_6_12` | 61 | 49 | 63 | 52 | 54 | 40 | 60 | 65 | 48 | 31 | 100 |
| `mom_3_6` | 61 | 49 | 63 | 52 | 54 | 40 | 60 | 65 | 48 | 31 | 100 |
| `amihud12` | 62 | 50 | 64 | 53 | 55 | 41 | 60 | 66 | 54 | 37 | 100 |
| `ev_ebit_sector_pct` | 17 | 14 | 4 | 23 | 16 | 10 | 23 | 19 | 18 | 7 | 0 |
| `fcf_yield_sector_pct` | 52 | 40 | 31 | 43 | 48 | 25 | 54 | 55 | 40 | 0 | 0 |
| `growth_x_profitable` | 93 | 93 | 90 | 95 | 96 | 91 | 96 | 96 | 95 | 16 | 100 |
| `ev_sales_growth_adj` | 91 | 92 | 87 | 95 | 96 | 90 | 95 | 95 | 94 | 15 | 100 |
| `burn_x_low_runway` | 93 | 93 | 56 | 89 | 94 | 60 | 94 | 89 | 83 | 56 | 0 |
| `accruals_x_growth` | 93 | 92 | 90 | 94 | 96 | 90 | 95 | 95 | 95 | 15 | 0 |
| `nt_10k_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `nt_any_365d` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `f4_buyers_12m` | 100 | 99 | 98 | 100 | 100 | 100 | 99 | 100 | 100 | 100 | 100 |
| `f4_sellers_12m` | 100 | 99 | 98 | 100 | 100 | 100 | 99 | 100 | 100 | 100 | 100 |
| `f4_buy_n_12m` | 100 | 99 | 98 | 100 | 100 | 100 | 99 | 100 | 100 | 100 | 100 |
| `f4_sell_n_12m` | 100 | 99 | 98 | 100 | 100 | 100 | 99 | 100 | 100 | 100 | 100 |
| `f4_net_n_12m` | 100 | 99 | 98 | 100 | 100 | 100 | 99 | 100 | 100 | 100 | 100 |
| `f4_net_value_pf_12m` | 96 | 95 | 96 | 98 | 96 | 98 | 96 | 98 | 85 | 88 | 100 |
| `f4_any_buy_6m` | 100 | 99 | 98 | 100 | 100 | 100 | 99 | 100 | 100 | 100 | 100 |
| `f4_filings_12m` | 100 | 99 | 98 | 100 | 100 | 100 | 99 | 100 | 100 | 100 | 100 |
| `macro_rate10` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `macro_rate3m` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `macro_term_spread` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `macro_unrate` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| `macro_unrate_chg12` | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
