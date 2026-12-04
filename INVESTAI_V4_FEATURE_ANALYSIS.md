# InvestAI V4 – požymių analizė

Paleidimas: 2026-12-04T20:20:58+00:00 · duomenų versija `v4-e4f9cb507f54bffe-597a3c42` · kodas `398b642` · registracija `cdc9ac091a2c979b` · būsena **ok**

## Kiekvienas požymis atskirai (3×, 2017–2021)

SN_AUC < 0,5 reiškia, kad mažesnė reikšmė siejasi su dažnesniu 3×. Reikšmingumas – Holm-Bonferroni per visus požymius.

| Požymis | Grupė | AUC | SN_AUC | ρ su dydžiu | Trūksta | p | Reikšmingas po korekcijos |
|---|---|---|---|---|---|---|---|
| vol12 | momentum | 0,626 | 0,648 | -0,445 | 1,7 % | 0,000 | ✅ |
| earn_yield | valuation | 0,403 | 0,376 | 0,260 | 0,2 % | 0,000 | ✅ |
| mdd12 | momentum | 0,382 | 0,396 | 0,429 | 1,2 % | 0,000 | ✅ |
| liq | size | 0,416 | 0,599 | 0,930 | 0,3 % | 0,000 | ✅ |
| ebitda_ev | valuation | 0,441 | 0,406 | 0,208 | 17,3 % | 0,000 | ✅ |
| dist_low | momentum | 0,483 | 0,588 | 0,056 | 0,0 % | 0,000 | ✅ |
| fcf_conv | survival | 0,528 | 0,575 | 0,103 | 38,3 % | 0,007 | ❌ |
| ps_hist_pct | valuation | 0,401 | 0,430 | 0,214 | 13,1 % | 0,007 | ❌ |
| rnd_g | growth | 0,510 | 0,432 | 0,045 | 67,6 % | 0,047 | ❌ |
| rev_cagr3 | growth | 0,538 | 0,567 | 0,071 | 20,2 % | 0,000 | ✅ |
| debt_equity | survival | 0,525 | 0,566 | 0,201 | 35,3 % | 0,013 | ❌ |
| roa | survival | 0,421 | 0,435 | 0,394 | 0,3 % | 0,007 | ❌ |
| int_cov | survival | 0,430 | 0,437 | 0,363 | 49,5 % | 0,067 | ❌ |
| asset_turn | survival | 0,571 | 0,554 | 0,014 | 0,1 % | 0,000 | ✅ |
| ins_buy_val12_mcap | ownership | 0,546 | 0,551 | -0,257 | 0,0 % | 0,020 | ❌ |
| sbc_rev | survival | 0,553 | 0,550 | -0,183 | 13,6 % | 0,013 | ❌ |
| gm_stab | survival | 0,538 | 0,550 | -0,310 | 32,0 % | 0,020 | ❌ |
| fcf_yield | valuation | 0,465 | 0,452 | 0,215 | 0,2 % | 0,033 | ❌ |
| ps_to_growth | valuation | 0,419 | 0,453 | 0,257 | 36,9 % | 0,073 | ❌ |
| ins_buyers12 | ownership | 0,527 | 0,547 | -0,152 | 0,0 % | 0,020 | ❌ |
| rev_cagr2 | growth | 0,534 | 0,542 | 0,070 | 14,5 % | 0,093 | ❌ |
| mom3 | momentum | 0,403 | 0,540 | 0,147 | 0,6 % | 0,100 | ❌ |
| eq_issue_mcap | ownership | 0,483 | 0,461 | 0,056 | 30,5 % | 0,007 | ❌ |
| ps | valuation | 0,426 | 0,462 | 0,102 | 1,6 % | 0,040 | ❌ |
| eq_issue_assets | survival | 0,482 | 0,462 | 0,061 | 30,5 % | 0,013 | ❌ |
| roic | survival | 0,443 | 0,463 | 0,410 | 26,0 % | 0,247 | ❌ |
| asset_g | growth | 0,456 | 0,466 | 0,026 | 4,0 % | 0,060 | ❌ |
| ins_any_buy6 | ownership | 0,517 | 0,532 | -0,147 | 0,0 % | 0,107 | ❌ |
| rnd_int | quality | 0,555 | 0,532 | -0,249 | 65,5 % | 0,147 | ❌ |
| fcf_margin | survival | 0,432 | 0,468 | 0,357 | 1,8 % | 0,140 | ❌ |
| gm_up | quality | 0,511 | 0,531 | 0,041 | 0,0 % | 0,027 | ❌ |
| gp_g | growth | 0,517 | 0,528 | 0,074 | 48,5 % | 0,273 | ❌ |
| ev_sales | valuation | 0,431 | 0,472 | 0,155 | 2,5 % | 0,160 | ❌ |
| netdebt_ebitda | survival | 0,456 | 0,473 | 0,119 | 38,3 % | 0,133 | ❌ |
| debt_g | survival | 0,489 | 0,527 | 0,123 | 45,1 % | 0,320 | ❌ |
| cfo_pos_share | survival | 0,435 | 0,475 | 0,499 | 2,1 % | 0,307 | ❌ |
| dilution | survival | 0,558 | 0,522 | -0,285 | 5,2 % | 0,393 | ❌ |
| fcf_margin_chg | growth | 0,506 | 0,520 | 0,034 | 9,7 % | 0,547 | ❌ |
| ret12 | momentum | 0,430 | 0,480 | 0,213 | 3,5 % | 0,327 | ❌ |
| rs12 | momentum | 0,476 | 0,480 | 0,213 | 3,5 % | 0,327 | ❌ |
| accel | growth | 0,518 | 0,520 | -0,004 | 0,0 % | 0,140 | ❌ |
| bm | valuation | 0,513 | 0,481 | -0,267 | 1,5 % | 0,473 | ❌ |
| rev_g_sector_pct | growth | 0,505 | 0,518 | 0,063 | 8,6 % | 0,473 | ❌ |
| acq_int | growth | 0,462 | 0,482 | 0,235 | 22,6 % | 0,133 | ❌ |
| cash_runway_y | survival | 0,464 | 0,483 | 0,351 | 2,5 % | 0,140 | ❌ |
| burn_to_cash | survival | 0,542 | 0,516 | -0,372 | 0,2 % | 0,133 | ❌ |
| current_ratio | survival | 0,507 | 0,485 | -0,293 | 16,5 % | 0,507 | ❌ |
| opmargin_chg | growth | 0,510 | 0,514 | 0,040 | 24,3 % | 0,700 | ❌ |
| current_ratio_chg | survival | 0,480 | 0,486 | -0,022 | 20,2 % | 0,327 | ❌ |
| ins_net_val12_mcap | ownership | 0,519 | 0,487 | -0,232 | 0,0 % | 0,473 | ❌ |
| ps_sector_pct | valuation | 0,472 | 0,487 | 0,120 | 1,6 % | 0,553 | ❌ |
| ebitda_margin_chg | growth | 0,509 | 0,512 | 0,041 | 24,3 % | 0,773 | ❌ |
| g1 | growth | 0,507 | 0,511 | 0,048 | 4,5 % | 0,733 | ❌ |
| rev_g | growth | 0,509 | 0,511 | 0,058 | 8,6 % | 0,740 | ❌ |
| ebitda_g | quality | 0,504 | 0,490 | 0,125 | 40,7 % | 0,753 | ❌ |
| liab_assets | survival | 0,498 | 0,510 | 0,230 | 21,4 % | 0,647 | ❌ |
| mom6 | momentum | 0,414 | 0,509 | 0,204 | 1,7 % | 0,973 | ❌ |
| quick_ratio | survival | 0,514 | 0,491 | -0,257 | 16,5 % | 0,820 | ❌ |
| g0 | growth | 0,509 | 0,494 | 0,044 | 2,8 % | 0,933 | ❌ |
| gm_chg | growth | 0,494 | 0,494 | 0,014 | 48,0 % | 0,953 | ❌ |
| rs_sector12 | momentum | 0,484 | 0,504 | 0,209 | 3,9 % | 0,753 | ❌ |
| log_mcap | size | 0,377 | 0,503 | 1,000 | 0,0 % | 0,947 | ❌ |
| neg_equity | survival | 0,505 | 0,502 | -0,032 | 1,5 % | 0,687 | ❌ |
| ev_sales_sector_pct | valuation | 0,477 | 0,498 | 0,170 | 2,5 % | 0,953 | ❌ |
| rev_consistency | growth | 0,518 | 0,499 | 0,210 | 8,5 % | 0,980 | ❌ |
| gm | quality | 0,509 | 0,501 | 0,142 | 43,3 % | 0,707 | ❌ |

## Pirminis modelis be kiekvienos grupės (ablation)

| Be grupės | AUC | SN_AUC | WG_P30 |
|---|---|---|---|
| be_growth | 0,604 | 0,611 | 14,0 % |
| be_survival | 0,596 | 0,593 | 9,3 % |
| be_valuation | 0,584 | 0,595 | 13,3 % |
| be_momentum | 0,588 | 0,604 | 12,0 % |
| be_ownership | 0,582 | 0,606 | 11,3 % |
| be_quality | 0,577 | 0,591 | 10,0 % |

Stipriai koreliuotos poros (|ρ| ≥ 0,8, mokymo laikotarpis): 21 – rev_g–rev_g_sector_pct 0,957; rev_cagr2–rev_cagr3 0,833; rev_consistency–emp_g 0,811; opmargin_chg–ebitda_margin_chg 0,965; ebitda_margin_chg–ebitda_g 0,802; cash_runway_y–burn_to_cash -0,941; current_ratio–quick_ratio 0,899; sbc_rev–rnd_int 0,817; eq_issue_assets–eq_issue_mcap 0,994; roa–roic 0,836; ps–ev_sales 0,946; ps–ps_sector_pct 0,916; ps–ev_sales_sector_pct 0,865; ev_sales–ps_sector_pct 0,861; ev_sales–ev_sales_sector_pct 0,911; ps_sector_pct–ev_sales_sector_pct 0,941; ret12–rs12 0,950; ret12–rs_sector12 0,919; rs12–rs_sector12 0,964; ins_buyers12–ins_buy_val12_mcap 0,941

## Growth Detector

**Ar atpažįsta būsimą verslo augimą** (TTM pajamos po metų ≥ 1,25×):

| Modelis | AUC | SN_AUC | WG_P30 |
|---|---|---|---|
| gd_hgb | 0,776 | 0,793 | 67,3 % |
| gd_logit | 0,736 | 0,748 | 60,0 % |
| size | 0,567 | 0,507 | 17,3 % |
| random | 0,512 | 0,511 | 26,7 % |

**Ar tai virsta akcijų 3×:**

| Modelis | AUC | SN_AUC | WG_P30 |
|---|---|---|---|
| gd_hgb | 0,513 | 0,531 | 8,7 % |
| gd_logit | 0,536 | 0,531 | 5,3 % |
| size | 0,623 | 0,497 | 4,7 % |
| random | 0,494 | 0,501 | 10,7 % |

Pagal augimo prognozės kvintilį (dydžio grupės viduje): Q0: 3× 5,3 %, mediana r36 1,233; Q1: 3× 5,5 %, mediana r36 1,211; Q2: 3× 6,5 %, mediana r36 1,172; Q3: 3× 7,0 %, mediana r36 1,112; Q4: 3× 6,2 %, mediana r36 0,916

Ablation: be_pajamos: verslo SN_AUC 0,737, 3× SN_AUC 0,526; be_pelningumas: verslo SN_AUC 0,792, 3× SN_AUC 0,533; be_plėtra: verslo SN_AUC 0,786, 3× SN_AUC 0,495

## Financial Survival

Visata: {'rows': 17386, 'priced_share': 0.8832, 'S1_rate': 0.0055, 'S2_rate': 0.038, 'S3_rate_priced': 0.0559}.

| Modelis | S2 AUC | S2 SN_AUC | S1 AUC |
|---|---|---|---|
| fs_hgb | 0,695 | 0,677 | 0,699 |
| fs_logit | 0,665 | 0,676 | 0,638 |
| random | 0,465 | 0,470 | 0,485 |

Saugiausi 30 (6 per kvintilį): žlugimų dažnis 0,67 % vs visų 3,46 %; rizikingiausi 30 – 11,33 %. S3 (r36 ≤ 0,2×, tik su kainomis) AUC 0,440.

## Vertinimas

Logit [dydis, momentum] → + vertinimas: SN_AUC skirtumas 0,068 [0,023; 0,113], WG_P30 skirtumas 1,3 % [-4,7 %; 7,3 %].
Vien vertinimo požymiai (HGB, B) prieš dydį: SN_AUC skirtumas 0,075 [0,022; 0,128].

3× dažnis pagal augimo ir P/S tercilius (ar rinka jau įkainojo augimą):

| Augimas \ P/S | pigus | vidutinis | brangus |
|---|---|---|---|
| lėtas | 7,6 % (n=1853) | 3,4 % (n=1566) | 3,6 % (n=1290) |
| vidutinis | 4,5 % (n=1682) | 2,4 % (n=1770) | 3,1 % (n=1250) |
| greitas | 5,6 % (n=1174) | 4,7 % (n=1366) | 7,3 % (n=2165) |

## Nuosavybė ir rinkos signalai

Insider pranešimų aprėptis: 98,8 %; atviros rinkos pirkimai per 12 mėn.: 46,3 %. Prieaugis pirminiam modeliui (su vs be nuosavybės požymių): SN_AUC -0,004 [-0,013; 0,004].

| Požymis | SN_AUC | Aprėptis |
|---|---|---|
| ins_buyers12 | 0,547 | 100,0 % |
| ins_buy_val12_mcap | 0,551 | 100,0 % |
| ins_net_val12_mcap | 0,487 | 100,0 % |
| ins_any_buy6 | 0,532 | 100,0 % |
| eq_issue_mcap | 0,504 | 69,5 % |

Institucinė nuosavybė (13F), short interest ir analitikų revizijos neintegruoti – žr. INVESTAI_V4_DATA_QUALITY.md / ROADMAP (aprėpties ir licencijų auditas).
