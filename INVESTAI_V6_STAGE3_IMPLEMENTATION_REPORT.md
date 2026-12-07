# InvestAI V6.3 – įgyvendinimo ataskaita (tikslai ir auditai, be mokymo)

**Būsena:** baigta. Laukiama savininko patvirtinimo. **V6.4 nepradėtas.**

| | |
|---|---|
| Patvirtinimas | „INVESTAI — CREDIT OPTIMIZATION + V6.3 EXECUTION“ (2026-12-07) + savininko atsakymai dėl 2 formuluočių (tą pačią dieną) |
| Šaka / kodas | `investai-v5-hybrid-intelligence`; `261753a` (tikslai, CLAUDE.md), `109aafb` (C būsenų pataisa) |
| Galutinis paleidimas | GitHub Actions `47826282132` (2026-12-07 13:04–13:11 UTC) |
| Duomenys | V6.2 lentelė pakartotinai panaudota (artefaktas, SHA-256 `133511da…eefe9`, 26 073 eil.); etiketėms – SEC/Yahoo `v6s3-v4-4dd707e2041306f1-cb8716c1` |
| Testai | **241 / 241** (CI `out_v6/stage3/pytest.txt`; lokaliai prieš commit – 241) |

## 1. Rezultatas pagal tikslą

| Tikslas | Statusas | Etikečių | Teigiamų | Neigiamų |
|---|---|---|---|---|
| `hg_biz_g12_v1` | Apskaičiuota | 21 342 | 3 981 | 17 361 |
| `hg_biz_g36_v1` | Apskaičiuota | 18 521 | 2 008 | 16 513 |
| `hg_biz_g60_v1` | Iš dalies (2021 – langas nepasibaigęs) | 14 773 | 968 | 13 805 |
| `qv_q12_v1` | Apskaičiuota | 19 418 | 10 654 | 8 764 |
| `qv_q36_v1` | Apskaičiuota (tik kainuotos ≥ 300 mln. $, D4) | 6 843 | 1 079 | 5 764 |
| `qv_q60_v1` | Iš dalies (D4; 2021 – langas nepasibaigęs) | 6 360 | 654 | 5 706 |
| `qv_deterioration36_v1` | Apskaičiuota (D4) | 9 689 | 3 462 | 6 227 |
| `hg_biz_ps_g36_v1` | Neapskaičiuota (nėra patvirtintame sąraše) | – | – | – |
| 11 C šeimos tikslų | **Neapskaičiuota – BLOCKED_BY_D1_GATE** (išbrauktų įmonių kainų aprėptis 10–12 %, riba 90 %) | – | – | – |

Būsenos ir pjūviai – `INVESTAI_V6_STAGE3_TARGET_COVERAGE.md`.

## 2. Kas padaryta

1. **`CLAUDE.md` (naujas):** kontekstas, inžinerija, tyrimų taisyklės, testai, AI kaštai, ataskaitos. **`INVESTAI_HANDOFF.md` (naujas):** būklė ir kitas žingsnis.
2. **`v6/targets_v6.py`:** A ir B tikslai pagal specifikaciją.
   - Ribos – konstantos.
   - Savininko interpretacijos: akcijų prieaugis ≤ 5 % **kiekvienais** metais; blogėjimas – **bet kuriuo** metiniu tašku.
   - Būsenos: complete / incomplete_window / exit_in_window / data_missing / base_stale / base_too_small / excluded_financial / size_unknown / below_size_threshold.
   - Bankroto jautrumo scenarijus – atskirame stulpelyje.
3. **`v6/run_v63.py`:**
   - V6.2 lentelės pakartotinis naudojimas su SHA patikra; tikslų skaičiavimas;
   - nepriklausomi patikrinimai, embargo analizė, aprėptis, atrankos auditas;
   - C šeimos D1 vartai be grąžų;
   - manifestas.
4. **`v6/report_v63.py`** – lentelės; **`tests/test_v6_stage3.py`** – 16 testų.
5. **`.github/workflows/v6_stage3.yml`** – vienas darbas. FS&Notes, Form 4 ir FRED neperkrauti, lentelė neperskaičiuota.

## 3. Pagrindiniai radiniai

- **Vientisumas:**
  - 96 946 etiketės perskaičiuotos iš kilmės – 0 neatitikimų;
  - 0 PIT pažeidimų; deterministiška;
  - etiketės identiškos dviejuose paleidimuose su skirtingu SEC atsisiuntimu. → `INVESTAI_V6_STAGE3_QUALITY_INTEGRITY_AUDIT.md`
- **Palyginimas su V5:** sutapimas 21 341 / 21 342 (`biz25`) ir 19 004 / 19 004 (`quality_next`). Skirtumai – iš specifikacijos taisyklių, svarbiausia: V5 pildė trūkstamą capex 0.
- **Embargo:** verslo tikslams reikia **horizontas + 1 metai** (2 / 4 / 6), nes etiketės paaiškėja po ataskaitų (mediana 310 d. 12 mėn. tikslui). → `INVESTAI_V6_STAGE3_PIT_EMBARGO.md`
- **Išlikimas:** ilgo horizonto etikečių nekainuotoms įmonėms dažniausiai nėra – daugiausia dėl įsigijimų. `hg_biz_g60_v1` etikečių buvimo AUC „listinguota šiandien“ – 0,80. B 36/60 mėn. tikslai – tik išlikusiųjų visata (D4). → `INVESTAI_V6_STAGE3_SELECTION_SURVIVORSHIP.md`
- **COVID:** 2020–2021 m. kohortos netipinės (`hg_biz_g12_v1` 30–33 % prieš 12–19 %).

## 4. Duomenų rinkinio manifestas

`out_v6/stage3/manifest.json`:

| Failas | SHA-256 | Dydis |
|---|---|---|
| `targets_v6.csv.gz` | `c78e7e56d0c4d25e977b794cc6bf7d267916a79dc8e802d6c77d7684954ddedd` | 360 770 B |
| `target_provenance_v6.jsonl.gz` | `7d03733cceee5d8862560801a5e3db9bfb92f2f36ff860cdea4440c85b7b1528` | 7 226 824 B |
| `results.json` | `48756394a3904e79794968278b8705e7f6f0aeac7d694f6c8b6b90f6f6f8f4f6` | 108 558 B |
| Etikečių reikšmės (cik, t, 7 tikslai) | `99b1903ae676339432c963199cb4aeace16fef161688808c742ea2bd00e9f7f5` | – |
| V6.2 lentelė (įvestis) | `133511da044e7b8262fbb846337d692eedabc54b75d6860972078f18eb6eefe9` | – |
| V6.2 `feature_set_v6.json` (nekeistas) | `b7ece3bd206ec3fbadf46411f97cd7a399b7108da371327f28af9e6c6a9bc73c` | – |

## 5. Apribojimų laikymasis

- **Nedaryta:**
  - jokio modelių mokymo ar derinimo;
  - jokių H1 (2023/2024) ar 2022+ kohortų;
  - jokių reitingų, signalų, rekomendacijų ar kainų tikslų;
  - jokių mokamų API ar AI užklausų.
- **Išjungta:**
  - Financial Survival išjungtas;
  - 13F ir AI ataskaitos nenaudojamos;
  - NO ACTION – numatytasis.
- **Nekeista:**
  - produkcija, `main`, svetainė, Telegram;
  - V1–V5 rezultatai ir V6.2 artefaktai;
  - pakeitimai nuo `8ad0caf` – tik nauji V6.3 failai ir `CLAUDE.md` / `INVESTAI_HANDOFF.md`.
- **Defektinis 1 paleidimas** išsaugotas `out_v6/stage3_run1_47824293262_defective/` (su `DEFECT.txt`).

## 6. Neišspręstos rizikos

1. **D1:** be išbrauktų įmonių kainų C šeima negalima; B ilgi tikslai – tik išlikusiųjų visata.
2. **Išėjimai dėl įsigijimų** paverčia ilgo horizonto verslo etiketes nežinomomis – mokymo imtis atrinkta pagal išlikimą.
3. **Embargo:** reikia E = horizontas + 1. Jei V6.4+ naudotų E = horizontas, būtų nuotėkis.
4. **Akcijų skaičius** – dei viršelio skaičius + Yahoo skaidymai. Nepastebėti skaidymai ar akcijų klasės gali iškreipti qv_q36/q60.
5. **1 neišaiškintas `biz25` neatitikimas** (0,005 %).
6. **2020–2021 m. kohortų netipiškumas.**

## 7. Kitas patvirtinimas

V6.4 nepradėtas. Prieš jį savininkui reikia nuspręsti:
1. Ar patvirtinti V6.3 tikslų rinkinį (`targets_v6.csv.gz`, SHA `c78e7e56…dedd`).
2. Ar užfiksuoti embargo = horizontas + 1 metai visiems verslo tikslams.
3. Kaip elgtis su išėjimais dėl įsigijimų (dabar – nežinoma).
4. Ar ir kada spręsti D1 (išbrauktų įmonių kainos).
