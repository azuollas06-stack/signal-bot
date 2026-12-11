# INVESTAI C4 – S2 variantas B: šešių sudėtinių požymių semantika ir PIT kilmė

- **Data:** 2026-12-11.
- **Šaka:** `investai-c4-impl`.
- **Požymių versija:** `pit_clean_v3`.
- **Kodas:** `v7_pit_clean/semantics_b.py`. **Testai:** `tests/test_c4_semantics_b.py`.
- **Savininko sprendimas (2026-12-11):** variantas B – **pagrindinė** semantika šešiems požymiams: `roic`, `netdebt_ebitda`, `debt_equity`, `no_debt`, `debt_due12_to_cash`, `cash_runway_y`.
- Šie požymiai **nėra laikomi prognozuojančiais ar patvirtintais**. Tai tik duomenų semantika.

## 1. Trys semantikos versijos

| Versija | Stulpelis | Paskirtis |
|---|---|---|
| **B (pagrindinė, savininko pasirinkta)** | `<požymis>` | Neprivalomas komponentas = 0 tik su įrodymais, kad jis niekada nepateiktas iki t |
| A (griežta, jautrumo) | `<požymis>__strictA` | Bet kuri trūkstama įvestis → NaN (v2 pagrindinė, nepakeista) |
| V6.2 (jautrumo) | `<požymis>__v62sem` | Užšaldyta: trūkstama dalis → 0 |

**Kiti požymiai nekeisti:**
- capex, D&A, atsargos ir kitos griežtos A taisyklės lieka;
- `burn_to_cash`, `quick_ratio`, `fcf_*`, sąveikos – kaip v2.

Tai tikrina patikra (5 sk.): visi kiti požymiai identiški v2.

## 2. Taisyklės (savininko 1–5) ir jų įgyvendinimas

| Taisyklė | Įgyvendinimas |
|---|---|
| **1. Privalomi komponentai** turi būti žinomi t metu, kitaip NaN | Užšaldyta `known()`: vėliausia reikšmė su `filed ≤ t` ir `end ≤ t`, ne senesnė nei 500 d. Būsena `nan_mandatory_missing:<komponentas>` |
| **2. Niekada nepateiktas neprivalomas komponentas = 0** tik jei visos sąlygos įvykdytos | `never_reported_zero` tik kai: (a) **nė vieno** registruoto ar alternatyvaus koncepto fakto su `filed ≤ t` ir `end ≤ t` – bet kuris vienetas, galiojantis ar ne; (b) yra **balanso inkaras** t metu (`cash`, `equity` arba `assets` žinomi); (c) įmonės šaltinyje yra faktų ≤ t; (d) skolai, kai **visos trys** dalys būtų nulinės, – iki t nėra **nenulinio** skolos įrodymo (3 sk.) |
| **3. Anksčiau pateiktas, dabar trūksta** → NaN | `missing_unknown` / `reported_le_t_not_current` (pvz., paskutinė reikšmė > 500 d. senumo arba pateikta ne periodinėje ataskaitoje) |
| **4. Neaišku** → NaN | `missing_unknown` su priežastimi: `unit_mismatch`, `invalid_or_unverified_fact`, `alternative_concept_reported`, `debt_evidence_elsewhere`, `no_balance_sheet_anchor` |
| **5. Aiškus 0** lieka 0 | `explicit_zero` (atskirai nuo `never_reported_zero`) |

**Būsenos:** `reported_value`, `explicit_zero`, `never_reported_zero`, `missing_unknown`. `not_applicable` – nė viena iš šešių formulių to nenumato, todėl neišvedamas.

## 3. Komponentai ir konceptai

**Registruoti konceptai** = užšaldyti `v3.xbrl.INSTANT` (su V4–V6 plėtiniais). **Alternatyvūs konceptai** – patvirtintas sąrašas (`OPTIONAL` kode ir registre). Bet kuris alternatyvaus koncepto faktas iki t reiškia, kad elementas galbūt pateiktas kitaip, todėl 0 neišvedamas.

| Komponentas | Registruoti | Alternatyvūs (bet kuris faktas ≤ t → `missing_unknown`) |
|---|---|---|
| `sti` (trumpalaikės investicijos) | ShortTermInvestments, MarketableSecuritiesCurrent, AvailableForSaleSecuritiesDebtSecuritiesCurrent | AvailableForSaleSecuritiesCurrent, HeldToMaturitySecuritiesCurrent, TradingSecuritiesCurrent, MarketableSecurities, OtherShortTermInvestments, CertificatesOfDepositAtCarryingValue, AvailableForSaleSecuritiesDebtSecurities, ShortTermInvestmentsFairValueDisclosure |
| `debt` (ilgalaikė skola) | LongTermDebt, LongTermDebtNoncurrent | LongTermNotesPayable, NotesPayable, SeniorNotes, ConvertibleNotesPayable, ConvertibleDebtNoncurrent, ConvertibleLongTermNotesPayable, SecuredDebt, UnsecuredDebt, LongTermLoansPayable, LoansPayable, OtherLongTermDebtNoncurrent, OtherLongTermDebt, LongTermDebtAndCapitalLeaseObligations, …IncludingCurrentMaturities, DebtLongtermAndShorttermCombinedAmount, LongTermLineOfCredit, SubordinatedDebt, NotesPayableRelatedPartiesClassifiedNoncurrent, LongTermDebtFairValue |
| `debt_cur` (einamoji ilgalaikės skolos dalis) | LongTermDebtCurrent, DebtCurrent | LongTermDebtAndCapitalLeaseObligationsCurrent, ConvertibleNotesPayableCurrent, NotesPayableCurrent, LoansPayableCurrent, OtherLongTermDebtCurrent, SecuredDebtCurrent, UnsecuredDebtCurrent, ConvertibleDebtCurrent, NotesPayableRelatedPartiesClassifiedCurrent |
| `st_borrow` (trumpalaikės paskolos) | ShortTermBorrowings | CommercialPaper, LinesOfCreditCurrent, LineOfCredit, ShortTermBankLoansAndNotesPayable, BankOverdrafts, ShortTermNonBankLoansAndNotesPayable, OtherShortTermBorrowings, ShortTermDebtWeightedAverageInterestRate |

**Skolos grupės įrodymai.** Taikoma tik kai visos trys skolos dalys būtų išvestos kaip 0; įskaitomos tik nenulinės reikšmės ≤ t:
- palūkanos – InterestExpense, InterestExpenseDebt, InterestExpenseNonoperating, InterestPaid, InterestPaidNet;
- skolos išleidimas ir grąžinimas – ProceedsFrom… / RepaymentsOf… (LongTermDebt, Debt, ShortTermDebt, LinesOfCredit, ConvertibleDebt), ProceedsFromRepaymentsOf… (ShortTermDebt, Debt);
- kiti – DebtInstrumentFaceAmount, LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths.

Nuomos (lease) įsipareigojimai į skolą neįtraukti, kaip ir užšaldytoje formulėje.

## 4. Formulės (užšaldytos; keičiama tik neprivalomų komponentų semantika)

| Požymis | Privalomi | Neprivalomi | Formulė |
|---|---|---|---|
| `cash_runway_y` | cfo, capex (griežti, nekeisti), cash | sti | FCF < 0: min(10, (cash + sti) / −FCF); FCF ≥ 0: 10 |
| `netdebt_ebitda` | opinc, D&A (griežtas), cash; EBITDA > 0 | debt, debt_cur, st_borrow, sti | (debt + debt_cur + st_borrow − cash − sti) / EBITDA |
| `roic` | opinc, equity, cash; investuotas kapitalas > 0 | debt, debt_cur, st_borrow, sti | opinc × 0,79 / (equity + skola − cash − sti) |
| `debt_equity` | equity > 0 | debt, debt_cur, st_borrow | skola / equity |
| `no_debt` | balanso inkaras (cash, equity arba assets) – tik jei 0 išvedamas | debt, debt_cur, st_borrow | 1, jei skola ≤ 0, kitaip 0 |
| `debt_due12_to_cash` | debt_due_12m, cash | sti | cash + sti > 0: min(50, due / (cash + sti)); ≤ 0: 50 |

**Pakeitimai, palyginti su V6.2 formule:**
- `netdebt_ebitda` ir `roic` dabar reikalauja `cash`, o `roic` – ir `equity` (V6.2 jų trūkumą laikydavo 0);
- dalių suma skaičiuojama tik kai **kiekviena** dalis yra `reported_value`, `explicit_zero` arba `never_reported_zero`.

**Invariantai** (testuojami ir tikrinami patikroje):
- A ≠ NaN ⇒ B = A;
- B ≠ NaN ir V6.2 ≠ NaN ⇒ B = V6.2.

## 5. PIT kilmė (provenance)

| Elementas | Kaip užtikrinama |
|---|---|
| Komponentų reikšmės | Iš C4 PIT serijų (`asof_cf` → užšaldytas serijų kūrėjas) per užšaldytą `known()` |
| Įrodymai „niekada nepateikta“ | Iš **žaliųjų** companyfacts faktų su `filed ≤ t` **ir** `end ≤ t`. Faktai be datos neįskaitomi, nes jų žinomumo t metu nustatyti negalima |
| Du nepriklausomi keliai | `evidence_a` (gryna Python, `bisect`) ir `evidence_b` (pandas, `searchsorted`). Kiekvienoje eilutėje turi sutapti |
| Įrodymų įrašas kiekvienam išvestam 0 | `__b_evidence` (JSON): inkaras (`cash@data`), faktų ≤ t skaičius, išvesti komponentai, patikrintų konceptų skaičius, skolos įrodymų patikra |
| Mašininės būsenos | `__b_comp_<sti/debt/debt_cur/st_borrow>`, `__b_reason_<…>`, `__b_status_<požymis>` (`value` / `nan_mandatory_missing:<x>` / `nan_optional_unknown:<x>` / `nan_formula:<x>` / `nan_no_evidence`) |
| Be įrodymų | Iškvietus be žaliųjų faktų, šeši B požymiai = NaN (`nan_no_evidence`), ne 0 |
| Patikros vartai | `s2b_evidence_identical_A_B`, `s2b_invariants_ok`, `s2b_inferred_zero_evidence_ok`, `s2b_strictA_regression_ok`, `unaffected_features_unchanged`, `labels_unchanged` |

## 6. Apribojimai

1. **Alternatyvių konceptų sąrašas baigtinis.** Jei įmonė skolą žymi konceptu, kurio sąraše nėra, ir niekada nežymi registruotų konceptų bei skolos įrodymų (palūkanų ir pan.), 0 gali būti išvestas klaidingai. Palūkanų apsauga sumažina šią riziką `no_debt` ir pilnai nulinei skolai, bet ne dalinei (pvz., tik `st_borrow`).
2. **„Anksčiau pateiktas“ apima visą istoriją iki t.** Įmonė, kuri prieš 5 metus grąžino skolą ir nebežymi jos, gaus NaN (konservatyvu, 3 taisyklė).
3. **`known()` 500 d. langas** – užšaldytas „dabartinio laikotarpio“ apibrėžimas; nekeistas.
4. **Įmonės nuosavi (extension) konceptai** (ne us-gaap) į įrodymus neįtraukti, kaip ir užšaldytame serijų kūrėjuje.
