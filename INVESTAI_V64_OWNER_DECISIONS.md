# InvestAI V6.4 – užfiksuoti savininko sprendimai (2026-12-07)

Šaltinis: savininko užduotis „INVESTAI V6.4 — RESEARCH HARDENING & D1 DATA RECOVERY“, 2 dalis. Sprendimai versijuojami; keisti – tik nauja versija su data ir priežastimi.

| # | Sprendimas | Įgyvendinimas | Patikra |
|---|---|---|---|
| 1 | **V6.3 tikslų rinkinys užšaldytas** kaip tyrimų artefaktas: `out_v6/stage3/targets_v6.csv.gz`, SHA-256 `c78e7e56d0c4d25e977b794cc6bf7d267916a79dc8e802d6c77d7684954ddedd`. Pataisymai – tik nauja versija su nauju hash ir pagrindimu. Patvirtinimas **nereiškia** prognozavimo vertės | `v6/validation_v64.load_targets()` atsisako skaityti failą su kitu hash | `tests/test_v6_stage4.py::test_frozen_artifacts_unchanged`, `test_load_targets_refuses_wrong_hash` |
| 2 | **Privalomas embargo** verslo tikslams: horizontas + 1 m. (12 → 2, 36 → 4, 60 → 6). Mokymo etiketės žinomos iki testo datos; jokių persidengiančių langų; grupavimas pagal įmonę ir kohortos metus; embargo niekada nemažinamas | `v6/embargo_v64.json` (versija `embargo_v64`), `v6/validation_v64.py` (`split`, `validate_split`, `walk_forward`, `group_bootstrap`) | 7 testai; `out_v6/stage4/walk_forward_v64.json` – 0 pažeidimų |
| 3 | **Įsigytos įmonės:** be rezultatų po įsigijimo – nežinoma (`acquired_unknown`), niekada automatiškai nei sėkmė, nei nesėkmė. V6.3 etiketės nekeičiamos. Bankroto ir įsigijimo jautrumas – tik atskirai, niekada nesujungiamas su pirminiu rinkiniu | `v6/survivorship_v64.py` → `out_v6/stage4/targets_v6_states_v64.csv.gz` (išvestinės būsenos, SHA-256 `cd363aa6…b8d9`), ribos `survivorship.json` | Testas `test_status_v64_and_bounds_keep_primary_labels` |
| 4 | **D1 – prioritetinis tyrimas.** Jokių pirkimų ar prenumeratų | `INVESTAI_V64_D1_PROVIDER_RESEARCH.md`, `v6/d1_gate.py` (vartai 90 % / 80 %, pjūviai pagal tipą, metus, dydį) | `test_d1_gate_coverage_by_type_and_thresholds` |

Užšaldyti artefaktai (nekeisti):
- V6.2 `out_v6/stage2/feature_set_v6.json` – SHA-256 `b7ece3bd206ec3fbadf46411f97cd7a399b7108da371327f28af9e6c6a9bc73c`;
- V6.3 `out_v6/stage3/targets_v6.csv.gz` – SHA-256 `c78e7e56d0c4d25e977b794cc6bf7d267916a79dc8e802d6c77d7684954ddedd`.
