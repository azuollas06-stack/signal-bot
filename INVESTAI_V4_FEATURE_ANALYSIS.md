# InvestAI V4 – požymių analizė

Paleidimas: 2026-12-04T19:43:22+00:00 · duomenų versija `v4-e4f9cb507f54bffe-bfd4e281` · kodas `6441e82` · registracija `cdc9ac091a2c979b` · būsena **ok**

## Kiekvienas požymis atskirai (3×, 2017–2021)

SN_AUC < 0,5 reiškia, kad mažesnė reikšmė siejasi su dažnesniu 3×. Reikšmingumas – Holm-Bonferroni per visus požymius.

| Požymis | Grupė | AUC | SN_AUC | ρ su dydžiu | Trūksta | p | Reikšmingas po korekcijos |
|---|---|---|---|---|---|---|---|
| vol12 | momentum | 0,626 | 0,648 | -0,444 | 1,7 % | 0,000 | ✅ |
| earn_yield | valuation | 0,403 | 0,376 | 0,260 | 0,2 % | 0,000 | ✅ |
| mdd12 | momentum | 0,382 | 0,396 | 0,429 | 1,2 % | 0,000 | ✅ |
| liq | size | 0,416 | 0,598 | 0,930 | 0,3 % | 0,000 | ✅ |
| ebitda_ev | valuation | 0,441 | 0,406 | 0,208 | 17,3 % | 0,000 | ✅ |
| dist_low | momentum | 0,483 | 0,588 | 0,056 | 0,0 % | 0,000 | ✅ |
| fcf_conv | survival | 0,528 | 0,575 | 0,103 | 38,3 % | 0,007 | ❌ |
| ps_hist_pct | valuation | 0,402 | 0,431 | 0,214 | 13,1 % | 0,000 | ✅ |
| rnd_g | growth | 0,510 | 0,431 | 0,045 | 67,5 % | 0,100 | ❌ |
| rev_cagr3 | growth | 0,537 | 0,567 | 0,072 | 20,2 % | 0,013 | ❌ |
| debt_equity | survival | 0,525 | 0,565 | 0,201 | 35,3 % | 0,020 | ❌ |
| roa | survival | 0,421 | 0,435 | 0,394 | 0,3 % | 0,020 | ❌ |
| int_cov | survival | 0,430 | 0,437 | 0,363 | 49,5 % | 0,087 | ❌ |
| asset_turn | survival | 0,571 | 0,554 | 0,014 | 0,1 % | 0,000 | ✅ |
| ins_buy_val12_mcap | ownership | 0,546 | 0,551 | -0,257 | 0,0 % | 0,007 | ❌ |
| sbc_rev | survival | 0,553 | 0,550 | -0,182 | 13,6 % | 0,020 | ❌ |
| gm_stab | survival | 0,538 | 0,550 | -0,310 | 32,0 % | 0,033 | ❌ |
| fcf_yield | valuation | 0,466 | 0,452 | 0,215 | 0,2 % | 0,013 | ❌ |
| ps_to_growth | valuation | 0,419 | 0,453 | 0,258 | 36,9 % | 0,027 | ❌ |
| ins_buyers12 | ownership | 0,527 | 0,547 | -0,151 | 0,0 % | 0,013 | ❌ |
| rev_cagr2 | growth | 0,534 | 0,542 | 0,070 | 14,5 % | 0,100 | ❌ |
| mom3 | momentum | 0,403 | 0,540 | 0,147 | 0,6 % | 0,100 | ❌ |
| eq_issue_mcap | ownership | 0,483 | 0,460 | 0,057 | 30,5 % | 0,000 | ✅ |
| ps | valuation | 0,425 | 0,461 | 0,103 | 1,6 % | 0,033 | ❌ |
| eq_issue_assets | survival | 0,482 | 0,462 | 0,062 | 30,5 % | 0,007 | ❌ |
| roic | survival | 0,443 | 0,463 | 0,409 | 26,0 % | 0,120 | ❌ |
| asset_g | growth | 0,456 | 0,466 | 0,026 | 4,0 % | 0,047 | ❌ |
| ins_any_buy6 | ownership | 0,517 | 0,532 | -0,147 | 0,0 % | 0,093 | ❌ |
| fcf_margin | survival | 0,432 | 0,468 | 0,356 | 1,8 % | 0,080 | ❌ |
| rnd_int | quality | 0,555 | 0,532 | -0,248 | 65,5 % | 0,140 | ❌ |
| gm_up | quality | 0,511 | 0,531 | 0,041 | 0,0 % | 0,073 | ❌ |
| gp_g | growth | 0,517 | 0,528 | 0,074 | 48,5 % | 0,287 | ❌ |
| ev_sales | valuation | 0,431 | 0,472 | 0,155 | 2,5 % | 0,113 | ❌ |
| netdebt_ebitda | survival | 0,456 | 0,473 | 0,119 | 38,4 % | 0,133 | ❌ |
| debt_g | survival | 0,489 | 0,527 | 0,123 | 45,1 % | 0,347 | ❌ |
| cfo_pos_share | survival | 0,435 | 0,476 | 0,498 | 2,1 % | 0,427 | ❌ |
| dilution | survival | 0,558 | 0,522 | -0,284 | 5,2 % | 0,367 | ❌ |
| fcf_margin_chg | growth | 0,505 | 0,520 | 0,034 | 9,6 % | 0,480 | ❌ |
| ret12 | momentum | 0,430 | 0,480 | 0,213 | 3,5 % | 0,327 | ❌ |
| rs12 | momentum | 0,476 | 0,480 | 0,213 | 3,5 % | 0,327 | ❌ |
| accel | growth | 0,518 | 0,520 | -0,004 | 0,0 % | 0,073 | ❌ |
| bm | valuation | 0,514 | 0,481 | -0,267 | 1,5 % | 0,347 | ❌ |
| rev_g_sector_pct | growth | 0,505 | 0,518 | 0,063 | 8,6 % | 0,553 | ❌ |
| acq_int | growth | 0,462 | 0,482 | 0,235 | 22,7 % | 0,147 | ❌ |
| cash_runway_y | survival | 0,465 | 0,483 | 0,350 | 2,5 % | 0,160 | ❌ |
| burn_to_cash | survival | 0,542 | 0,516 | -0,371 | 0,2 % | 0,120 | ❌ |
| current_ratio | survival | 0,507 | 0,485 | -0,292 | 16,5 % | 0,413 | ❌ |
| opmargin_chg | growth | 0,510 | 0,514 | 0,040 | 24,3 % | 0,633 | ❌ |
| ins_net_val12_mcap | ownership | 0,519 | 0,486 | -0,232 | 0,0 % | 0,513 | ❌ |
| current_ratio_chg | survival | 0,480 | 0,487 | -0,022 | 20,2 % | 0,313 | ❌ |
| ps_sector_pct | valuation | 0,472 | 0,487 | 0,120 | 1,6 % | 0,460 | ❌ |
| ebitda_margin_chg | growth | 0,509 | 0,512 | 0,041 | 24,3 % | 0,753 | ❌ |
| g1 | growth | 0,506 | 0,511 | 0,048 | 4,5 % | 0,893 | ❌ |
| rev_g | growth | 0,509 | 0,511 | 0,058 | 8,6 % | 0,860 | ❌ |
| ebitda_g | quality | 0,504 | 0,490 | 0,125 | 40,7 % | 0,740 | ❌ |
| liab_assets | survival | 0,498 | 0,510 | 0,229 | 21,4 % | 0,607 | ❌ |
| mom6 | momentum | 0,414 | 0,509 | 0,204 | 1,7 % | 0,900 | ❌ |
| quick_ratio | survival | 0,513 | 0,491 | -0,256 | 16,5 % | 0,693 | ❌ |
| g0 | growth | 0,509 | 0,493 | 0,044 | 2,8 % | 0,933 | ❌ |
| gm_chg | growth | 0,494 | 0,494 | 0,014 | 48,0 % | 0,873 | ❌ |
| rs_sector12 | momentum | 0,484 | 0,504 | 0,209 | 3,9 % | 0,667 | ❌ |
| neg_equity | survival | 0,505 | 0,502 | -0,032 | 1,5 % | 0,633 | ❌ |
| log_mcap | size | 0,377 | 0,502 | 1,000 | 0,0 % | 0,993 | ❌ |
| ev_sales_sector_pct | valuation | 0,477 | 0,498 | 0,170 | 2,5 % | 0,960 | ❌ |
| rev_consistency | growth | 0,518 | 0,499 | 0,210 | 8,5 % | 0,873 | ❌ |
| gm | quality | 0,509 | 0,501 | 0,142 | 43,3 % | 0,680 | ❌ |

## Pirminis modelis be kiekvienos grupės (ablation)

| Be grupės | AUC | SN_AUC | WG_P30 |
|---|---|---|---|
| be_growth | 0,600 | 0,610 | 11,3 % |
| be_survival | 0,595 | 0,602 | 10,0 % |
| be_valuation | 0,585 | 0,603 | 9,3 % |
| be_momentum | 0,582 | 0,605 | 12,0 % |
| be_ownership | 0,573 | 0,602 | 9,3 % |
| be_quality | 0,564 | 0,588 | 9,3 % |

Stipriai koreliuotos poros (|ρ| ≥ 0,8, mokymo laikotarpis): 21 – rev_g–rev_g_sector_pct 0,957; rev_cagr2–rev_cagr3 0,833; rev_consistency–emp_g 0,811; opmargin_chg–ebitda_margin_chg 0,966; ebitda_margin_chg–ebitda_g 0,802; cash_runway_y–burn_to_cash -0,942; current_ratio–quick_ratio 0,899; sbc_rev–rnd_int 0,819; eq_issue_assets–eq_issue_mcap 0,994; roa–roic 0,836; ps–ev_sales 0,946; ps–ps_sector_pct 0,916; ps–ev_sales_sector_pct 0,865; ev_sales–ps_sector_pct 0,861; ev_sales–ev_sales_sector_pct 0,911; ps_sector_pct–ev_sales_sector_pct 0,941; ret12–rs12 0,950; ret12–rs_sector12 0,919; rs12–rs_sector12 0,964; ins_buyers12–ins_buy_val12_mcap 0,941

## Growth Detector

**Ar atpažįsta būsimą verslo augimą** (TTM pajamos po metų ≥ 1,25×):

| Modelis | AUC | SN_AUC | WG_P30 |
|---|---|---|---|
| gd_hgb | 0,777 | 0,792 | 68,7 % |
| gd_logit | 0,736 | 0,748 | 60,0 % |
| size | 0,566 | 0,507 | 16,7 % |
| random | 0,504 | 0,504 | 21,3 % |

**Ar tai virsta akcijų 3×:**

| Modelis | AUC | SN_AUC | WG_P30 |
|---|---|---|---|
| gd_hgb | 0,500 | 0,521 | 4,7 % |
| gd_logit | 0,536 | 0,531 | 6,0 % |
| size | 0,623 | 0,498 | 4,7 % |
| random | 0,474 | 0,480 | 5,3 % |

Pagal augimo prognozės kvintilį (dydžio grupės viduje): Q0: 3× 5,0 %, mediana r36 1,240; Q1: 3× 5,7 %, mediana r36 1,218; Q2: 3× 6,7 %, mediana r36 1,161; Q3: 3× 6,7 %, mediana r36 1,111; Q4: 3× 6,3 %, mediana r36 0,916

Ablation: be_pajamos: verslo SN_AUC 0,737, 3× SN_AUC 0,525; be_pelningumas: verslo SN_AUC 0,791, 3× SN_AUC 0,539; be_plėtra: verslo SN_AUC 0,786, 3× SN_AUC 0,486

## Financial Survival

Visata: {'rows': 17396, 'priced_share': 0.8833, 'S1_rate': 0.0055, 'S2_rate': 0.038, 'S3_rate_priced': 0.0559}.

| Modelis | S2 AUC | S2 SN_AUC | S1 AUC |
|---|---|---|---|
| fs_hgb | 0,697 | 0,686 | 0,716 |
| fs_logit | 0,666 | 0,676 | 0,639 |
| random | 0,475 | 0,492 | 0,537 |

Saugiausi 30 (6 per kvintilį): žlugimų dažnis 1,33 % vs visų 3,46 %; rizikingiausi 30 – 10,00 %. S3 (r36 ≤ 0,2×, tik su kainomis) AUC 0,462.

## Vertinimas

Logit [dydis, momentum] → + vertinimas: SN_AUC skirtumas 0,065 [0,019; 0,105], WG_P30 skirtumas 1,4 % [-4,7 %; 8,0 %].
Vien vertinimo požymiai (HGB, B) prieš dydį: SN_AUC skirtumas 0,079 [0,025; 0,129].

3× dažnis pagal augimo ir P/S tercilius (ar rinka jau įkainojo augimą):

| Augimas \ P/S | pigus | vidutinis | brangus |
|---|---|---|---|
| lėtas | 7,6 % (n=1852) | 3,4 % (n=1567) | 3,6 % (n=1293) |
| vidutinis | 4,5 % (n=1686) | 2,4 % (n=1771) | 3,1 % (n=1248) |
| greitas | 5,6 % (n=1174) | 4,7 % (n=1367) | 7,3 % (n=2168) |

## Nuosavybė ir rinkos signalai

Insider pranešimų aprėptis: 98,8 %; atviros rinkos pirkimai per 12 mėn.: 46,4 %. Prieaugis pirminiam modeliui (su vs be nuosavybės požymių): SN_AUC -0,002 [-0,010; 0,006].

| Požymis | SN_AUC | Aprėptis |
|---|---|---|
| ins_buyers12 | 0,547 | 100,0 % |
| ins_buy_val12_mcap | 0,551 | 100,0 % |
| ins_net_val12_mcap | 0,486 | 100,0 % |
| ins_any_buy6 | 0,532 | 100,0 % |
| eq_issue_mcap | 0,504 | 69,5 % |

Institucinė nuosavybė (13F), short interest ir analitikų revizijos neintegruoti – žr. INVESTAI_V4_DATA_QUALITY.md / ROADMAP (aprėpties ir licencijų auditas).
