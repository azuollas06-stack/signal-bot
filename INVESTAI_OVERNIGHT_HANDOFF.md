# INVESTAI – nakties sprinto perdavimas (2026-12-10)

**Šaka:** `investai-overnight-audit` (nuo `42770d3`). Į `investai-v5-hybrid-intelligence` nesujungta. `main` neliestas.

## Būklė

| Sritis | Būklė |
|---|---|
| H1 | E1, E2 atlikti; E3 – NO-GO (run 48605474238); E4 – draudžiamas. `out_v6/h1` neegzistuoja |
| A1 | Priežastys nustatytos (Yahoo + SEC bulk versijos). Rekomenduojamas 2 variantas – reikia savininko sprendimo ir registracijos |
| C1 | NO-GO (keičia XGBoost įvesties semantiką). Rekomenduojamas C3 |
| Naujas PIT radinys | `eq_issue_assets` 12,7 % kūrimo eilučių; PIT patikros metodo aklumas (`truncate_facts`) |
| D1 | Neišspręstas; metodika ir kortelė paruoštos; tiekėjai nepatvirtinti |
| V7 | Specifikacija V7.1 / V7.4 paruošta; kodas nerašytas |
| Komercija | Blokatorių sąrašas; legal review reikalingas |

## Failai (visi nauji)

**Ataskaitos:**
- `INVESTAI_OVERNIGHT_MASTER_REPORT.md`
- `INVESTAI_A1_C1_DECISION_PACK.md`
- `INVESTAI_D1_VENDOR_SCORECARD.md`
- `INVESTAI_V7_IMPLEMENTATION_READINESS.md`
- `INVESTAI_COMMERCIAL_READINESS_AUDIT.md`

**Audito kodas** (neaktyvuojamas; tik kūrimo duomenys ar užšaldyti modeliai):
- `v6/audit_a1_diag.py`
- `v6/audit_c1.py`
- `v6/audit_pit_v4.py`
- `v6/audit_k8_fullindex.py`
- `v6/audit_k8_2012.py`
- `.github/workflows/audit_*.yml` – tik audito šakai.

**Įrodymai:** `out_audit/*.json` – visur `sealed_opened: []`.

**Testai:** `tests/test_audit_c1.py`.

## Kitas žingsnis (tik su savininko leidimu)

1. Sprendimai:
   - A1 (2 variantas, A1-R / A1-V);
   - C (C3);
   - registracijos papildymas.
2. E3 pakartojimo kodo atnaujinimas pagal kontrolinį sąrašą (sprendimų paketo 5 sk.), tada E3 – su atskiru leidimu, iki ~2027-01-05.
3. V7.1 įgyvendinimas – su atskiru leidimu (snapshot'ui ~2027-01-05…20).
