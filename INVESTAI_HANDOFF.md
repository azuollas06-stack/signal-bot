# INVESTAI_HANDOFF.md – dabartinė būklė (atnaujinta 2026-12-10, po H1 E3 – NO-GO)

## C4 (nuo 2026-12-10) – dabartinė kryptis

- **Šaka:** `investai-c4-impl`. Rekomenduojama skaityti pirmiausia:
  1. `INVESTAI_NEXT_PHASE_ROADMAP.md`;
  2. `INVESTAI_C4_OWNER_DECISIONS.md`;
  3. `INVESTAI_C4_S2B_REPORT.md`.
- **Būklė:**
  - **1 etapas** (kodas) baigtas; požymių versija `pit_clean_v3` (S2 variantas B šešiems požymiams);
  - PIT patikra – `out_c4/pit_verification_summary.json`;
  - rinkinys, mokymas, registracija – **nevykdyti** (kiekvienam reikia atskiro leidimo).
- **E1 / E2 / E3 / E4 – nebetęsiami (S7).** H1 rezervuotas C4, neatidarytas.
- Žemiau – istorinė V6 būklė (iki C4).

## Kur esame
- **Šaka:** `investai-v5-hybrid-intelligence` (produkcija – `main`, neliesti).
- **Baigta:** V6.5b (+ sprendimai, bendras AUC) ir **H1 pasirengimo auditas** su preregistracijos juodraščiu (`INVESTAI_H1_VALIDATION_READINESS.md`, `INVESTAI_H1_PREREGISTRATION_DRAFT.md`). **H1 rezultatai neatverti.** Laukiama sprendimų S1–S6. V6.5c nepradėtas.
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
| V6.5a + D1 | Diagnostinis zondas (ne investavimo modelis); D1 imtis 300; 3 tiekėjų užklausų juodraščiai (NESIŲSTI) | `out_v6/stage5/`, `v6/probe_v65a.py`, `v6/d1_sample.py`, `INVESTAI_V65A_REPORT.md`, `INVESTAI_V65_D1_*` |
| V6.5b | 6 algoritmai × 2 tikslai, walk-forward E = 2, Holm m = 196, ablacijos, įmonių atskyrimas, `acquired_unknown` ribos, IPW (papildoma) | `out_v6/stage5b/`, `v6/experiments_v65b.py`, `INVESTAI_V65B_PREREGISTRATION.md`, `INVESTAI_V65B_REPORT.md` |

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

- **V6.5a išvados (patvirtinta):**
  - etikečių prieinamumas nuspėjamas iš PIT požymių (AUC metų viduje 0,69–0,97, visi Δ prieš etalonus > 0);
  - prieinamumas didėja su dydžiu; be dabartinės kainos – g36 50 % prieš 97 % (išlikimo šališkumas);
  - išėjimai ir įsigijimai ne MCAR;
  - atskyrus įmones, AUC sumažėja 0,009–0,112 punkto; galutinis AUC 0,574–0,958 (pasikartojimas; pataisa – `INVESTAI_V65A_REPORT.md` 10 sk.).
- **V6.5b išvados (tiriamosios; kūrimo kohortos matytos V2–V5; H1 neatidarytas; galioja turimų etikečių imčiai):**
  - `hg_biz_g12_v1` – **pranašumas parodytas kūrimo duomenyse**:
    - atitinka visus kriterijus: HGB, XGBoost, LightGBM, CatBoost;
    - AUC 0,838–0,843 prieš parsimoninį logit 0,738;
    - P@10 % 0,646–0,655 prieš 0,537;
    - atskyrus įmones, Δ prieš etaloną +0,121…+0,127;
    - neatitinka: RF (C6), Logit (C1, C2, C6).
  - `qv_q12_v1` – **PREDICTIVE VALUE NOT PROVEN**:
    - boosting AUC 0,923 prieš 0,887 (Δ +0,036, Holm reikšminga);
    - visi neatitinka C2, nes protokolo P@25 reikalavimas matematiškai neįvykdomas (etalonas 0,977 + 0,03 > 1);
    - pagal vien V6.4 plano top 10 % reikalavimą RF ir boosting atitiktų visus kriterijus – savininko klausimas.
  - **Atrankos šališkumas:** etiketės trūksta ne atsitiktinai ir trūkumas susijęs su modelio balu:
    - `g12` – aukštas balas → rečiau etiketė;
    - `q12` – žemas balas → dažniau trūksta duomenų.
  - **IPW (papildoma)** išvados nekeičia, bet neidentifikuojamų mechanizmų nesprendžia.
  - **SHA** prieš ir po sutampa; testai – 279 passed.
- **Savininko sprendimai (2026-12-10; `INVESTAI_V65B_REPORT.md` 15 sk.):**
  - `hg_biz_g12_v1` – ACCEPTED (turimų etikečių kūrimo imtyje, ne visai rinkai);
  - `qv_q12_v1` – NOT PROVEN; P@25 lieka privalomas, atgal nekeičiamas;
  - statistika – variantas A: Holm korekcija metinio t testo p, bootstrap p – informacija, metų vidurkis – pagrindinis rodiklis;
  - trapumas: tik 7 metiniai stebėjimai.
- **Bendras AUC (aprašomasis, 16 sk.):** iš išsaugotų prognozių, be mokymo.
  - `g12` boosting – 0,829–0,835 (metų vidurkis 0,838–0,843);
  - `q12` – 0,920–0,921;
  - parsimoninio logit bendras AUC neskaičiuotas (reikėtų mokyti);
  - prognozių artefaktai baigia galioti 2026-12-13.
- **H1:** tik 2 kohortos (2023, 2024) – ribota išorinė laiko validacija.
  - Duomenys nematerializuoti; V6 kūrime nenaudoti (PATVIRTINTA).
  - Žinių lygmeniu ne aklas; dalinis persidengimas per kūrimo 36 / 60 mėn. etiketes (RIZIKA).
  - Užantspauduoti failai (`v6/h1_guard.py`): `prediction_snapshots/`, `out_v6/h1/`, `work_h1/`, `research_registry/*/2026-*`.
  - Etapai E1–E4 – kiekvienas su atskiru patvirtinimu.
  - Atvėrimas dabar – **NO-GO**.
  - Sprendimai S1–S6 priimti (2026-12-10).
  - **E1 ATLIKTA (2026-12-10):** registruota v4 (`b7f6cbb6…`) ir `v6/h1_stats.py` (`236f53ef…`). Žr. `INVESTAI_H1_E1_REGISTRATION.md`, `out_v6/h1_registration/e1_manifest.json`, E1 commit `4920ebd` (žymos nusiųsti nepavyko – proxy 403). Keisti negalima (testas `tests/test_v6_h1_e1.py`).
  - **E2 ATLIKTA (2026-12-10, run 48589238601):** modeliai mokyti tik ≤ 2021 ir užšaldyti `out_v6/h1_models/` (manifestas `dc6eee5f…`; XGBoost eta 0,03 / gylis 6 / mcw 5, 98 iter.; 11 ablacijų; pars_logit; HGB / LGBM / CatBoost; IPW). Nuokrypis: IPW kopijų Δ 8,7e-5 > 1e-9 (diagnostika: 5 / 6 runnerių – bitų tapatumas). Ataskaita `INVESTAI_H1_E2_REPORT.md`. Keisti negalima (`tests/test_v6_h1_e2.py`).
  - **IPW nuokrypis priimtas** (2026-12-10 18:49): all_ok = false nekeičiamas; E4 IPW žymėti „su E2 atkuriamumo nuokrypiu“; IPW tik papildomai.
  - **E3 – NO-GO (2026-12-10, run 48605474238):** kritinės patikros nepraėjo – 2021 atkuriamumas (1 trūkstama eilutė, 8-K požymiai ~7 įmonėse dėl SEC submissions versijos, `pfq` 2 eilutės) ir PIT `n_quarters_hist` (0 vietoje NaN, 2 / 1 000). Užantspauduoti H1 failai NEĮRAŠYTI. Ataskaita `INVESTAI_H1_E3_REPORT.md` (variantai A1 / C1). Laukiama savininko sprendimo.
  - S7 = B: C6 = robustiškumo kriterijus; D6 = grupių indėlio diagnostika (ne kriterijus).
  - Holm m = 48 (DeLong).
  - ΔPR-AUC – M1, procentilių PI 0,3125 % (galutinis auditas: klaida ≤ 0,0053, sankirta 0 / 4 000).
  - Vienas CIK ėmimas kohortai.
  - Metodika užbaigta – tolesnis tobulinimas nerekomenduojamas.
- **Eksperimentų žurnalas:** `out_v6/experiment_log_v6.jsonl` – 314 įrašų, tik papildomas.
- **D1 imtis:** tik 43/300 turi tickerį – sutapdinimas su tiekėjais pagal CIK ir pavadinimą.

## Neišspręsta
1. **D1** – išbrauktų įmonių kainos (C šeima, B ilgų tikslų visata, įsigijimų rezultatai). Imtis ir juodraščiai paruošti; gavėjus ir siuntimą tvirtina savininkas.
2. ~~`qv_q12_v1` C2 ir operacionalizacijos~~ – išspręsta 2026-12-10: P@25 lieka privalomas V6.5b; metodika – variantas A. Kitokia QV metrika – tik nauja registracija prieš naują testo imtį.
3. **`ps_own_hist20` PIT testo artefaktas** (V6.2).
4. **Akcijų skaičiaus šaltinio** (dei + Yahoo skaidymai) patikimumas `qv_q36` / `qv_q60`.

## Kitas žingsnis (tik su aiškiu patvirtinimu – kiekvienas atskirai)
1. **D1:** savininkas patikrina gavėjus ir tekstą (`INVESTAI_V65_D1_PROVIDER_INQUIRIES.md`) ir leidžia siųsti (be pirkimo).
2. **H1:** E1, E2 atlikta; E3 – NO-GO → savininko sprendimas dėl A1 / C1 → E3 pakartojimas (iki ~2027-01-05 dėl `v62-panel` ir V6.2 FS&Notes artefaktų) → E4 (vienkartinis atvėrimas).
3. **V6.5c** (eksperimentiniai tikslai, tik aprašomieji) arba H1 – tik po atskiro patvirtinimo.

**V7 planavimas:** `INVESTAI_V7_RESEARCH_SPEC_DRAFT.md` – G0 (kryptis) patvirtinta 2026-12-10; EV/Sales ir atvirkštinė DCF – lūkesčių aproksimacijos (augimas → grąža, papildoma vertė prieš lūkesčius, D1, perspektyvinis testas). Įgyvendinimas – tik su atskiru leidimu. Prioritetas 1 – perspektyvinis 2026-12-31 snapshot'as (E2 modeliai užšaldyti; snapshot'as iki 2027-03-31; V7 kodas – tik su atskiru leidimu).

Bet koks duomenų pirkimas, nauja duomenų integracija ar modelių mokymas – tik su atskiru patvirtinimu.
