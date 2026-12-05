# InvestAI V5 – duomenų kokybė (1 etapas: duomenų pagrindas)

Paleidimas: 2026-12-05T04:33:02+00:00 · duomenų versija `v5s1-27989f662964bbed` · kodas `2c7b8b3` · būsena **ok**

## 1. Raw / processed atskyrimas ir kilmė

- Raw failai nekeičiami: kitas turinys → nauja versija (vardas su SHA-256), sena lieka. Manifestas: `data_v5/raw_manifest.json` (šaltinis, URL be raktų, gavimo ir publikavimo data, identifikatorius, SHA-256, dydis, licencija, ar užšifruota).
- Processed rinkiniai: `data_v5/processed_lineage.json` (įvestys, transformacija, parametrai, commit, SHA-256). Kiekvienas atsekamas iki raw.
- SEC raw šio paleidimo SHA-256 (pradžia): {'companyfacts': '066a1798bbe4973a', 'submissions': 'd111d7c2786d9712', 'tickers': 'a64333df6113dcea'}

## 2. SEC 8-K įvykiai

Pranešimų (8-K ir 8-K/A) tinkamoms įmonėms: **1251441**. PIT: įvykis žinomas nuo pateikimo datos; apsauga patikrino, kad požymiai nepasikeičia nupjovus vėlesnius pranešimus.

| Metai | Pranešimų | Pataisymų | Su punktais | Tinkamų įmonių | Turėjo ≥ 1 8-K |
|---|---|---|---|---|---|
| 2011 | 51001 | 2100 | 100,0 % | – | – |
| 2012 | 53769 | 1497 | 100,0 % | 3089 | 99,3 % |
| 2013 | 56483 | 1590 | 100,0 % | 3081 | 99,2 % |
| 2014 | 58044 | 1530 | 100,0 % | 3211 | 99,4 % |
| 2015 | 59241 | 1524 | 100,0 % | 3378 | 99,4 % |
| 2016 | 57222 | 1291 | 100,0 % | 3370 | 99,4 % |
| 2017 | 57053 | 1747 | 100,0 % | 3234 | 99,4 % |
| 2018 | 55453 | 1306 | 100,0 % | 3227 | 99,5 % |
| 2019 | 54793 | 1304 | 100,0 % | 3289 | 99,3 % |
| 2020 | 60125 | 1316 | 100,0 % | 3290 | 99,5 % |
| 2021 | 61125 | 1425 | 100,0 % | 3464 | 99,3 % |
| 2022 | 57230 | 1372 | 100,0 % | 4120 | 98,5 % |
| 2023 | 58880 | 1371 | 100,0 % | 3810 | 99,5 % |
| 2024 | 55193 | 1205 | 100,0 % | 3496 | 99,7 % |
| 2025 | 51469 | 1071 | 100,0 % | 3371 | 99,0 % |
| 2026 | 44245 | 933 | 100,0 % | – | – |

**Kategorijos (visi metai):**

| Kategorija | Punktai | Vaidmuo | Pranešimų |
|---|---|---|---|
| agreement | 1.01 | katalizatorius | 176058 |
| agreement_termination | 1.02 | raudona vėliava | 17034 |
| mna | 2.01, 5.01 | katalizatorius | 25993 |
| earnings | 2.02 | rutina | 340471 |
| debt_financing | 2.03 | finansavimas | 58806 |
| equity_issuance | 3.02 | finansavimas | 32449 |
| distress | 1.03, 2.04, 3.01 | raudona vėliava | 20552 |
| accounting_flag | 4.01, 4.02 | raudona vėliava | 12336 |
| restatement | 4.02 | raudona vėliava | 3692 |
| auditor_change | 4.01 | raudona vėliava | 8694 |
| restructuring_impairment | 2.05, 2.06 | raudona vėliava | 8014 |
| management_change | 5.02 | valdymas | 211581 |
| cyber | 1.05 | raudona vėliava | 73 |
| governance | 3.03, 5.03, 5.05, 5.07, 5.08 | valdymas | 115821 |
| disclosure | 7.01, 8.01 | katalizatorius | 510312 |

Nežinomi punktų kodai: nėra.
Ribos: punktas rodo tik įvykio tipą, ne turinį ar svarbą (pvz., 5.02 apima ir rutininius atlyginimų pakeitimus).

## 3. Klientų koncentracija ir skolų grąžinimo grafikas (companyfacts, nedimensiniai faktai)

Tinkamų įmonės-metų (listinguota metų pabaigoje, viešoji dalis ≥ 30 mln. $): **47430**. Dalis = turėjo bent vieną šios šeimos faktą 10-K / 10-Q, pateiktuose tais metais.

| Metai | Tinkamų | customer_concentration | debt_maturity | lease_maturity | purchase_obligations |
|---|---|---|---|---|---|
| 2012 | 3089 | 8,5 % | 31,7 % | 0,0 % | 7,3 % |
| 2013 | 3081 | 11,8 % | 44,2 % | 0,0 % | 11,1 % |
| 2014 | 3211 | 8,0 % | 44,4 % | 0,0 % | 12,0 % |
| 2015 | 3378 | 6,2 % | 44,2 % | 0,0 % | 12,6 % |
| 2016 | 3370 | 5,2 % | 44,0 % | 0,0 % | 12,7 % |
| 2017 | 3234 | 4,7 % | 43,9 % | 0,1 % | 13,0 % |
| 2018 | 3227 | 4,8 % | 44,3 % | 0,7 % | 13,3 % |
| 2019 | 3289 | 4,5 % | 43,8 % | 77,4 % | 13,7 % |
| 2020 | 3290 | 4,4 % | 44,8 % | 85,1 % | 14,1 % |
| 2021 | 3464 | 3,9 % | 42,7 % | 83,9 % | 13,8 % |
| 2022 | 4120 | 1,7 % | 39,0 % | 82,0 % | 13,4 % |
| 2023 | 3810 | 1,4 % | 40,1 % | 84,4 % | 14,8 % |
| 2024 | 3496 | 1,4 % | 42,4 % | 87,5 % | 18,0 % |
| 2025 | 3371 | 1,2 % | 43,0 % | 87,5 % | 20,6 % |

| Dydis (viešoji dalis) | Tinkamų | customer_concentration | debt_maturity | lease_maturity | purchase_obligations |
|---|---|---|---|---|---|
| < 300 mln. | 15824 | 5,0 % | 27,6 % | 37,2 % | 8,0 % |
| 0,3–2 mlrd. | 15801 | 4,9 % | 40,0 % | 42,6 % | 13,7 % |
| > 2 mlrd. | 15796 | 4,0 % | 59,3 % | 52,3 % | 19,3 % |

**Rasta V3/V4 klaida:** įmonių be kainų tinkamumas V3 tikrintas su viešosios dalies amžiumi ≤ 500 d. Kalendorinių metų įmonėms gruodžio 31 d. naujausia žinoma viešoji dalis yra ~549 d. senumo (birželio 30 d., paskelbta kitų metų 10-K). Tokios įmonės be kainų V3/V4 buvo praleistos (įmonėms su kainomis tai netaikyta – jų kapitalizacija iš kainos × akcijų). Šiame audite 81,5 % tinkamų įmonės-metų turi viešosios dalies amžių > 500 d. V5 naudoja ≤ 600 d. V3/V4 rezultatai nekeičiami; poveikis aprašytas ataskaitoje.

Dažniausios žymos: customer_concentration: ConcentrationRiskPercentage1 (1475), ConcentrationRiskCreditRiskFinancialInstrumentMaximumExposure (379), EntityWideRevenueMajorCustomerPercentage (301), EntityWideRevenueMajorCustomerAmount (82), ConcentrationRiskPercentage (78); debt_maturity: LongTermDebtMaturitiesRepaymentsOfPrincipalInYearTwo (18554), LongTermDebtMaturitiesRepaymentsOfPrincipalInYearThree (18284), LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths (17687), LongTermDebtMaturitiesRepaymentsOfPrincipalInYearFour (17539), LongTermDebtMaturitiesRepaymentsOfPrincipalInYearFive (15948), LongTermDebtMaturitiesRepaymentsOfPrincipalAfterYearFive (13212), LongTermDebtMaturitiesRepaymentsOfPrincipalRemainderOfFiscalYear (4276), LongTermDebtMaturitiesRepaymentsOfPrincipalInNextRollingTwelveMonths (566); lease_maturity: LesseeOperatingLeaseLiabilityPaymentsDue (20499), LesseeOperatingLeaseLiabilityPaymentsDueYearTwo (20009), LesseeOperatingLeaseLiabilityPaymentsDueYearThree (19676), LesseeOperatingLeaseLiabilityPaymentsDueYearFour (19069), LesseeOperatingLeaseLiabilityPaymentsDueYearFive (17662), LesseeOperatingLeaseLiabilityPaymentsDueNextTwelveMonths (17654), LesseeOperatingLeaseLiabilityPaymentsDueAfterYearFive (16630), LesseeOperatingLeaseLiabilityPaymentsDueNextRollingTwelveMonths (951); purchase_obligations: PurchaseObligation (3328), PurchaseObligationDueInNextTwelveMonths (2326), UnrecordedUnconditionalPurchaseObligationBalanceSheetAmount (2138), PurchaseObligationDueInSecondYear (1775), PurchaseObligationDueInThirdYear (1626), UnrecordedUnconditionalPurchaseObligationBalanceOnFirstAnniversary (1501), PurchaseObligationDueInFourthYear (1367), UnrecordedUnconditionalPurchaseObligationBalanceOnSecondAnniversary (1271)

## 4. Dimensiniai duomenys (SEC Financial Statement and Notes)

Rinkinys: `https://www.sec.gov/files/dera/data/financial-statement-notes-data-sets/2025q1_notes.zip`. Periodines ataskaitas pateikė 5088 įmonių, iš jų mūsų visatoje 3264.
- Klientų koncentracija su klientų dimensija: **38,3 %** visatos įmonių
- Bet kokia koncentracijos žyma: 48,7 %; be dimensijų: 0,4 %
- Skolų grąžinimo grafikas: 44,8 %
- Dimensijų pavyzdžiai: ['ConcentrationRiskByBenchmark=RevenueFromContractWithCustomer;ConcentrationRiskByType=CustomerConcentrationRisk;MajorCustomers=CustomerA;', 'ConcentrationRiskByBenchmark=RevenueFromContractWithCustomer;ConcentrationRiskByType=CustomerConcentrationRisk;MajorCustomers=CustomerA;', 'ConcentrationRiskByBenchmark=AccountsReceivable;ConcentrationRiskByType=CustomerConcentrationRisk;MajorCustomers=TopCustomerOne;', 'ConcentrationRiskByBenchmark=AccountsReceivable;ConcentrationRiskByType=CustomerConcentrationRisk;MajorCustomers=TopCustomerOne;', 'ConcentrationRiskByBenchmark=SalesRevenueNet;ConcentrationRiskByType=CustomerConcentrationRisk;MajorCustomers=Bloomberg;']

## 5. EODHD (išbrauktų įmonių kainos)

**Tickerių sujungimas** (taisyklė `v5/eodhd_stitch_rule.json`, užregistruota prieš paleidimą): dviprasmiškų 1312, sujungta 114. Aprėptis prieš sujungimą 56,3 %. Nesujungimo priežastys: persidengia: 1159, kainos šuolis: 18, tarpas: 10, istorija baigiasi: 5, trūksta metų pabaigos kainų: 4, lange nėra kainų: 2

Simbolių sąrašai (paprastosios akcijos): aktyvių 17504, išbrauktų 33458. ID mapping įrašų: 110615 (su CIK – 46561). Užklausų panaudota: 6474.

**Išbrauktos tinkamos įmonės: 3816. Patvirtinta pagal CIK ir su kainomis visais tinkamais metais bei iki išbraukimo: 2264 → aprėptis 59,3 %** (įmonės-metai: 63,6 %).

**Sprendimas pagal patvirtintus slenksčius (≥ 90 % tęsti, 80–90 % analizė, < 80 % sustoti): sustoti.**

Susiejimo būsenos: confirmed_cik: 2306, ambiguous_cik: 1198, not_found: 134, confirmed_cik_stitched: 114, probable_name: 49, ambiguous_name: 15. Tik `confirmed_cik` (vienintelis CIK atitikmuo) skaičiuojamas; `probable_name` ir dviprasmiški – ne.

Kainų patikros nesėkmių priežastys: istorija baigiasi gerokai prieš SEC išbraukimą: 74, trūksta metų pabaigos kainų: 71, nėra kainų: 11

| Išėjimo tipas (SEC) | Įmonių | Patvirtinta su kainomis |
|---|---|---|
| acquired | 2398 | 1764 (73,6 %) |
| bankrupt | 407 | 91 (22,4 %) |
| delisted_other | 764 | 251 (32,9 %) |
| unknown | 40 | 10 (25,0 %) |
| went_private | 207 | 148 (71,5 %) |

Aktyvių įmonių imtis: aprėptis 98,7 %. Visos visatos susiejimas: {'confirmed_cik': 4675, 'ambiguous_cik': 2387, 'not_found': 224, 'probable_name': 52, 'ambiguous_name': 16}.
Palyginimas su Yahoo (koreguotos mėnesinės grąžos 2015–2024): {'status': 'ok', 'symbols': 140, 'median_abs_monthly_return_diff': 0.0, 'share_corr_ge_0_99': 0.9857, 'min_corr': 0.9894}.
Splitai / dividendai (imtis 30 išbrauktų): endpoint'ai atsakė 30 / 30, turėjo įrašų 10 / 18.

Atsisiuntimas: {"status": "neatsisiųsta – sprendimas: sustoti"}

## 6. Apsaugos

- ✅ 8-K požymiai nenaudoja vėliau pateiktų pranešimų (filing_date ≤ t)
- ✅ dviprasmiški atitikmenys nelaikomi patvirtintais
- ✅ raw failai nepakeisti (SHA-256)
- ✅ visi processed rinkiniai atsekami iki raw
- ✅ processed rinkiniai deterministiniai (tos pačios įvestys → ta pati SHA-256)
- ✅ manifestuose nėra API raktų
- ✅ licencijuoti EODHD duomenys saugomi tik užšifruoti
