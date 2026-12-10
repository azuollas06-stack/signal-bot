# INVESTAI C4 – perdavimas savininkui (2026-12-10, atnaujinta po įgyvendinimo)

- **Šakos:**
  - `investai-c4-impl` – įgyvendinimas ir patikra (iš `investai-c4-pit-audit`).
  - `investai-c4-pit-audit` – ankstesnis auditas.
- Tik nauji failai ir C4 dokumentai. `main` neliestas. Jokio mokymo, prognozių, H1, E3 / E4.

## Būklė

1. **C4 požymių kelias `pit_clean_v1` įgyvendintas:** 115 / 115 požymių. Registras su visais laukais. 23 nauji testai.
2. **Dviguba PIT patikra – PASS:**
   - kelias A = kelias B visiems 115 požymių × 26 073 kūrimo eilutėms;
   - 0 kilmės pažeidimų.
3. **V6.3 etiketės** sutampa 40 760 / 40 760 (perskaičiuota užšaldyta logika su dabartiniais SEC duomenimis).
4. **Nauja svarbi išvada.** V6.2 nutekėjimas apima **visus 79** faktų modelio požymius, ne 2. Priežastis – užšaldytas TTM kūrėjas priskiria tik einamojo YTD pateikimo datą (`mb_data.py` 115–122). Ankstesnis V6.5b poveikio įvertinimas (AUC Δ ≈ −0,001) per siauras. E1 / E2 / V6.5b lieka užšaldyti, bet žymimi kaip turintys platesnį nutekėjimą.
5. **Archyvas nesukurtas** – reikia privačios saugyklos.
6. **42 požymiai** laukia semantikos ar šaltinio sprendimo (16 – „trūksta → 0“; 26 – 8-K).

## Dokumentai

| Failas | Turinys |
|---|---|
| `INVESTAI_C4_IMPLEMENTATION_REPORT.md` | Architektūra, apribojimai, D1 lapas, Worker kontrolinis sąrašas |
| `INVESTAI_C4_FEATURE_REGISTRY.md` | 115 požymių |
| `INVESTAI_C4_PIT_VERIFICATION_REPORT.md` | Patikra ir V6.2 palyginimas |
| `INVESTAI_C4_SOURCE_ARCHIVE_MANIFEST.md` | SHA ir archyvo procedūra |
| `INVESTAI_C4_LABEL_RECONCILIATION.md` | Etikečių suderinimas |
| `INVESTAI_C4_FINAL_PREREGISTRATION_DRAFT.md` | Galutinės registracijos juodraštis |

**Duomenys:**
- `out_c4/pit_verification_summary.json`;
- `out_c4/parts/*.json`;
- `out_c4/source_manifest.json` (kopija `v7_pit_clean/source_manifest.json`);
- `out_c4/d1_manual_review_worksheet.csv` (74 įmonės).

## Sprendimai jums (prieš duomenų rinkinio kūrimą)

1. **Archyvas:** kur privati nekintama saugykla (jūsų paskyra; jokių pirkimų be leidimo).
2. **16 požymių semantika:** C4 griežta (trūksta → NaN) kaip pagrindinė ir užšaldyta kaip jautrumo – rekomenduojama. Arba užšaldyta kaip pagrindinė.
3. **8-K:** priimti bulk šaltinį su dokumentuotu 0,54 % neatitikimu ir 2012 m. „nepatikrinama“; arba atkurti iš kanoninio indekso (2012 m. vis tiek negalima).
4. **`eq_issue_assets`:** palikti (NaN 76 % eilučių) arba išmesti prieš registraciją.
5. **2018 aprėptis:** priimti NaN (306 eilutės) arba apibrėžti PIT žymų sujungimą.
6. **Ar leisti** V6.5b kūrimo prognozių poveikio įvertinimą su platesniu užterštumu (be mokymo, be H1).
7. **D1 lapas:** rankinė peržiūra (74 įmonės).
8. **Worker kontrolinis sąrašas:** 12 punktų Cloudflare skydelyje.

## Rekomendacija

| Etapas | Sprendimas |
|---|---|
| Įgyvendinimas | **GO** (užbaigtas; laukia semantikos sprendimų) |
| Duomenų rinkinio kūrimas | **NO-GO**, kol nėra archyvo ir 1–5 sprendimų |
| Mokymas | **NO-GO** |

Kitas patvirtinimas – registracija (po 1–5 sprendimų), tada duomenų rinkinys iš archyvo ir pakartota PIT patikra.
