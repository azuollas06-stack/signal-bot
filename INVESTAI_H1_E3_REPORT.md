# INVESTAI H1 – E3 ataskaita: H1 požymiai ir būsenos

- **Data:** 2026-12-10.
- **Savininko patvirtinimas:** 2026-12-10 18:49 („PATVIRTINU IPW nuokrypį su išlygomis ir E3 – GO“).
- **Kodas:** `v6/h1_e3.py` (commit'ai `249daf7`, `0a30109`), `.github/workflows/h1_e3.yml`.
- **Vykdymas:** GitHub Actions run `48605474238` (2 paleidimas). Suvestinės commit – `e4bec34`; failas `out_v6/h1_e3/e3_summary.json`.
- **Duomenų versija:** `e3-v4-fe696abd5a6d2f11-d3306e21` (SEC ir Yahoo, 2026-12-10).

## 0. Išvada: E3 – NO-GO (kritinės patikros nepraėjo). Sustota.

| Kritinė patikra | Rezultatas |
|---|---|
| R1 – 2021 eilučių aibė = V6.2 | **NEPRAĖJO:** trūksta 1 iš 2 987 eilučių (CIK 1847590) |
| R2 – 2021 modelio požymiai ir pfq / sector_hist / fin_class (\|Δ\| ≤ 1e-9) | **NEPRAĖJO:** 12 8-K požymių skiriasi 1–6 eilutėse; `pfq` skiriasi 2 eilutėse |
| R3 – 2021 g12 būsenos ir etiketės = V6.3 | Sutampančiose 2 986 eilutėse – **visi stulpeliai tapatūs**. Žymė „nepraėjo“ – tik dėl tos pačios trūkstamos eilutės |
| R4 – 2021 `status_v64` = V6.4 | Kaip R3: 2 986 eilutėse tapatu; trūksta 1 eilutės |
| PIT (P1–P7) | **NEPRAĖJO (P1):** `n_quarters_hist` – 2 iš 1 000 H1 imties eilučių. Kitos 6 PIT patikros praėjo |
| D1 – datos | Praėjo |
| U1 – unikalumas | Praėjo |
| Q1 – visi modelio požymiai, jokių draudžiamų | Praėjo |
| Q2 – eilučių skaičius | Praėjo (2023 – 0,93 × 2021; 2024 – 0,90 × 2021) |
| Q3 – aprėpties kolapsas | Praėjo (nėra) |
| S1 – E1 / E2 SHA, užantspaudavimas | Praėjo: visi SHA sutampa prieš ir po; atverta 0 užantspauduotų failų |

**Pasekmės pagal iš anksto užregistruotą taisyklę:**
- **H1 užantspauduoti failai neįrašyti.** `out_v6/h1` neegzistuoja.
- **Etiketės neatvertos.** Klasių skaičiai neskaičiuoti, prognozės neskaičiuotos.
- Kritinių ribų nekeičiau, E1 ir E2 artefaktų nekeičiau.

**E4: NO-GO**, kol nepriimtas jūsų sprendimas dėl 1 skyriaus problemų.

## 1. Problemos

### Problema A – 2021 eilutė trūksta (R1)

- **Faktas:** V6.2 lentelėje (2026-12-06 duomenys) yra eilutė CIK 1847590 / 2021-12-31. Dabartiniais duomenimis tas pats kodas jos nesukuria.
- **Tikėtina priežastis:** pasikeitusi duomenų versija. Kainų turimumas (Yahoo) arba SEC visatos ar faktų pakeitimai per 4 dienas lemia, kad eilutė atmetama (pvz., nėra kapitalizacijos). Tiksliai patikrinti be papildomo paleidimo negalima.
- **Šalutinis poveikis:** dviem kitoms 2021 eilutėms pasikeitė `pfq`, nes PF kvintilių ribos skaičiuojamos kohortos viduje, o eilučių yra viena mažiau. 2023 ir 2024 kohortoms ši eilutė įtakos neturi.

### Problema B – 8-K požymiai skiriasi 2021 m. (R2)

| Požymis | Eilučių su skirtumu (iš 2 986) |
|---|---|
| `k8_total_365d`, `k8_neutral_365d` | 6 |
| `k8_agreement_365d`, `k8_agreement_abnormal`, `k8_positive_leaning_365d`, `k8_neutral_90d` | 3 |
| `k8_days_since_agreement`, `k8_officer_change_365d` | 2 |
| `k8_any_3y`, `k8_days_since_listing_deficiency`, `k8_unregistered_equity_365d`, `k8_days_since_unregistered_equity` | 1 |

- **Paveiktos įmonės:** ne mažiau kaip 7 (CIK 1711269, 1692115, 1751788, 1733998, 1273813, 1289244, 1260221). Suvestinė rodo iki 5 pavyzdžių stulpeliui, todėl tikslus skaičius gali būti 7–8.
- **Dažniausias skirtumas:** dabar matoma daugiau 2021 m. 8-K pranešimų (pvz., 13 vs 3). Yra ir atvirkštinių atvejų.
- **Kodėl tai ne ateities duomenų nutekėjimas:** H1 8-K PIT patikra (P4, visos eilutės) praėjo – pranešimai po t nenaudojami.
- **Priežastis:** SEC `submissions` masinio failo turinys istoriniams pranešimams pasikeitė tarp 2026-12-06 ir 2026-12-10 versijų. Tai duomenų versijos skirtumas, ne kodo.
- **Ar kodas tas pats:** taip. V6.2 kodo grandinės SHA nepakitę, V6.2 bloko tekstas vykdytas tiesiogiai iš šaltinio.

### Problema C – `n_quarters_hist` PIT neatitikimas (P1)

- **Faktas:** 2 iš 1 000 H1 imties eilučių su visais duomenimis gaunama `0`, o su duomenimis iki `filed ≤ t` – `NaN`.
- **Priežastis kode** (užšaldytas `v6/features_v6.py`, 96 eil.):
  - požymis skaičiuojamas tik tada, jei įmonė turi *bet kokių* ketvirtinių pajamų faktų, įskaitant pateiktus **po t**;
  - jei iki t tokių faktų nėra, bet vėliau atsiranda, gaunama `0` vietoje `NaN`;
  - tai nedidelis ateities informacijos nutekėjimas („vėliau atsiras pajamų duomenų“) ir taisyklės „trūksta → NaN, niekada 0“ pažeidimas.
- **Kūrime:** V6.2 PIT imtyje (400 eilučių) tokių atvejų nerasta. Modeliai apmokyti su ta pačia kodo elgsena.
- **Poveikis:** labai mažas (~0,2 % H1 imties). Tai modelio požymis (grupė „istorija“).

## 2. Kas pavyko (informacija, ne leidimas)

**Eilutės ir būsenos** (be etikečių reikšmių ir be klasių skaičių):

| Kohorta | Eilutės | Tinkamos | `complete` | Prieinamumas | `acquired_unknown` (tarp tinkamų) | S5 prieinamumas ≥ 70 % |
|---|---|---|---|---|---|---|
| 2023-12-31 | 2 765 | 2 414 | 2 243 | **0,929** | 2,9 % | TAIP |
| 2024-12-31 | 2 684 | 2 347 | 2 189 | **0,933** | 4,5 % | TAIP |
| Palyginimui: kūrimas 2019–2021 | – | 2 378–2 579 | – | 0,93–0,94 | 3,2–3,9 % | – |

**V6.3 būsenos:**

| Būsena | 2023 | 2024 |
|---|---|---|
| `complete` | 2 243 | 2 189 |
| `excluded_financial` | 199 | 189 |
| `base_too_small` | 152 | 148 |
| `exit_in_window` | 133 | 134 |
| `data_missing` | 25 | 18 |
| `base_stale` | 13 | 6 |

**Išėjimo tipai tarp tinkamų, nepilnų eilučių:**

| Tipas | 2023 | 2024 |
|---|---|---|
| `acquired_unknown` | 71 | 106 |
| `bankrupt_exit` | 38 | 16 |
| `data_missing` | 25 | 18 |
| `base_stale` | 13 | 6 |
| `private_exit` | 12 | 11 |
| `delisted_other_exit` | 11 | 1 |
| `unknown_exit` | 1 | 0 |

**Prieinamumas pagal grupes:**

| Grupė | 2023 | 2024 |
|---|---|---|
| PF kvintilis 0 (mažiausios) | 0,85 | 0,90 |
| PF kvintilis 4 (didžiausios) | 0,98 | 0,98 |
| Su kainomis | 0,99 | 0,99 |
| Be kainų | 0,68 | 0,54 |
| Sektoriai (pakankamo dydžio) | 0,91–0,98 | 0,91–0,98 |

Kaip ir kūrime, mažesnės ir be kainų įmonės dažniau neturi etiketės (D1 / atrankos šališkumo rizika R4).

**Datos ir unikalumas:**
- t – metų pabaigos.
- Lango pabaiga = t + 12 mėn.
- Pilnų etikečių prieinamumo datos:
  - 2023 – 2024-05-17…2025-04-28;
  - 2024 – 2025-05-12…2026-04-27;
  - visos ≤ šiandien.
- `incomplete_window` eilučių nėra.
- (cik, t) ir cik kohortoje – unikalūs.

**Požymių poslinkis** (115 modelio požymių, H1 prieš kūrimą 2012–2021):
- **Didelis PSI (≥ 0,25):**
  - 2023 – `n_quarters_hist`, `rev_cagr3`, `rev_cagr5`;
  - 2024 – `n_quarters_hist`, `rev_cagr5`.
- **Priežastis:** istorijos ilgėjimas – daugiau ketvirčių ir 3–5 m. CAGR aprėpties. Struktūrinis, tikėtas poslinkis.
- Vidutinis PSI: 9 požymiai (2023), 8 požymiai (2024).
- Aprėpties kolapso nėra.
- Aprėptis išaugo ≥ 10 p. p. šiems požymiams:
  - koncentracijos (FS&Notes) 0,28 → 0,43–0,45;
  - `margin_stab_5y` 0,52 → 0,69–0,71;
  - `rev_cagr3` 0,73 → 0,84–0,90;
  - `rev_cagr5` 0,50 → 0,78–0,79.

**PIT P2–P7:**
- **Praėjo:**
  - ketvirtiniai;
  - V5 papildomi;
  - V3 bazė (imtis 1 000);
  - 8-K, FS&Notes, NT (visos H1 eilutės).

**SHA ir testai:**
- E1 failai (`b7f6cbb6…`, `236f53ef…`), E2 manifestas (`dc6eee5f…`), visi 17 modelių failai, užšaldyti duomenys ir V6.2–V6.4 kodo grandinė (13 failų) nepakito, tikrinta prieš ir po.
- V6.2 bloko SHA – `eb2be425…`.
- Testai prieš ir po E3 workflow'e – **336 passed**.
- Pirmas paleidimas (`48600002659`) nutrūko dėl mano PIT palyginimo kodo klaidos (pandas `StringDtype`). Pataisyta `0a30109`, ribos nekeistos. Jau tada matėsi, kad R1–R4 nepraeina.

## 3. Sprendimo variantai (reikia jūsų sprendimo; nieko nedariau)

**A ir B problemos – duomenų versijos skirtumai:**

| Variantas | Esmė | Pasekmės |
|---|---|---|
| **A1 (rekomenduoju)** | Registruoti E3 **papildymą** kaip naują dokumentą, nekeičiant E1. 2021 atkuriamumo vartai duomenų versijos skirtumams: ≥ 99,5 % 2021 eilučių – visi modelio požymiai bitų tikslumu; eilučių aibės skirtumas ≤ 0,1 %; neatitikimai išvardijami. Dabar: apie 10 iš 2 987 eilučių (~0,3 %): 7–8 su 8-K skirtumais, 2 su `pfq`, 1 trūkstama | E3 kartojamas su tuo pačiu kodu. E4 išvadoje – žyma „su E3 duomenų versijos nuokrypiu“ |
| A2 | Laikyti griežtą 1e-9 vartą. Bandyti dar kartą vėliau arba ieškoti tikslesnės priežasties | Didelė tikimybė, kad SEC versijos skirtumai išliks. E3 lieka blokuotas |
| A3 | Viską (kūrimą ir H1) perskaičiuoti iš vienos naujos duomenų versijos | **Netinka:** pasikeistų mokymo duomenys, E2 modeliai netektų galios |

**C problema – `n_quarters_hist`:**

| Variantas | Esmė |
|---|---|
| **C1 (rekomenduoju)** | Pagrindiniame H1 įvertinime `n_quarters_hist` imti griežtą PIT reikšmę (iš faktų, pateiktų ≤ t; trūksta → NaN). Keičiamos tik H1 įvestys, modelis lieka užšaldytas. Jautrumo analizė – su originalia kodo reikšme. Nuokrypis dokumentuojamas |
| C2 | Palikti originalų kodą (taip pat kaip kūrime) ir pažymėti PIT nuokrypį |
| C3 | Pirminiu laikyti tik „istorija“ abliuotą modelį | **Nerekomenduoju:** keičia registruotą pirminį modelį |

**Kitas žingsnis:** jei patvirtinsite A1 ir C1 (ar kitus variantus), parengsiu papildymo dokumentą ir testus. E3 kartosiu tik gavęs atskirą jūsų leidimą.

## 4. Ką E3 nedarė

- Neatvėrė ir neskaitė etikečių, neskaičiavo klasių skaičių ir S5 teigiamų / neigiamų slenksčio. Pastarasis paliekamas E4 (`h1_stats.decide` → INSUFFICIENT EVIDENCE).
- Nevykdė modelių ir neskaičiavo prognozių.
- Nekeitė E1 / E2 artefaktų ir neįrašė užantspauduotų H1 failų.

**STOP.** Laukiu jūsų sprendimo.
