# INVESTAI H1 – E1 registracijos įrašas

- **Statusas: REGISTRUOTA.** Savininko patvirtinimas – 2026-12-10 17:20 (Europe/Vilnius).
- **Registruoti failai (tekstas nekeistas; SHA = savininkui pateikta versija):**

  | Failas | SHA-256 | Paskirtis |
  |---|---|---|
  | `INVESTAI_H1_PREREGISTRATION_DRAFT.md` | `b7f6cbb666f5e4c0e4736293d3401c7cb2916a328b86e334089c083d7bbb809e` | H1 išankstinė registracija v4. Pavadinime likęs „DRAFT“ – istorinis; turinys nekeičiamas, kad SHA sutaptų |
  | `v6/h1_stats.py` | `236f53efc0c9487b12c7cd7d869afce978e9ea3c3bd988504ae70826f1bdb82c` | Galutinė statistika: Holm m = 48, C6 = robustiškumas, D6 = diagnostika, ΔPR-AUC = M1 |
  | `v6/h1_guard.py` | `9dcd4508ec10a7ba79dd5934550edfaa5a0dfe65e86efa6ad4b89ec93c603c81` | Užantspaudavimo apsauga |

- **Turinio commit:** `a10d2ee`.
- **Manifestas:** `out_v6/h1_registration/e1_manifest.json` – visų registruotų, įrodymų ir užšaldytų artefaktų SHA.
- **Laiko žyma:** E1 commit'as `4920ebd` (2026-12-10 17:25:23 +02:00), nusiųstas į nuotolinę šaką `investai-v5-hybrid-intelligence`. Git žymos (`investai-h1-e1`) nusiųsti nepavyko – aplinkos proxy atmetė (HTTP 403, prieigos politika); neapeinama. Galima sukurti savininkui, jei reikia.

**Patikros prieš E1 – visos praėjo:**
- registruotų failų SHA = pateikti savininkui;
- užšaldytų V6.2, V6.3 ir V6.4 artefaktų SHA sutampa;
- apsaugotas auditas: užantspauduotų failų atverta 0;
- `out_v6/h1/` ir `work_h1/` nėra;
- užantspauduotų kelių pakeitimų git'e – 0;
- `pytest` – 311 passed.

**Taisyklė.** Po E1 registruotų failų keisti negalima (`tests/test_v6_h1_e1.py`). Bet koks pakeitimas reiškia naują registraciją.

**Neatlikta (atskiri patvirtinimai):**
- **E2** – modelių užšaldymas, mokymas tik 2012–2021; iki ~2027-01-05;
- **E3** – H1 požymiai ir būsenos, etiketės užantspauduotos;
- **E4** – vienkartinis H1 atvėrimas.

**STOP po E1.**
