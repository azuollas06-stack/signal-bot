# INVESTAI – PIT užterštumo poveikio ataskaita

- **Data:** 2026-12-10.
- **Šaka:** `investai-c4-pit-audit`.
- **Pagrindiniai įrodymai:**
  - `out_audit/pit_rows/pit_rows_summary.json`;
  - `out_audit/pit_rows/pit_contaminated_rows_dev.csv.gz` (eilučių lygis, run 48619813180);
  - ankstesni: `out_audit/pit_v4_dev*.json`, `c1_model_equivalence*.json`.
- **Apimtis:** tik kūrimo 2012–2021 (26 073 eilutės). H1 neliesta (`sealed_opened: []` visuose įrodymuose).
- **Ko nedaryta:** modelių nemokyta; jokių naujų H1 rodiklių.

## 0. Aštuonių teiginių patikra

| # | Teiginys | Patikra | Statusas |
|---|---|---|---|
| 1 | `eq_issue_assets` 12,7 % – 0 vietoje NaN dėl ateities faktų | 3 313 / 26 073 = 12,7 %, bet **ne visi dėl ateities faktų**: 2 321 – serijos pirmas faktas pateiktas po t; 992 – serija **tuščia net su visais duomenimis** (trūksta → 0 be ateities informacijos) | **Patikslinta** |
| 2 | `n_quarters_hist` 53 eilutės, visi nuliai užteršti; `rev_cagr3` / `rev_cagr5` nepaveikti | 53 / 53 – serijos pirmas faktas po t; `rev_cagr3` / `rev_cagr5` – 0 užterštų eilučių | Patvirtinta |
| 3 | C1 nesuderinamas su E2; XGBoost 0 ir NaN skirtingai; Δ iki 0,22; C3 atmestas; C4 – kryptis | `out_audit/c1_model_equivalence.json`. C3 atmetimas – savininko sprendimas (šis dokumentas jo nevertina) | Patvirtinta |
| 4 | E1 / E2 užšaldyti | SHA sutampa (9 sk.) | Patvirtinta |
| 5 | E3 / E4 nevykdyti; H1 nepasiekiamas | `out_v6/h1`, `work_h1` neegzistuoja | Patvirtinta |
| 6 | A1 – atskiras papildymas; kriterijai nepriklausomi | Repo papildymo dar nėra (tik siūlymas `INVESTAI_A1_C1_DECISION_PACK.md` 2.2 sk.) | Patvirtinta (neregistruota) |
| 7 | D1 – nemokamas SEC praturtinimas leistas | Vykdyta – `INVESTAI_D1_IDENTIFIER_ENRICHMENT_REPORT.md` | Patvirtinta |
| 8 | Produkcija – tik skaitymo auditas | `origin/main` nepakitęs (`b1102fa`) | Patvirtinta |

## 1. Požymių inventorius (115 E2 modelio požymių)

Grandinė: šaltinio faktai → PIT filtras → skaičiavimas → imputacija → modelio įvestis.

| Grupė (kiekis) | Šaltinis | PIT filtras (kodas) | Trūksta → | Dinaminė kūrimo patikra | Statusas |
|---|---|---|---|---|---|
| V3 bazė (`rev_g`, `g0`, `g1`, maržos ir kt.) | companyfacts | `filed ≤ t`, `end ≤ t`; anksčiausia versija (`v3/features.py` 39–61; `v3/xbrl.py` 36–60) | None; FCF / EBITDA / EV – `capex or 0`, `da or 0`, `debt or 0` (`v3/features.py` 138–195) | Visos eilutės: 0 skirtumų | **Švaru (PIT)**; „trūksta → 0“ semantika – pastaba |
| V4 papildomi (`rev_cagr2/3/5`, `rev_consistency`, `eq_issue_assets` ir kt.) | companyfacts | `FT.at_end` / `known` (`filed ≤ t`) | `eq_issue_assets`: 0, jei serija egzistuoja bet kada (126–127) | Visos eilutės | **`eq_issue_assets` – UŽTERŠTA**; kiti – švarūs |
| V5 `extra5` (`ni_g`, `cash_conv`, `op_consistency`, `no_debt`, `debt_due12_to_cash` ir kt.) | companyfacts | `filed ≤ t` | None | Visos eilutės: 0 skirtumų, **bet** patikros aplinka ne visai atkuria V6.2 lentelę (2 sk.) | Švaru (ribotas įrodymas) |
| V5 ketvirtiniai (16) | companyfacts (q) | `filed ≤ t` | None | Visos eilutės: 0 skirtumų | Švaru |
| V6 `fund` (25) | companyfacts | `filed ≤ t`, `end ≤ t` | None; `n_quarters_hist`: 0, jei serija egzistuoja bet kada (`v6/features_v6.py` 96) | Visos eilutės | **`n_quarters_hist` – UŽTERŠTA**; kiti – švarūs |
| 8-K (28) | submissions | `filing_date ≤ t` (`v5/event_features.py` 49–68) | 0 (nėra įvykių = 0 – ekonomiškai teisinga, jei įmonė stebima) | **Nevykdyta kūrimui**; H1 E3 P4 – visos H1 eilutės be skirtumų | Statinė analizė švari; kūrimo dinamika – **nežinoma** |
| NT (2) | submissions | `filing_date ≤ t` (`v6/nt_filings.py` 53) | 0, jei įmonė matyta; NaN, jei ne | Nevykdyta kūrimui; H1 E3 P6 – švaru | Statinė analizė švari |
| FS&Notes koncentracija (5) | FS&Notes | `filed ≤ t`, ≤ `max_age` (`v5/fsn_concentration.py` 205–225) | Būsena `no_data` → NaN | Nevykdyta kūrimui; H1 E3 P5 – švaru | Statinė analizė švari |
| Sąveikos (3) | Išvestiniai iš `rev_g`, `fcf_margin`, `accruals`, `burn_to_cash`, `runway_burn_y`, `fcf_positive` | Paveldi | NaN, jei trūksta įvesties (`v6/features_v6.py` 261–275) | Įvestys patikrintos – švarios | Švaru (pagal priklausomybes) |

**Išvada:** dinamiškai patikrinta 79 iš 115 modelio požymių. Užterštų – **2**. Likę 36 (8-K, NT, FS&Notes, sąveikos) švarūs pagal statinę analizę ir H1 E3 dinamiką, bet **kūrimo eilutėms dinamiškai nepatikrinti**. Jie nelaikomi įrodytai švariais.

**Ne modelio, bet lentelėje esantys užteršti požymiai:**
- `acq_int` – 3 120 eilučių;
- `eq_issue_mcap` – 3 316 eilučių.

## 2. Eilučių klasifikacija (visos 26 073 kūrimo eilutės)

| Požymis | Patvirtinta užteršta (ateities faktai) | Trūksta → 0 (be ateities faktų) | Švari | Nepakanka duomenų |
|---|---|---|---|---|
| `eq_issue_assets` | **2 321** (8,9 %) | **992** (3,8 %) | 22 760 | 0 (visoms eilutėms faktai rasti) |
| `n_quarters_hist` | **53** (0,20 %) | 0 | 26 020 | 0 |

**Pagal metus:** `eq_issue_assets` 261–386 eilutės kasmet, problema visuose laikotarpiuose (`contaminated_summary.by_year`); `n_quarters_hist` – 1–11 eilučių per metus.

**Patikros aplinkos atkuriamumas:** perskaičiuota „visų faktų“ reikšmė lyginta su V6.2 lentele (`repro_full_vs_v62_panel`).
- 71 iš 79 požymių sutampa (11 iš jų – su 1–3 eilučių skirtumais, tikėtina dėl naujos SEC versijos).
- **8 nesutampa iš esmės:**
  - `accel`, `gm_up` – V6.2 juos dar maskuoja (`v6/run_v62.py` `build_panel`);
  - `cash_conv`, `debt_due12_to_cash`, `ni_g`, `no_debt`, `op_consistency`, `debt_equity` – kita eilutės įvestis.
- Šiems 8 požymiams PIT išvada („švaru“) galioja patikros aplinkai, o ne tiksliai V6.2 keliui. **Įrodymas ribotas.**

## 3. `eq_issue_assets` – mechanizmas

- **Apibrėžimas:** TTM akcijų išleidimo įplaukos / turtas (`v4/features_v4.py` 125–128).
- **Sąvokos:** `ProceedsFromIssuanceOfCommonStock`, `ProceedsFromIssuanceOrSaleOfEquity` (`v4/features_v4.py` `EXTRA_DURATION`).
- **Datos:** naudojama SEC `filed` (dienos tikslumu; EDGAR jau perkelia vėlyvus pateikimus į kitą darbo dieną). Priėmimo laikas atskirai nenaudojamas – metų pabaigos kohortai pakanka.
- **Klaida:**
  1. `eqi = at_end(T.get("eq_issue"), re, t, 5)` – reikšmė, pateikta ≤ t, laikotarpiui `re`.
  2. Jei jos nėra, bet `T.get("eq_issue") is not None` → `eqi = 0.0`.
  3. `T["eq_issue"]` – visa serija, įskaitant faktus po t, ir net tuščias sąrašas, jei žymos faktai neatitiko formų filtro.
- **Du rezultatai:**
  - (a) **ateities informacija:** įmonė vėliau pradės raportuoti akcijų išleidimą – 2 321 eilutė;
  - (b) **trūksta → 0:** įmonė niekada neturėjo tinkamų faktų – 992 eilutės.
- **Ar apima kitus nuosavybės požymius:**
  - `eq_issue_mcap` – taip (tas pats `eqi`; ne modelio požymis);
  - `dilution` – ne (0 skirtumų).
- **Ar apsiriboja įmonėmis be istorinio fakto:** taip – visos užterštos eilutės neturi laikotarpio fakto iki t (`full = 0`, `strict = NaN`).

**Sintetinis regresijos testas:** `tests/test_v7_pit_clean.py::test_03…` – užšaldyto elgesio atkūrimas; švari versija grąžina NaN.

## 4. `n_quarters_hist` – mechanizmas

- **Kodas:** `if Q.get("rev")` tikrina visą seriją (`v6/features_v6.py` 96).
- **Užterštumas:** 53 eilutės – visų serijos pirmas faktas pateiktas **po t** (`all_series_first_filed_after_t: true`). Iki t įmonė neturėjo ketvirtinių pajamų faktų.
- **Kiti istorijos skaičiavimo požymiai** (`rev_consistency`, `cfo_pos_share`, `margin_stab_5y`) filtruoja seriją prieš `len()` – užterštų eilučių nerasta.
- **Ar modelis išmoko „ypatingą nulio“ reikšmę:**
  - XGBoost mažiausias slenkstis šiam požymiui – 11 (`thresholds_min`). 0 traktuojamas kaip „trumpa istorija“, kartu su 1–10, ne kaip atskira reikšmė.
  - Mokyme NaN buvo tik 4 tinkamose eilutėse, todėl trūkstamų reikšmių kryptis neapmokyta (C1 problema).
- **Priklausomybės:** naudojamas C4 pogrupiams (`HIST_BINS`, `v6/experiments_v65b.py` 89, 565) – 53 eilutės patenka į „< 3 m.“ (netiesioginis poveikis).

## 5. Papildoma PIT paieška (tikslinė)

**Ieškota:**
- `filed`, `end`, `start`, `form` naudojimas;
- `fillna(0)`, `ffill`, `bfill`;
- `x or 0`, `0.0 if …`;
- `.get(...) is not None` ir `if X.get(...)` prieš filtrą.

**Rezultatai:**
- **Tas pats modelis** („egzistuoja bet kada → 0“): tik 3 vietos – `v4/features_v4.py` 101, 126–127; `v6/features_v6.py` 96. Visos patvirtintos dinamiškai.
- **„Trūksta → 0“ be ateities informacijos:** `capex or 0`, `da or 0`, `debt or 0`, `cash or 0` (V3) – semantikos klausimas, ne nutekėjimas.
- **`fillna(0)`:** tik V3 / V4 `matrix()` (V6 modeliuose nenaudojama) ir `fsn_concentration` pagalbiniai stulpeliai.
- **Pataisymai:** imama anksčiausia versija – PIT saugu, nors ir „senesnė“ nei žinoma t.
- **Skerspjūvio procentiliai:** tik tos pačios t (V6.2 patikra).
- **Nepatvirtintų hipotetinių problemų** čia neteikiu.

## 6. Poveikis tikslams (kūrimo eilutės su pilna etikete)

| Tikslas | Tinkamos, pilnos | Paveiktos | iš jų `eq_issue_assets` | `n_quarters_hist` |
|---|---|---|---|---|
| `hg_biz_g12_v1` | 21 342 | **2 880 (13,5 %)** | 2 876 | 4 |
| `hg_biz_g36_v1` | 18 521 | 2 663 | 2 643 | 20 |
| `hg_biz_g60_v1` | 14 773 | 2 279 | 2 259 | 20 |
| `qv_q12_v1` | 19 418 | **2 683 (13,8 %)** | 2 678 | 5 |
| `qv_q36_v1` | 6 843 | 1 046 | 1 043 | 3 |
| `qv_q60_v1` | 6 360 | 1 025 | 1 021 | 4 |
| `qv_deterioration36_v1` | 9 689 | 1 344 | 1 341 | 3 |

## 7. V6.5b – ar testo rezultatas priklauso nuo užterštų eilučių (be mokymo)

**Įrodymas:** `v65b_subsets` – išsaugotos V6.5b testo prognozės 2015–2021, `main` variantas.

| Tikslas / modelis | Metų vid. AUC (visos) | Be užterštų | Δ | Užterštos testo eilutės |
|---|---|---|---|---|
| g12 XGBoost | 0,8425 | 0,8437 | −0,0012 | 1 857 / 15 213 |
| g12 HGB / LGBM / CAT / RF / logit | 0,838–0,842 | 0,838–0,843 | −0,0003…−0,0008 | tos pačios |
| q12 visi | 0,911–0,923 | 0,912–0,924 | −0,0007…−0,0010 | 1 745 / 13 870 |

**Ką tai rodo:**
- Testo rangavimas **nepriklauso** nuo užterštų eilučių: be jų AUC net šiek tiek aukštesnis.
- AUC užterštame poaibyje panašus (g12: 0,75–0,89 pagal metus).
- Užterštose eilutėse teigiamų dalis kitokia:
  - g12 – 0,233 prieš 0,194;
  - q12 – 0,46 prieš 0,54.
- Vadinasi, požymis neša su etikete susijusią informaciją (vėlesni akcijų išleidėjai dažniau auga, rečiau – kokybiški).

**Ko tai NErodo:**
- Kaip užterštas požymis paveikė **mokymą**. Be permokymo (draudžiama) to išmatuoti negalima.
- `eq_issue_assets` XGBoost pelno dalis maža – 0,13 % (84 / 105), bet tai ne priežastinis įvertis.

## 8. Trys validumo tipai

| Rezultatas | Statistinis | Duomenų vientisumas / PIT | Investicinė reikšmė |
|---|---|---|---|
| V6.5b g12 (ACCEPTED, kūrimas) | Galioja kaip anksčiau (bootstrap, Holm) | **Pažeistas:** 2 modelio požymiai su ateities informacija mokyme ir teste; testo poveikis nenustatytas kaip reikšmingas (7 sk.) | Neįrodyta (verslo augimas ≠ grąža) |
| V6.5b q12 (NOT PROVEN) | Kaip anksčiau | Pažeistas (tas pats) | Neįrodyta |
| E2 modeliai | – (H1 neįvertinta) | Pažeistas (mokyme) | Neįrodyta |
| V4 / V5 rezultatai | Kaip anksčiau | Pažeistas (`eq_issue_assets`; V4 dar `acq_int`) | Neįrodyta |

## 9. Užšaldytų artefaktų patikra (šios sesijos pabaigoje)

- E1, E2 manifestas ir 17 modelių failų;
- V6.2 požymių rinkinys, V6.3 tikslai, V6.4 būsenos;
- kodo grandinė.

Rezultatai – `INVESTAI_C4_OWNER_HANDOFF.md` ir galutinėje santraukoje. Lyginama su `v6/h1_e3.sha_report()`.
