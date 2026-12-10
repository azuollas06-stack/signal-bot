# INVESTAI V7 – pasirengimo atnaujinimas (po PIT užterštumo radinių)

- **Data:** 2026-12-10.
- **Papildo:** `INVESTAI_V7_IMPLEMENTATION_READINESS.md`.
- **Statusas:** snapshot'as nevykdomas, niekas nebalinama, nemokoma.

## 1. Pagrindinis pakeitimas

**V7.1 negali remtis E2 modeliu taip, lyg jo PIT vientisumas būtų patvirtintas.**
- E2 XGBoost mokytas su `eq_issue_assets` (13,5 % g12 mokymo eilučių užteršta) ir `n_quarters_hist`.
- Perspektyviniame snapshot'e ateities faktų nebus. Užterštos reikšmės virs NaN, o XGBoost NaN šiems požymiams neapmokytas (`out_audit/c1_model_equivalence*.json`).
- **Išvada:** E2 snapshot'o balai būtų **įvesties poslinkio** būsenoje – ne ta pati užduotis, kuriai modelis mokytas.

## 2. Trys snapshot'ų tipai (privaloma atskirti)

| Tipas | Modelis | Požymiai | Paskirtis | Ar galima vadinti validacija |
|---|---|---|---|---|
| **A. Istorinis tiriamasis** | E2 (užšaldytas) | Užšaldytas V6.2 kodas su faktais ≤ t (natūraliai be ateities faktų) | Dokumentuoti, ką E2 duotų realiu laiku | **Ne** – tik aprašomasis; balai paveikti įvesties poslinkio. Žymėti „su žinomu PIT nutekėjimu mokyme“ |
| **B. PIT-švarus tyrimo** | C4 modelis (dar nėra) | `pit_clean_v1` | Perspektyvinė C4 validacija | Taip, jei C4 registruotas ir mokytas **prieš** snapshot'o datą |
| **C. Produkcijos kandidatas** | – | – | – | Ne anksčiau nei C4 + perspektyvinis įrodymas + D1 + licencijos |

**2026-12-31 kohorta:**
- B tipui C4 modelio nėra, todėl realistiškai galimas tik **A tipas** (aiškiai pažymėtas).
- Kitas variantas – praleisti 2026 kohortą ir pradėti B nuo 2027-12-31.
- **Savininko sprendimas.**

## 3. Pasirengimo būklė

| Elementas | Būklė | Blokatorius |
|---|---|---|
| Snapshot'o duomenų kontraktas | Specifikuotas (`INVESTAI_V7_IMPLEMENTATION_READINESS.md` 2.1) | Pridėti lauką `snapshot_type` (A / B / C) |
| Užšaldyto modelio nuorodos | E2 manifestas `dc6eee5f…` | Tik A tipui |
| PIT taisyklės | Dvigubas skaičiavimas + **griežtas apkarpymas** + kilmė (`INVESTAI_CLEAN_PIT_PIPELINE_SPEC.md` 2.4) | Įgyvendinti A tipui (užšaldytam kodui) |
| Požymių manifestas | E2 `feature_lists.json` (A); `pit_clean_v1` (B – nėra) | C4 |
| SHA manifestas | Specifikuotas | – |
| Išvesties schema | Specifikuota | `snapshot_type`, `pit_contamination_note` |
| Atkuriamumas | Dvi kopijos; **SEC bulk archyvavimas** | Archyvavimo vieta – savininko sprendimas |
| Audito žurnalas | Git commit + laiko žyma + SHA | – |
| Licencijos | SEC – vidiniam tyrimui; Yahoo (eilučių atranka) – asmeninis | Komerciniam naudojimui – legal review |
| D1 | Snapshot'ui nereikalingas; grąžų įvertinimui – būtinas | D1 vartai |
| Istorinė validacija (V7.4) | Specifikuota | C4 + D1 |

## 4. Rekomendacija

1. **2026-12-31:**
   - jei vykdyti – tik **A tipas**, aiškiai pažymėtas, be validacijos teiginių;
   - kitu atveju – praleisti.
2. B tipo pirmasis snapshot'as – po C4 registracijos ir mokymo, ne anksčiau 2027-12-31.
3. Jokio C tipo, kol nėra perspektyvinio B įrodymo, D1 ir licencijų sprendimo.
