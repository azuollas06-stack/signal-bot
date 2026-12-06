# InvestAI V6.2 – PSI, struktūrinių lūžių ir koreliacijų ataskaita

**Šaltinis:** `out_v6/stage2/results.json` → `psi`, `correlation`. Kūrimo kohortos 2012–2021. Rinkos požymiai – tik kainuotos eilutės (15 390), kiti – visos (26 073).

**Iš anksto užregistruotos ribos** (`v6/profile.py`, commit `23e36a2` prieš paleidimą):

| Riba | Reikšmė |
|---|---|
| PSI intervalai | 10 kvantilių iš ankstesnių metų + atskiras „trūksta“ intervalas |
| PSI lygiai | > 0,10 – vidutinis, > 0,25 – didelis |
| Aprėpties šuolis | ≥ 20 p. p. |
| Tik po lūžio | Aprėptis iki šuolio < 10 % |
| Spearman | \|ρ\| > 0,9 – klasteris, > 0,99 – dublikatas; ≥ 500 bendrų stebėjimų |

## 1. PSI santrauka

- **Kiek požymių:** 178 požymiai su PSI. 5 FRED požymiai yra konstanta kohortoje, todėl PSI jiems neprasmingas – žr. reikšmes pagal datą Form 4 / FRED ataskaitoje.
- **Dreifo klasės:** **stabilūs 119**, vidutinis dreifas 26, **didelis dreifas 33**.
- **Kada buvo didžiausias PSI** (didelio dreifo požymiams): 2021 – 11, 2013 – 6, 2019 – 4, 2020 – 4, 2018 – 3, 2014 – 2, 2016 – 2, 2015 – 1.
- **Du PSI variantai:**
  - **visas PSI** – įskaitant trūkumo intervalą;
  - **tik reikšmių PSI** – be trūkstamų.

  Jei visas PSI didelis, o reikšmių PSI mažas, pasikeitė tik aprėptis. Pavyzdys – `lease_to_assets`: visas 5,15, reikšmių 0,009.

**Didelio dreifo priežastys (33 požymiai):**

| Priežastis | Požymiai | Vertinimas |
|---|---|---|
| Rinkos režimas (grąžos, momentum, volatilumas) | `mom3` (2,28 / 2019), `dist_low` (1,44), `mom_3_6` (1,37), `mom_6_12` (1,29), `mom6` (1,16), `ret12` (0,95 / 2019), `mom_12_1` (0,92), `vol12` (0,88 / 2020), `mdd12` (0,80 / 2020), `mdd36` (0,35), `earn_yield` (0,27) | Tikėtina – kohortos skerspjūvis kinta kartu su rinka. **Modeliuose būtina skerspjūvio normalizacija (rangai datos viduje)** arba palyginimas tik metų viduje |
| COVID atsigavimas 2021 (augimo rodikliai) | `g1` (1,23), `q_rev_yoy_prev` (1,25), `accel` (0,89), `q_rev_accel_pp` (0,86), `q_rev_yoy` (0,56), `g0` (0,56), `growth_x_profitable` (0,53), `rev_g` (0,53), `rev_per_share_g` (0,43), `ebitda_g` (0,34) | Ekonominis šokas: 2021 m. augimo bazė (2020) žema. 2021 m. kohorta augimo tikslams netipinė – rekomenduojama ablacija AB-8 (jau suplanuota) |
| Istorijos ilgis (XBRL nuo 2009–2010) | `n_quarters_hist` (1,84 / 2013), `ps_hist_pct` (1,48 / 2013), `ps_own_hist20` (1,44), `rev_cagr2` (1,26), `rev_cagr3` (0,85), `fcf_yield_3y` (0,74), `rev_cagr5` (0,64), `fcf_yield_sector_pct` (0,61), `margin_stab_5y` (0,53) | Duomenų šaltinio artefaktas ankstyvosiose kohortose (2012–2016). Reikšmių PSI daugumai < 0,25 (pvz., `rev_cagr3` 0,12, `fcf_yield_3y` 0,22) – keičiasi aprėptis, ne skirstinys |
| Apskaitos standartai | `lease_to_assets` (5,15 / 2019, ASC 842), `rpo_to_rev` (0,99 / 2018, ASC 606) | **Abu pašalinti** (E5, E4) |
| Apibrėžimo artefaktas | `downside_beta36` (11,42 / 2020) | 2018–2019 m. per mažai neigiamų SPY mėnesių – požymis išnyksta ir vėl atsiranda. Tik medžiams (R3); siūloma keisti apibrėžimą naujoje versijoje |

**Žinomi lūžiai, kurių neaptikta:**
- `deferred_rev_g` per ASC 606 (2018) – PSI 0,075, reikšmių PSI 0,127: vidutinis, ne didelis;
- `lease_to_assets` reikšmių skirstinys po 2019 m. stabilus.

**2020 m. (COVID):** didelis dreifas tik rinkos rizikos požymiuose (`vol12`, `mdd12`, `mdd36`, `downside_beta36`). Finansiniai požymiai 2020 m. – vidutinis dreifas ar stabilūs; jų lūžis matomas 2021 m.

## 2. Spearman klasteriai (|ρ| > 0,9)

- **Pagrindinė analizė:** visi požymiai, kainuotos eilutės, porinis pilnas stebėjimų rinkinys.
- **Rezultatas:** 45 poros virš ribos, **23 klasteriai**.
- **Atstovas:** didžiausia kūrimo aprėptis; lygybės atveju – ankstesnis registre.
- **Netikrinta** (< 500 stebėjimų): `k8_cyber_365d`, `k8_days_since_bankruptcy`.

**Dublikatai (|ρ| > 0,99) – pašalinti iš visų rinkinių (E7):**

| Pašalinta | Atstovas | ρ | Pastaba |
|---|---|---|---|
| `q_rev_yoy` | `g0` | 1,000 | 4.3 ketvirtinis = V3 tas pats skaičiavimas |
| `q_rev_yoy_prev` | `g1` | 1,000 | Tas pats |
| `ttm_fcf_margin` | `fcf_margin` | 1,000 | Tas pats |
| `ttm_sbc_rev` | `sbc_rev` | 1,000 | Tas pats |
| `q_current_ratio` | `current_ratio` | 1,000 | Tas pats |
| `runway_burn_y` | `burn_to_cash` | −0,996 (su `cash_runway_y` 0,995) | Naujas V6 – deginančioms praktiškai tas pats kaip esami rezervo požymiai |
| `conc_no_disclosure` | `conc_disclosed` | −1,000 | Tikslus papildinys (būsena „no_data“ beveik nėra kainuotose) |
| `eq_issue_mcap` | `eq_issue_assets` | 0,995 | |
| `k8_dilutive_365d` | `k8_unregistered_equity_365d` | 1,000 | Kategorija = vienas punktas (3.02) |

**Kiti klasteriai – nariai ne logit / parsimoniniams (R2), medžiams lieka:**
- **dydis:** `log_mcap`, `liq`, `log_public_float`, `amihud12` (|ρ| 0,91–0,96);
- **momentum:** `ret12`, `rs12`, `rs_sector12`, `mom_12_1`. `rs12` ir `ret12` sujungtose kohortose ρ = 0,938, bet **kiekvienos datos viduje rangai identiški** (SPY grąža visiems vienoda) – patvirtina 1 etapo pastabą;
- **vertinimas:** `ps`, `ev_sales`, `ev_sales_growth_adj`; `ev_ebit` ir `ev_ebit_sector_pct`; `fcf_yield_3y` ir `fcf_yield_sector_pct`; `ps_hist_pct` ir `ps_own_hist20`;
- **pelningumas:** `roa` ir `roe`; `roic` ir `roic_proxy` (0,987); `fcf_margin`, `fcf_minus_sbc_margin` (0,975); `opmargin_chg` ir `ebitda_margin_chg`; `gm` ir `q_gm`;
- **pinigų rezervas:** `cash_runway_y`, `burn_to_cash`, `q_cash_runway_y`, `fcf_positive`;
- **likvidumas:** `current_ratio` ir `quick_ratio`;
- **dydis USD:** `q_rev` ir `ttm_rev`;
- **8-K:** `k8_agreement_365d`, `k8_positive_leaning_365d`, `k8_agreement_abnormal`;
- **Form 4:** pirkėjai ir pirkimų skaičius; pardavėjai, pardavimai ir grynasis skaičius.

**Įmonės be kainų** (ne rinkos požymiai): 16 klasterių – tie patys ryšiai. Papildomai `burn_x_low_runway` patenka į pinigų rezervo klasterį.

## 3. Ką tai reiškia V6.3+ (ne sprendimai, tik pasekmės)

1. **Rinkos požymių** dreifas didelis ir susijęs su režimu. C šeimos modeliams reikia skerspjūvio rangų (datos viduje), kitaip modelis mokosi metų efektų.
2. **2021 m. kohorta** augimo požymiuose netipinė (COVID bazė). Jau suplanuota ablacija AB-8 („be 2020–2021“).
3. **Istorijos ilgio požymiai** (`rev_cagr*`, `*_3y`, `*_5y`, `ps_*_hist*`) ankstyvose kohortose dažnai trūksta. Jų trūkumas koduoja jauną įmonę – tai reikia matyti atrankos zondų kontekste.
4. Parsimoniniams modeliams iš kiekvieno klasterio lieka vienas atstovas. Galutiniai rinkiniai – `feature_set_v6.json`.

## 4. Lentelės

### 4.1 PSI pagal požymį

Stulpelis „Žinomi lūžiai“ tik nurodo, kad maksimalaus PSI ar aprėpties šuolio metai sutampa su žinomu įvykiu (2018 ASC 606, 2019 ASC 842, 2020 COVID). Tai nereiškia, kad dreifas didelis – žr. stulpelį „Dreifas“.

| Požymis | Maks. gretimų metų PSI | Metai | Maks. PSI (tik reikšmės) | Metai | Dreifas | Aprėpties šuoliai (p. p.) | Tik po lūžio | Žinomi lūžiai |
|---|---|---|---|---|---|---|---|---|
| `rev_g` | 0,528 | 2021 | 0,540 | 2021 | major | – | – | – |
| `g0` | 0,562 | 2021 | 0,581 | 2021 | major | – | – | – |
| `g1` | 1,227 | 2021 | 1,281 | 2021 | major | – | – | – |
| `accel` | 0,887 | 2021 | 0,928 | 2021 | major | – | – | – |
| `rev_cagr2` | 1,260 | 2013 | 0,237 | 2020 | major | 2013: +48 | – | COVID-19 šokas |
| `rev_cagr3` | 0,850 | 2014 | 0,118 | 2020 | major | 2013: +23, 2014: +42 | – | COVID-19 šokas |
| `gp_g` | 0,243 | 2021 | 0,493 | 2021 | moderate | – | – | – |
| `ebitda_g` | 0,336 | 2021 | 0,586 | 2021 | major | – | – | – |
| `ni_g` | 0,241 | 2021 | 0,524 | 2021 | moderate | – | – | – |
| `fcf_margin_chg` | 0,109 | 2021 | 0,101 | 2020 | moderate | – | – | COVID-19 šokas |
| `rev_consistency` | 0,236 | 2013 | 0,241 | 2013 | moderate | – | – | – |
| `asset_g` | 0,066 | 2021 | 0,062 | 2015 | stable | – | – | – |
| `rnd_g` | 0,043 | 2021 | 0,126 | 2021 | stable | – | – | – |
| `gm_up` | 0,011 | 2013 | 0,013 | 2013 | stable | – | – | – |
| `gm` | 0,011 | 2018 | 0,014 | 2018 | stable | – | – | ASC 606 (pajamų pripažinimas) |
| `gm_stab` | 0,028 | 2020 | 0,042 | 2020 | stable | – | – | COVID-19 šokas |
| `opmargin_chg` | 0,197 | 2021 | 0,249 | 2021 | moderate | – | – | – |
| `ebitda_margin_chg` | 0,155 | 2021 | 0,194 | 2021 | moderate | – | – | – |
| `roa` | 0,067 | 2020 | 0,066 | 2020 | stable | – | – | COVID-19 šokas |
| `roic` | 0,043 | 2020 | 0,058 | 2020 | stable | – | – | COVID-19 šokas |
| `asset_turn` | 0,023 | 2020 | 0,023 | 2019 | stable | – | – | ASC 842 (nuoma); COVID-19 šokas |
| `cfo_pos_share` | 0,033 | 2021 | 0,017 | 2021 | stable | – | – | – |
| `fcf_margin` | 0,067 | 2020 | 0,068 | 2020 | stable | – | – | COVID-19 šokas |
| `fcf_conv` | 0,143 | 2020 | 0,223 | 2020 | moderate | – | – | COVID-19 šokas |
| `cash_conv` | 0,137 | 2021 | 0,198 | 2021 | moderate | – | – | – |
| `op_consistency` | 0,042 | 2020 | 0,048 | 2020 | stable | – | – | COVID-19 šokas |
| `rnd_int` | 0,008 | 2014 | 0,022 | 2014 | stable | – | – | – |
| `cash_runway_y` | 0,015 | 2020 | 0,015 | 2020 | stable | – | – | COVID-19 šokas |
| `current_ratio` | 0,029 | 2020 | 0,035 | 2020 | stable | – | – | COVID-19 šokas |
| `quick_ratio` | 0,046 | 2020 | 0,056 | 2020 | stable | – | – | COVID-19 šokas |
| `current_ratio_chg` | 0,182 | 2020 | 0,226 | 2020 | moderate | – | – | COVID-19 šokas |
| `netdebt_ebitda` | 0,040 | 2020 | 0,040 | 2021 | stable | – | – | COVID-19 šokas |
| `debt_equity` | 0,024 | 2021 | 0,037 | 2021 | stable | – | – | – |
| `neg_equity` | 0,001 | 2016 | 0,000 | 2013 | stable | – | – | – |
| `liab_assets` | 0,021 | 2021 | 0,023 | 2021 | stable | – | – | – |
| `int_cov` | 0,039 | 2020 | 0,077 | 2020 | stable | – | – | COVID-19 šokas |
| `debt_g` | 0,052 | 2021 | 0,088 | 2021 | stable | – | – | – |
| `burn_to_cash` | 0,018 | 2021 | 0,018 | 2021 | stable | – | – | – |
| `debt_due12_to_cash` | 0,071 | 2013 | 0,048 | 2020 | stable | – | – | COVID-19 šokas |
| `no_debt` | 0,002 | 2021 | 0,000 | 2013 | stable | – | – | – |
| `lease_to_assets` | 5,153 | 2019 | 0,009 | 2021 | major | 2019: +82 | taip | ASC 842 (nuoma) |
| `dilution` | 0,068 | 2020 | 0,072 | 2020 | stable | – | – | COVID-19 šokas |
| `sbc_rev` | 0,013 | 2021 | 0,015 | 2021 | stable | – | – | – |
| `eq_issue_assets` | 0,009 | 2020 | 0,011 | 2020 | stable | – | – | COVID-19 šokas |
| `acq_int` | 0,025 | 2021 | 0,032 | 2021 | stable | – | – | – |
| `conc_rev_top1` | 0,119 | 2013 | 0,141 | 2018 | moderate | – | – | ASC 606 (pajamų pripažinimas) |
| `conc_rev_n10` | 0,111 | 2013 | 0,018 | 2018 | moderate | – | – | ASC 606 (pajamų pripažinimas) |
| `conc_rev_named_sum` | 0,117 | 2013 | 0,219 | 2018 | moderate | – | – | ASC 606 (pajamų pripažinimas) |
| `conc_rev_unnamed` | 0,051 | 2013 | 0,070 | 2014 | stable | – | – | – |
| `conc_ar_top1` | 0,099 | 2013 | 0,092 | 2013 | stable | – | – | – |
| `conc_disclosed` | 0,062 | 2014 | 0,062 | 2014 | stable | – | – | – |
| `conc_no_disclosure` | 0,183 | 2013 | 0,183 | 2013 | moderate | – | – | – |
| `log_mcap` | 0,020 | 2013 | 0,020 | 2013 | stable | – | – | – |
| `liq` | 0,030 | 2013 | 0,025 | 2013 | stable | – | – | – |
| `ret12` | 0,954 | 2019 | 0,977 | 2019 | major | – | – | ASC 842 (nuoma) |
| `mom3` | 2,277 | 2019 | 2,285 | 2019 | major | – | – | ASC 842 (nuoma) |
| `mom6` | 1,159 | 2018 | 1,170 | 2018 | major | – | – | ASC 606 (pajamų pripažinimas) |
| `rs12` | 0,197 | 2014 | 0,202 | 2014 | moderate | – | – | – |
| `rs_sector12` | 0,237 | 2014 | 0,260 | 2014 | moderate | – | – | – |
| `vol12` | 0,875 | 2020 | 0,880 | 2020 | major | – | – | COVID-19 šokas |
| `mdd12` | 0,796 | 2020 | 0,798 | 2020 | major | – | – | COVID-19 šokas |
| `dist_low` | 1,441 | 2019 | 1,441 | 2019 | major | – | – | ASC 842 (nuoma) |
| `ps` | 0,099 | 2013 | 0,098 | 2013 | stable | – | – | – |
| `ev_sales` | 0,095 | 2013 | 0,094 | 2013 | stable | – | – | – |
| `ebitda_ev` | 0,158 | 2013 | 0,188 | 2013 | moderate | – | – | – |
| `fcf_yield` | 0,081 | 2018 | 0,075 | 2018 | stable | – | – | ASC 606 (pajamų pripažinimas) |
| `bm` | 0,133 | 2013 | 0,134 | 2013 | moderate | – | – | – |
| `earn_yield` | 0,270 | 2018 | 0,270 | 2018 | major | – | – | ASC 606 (pajamų pripažinimas) |
| `ps_hist_pct` | 1,484 | 2013 | 0,711 | 2013 | major | 2013: +42 | – | – |
| `eq_issue_mcap` | 0,016 | 2021 | 0,022 | 2021 | stable | – | – | – |
| `k8_agreement_365d` | 0,027 | 2020 | 0,027 | 2020 | stable | – | – | COVID-19 šokas |
| `k8_agreement_termination_365d` | 0,009 | 2021 | 0,009 | 2021 | stable | – | – | – |
| `k8_bankruptcy_365d` | 0,000 | 2013 | 0,000 | 2013 | stable | – | – | – |
| `k8_cyber_365d` | 0,000 | 2013 | 0,000 | 2013 | stable | – | – | – |
| `k8_acquisition_completed_365d` | 0,012 | 2021 | 0,012 | 2021 | stable | – | – | – |
| `k8_debt_obligation_365d` | 0,039 | 2020 | 0,039 | 2020 | stable | – | – | COVID-19 šokas |
| `k8_obligation_accelerated_365d` | 0,000 | 2013 | 0,000 | 2013 | stable | – | – | – |
| `k8_exit_costs_365d` | 0,000 | 2013 | 0,000 | 2013 | stable | – | – | – |
| `k8_impairment_365d` | 0,000 | 2013 | 0,000 | 2013 | stable | – | – | – |
| `k8_listing_deficiency_365d` | 0,000 | 2013 | 0,000 | 2013 | stable | – | – | – |
| `k8_unregistered_equity_365d` | 0,013 | 2020 | 0,013 | 2020 | stable | – | – | COVID-19 šokas |
| `k8_auditor_change_365d` | 0,000 | 2013 | 0,000 | 2013 | stable | – | – | – |
| `k8_non_reliance_365d` | 0,000 | 2013 | 0,000 | 2013 | stable | – | – | – |
| `k8_control_change_365d` | 0,000 | 2013 | 0,000 | 2013 | stable | – | – | – |
| `k8_officer_change_365d` | 0,011 | 2016 | 0,011 | 2016 | stable | – | – | – |
| `k8_reg_fd_365d` | 0,027 | 2020 | 0,027 | 2020 | stable | – | – | COVID-19 šokas |
| `k8_other_event_365d` | 0,068 | 2020 | 0,068 | 2020 | stable | – | – | COVID-19 šokas |
| `k8_negative_severe_90d` | 0,000 | 2013 | 0,000 | 2013 | stable | – | – | – |
| `k8_negative_severe_365d` | 0,006 | 2021 | 0,006 | 2021 | stable | – | – | – |
| `k8_negative_moderate_90d` | 0,000 | 2013 | 0,000 | 2013 | stable | – | – | – |
| `k8_negative_moderate_365d` | 0,007 | 2016 | 0,007 | 2016 | stable | – | – | – |
| `k8_dilutive_90d` | 0,000 | 2013 | 0,000 | 2013 | stable | – | – | – |
| `k8_dilutive_365d` | 0,013 | 2020 | 0,013 | 2020 | stable | – | – | COVID-19 šokas |
| `k8_positive_leaning_90d` | 0,005 | 2018 | 0,005 | 2018 | stable | – | – | ASC 606 (pajamų pripažinimas) |
| `k8_positive_leaning_365d` | 0,023 | 2021 | 0,023 | 2021 | stable | – | – | – |
| `k8_neutral_90d` | 0,005 | 2018 | 0,005 | 2018 | stable | – | – | ASC 606 (pajamų pripažinimas) |
| `k8_neutral_365d` | 0,053 | 2020 | 0,053 | 2020 | stable | – | – | COVID-19 šokas |
| `k8_days_since_bankruptcy` | 0,022 | 2021 | 1,152 | 2021 | stable | – | – | – |
| `k8_days_since_obligation_accelerated` | 0,023 | 2014 | 0,186 | 2014 | stable | – | – | – |
| `k8_days_since_listing_deficiency` | 0,055 | 2013 | 0,172 | 2013 | stable | – | – | – |
| `k8_days_since_auditor_change` | 0,056 | 2013 | 0,164 | 2013 | stable | – | – | – |
| `k8_days_since_non_reliance` | 0,069 | 2014 | 0,269 | 2014 | stable | – | – | – |
| `k8_days_since_unregistered_equity` | 0,026 | 2020 | 0,044 | 2013 | stable | – | – | COVID-19 šokas |
| `k8_days_since_agreement` | 0,035 | 2020 | 0,035 | 2020 | stable | – | – | COVID-19 šokas |
| `k8_agreement_abnormal` | 0,049 | 2020 | 0,049 | 2020 | stable | – | – | COVID-19 šokas |
| `k8_any_3y` | 0,001 | 2013 | 0,001 | 2013 | stable | – | – | – |
| `k8_total_365d` | 0,057 | 2020 | 0,057 | 2020 | stable | – | – | COVID-19 šokas |
| `q_rev` | 0,024 | 2018 | 0,009 | 2018 | stable | – | – | ASC 606 (pajamų pripažinimas) |
| `q_rev_yoy` | 0,565 | 2021 | 0,592 | 2021 | major | – | – | – |
| `q_rev_yoy_prev` | 1,249 | 2021 | 1,335 | 2021 | major | – | – | – |
| `q_rev_accel_pp` | 0,857 | 2021 | 0,918 | 2021 | major | – | – | – |
| `q_gm` | 0,016 | 2018 | 0,025 | 2018 | stable | – | – | ASC 606 (pajamų pripažinimas) |
| `q_om` | 0,020 | 2015 | 0,024 | 2015 | stable | – | – | – |
| `q_nm` | 0,040 | 2018 | 0,033 | 2018 | stable | – | – | ASC 606 (pajamų pripažinimas) |
| `q_gm_chg_pp_yoy` | 0,029 | 2017 | 0,053 | 2017 | stable | – | – | – |
| `q_om_chg_pp_yoy` | 0,054 | 2020 | 0,068 | 2020 | stable | – | – | COVID-19 šokas |
| `ttm_rev` | 0,030 | 2018 | 0,007 | 2020 | stable | – | – | ASC 606 (pajamų pripažinimas); COVID-19 šokas |
| `ttm_cfo` | 0,022 | 2021 | 0,021 | 2021 | stable | – | – | – |
| `ttm_capex` | 0,010 | 2020 | 0,009 | 2020 | stable | – | – | COVID-19 šokas |
| `ttm_fcf` | 0,017 | 2020 | 0,017 | 2021 | stable | – | – | COVID-19 šokas |
| `ttm_fcf_margin` | 0,064 | 2020 | 0,076 | 2020 | stable | – | – | COVID-19 šokas |
| `ttm_sbc` | 0,017 | 2021 | 0,018 | 2021 | stable | – | – | – |
| `ttm_sbc_rev` | 0,012 | 2018 | 0,014 | 2021 | stable | – | – | ASC 606 (pajamų pripažinimas) |
| `q_cash` | 0,061 | 2020 | 0,062 | 2020 | stable | – | – | COVID-19 šokas |
| `q_debt_lt` | 0,011 | 2020 | 0,018 | 2020 | stable | – | – | COVID-19 šokas |
| `q_debt_lt_chg_yoy` | 0,041 | 2021 | 0,081 | 2021 | stable | – | – | – |
| `q_current_ratio` | 0,030 | 2020 | 0,036 | 2020 | stable | – | – | COVID-19 šokas |
| `q_cash_runway_y` | 0,030 | 2020 | 0,114 | 2020 | stable | – | – | COVID-19 šokas |
| `gp_assets` | 0,023 | 2020 | 0,043 | 2020 | stable | – | – | COVID-19 šokas |
| `accruals` | 0,155 | 2021 | 0,138 | 2021 | moderate | – | – | – |
| `roic_proxy` | 0,025 | 2021 | 0,112 | 2021 | stable | – | – | – |
| `roe` | 0,092 | 2021 | 0,101 | 2021 | stable | – | – | – |
| `op_margin` | 0,040 | 2020 | 0,050 | 2020 | stable | – | – | COVID-19 šokas |
| `margin_stab_5y` | 0,530 | 2015 | 0,165 | 2013 | major | 2015: +34 | – | – |
| `incremental_margin` | 0,243 | 2021 | 0,064 | 2020 | moderate | 2021: +23 | – | COVID-19 šokas |
| `capex_to_dep` | 0,040 | 2020 | 0,046 | 2020 | stable | – | – | COVID-19 šokas |
| `fcf_minus_sbc_margin` | 0,056 | 2020 | 0,073 | 2020 | stable | – | – | COVID-19 šokas |
| `dso_chg` | 0,046 | 2018 | 0,056 | 2016 | stable | – | – | ASC 606 (pajamų pripažinimas) |
| `dio_chg` | 0,038 | 2018 | 0,053 | 2021 | stable | – | – | ASC 606 (pajamų pripažinimas) |
| `deferred_rev_g` | 0,075 | 2018 | 0,127 | 2018 | stable | – | – | ASC 606 (pajamų pripažinimas) |
| `rpo_to_rev` | 0,991 | 2018 | 0,056 | 2020 | major | – | – | ASC 606 (pajamų pripažinimas); COVID-19 šokas |
| `rev_per_share_g` | 0,432 | 2021 | 0,470 | 2021 | major | – | – | – |
| `gp_per_share_g` | 0,222 | 2021 | 0,464 | 2021 | moderate | – | – | – |
| `rule_of_40` | 0,225 | 2021 | 0,280 | 2021 | moderate | – | – | – |
| `organic_g_proxy` | 0,145 | 2021 | 0,560 | 2021 | moderate | – | – | – |
| `rev_cagr5` | 0,636 | 2016 | 0,149 | 2014 | major | 2016: +37 | – | – |
| `fcf_positive` | 0,009 | 2021 | 0,010 | 2021 | stable | – | – | – |
| `runway_burn_y` | 0,024 | 2020 | 0,091 | 2020 | stable | – | – | COVID-19 šokas |
| `log_public_float` | 0,025 | 2021 | 0,013 | 2014 | stable | – | – | – |
| `n_quarters_hist` | 1,844 | 2013 | 1,845 | 2013 | major | – | – | – |
| `ev_ebit` | 0,067 | 2013 | 0,234 | 2013 | stable | – | – | – |
| `fcf_yield_3y` | 0,744 | 2013 | 0,221 | 2013 | major | 2013: +37 | – | – |
| `sh_return_yield` | 0,062 | 2018 | 0,204 | 2018 | stable | – | – | ASC 606 (pajamų pripažinimas) |
| `ps_own_hist20` | 1,436 | 2013 | 0,669 | 2013 | major | 2013: +42 | – | – |
| `idio_vol36` | 0,204 | 2020 | 0,215 | 2020 | moderate | – | – | COVID-19 šokas |
| `beta36` | 0,086 | 2020 | 0,089 | 2020 | stable | – | – | COVID-19 šokas |
| `downside_beta36` | 11,424 | 2020 | 0,109 | 2014 | major | 2018: -91, 2020: +95 | – | ASC 606 (pajamų pripažinimas); COVID-19 šokas |
| `mdd36` | 0,345 | 2020 | 0,365 | 2020 | major | – | – | COVID-19 šokas |
| `mom_12_1` | 0,918 | 2014 | 0,954 | 2014 | major | – | – | – |
| `mom_6_12` | 1,290 | 2021 | 1,315 | 2020 | major | – | – | COVID-19 šokas |
| `mom_3_6` | 1,372 | 2016 | 1,414 | 2016 | major | – | – | – |
| `amihud12` | 0,091 | 2021 | 0,090 | 2021 | stable | – | – | – |
| `ev_ebit_sector_pct` | 0,006 | 2020 | 0,004 | 2013 | stable | – | – | COVID-19 šokas |
| `fcf_yield_sector_pct` | 0,608 | 2013 | 0,001 | 2013 | major | 2013: +37 | – | – |
| `growth_x_profitable` | 0,529 | 2021 | 0,548 | 2021 | major | – | – | – |
| `ev_sales_growth_adj` | 0,101 | 2018 | 0,093 | 2013 | moderate | – | – | ASC 606 (pajamų pripažinimas) |
| `burn_x_low_runway` | 0,014 | 2020 | 0,014 | 2020 | stable | – | – | COVID-19 šokas |
| `accruals_x_growth` | 0,188 | 2021 | 0,177 | 2021 | moderate | – | – | – |
| `nt_10k_365d` | 0,000 | 2013 | 0,000 | 2013 | stable | – | – | – |
| `nt_any_365d` | 0,000 | 2013 | 0,000 | 2013 | stable | – | – | – |
| `f4_buyers_12m` | 0,088 | 2021 | 0,089 | 2021 | stable | – | – | – |
| `f4_sellers_12m` | 0,034 | 2021 | 0,034 | 2021 | stable | – | – | – |
| `f4_buy_n_12m` | 0,072 | 2021 | 0,072 | 2021 | stable | – | – | – |
| `f4_sell_n_12m` | 0,039 | 2015 | 0,039 | 2015 | stable | – | – | – |
| `f4_net_n_12m` | 0,076 | 2021 | 0,076 | 2021 | stable | – | – | – |
| `f4_net_value_pf_12m` | 0,104 | 2021 | 0,090 | 2021 | moderate | – | – | – |
| `f4_any_buy_6m` | 0,059 | 2016 | 0,059 | 2016 | stable | – | – | – |
| `f4_filings_12m` | 0,011 | 2018 | 0,011 | 2018 | stable | – | – | ASC 606 (pajamų pripažinimas) |

### 4.2 Klasteriai

| Atstovas | Nariai | Dublikatai (|ρ| > 0,99) | Poros (ρ) |
|---|---|---|---|
| `burn_to_cash` | `cash_runway_y`, `burn_to_cash`, `q_cash_runway_y`, `fcf_positive`, `runway_burn_y` | `runway_burn_y` | cash_runway_y–burn_to_cash: -0,943; cash_runway_y–q_cash_runway_y: 0,915; cash_runway_y–runway_burn_y: 0,995; burn_to_cash–q_cash_runway_y: -0,917; burn_to_cash–fcf_positive: -0,985; burn_to_cash–runway_burn_y: -0,996; q_cash_runway_y–runway_burn_y: 0,924 |
| `conc_disclosed` | `conc_disclosed`, `conc_no_disclosure` | `conc_no_disclosure` | conc_disclosed–conc_no_disclosure: -1,000 |
| `current_ratio` | `current_ratio`, `quick_ratio`, `q_current_ratio` | `q_current_ratio` | current_ratio–quick_ratio: 0,914; current_ratio–q_current_ratio: 1,000; quick_ratio–q_current_ratio: 0,914 |
| `eq_issue_assets` | `eq_issue_assets`, `eq_issue_mcap` | `eq_issue_mcap` | eq_issue_assets–eq_issue_mcap: 0,995 |
| `ev_ebit` | `ev_ebit`, `ev_ebit_sector_pct` | – | ev_ebit–ev_ebit_sector_pct: 0,902 |
| `f4_buyers_12m` | `f4_buyers_12m`, `f4_buy_n_12m` | – | f4_buyers_12m–f4_buy_n_12m: 0,975 |
| `f4_sellers_12m` | `f4_sellers_12m`, `f4_sell_n_12m`, `f4_net_n_12m` | – | f4_sellers_12m–f4_sell_n_12m: 0,904; f4_sell_n_12m–f4_net_n_12m: -0,935 |
| `fcf_margin` | `fcf_margin`, `ttm_fcf_margin`, `fcf_minus_sbc_margin` | `ttm_fcf_margin` | fcf_margin–ttm_fcf_margin: 1,000; fcf_margin–fcf_minus_sbc_margin: 0,975; ttm_fcf_margin–fcf_minus_sbc_margin: 0,974 |
| `fcf_yield_3y` | `fcf_yield_3y`, `fcf_yield_sector_pct` | – | fcf_yield_3y–fcf_yield_sector_pct: 0,943 |
| `g0` | `g0`, `q_rev_yoy` | `q_rev_yoy` | g0–q_rev_yoy: 1,000 |
| `g1` | `g1`, `q_rev_yoy_prev` | `q_rev_yoy_prev` | g1–q_rev_yoy_prev: 1,000 |
| `k8_agreement_365d` | `k8_agreement_365d`, `k8_positive_leaning_365d`, `k8_agreement_abnormal` | – | k8_agreement_365d–k8_positive_leaning_365d: 0,978; k8_agreement_365d–k8_agreement_abnormal: 0,903 |
| `k8_unregistered_equity_365d` | `k8_unregistered_equity_365d`, `k8_dilutive_365d` | `k8_dilutive_365d` | k8_unregistered_equity_365d–k8_dilutive_365d: 1,000 |
| `log_mcap` | `log_mcap`, `liq`, `log_public_float`, `amihud12` | – | log_mcap–liq: 0,934; log_mcap–log_public_float: 0,950; log_mcap–amihud12: -0,953; liq–log_public_float: 0,911; liq–amihud12: -0,959; log_public_float–amihud12: -0,953 |
| `opmargin_chg` | `opmargin_chg`, `ebitda_margin_chg` | – | opmargin_chg–ebitda_margin_chg: 0,968 |
| `ps` | `ps`, `ev_sales`, `ev_sales_growth_adj` | – | ps–ev_sales: 0,950; ps–ev_sales_growth_adj: 0,908; ev_sales–ev_sales_growth_adj: 0,961 |
| `ps_hist_pct` | `ps_hist_pct`, `ps_own_hist20` | – | ps_hist_pct–ps_own_hist20: 0,958 |
| `q_gm` | `gm`, `q_gm` | – | gm–q_gm: 0,955 |
| `q_rev` | `q_rev`, `ttm_rev` | – | q_rev–ttm_rev: 0,986 |
| `ret12` | `ret12`, `rs12`, `rs_sector12`, `mom_12_1` | – | ret12–rs12: 0,938; ret12–mom_12_1: 0,952; rs12–rs_sector12: 0,955; rs12–mom_12_1: 0,922 |
| `roa` | `roa`, `roe` | – | roa–roe: 0,909 |
| `roic` | `roic`, `roic_proxy` | – | roic–roic_proxy: 0,987 |
| `sbc_rev` | `sbc_rev`, `ttm_sbc_rev` | `ttm_sbc_rev` | sbc_rev–ttm_sbc_rev: 1,000 |

Be kainų (ne rinkos požymiai):

| Atstovas | Nariai |
|---|---|
| `burn_to_cash` | cash_runway_y, burn_to_cash, q_cash_runway_y, fcf_positive, runway_burn_y, burn_x_low_runway |
| `conc_disclosed` | conc_disclosed, conc_no_disclosure |
| `current_ratio` | current_ratio, quick_ratio, q_current_ratio |
| `f4_buyers_12m` | f4_buyers_12m, f4_buy_n_12m |
| `f4_sellers_12m` | f4_sellers_12m, f4_sell_n_12m |
| `fcf_margin` | fcf_margin, ttm_fcf_margin, fcf_minus_sbc_margin |
| `g0` | g0, q_rev_yoy |
| `g1` | g1, q_rev_yoy_prev |
| `k8_agreement_365d` | k8_agreement_365d, k8_positive_leaning_365d |
| `k8_unregistered_equity_365d` | k8_unregistered_equity_365d, k8_dilutive_365d |
| `opmargin_chg` | opmargin_chg, ebitda_margin_chg |
| `q_gm` | gm, q_gm |
| `q_rev` | q_rev, ttm_rev |
| `roa` | roa, roe |
| `roic` | roic, roic_proxy |
| `sbc_rev` | sbc_rev, ttm_sbc_rev |

Netikrinta (per mažai stebėjimų): k8_cyber_365d, k8_days_since_bankruptcy
