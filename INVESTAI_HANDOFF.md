# INVESTAI_HANDOFF.md – dabartinė būklė (atnaujinta 2026-12-07)

## Kur esame
- **Šaka:** `investai-v5-hybrid-intelligence` (produkcija – `main`, neliesti).
- **Baigta:** V6.3 (tikslai ir auditai). **Laukiama savininko patvirtinimo. V6.4 nepradėtas.**
- **Taisyklės:** `CLAUDE.md`.

## Užbaigti etapai (santrauka)

| Etapas | Rezultatas | Pagrindiniai failai |
|---|---|---|
| V1–V4 | Produkcinis botas (V1), istoriniai tyrimai – užšaldyti | `INVESTAI_V*` ataskaitos, `out_v4/` |
| V5 (1–4.4.1) | 107 požymiai, V5 tikslai, Stage 4 duomenų paruošimas, 10-K / 13F / SIC auditai, distress36_clean_v1 | `out_v5/`, `INVESTAI_V5_*` |
| V6.1 | Architektūra, tikslų specifikacija, validacijos protokolas, eksperimentų planas | `INVESTAI_V6_*.md` (5) |
| V6.2 | Požymių profiliavimas; užšaldytas `feature_set_v6.json` | `out_v6/stage2/`, `INVESTAI_V6_STAGE2_*` (6) |
| V6.3 | 7 A/B tikslai (2012–2021), auditai; C šeima – BLOCKED_BY_D1_GATE | `out_v6/stage3/`, `INVESTAI_V6_STAGE3_*` (5) |

## Svarbiausi faktai, kuriuos reikia žinoti
- **Užšaldytas požymių rinkinys:** `out_v6/stage2/feature_set_v6.json`, SHA-256 `b7ece3bd…c73c`. 146 kandidatai; Form 4 ir FRED – tik profiliavimui.
- **Tikslai:** `out_v6/stage3/targets_v6.csv.gz`, SHA-256 `c78e7e56…dedd`; kilmė – `target_provenance_v6.jsonl.gz`.
- **Savininko interpretacijos:**
  - akcijų prieaugis ≤ 5 % kiekvienais metais;
  - blogėjimas – bet kuriuo metiniu tašku;
  - ribos ROIC ≥ 8 %, HG marža ≤ 5 p. p., blogėjimas > 10 p. p.
- **Embargo verslo tikslams:** horizontas + 1 metai (duomenimis patvirtinta).
- **D1:**
  - Yahoo neturi išbrauktų įmonių – kainų aprėptis išėjusioms 10–12 %;
  - grąžos tikslai blokuoti;
  - kainuotos įmonės ≈ išlikusios (98,8 %).
- **H1 (2023, 2024):** tik nesertifikuoti kandidatai 12 mėn. tikslams; snapshot'ai retrospektyvūs (V6.2 auditas). Neskaičiuoti.
- **Pakartotinis naudojimas:** V6.2 lentelės artefaktas `v62-panel` (paleidimas `47643988739`, galioja 30 d. nuo 2026-12-06) – `v6_stage3.yml` jį atsisiunčia.

## Neišspręsta
1. **D1 – išbrauktų įmonių kainos.** Be jų C šeima negalima, o B ilgi tikslai lieka išlikusiųjų visata.
2. **Įsigijimai lange:** ilgo horizonto verslo etiketės nežinomos, imtis atrinkta pagal išlikimą.
3. **`ps_own_hist20`** pašalintas dėl, tikėtina, PIT testo artefakto (V6.2).
4. **2020–2021 m. kohortos** netipinės (COVID).
5. **Akcijų skaičius** – dei viršelio skaičius + Yahoo skaidymai (galimos klaidos).

## Kitas žingsnis (tik su aiškiu patvirtinimu)
Savininkas sprendžia:
1. V6.3 tikslų rinkinio patvirtinimas.
2. Embargo = horizontas + 1 kaip privaloma taisyklė.
3. Įsigijimų traktavimas.
4. D1 sprendimas.

Tik tada – V6.4 (holdout užšaldymas pagal eksperimentų planą). **Modelių mokymas – ne anksčiau nei V6.5.**
