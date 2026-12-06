# InvestAI V6.2 – atrankos šališkumo (selection-bias) ataskaita

**Šaltinis:** `out_v6/stage2/results.json` → `selection`. Kūrimo kohortos 2012–2021, 26 073 eilutės.

## 1. Metodas (be modelių mokymo)

**Vienmačiai zondai.** Kiekvienam požymiui atskirai matuojama, kiek gerai jo reikšmė (tarp eilučių, kur ji žinoma) arba trūkumo indikatorius atskiria grupes:

| Žyma | Kas atskiriama | Kurios eilutės |
|---|---|---|
| `priced_vs_unpriced` | Su kainomis / be kainų | Visos |
| `listed_now_all` | Įmonė listinguota šiandien (SEC, 2026-12-06) / ne | Visos |
| `listed_now_priced` | Tas pats | Tik su kainomis |

**Matas:**
- AUC skaičiuojamas **kiekvienų metų viduje**, kryptis nesvarbi: max(AUC, 1 − AUC).
- Metų rezultatai suvidurkinami, sveriant pagal n. Taip pašalinamas metų sudėties efektas.
- Šalia pateikiamas ženklinis vidurkis: jei jis lygus krypties neturinčiam, kryptis visus metus ta pati.

**Riba:** > 0,65 → žyma F1 („atrankos rizika“). Jei ribą viršija trūkumo indikatorius, jis neleidžiamas (`missing_indicator_allowed = false`).

**Daugiamatis zondas nedarytas** – jam reikėtų mokyti klasifikatorių, o V6.2 mokymas draudžiamas. Ankstesnės nuorodos:
- V5 2 etapas (HGB, finansiniai požymiai, kainų buvimas): AUC 0,736;
- 4.4: kainų buvimas ≈ listingas šiandien, AUC 0,982.

## 2. Bazinės dalys

| Rodiklis | Reikšmė |
|---|---|
| Eilučių su kainomis | 59,0 % |
| Listinguotos šiandien (visos) | 59,3 % |
| Listinguotos šiandien tarp **su kainomis** | **98,8 %** |
| Listinguotos šiandien tarp **be kainų** | **2,25 %** |

Tai patvirtina 4.4 išvadą: **kainų buvimas kūrimo duomenyse beveik sutampa su išlikimu iki šiandien.** Kainuotų įmonių visata atrinkta pagal ateitį.

## 3. Rezultatai

Žymą F1 gavo 55 požymiai. Jie skirstomi į keturias grupes.

### 3.1 Trivialus: rinkos požymių trūkumas (23 rinkos požymiai)

- **Ką rodo zondas:** rinkos požymiai (`ret12`, `vol12`, `mom_*`, `beta36`…) pagal apibrėžimą egzistuoja tik įmonėms su kainomis. Todėl jų trūkumo indikatorius beveik tobulai atskiria kainų buvimą (0,87–1,00) ir listingą šiandien.
- **15 požymių** pažymėti tik dėl šios priežasties.
- **Pasekmė:** šių požymių trūkumo indikatoriai neleidžiami. Tai sutampa su architektūra: C šeima naudoja tik kainuotas eilutes, kuriose šis indikatorius neturi prasmės.
- **Taisyklės ribotumas:** taisyklė F1 šiems požymiams pritaikyta mechaniškai. Naujoje versijoje kainų buvimo zondą rinkos požymiams reikėtų praleisti.

### 3.2 Kainų buvimas (visos eilutės) – finansiniai požymiai

Nė vienas finansinis požymis su pakankama aprėptimi neviršija 0,65:

| Požymis | AUC (reikšmė) |
|---|---|
| `k8_days_since_bankruptcy` | 0,662 (aprėptis 2,4 % – pašalintas E4) |
| `roic_proxy` | 0,643 |
| `roe` | 0,632 |
| `roa` | 0,622 |
| `int_cov` | 0,619 |
| `roic`, `op_consistency` | 0,617 |
| `log_public_float` | 0,616 |
| `ttm_fcf` | 0,613 |
| `margin_stab_5y` | 0,611 |

- **Dydžio matas:**
  - V5 `log_mcap` (kainuotoms – kapitalizacija, nekainuotoms – public float) – **0,667**;
  - vienodas matas `log_public_float` – **0,616**.

  Mišrus dydžio matas pats prideda atrankos signalo. Tai patvirtina 1 etapo siūlymą verslo modeliuose naudoti `log_public_float`.
- **Trūkumo indikatoriai (ne rinkos):** didžiausi – `ni_g` 0,602, `cash_conv` 0,596. Visi < 0,65.

**Svarbu:** vienmačiai zondai prie 0,6–0,65 nereiškia, kad atrankos rizikos nėra. Daugiamatis derinys (V5: 0,736) yra stipresnis už bet kurį požymį atskirai.

### 3.3 Listingas šiandien tarp kainuotų įmonių (98,8 % / 1,2 %)

Žymą gavo 39 požymiai: 31 ne rinkos ir 8 rinkos. Pavyzdžiai:

| Požymis | AUC | Kryptis |
|---|---|---|
| `q_debt_lt` | 0,820 | Didesnė skola – dažniau išliko (dydžio efektas) |
| `amihud12` | 0,768 | Mažiau likvidžios – rečiau išliko |
| `log_public_float` | 0,768 | Didesnės – dažniau išliko |
| `q_rev`, `ttm_rev` | 0,754 | Tas pats |
| `log_mcap` | 0,747 | Tas pats |
| `liq` | 0,744 | Tas pats |
| `ttm_cfo`, `ttm_capex` | 0,733 | Tas pats |
| `op_margin`, `idio_vol36`, `int_cov`, `cfo_pos_share`, `q_om`, `vol12`, `mdd36` | 0,71–0,72 | Pelningos ir mažiau volatilios – dažniau išliko |
| `f4_sellers_12m`, `f4_filings_12m`, `f4_sell_n_12m` | 0,70–0,71 | Aktyvesnė insider veikla – dažniau išliko (dydžio ir veiklos proxy) |
| `roic`, `roa`, `ttm_fcf`, `fcf_margin`, `roe`, `earn_yield`, `n_quarters_hist` | 0,66–0,68 | Pelningumas ir istorijos ilgis |

- **Kryptis stabili:** visiems požymiams, išskyrus `f4_net_n_12m` ir `f4_net_value_pf_12m`, ženklinis vidurkis lygus krypties neturinčiam arba jo papildiniui, t. y. kryptis visus 10 metų ta pati. Ryšiai realūs, ne atsitiktiniai.
- **Triukšmas:** neigiamų (vėliau išnykusių kainuotų) eilučių tik ~1,2 % (≈ 18 per metus). Esant nuliniam ryšiui, krypties neturinčio AUC vidurkis su tokia imtimi būtų ~0,55. Visos žymos gerokai virš šio lygio.
- **Interpretacija:** tarp kainuotų įmonių vėliau išnykusios buvo mažesnės, mažiau pelningos ir labiau volatilios. Ekonomiškai tai logiška. Bet tai reiškia, kad **kainuotų įmonių mokymo imtis jau išfiltruota pagal ateitį**. Modelis, išmokęs „dydis + pelningumas → gera grąža“, iš dalies mokosi išlikimo, ne grąžos.
- **Trūkumo indikatoriai:** `ni_g` (0,681) ir `cash_conv` (0,668) viršija ribą – jų indikatoriai **neleidžiami**. NI ≤ 0 (nuostolingos) → NaN, o nuostolingos dažniau išnyko.

### 3.4 Visos eilutės, listingas šiandien

Rezultatai beveik identiški kainų buvimo zondui, nes listingas šiandien ≈ kainų buvimas.

## 4. Pasekmės užšaldytam rinkiniui

| Pasekmė | Kiekis |
|---|---|
| Požymių su F1 žyma (lieka kandidatais, bet V6.5 ablacija AB-3 privaloma) | 55 |
| Neleidžiami trūkumo indikatoriai | 23 požymiai (21 rinkos + `ni_g`, `cash_conv`) |
| Pašalinta dėl atrankos | 0 – taisyklė F1 žymi, nešalina (užregistruota iš anksto) |

## 5. Neišspręsta

1. **Pagrindinė rizika lieka D1:** be kainų šaltinio su delistinguotomis įmonėmis C šeimos rezultatai bus iš išlikusių įmonių.
2. **Daugiamačio atrankos zondo** su V6 požymiais reikia prieš V6.5. Tai modelio mokymas, todėl reikia atskiro patvirtinimo.
3. **Verslo tikslams (A, B)** mokymo visata turi apimti ir įmones be kainų. Kainuotų įmonių rezultatai pateikiami tik kaip pogrupis.

## 6. Lentelės

### 6.1 Pažymėti požymiai (> 0,65)

| Požymis | Kainų buvimas: reikšmė | trūkumas | Listingas šiandien (visos): reikšmė | trūkumas | Listingas šiandien (su kainomis): reikšmė | trūkumas | Žymos |
|---|---|---|---|---|---|---|---|
| `ni_g` | 0,516 | 0,602 | 0,518 | 0,604 | – | 0,681 | listed_now_priced:missing |
| `roa` | 0,622 | 0,501 | 0,624 | 0,501 | 0,680 | 0,511 | listed_now_priced:value |
| `roic` | 0,617 | 0,509 | 0,618 | 0,509 | 0,684 | 0,545 | listed_now_priced:value |
| `cfo_pos_share` | 0,568 | 0,509 | 0,572 | 0,508 | 0,719 | 0,519 | listed_now_priced:value |
| `fcf_margin` | 0,551 | 0,502 | 0,556 | 0,502 | 0,665 | 0,529 | listed_now_priced:value |
| `cash_conv` | 0,538 | 0,596 | 0,538 | 0,598 | 0,536 | 0,668 | listed_now_priced:missing |
| `op_consistency` | 0,617 | 0,516 | 0,619 | 0,517 | 0,702 | 0,536 | listed_now_priced:value |
| `debt_equity` | 0,537 | 0,533 | 0,534 | 0,535 | 0,671 | 0,626 | listed_now_priced:value |
| `int_cov` | 0,619 | 0,512 | 0,619 | 0,513 | 0,720 | 0,544 | listed_now_priced:value |
| `debt_g` | 0,514 | 0,513 | 0,516 | 0,514 | 0,731 | 0,632 | listed_now_priced:value |
| `burn_to_cash` | 0,559 | 0,501 | 0,562 | 0,501 | 0,654 | 0,510 | listed_now_priced:value |
| `log_mcap` | 0,667 | – | 0,672 | – | 0,747 | – | priced_vs_unpriced:value, listed_now_all:value, listed_now_priced:value |
| `liq` | – | 0,998 | 0,744 | 0,981 | 0,744 | 0,511 | priced_vs_unpriced:missing, listed_now_all:value, listed_now_all:missing, listed_now_priced:value |
| `ret12` | – | 0,983 | 0,593 | 0,966 | 0,593 | 0,524 | priced_vs_unpriced:missing, listed_now_all:missing |
| `mom3` | – | 0,997 | 0,621 | 0,980 | 0,621 | 0,511 | priced_vs_unpriced:missing, listed_now_all:missing |
| `mom6` | – | 0,992 | 0,622 | 0,975 | 0,622 | 0,514 | priced_vs_unpriced:missing, listed_now_all:missing |
| `rs12` | – | 0,983 | 0,593 | 0,966 | 0,593 | 0,524 | priced_vs_unpriced:missing, listed_now_all:missing |
| `rs_sector12` | – | 0,971 | 0,603 | 0,954 | 0,603 | 0,520 | priced_vs_unpriced:missing, listed_now_all:missing |
| `vol12` | – | 0,992 | 0,713 | 0,975 | 0,713 | 0,514 | priced_vs_unpriced:missing, listed_now_all:value, listed_now_all:missing, listed_now_priced:value |
| `mdd12` | – | 0,994 | 0,682 | 0,977 | 0,682 | 0,515 | priced_vs_unpriced:missing, listed_now_all:value, listed_now_all:missing, listed_now_priced:value |
| `dist_low` | – | 1,000 | 0,560 | 0,982 | 0,560 | – | priced_vs_unpriced:missing, listed_now_all:missing |
| `earn_yield` | 0,566 | 0,501 | 0,570 | 0,501 | 0,665 | 0,510 | listed_now_priced:value |
| `ps_hist_pct` | – | 0,923 | 0,595 | 0,911 | 0,595 | 0,578 | priced_vs_unpriced:missing, listed_now_all:missing |
| `k8_days_since_bankruptcy` | 0,662 | 0,506 | 0,637 | 0,506 | – | 0,514 | priced_vs_unpriced:value |
| `q_rev` | 0,601 | 0,505 | 0,609 | 0,504 | 0,754 | 0,517 | listed_now_priced:value |
| `q_om` | 0,593 | 0,511 | 0,598 | 0,512 | 0,715 | 0,549 | listed_now_priced:value |
| `q_nm` | 0,600 | 0,506 | 0,603 | 0,506 | 0,668 | 0,527 | listed_now_priced:value |
| `ttm_rev` | 0,599 | 0,506 | 0,606 | 0,506 | 0,754 | 0,517 | listed_now_priced:value |
| `ttm_cfo` | 0,608 | 0,502 | 0,614 | 0,502 | 0,733 | 0,505 | listed_now_priced:value |
| `ttm_capex` | 0,582 | 0,511 | 0,587 | 0,508 | 0,733 | 0,534 | listed_now_priced:value |
| `ttm_fcf` | 0,613 | 0,511 | 0,616 | 0,509 | 0,677 | 0,545 | listed_now_priced:value |
| `ttm_sbc` | 0,561 | 0,516 | 0,568 | 0,517 | 0,720 | 0,527 | listed_now_priced:value |
| `q_cash` | 0,585 | 0,504 | 0,591 | 0,504 | 0,724 | 0,532 | listed_now_priced:value |
| `q_debt_lt` | 0,561 | 0,509 | 0,567 | 0,510 | 0,820 | 0,620 | listed_now_priced:value |
| `roe` | 0,632 | 0,517 | 0,633 | 0,518 | 0,664 | 0,564 | listed_now_priced:value |
| `op_margin` | 0,598 | 0,513 | 0,602 | 0,515 | 0,722 | 0,548 | listed_now_priced:value |
| `margin_stab_5y` | 0,611 | 0,519 | 0,613 | 0,519 | 0,736 | 0,540 | listed_now_priced:value |
| `log_public_float` | 0,616 | 0,528 | 0,623 | 0,526 | 0,768 | 0,520 | listed_now_priced:value |
| `n_quarters_hist` | 0,579 | 0,500 | 0,584 | 0,500 | 0,668 | 0,503 | listed_now_priced:value |
| `fcf_yield_3y` | – | 0,875 | 0,574 | 0,864 | 0,574 | 0,582 | priced_vs_unpriced:missing, listed_now_all:missing |
| `ps_own_hist20` | – | 0,923 | 0,602 | 0,910 | 0,602 | 0,573 | priced_vs_unpriced:missing, listed_now_all:missing |
| `idio_vol36` | – | 0,965 | 0,721 | 0,950 | 0,721 | 0,538 | priced_vs_unpriced:missing, listed_now_all:value, listed_now_all:missing, listed_now_priced:value |
| `beta36` | – | 0,965 | 0,555 | 0,950 | 0,555 | 0,538 | priced_vs_unpriced:missing, listed_now_all:missing |
| `downside_beta36` | – | 0,865 | 0,625 | 0,854 | 0,625 | 0,542 | priced_vs_unpriced:missing, listed_now_all:missing |
| `mdd36` | – | 0,965 | 0,709 | 0,950 | 0,709 | 0,538 | priced_vs_unpriced:missing, listed_now_all:value, listed_now_all:missing, listed_now_priced:value |
| `mom_12_1` | – | 0,983 | 0,582 | 0,966 | 0,582 | 0,523 | priced_vs_unpriced:missing, listed_now_all:missing |
| `mom_6_12` | – | 0,983 | 0,555 | 0,966 | 0,555 | 0,523 | priced_vs_unpriced:missing, listed_now_all:missing |
| `mom_3_6` | – | 0,983 | 0,580 | 0,966 | 0,580 | 0,523 | priced_vs_unpriced:missing, listed_now_all:missing |
| `amihud12` | – | 0,990 | 0,768 | 0,973 | 0,768 | 0,528 | priced_vs_unpriced:missing, listed_now_all:value, listed_now_all:missing, listed_now_priced:value |
| `fcf_yield_sector_pct` | – | 0,875 | 0,575 | 0,864 | 0,575 | 0,582 | priced_vs_unpriced:missing, listed_now_all:missing |
| `f4_sellers_12m` | 0,593 | 0,501 | 0,596 | 0,501 | 0,713 | 0,502 | listed_now_priced:value |
| `f4_sell_n_12m` | 0,575 | 0,501 | 0,578 | 0,501 | 0,701 | 0,502 | listed_now_priced:value |
| `f4_net_n_12m` | 0,570 | 0,501 | 0,573 | 0,501 | 0,674 | 0,502 | listed_now_priced:value |
| `f4_net_value_pf_12m` | 0,557 | 0,527 | 0,560 | 0,526 | 0,675 | 0,519 | listed_now_priced:value |
| `f4_filings_12m` | 0,566 | 0,501 | 0,572 | 0,501 | 0,709 | 0,502 | listed_now_priced:value |

### 6.2 Visi požymiai

| Požymis | Kainų buvimas: reikšmė | trūkumas | Listingas šiandien (visos): reikšmė | trūkumas | Listingas šiandien (su kainomis): reikšmė | trūkumas | Žymos |
|---|---|---|---|---|---|---|---|
| `rev_g` | 0,516 | 0,507 | 0,514 | 0,506 | 0,572 | 0,545 | – |
| `g0` | 0,528 | 0,504 | 0,527 | 0,504 | 0,581 | 0,523 | – |
| `g1` | 0,520 | 0,503 | 0,518 | 0,503 | 0,561 | 0,544 | – |
| `accel` | 0,512 | 0,504 | 0,511 | 0,504 | 0,545 | 0,543 | – |
| `rev_cagr2` | 0,513 | 0,515 | 0,513 | 0,517 | 0,576 | 0,571 | – |
| `rev_cagr3` | 0,512 | 0,525 | 0,514 | 0,527 | 0,566 | 0,588 | – |
| `gp_g` | 0,523 | 0,517 | 0,523 | 0,516 | 0,570 | 0,538 | – |
| `ebitda_g` | 0,547 | 0,530 | 0,545 | 0,531 | – | 0,625 | – |
| `ni_g` | 0,516 | 0,602 | 0,518 | 0,604 | – | 0,681 | listed_now_priced:missing |
| `fcf_margin_chg` | 0,509 | 0,506 | 0,507 | 0,507 | 0,603 | 0,550 | – |
| `rev_consistency` | 0,545 | 0,506 | 0,543 | 0,505 | 0,570 | 0,554 | – |
| `asset_g` | 0,555 | 0,513 | 0,552 | 0,512 | 0,601 | 0,523 | – |
| `rnd_g` | 0,528 | 0,527 | 0,527 | 0,528 | 0,506 | 0,542 | – |
| `gm_up` | 0,503 | 0,519 | 0,503 | 0,517 | 0,550 | 0,530 | – |
| `gm` | 0,528 | 0,520 | 0,529 | 0,517 | 0,581 | 0,534 | – |
| `gm_stab` | 0,579 | 0,519 | 0,574 | 0,517 | 0,596 | 0,530 | – |
| `opmargin_chg` | 0,520 | 0,519 | 0,518 | 0,520 | 0,590 | 0,535 | – |
| `ebitda_margin_chg` | 0,518 | 0,519 | 0,516 | 0,520 | 0,592 | 0,535 | – |
| `roa` | 0,622 | 0,501 | 0,624 | 0,501 | 0,680 | 0,511 | listed_now_priced:value |
| `roic` | 0,617 | 0,509 | 0,618 | 0,509 | 0,684 | 0,545 | listed_now_priced:value |
| `asset_turn` | 0,535 | 0,500 | 0,534 | 0,500 | 0,562 | 0,500 | – |
| `cfo_pos_share` | 0,568 | 0,509 | 0,572 | 0,508 | 0,719 | 0,519 | listed_now_priced:value |
| `fcf_margin` | 0,551 | 0,502 | 0,556 | 0,502 | 0,665 | 0,529 | listed_now_priced:value |
| `fcf_conv` | 0,507 | 0,542 | 0,509 | 0,542 | 0,607 | 0,617 | – |
| `cash_conv` | 0,538 | 0,596 | 0,538 | 0,598 | 0,536 | 0,668 | listed_now_priced:missing |
| `op_consistency` | 0,617 | 0,516 | 0,619 | 0,517 | 0,702 | 0,536 | listed_now_priced:value |
| `rnd_int` | 0,579 | 0,519 | 0,587 | 0,521 | 0,635 | 0,546 | – |
| `cash_runway_y` | 0,556 | 0,504 | 0,559 | 0,504 | 0,639 | 0,531 | – |
| `current_ratio` | 0,525 | 0,510 | 0,523 | 0,511 | 0,551 | 0,529 | – |
| `quick_ratio` | 0,510 | 0,510 | 0,510 | 0,511 | 0,532 | 0,529 | – |
| `current_ratio_chg` | 0,527 | 0,521 | 0,526 | 0,521 | 0,595 | 0,540 | – |
| `netdebt_ebitda` | 0,537 | 0,543 | 0,536 | 0,543 | 0,537 | 0,616 | – |
| `debt_equity` | 0,537 | 0,533 | 0,534 | 0,535 | 0,671 | 0,626 | listed_now_priced:value |
| `neg_equity` | 0,517 | 0,510 | 0,515 | 0,511 | 0,529 | 0,515 | – |
| `liab_assets` | 0,538 | 0,525 | 0,534 | 0,526 | 0,559 | 0,568 | – |
| `int_cov` | 0,619 | 0,512 | 0,619 | 0,513 | 0,720 | 0,544 | listed_now_priced:value |
| `debt_g` | 0,514 | 0,513 | 0,516 | 0,514 | 0,731 | 0,632 | listed_now_priced:value |
| `burn_to_cash` | 0,559 | 0,501 | 0,562 | 0,501 | 0,654 | 0,510 | listed_now_priced:value |
| `debt_due12_to_cash` | 0,509 | 0,529 | 0,509 | 0,536 | – | 0,649 | – |
| `no_debt` | 0,504 | 0,514 | 0,504 | 0,514 | 0,516 | 0,613 | – |
| `lease_to_assets` | 0,533 | 0,506 | 0,534 | 0,505 | 0,541 | 0,514 | – |
| `dilution` | 0,563 | 0,527 | 0,565 | 0,528 | 0,611 | 0,532 | – |
| `sbc_rev` | 0,570 | 0,517 | 0,573 | 0,517 | 0,611 | 0,521 | – |
| `eq_issue_assets` | 0,512 | 0,514 | 0,511 | 0,512 | 0,548 | 0,534 | – |
| `acq_int` | 0,517 | 0,542 | 0,517 | 0,542 | 0,616 | 0,583 | – |
| `conc_rev_top1` | 0,521 | 0,511 | 0,520 | 0,510 | 0,506 | 0,551 | – |
| `conc_rev_n10` | 0,521 | 0,511 | 0,517 | 0,511 | 0,509 | 0,548 | – |
| `conc_rev_named_sum` | 0,521 | 0,511 | 0,520 | 0,511 | 0,502 | 0,548 | – |
| `conc_rev_unnamed` | 0,522 | 0,511 | 0,524 | 0,510 | – | 0,525 | – |
| `conc_ar_top1` | 0,516 | 0,520 | 0,516 | 0,519 | 0,575 | 0,538 | – |
| `conc_disclosed` | 0,522 | – | 0,521 | – | 0,539 | – | – |
| `conc_no_disclosure` | 0,524 | – | 0,522 | – | 0,539 | – | – |
| `log_mcap` | 0,667 | – | 0,672 | – | 0,747 | – | priced_vs_unpriced:value, listed_now_all:value, listed_now_priced:value |
| `liq` | – | 0,998 | 0,744 | 0,981 | 0,744 | 0,511 | priced_vs_unpriced:missing, listed_now_all:value, listed_now_all:missing, listed_now_priced:value |
| `ret12` | – | 0,983 | 0,593 | 0,966 | 0,593 | 0,524 | priced_vs_unpriced:missing, listed_now_all:missing |
| `mom3` | – | 0,997 | 0,621 | 0,980 | 0,621 | 0,511 | priced_vs_unpriced:missing, listed_now_all:missing |
| `mom6` | – | 0,992 | 0,622 | 0,975 | 0,622 | 0,514 | priced_vs_unpriced:missing, listed_now_all:missing |
| `rs12` | – | 0,983 | 0,593 | 0,966 | 0,593 | 0,524 | priced_vs_unpriced:missing, listed_now_all:missing |
| `rs_sector12` | – | 0,971 | 0,603 | 0,954 | 0,603 | 0,520 | priced_vs_unpriced:missing, listed_now_all:missing |
| `vol12` | – | 0,992 | 0,713 | 0,975 | 0,713 | 0,514 | priced_vs_unpriced:missing, listed_now_all:value, listed_now_all:missing, listed_now_priced:value |
| `mdd12` | – | 0,994 | 0,682 | 0,977 | 0,682 | 0,515 | priced_vs_unpriced:missing, listed_now_all:value, listed_now_all:missing, listed_now_priced:value |
| `dist_low` | – | 1,000 | 0,560 | 0,982 | 0,560 | – | priced_vs_unpriced:missing, listed_now_all:missing |
| `ps` | 0,583 | 0,501 | 0,578 | 0,502 | 0,596 | 0,520 | – |
| `ev_sales` | 0,568 | 0,512 | 0,564 | 0,511 | 0,589 | 0,523 | – |
| `ebitda_ev` | 0,531 | 0,513 | 0,533 | 0,514 | 0,648 | 0,549 | – |
| `fcf_yield` | 0,515 | 0,501 | 0,517 | 0,501 | 0,626 | 0,510 | – |
| `bm` | 0,603 | 0,510 | 0,599 | 0,511 | 0,554 | 0,515 | – |
| `earn_yield` | 0,566 | 0,501 | 0,570 | 0,501 | 0,665 | 0,510 | listed_now_priced:value |
| `ps_hist_pct` | – | 0,923 | 0,595 | 0,911 | 0,595 | 0,578 | priced_vs_unpriced:missing, listed_now_all:missing |
| `eq_issue_mcap` | 0,512 | 0,514 | 0,512 | 0,513 | 0,543 | 0,534 | – |
| `k8_agreement_365d` | 0,564 | – | 0,564 | – | 0,590 | – | – |
| `k8_agreement_termination_365d` | 0,517 | – | 0,517 | – | 0,529 | – | – |
| `k8_bankruptcy_365d` | 0,504 | – | 0,503 | – | 0,500 | – | – |
| `k8_cyber_365d` | 0,500 | – | 0,500 | – | 0,500 | – | – |
| `k8_acquisition_completed_365d` | 0,518 | – | 0,519 | – | 0,548 | – | – |
| `k8_debt_obligation_365d` | 0,512 | – | 0,512 | – | 0,554 | – | – |
| `k8_obligation_accelerated_365d` | 0,506 | – | 0,506 | – | 0,505 | – | – |
| `k8_exit_costs_365d` | 0,510 | – | 0,510 | – | 0,525 | – | – |
| `k8_impairment_365d` | 0,503 | – | 0,503 | – | 0,510 | – | – |
| `k8_listing_deficiency_365d` | 0,528 | – | 0,528 | – | 0,531 | – | – |
| `k8_unregistered_equity_365d` | 0,533 | – | 0,532 | – | 0,567 | – | – |
| `k8_auditor_change_365d` | 0,507 | – | 0,507 | – | 0,542 | – | – |
| `k8_non_reliance_365d` | 0,506 | – | 0,506 | – | 0,512 | – | – |
| `k8_control_change_365d` | 0,505 | – | 0,505 | – | 0,525 | – | – |
| `k8_officer_change_365d` | 0,564 | – | 0,562 | – | 0,549 | – | – |
| `k8_reg_fd_365d` | 0,527 | – | 0,526 | – | 0,534 | – | – |
| `k8_other_event_365d` | 0,518 | – | 0,518 | – | 0,548 | – | – |
| `k8_negative_severe_90d` | 0,518 | – | 0,517 | – | 0,518 | – | – |
| `k8_negative_severe_365d` | 0,534 | – | 0,533 | – | 0,533 | – | – |
| `k8_negative_moderate_90d` | 0,511 | – | 0,511 | – | 0,530 | – | – |
| `k8_negative_moderate_365d` | 0,528 | – | 0,528 | – | 0,535 | – | – |
| `k8_dilutive_90d` | 0,513 | – | 0,513 | – | 0,536 | – | – |
| `k8_dilutive_365d` | 0,533 | – | 0,532 | – | 0,567 | – | – |
| `k8_positive_leaning_90d` | 0,542 | – | 0,542 | – | 0,546 | – | – |
| `k8_positive_leaning_365d` | 0,563 | – | 0,563 | – | 0,591 | – | – |
| `k8_neutral_90d` | 0,527 | – | 0,527 | – | 0,547 | – | – |
| `k8_neutral_365d` | 0,549 | – | 0,548 | – | 0,538 | – | – |
| `k8_days_since_bankruptcy` | 0,662 | 0,506 | 0,637 | 0,506 | – | 0,514 | priced_vs_unpriced:value |
| `k8_days_since_obligation_accelerated` | 0,568 | 0,513 | 0,563 | 0,509 | – | 0,539 | – |
| `k8_days_since_listing_deficiency` | 0,599 | 0,537 | 0,600 | 0,535 | 0,618 | 0,538 | – |
| `k8_days_since_auditor_change` | 0,542 | 0,521 | 0,546 | 0,521 | 0,608 | 0,591 | – |
| `k8_days_since_non_reliance` | 0,577 | 0,517 | 0,577 | 0,516 | 0,604 | 0,547 | – |
| `k8_days_since_unregistered_equity` | 0,565 | 0,570 | 0,562 | 0,569 | 0,582 | 0,594 | – |
| `k8_days_since_agreement` | 0,559 | 0,504 | 0,559 | 0,504 | 0,577 | 0,517 | – |
| `k8_agreement_abnormal` | 0,541 | – | 0,541 | – | 0,585 | – | – |
| `k8_any_3y` | 0,501 | – | 0,500 | – | 0,500 | – | – |
| `k8_total_365d` | 0,558 | – | 0,557 | – | 0,531 | – | – |
| `q_rev` | 0,601 | 0,505 | 0,609 | 0,504 | 0,754 | 0,517 | listed_now_priced:value |
| `q_rev_yoy` | 0,528 | 0,507 | 0,527 | 0,507 | 0,580 | 0,526 | – |
| `q_rev_yoy_prev` | 0,520 | 0,506 | 0,517 | 0,506 | 0,568 | 0,549 | – |
| `q_rev_accel_pp` | 0,516 | 0,506 | 0,516 | 0,506 | 0,560 | 0,549 | – |
| `q_gm` | 0,527 | 0,521 | 0,527 | 0,519 | 0,559 | 0,540 | – |
| `q_om` | 0,593 | 0,511 | 0,598 | 0,512 | 0,715 | 0,549 | listed_now_priced:value |
| `q_nm` | 0,600 | 0,506 | 0,603 | 0,506 | 0,668 | 0,527 | listed_now_priced:value |
| `q_gm_chg_pp_yoy` | 0,526 | 0,522 | 0,527 | 0,519 | 0,579 | 0,536 | – |
| `q_om_chg_pp_yoy` | 0,518 | 0,513 | 0,517 | 0,513 | 0,583 | 0,549 | – |
| `ttm_rev` | 0,599 | 0,506 | 0,606 | 0,506 | 0,754 | 0,517 | listed_now_priced:value |
| `ttm_cfo` | 0,608 | 0,502 | 0,614 | 0,502 | 0,733 | 0,505 | listed_now_priced:value |
| `ttm_capex` | 0,582 | 0,511 | 0,587 | 0,508 | 0,733 | 0,534 | listed_now_priced:value |
| `ttm_fcf` | 0,613 | 0,511 | 0,616 | 0,509 | 0,677 | 0,545 | listed_now_priced:value |
| `ttm_fcf_margin` | 0,564 | 0,514 | 0,566 | 0,512 | 0,643 | 0,550 | – |
| `ttm_sbc` | 0,561 | 0,516 | 0,568 | 0,517 | 0,720 | 0,527 | listed_now_priced:value |
| `ttm_sbc_rev` | 0,569 | 0,512 | 0,572 | 0,512 | 0,611 | 0,527 | – |
| `q_cash` | 0,585 | 0,504 | 0,591 | 0,504 | 0,724 | 0,532 | listed_now_priced:value |
| `q_debt_lt` | 0,561 | 0,509 | 0,567 | 0,510 | 0,820 | 0,620 | listed_now_priced:value |
| `q_debt_lt_chg_yoy` | 0,518 | 0,509 | 0,518 | 0,509 | – | 0,631 | – |
| `q_current_ratio` | 0,523 | 0,511 | 0,521 | 0,511 | 0,548 | 0,529 | – |
| `q_cash_runway_y` | 0,531 | 0,549 | 0,535 | 0,550 | 0,638 | 0,560 | – |
| `gp_assets` | 0,514 | 0,514 | 0,515 | 0,513 | 0,544 | 0,534 | – |
| `accruals` | 0,572 | 0,513 | 0,573 | 0,512 | 0,574 | 0,529 | – |
| `roic_proxy` | 0,643 | 0,518 | 0,639 | 0,518 | – | 0,575 | – |
| `roe` | 0,632 | 0,517 | 0,633 | 0,518 | 0,664 | 0,564 | listed_now_priced:value |
| `op_margin` | 0,598 | 0,513 | 0,602 | 0,515 | 0,722 | 0,548 | listed_now_priced:value |
| `margin_stab_5y` | 0,611 | 0,519 | 0,613 | 0,519 | 0,736 | 0,540 | listed_now_priced:value |
| `incremental_margin` | 0,527 | 0,507 | 0,528 | 0,507 | 0,586 | 0,549 | – |
| `capex_to_dep` | 0,554 | 0,508 | 0,552 | 0,506 | 0,581 | 0,557 | – |
| `fcf_minus_sbc_margin` | 0,583 | 0,505 | 0,585 | 0,506 | 0,647 | 0,542 | – |
| `dso_chg` | 0,517 | 0,524 | 0,517 | 0,524 | 0,533 | 0,567 | – |
| `dio_chg` | 0,520 | 0,539 | 0,522 | 0,540 | 0,609 | 0,553 | – |
| `deferred_rev_g` | 0,537 | 0,534 | 0,532 | 0,535 | – | 0,539 | – |
| `rpo_to_rev` | 0,563 | 0,503 | 0,563 | 0,502 | – | 0,522 | – |
| `rev_per_share_g` | 0,523 | 0,531 | 0,523 | 0,532 | 0,563 | 0,543 | – |
| `gp_per_share_g` | 0,532 | 0,530 | 0,533 | 0,529 | 0,614 | 0,537 | – |
| `rule_of_40` | 0,545 | 0,506 | 0,545 | 0,506 | 0,604 | 0,569 | – |
| `organic_g_proxy` | 0,526 | 0,524 | 0,523 | 0,526 | – | 0,622 | – |
| `rev_cagr5` | 0,514 | 0,540 | 0,515 | 0,541 | 0,532 | 0,583 | – |
| `fcf_positive` | 0,562 | 0,509 | 0,563 | 0,507 | 0,612 | 0,552 | – |
| `runway_burn_y` | 0,538 | 0,549 | 0,542 | 0,551 | 0,637 | 0,560 | – |
| `log_public_float` | 0,616 | 0,528 | 0,623 | 0,526 | 0,768 | 0,520 | listed_now_priced:value |
| `n_quarters_hist` | 0,579 | 0,500 | 0,584 | 0,500 | 0,668 | 0,503 | listed_now_priced:value |
| `ev_ebit` | – | 0,628 | – | 0,626 | – | 0,567 | – |
| `fcf_yield_3y` | – | 0,875 | 0,574 | 0,864 | 0,574 | 0,582 | priced_vs_unpriced:missing, listed_now_all:missing |
| `sh_return_yield` | – | 0,649 | – | 0,647 | – | 0,591 | – |
| `ps_own_hist20` | – | 0,923 | 0,602 | 0,910 | 0,602 | 0,573 | priced_vs_unpriced:missing, listed_now_all:missing |
| `idio_vol36` | – | 0,965 | 0,721 | 0,950 | 0,721 | 0,538 | priced_vs_unpriced:missing, listed_now_all:value, listed_now_all:missing, listed_now_priced:value |
| `beta36` | – | 0,965 | 0,555 | 0,950 | 0,555 | 0,538 | priced_vs_unpriced:missing, listed_now_all:missing |
| `downside_beta36` | – | 0,865 | 0,625 | 0,854 | 0,625 | 0,542 | priced_vs_unpriced:missing, listed_now_all:missing |
| `mdd36` | – | 0,965 | 0,709 | 0,950 | 0,709 | 0,538 | priced_vs_unpriced:missing, listed_now_all:value, listed_now_all:missing, listed_now_priced:value |
| `mom_12_1` | – | 0,983 | 0,582 | 0,966 | 0,582 | 0,523 | priced_vs_unpriced:missing, listed_now_all:missing |
| `mom_6_12` | – | 0,983 | 0,555 | 0,966 | 0,555 | 0,523 | priced_vs_unpriced:missing, listed_now_all:missing |
| `mom_3_6` | – | 0,983 | 0,580 | 0,966 | 0,580 | 0,523 | priced_vs_unpriced:missing, listed_now_all:missing |
| `amihud12` | – | 0,990 | 0,768 | 0,973 | 0,768 | 0,528 | priced_vs_unpriced:missing, listed_now_all:value, listed_now_all:missing, listed_now_priced:value |
| `ev_ebit_sector_pct` | – | 0,628 | – | 0,626 | – | 0,567 | – |
| `fcf_yield_sector_pct` | – | 0,875 | 0,575 | 0,864 | 0,575 | 0,582 | priced_vs_unpriced:missing, listed_now_all:missing |
| `growth_x_profitable` | 0,539 | 0,507 | 0,540 | 0,507 | 0,579 | 0,548 | – |
| `ev_sales_growth_adj` | 0,573 | 0,509 | 0,570 | 0,510 | 0,556 | 0,548 | – |
| `burn_x_low_runway` | 0,538 | 0,510 | 0,539 | 0,508 | 0,568 | 0,572 | – |
| `accruals_x_growth` | 0,512 | 0,506 | 0,511 | 0,506 | 0,594 | 0,551 | – |
| `nt_10k_365d` | 0,509 | – | 0,511 | – | 0,545 | – | – |
| `nt_any_365d` | 0,515 | – | 0,517 | – | 0,563 | – | – |
| `f4_buyers_12m` | 0,517 | 0,501 | 0,518 | 0,501 | 0,565 | 0,502 | – |
| `f4_sellers_12m` | 0,593 | 0,501 | 0,596 | 0,501 | 0,713 | 0,502 | listed_now_priced:value |
| `f4_buy_n_12m` | 0,517 | 0,501 | 0,518 | 0,501 | 0,566 | 0,502 | – |
| `f4_sell_n_12m` | 0,575 | 0,501 | 0,578 | 0,501 | 0,701 | 0,502 | listed_now_priced:value |
| `f4_net_n_12m` | 0,570 | 0,501 | 0,573 | 0,501 | 0,674 | 0,502 | listed_now_priced:value |
| `f4_net_value_pf_12m` | 0,557 | 0,527 | 0,560 | 0,526 | 0,675 | 0,519 | listed_now_priced:value |
| `f4_any_buy_6m` | 0,509 | 0,501 | 0,508 | 0,501 | 0,546 | 0,502 | – |
| `f4_filings_12m` | 0,566 | 0,501 | 0,572 | 0,501 | 0,709 | 0,502 | listed_now_priced:value |
