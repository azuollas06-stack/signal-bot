# INVESTAI C4 – dvigubos PIT patikros ataskaita

- **Data:** 2026-12-10.
- **Šaka:** `investai-c4-impl`.
- **Paleidimas:** GitHub Actions 48640633158 (`c4_pit_verify.yml`), rezultatų commit'as `ffe1034`.
- **Mašininė suvestinė:** `out_c4/pit_verification_summary.json`. Dalys – `out_c4/parts/facts_<metai>.json`, `out_c4/parts/events.json`.
- **Sandarumas:** jokio mokymo, prognozių, H1, E3 / E4. Vykdyta su `SealedReadGuard`, tik kūrimo metai 2012–2021.

**Pirmas paleidimas** (48638797528) nutrūko: pritrūko runner'io atminties, nes visų metų įmonių JSON buvo įkeliami iš karto. Ištaisyta – įkeliama po vieną įmonę (commit `be3970c`). Skaičiavimas nepakito: vietinis bandomasis rezultatas sutapo baitas į baitą.

## 1. Verdiktas

| Vartai | Rezultatas |
|---|---|
| Visi 10 kūrimo metų | ✅ 2012–2021 |
| Eilutės | ✅ 26 073 / 26 073 (visos turi companyfacts) |
| Faktų aibės A = B (kanoninė SHA) | ✅ 0 skirtingų eilučių |
| Faktų požymiai A = B (tikslus NaN ir 0 sutapimas) | ✅ 0 skirtumų, visi požymiai ir būsenos laukai |
| Kilmė: jokio serijos įrašo su `filed > t` ar `end > t` | ✅ 0 pažeidimų |
| Sąveikos A = B | ✅ 0 |
| Įvykiai (8-K, NT, FS&Notes) A = B | ✅ 0 |
| Modelio požymių nepriklausomumas nuo kapitalizacijos | ✅ (priklauso tik 9 ne modelio vertinimo požymiai) |
| Maišos pakartojamumas | ✅ |
| Panelės ir V6.3 etikečių SHA | ✅ sutampa |
| **`pit_double_verification_pass`** | **✅ TRUE** |

**Kelias A ir kelias B sutampa visiems 115 modelio požymių visose 26 073 kūrimo eilutėse.** Nepaaiškintų A ir B skirtumų nėra.

| Grupė | Požymių | Patikra |
|---|---|---|
| Faktų (v3, v4, v5, v6) | 79 | A = B |
| 8-K | 26 | A = B |
| FS&Notes | 5 | A = B |
| NT | 2 | A = B |
| Sąveikos | 3 | A = B |
| **Iš viso** | **115** | |

**Ką ši patikra įrodo ir ko neįrodo:**
- **Įrodo:** C4 požymiai priklauso tik nuo faktų, pateiktų iki t. Du nepriklausomi kodo keliai duoda tas pačias reikšmes.
- **Neįrodo:**
  - kad pats SEC šaltinis tikslus (žr. 4 sk., 8-K);
  - kad paveldėtos „trūksta → 0“ taisyklės yra teisingos (16 požymių – savininko sprendimas);
  - kad rezultatai atkuriami po dienos (SEC failai gyvi; archyvas nesukurtas).

## 2. Šaltinis

| Failas | SHA-256 | Dydis | SEC `Last-Modified` |
|---|---|---|---|
| `companyfacts.zip` | `9a094b21d2d57fe1e5bc1f442750f0b041fab0f77c8197c63f14e625c6c59247` | 1 431 696 327 B | 2026-12-10 06:00:43 GMT |
| `submissions.zip` | `91489a97e3088f641158bb8697ea8ecdf4a17270354a53714eb1eeb88f591294` | 1 584 653 685 B | 2026-12-10 06:07:34 GMT |

- **Duomenų versija:** `c4src-9a094b21d2d5-91489a97e308`.
- **Archyvas:** `NOT_ARCHIVED` (žr. `INVESTAI_C4_SOURCE_ARCHIVE_MANIFEST.md`).
- `companyfacts.zip` SHA sutampa su naudotu ankstesniame PIT audite (`out_audit/pit_rows`). Tas pats SEC dienos failas.
- **FS&Notes:** 11 failų, 287 906 pateikimai (V6.2 artefaktai, paleidimas 47643988739).

## 3. Faktų sluoksnis

**Atmetimų priežastys** (viso faktų įvertinimų per eilutes):

| Priežastis | Dalis |
|---|---|
| `selected` | 22,36 % |
| `superseded` (senesnė versija, kai yra naujesnė ≤ t) | 17,17 % |
| `rejected:filed_after_t` | 52,98 % |
| `rejected:unit` | 7,49 % |
| `rejected:period_after_t` | 0,001 % |
| `rejected:invalid_period` | 0 |
| `rejected:unverified_source` | 0 |

**Eilučių būsena:**

| Būsena | Eilučių | Ką reiškia |
|---|---|---|
| `ok` | 24 666 | |
| `no_revenue_at_t` | 899 | Faktų požymiai NaN |
| `no_ttm_series` | 508 | Faktų požymiai NaN |

**2018 m. – 306 `no_revenue_at_t` (kitais metais 43–89).** Paaiškinimas:
- 2018 m. įmonės perėjo prie ASC 606 pajamų žymos.
- Iki t (2018-12-31) TTM negalima išvesti: ankstesnių metų metinis faktas nauja žyma pateikiamas tik 2019 m. 10-K.
- V6.2 šias reikšmes turėjo, nes naudojo vėliau pateiktus palyginamuosius duomenis (žr. 5.2 sk., F1 → F2, `ttm_rev` 2018 m. – 331 eilutė).
- Tai **PIT pataisa**, ne C4 klaida.
- Tačiau tai **sumažina 2018 kohortos aprėptį** – duomenų rinkinio kūrimo sprendimuose reikia tai įvertinti (pvz., žymų sujungimo taisyklė, naudojanti tik ≤ t faktus).

**`eq_issue_assets` būsenos** (`ok` eilutės):

| Būsena | Eilučių | Pagrindinė reikšmė |
|---|---|---|
| `value` | 5 443 | Reikšmė |
| `value_zero` (tikras pateiktas 0) | 485 | 0 |
| `missing_no_period` (sąvoka pateikta anksčiau, bet ne šiam laikotarpiui) | 7 498 | NaN (variante `__prior0` → 0) |
| `missing_no_facts` (sąvoka niekada nepateikta ≤ t) | 11 240 | NaN |

**Pasekmė:** pagrindinis `eq_issue_assets` yra NaN 76 % eilučių (V6.2 – daugiausia 0). Tai tiesioginė savininko sprendimo Nr. 2 pasekmė. Požymis tampa labai retas. **Prieš registraciją reikia patvirtinti, kad tai priimtina**, arba numatyti `__prior0` kaip jautrumo analizę.

**`n_quarters_hist`:** reikšmė – 24 588; `missing_no_facts` → NaN – 78.

## 4. Įvykių požymiai

| Grupė | A = B | Palyginimas su V6.2 | Pastaba |
|---|---|---|---|
| 8-K (26) | ✅ | ≤ 10 eilučių vienam požymiui (pvz., `k8_total_365d` – 10, `k8_any_3y` – 9) | Visi 5 017 CIK yra submissions faile – 0 eilučių nustatyta NaN |
| NT (2) | ✅ | 0 | |
| FS&Notes (5 + variantas) | ✅ | 0 (variantas `conc_disclosed__nan_nodata` – 19 eilučių, `no_data`) | `conc_disclosed`: atskleista 9 231, pateikta be atskleidimo 16 823, nėra duomenų 19 |

**8-K šaltinio tikslumas** (`out_audit/k8_fullindex_dev_v2.json`, bulk submissions lyginant su EDGAR full-index):

| Metai | `k8_total_365d` neatitikimai | Būsena |
|---|---|---|
| 2013–2021 | 128 iš 23 696 eilučių (0,54 %) | Patikrinta. Neatitikimas – sprendimas reikalingas |
| 2012 | 2 377 eilutės – **NEPATIKRINAMA**: SEC 2012 Q2–Q4 `form.idx` grąžina ~460 B be įrašų | **UNVERIFIED** (šaltinio tikslumas) |

## 5. Palyginimas su V6.2 (79 faktų modelio požymiai, visos 26 073 eilutės)

Priskyrimo grandinė:
- **F0** – V6.2 lentelė.
- **F1** – užšaldytas kūrėjas ir formulės su visais dabartiniais faktais.
- **F2** – žalių faktų PIT nukirpimas (`filed ≤ t`, `end ≤ t`; visos versijos ir vienetai; užšaldyta ankstyviausios versijos taisyklė).
- **F3** – vėliausia versija ≤ t ir leidžiami vienetai.
- **F4** – C4.

Langelis skaičiuojamas, jei reikšmės skiriasi daugiau nei 1e-9 (NaN ≠ reikšmė).

| Žingsnis | Kategorija | Požymių | Langelių | Didžiausias |
|---|---|---|---|---|
| F0 → F1 | SEC šaltinio versija | 11 | 13 | `margin_stab_5y` 3 |
| F1 → F2 | **PIT pataisos** | **79** | **62 426** | `eq_issue_assets` 3 234; `n_quarters_hist` 2 645; `gm_stab` 2 025 |
| F2 → F3 | Numatyti formulės skirtumai (savininko sprendimas Nr. 1 ir vienetų taisyklė) | 79 | 196 152 | `fcf_margin_chg` 8 435; `margin_stab_5y` 7 329; `ebitda_margin_chg` 7 266 |
| F3 → F4 | Trūkstamų duomenų semantika (savininko sprendimas Nr. 2) | 1 | 8 765 | `eq_issue_assets` (0 → NaN) |
| F0 → F4 | Iš viso | 79 | 263 671 | `eq_issue_assets` 12 088 |
| — | **Nepaaiškinta** | **0** | **0** | — |

### 5.1. F0 → F1 (šaltinio versija)

- Viena įmonė (CIK 914712), 2013–2017 m.
- Skirtumai maži (santykinai ~1e-5–1e-3) pajamų išvestiniuose požymiuose.
- Kodas tas pats, todėl skirtumas priskiriamas SEC failo versijai (vėlesnis pataisymas dabartiniame faile).
- **Įrodymo lygis – eliminacija:** V6.2 naudotas SEC failas neišsaugotas, todėl konkretaus fakto parodyti negalima.

### 5.2. F1 → F2 – SVARBI NAUJA IŠVADA

- **V6.2 PIT nutekėjimas platesnis, nei nustatė ankstesnis auditas.** Ankstesnis auditas (`out_audit/pit_rows`) rado tik 2 užterštus modelio požymius (`eq_issue_assets` 3 313 eilučių, `n_quarters_hist` 53).
- Jis apkarpydavo **jau sukurtas serijas** (pašalindavo įrašus su `filed > t`).
- Šis auditas apkarpo **žalius faktus prieš kūrimą**. Skiriasi **visi 79** faktų modelio požymiai, 62 426 langeliai.
- Iš 788 pavyzdžių (pirmi 3 kiekvienam požymiui ir metams – ne atsitiktinė imtis):

| Pavyzdžių tipas | Kiekis |
|---|---|
| Reikšmė → NaN | 392 |
| NaN → reikšmė | 75 |
| Skaitinis skirtumas | 321 (santykinio skirtumo mediana ~46 %) |

**Patvirtintas mechanizmas.** `mb_data.py` 115–122: TTM = ankstesnių finansinių metų metinis + YTD − praėjusių metų YTD. Gautam įrašui priskiriama tik **einamojo YTD** pateikimo data (`f`). Metinio ir praėjusių metų YTD faktų datos ignoruojamos. Jei tie faktai pirmą kartą pateikti po t (pvz., palyginamieji vėlesniame 10-K – ASC 606 perėjimas, IPO), įrašas atrodo žinomas t metu, nors nebuvo. Serijų lygio apkarpymas to nepastebi.

**Tikėtinas papildomas mechanizmas** (nepatikrintas atskirai): `collect_pit` ankstyviausios versijos ir žymų sujungimas priklauso nuo visos faktų aibės.

**Pasekmės:**
- **C4 to išvengia iš principo:** abu keliai apkarpo žalius faktus prieš kūrimą. Kilmės patikra – 0 pažeidimų.
- **V6.5b, E1 ir E2 rezultatai remiasi požymiais su platesniu nutekėjimu nei anksčiau raportuota.** Ankstesnis poveikio įvertinimas (AUC Δ −0,0003…−0,0012) apėmė tik 2 požymius, todėl **nėra pakankamas**.
- Užšaldyti rezultatai nekeičiami; jie žymimi kaip turintys žinomą, platesnį PIT nutekėjimą.
- Poveikio V6.5b prognozėms įvertinimas (be mokymo, kūrimo prognozės) – atskiras žingsnis, **reikia savininko leidimo**.

### 5.3. F2 → F3 (numatyti skirtumai)

- Vėliausia versija ≤ t (ne ankstyviausia), tik leidžiami vienetai.
- Pvz., CIK 1750: `rev_g` 2014 m. pasikeičia iš −0,237 į 0,093. Ankstesnių metų pajamos pataisytos ≤ t (nutraukta veikla), todėl palyginimas tampa vienodo pagrindo.
- Tai savininko sprendimo Nr. 1 pasekmė.
- Atskiro poveikio („latest“ ir vienetų) suvestinė neišskiria.

## 6. Etiketės

**V6.3 etiketės perskaičiuotos užšaldyta V6.3 logika su dabartiniais faktais** (tik V6.3 `complete` eilutės, g12 ir q12):

| Palyginta | Būsenos skirtumai | Etikečių skirtumai | Prieinamumo datos skirtumai |
|---|---|---|---|
| 40 760 | 0 | 0 | 0 |

Daugiau – `INVESTAI_C4_LABEL_RECONCILIATION.md`.

## 7. Kas lieka UNVERIFIED

| Kas | Apimtis | Kodėl |
|---|---|---|
| 8-K šaltinio tikslumas 2012 m. | 26 k8 požymiai × 2 377 eilutės | SEC full-index 2012 Q2–Q4 tušti |
| 8-K šaltinio tikslumas 2013–2021 m. | 128 eilutės (0,54 %) | Patikrinta, nesutampa. Sprendimas reikalingas |
| Atkuriamumas iš archyvo | Viskas | Archyvas nesukurtas |
| 16 paveldėtų „trūksta → 0“ požymių semantika | 16 požymių | PIT švarūs, bet pažeidžia taisyklę „trūksta → niekada 0“. Sprendimas reikalingas |

Kritinių **PIT** (A ≠ B arba `filed > t`) skirtumų – 0.
