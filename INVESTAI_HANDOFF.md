# INVESTAI_HANDOFF.md – dabartinė būklė (atnaujinta 2026-12-07, po V6.4)

## Kur esame
- **Šaka:** `investai-v5-hybrid-intelligence` (produkcija – `main`, neliesti).
- **Baigta:** V6.4 (tyrimų sutvirtinimas ir D1 tyrimas). **Laukiama savininko patvirtinimo.** Modelių mokymas nepradėtas.
- **Taisyklės:** `CLAUDE.md`.
- **Savininko sprendimai:** `INVESTAI_V64_OWNER_DECISIONS.md`.

## Užbaigti etapai

| Etapas | Rezultatas | Pagrindiniai failai |
|---|---|---|
| V1–V4 | Produkcinis botas (V1), istoriniai tyrimai – užšaldyti | `INVESTAI_V*`, `out_v4/` |
| V5 (1–4.4.1) | 107 požymiai, V5 tikslai, duomenų paruošimas ir auditai; EODHD auditas (59,3 % / 22,4 % – netinka) | `out_v5/`, `INVESTAI_V5_*` |
| V6.1 | Architektūra, specifikacijos, protokolas (v1.1 – embargo), planas | `INVESTAI_V6_*.md` |
| V6.2 | Požymių profiliavimas; `feature_set_v6.json` užšaldytas | `out_v6/stage2/` |
| V6.3 | 7 A/B tikslai 2012–2021; C – BLOCKED_BY_D1_GATE; **užšaldyta** | `out_v6/stage3/` |
| V6.4 | Embargo = horizontas + 1 (kodas, testai); išlikimo tyrimas; D1 tiekėjų tyrimas; eksperimentų planas | `out_v6/stage4/`, `v6/validation_v64.py`, `v6/d1_gate.py`, `INVESTAI_V64_*` |

## Svarbiausi faktai
- **Užšaldyti artefaktai:**
  - požymiai `b7ece3bd…c73c`;
  - tikslai `c78e7e56…dedd`;
  - išvestinės būsenos V6.4 – `cd363aa6…b8d9` (ne pirminis rinkinys).
- **Tikslų klasifikacija:**
  - galimai naudotini su kontrolėmis – `hg_biz_g12_v1`, `qv_q12_v1`;
  - tik eksperimentiniai – `hg_biz_g36_v1`, `qv_q36_v1`, `qv_q60_v1`, `qv_deterioration36_v1`;
  - netinkamas nešališkam vertinimui – `hg_biz_g60_v1`;
  - C šeima – blokuota iki D1.
- **Walk-forward su embargo:**
  - 12 mėn. tikslai – testo metai 2015–2021;
  - 36 mėn. – 2017–2021;
  - 60 mėn. – tik 2019–2020 (per mažai).
- **D1:** NEIŠSPRĘSTAS.
  - Kandidatai patikrai: Norgate (Platinum, USD 630/m.), Sharadar, CRSP/WRDS.
  - Jokio pirkimo; aprėptis nepatikrinta.
- **COVID:** `hg_biz_g12_v1` 2020–2021 m. 31 % net standartizavus pagal dydį ir sektorių – režimo efektas.
- **V6.2 lentelės artefaktas** `v62-panel` (paleidimas 47643988739) galioja iki ~2027-01-05. Po to lentelę reikės atkurti iš kodo (SHA turi sutapti).

## Neišspręsta
1. **D1** – išbrauktų įmonių kainos (C šeima, B ilgų tikslų visata, įsigijimų rezultatai).
2. **Daugiamatis etiketės buvimo zondas** – reikalauja mokymo, laukia patvirtinimo.
3. **`ps_own_hist20` PIT testo artefaktas** (V6.2).
4. **Akcijų skaičiaus šaltinio** (dei + Yahoo skaidymai) patikimumas `qv_q36` / `qv_q60`.

## Kitas žingsnis (tik su aiškiu patvirtinimu – kiekvienas atskirai)
1. **D1:** leisti sudaryti ≤ 300 išėjusių įmonių patikros imtį ir raštu kreiptis į Norgate, Sharadar, CRSP/WRDS (be pirkimo).
2. **V6.5a:** daugiamatis etiketės buvimo zondas (mokymas).
3. **V6.5b:** pagrindinių tikslų (`hg_biz_g12_v1`, `qv_q12_v1`) eksperimentai pagal `INVESTAI_V64_MODEL_EXPERIMENT_PLAN.md`.

Bet koks duomenų pirkimas, nauja duomenų integracija ar modelių mokymas – tik su atskiru patvirtinimu.
