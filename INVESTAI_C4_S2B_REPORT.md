# INVESTAI C4 – S2 variantas B: įgyvendinimo ataskaita

- **Data:** 2026-12-11.
- **Šaka:** `investai-c4-impl`.
- **Požymių versija:** `pit_clean_v3`.
- **Leidimas:** „S2 Variant B Implementation Authorization“ (2026-12-11 12:26) – tik įgyvendinimas, testai, dokumentacija ir PIT patikra.
- **Ko nedaryta:** rinkinio, mokymo, prognozių, S9, H1, E3 / E4, registracijos nėra.

**Susiję dokumentai:**
- semantika ir kilmė – `INVESTAI_C4_S2B_SEMANTICS.md`;
- aprėptis – `INVESTAI_C4_S2B_COVERAGE_REPORT.md`;
- sprendimų registras – `INVESTAI_C4_OWNER_DECISIONS.md`.

## 1. Būsena

**✅ Įgyvendinta, ištestuota, PIT patikra PASS** (paleidimas 48773822498). Variantas B – pagrindinė semantika šešiems požymiams. Griežta A (`__strictA`) ir V6.2 (`__v62sem`) – jautrumo variantai. Šie požymiai **nelaikomi prognozuojančiais ar patvirtintais**.

## 2. Formulių pakeitimai (šeši požymiai)

Formulės pačios nekeistos. Keičiama tik tai, kaip traktuojami neprivalomi komponentai, ir kurie komponentai privalomi.

| Požymis | Privalomi | Neprivalomi (B) | Pokytis, palyginti su V6.2 |
|---|---|---|---|
| `cash_runway_y` | cfo, capex, cash | sti | sti: 0 tik jei niekada nepateikta |
| `netdebt_ebitda` | opinc, D&A, cash; EBITDA > 0 | debt, debt_cur, st_borrow, sti | cash dabar privalomas |
| `roic` | opinc, equity, cash; investuotas kapitalas > 0 | debt, debt_cur, st_borrow, sti | equity ir cash dabar privalomi |
| `debt_equity` | equity > 0 | debt, debt_cur, st_borrow | Visa skola = 0 tik su įrodymais (V6.2 – NaN) |
| `no_debt` | balanso inkaras (tik išvedant 0) | debt, debt_cur, st_borrow | Kaip `debt_equity` |
| `debt_due12_to_cash` | debt_due_12m, cash | sti | sti: 0 tik jei niekada nepateikta |

## 3. Komponentų taisyklės

| Būsena | Kada | Reikšmė |
|---|---|---|
| `reported_value` | `known()`: vėliausia reikšmė su `filed ≤ t`, `end ≤ t`, ≤ 500 d. | Reikšmė |
| `explicit_zero` | Ta pati, reikšmė = 0 | 0 |
| `never_reported_zero` | Iki t nėra jokio registruoto ar alternatyvaus fakto (bet kuris vienetas, galiojantis ar ne); yra balanso inkaras; yra faktų ≤ t; visai nulinei skolai – nėra nenulinio skolos įrodymo | 0 + įrodymų įrašas `__b_evidence` |
| `missing_unknown` | `reported_le_t_not_current`, `unit_mismatch`, `invalid_or_unverified_fact`, `alternative_concept_reported`, `debt_evidence_elsewhere`, `no_balance_sheet_anchor` | Požymis → NaN |

Konceptų sąrašai ir formulės – `INVESTAI_C4_S2B_SEMANTICS.md` 3–4 sk. ir registre (`s2_variant_b`).

## 4. Aprėptis: A ir B (`ok` eilutės: 24 666)

| Požymis | A ne NaN | B ne NaN | Pokytis | Išvestas 0 | Aiškus 0 | B NaN: nežinoma / iš jų anksčiau pateikta |
|---|---|---|---|---|---|---|
| `roic` | 285 (1,2 %) | 5 468 (22,2 %) | +21,0 p. p. | 5 183 | 669 | 14 298 / 6 005 |
| `netdebt_ebitda` | 250 (1,0 %) | 4 572 (18,5 %) | +17,5 p. p. | 4 322 | 555 | 10 279 / 4 355 |
| `debt_equity` | 1 667 (6,8 %) | 7 946 (32,2 %) | +25,5 p. p. | 6 279 | 800 | 14 804 / 5 166 |
| `no_debt` | 1 774 (7,2 %) | 8 736 (35,4 %) | +28,2 p. p. | 6 962 | 887 | 15 930 / 5 548 |
| `debt_due12_to_cash` | 1 857 (7,5 %) | 7 600 (30,8 %) | +23,3 p. p. | 5 743 | 193 | 2 111 / 879 |
| `cash_runway_y` | 5 814 (23,6 %) | 16 003 (64,9 %) | +41,3 p. p. | 10 189 | 478 | 4 671 / 2 013 |

**Pagal metus ir įmones** – `INVESTAI_C4_S2B_COVERAGE_REPORT.md` 3–4 sk. ir `out_c4/s2b_coverage_by_company.csv`. Aprėptis tarp metų stabili; jokia įmonė neturi daugiau kaip 10 eilučių su išvestu 0.

**Pastebėjimai:**
- **Didžioji dalis B reikšmių remiasi bent vienu išvestu 0** (dažniausiai `sti` – dauguma įmonių neturi trumpalaikių investicijų).
- **Dažniausia NaN priežastis** – `alternative_concept_reported` (skola ar investicijos pažymėtos kitu konceptu). Tai konservatyvu, kaip reikalauja 4 taisyklė.
- **Alternatyvių konceptų sąrašas** lemia aprėptį. Jis sudarytas iš semantikos, **ne** pagal rezultatus.

## 5. Išvestų nulių įrodymų kokybė

| Patikra (visos 26 073 eilutės) | Rezultatas |
|---|---|
| Kiekvienas išvestas 0 turi teisingą įrodymų įrašą (nėra faktų ≤ t, yra inkaras, faktų ≤ t > 0, skolos įrodymų patikra) | ✅ 0 pažeidimų |
| Įrodymų keliai A (Python) = B (pandas) | ✅ 0 skirtumų |
| Ateities faktai (vėlai pateikti, ateities laikotarpio) nekeičia įrodymų ar reikšmių | ✅ (kiekvienas testas) |
| B reikšmė, kai V6.2 = NaN (visa skola – išvestas 0, nėra skolos įrodymų) | `debt_equity` 910, `no_debt` 979 eilučių (aprašomoji) |

## 6. PIT patikra (paleidimas 48773822498)

- **Šaltinis:** `c4src-8117020d609b-3b32ffff696c`. SEC 2026-12-11 failai (`Last-Modified` 05:52 GMT) – nauja diena; v2 patikra naudojo 2026-12-10 failą.

| Reikalavimas | Rezultatas |
|---|---|
| Abu keliai sutampa tiksliai (faktai, požymiai, įrodymai, sąveikos, įvykiai) | ✅ |
| Patikrintos visos 26 073 kūrimo eilutės | ✅ |
| Nė vieno fakto su `filed > t` (kilmė) | ✅ 0 |
| Kiekvienas išvestas 0 turi įrodymų įrašą | ✅ 0 pažeidimų |
| Trūkstama ir 0 atskirti (`explicit_zero` / `never_reported_zero` / `missing_unknown`; be įrodymų → NaN) | ✅ |
| V6.3 etiketės nepakito | ✅ 40 760 / 40 760 |
| Nesusiję požymiai nepakito (kiekviena eilutė palyginta su `semantics="A"`) | ✅ 0 pokyčių |
| `__strictA` = v2 griežta | ✅ 0 |
| Invariantai A ≠ NaN ⇒ B = A; B, V6.2 ≠ NaN ⇒ B = V6.2 | ✅ 0 / 0 |
| S2-A invariantas (griežta = V6.2 arba NaN) | ✅ 0 |
| Modelio požymiai nepriklauso nuo kapitalizacijos | ✅ |
| **`pit_double_verification_pass`** | **✅ TRUE** |

### Nukrypimas – 6 paleidimas (48766061645)

- Vartas `strict_invariant_ok` **nepraėjo** (1 889 eilutės).
- **Priežastis – patikros kodo klaida, ne duomenų:** S2-A invariantas šešiems požymiams buvo tikrinamas pagrindiniame (B) stulpelyje, o ne `__strictA`.
- **Įrodymas:** 7 paleidime B reikšmių, kai V6.2 = NaN, yra 910 + 979 = **1 889** – lygiai tiek pat. Visi kiti 6 paleidimo vartai praėjo.
- **Pataisyta** (`64b421f`): tikrinamas `__strictA` stulpelis, pridėti skaičiai pagal požymį ir testas, kuris aptinka ir tikrą pažeidimą. Patikrinimas nesusilpnintas.

## 7. Testai

| Rinkinys | Skaičius | Turinys |
|---|---|---|
| `tests/test_c4_semantics_b.py` (naujas) | 147 | Savininko 15 scenarijų kiekvienam iš šešių požymių atskirai, integracija, patikros logika |
| `tests/test_c4_strict.py` | 31 | Griežtos A tvarkos šešiems požymiams perkeltos į `__strictA` (tos pačios patikros), versija → v3 |
| `tests/test_c4_dataset.py` | 5 | S2-A invariantas – `__strictA`; pridėti B invariantai ir būsenų stulpeliai |
| **Visas rinkinys** | **572 passed** | Lokaliai ir CI (`out_c4/pytest.txt`); 0 nepavykusių |

**15 scenarijų** (kiekvienas eina per `run()`, kuris įrodo, kad ateities faktai visiems susijusiems konceptams nieko nekeičia):

| # | Scenarijus | Testas |
|---|---|---|
| 1 | Aiškus 0 | `test_explicit_zero_stays_zero_and_equals_strict_A` |
| 2 | Teigiama reikšmė | `test_positive_reported_value` |
| 3 | Niekada nepateiktas | `test_never_reported_optional_is_inferred_zero_with_evidence` |
| 4 | Anksčiau pateiktas, dabar trūksta | `test_previously_reported_now_missing_is_nan` |
| 5 | Trūksta privalomo | `test_missing_mandatory_component_is_nan`, `test_missing_cash_is_nan_even_if_sti_never_reported` |
| 6 | Dviprasmis konceptas | `test_ambiguous_mapping_alternative_concept_is_nan` |
| 7 | Alternatyvus registruotas konceptas | `test_registered_alternative_concept_maps_to_component` |
| 8 | Vieneto neatitikimas | `test_unit_mismatch_is_nan` |
| 9 | Vėlai pateikti faktai | `test_late_filed_fact_invisible` |
| 10 | Ateities laikotarpio faktai | `test_future_period_fact_invisible` |
| 11 | Pataisymas iki t | `test_restated_before_t_uses_latest` |
| 12 | Pataisymas po t | `test_restated_after_t_ignored` |
| 13 | Dubliuoti konceptai | `test_duplicate_registered_concepts_not_double_counted` |
| 14 | Nepilnas šaltinis | `test_unverified_fact_for_component_is_nan`, `test_no_balance_sheet_anchor_no_inferred_zero` |
| 15 | Regresija prieš A | Kiekviename `run()`; `test_c4_strict.py` |

**Papildomi testai:**
- skolos grupės apsauga – su palūkanomis ir be jų; aiškus palūkanų 0 nėra įrodymas;
- įrodymų keliai A ir B „netvarkingoje“ įmonėje;
- trijų semantikų stulpeliai ir registras;
- be įrodymų → NaN;
- patikros invarianto logika.

## 8. Užšaldyti artefaktai ir Git

| Elementas | Būklė |
|---|---|
| Užšaldyti SHA (`v6.h1_e3 sha`) | ✅ OK prieš ir po |
| `main` | `56969ff` (nekeistas) |
| H1 | `out_v6/h1`, `work_h1` neegzistuoja; užantspauduotų failų neatverta |
| Pakeitimų apimtis | Tik C4 failai ir `INVESTAI_HANDOFF.md` (C4 nuoroda) |
| Commit'ai | `d524fe6` (B įgyvendinimas), `6b9363c` (6 paleidimo rezultatai – vartas nepraėjo), `64b421f` (patikros pataisa), `3608e0b` (7 paleidimas – PASS), šios ataskaitos commit'as |

**Pakeistų artefaktų SHA-256** (pirmi 16 simbolių):

| Failas | SHA-256 |
|---|---|
| `v7_pit_clean/feature_registry.json` | `252d10533e3bb767` |
| `v7_pit_clean/semantics_b.py` | `33dba8d449ca5589` |
| `v7_pit_clean/build.py` | `dd8406f8df511753` |
| `v7_pit_clean/strict.py` | `d10529825bf9a735` (nekeistas) |
| `v7_pit_clean/verify.py` | `a7fb66d09f9d9c0b` |
| `v7_pit_clean/dataset.py` | `b5a8efd8aaa52043` |
| `v7_pit_clean/registry.py` | `1b9b5c9a2048750f` |
| `out_c4/pit_verification_summary.json` | `d507b6006172b234` |
| `out_c4/s2b_coverage_by_company.csv` | `45b18d6365f0b4ab` |

## 9. Likę apribojimai

1. **Alternatyvių konceptų sąrašas baigtinis.** Įmonės nuosavi (extension) ir nesąraše esantys konceptai gali lemti klaidingą išvestą 0, ypač daliniam (pvz., tik `st_borrow`) atvejui, kur palūkanų apsauga netaikoma.
2. **Visa istorija iki t:** anksčiau grąžinta skola → NaN (konservatyvu).
3. **Aprėptis vis dar ribota** (`roic` 22 %, `netdebt_ebitda` 19 %). Tai pasirinktų taisyklių pasekmė, ne klaida.
4. **SEC failai gyvi** (6–7 paleidimai – 2026-12-11 failas). Archyvas vis dar nesukurtas (S1).
5. **Kodas jau paruoštas, bet dar nevykdytas:** S8 vertinimo adapteris (q12 C2 tik pagal p10) – prieš vertinimą.

## 10. Rekomendacija

| Etapas | GO / NO-GO |
|---|---|
| S2-B įgyvendinimas | ✅ **Baigta** |
| 2 – C4 registracija | **GO paruošti juodraštį, gavus jūsų leidimą**: semantikos sprendimai (S2-A / S2-B, S3–S13) išspręsti, kodas užfiksuotas (registro SHA `252d1053…`) |
| 3 – SEC archyvas | **NO-GO** iki Drive vietos patikros, `RCLONE_CONF` paslapties ir leidimo |
| 4 – rinkinys ir tolesni etapai | **NO-GO** |
